#!/usr/bin/env python3
"""Read one DRC SST probe using an ESP32. No machine controller is required.

Run "python3 probe.py enc --demo" without hardware. For USB use
"python3 probe.py enc --enc PORT" after checking the connector and supplies.
"""
import argparse
import csv
import math
import re
import sys
import time


class MissingReply(TimeoutError):
    """The ESP32 did not return a complete line for the command."""


class BadReply(ValueError):
    """Unreadable bytes or invalid sample data, distinct from a device alarm."""


class Encoder:
    """The ESP32 running firmware/encoder_probe (115200 baud, one line per answer)."""

    def __init__(self, port, cancel=None):
        import serial
        if not port:
            sys.exit("--enc PORT: the ESP32's serial port (e.g. /dev/ttyUSB1 or /dev/ttyACM0)")
        self.cancel = cancel
        self.s = serial.Serial(port, 115200, timeout=0.2, write_timeout=1, exclusive=True)
        try:
            if cancel is None:
                time.sleep(2.0)              # opening the port may reset the ESP32
            elif cancel.wait(2.0):
                raise InterruptedError("Reader disconnected.")
            self.s.reset_input_buffer()
            self.info = self.ask("i", "I ", starting=True)
            if self.info.split()[:3] != ["I", "encoder_probe", "1"]:
                raise ValueError(f"{port} did not identify as the probe: {self.info!r}")
            self.settings = dict(x.split("=", 1) for x in self.info.split()[3:] if "=" in x)
            if self.settings.get("counts_per_mm") != "1000":
                raise ValueError(f"Expected 1000 counts/mm, got {self.info!r}")
        except BaseException:
            self.s.close()
            raise

    def ask(self, cmd, prefix, timeout=3.0, *, starting=False, live=False):
        if self.cancel and self.cancel.is_set():
            raise InterruptedError("Reader disconnected.")
        self.s.write((cmd + "\n").encode())
        # Live windows are short (50 or 100 samples). A full idle serial
        # read already means we need to resynchronise. Bound unrelated
        # lines too. Startup, zero and strict measurements can take longer.
        end = time.monotonic() + (0.25 if live else timeout)
        while time.monotonic() < end:
            if self.cancel and self.cancel.is_set():
                raise InterruptedError("Reader disconnected.")
            raw = self.s.read_until(b"\n", size=256)
            if not raw:
                if live:
                    break
                continue
            # A damaged line can still contain a reset or alarm. Never retry past it.
            if b"encoder_probe 1 ready" in raw:
                if starting and raw.strip() == b"I encoder_probe 1 ready":
                    continue                 # boot message, not the settings reply
                raise OSError("ESP32 reset. Position lost. Establish zero again.")
            if b"!" in raw or raw.lstrip().startswith(b"E "):
                raise ValueError(raw.decode("ascii", errors="backslashreplace").strip())
            if not raw.endswith(b"\n"):
                raise MissingReply(f"Incomplete ESP32 reply to {cmd!r}. Check the USB connection.")
            try:
                line = raw.decode("ascii").strip()
            except UnicodeDecodeError as error:
                raise BadReply(f"Non-ASCII byte 0x{raw[error.start]:02x} in reply to {cmd!r}.") from error
            if line.startswith(prefix):
                return line
        raise MissingReply(f"No reply to {cmd!r}. Check the ESP32 port, firmware and USB connection.")

    def position(self):
        reply = self.ask("?", "P ")
        match = re.fullmatch(r"P (-?\d+) (-?\d+\.\d{3}) idx=(?:none|-?\d+)", reply)
        if not match or int(match[1]) != int(match[2].replace(".", "")):
            raise ValueError(f"Bad position: {reply!r}")
        return int(match[1]), reply

    def count(self):
        return self.position()[0]

    def zero(self):
        if self.ask("z", "Z ") != "Z 0":
            raise ValueError("ESP32 did not confirm zero.")

    def window(self, ms, *, live=False):
        reply = self.ask(f"r {ms}", "R ", timeout=ms / 1000 + 3, live=live)
        match = re.fullmatch(r"R (-?\d+) (-?\d+) (-?\d+) (\d+)", reply)
        if not match:
            raise BadReply(f"Bad sample window: {reply!r}")
        med, lo, hi, samples = map(int, match.groups())
        if not lo <= med <= hi or samples != min(ms, 1000):
            raise BadReply(f"Bad sample window: {reply!r}")
        return med, hi - lo, reply

    def settled(self, ms=150):
        """-> (median count, max - min) over ms."""
        return self.window(ms)[:2]

    def live_sample(self, ms, on_retry):
        """Recover isolated read errors only in continuous, bench-only displays."""
        retries = 2
        for attempt in range(retries + 1):
            try:
                # The firmware processes commands in order. Wait for a different
                # reply type so a delayed R cannot become the next measurement.
                # Keep the same open port and check for resets throughout.
                if attempt and self.ask("i", "I ", live=True) != self.info:
                    raise ValueError("ESP32 identification changed. Check the reader and re-establish zero.")
                return self.window(ms, live=True)[:2]
            except (BadReply, MissingReply) as error:
                if attempt == retries:
                    raise
                on_retry(f"Retry {attempt+1}/{retries}. {error}")

    def check_esp32(self):
        """Bare board, nothing on GPIO32/33. The check clears position."""
        if self.settings.get("check_ab") != "1":
            raise ValueError("This sketch lacks check-ab. Upload the updated encoder_probe.ino.")
        if (self.settings.get("A"), self.settings.get("B")) != ("32", "33"):
            raise ValueError("Unexpected counter pins. Check the board and sketch.")
        result = self.ask("check-ab", "C ")
        print(result)
        sign = {"0": -1, "1": 1}.get(self.settings.get("invert"))
        if not sign or list(map(int, result.split()[1:])) != [sign * n for n in (1, 2, 3, 4, 3, 2, 1, 0)]:
            raise ValueError("Unexpected count sequence. Check with GPIO32 and GPIO33 completely free.")
        if self.count() != 0:
            raise ValueError("Count did not stay at zero after the check.")
        print("PASS: USB and ESP32 counter only. Receivers and encoder still untested.")


def position_text(count, spread):
    return f"{count / 1000:+.3f} mm  ({count:+d} counts, spread {spread})"


def reference_check(enc, distance):
    """Measure scale and return against an independent fixture. Never change zero."""
    def read(prompt):
        input(prompt + " Hold still and press Enter. ")
        c, spread = enc.settled(300)
        print(f"  {c:+d} counts, spread {spread}")
        if spread > 3:
            raise ValueError("Unstable reference (spread > 3 counts). Check fixture and signals.")
        return c

    print("Hand test only. Use two repeatable stops on a rigid fixture. Ctrl+C cancels.")
    base = start = read("Set the first stop.")
    steps, returns = [], []
    for i in range(1, 4):
        pressed = read(f"{i}/3: Compress by {distance:g} mm to the second stop.")
        delta = pressed - start
        if delta < 0:
            raise ValueError("Reversed count. Check channel order and polarity.")
        if delta == 0:
            raise ValueError("No movement detected. Check both receivers and the probe.")
        start = read("Return to the first stop.")
        steps.append(delta)
        returns.append(start - base)
        print(f"  travel {delta} counts (nominal {1000 * distance:g}), return {start - base:+d} counts")
    print(f"Observed {min(steps)/distance:.2f}..{max(steps)/distance:.2f} counts/mm "
          f"(nominal 1000). Largest return error {max(map(abs, returns))} counts.")
    print("Compare with fixture uncertainty. This check does not enable CNC motion or alter calibration.")


def cmd_enc(a):
    if a.demo:
        print("DEMO: simulated 1 mm press and release. No serial port opened.")
        for count in (0, 250, 500, 750, 1000, 750, 500, 250, 0):
            print(position_text(count, 0))
        return
    try:
        import serial
    except ImportError:
        sys.exit("Install pyserial first (Ubuntu: sudo apt install python3-serial).")
    enc = log = None
    try:
        enc = Encoder(a.enc)
        print(enc.info, flush=True)
        if a.check_esp32:
            enc.check_esp32()
            return
        if a.reference_mm is not None:
            reference_check(enc, a.reference_mm)
            return
        if a.csv:
            log = open(a.csv, "x", newline="", encoding="utf-8")
            writer = csv.writer(log)
            writer.writerow(["sample", "counts", "mm", "spread_counts"])
        if a.zero:
            enc.zero()
            print("Zero set at the current position.")
        if a.once:
            print(enc.position()[1])
            if enc.settings.get("check_ab") == "1":
                levels = enc.ask("v", "V ")
                if not re.fullmatch(r"V A=[01] B=[01]", levels):
                    raise ValueError(f"Bad logic levels: {levels!r}")
                print(levels)
            print(enc.window(100)[2])
            return
        print("Median of 100 samples. Spread = max - min in counts. Ctrl+C to stop.")
        sample = 0
        while True:
            c, spread = enc.live_sample(100, lambda message: print(message, file=sys.stderr))
            sample += 1
            if log:
                writer.writerow([sample, c, f"{c / 1000:.3f}", spread])
                log.flush()
            row = position_text(c, spread)
            if sys.stdout.isatty():
                print(f"\r{row:<60}", end="", flush=True)
            else:
                print(row, flush=True)
    except KeyboardInterrupt:
        print()
    except EOFError:
        sys.exit("Reference check cancelled.")
    except (OSError, ValueError) as e:
        sys.exit(f"Encoder stopped: {e}")
    finally:
        if enc:
            enc.s.close()
        if log:
            log.close()


def cmd_spring(a):
    try:
        import numpy as np
    except ImportError:
        sys.exit("Install python3-numpy for the optional spring test.")
    enc = Encoder(a.enc)
    try:
        measure_spring(enc, np)
    finally:
        enc.s.close()


def measure_spring(enc, np):
    free = enc.settled(300)[0]
    print("Probe hanging free = 0. Compress by hand on the scale, hold still,\n"
          "type the grams the scale shows, Enter. Five or more pushes over the range; empty line ends.")
    rows = []
    while True:
        g_ = input(f"  push {(enc.count() - free) / 1000:6.2f} mm, grams? ").strip()
        if not g_:
            break
        c, spread = enc.settled(300)
        rows.append(((c - free) / 1000, float(g_)))
    if len(rows) < 2:
        sys.exit("need two or more readings")
    p, g_ = np.array(rows).T
    if not np.all(np.isfinite(g_)) or np.ptp(p) == 0:
        raise ValueError("Use finite weights at different compressions.")
    ks, F0 = np.polyfit(p, g_, 1)
    print(f"force = {F0:.0f} g + {ks:.1f} g/mm x push  ({F0 * 0.00981:.2f} N + {ks * 0.00981:.3f} N/mm)")
    print(f"  at 2 mm: {(F0 + 2 * ks) * 0.00981:.2f} N, at 12 mm: {(F0 + 12 * ks) * 0.00981:.2f} N")



def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest="cmd", required=True)

    s = sub.add_parser("enc", help="position, signal and reference checks")
    src = s.add_mutually_exclusive_group(required=True)
    src.add_argument("--enc", metavar="PORT", help="ESP32 USB serial device")
    src.add_argument("--demo", action="store_true", help="example movement without hardware")
    mode = s.add_mutually_exclusive_group()
    mode.add_argument("--once", action="store_true", help="show firmware, position, input levels if supported and sample statistics")
    mode.add_argument("--check-esp32", action="store_true", help="bare DevKit only, nothing on GPIO32/33, clears position")
    mode.add_argument("--reference-mm", type=float, help="known distance between two fixture stops, three hand cycles")
    s.add_argument("--zero", action="store_true", help="set the present position to zero before reading")
    s.add_argument("--csv", metavar="FILE", help="record live readings to a new file")
    s = sub.add_parser("spring", help="estimate spring force with a scale")
    s.add_argument("--enc", required=True)
    a = p.parse_args()
    if any(isinstance(v, float) and not math.isfinite(v) for v in vars(a).values()):
        p.error("all numbers must be finite")
    if a.cmd == "enc":
        if a.reference_mm is not None and (a.reference_mm <= 0 or a.demo or a.zero or a.csv):
            p.error("--reference-mm needs a positive distance and --enc PORT, without --zero or --csv")
        if a.demo and (a.once or a.zero or a.check_esp32 or a.csv):
            p.error("use --demo on its own")
        if a.check_esp32 and a.zero:
            p.error("--check-esp32 already clears the counter")
        if a.csv and (a.once or a.check_esp32):
            p.error("--csv requires live readings")
    try:
        {"enc": cmd_enc, "spring": cmd_spring}[a.cmd](a)
    except (ImportError, OSError, ValueError, RuntimeError) as error:
        sys.exit(f"Stopped: {error}")


if __name__ == "__main__":
    main()
