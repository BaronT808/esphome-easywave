// Easywave radio protocol: decoding, encoding, channel addresses, calibration fit.
// Plain C++ without ESPHome dependencies, so it can be tested on a PC (tools/test_protocol.cpp).
// Copyright (C) 2026 BaronT808 – GPL-3.0
#pragma once

#include <cmath>
#include <cstdint>
#include <cstdlib>
#include <string>
#include <vector>

namespace esphome {
namespace easywave {

// Timing: one Manchester half-bit ("chip") lasts 490 µs, one telegram = lead chip + 32 bits,
// repeats are separated by a 4970 µs gap. 1 = high->low, 0 = low->high.
static const uint32_t CHIP_US = 490;
static const uint32_t GAP_US = 4970;
// Telegrams sent back to back in one go without switching the radio back to receiving. Receivers
// such as the Eldat RCJ01 ignore telegrams that each start right after the transmitter switched on.
// 10 telegrams = about 0.4 s, the same as the tested YAML version v12.
static const int TX_BURST = 10;

// Limits for sending, so a wrong value (e.g. from a Home Assistant action) cannot keep the
// transmitter busy for hours: at most 300 telegrams per command (about 11 s, long enough to dim) and at most
// 64 commands waiting in the queue.
static const int MAX_REPEATS = 300;
static const size_t MAX_QUEUED_JOBS = 64;

// Button from user input: exactly one character A, B, C or D (any case) -> 'A'..'D', else 0.
inline char parse_button(const std::string &s) {
  if (s.size() != 1) return 0;
  switch (s[0]) {
    case 'A': case 'a': return 'A';
    case 'B': case 'b': return 'B';
    case 'C': case 'c': return 'C';
    case 'D': case 'd': return 'D';
    default: return 0;
  }
}

// Telegrams to send for one command: 0 or less = the configured default, more than
// MAX_REPEATS = MAX_REPEATS.
inline int effective_repeats(int requested, int fallback) {
  int n = requested > 0 ? requested : fallback;
  if (n < 1) n = 1;
  return n > MAX_REPEATS ? MAX_REPEATS : n;
}

struct Frame {
  std::string bits;        // 32 characters '0'/'1'
  bool checksum_known;     // false: address uses bits whose checksum contribution is unknown
  bool checksum_ok;
  uint32_t address() const;
  char button() const;
};

// Checksum: 7 bits (positions 24..30) are linear in the 24 data bits. Reference frame and
// per-bit contributions taken from github.com/whitewhidow/easywave-tool; bit 8 measured by us.
// 0xFF = contribution unknown (bits 6, 7, 10).
static const char *const CHECKSUM_BASE = "1101010001100011110110101010101";
static const uint8_t CHECKSUM_TABLE[24] = {0x60, 0x30, 0x18, 0x0C, 0x06, 0x03, 0xFF, 0xFF,
                                           0x64, 0x75, 0xFF, 0x5A, 0x2D, 0x16, 0x4C, 0x26,
                                           0x13, 0x09, 0x43, 0x66, 0x74, 0x3A, 0x1D, 0x0E};

// Returns the 7 checksum bits, or -1 if they cannot be computed for these data bits.
inline int checksum(const std::string &data24) {
  int v = 0x55;
  for (int p = 0; p < 24; p++) {
    if (data24[p] == CHECKSUM_BASE[p]) continue;
    if (CHECKSUM_TABLE[p] == 0xFF) return -1;
    v ^= CHECKSUM_TABLE[p];
  }
  return v;
}

inline bool control_bit(const std::string &b) { return (b[23] == '0') != (b[21] == '1'); }

// Build a complete 32-bit telegram. button: 'A', 'B', 'C' or 'D'. Returns "" if the
// checksum is unknown for this address.
inline std::string encode(uint32_t address, char button) {
  std::string b;
  for (int i = 21; i >= 0; i--) b += ((address >> i) & 1) ? '1' : '0';
  switch (button) {
    case 'A': case 'a': b += "10"; break;
    case 'C': case 'c': b += "11"; break;
    case 'D': case 'd': b += "01"; break;
    default: b += "00"; break;  // B
  }
  int v = checksum(b);
  if (v < 0) return "";
  for (int p = 6; p >= 0; p--) b += ((v >> p) & 1) ? '1' : '0';
  b += control_bit(b) ? '1' : '0';
  return b;
}

// Address for one of our own virtual transmitters. seed = hash of the ESP's MAC address, so
// every gateway has its own addresses. Bits 6, 7 = 0 and bit 10 = 1 stay fixed (known checksum),
// bits 18..21 carry the channel (1..16), the remaining 15 bits come from the seed.
static const int MAX_CHANNELS = 16;
inline uint32_t channel_address(uint32_t seed, int channel) {
  static const int SEED_BITS[15] = {0, 1, 2, 3, 4, 5, 8, 9, 11, 12, 13, 14, 15, 16, 17};
  char a[22];
  for (int i = 0; i < 22; i++) a[i] = '0';
  a[10] = '1';
  for (int i = 0; i < 15; i++) a[SEED_BITS[i]] = ((seed >> i) & 1) ? '1' : '0';
  int c = channel - 1;
  for (int i = 0; i < 4; i++) a[18 + i] = ((c >> (3 - i)) & 1) ? '1' : '0';
  uint32_t v = 0;
  for (int i = 0; i < 22; i++) v = (v << 1) | (a[i] == '1');
  return v;
}

inline uint32_t fnv1a(const uint8_t *data, size_t len) {
  uint32_t h = 2166136261u;
  for (size_t i = 0; i < len; i++) {
    h ^= data[i];
    h *= 16777619u;
  }
  return h;
}

// Decode all telegrams contained in one recording (positive = high, negative = low, in µs).
inline std::vector<Frame> decode(const std::vector<int32_t> &x) {
  // 1) split pulses into chips; 2 marks a break (pulse that fits no chip length)
  std::vector<uint8_t> c;
  c.reserve(x.size() * 2 + 4);
  for (int32_t d : x) {
    int32_t a = d < 0 ? -d : d;
    uint8_t lv = d > 0 ? 1 : 0;
    int n = (a >= 250 && a < 735) ? 1 : (a >= 735 && a < 1250) ? 2 : 0;
    if (n == 0) {  // too long: gap or noise. Keep one chip at each edge, break in between
      c.push_back(lv);
      c.push_back(2);
      c.push_back(lv);
      continue;
    }
    for (int k = 0; k < n; k++) c.push_back(lv);
  }
  // 2) look for lead chip + 64 valid Manchester chips
  std::vector<Frame> out;
  size_t s = 0;
  while (s + 65 <= c.size()) {
    if (c[s] != 1) {
      s++;
      continue;
    }
    std::string b;
    bool ok = true;
    for (int i = 0; i < 32 && ok; i++) {
      uint8_t h = c[s + 1 + 2 * i], l = c[s + 2 + 2 * i];
      if (h == 1 && l == 0)
        b += '1';
      else if (h == 0 && l == 1)
        b += '0';
      else
        ok = false;
    }
    if (ok) ok = (b[31] == '1') == control_bit(b);
    if (!ok) {
      s++;
      continue;
    }
    Frame f{b, true, false};
    int v = checksum(b.substr(0, 24));
    if (v < 0) {
      f.checksum_known = false;
    } else {
      int got = 0;
      for (int p = 24; p < 31; p++) got = (got << 1) | (b[p] == '1');
      f.checksum_ok = (got == v);
    }
    out.push_back(f);
    s += 65;
  }
  return out;
}

// Mean length of high chips minus low chips (µs) over the longest Easywave-like run.
// About -5 µs per kHz of frequency error; 0 = receiver exactly on the transmitter frequency.
inline bool asymmetry(const std::vector<int32_t> &x, float *result) {
  size_t bs = 0, bl = 0, cs = 0, cl = 0;
  for (size_t i = 0; i < x.size(); i++) {
    int32_t a = std::abs(x[i]);
    if (a >= 250 && a < 1250) {
      if (cl == 0) cs = i;
      cl++;
      if (cl > bl) {
        bl = cl;
        bs = cs;
      }
    } else {
      cl = 0;
    }
  }
  float sh = 0, sl = 0;
  int nh = 0, nl = 0;
  for (size_t i = bs; i < bs + bl; i++) {
    int32_t d = x[i], a = std::abs(d);
    float u = a < 735 ? a : a / 2.0f;
    if (d > 0) {
      sh += u;
      nh++;
    } else {
      sl += u;
      nl++;
    }
  }
  if (nh < 20 || nl < 20) return false;
  *result = sh / nh - sl / nl;
  return true;
}

// Press / release detection. A held transmitter button repeats its telegram every ~40 ms; a gap of
// more than RELEASE_MS (or another telegram) means the button was released.
struct PressTracker {
  static const uint32_t RELEASE_MS = 400;
  std::string bits;  // telegram of the button currently pressed, "" = none
  uint32_t last_ms{0};

  // Feed one valid telegram. Returns true if it is a new press (false = same button still held).
  // If another button was still pressed, its telegram is returned in *released.
  bool frame(const std::string &b, uint32_t now, std::string *released) {
    released->clear();
    bool held = !this->bits.empty() && b == this->bits && now - this->last_ms < RELEASE_MS;
    if (!held && !this->bits.empty()) *released = this->bits;
    this->bits = b;
    this->last_ms = now;
    return !held;
  }
  // Call regularly. Returns true (and the released telegram) once the button is no longer held.
  bool poll(uint32_t now, std::string *released) {
    if (this->bits.empty() || now - this->last_ms < RELEASE_MS) return false;
    *released = this->bits;
    this->bits.clear();
    return true;
  }
};

// Bits of a telegram -> address and button, without checks (for telegrams that were already decoded).
inline uint32_t bits_address(const std::string &b) {
  uint32_t a = 0;
  for (int i = 0; i < 22; i++) a = (a << 1) | (b[i] == '1');
  return a;
}
inline char bits_button(const std::string &b) {
  if (b[22] == '1') return b[23] == '1' ? 'C' : 'A';
  return b[23] == '1' ? 'D' : 'B';
}

inline uint32_t Frame::address() const { return bits_address(bits); }
// A = 10, B = 00, C = 11, D = 01
inline char Frame::button() const { return bits_button(bits); }

// Straight line through (frequency offset kHz, asymmetry µs); result = offset where asymmetry is 0.
struct CalibrationFit {
  std::vector<float> f, b;
  void clear() {
    f.clear();
    b.clear();
  }
  void add(float offset_khz, float asym_us) {
    f.push_back(offset_khz);
    b.push_back(asym_us);
  }
  size_t size() const { return f.size(); }
  // Returns false if there are too few points. min/max = range where telegrams were heard.
  bool solve(float *result, float *slope, float *fmin, float *fmax) const {
    size_t n = f.size();
    if (n < 3) return false;
    float lo = f[0], hi = f[0], sf = 0, sb = 0;
    for (size_t i = 0; i < n; i++) {
      sf += f[i];
      sb += b[i];
      if (f[i] < lo) lo = f[i];
      if (f[i] > hi) hi = f[i];
    }
    float mf = sf / n, mb = sb / n, sxy = 0, sxx = 0;
    for (size_t i = 0; i < n; i++) {
      sxy += (f[i] - mf) * (b[i] - mb);
      sxx += (f[i] - mf) * (f[i] - mf);
    }
    float r = mf;  // fallback: middle of the range where telegrams were heard
    float k = 0;
    if (sxx > 0) {
      k = sxy / sxx;
      float zero = mf - mb / k;
      if (k < -1.0f && zero > lo - 20 && zero < hi + 20) r = zero;
    }
    *result = std::round(r);
    *slope = k;
    *fmin = lo;
    *fmax = hi;
    return true;
  }
};

}  // namespace easywave
}  // namespace esphome
