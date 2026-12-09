// Copyright (C) 2026 BaronT808 – GPL-3.0
#pragma once

#include "esphome/core/defines.h"
#ifdef USE_SWITCH

#include "esphome/components/switch/switch.h"
#include "easywave.h"

namespace esphome {
namespace easywave {

// One of our own virtual transmitters. Easywave actuators do not report back,
// so the state shown is the last command sent.
class EasywaveSwitch : public switch_::Switch, public Parented<EasywaveComponent> {
 public:
  void set_channel(int channel) { this->channel_ = channel; }
  bool assumed_state() override { return true; }

 protected:
  void write_state(bool state) override {
    this->parent_->send_channel(this->channel_, state);
    this->publish_state(state);
  }
  int channel_{1};
};

}  // namespace easywave
}  // namespace esphome

#endif  // USE_SWITCH
