// PC tests for the Easywave protocol (components/easywave/protocol.h).
// Build: g++ -O2 -std=c++17 -Wall -Wextra -I components tools/test_protocol.cpp -o test_protocol
// Optional: ./test_protocol <capture.txt>  – one recording per line, comma-separated µs values
#include "easywave/protocol.h"

#include <cstdio>
#include <fstream>
#include <random>
#include <sstream>

using namespace esphome::easywave;

static int failures = 0;
#define CHECK(cond, ...)                 \
  do {                                   \
    if (!(cond)) {                       \
      failures++;                        \
      printf("FEHLER/FAIL: " __VA_ARGS__); \
      printf("\n");                      \
    }                                    \
  } while (0)

// Telegram -> pulse list as the receiver sees it; bias = how much longer a high chip is than a low chip
static std::vector<int32_t> to_pulses(const std::string &f, int bias, double jitter, std::mt19937 &rng) {
  std::vector<int> chips{1};
  for (char b : f) {
    chips.push_back(b == '1');
    chips.push_back(b != '1');
  }
  std::vector<int32_t> out;
  for (int c : chips) {
    int s = c ? 1 : -1;
    if (!out.empty() && (out.back() > 0) == (s > 0))
      out.back() += s * (int) CHIP_US;
    else
      out.push_back(s * (int) CHIP_US);
  }
  std::normal_distribution<double> j(0, jitter);
  for (auto &v : out) {
    int n = std::abs(v) / (int) CHIP_US;
    v += bias * n / 2 + (int) j(rng);  // highs get longer, lows shorter
  }
  out.push_back(-(int32_t) GAP_US);
  return out;
}

int main(int argc, char **argv) {
  std::mt19937 rng(42);

  // 1) Reference frames recorded from a real Eldat RX09 hand transmitter
  //    (checksum table incl. bit 8 verified with these).
  const uint32_t addr = 0x3e2e50;
  CHECK(encode(addr, 'A') == "11111000101110010100001011000111", "encode A");
  CHECK(encode(addr, 'B') == "11111000101110010100000011111101", "encode b");

  // 2) Own channel addresses: stable, unique, valid checksum, and the same as gateway v13
  CHECK(channel_address(fnv1a((const uint8_t *) "\x3c\x0d\x0d\x42\x04\x88", 6), 1) == 0x262ac0, "address ch1");
  CHECK(channel_address(fnv1a((const uint8_t *) "\x3c\x0d\x0d\x42\x04\x88", 6), 2) == 0x262ac1, "address ch2");
  for (uint32_t seed : {0u, 0xffffffffu, 0x12345678u, 0xdeadbeefu}) {
    for (int ch = 1; ch <= MAX_CHANNELS; ch++) {
      uint32_t a = channel_address(seed, ch);
      for (int other = 1; other < ch; other++) CHECK(channel_address(seed, other) != a, "address collision");
      for (char btn : {'A', 'B'}) {
        std::string f = encode(a, btn);
        CHECK(f.size() == 32, "own address %06x has unknown checksum", (unsigned) a);
        auto d = decode(to_pulses(f, 0, 0, rng));
        CHECK(d.size() == 1 && d[0].bits == f && d[0].checksum_ok && d[0].address() == a && d[0].button() == btn,
              "own telegram %06x %c not decoded", (unsigned) a, btn);
      }
    }
  }

  // 3) Decoding with frequency error (bias up to ±120 µs), jitter and noise in front
  int found = 0, n = 500;
  std::uniform_int_distribution<int> noise(60, 3000), sign(0, 1);
  for (int t = 0; t < n; t++) {
    std::vector<int32_t> x;
    for (int k = 0; k < 20; k++) x.push_back((sign(rng) ? 1 : -1) * noise(rng));
    x.push_back(-6000);
    auto p = to_pulses(encode(addr, 'B'), (t % 5 - 2) * 60, 40, rng);
    x.insert(x.end(), p.begin(), p.end());
    for (auto &f : decode(x))
      if (f.checksum_ok && f.address() == addr && f.button() == 'B') {
        found++;
        break;
      }
  }
  printf("Mit Störungen erkannt / decoded with noise: %d/%d\n", found, n);
  CHECK(found >= n * 95 / 100, "too few telegrams decoded with noise");

  // 4) Pure noise must never produce a telegram with a valid checksum
  int false_ok = 0;
  for (int t = 0; t < 20000; t++) {
    std::vector<int32_t> x;
    int s = 1;
    for (int k = 0; k < 200; k++, s = -s) x.push_back(s * noise(rng));
    for (auto &f : decode(x))
      if (f.checksum_known && f.checksum_ok) false_ok++;
  }
  printf("Fehlalarme in Rauschen / false telegrams in noise: %d\n", false_ok);
  CHECK(false_ok == 0, "false telegram in noise");

  // 5) Calibration: asymmetry falls about 5 µs per kHz; the fit must find the true offset
  for (float truth : {-40.0f, 0.0f, 37.0f, 73.0f}) {
    CalibrationFit fit;
    for (int pass = 0; pass < 4; pass++)
      for (int st = 0; st < 31; st++) {
        float off = -150 + 10 * st;
        if (std::fabs(off - truth) > 18) continue;
        auto p = to_pulses(encode(addr, 'B'), (int) std::lround(-5.0f * (off - truth)), 25, rng);
        float a;
        if (asymmetry(p, &a)) fit.add(off, a);
      }
    float r = 0, k = 0, lo = 0, hi = 0;
    CHECK(fit.solve(&r, &k, &lo, &hi), "calibration without result");
    printf("Kalibrierung / calibration: wahr/true %+.0f kHz -> %+.0f kHz (%.1f µs/kHz)\n", truth, r, k);
    CHECK(std::fabs(r - truth) <= 3, "calibration off by more than 3 kHz");
  }
  CalibrationFit empty;
  float r = 0, k = 0, lo = 0, hi = 0;
  CHECK(!empty.solve(&r, &k, &lo, &hi), "calibration must fail without telegrams");

  // 6) Optional: real recordings
  if (argc > 1) {
    std::ifstream in(argv[1]);
    std::string line;
    int lines = 0, ok = 0;
    while (std::getline(in, line)) {
      std::vector<int32_t> x;
      std::stringstream ss(line.substr(line.find(':') == std::string::npos ? 0 : line.rfind(':') + 1));
      std::string v;
      while (std::getline(ss, v, ','))
        if (v.find_first_of("0123456789") != std::string::npos) x.push_back(std::atoi(v.c_str()));
      x.push_back(-(int32_t) GAP_US);
      lines++;
      for (auto &f : decode(x))
        if (f.checksum_ok) {
          ok++;
          break;
        }
    }
    printf("Aufnahmen / recordings: %d/%d erkannt / decoded\n", ok, lines);
    CHECK(ok >= lines * 95 / 100, "too few real recordings decoded");
  }

  // Press / release
  {
    PressTracker t;
    std::string rel;
    std::string a = encode(addr, 'A'), b = encode(addr, 'B');
    CHECK(t.frame(a, 1000, &rel) && rel.empty(), "first telegram = new press");
    CHECK(!t.frame(a, 1040, &rel) && rel.empty(), "repeat while held = no new press");
    CHECK(!t.poll(1300, &rel), "no release while held");
    CHECK(t.poll(1440, &rel) && rel == a, "release after gap");
    CHECK(!t.poll(1500, &rel), "release only once");
    CHECK(t.frame(a, 1600, &rel) && rel.empty(), "press again after release");
    CHECK(t.frame(b, 1640, &rel) && rel == a, "other button releases the first");
    CHECK(t.poll(2100, &rel) && rel == b, "second button released");
    CHECK(bits_address(b) == addr && bits_button(b) == 'B', "bits_address / bits_button");
  }


  // Sending limits: 0 or negative = default, never more than MAX_REPEATS
  CHECK(effective_repeats(0, 10) == 10, "repeats 0 = default");
  CHECK(effective_repeats(-5, 10) == 10, "negative repeats = default");
  CHECK(effective_repeats(80, 10) == 80, "teach-in repeats unchanged");
  CHECK(effective_repeats(300, 10) == 300, "300 allowed (dimming)");
  CHECK(effective_repeats(301, 10) == MAX_REPEATS, "301 limited");
  CHECK(effective_repeats(2000000000, 10) == MAX_REPEATS, "huge value limited");
  CHECK(effective_repeats(0, 0) == 1, "at least one telegram");
  // Button input: only exactly one of A-D (any case)
  CHECK(parse_button("A") == 'A' && parse_button("b") == 'B' && parse_button("c") == 'C' && parse_button("D") == 'D',
        "valid buttons");
  CHECK(parse_button("") == 0, "empty button rejected");
  CHECK(parse_button("E") == 0, "E rejected (was sent as B)");
  CHECK(parse_button("Hallo") == 0, "word rejected (was sent as B)");
  CHECK(parse_button("Auf") == 0, "word starting with A rejected");
  CHECK(MAX_REPEATS == 300 && MAX_QUEUED_JOBS == 64, "limits");

  printf(failures ? "\n%d Fehler / failures\n" : "\nAlle Tests bestanden / all tests passed\n", failures);
  return failures ? 1 : 0;
}
