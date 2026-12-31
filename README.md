# DRC SST linear encoder reader

**From a surplus SST-10-N4-96C-S558 to a displacement reading over USB.** Build a cable, assemble two 3.3 V receivers on perfboard, and use an ESP32 to count movement of the spring-loaded tip. The Linux monitor shows position, minimum, maximum, span and recent motion.

[**What to buy**](docs/parts.md) · [**Pinout and wiring**](docs/assembly.md) · [**Printable bench cards**](docs/bench-cards.pdf) · [**Linux setup**](docs/software.md) · [**Troubleshooting**](docs/troubleshooting.md)

![Probe Monitor connected to E1, showing two hand presses and a return near zero](assets/photos/live.png)

*Real USB session with the first probe, called E1. The display uses the nominal scale of 1,000 counts/mm. Accuracy still needs a mechanical reference check.*

> **Before buying** — get the matching threaded plug, the complete model code and the electrical data for the exact probe. The standard SST catalogue shows multiple supplies and connectors. Our numbered map was traced on **one unit**. The S558 factory drawing and startup current remain unconfirmed. [See the connector photos and seller questions.](docs/identify.md)

## Try it now, without hardware

Download and extract the [whole repository](https://github.com/Cinderella-Man/drc-sst-encoder/archive/refs/heads/main.zip), or use Git. Run commands from the extracted directory. The two examples use only Python 3.10+ and never open a port.

```bash
git clone https://github.com/Cinderella-Man/drc-sst-encoder.git
cd drc-sst-encoder
python3 probe.py enc --demo
python3 scripts/trace.py replay
```

The first command after setup simulates a 1 mm press. The replay reads [842 real sample windows](examples/hand-press.csv), [177 windows from a new session](examples/reopened.csv) and [3,626 windows from the live monitor retest](examples/monitor-presses.csv). Look for all four A/B states, a peak of **24,444 counts** and a final **−2 counts** in the first recording. The later monitor test started at +1, reached 104,764 counts and ended at +2. Opening the port again can reset the counter.

For the desktop demo on Ubuntu or Debian with a graphical session, run

```bash
sudo apt install python3-gi python3-gi-cairo gir1.2-gtk-3.0 python3-serial
/usr/bin/python3 monitor.py --demo
```

Drag **Compression** to 2 mm, click **Set zero**, then drag to 3 mm. The large display should read **+1.000 mm**. [See controls and USB operation.](docs/software.md#desktop-monitor)

## Build one reader

Allow about **116 PLN** for the reader, wire and cable, or **149 PLN** with the optional fixed supply and adapter. The instrument, matching plug, bench equipment and shipping are separate. The [illustrated parts list](docs/parts.md) includes an editable [CSV](docs/parts.csv) and an [offline checklist](docs/shopping.html). Open the HTML file from a downloaded copy.

| Step | What to do | Ready when |
|---|---|---|
| 1 | [Verify the instrument](docs/identify.md) and [source parts](docs/parts.md) | Plug matches, rating and contacts have independent evidence |
| 2 | [Back up, program and test the bare ESP32](docs/software.md#prepare-a-bare-board) | The built-in counter goes 1, 2, 3, 4, 3, 2, 1, 0 |
| 3 | [Make the cable](docs/assembly.md#cable) | All nine positions checked, shield isolated from return in the loose cable |
| 4 | [Solder the reader](docs/assembly.md#reader) | Eleven links and three capacitors checked, one 120 Ω load per pair |
| 5 | [Check power in stages](docs/assembly.md#first-power) | Both receivers have 3.3 V, verified probe supply has correct polarity and stays in range under load |
| 6 | [Connect, zero and measure](docs/software.md#live-readings) | Gentle compression counts up and release returns near the starting point |
| 7 | [Check a known displacement](docs/software.md#reference-check) | Record three cycles and compare with the fixture uncertainty |

![Signal and power diagram with two separate supplies and one shared return](assets/diagrams/card-2.png)

The **encoder** produces two differential square waves. Each blue board converts one pair into one logic signal. The **ESP32** counts edges in hardware. The **computer** requests readings over USB. The probe needs its own verified 5 V supply. Connect the returns together and keep the positive rails separate. **Never connect probe power to a signal pin.**

## What the experiment established

- [Bench log](docs/bench-log.md) covers the resistance readings, rejected pin assignments, supply trials, both channels switching, movement recordings and disconnects.
- [USB investigation](docs/bench-log.md#where-the-0xff-bytes-appeared) traced missing replies to 64-byte blocks of `0xFF` already present in USB reads. If you see this pattern, try a direct socket and [check the link](docs/software.md#check-the-usb-link).
- [How the electronics and protocol work](docs/protocol.md) explains direction, scaling, the serial commands and file formats.
- [Checklist for another unit](docs/unit-check.md) reuses the known-good reader. Verify each new probe separately and keep records private.
- [Tests and document generation](docs/development.md) run without an encoder. [Photo credits](assets/credits.md) distinguish project photos from illustrative examples.

This is a manual bench instrument. It has no certified accuracy or machine safety function. Leave motion controllers disconnected. The repository contains source code and selected measurements. Build the firmware locally and keep device backups and logs private.
