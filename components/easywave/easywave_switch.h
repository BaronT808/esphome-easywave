// Copyright (C) 2026 BaronT808 – GPL-3.0
#pragma once

#include "esphome/core/defines.h"
#ifdef USE_SWITCH

#include "esphome/core/component.h"
#include "esphome/components/switch/switch.h"
#include "easywave.h"

namespace esphome {
namespace easywave {

// One of our own virtual transmitters (operating mode ON/OFF: A = on, b = off).
// Easywave actuators do not report back, so the state shown is the last command sent, or the last
// button pressed on a hand transmitter listed under "listen:".
class EasywaveSwitch : public switch_::Switch,
                       public Component,
                       public Parented<EasywaveComponent>,
                       public StateListener {
 public:
  void set_channel(int channel) { this->channel_ = channel; }
  void set_address(uint32_t address) { this->address_ = address; }
  void set_repeat_interval(uint32_t ms) { this->repeat_interval_ = ms; }
  bool assumed_state() override { return true; }

  void setup() override {
    // restore_mode (default DISABLED): e.g. RESTORE_DEFAULT_OFF sends the stored state after a restart
    auto initial = this->get_initial_state_with_restore_mode();
    if (initial.has_value()) this->write_state(*initial);
    // Heating mode: send the last state again regularly, so a lost telegram does not stay wrong for long
    if (this->repeat_interval_ > 0) {
      this->set_interval("repeat", this->repeat_interval_, [this]() {
        if (this->sent_) this->parent_->send_target(this->channel_, this->address_, this->state ? 'A' : 'B');
      });
    }
  }

  void on_transmitter_press(char button) override {
    if (button == 'A') {
      this->publish_state(true);
    } else if (button == 'B') {
      this->publish_state(false);
    } else {
      return;
    }
    this->sent_ = true;  // state is known now, also for repeat_interval
  }

 protected:
  void write_state(bool state) override {
    this->parent_->send_target(this->channel_, this->address_, state ? 'A' : 'B');
    this->sent_ = true;
    this->publish_state(state);
  }
  int channel_{0};  // own channel, or 0 = send as address_
  uint32_t address_{0};
  uint32_t repeat_interval_{0};
  bool sent_{false};
};

}  // namespace easywave
}  // namespace esphome

#endif  // USE_SWITCH
