// Easywave gateway for ESPHome: ESP32 + CC1101
// Copyright (C) 2026 BaronT808 – GPL-3.0
#pragma once

#include "esphome/core/automation.h"
#include "esphome/core/component.h"
#include "esphome/core/defines.h"
#include "esphome/core/preferences.h"
#include "esphome/components/cc1101/cc1101.h"
#include "esphome/components/remote_base/remote_base.h"
#ifdef USE_TEXT_SENSOR
#include "esphome/components/text_sensor/text_sensor.h"
#endif
#ifdef USE_NUMBER
#include "esphome/components/number/number.h"
#endif
#ifdef USE_EASYWAVE_API_ACTION
#include "esphome/components/api/custom_api_device.h"
#endif

#include <cctype>
#include <deque>
#include <string>
#include <vector>

#include "protocol.h"

namespace esphome {
namespace easywave {

class EasywaveComponent;

// An entity that follows a hand transmitter: receives every new button press (address, button).
class StateListener {
 public:
  void add_listen_address(uint32_t address) { this->listen_.push_back(address); }
  bool listens_to(uint32_t address) const {
    for (uint32_t a : this->listen_)
      if (a == address) return true;
    return false;
  }
  virtual void on_transmitter_press(char button) = 0;
  virtual void on_transmitter_release(char /*button*/) {}
  // false: only real received telegrams, not what this ESP sends itself with that address
  virtual bool follows_own_sends() const { return true; }

 protected:
  std::vector<uint32_t> listen_;
};

#ifdef USE_NUMBER
class FrequencyCorrectionNumber : public number::Number, public Parented<EasywaveComponent> {
 protected:
  void control(float value) override;
};
#endif

class EasywaveComponent : public Component,
                          public remote_base::RemoteReceiverListener
#ifdef USE_EASYWAVE_API_ACTION
    ,
                          public api::CustomAPIDevice
#endif
{
 public:
  void set_radio(cc1101::CC1101Component *radio) { this->radio_ = radio; }
  void set_tx_pin(int pin) { this->tx_pin_ = pin; }
  void set_frequency(float hz) { this->frequency_ = hz; }
  void set_initial_correction(float khz) { this->correction_ = khz; }
  void set_repeats(int n) { this->repeats_ = n; }
#ifdef USE_TEXT_SENSOR
  void set_last_received_sensor(text_sensor::TextSensor *s) { this->last_received_ = s; }
  void set_calibration_sensor(text_sensor::TextSensor *s) { this->calibration_status_ = s; }
  void set_learn_sensor(text_sensor::TextSensor *s) { this->learn_status_ = s; }
#endif
#ifdef USE_NUMBER
  void set_correction_number(FrequencyCorrectionNumber *n) { this->correction_number_ = n; }
#endif
  Trigger<std::string, std::string> *get_receive_trigger() { return &this->receive_trigger_; }
  Trigger<std::string, std::string> *get_release_trigger() { return &this->release_trigger_; }
  void register_state_listener(StateListener *l) { this->state_listeners_.push_back(l); }

  void setup() override;
  void loop() override;
  void dump_config() override;
  float get_setup_priority() const override { return setup_priority::DATA - 1.0f; }

  bool on_receive(remote_base::RemoteReceiveData data) override;

  // Sending
  void send(uint32_t address, char button, int repeats = 0);
  void send_channel(int channel, bool on) { this->send_channel_button(channel, on ? 'A' : 'B'); }
  void send_channel_button(int channel, char button) { this->send(this->channel_address(channel), button); }
  // Send as an own channel (channel > 0) or as an existing transmitter (address)
  void send_target(int channel, uint32_t address, char button) {
    if (channel > 0)
      this->send_channel_button(channel, button);
    else
      this->send(address, button);
  }
  void learn_channel(int channel);
  // Home Assistant action "easywave_send": address (22 bit), key A/B/C/D (any case), repeats (0 = default)
  // Invalid input (address outside 0..0x3FFFFF, key not exactly A/B/C/D) is rejected, nothing is sent.
  void api_send(int32_t address, std::string key, int32_t repeats) {
    this->send(static_cast<uint32_t>(address), parse_button(key), repeats);
  }
  uint32_t channel_address(int channel) const { return easywave::channel_address(this->seed_, channel); }

  // Frequency
  void set_correction(float khz, bool save = true);
  float get_correction() const { return this->correction_; }
  void start_calibration();

 protected:
  static const int LEARN_REPEATS = 80;  // about 3 seconds, like a transmitter button held down
  static const int CAL_STEPS = 31;      // -150 .. +150 kHz in 10 kHz steps
  static const int CAL_PASSES = 4;
  static const uint32_t CAL_STEP_MS = 80;

  struct Job {
    std::string bits;
    int remaining;
    int learn_channel;  // > 0: this job teaches a channel (for the learn status sensor)
  };

  void apply_frequency_(float offset_khz);
  void transmit_one_(const std::string &bits);
  void finish_calibration_();
  void publish_calibration_(const std::string &text);
  void publish_learn_(const std::string &text);
  void fire_release_(const std::string &bits);

  cc1101::CC1101Component *radio_{nullptr};
  int tx_pin_{-1};
  float frequency_{868.3e6f};
  float correction_{0};
  int repeats_{10};
  uint32_t seed_{0};
  ESPPreferenceObject pref_;

  std::deque<Job> jobs_;
  uint32_t last_tx_end_{0};

  int cal_step_{-1};  // -1 = not calibrating
  uint32_t cal_step_time_{0};
  CalibrationFit cal_fit_;

  PressTracker press_;
  std::string pending_bits_;
  uint32_t pending_ms_{0};
  std::vector<StateListener *> state_listeners_;

#ifdef USE_TEXT_SENSOR
  text_sensor::TextSensor *last_received_{nullptr};
  text_sensor::TextSensor *calibration_status_{nullptr};
  text_sensor::TextSensor *learn_status_{nullptr};
#endif
#ifdef USE_NUMBER
  FrequencyCorrectionNumber *correction_number_{nullptr};
#endif
  Trigger<std::string, std::string> receive_trigger_;
  Trigger<std::string, std::string> release_trigger_;
};

template<typename... Ts> class SendAction : public Action<Ts...>, public Parented<EasywaveComponent> {
 public:
  TEMPLATABLE_VALUE(uint32_t, address)
  TEMPLATABLE_VALUE(std::string, button)
  TEMPLATABLE_VALUE(int, repeats)
  void play(const Ts &...x) override {
    this->parent_->send(this->address_.value(x...), parse_button(this->button_.value(x...)),
                        this->repeats_.value(x...));
  }
};

}  // namespace easywave
}  // namespace esphome
