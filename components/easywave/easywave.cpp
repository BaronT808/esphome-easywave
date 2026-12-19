// Easywave gateway for ESPHome: ESP32 + CC1101
// Copyright (C) 2026 BaronT808 – GPL-3.0
#include "easywave.h"

#include "esphome/core/hal.h"
#include "esphome/core/helpers.h"
#include "esphome/core/log.h"

#include <driver/gpio.h>

namespace esphome {
namespace easywave {

static const char *const TAG = "easywave";

#ifdef USE_NUMBER
void FrequencyCorrectionNumber::control(float value) { this->parent_->set_correction(value); }
#endif

void EasywaveComponent::setup() {
  uint8_t mac[6];
  get_mac_address_raw(mac);
  this->seed_ = fnv1a(mac, 6);

  this->pref_ = global_preferences->make_preference<float>(fnv1_hash("easywave_correction"));
  float saved;
  if (this->pref_.load(&saved) && std::isfinite(saved)) this->correction_ = saved;

  // The TX line (CC1101 GDO0) stays an input while receiving
  gpio_num_t pin = static_cast<gpio_num_t>(this->tx_pin_);
  gpio_reset_pin(pin);
  gpio_set_direction(pin, GPIO_MODE_INPUT);

  this->apply_frequency_(this->correction_);
  this->publish_learn_("Ready: put the actuator into program mode, then press 'learn' of the channel");
#ifdef USE_EASYWAVE_API_ACTION
  // Built-in Home Assistant action esphome.<device>_easywave_send (no YAML needed)
  this->register_service(&EasywaveComponent::api_send, "easywave_send", {"address", "key", "repeats"});
#endif
#ifdef USE_NUMBER
  if (this->correction_number_ != nullptr) this->correction_number_->publish_state(this->correction_);
#endif
}

void EasywaveComponent::dump_config() {
  ESP_LOGCONFIG(TAG, "Easywave:");
  ESP_LOGCONFIG(TAG, "  TX pin (GDO0): GPIO%d", this->tx_pin_);
  ESP_LOGCONFIG(TAG, "  Frequency: %.3f MHz, correction %+.0f kHz", this->frequency_ / 1e6f, this->correction_);
  ESP_LOGCONFIG(TAG, "  Repeats: %d", this->repeats_);
  ESP_LOGCONFIG(TAG, "  Channel 1 address: %06x (channel N = this + N-1)", (unsigned) this->channel_address(1));
}

void EasywaveComponent::apply_frequency_(float offset_khz) {
  this->radio_->set_frequency(this->frequency_ + offset_khz * 1000.0f);
}

void EasywaveComponent::set_correction(float khz, bool save) {
  this->correction_ = khz;
  if (this->cal_step_ < 0) this->apply_frequency_(khz);
  if (save) this->pref_.save(&khz);
#ifdef USE_NUMBER
  if (this->correction_number_ != nullptr) this->correction_number_->publish_state(khz);
#endif
  ESP_LOGI(TAG, "Frequency correction %+.0f kHz", khz);
}

void EasywaveComponent::send(uint32_t address, char button, int repeats) {
  if (address > 0x3FFFFF) {
    ESP_LOGW(TAG, "Address %u is not a 22-bit Easywave address, nothing sent", (unsigned) address);
    return;
  }
  button = parse_button(std::string(1, button));
  if (button == 0) {
    ESP_LOGW(TAG, "Invalid button (only A, B, C or D), nothing sent");
    return;
  }
  std::string bits = encode(address, button);
  if (bits.empty()) {
    ESP_LOGW(TAG, "Address %06x: checksum unknown, cannot send", (unsigned) address);
    return;
  }
  if (this->jobs_.size() >= MAX_QUEUED_JOBS) {
    ESP_LOGW(TAG, "Send queue full (%u commands), address %06x dropped", (unsigned) MAX_QUEUED_JOBS,
             (unsigned) address);
    return;
  }
  if (repeats > MAX_REPEATS) ESP_LOGW(TAG, "repeats %d limited to %d", repeats, MAX_REPEATS);
  ESP_LOGI(TAG, "Send address %06x, button %c", (unsigned) address, button);
  this->jobs_.push_back({bits, effective_repeats(repeats, this->repeats_), 0});
  // We do not hear our own telegrams: tell entities that follow this address (listen:) directly
  for (auto *l : this->state_listeners_)
    if (l->follows_own_sends() && l->listens_to(address & 0x3FFFFF)) l->on_transmitter_press(button);
}

void EasywaveComponent::learn_channel(int channel) {
  uint32_t address = this->channel_address(channel);
  std::string bits = encode(address, 'A');
  if (bits.empty()) return;
  if (this->jobs_.size() >= MAX_QUEUED_JOBS) {
    ESP_LOGW(TAG, "Send queue full, teaching channel %d not started", channel);
    return;
  }
  ESP_LOGI(TAG, "Teach channel %d: send address %06x, button A", channel, (unsigned) address);
  this->jobs_.push_back({bits, LEARN_REPEATS, channel});
  char msg[80];
  snprintf(msg, sizeof(msg), "Channel %d: sending button A for about 3 s ...", channel);
  this->publish_learn_(msg);
}

// One telegram: lead chip + 32 Manchester bits, timed by hand (the CC1101 modulates GDO0 directly)
void EasywaveComponent::transmit_one_(const std::string &bits) {
  gpio_num_t pin = static_cast<gpio_num_t>(this->tx_pin_);
  auto chip = [pin](bool level) {
    gpio_set_level(pin, level ? 1 : 0);
    delayMicroseconds(CHIP_US);
  };
  chip(true);
  for (char b : bits) {
    if (b == '1') {
      chip(true);
      chip(false);
    } else {
      chip(false);
      chip(true);
    }
  }
  gpio_set_level(pin, 0);
}

void EasywaveComponent::loop() {
  uint32_t now = millis();

  std::string released;
  if (this->press_.poll(now, &released)) this->fire_release_(released);

  // Calibration sweep
  if (this->cal_step_ >= 0 && now - this->cal_step_time_ >= CAL_STEP_MS) {
    this->cal_step_++;
    if (this->cal_step_ >= CAL_STEPS * CAL_PASSES) {
      this->finish_calibration_();
    } else {
      this->cal_step_time_ = now;
      this->apply_frequency_(-150.0f + 10.0f * (this->cal_step_ % CAL_STEPS));
    }
  }

  // Sending: up to TX_BURST telegrams back to back without leaving TX (like a real hand transmitter),
  // then back to receiving for one loop pass, so Wi-Fi and Home Assistant keep running in between
  if (this->jobs_.empty() || this->cal_step_ >= 0) return;
  if (now - this->last_tx_end_ < GAP_US / 1000 + 1) return;
  gpio_num_t pin = static_cast<gpio_num_t>(this->tx_pin_);
  this->radio_->begin_tx();
  gpio_set_level(pin, 0);
  gpio_set_direction(pin, GPIO_MODE_OUTPUT);
  Job &job = this->jobs_.front();
  int burst = job.remaining < TX_BURST ? job.remaining : TX_BURST;
  for (int i = 0; i < burst; i++) {
    this->transmit_one_(job.bits);
    delayMicroseconds(GAP_US);  // gap belongs to the telegram, the receiver must not see our own signal
  }
  job.remaining -= burst;
  if (job.remaining <= 0) {
    if (job.learn_channel > 0) {
      char msg[160];
      snprintf(msg, sizeof(msg),
               "Channel %d: done. Did the actuator LED light for about 4 s? Yes: taught. No: program mode "
               "on, ESP closer or calibrate, try again",
               job.learn_channel);
      this->publish_learn_(msg);
    }
    this->jobs_.pop_front();
  }
  gpio_set_direction(pin, GPIO_MODE_INPUT);
  this->radio_->begin_rx();
  this->last_tx_end_ = millis();
}

void EasywaveComponent::start_calibration() {
  this->jobs_.clear();
  this->cal_fit_.clear();
  this->cal_step_ = 0;
  this->cal_step_time_ = millis();
  this->apply_frequency_(-150.0f);
  ESP_LOGI(TAG, "Calibration started: hold a transmitter button now for about 10 seconds");
  this->publish_calibration_("Running: hold a transmitter button for about 10 seconds");
}

void EasywaveComponent::finish_calibration_() {
  this->cal_step_ = -1;
  float result, slope, lo, hi;
  char msg[100];
  if (!this->cal_fit_.solve(&result, &slope, &lo, &hi)) {
    this->apply_frequency_(this->correction_);
    snprintf(msg, sizeof(msg), "Failed: only %u telegrams heard, setting kept", (unsigned) this->cal_fit_.size());
    ESP_LOGW(TAG, "Calibration %s", msg);
    this->publish_calibration_(msg);
    return;
  }
  ESP_LOGI(TAG, "Calibration: slope %.1f us/kHz, heard from %+.0f to %+.0f kHz", slope, lo, hi);
  snprintf(msg, sizeof(msg), "Done: %+.0f kHz (heard %+.0f to %+.0f kHz, %u telegrams)", result, lo, hi,
           (unsigned) this->cal_fit_.size());
  ESP_LOGI(TAG, "Calibration %s", msg);
  this->publish_calibration_(msg);
  this->set_correction(result);
}

void EasywaveComponent::publish_learn_(const std::string &text) {
#ifdef USE_TEXT_SENSOR
  if (this->learn_status_ != nullptr) this->learn_status_->publish_state(text);
#endif
}

void EasywaveComponent::fire_release_(const std::string &bits) {
  char addr[8];
  snprintf(addr, sizeof(addr), "%06x", (unsigned) bits_address(bits));
  std::string button(1, bits_button(bits));
  ESP_LOGD(TAG, "Released address %s, button %s", addr, button.c_str());
  for (auto *l : this->state_listeners_)
    if (l->listens_to(bits_address(bits))) l->on_transmitter_release(bits_button(bits));
  this->release_trigger_.trigger(std::string(addr), button);
}

void EasywaveComponent::publish_calibration_(const std::string &text) {
#ifdef USE_TEXT_SENSOR
  if (this->calibration_status_ != nullptr) this->calibration_status_->publish_state(text);
#endif
}

bool EasywaveComponent::on_receive(remote_base::RemoteReceiveData data) {
  // ESPHome up to 2026.11 hands over a std::vector, from 2026.12 a std::span: copy into our own vector
  const auto &raw = data.get_raw_data();
  const std::vector<int32_t> x(raw.begin(), raw.end());
  auto frames = decode(x);
  if (frames.empty()) return false;
  uint32_t now = millis();

  // Calibration: one measuring point per recording, not right after a frequency change
  if (this->cal_step_ >= 0 && now - this->cal_step_time_ > 45) {
    for (auto &f : frames) {
      if (f.checksum_known && !f.checksum_ok) continue;
      float a;
      if (asymmetry(x, &a)) {
        float off = -150.0f + 10.0f * (this->cal_step_ % CAL_STEPS);
        this->cal_fit_.add(off, a);
        ESP_LOGD(TAG, "Calibration: %+.0f kHz -> asymmetry %+.0f us", off, a);
      }
      break;
    }
  }

  bool handled = false;
  for (auto &f : frames) {
    if (f.checksum_known && !f.checksum_ok) {
      ESP_LOGD(TAG, "Checksum wrong, ignored: %s", f.bits.c_str());
      continue;
    }
    if (!f.checksum_known) {  // unknown transmitter type: only trust it when it repeats
      bool twice = f.bits == this->pending_bits_ && now - this->pending_ms_ < 300;
      this->pending_bits_ = f.bits;
      this->pending_ms_ = now;
      if (!twice) continue;
    }
    handled = true;
    std::string released;
    bool new_press = this->press_.frame(f.bits, now, &released);
    if (!released.empty()) this->fire_release_(released);
    if (!new_press) continue;  // same button still pressed
    char addr[8];
    snprintf(addr, sizeof(addr), "%06x", (unsigned) f.address());
    std::string button(1, f.button());
    ESP_LOGI(TAG, "Received address %s, button %s%s", addr, button.c_str(),
             f.checksum_known ? "" : " (checksum unknown)");
#ifdef USE_TEXT_SENSOR
    if (this->last_received_ != nullptr) this->last_received_->publish_state(std::string(addr) + " " + button);
#endif
    for (auto *l : this->state_listeners_)
      if (l->listens_to(f.address())) l->on_transmitter_press(f.button());
    this->receive_trigger_.trigger(std::string(addr), button);
  }
  return handled;
}

}  // namespace easywave
}  // namespace esphome
