# Reproduce the checks

[Home](../README.md) · [Software setup](software.md) · [Test history](bench-log.md)

## Local checks without a serial device

Use the system Python packages from [Linux setup](software.md). The reader tests use simulated replies and private Linux pseudo-terminals. The monitor tests exercise GTK controls and its real reader thread in an offscreen window. No physical serial port is opened by the tests. The desktop can enumerate available ports.

```bash
python3 probe.py enc --demo
python3 scripts/trace.py replay
python3 scripts/parts.py --check
/usr/bin/python3 -m unittest -v test_reader test_trace
/usr/bin/python3 -m unittest -v test_monitor
bash -n scripts/backup.sh
bash -n scripts/firmware.sh
```

Run the monitor suite from a graphical session. For headless Linux install `xvfb` and `xauth` and prefix the last Python command with `xvfb-run -a`. To run everything together use `/usr/bin/python3 -m unittest -v` in a graphical session. Simulated failures intentionally print warnings.

The suite covers identity checks, sign, zero, known steps, malformed windows, delayed replies, missing replies, retry limits, alarms, resets, cancellation, CSV export and replay of the three recordings. A real motion test is described in the [bench log](bench-log.md#31-december--live-hardware-retest). No device write is required for these checks.

To compile the sketch independently install the pinned core as in [the firmware instructions](software.md#build-and-load-the-sketch-once), then run `scripts/firmware.sh build`. Upload requires a separate explicit command and confirmation.

## Rebuild the shopping guide and plot

```bash
python3 scripts/parts.py
python3 scripts/plot.py
```

Edit [parts.csv](parts.csv) first. The generator produces [parts.md](parts.md) and [shopping.html](shopping.html) from the same rows. If updating prices, update the dated budget and subtotal assertions in the generator and the overview in the README. Preserve the price currency and note exactly what any example photograph shows. Keep [photo credits](../assets/credits.md) with the assets.

The plots use recording row order from [hand-press.csv](../examples/hand-press.csv) and [monitor-presses.csv](../examples/monitor-presses.csv). The shaded range and median come from the same sample windows. The figures contain no inferred timestamps.

## Rebuild the bench cards

The repository includes printable pages and PNG previews. The optional generator uses Lato, Poppler and a separate Python environment.

```bash
sudo apt install fonts-lato poppler-utils python3-venv
python3 -m venv .venv
.venv/bin/python -m pip install -r scripts/requirements-cards.txt
.venv/bin/python scripts/cards.py
```

The generator checks the physical pad count, GPIO definitions against the sketch, connectivity of the four reader nets, capacitor ends, page count, embedded underside photo and link counts. The wire routes are illustrative. If replacing the board photo, verify alignment and the pin map before reusing any overlay.

## Publishing safely

Keep your personal records in `private/` or `measurements/`. Ignore rules are a convenience. Check staged changes manually before any public commit. Keep backups, flash images, USB device listings, raw desktop logs and identifying labels out of the tree. Upload only reviewed photos with metadata removed. Inspect embedded photos inside PDFs too. A crop in a layout can still embed the entire original.

For a reproducible problem report include the software revision, board type, supply measurements, which step failed, expected result and the smallest redacted example. Do not post serial numbers or full system logs.
