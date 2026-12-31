#!/usr/bin/env python3
"""Replay bench data, record a trace or check the live reader on one verified port."""
import argparse
import csv
from itertools import groupby
from pathlib import Path
import re
import sys

ROOT = Path(__file__).resolve().parents[1]
FIELDS = "row stage A B count median min max samples index".split()
MONITOR = "row median min max samples".split()


def read_trace(path):
    rows = []
    with path.open(newline="", encoding="utf-8") as file:
        reader = csv.DictReader(file)
        if reader.fieldnames not in (FIELDS, MONITOR):
            raise ValueError("Expected a window recording. See docs/protocol.md.")
        monitor = reader.fieldnames == MONITOR
        for n, row in enumerate(reader, 1):
            if None in row or None in row.values():
                raise ValueError(f"Incomplete row {n}")
            for key in reader.fieldnames:
                if key not in ("stage", "index"):
                    row[key] = int(row[key])
            size = 50 if monitor else (100 if n == 1 else 60)
            if (row["row"] != n or not row["min"] <= row["median"] <= row["max"]
                    or row["samples"] != size):
                raise ValueError(f"Inconsistent readings on row {n}")
            if not monitor and (row["A"] not in (0, 1) or row["B"] not in (0, 1)
                                or not re.fullmatch(r"none|-?\d+", row["index"])):
                raise ValueError(f"Invalid logic levels or index on row {n}")
            rows.append(row)
    if not rows:
        raise ValueError("No complete readings")
    return rows


def summary(rows):
    states = sorted({f'{r["A"]}{r["B"]}' for r in rows if "A" in r})
    peak = max(rows, key=lambda r: r["max"])
    last = rows[-1]["median"]
    stable = 0
    for row in reversed(rows):
        if not row["min"] == row["max"] == row.get("count", row["median"]) == last:
            break
        stable += 1
    return (len(rows), states, peak["max"], peak["row"], last, stable)


def describe(path):
    rows = read_trace(path)
    n, states, high, peak, end, stable = summary(rows)
    detail = "AB " + " ".join(states) if states else "50-sample monitor windows"
    print(f"{path.name}  |  {n} windows  |  {detail}")
    for stage, group in groupby(rows, lambda r: r.get("stage", "monitor")):
        block = list(group)
        print(f"  {stage}  rows {block[0]['row']} to {block[-1]['row']}")
    print(f"  Peak {high} counts at row {peak} ({high/1000:+.3f} mm nominal)")
    print(f"  End {end} counts ({end/1000:+.3f} mm nominal), {stable} constant final windows")
    print(f"  Change from first median {end-rows[0]['median']:+d} counts")


def open_reader(port):
    if str(ROOT) not in sys.path:
        sys.path.insert(0, str(ROOT))
    from probe import Encoder
    return Encoder(port)


def usb_route(location):
    """Linux uses bus-port[.port...] with an optional :configuration.interface suffix."""
    match = re.fullmatch(r"\d+-\d+((?:\.\d+)*)(?::\d+\.\d+)?", location or "")
    if not match:
        return "USB route unknown"
    return "USB via hub" if match[1] else "Direct USB connection"


def check_link(port, limit):
    """Run the monitor's real request sequence. A recovered window still fails the check."""
    enc = open_reader(port)
    recovered = 0

    def warn(message):
        nonlocal retried
        retried = True
        print(f"Window {n}  {message}", file=sys.stderr)

    try:
        for n in range(1, limit + 1):
            retried = False
            enc.live_sample(50, warn)
            recovered += int(retried)
            if n % 1000 == 0 and n < limit:
                print(f"Checked {n} of {limit} windows", flush=True)
    finally:
        enc.s.close()
    if recovered:
        raise ValueError(f"Recovery needed in {recovered} of {limit} windows. Check the USB path.")
    print(f"PASS  {limit} clean windows without retries.")


def record(port, path, limit, monitor=False):
    if path.exists():
        raise FileExistsError(path)
    enc = open_reader(port)
    try:
        if not monitor and enc.settings.get("check_ab") != "1":
            raise ValueError("The recorder needs firmware with the v command.")
        print(enc.info, flush=True)
        with path.open("x", encoding="utf-8", newline="") as file:
            writer = csv.writer(file, lineterminator="\n")
            writer.writerow(MONITOR if monitor else FIELDS)
            for n in range(1, limit+1):
                if monitor:
                    _, _, window = enc.window(50)
                    writer.writerow([n, *window.split()[1:]])
                    file.flush()
                    continue
                levels = re.fullmatch(r"V A=([01]) B=([01])", enc.ask("v", "V "))
                if not levels:
                    raise ValueError("Invalid input levels")
                count, pos = enc.position()
                _, _, window = enc.window(100 if n == 1 else 60)
                writer.writerow([n, "manual", *levels.groups(), count, *window.split()[1:],
                                 pos.split("idx=")[1]])
                file.flush()
    finally:
        enc.s.close()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="action", required=True)
    replay = sub.add_parser("replay", help="summarize the supplied recordings or one new trace")
    replay.add_argument("file", nargs="?", type=Path)
    link = sub.add_parser("check-link", help="test live USB replies and fail on any retry")
    link.add_argument("--port", required=True)
    link.add_argument("--windows", type=int, default=5000, help="windows to check (default 5000)")
    capture = sub.add_parser("record", help="save raw windows, stop at the first invalid reply")
    capture.add_argument("--port", required=True)
    capture.add_argument("--out", type=Path, required=True)
    capture.add_argument("--windows", type=int, default=300)
    capture.add_argument("--monitor", action="store_true", help="capture only 50-sample windows")
    args = parser.parse_args()
    if args.action == "replay":
        for path in ([args.file] if args.file else sorted((ROOT / "examples").glob("*.csv"))):
            describe(path)
    else:
        if args.windows <= 0:
            parser.error("--windows must be positive")
        if args.action == "check-link":
            from serial.tools.list_ports import comports
            device = str(Path(args.port).resolve())
            location = next((p.location for p in comports() if p.device == device), None)
            print(f"{usb_route(location)}  |  Checking {args.windows} windows", flush=True)
            check_link(args.port, args.windows)
        else:
            record(args.port, args.out, args.windows, args.monitor)
            describe(args.out)


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError, ImportError) as error:
        sys.exit(f"Trace stopped. {error}")
    except KeyboardInterrupt:
        sys.exit("Interrupted. Any complete rows already written remain on disk.")
