// Copyright (C) 2026 BaronT808 – GPL-3.0
#pragma once

#include "esphome/core/defines.h"
#ifdef USE_BUTTON

#include "esphome/components/button/button.h"
#include "easywave.h"

namespace esphome {
namespace easywave {

class EasywaveLearnButton : public button::Button, public Parented<EasywaveComponent> {
 public:
  void set_channel(int channel) { this->channel_ = channel; }

 protected:
  void press_action() override { this->parent_->learn_channel(this->channel_); }
  int channel_{1};
};

// Sends one button press of an own channel: operating modes "impulse" (1 button) and
// "universal" (buttons A, b, c, D as separate entities).
class EasywavePressButton : public button::Button, public Parented<EasywaveComponent> {
 public:
  void set_channel(int channel) { this->channel_ = channel; }
  void set_button(char button) { this->button_ = button; }

 protected:
  void press_action() override { this->parent_->send_channel_button(this->channel_, this->button_); }
  int channel_{1};
  char button_{'A'};
};

class EasywaveCalibrateButton : public button::Button, public Parented<EasywaveComponent> {
 protected:
  void press_action() override { this->parent_->start_calibration(); }
};

}  // namespace easywave
}  // namespace esphome

#endif  // USE_BUTTON
