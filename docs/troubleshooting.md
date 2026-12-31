# Find the first failing check

[Home](../README.md) · [Assembly](assembly.md) · [Linux commands](software.md) · [What happened on E1](bench-log.md)

**If the probe gets warm unexpectedly, the supply enters CC or the voltage is wrong, turn off probe power, then disconnect USB.** Investigate with everything disconnected. Do not increase current limits to make the symptom disappear. Check the actual rating before another attempt.

## Hardware

| Symptom | First check | What to do next |
|---|---|---|
| Plug almost fits | Key, thread pitch, collar, insert and pin pattern | Stop. Obtain the mating plug. Avoid forcing or filing the key. |
| 2 and 9 have continuity | Separate the cable from everything | E1 had an internal bond. A loose cable should have an open circuit here. Inspect the braid and individual sleeves. |
| Low ohms between 1 and 2 | Bare cable or probe? | A loose cable should be open. With the probe isolated record both lead directions and shorted lead resistance. Semiconductors can give different results. Establish polarity from the drawing and proven IC traces. |
| About 60 Ω between 3/8 or 4/7 | Measure the module alone with all power removed | Look for a second 120 Ω resistor across that pair. Each E1 board already had one. A high or open result warrants checking continuity and the board revision. |
| VCC reads 5 V or the 3V3 rail is shorted | Switch off immediately | Confirm the 3.3 V board variant, Z1 versus P1, module orientation, capacitor leads and stray solder. |
| USB works but count stays fixed | Check the probe supply under load and then each pair | Try the differential voltage check below. Check DI and RSE are at ground, separate RO outputs reach D32 and D33 and both modules have 3.3 V. |
| Count rocks by one or two during a long press | Check for a stuck channel | Inspect the RO centre pad for accidental bridging and both A/B screw pairs. A healthy single channel alone cannot establish direction. |
| Compression gives negative counts | Verify channel identities and signs against the driver | Confirm `A=32 B=33 invert=1`. Changing one pair's polarity or swapping the channels reverses direction. Document any deliberate sign change. Never reverse supply wiring. |
| Reading wanders or fails to return | Check mechanical restraint and the return wire | Check the common 0 V, shield isolation, three capacitors, pair twists, termination and cable strain. Retest against rigid stops before blaming electronics. |
| Unexpected index | Check GPIO25 | E1 has no index. Check P8 to P2, then firmware identity. |

### Differential voltage check

Only after [power verification](assembly.md#first-power), use accessible insulated test points. With the power off attach clips to **both members of one pair**, DC volts, red V/Ω and black COM. For channel A put red on 3 and black on 8. For B put red on 4 and black on 7. A signal minus is an active output. Never ground it or attach a grounded oscilloscope clip there.

Apply power in order. Move slightly along the axis and pause at several positions. The sign should change. E1 showed roughly ±3 V with receivers absent. With termination the amplitude may differ. A meter averages moving signals and can miss transitions. A single level proves little. Switch off before moving clips. For waveform or phase work use suitable differential instrumentation.

## USB and software

| Symptom | Action |
|---|---|
| LED on, no serial device | Compare `lsusb` and `ls -l /dev/serial/by-id/` before and after connecting **only USB**. Use a known data cable and another direct socket. Check the CP210x driver. |
| Linux −32, −71 or failed enumeration | Power down in order. Reseat USB and test a different cable or socket. If there is no device node yet, permissions cannot fix it. |
| Permission denied | Re-identify the port, then [restore user access](software.md#identify-the-port). An ACL on a previous USB node does not persist across unplugging. |
| Device busy or no reply | Close the IDE, terminal reader, recorder and any second monitor. Verify the port again, including its USB path. Use one client. |
| Flash connection fails | Stop and confirm classic ESP32, cable, port and backup. See [Espressif boot mode](https://docs.espressif.com/projects/esptool/en/latest/esp32/advanced-topics/boot-mode-selection.html) for boards requiring BOOT and EN. |
| Wrong identity | Stop. Check the selected device and installed sketch. Never flash an unidentified board. |
| `check-ab` error | Disconnect the receivers and all external input wiring first. The bare test only applies before assembly. For the wired board use `--once` and a normal motion test. |
| GTK import or display error | Use `/usr/bin/python3`, install the Linux packages and run in a graphical session. Use the terminal reader on a headless machine. |
| Zero changed after reopening | A USB session can reset the ESP32. Return to the mechanical reference and set zero again. Never join these sessions as one displacement record. |
| Export refused | Choose a new filename in an existing writable directory. Existing data files are protected against overwrite. |

## USB RETRY

**If `No reply to 'r 50'` is followed by `Non-ASCII byte 0xff`, check the USB path first.** On E1 we captured the bad bytes even with the desktop app and serial driver out of the path. The probe could be stationary. [See the USB evidence](bench-log.md#where-the-0xff-bytes-appeared).

1. Close the monitor and turn off probe power before unplugging USB. Keep the same cable. Try a socket on the computer that bypasses the hub or dock. A built-in socket can also be behind a hub.
2. Run `lsusb -t`. Find the verified reader's `Driver=cp210x` line. On a direct path it sits one indentation level below `root_hub`. An extra `Driver=hub` in between indicates an intermediate hub. [Confirm the port and access again](software.md#identify-the-port).
3. Power the probe in the [usual order](assembly.md#first-power). Close all other serial clients and [check for retries](software.md#check-the-usb-link). Test both at rest and during gentle movement. Re-establish mechanical zero after reopening.
4. If the problem follows the reader, try a known-good data cable on the same socket. If it persists, investigate the USB bridge and power connections with the hardware powered down. A block of `0xFF` alone cannot identify a failed component.

A frozen number can mean that the worker is waiting for data while the GTK event loop is still running. In continuous mode, an empty serial read now starts recovery immediately. **USB WAITING** means the display watchdog detected stale data independently of the worker. The current position disappears, zero is disabled and the last valid history stays available. Disconnect remains usable. A valid sample restores the readout.

A bad or missing sample once caused the display to disconnect. Continuous mode now hides the failed value, keeps the same port open and compares a fresh `i` reply with the original identity. Only a fresh valid sample reaches the graph and CSV. A late `R` line cannot substitute for the identity response. At most two retries follow a failed sample. A zero command is never repeated automatically.

A reset, alarm, changed identity or actual port failure stops reading immediately. Standalone snapshots, reference checks and the diagnostic recorder stop at the first error. On a disconnect, inspect the cause before reconnecting. Reopening can clear position.

```bash
tail -n 40 "${XDG_STATE_HOME:-$HOME/.local/state}/encoder_probe/monitor.log"
journalctl -k -b --no-pager | grep -Ei 'cp210|ttyUSB|usb disconnect|error -32|error -71' | tail -n 40
```

Compare events locally. An earlier application error and a later deliberate unplug are separate events. Logs may contain device IDs, usernames and unrelated hardware details. Share only redacted error lines.

To restart, close the old monitor, [identify the port](software.md#identify-the-port) and run `/usr/bin/python3 monitor.py --port "$PORT"`. Click **Connect**, check **USB LIVE**, then restore zero. Reflashing is unnecessary for a desktop application restart.
