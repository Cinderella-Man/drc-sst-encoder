# From the plunger to the display

[Home](../README.md) · [Hardware](assembly.md) · [Software](software.md) · [Sketch](../firmware/encoder_probe/encoder_probe.ino)

## Signal path

1. The incremental encoder generates two channels, A and B. Each has a positive and complementary negative line. The [UA9638](https://www.ti.com/lit/ds/symlink/ua9638.pdf#page=3) sends the difference along a twisted pair. The sign of that difference changes as the tip moves.
2. On M1 the screws marked **A** and **B** accept **A+ and A−**. On M2 those same labels accept **B+ and B−**. Each [SP3485](https://www.maxlinear.com/ds/sp3485.pdf) is held in receive mode. RO is a 3.3 V logic output. The modules carry raw transitions. There are no Modbus packets or serial addresses on the encoder cable.
3. GPIO32 and GPIO33 feed two channels of one [ESP32 pulse counter](https://docs.espressif.com/projects/esp-idf/en/stable/esp32/api-reference/peripherals/pcnt.html). Each edge on one channel adds or subtracts one depending on the level of the other channel. A 500 ns hardware glitch filter is configured. Watch points at ±30,000 let the driver accumulate past the hardware range.
4. The [series data sheet](https://novanta.com/robotics-automation/wp-content/uploads/sites/3/2019/05/LP-Data_Sheet-Packaged_DRC-SST.pdf#page=2) gives B leading A on inward movement. In AB order an ideal cycle is `00 → 01 → 11 → 10 → 00`. Any state can be the starting point. The sketch applies `INVERT = true` to display compression as positive. Reverse travel reverses the order.
5. The N option gives **250 cycles/mm × 4 transitions = 1,000 counts/mm** nominal. Divide signed counts by 1,000 to display millimetres. For example, +1,250 counts gives +1.250 mm. A one-count increment represents 1 µm of nominal resolution. Accuracy depends on scale, alignment, compliance and the reference.
6. USB serial transports readings from the counter. Polling samples position and can miss the peak of a brief press. Counting takes place independently of polling. The probe has no absolute position or index here. Re-establish a physical zero after power loss, reset or reopening the port.

## Serial commands

115200 baud, 8 data bits, no parity, one stop bit. Use newline-terminated ASCII. One client at a time. Close the desktop app before using a terminal. The firmware prints `I encoder_probe 1 ready` after boot. Send `i` to obtain the full identity and settings.

| Request | Example reply | Interpretation |
|---|---|---|
| `i` | `I encoder_probe 1 A=32 B=33 Z=25 invert=1 counts_per_mm=1000 check_ab=1` | Firmware, pins, sign, scale, self-test capability |
| `?` | `P 1000 1.000 idx=none` | Signed count, nominal mm and last index |
| `v` | `V A=1 B=0` | Two logic levels sampled separately |
| `r 100` | `R 1000 999 1001 100` | Median, minimum, maximum, sample count |
| `z` | `Z 0` | Clear position and index at the current point |
| `check-ab` | `C 1 2 3 4 3 2 1 0` | Bare ESP32 only. Changes input pulls and clears position. Never run on the assembled reader. |

For `r N` the sketch takes N readings with a 1 ms delay per iteration, sorts the counts and selects element `N / 2` using zero-based integer division. This is the upper middle for even N. Valid positive sizes are limited to 1,000. Missing or nonpositive arguments select 100. Spread equals maximum minus minimum. A moving probe can have a large spread even with clean signals.

### Optional firmware functions

No extra outputs are connected in this build. Leave these functions disabled for normal reading. They have no machine safety role.

| Request | Effect |
|---|---|
| `s N` | Enable periodic `S <ms> <count>` reports at the requested nominal frequency in Hz. `s 0` stops. |
| `l N` | For positive N, set GPIO27 and send `!LIMIT` once when the count exceeds N. `l 0` disarms and clears the output. |
| `t N` | Arm at the present count. Set GPIO26 and send `!TOUCH` when compression increases by at least N counts. `t 0` disarms and clears the output. |

The counter continues during a sample window. Software handling of optional events can wait until the window ends. `z` alone does not disarm these features. A host should stop on alarms, unexpected reset messages or `E` error lines.

## Data files

| Producer | Columns | Use |
|---|---|---|
| Desktop **Save CSV** | `source,elapsed_s,counts,mm` | Visible history only, relative to its first point. Hold first to freeze. |
| `scripts/trace.py record --monitor` | `row,median,min,max,samples` | 50-sample windows as in the hardware retest. These have no A/B or separate position snapshots. |
| `probe.py enc --csv` | `sample,counts,mm,spread_counts` | Continuous 100-sample medians from one session |
| `scripts/trace.py record` | `row,stage,A,B,count,median,min,max,samples,index` | Diagnostic windows compatible with `scripts/trace.py replay` |

Diagnostic rows start at 1. A and B come from `v`, then `?` gives count and index, then `r 100` on the first row or `r 60` afterwards gives window statistics. The three commands observe different instants. During motion the earlier count can lie outside the later window. Never reconstruct individual quadrature edges from this CSV.

The two supplied diagnostic captures retain the recorded values. Stage names use English. `start` and `motion` identify recording phases, including idle time. New recordings use `manual`. There is no wall clock in this format. Compare the final offset only to the initial reading in the same uninterrupted reference frame.
