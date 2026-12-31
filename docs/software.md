# Linux setup and first reading

[Home](../README.md) · [Hardware](assembly.md) · [USB problems](troubleshooting.md) · [Protocol](protocol.md)

Use Python 3.10+ and Bash. Examples assume Ubuntu or Debian. Run commands from the **repository root**. Keep the ESP32 separate from other hardware for the first programming and counter test. For a reader that is already assembled and flashed, skip to [find the port](#identify-the-port) and [live readings](#live-readings).

```bash
sudo apt update
sudo apt install git python3 python3-serial python3-gi python3-gi-cairo gir1.2-gtk-3.0 python3-venv acl usbutils
```

If you only need the terminal, Python with pySerial 3.5 is enough for USB. For a Python virtual environment, install with `python -m pip install -r requirements.txt`. Run the graphical monitor with system Python so it can find GTK.

## Prepare a bare board

### Identify the port

[Compare the device lists](https://docs.espressif.com/projects/esp-idf/en/stable/esp32/get-started/establish-serial-connection.html)
before and after plugging in the DevKit. These commands do not open serial ports.

```bash
python3 -m serial.tools.list_ports -v 'ttyUSB|ttyACM'
ls -l /dev/serial/by-id/ /dev/serial/by-path/
```

Use the newly appearing device. If possible use its full by-id link, or by-path
if the adapters share an ID. **Never guess from USB0 or USB1.** The CNC may also
use a USB serial adapter. For example, only if the ESP32 appeared as ttyUSB1, set

```bash
PORT=/dev/ttyUSB1
ls -lL "$PORT"
```

If access is denied, check the permissions on the resolved device. For temporary access to this one verified port, run

```bash
sudo setfacl -m "u:$(id -un):rw" "$PORT"
test -r "$PORT" && test -w "$PORT" && echo 'Read and write enabled'
```

Repeat after reconnecting if needed. A new USB connection can create a new device node. See [Arduino's Linux access guide](https://support.arduino.cc/hc/en-us/articles/360016495679-Fix-port-access-on-Linux) for a persistent group option. Close any other monitor using that port. DevKits may [reset when the port opens](https://docs.espressif.com/projects/esptool/en/latest/esp32/advanced-topics/boot-mode-selection.html).

### Save the original flash

For the **classic 4 MB ESP32** only. The backup script uses [esptool's read and verify commands](https://docs.espressif.com/projects/esptool/en/latest/esp32/esptool/basic-commands.html). The board may reboot. No probe, receiver or controller should be attached.

```bash
python3 -m venv .venv
.venv/bin/python -m pip install esptool==5.3.1 pyserial==3.5
(source .venv/bin/activate && scripts/backup.sh "$PORT")
```

The script checks for 4 MB, reads 4,194,304 bytes, compares them with flash and creates a checksum. The final message must be **Backup verified**. Keep the printed folder under your private data directory. It can contain credentials and device identifiers. A raw flash copy does not save hardware fuses. Stop if the chip, size or protection settings differ or verification fails. Do not rely on an unverified backup.

### Build and load the sketch once

Install [Arduino CLI](https://docs.arduino.cc/arduino-cli/installation/) on your PATH. The build was checked with CLI 1.6.1 and Espressif core **3.3.13**. The first command installs that core in your Arduino environment and may replace another version. The build requires internet for the initial tool downloads.

```bash
arduino-cli version
scripts/firmware.sh install
scripts/firmware.sh build
```

This creates local images under `build/`. No port is opened by the build. With the verified port and a good backup, **upload replaces the program on that ESP32**. Read the port at the prompt and type `FLASH` only to proceed.

```bash
scripts/firmware.sh upload "$PORT"
```

Alternatively install [esp32 by Espressif](https://docs.espressif.com/projects/arduino-esp32/en/latest/installing.html) version 3.3.13 in Arduino IDE. Open [encoder_probe.ino](../firmware/encoder_probe/encoder_probe.ino), select **ESP32 Dev Module**, 4 MB and the verified port. Click Upload. Close Serial Monitor afterwards. Both methods target the original ESP32 family, excluding C3, S2 and S3. Changing the probe does not require reflashing.

### Test the bare ESP32

With only USB connected and **nothing on GPIO32 or GPIO33**, run

```bash
python3 probe.py enc --enc "$PORT" --check-esp32
```

Expected with this sketch, including the default direction setting

```text
I encoder_probe 1 A=32 B=33 Z=25 invert=1 counts_per_mm=1000 check_ab=1
C 1 2 3 4 3 2 1 0
PASS: USB and ESP32 counter only. Receivers and encoder still untested.
```

The test changes weak [internal pull resistors](https://docs.espressif.com/projects/esp-idf/en/stable/esp32/api-reference/peripherals/gpio.html)
on the two inputs. The [hardware counter](https://docs.espressif.com/projects/esp-idf/en/stable/esp32/api-reference/peripherals/pcnt.html)
must follow one complete cycle each way. It returns to zero. A missing reply means
check the port, sketch and USB connection. A wrong sequence means stop and check the
bare board before assembling the reader. The demo and this test cannot validate the probe.

Disconnect USB now. [Make the cable, wire the reader and perform the power checks](assembly.md). **Never run `--check-esp32` with the receivers attached.** It manipulates the inputs and clears position.

## Live readings

For the USB-only stage on an assembled reader, or a stationary check during a verified powered session, run

```bash
/usr/bin/python3 probe.py enc --enc "$PORT" --once
```

Read the identity, `P`, `V` and `R` lines. The first line must match the settings shown above. A fixed A/B state is normal at rest. A power LED or a single snapshot cannot prove that the probe works. Opening successive sessions may reset the counter. Use **one continuous session** for movement.

**Complete the [loaded supply checks](assembly.md#first-power) before moving the tip.** Place the body on a stable support. Keep the tip aligned with the applied force and leave travel in reserve.

Use USB to power the reader first, then the separate current-limited encoder supply.
Hold the probe still at a repeatable reference. Use **USB device** in the
[desktop monitor](#desktop-monitor) or start a single terminal session.

```bash
mkdir -p measurements
/usr/bin/python3 probe.py enc --enc "$PORT" --zero --csv measurements/first-press.csv
```

Gently press the tip straight in, hold, then release slowly. Use Ctrl+C to stop.
Skip `--csv measurements/first-press.csv` for display only. Each log needs a new filename.
Examples after zeroing, while held still, assuming the nominal scale

| Movement from zero | Expected display |
|---|---|
| At reference | `+0.000 mm  (+0 counts, spread 0)` |
| 0.1 mm in | `+0.100 mm  (+100 counts, spread 0)` |
| 1 mm in | `+1.000 mm  (+1000 counts, spread 0)` |
| Back at reference | Close to zero again |

The displayed position is the median of 100 samples. Spread is the largest minus
the smallest reading in that window, in counts. It normally grows during movement.
Check repeatability at rest and over several returns. A 1 µm step is resolution.
Check accuracy separately with a known displacement and a rigid fixture.

## Reference check

With the machine disabled, use two repeatable stops on a rigid fixture. If
the second stop compresses the probe by an independently measured 1.000 mm, run

```bash
/usr/bin/python3 probe.py enc --enc "$PORT" --reference-mm 1.000
```

At each prompt, hold the probe still against the indicated stop and press Enter.
The reader compares three round trips with the nominal 1000 counts/mm. It measures
each press from the preceding start and each return against the original start.
The check stops on reversed or absent counts or a spread above three counts at rest.
This spread threshold is a project diagnostic. It does not certify accuracy.
Record the observed range and largest return error. The command leaves the firmware
scale unchanged. Stop and investigate discrepancies before using the probe on a machine.

Start with slight preload at the first stop. Measure the actual separation independently, for example with a gauge block between hard stops. Approach both stops in the same direction each cycle. Repeat at several positions. Log the known step, counts, range, return, fixture uncertainty and temperature. A result of 1,002 counts for 1.000 mm would be +2 counts relative to nominal. That illustration is hypothetical. No reference measurement is available for E1.

## Desktop monitor

Start the demo in a graphical Linux session. It opens no serial ports.

```bash
/usr/bin/python3 monitor.py --demo
```

![Desktop monitor in demo mode](../assets/photos/demo.png)

The demo simulates presses of different depths. Drag **Compression** to stop
automatic motion. With the slider focused, the arrow keys move the plunger 1 µm
at a time. Try **Set zero** at 2 mm, then move to 3 mm to read +1.000 mm.
Compression shows the physical position of the simulated plunger. The large
display shows the distance from your chosen zero.

| Control | Effect |
|---|---|
| **Set zero** or **Z** | Use the current position as zero. Clear the graph and extrema. Pause automatic demo motion. On USB, send `z` and wait for confirmation. |
| **Hold** or **H** | Freeze the display. On USB the ESP32 and reader keep sampling. Resume to see current position. |
| **mm / µm** | Change the display units. Counts are unchanged. |
| **Clear** | Start fresh history and extrema at the current reading. Keep the current zero. |
| **Save CSV** | Save the visible trace, up to 15 seconds, to a new file. Includes source, relative seconds, signed counts and mm. Use Hold first to choose a frozen interval. |

Minimum, maximum and span cover the readings since connection, Clear or Set zero.
The graph shows only the latest 15 seconds. The demo starts with simulated history.

For **USB device**, first follow the [power checks](assembly.md#first-power). Close
the terminal reader or IDE serial monitor, select the verified ESP32 port and
click **Connect**. You can also prefill the port without opening it with
`/usr/bin/python3 monitor.py --port "$PORT"`. The monitor checks the firmware
identity and reads the median of each 50-sample window. The USB panel shows the
spread. Hold the probe still at a reference and click **Set zero**. Re-establish
zero after a reset or reconnect. Switching to Demo disconnects the reader.
This is a measurement display only. Hold does not stop any machine.

**USB WAITING** means the desktop has no fresh measurement. If the worker
stalls, the display hides the stale position and disables zero until a valid
sample arrives. Disconnect remains available. A missing live window now
starts recovery on the first empty serial read. The separate, longer waits
for startup, a zero acknowledgement and reference checks remain in place.

**USB RETRY** means the reader discarded a missing, incomplete or damaged reply.
The display blanks the current value while the reader checks the firmware settings
on the same open port and requests a fresh sample. A late reply cannot supply the
new reading. The previous history stays intact. The continuous terminal display
uses the same recovery and prints warnings to standard error. Neither display
repeats a zero command or writes failed readings to CSV.

After two unsuccessful retries the reader stops. An ESP32 reset, changed identity,
alarm or port failure stops it immediately. Verify the port again, click **Connect**
and establish zero at the reference. For diagnostics, open
`~/.local/state/encoder_probe/monitor.log` (or `$XDG_STATE_HOME/encoder_probe/monitor.log`).
The monitor records the port, time, reason and recovery. Reference checks, single
readings and diagnostic recordings still stop at the first failed measurement.

## Check the USB link

Close the monitor. Use the [verified port](#identify-the-port) with the reader powered as for live readings. This check can run with the receivers attached. Opening the port can reset the board.

```bash
/usr/bin/python3 scripts/trace.py check-link --port "$PORT" --windows 5000
```

The first line reports **Direct USB connection**, **USB via hub** or **USB route unknown** using the Linux port location. Leave the tip still for part of the run and make a few short, gentle presses. The check uses the monitor's 50-sample requests and the same recovery logic. It reports retries by window number and saves no positions. A run with any retry exits with an error even if every retry succeeded. A reset, alarm, changed identity or exhausted retries stop the run immediately.

A pass covers only the windows observed. For intermittent faults, repeat the check after changing [one part of the USB path](troubleshooting.md#usb-retry) at a time. Restore the mechanical reference when you return to the monitor.

## Capture and replay a diagnostic session

The terminal and GTK exports each have their own format. Use this separate recorder to reproduce the [bench log](bench-log.md) format. Close the other displays first. Hold the plunger steady as the session starts, make a short gentle axial press and slowly release. It does not issue a zero command. Restore your reference after changing programs.

```bash
mkdir -p measurements
/usr/bin/python3 scripts/trace.py record --port "$PORT" --out measurements/run-01.csv --windows 300
python3 scripts/trace.py replay measurements/run-01.csv
python3 scripts/trace.py replay
```

Use a fresh filename. A bad reply stops this recorder. Ctrl+C leaves completed rows available. The final command replays all three supplied examples. Add `--monitor` to the record command to request only 50-sample windows like those in the live hardware retest. Both recorder modes stop on a bad reply. [Read the column definitions](protocol.md#data-files).

## Optional spring estimate

Requires `sudo apt install python3-numpy` and a tared scale that tolerates the expected force. Mount the probe vertically and keep plunger travel within a safe, supported range. Start with the tip free of contact. Run `/usr/bin/python3 probe.py spring --enc "$PORT"`. Apply several stable axial compressions against the scale and type the corresponding readings in grams while holding each position. Submit an empty line to finish.

The script fits a straight line to the indicated mass versus nominal displacement and approximates force in newtons. Take at least five distinct points. Treat values outside the measured interval as extrapolations. This optional exercise has no recorded E1 result.

**At shutdown** close the reader, turn off encoder power, then unplug USB. [Keep a record for this unit.](unit-check.md)
