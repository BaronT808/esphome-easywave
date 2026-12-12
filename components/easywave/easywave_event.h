// Copyright (C) 2026 BaronT808 – GPL-3.0
#pragma once

#include "esphome/core/defines.h"
#ifdef USE_EVENT

#include "esphome/components/event/event.h"
#include "easywave.h"

namespace esphome {
namespace easywave {

// One hand transmitter as one entity: each button press is an event "A", "B", "C" or "D".
class EasywaveEvent : public event::Event, public StateListener {
 public:
  void set_report_release(bool report) { this->report_release_ = report; }

  void on_transmitter_press(char button) override {
    char type[2] = {button, 0};
    this->trigger(type);
  }
  // Only real button presses, so an automation that sends with the same address cannot loop
  bool follows_own_sends() const override { return false; }
  void on_transmitter_release(char /*button*/) override {
    if (this->report_release_) this->trigger("released");
  }

 protected:
  bool report_release_{false};
};

}  // namespace easywave
}  // namespace esphome

#endif  // USE_EVENT
