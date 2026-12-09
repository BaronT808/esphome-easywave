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

class EasywaveCalibrateButton : public button::Button, public Parented<EasywaveComponent> {
 protected:
  void press_action() override { this->parent_->start_calibration(); }
};

}  // namespace easywave
}  // namespace esphome

#endif  // USE_BUTTON
