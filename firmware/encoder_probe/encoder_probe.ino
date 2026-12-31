// Reader for the DRC SST short-stroke linear encoder (spring-loaded probe, A/B quadrature,
// RS-422 outputs), for an ESP32 with the Arduino core 3.x (ESP-IDF 5 pulse counter driver).
//
// PCNT counts both edges on A and B independently of serial polling. The SST data sheet
// gives 250 cycles/mm x 4 = 1000 counts/mm. Check against a known stroke on this probe.
//
// Wiring in docs/assembly.md. A+/A- and B+/B- feed two receive-only 3.3 V
// Waveshare 4777 boards. The S558 has no index, so ground GPIO25. Keep 5 V off the GPIOs.
//
// Serial, 115200 baud, one command per line, one answer line each:
//   ?            P <count> <mm> idx=<count at last index pulse or none>
//   r <ms>       R <median> <min> <max> <samples>   counts over <ms> (1 ms apart): a settled reading
//   z            Z 0                                 zero the count here
//   s <hz>       S on|off, then "S <ms> <count>" lines at <hz> (0 stops)
//   l <counts>   L <counts>   guard: "!LIMIT <count>" and LIMIT_PIN high once the count passes it
//   t <counts>   T <counts>   touch: armed at the current count; "!TOUCH <count>" and TOUCH_PIN
//                             high once pushed in <counts> further (0 disarms)
//   i            I encoder_probe 1 ...                 version and settings
//   v            V A=<0|1> B=<0|1>                    static input levels, sampled separately
//   check-ab     C <eight counts>                      USB-only bare board test, resets zero
// Counts rise as the probe is pushed in (see INVERT).
#include <Arduino.h>
#include "driver/gpio.h"
#include "driver/pulse_cnt.h"

static const int PIN_A = 32, PIN_B = 33;        // quadrature from the 3.3 V receiver
static const int PIN_Z = 25;                    // index (zero reference), optional
static const int TOUCH_PIN = 26;                // outputs, active high (to a host or a probe input)
static const int LIMIT_PIN = 27;
// The notes on this unit say channel B leads A as the probe is pushed in, which the counter
// below counts down: so INVERT is on. 'probe.py enc' shows it; if pushing in still counts down,
// set it false (or swap A and B).
static const bool INVERT = true;
static const int HIGH_LIMIT = 30000, LOW_LIMIT = -30000;   // hardware counter range; overflows accumulate

static pcnt_unit_handle_t unit = nullptr;
static volatile bool index_seen = false;         // set by the index pulse, read in loop()
static int32_t index_count = INT32_MIN;
static int32_t limit_at = INT32_MAX, touch_from = 0, touch_by = 0;
static bool limit_sent = false, touch_sent = false;
static uint32_t stream_ms = 0, last_stream = 0;
static String line;

static int32_t count_now() {
  int c = 0;
  ESP_ERROR_CHECK(pcnt_unit_get_count(unit, &c));
  return INVERT ? -c : c;
}

static void IRAM_ATTR on_index() {
  index_seen = true;      // the count is taken in loop(): exact enough for a slow reference move
}

static void setup_counter() {
  pcnt_unit_config_t cfg = {};
  cfg.high_limit = HIGH_LIMIT;
  cfg.low_limit = LOW_LIMIT;
  cfg.flags.accum_count = 1;                    // keep counting past the 16-bit range
  ESP_ERROR_CHECK(pcnt_new_unit(&cfg, &unit));
  pcnt_glitch_filter_config_t flt = {.max_glitch_ns = 500};
  ESP_ERROR_CHECK(pcnt_unit_set_glitch_filter(unit, &flt));
  // two channels, each counting one signal's edges in the direction the other's level gives
  pcnt_chan_config_t ca = {}, cb = {};
  ca.edge_gpio_num = PIN_A; ca.level_gpio_num = PIN_B;
  cb.edge_gpio_num = PIN_B; cb.level_gpio_num = PIN_A;
  pcnt_channel_handle_t ch_a, ch_b;
  ESP_ERROR_CHECK(pcnt_new_channel(unit, &ca, &ch_a));
  ESP_ERROR_CHECK(pcnt_new_channel(unit, &cb, &ch_b));
  ESP_ERROR_CHECK(pcnt_channel_set_edge_action(ch_a, PCNT_CHANNEL_EDGE_ACTION_DECREASE, PCNT_CHANNEL_EDGE_ACTION_INCREASE));
  ESP_ERROR_CHECK(pcnt_channel_set_level_action(ch_a, PCNT_CHANNEL_LEVEL_ACTION_KEEP, PCNT_CHANNEL_LEVEL_ACTION_INVERSE));
  ESP_ERROR_CHECK(pcnt_channel_set_edge_action(ch_b, PCNT_CHANNEL_EDGE_ACTION_INCREASE, PCNT_CHANNEL_EDGE_ACTION_DECREASE));
  ESP_ERROR_CHECK(pcnt_channel_set_level_action(ch_b, PCNT_CHANNEL_LEVEL_ACTION_KEEP, PCNT_CHANNEL_LEVEL_ACTION_INVERSE));
  // accumulation needs watch points at both limits
  ESP_ERROR_CHECK(pcnt_unit_add_watch_point(unit, HIGH_LIMIT));
  ESP_ERROR_CHECK(pcnt_unit_add_watch_point(unit, LOW_LIMIT));
  ESP_ERROR_CHECK(pcnt_unit_enable(unit));
  ESP_ERROR_CHECK(pcnt_unit_clear_count(unit));
  ESP_ERROR_CHECK(pcnt_unit_start(unit));
}

static int cmp_i32(const void *a, const void *b) {
  int32_t x = *(const int32_t *)a, y = *(const int32_t *)b;
  return (x > y) - (x < y);
}

static void settled(int ms) {
  static int32_t v[1000];
  int n = constrain(ms, 1, 1000);
  for (int i = 0; i < n; i++) { v[i] = count_now(); delay(1); }
  qsort(v, n, sizeof v[0], cmp_i32);
  Serial.printf("R %ld %ld %ld %d\n", (long)v[n / 2], (long)v[0], (long)v[n - 1], n);
}

static void clear_position() {
  ESP_ERROR_CHECK(pcnt_unit_clear_count(unit));
  index_seen = false;
  index_count = INT32_MIN;
}

// Bare DevKit only. Exercise the actual PCNT inputs using their weak pulls. Never drive
// an output onto either RO line. Start/end at the PCNT driver's idle pull-up state (11).
static void check_ab() {
  if (touch_by || limit_at != INT32_MAX || stream_ms) {
    Serial.println("E stop streaming and disarm touch and limit before check-ab");
    return;
  }
  const gpio_num_t a = (gpio_num_t)PIN_A, b = (gpio_num_t)PIN_B;
  const int states[] = {2, 0, 1, 3, 1, 0, 2, 3};  // B leads, then A leads
  int32_t counts[8];
  bool levels_ok = gpio_get_level(a) && gpio_get_level(b);
  clear_position();
  int previous = 3;
  for (int i = 0; i < 8; ++i) {
    int changed = states[i] ^ previous;
    ESP_ERROR_CHECK(gpio_set_pull_mode(changed == 2 ? a : b,
                        (states[i] & changed) ? GPIO_PULLUP_ONLY : GPIO_PULLDOWN_ONLY));
    delay(3);
    if (2 * gpio_get_level(a) + gpio_get_level(b) != states[i]) levels_ok = false;
    counts[i] = count_now();
    previous = states[i];
  }
  clear_position();
  if (!levels_ok) {
    Serial.println("E check-ab levels wrong, use a bare ESP32 with GPIO32/33 free");
    return;
  }
  Serial.print("C");
  for (int32_t n : counts) Serial.printf(" %ld", (long)n);
  Serial.println();
}

static void command(String s) {
  s.trim();
  if (!s.length()) return;
  char c = s[0];
  long arg = s.length() > 1 ? s.substring(1).toInt() : 0;
  if (s == "check-ab") {
    check_ab();
  } else if (s == "v") {
    Serial.printf("V A=%d B=%d\n", gpio_get_level((gpio_num_t)PIN_A), gpio_get_level((gpio_num_t)PIN_B));
  } else if (c == '?') {
    int32_t n = count_now();
    if (index_count == INT32_MIN) Serial.printf("P %ld %.3f idx=none\n", (long)n, n / 1000.0);
    else Serial.printf("P %ld %.3f idx=%ld\n", (long)n, n / 1000.0, (long)index_count);
  } else if (c == 'r') {
    settled(arg > 0 ? arg : 100);
  } else if (c == 'z') {
    clear_position();
    Serial.println("Z 0");
  } else if (c == 's') {
    stream_ms = arg > 0 ? max(1L, 1000L / arg) : 0;
    Serial.println(stream_ms ? "S on" : "S off");
  } else if (c == 'l') {
    limit_at = arg > 0 ? arg : INT32_MAX;
    limit_sent = false;
    digitalWrite(LIMIT_PIN, LOW);
    Serial.printf("L %ld\n", (long)arg);
  } else if (c == 't') {
    touch_from = count_now();
    touch_by = arg;
    touch_sent = false;
    digitalWrite(TOUCH_PIN, LOW);
    Serial.printf("T %ld\n", (long)arg);
  } else if (c == 'i') {
    Serial.printf("I encoder_probe 1 A=%d B=%d Z=%d invert=%d counts_per_mm=1000 check_ab=1\n", PIN_A, PIN_B, PIN_Z, INVERT);
  } else {
    Serial.printf("E unknown command '%s'\n", s.c_str());
  }
}

void setup() {
  Serial.begin(115200);
  pinMode(PIN_A, INPUT);
  pinMode(PIN_B, INPUT);
  pinMode(PIN_Z, INPUT_PULLDOWN);  // prevent false index events during the USB-only test
  pinMode(TOUCH_PIN, OUTPUT);
  pinMode(LIMIT_PIN, OUTPUT);
  digitalWrite(TOUCH_PIN, LOW);
  digitalWrite(LIMIT_PIN, LOW);
  setup_counter();
  attachInterrupt(digitalPinToInterrupt(PIN_Z), on_index, RISING);
  Serial.println("I encoder_probe 1 ready");
}

void loop() {
  while (Serial.available()) {
    char c = Serial.read();
    if (c == '\n' || c == '\r') { command(line); line = ""; }
    else if (line.length() < 40) line += c;
  }
  int32_t n = count_now();
  if (index_seen) { index_seen = false; index_count = n; }
  if (!limit_sent && n > limit_at) {
    digitalWrite(LIMIT_PIN, HIGH);
    Serial.printf("!LIMIT %ld\n", (long)n);
    limit_sent = true;
  }
  if (touch_by > 0 && !touch_sent && n - touch_from >= touch_by) {
    digitalWrite(TOUCH_PIN, HIGH);
    Serial.printf("!TOUCH %ld\n", (long)n);
    touch_sent = true;
  }
  if (stream_ms && millis() - last_stream >= stream_ms) {
    last_stream = millis();
    Serial.printf("S %lu %ld\n", (unsigned long)last_stream, (long)n);
  }
}
