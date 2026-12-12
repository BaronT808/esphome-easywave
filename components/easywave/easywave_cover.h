// Copyright (C) 2026 BaronT808 – GPL-3.0
#pragma once

#include "esphome/core/defines.h"
#ifdef USE_COVER

#include "esphome/components/cover/cover.h"
#include "easywave.h"

namespace esphome {
namespace easywave {

// One of our own virtual transmitters, used for a blind/shutter actuator.
// A = open, b = close, c = stop (only in mode up_stop_down). Easywave actuators do not report
// back, so the state shown is the last command sent; open and close always stay available.
class EasywaveCover : public cover::Cover, public Parented<EasywaveComponent>, public StateListener {
 public:
  void set_channel(int channel) { this->channel_ = channel; }
  void set_address(uint32_t address) { this->address_ = address; }
  void set_has_stop(bool has_stop) { this->has_stop_ = has_stop; }

  cover::CoverTraits get_traits() override {
    cover::CoverTraits traits;
    traits.set_is_assumed_state(true);
    traits.set_supports_stop(this->has_stop_);
    traits.set_supports_position(false);
    traits.set_supports_tilt(false);
    traits.set_supports_toggle(false);
    return traits;
  }

  // A hand transmitter listed under "listen:" was pressed
  void on_transmitter_press(char button) override {
    if (button == 'A') {
      this->position = cover::COVER_OPEN;
    } else if (button == 'B') {
      this->position = cover::COVER_CLOSED;
    } else if (button != 'C') {
      return;
    }
    this->current_operation = cover::COVER_OPERATION_IDLE;
    this->publish_state();
  }

 protected:
  void control(const cover::CoverCall &call) override {
    if (call.get_stop()) {
      if (this->has_stop_) this->parent_->send_target(this->channel_, this->address_, 'C');
      this->current_operation = cover::COVER_OPERATION_IDLE;
      this->publish_state();
      return;
    }
    auto pos = call.get_position();
    if (pos.has_value()) {
      bool open = *pos > 0.5f;
      this->parent_->send_target(this->channel_, this->address_, open ? 'A' : 'B');
      this->position = open ? cover::COVER_OPEN : cover::COVER_CLOSED;
      this->current_operation = cover::COVER_OPERATION_IDLE;
      this->publish_state();
    }
  }

  int channel_{0};  // own channel, or 0 = send as address_
  uint32_t address_{0};
  bool has_stop_{false};
};

}  // namespace easywave
}  // namespace esphome

#endif  // USE_COVER
