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
  std::string bits = encode(address & 0x3FFFFF, button);
  if (bits.empty()) {
    ESP_LOGW(TAG, "Address %06x: checksum unknown, cannot send", (unsigned) address);
    return;
  }
  ESP_LOGI(TAG, "Send address %06x, button %c", (unsigned) address, button);
  this->jobs_.push_back({bits, repeats > 0 ? repeats : this->repeats_});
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

  // Sending: one telegram per loop pass, so Wi-Fi and Home Assistant keep running in between
  if (this->jobs_.empty() || this->cal_step_ >= 0) return;
  if (now - this->last_tx_end_ < GAP_US / 1000 + 1) return;
  gpio_num_t pin = static_cast<gpio_num_t>(this->tx_pin_);
  this->radio_->begin_tx();
  gpio_set_level(pin, 0);
  gpio_set_direction(pin, GPIO_MODE_OUTPUT);
  Job &job = this->jobs_.front();
  this->transmit_one_(job.bits);
  if (--job.remaining <= 0) this->jobs_.pop_front();
  delayMicroseconds(GAP_US);  // gap belongs to the telegram, the receiver must not see our own signal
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

void EasywaveComponent::publish_calibration_(const std::string &text) {
#ifdef USE_TEXT_SENSOR
  if (this->calibration_status_ != nullptr) this->calibration_status_->publish_state(text);
#endif
}

bool EasywaveComponent::on_receive(remote_base::RemoteReceiveData data) {
  const auto &x = data.get_raw_data();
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
    bool held = f.bits == this->last_bits_ && now - this->last_ms_ < 400;
    this->last_bits_ = f.bits;
    this->last_ms_ = now;
    if (held) continue;  // same button still pressed
    char addr[8];
    snprintf(addr, sizeof(addr), "%06x", (unsigned) f.address());
    std::string button(1, f.button());
    ESP_LOGI(TAG, "Received address %s, button %s%s", addr, button.c_str(),
             f.checksum_known ? "" : " (checksum unknown)");
#ifdef USE_TEXT_SENSOR
    if (this->last_received_ != nullptr) this->last_received_->publish_state(std::string(addr) + " " + button);
#endif
    this->receive_trigger_.trigger(std::string(addr), button);
  }
  return handled;
}

}  // namespace easywave
}  // namespace esphome
