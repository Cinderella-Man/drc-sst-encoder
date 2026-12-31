"""Linux functional checks for the reader, using only private pseudo-terminals."""

import csv
import os
from pathlib import Path
import select
import signal
import subprocess
import sys
import tempfile
import unittest
from contextlib import redirect_stdout
from io import StringIO
from unittest.mock import Mock, patch

import probe

PROGRAM = Path(__file__).with_name("probe.py")
INFO = "I encoder_probe 1 A=32 B=33 Z=25 invert=1 counts_per_mm=1000"
NEW = INFO + " check_ab=1"
READY = "I encoder_probe 1 ready"


class ProtocolTest(unittest.TestCase):
    def encoder(self, *replies):
        enc = probe.Encoder.__new__(probe.Encoder)
        enc.cancel = None
        enc.info = NEW
        enc.s = Mock()
        enc.s.read_until.side_effect = replies
        return enc

    def test_bad_windows_only_retried_in_live_mode(self):
        for reply in (b"\xff\n", b"R 0 0", b"R ? 3 4 50\n", b"R 5 1 4 50\n", b"R 0 0 0 49\n"):
            with self.subTest(reply=reply):
                enc = self.encoder(reply)
                with self.assertRaises((ValueError, OSError)):
                    enc.settled(50)  # Machine and reference readings remain strict.
                enc.s.write.assert_called_once_with(b"r 50\n")
                enc = self.encoder(reply, NEW.encode()+b"\n", b"R 4 3 5 50\n")
                self.assertEqual(enc.live_sample(50, Mock()), (4, 2))
                self.assertEqual([c.args[0] for c in enc.s.write.call_args_list],
                                 [b"r 50\n", b"i\n", b"r 50\n"])

    def test_live_hardware_retry_sequence(self):
        # A missing window followed by a damaged identity reply. The existing
        # port must be resynchronised before accepting another measurement.
        enc = self.encoder(b"", b"\xff\n", NEW.encode()+b"\n", b"R 2 2 2 50\n")
        warning = Mock()
        self.assertEqual(enc.live_sample(50, warning), (2, 0))
        self.assertIn("No reply", warning.call_args_list[0].args[0])
        self.assertIn("Non-ASCII byte 0xff", warning.call_args_list[1].args[0])
        self.assertEqual([x.args[0] for x in enc.s.write.call_args_list],
                         [b"r 50\n", b"i\n", b"i\n", b"r 50\n"])
        enc.s.close.assert_not_called()

    def test_idle_live_window_resyncs_on_first_empty_read(self):
        enc = self.encoder()
        # A silent device will stay silent until the host sends another command.
        enc.s.read_until.side_effect = [b"", b"", NEW.encode()+b"\n", b"R 2 2 2 50\n"]
        self.assertEqual(enc.live_sample(50, Mock()), (2, 0))
        self.assertEqual([x.args[0] for x in enc.s.write.call_args_list],
                         [b"r 50\n", b"i\n", b"i\n", b"r 50\n"])

    def test_strict_window_and_zero_keep_waiting_after_idle_read(self):
        enc = self.encoder(b"", b"R 103 102 104 300\n", b"", b"Z 0\n")
        self.assertEqual(enc.settled(300), (103, 2))
        enc.zero()
        self.assertEqual([x.args[0] for x in enc.s.write.call_args_list],
                         [b"r 300\n", b"z\n"])

    def test_consecutive_errors_stop(self):
        bad = b"R ? ? ? 50\n"
        info = NEW.encode()+b"\n"
        enc = self.encoder(bad, info, bad, info, bad)
        warn = Mock()
        with self.assertRaisesRegex((ValueError, OSError), "Bad sample"):
            enc.live_sample(50, warn)
        self.assertEqual(warn.call_count, 2)
        self.assertEqual(enc.s.write.call_count, 5)

    def test_recovery_rejects_identity_change_and_alarms(self):
        for line in (b"I another_device\n", NEW.replace("invert=1", "invert=0").encode()+b"\n",
                     b"!TOUCH 50\n", b"E unknown command\n", READY.encode()+b"\n"):
            with self.subTest(line=line):
                enc = self.encoder(b"\xff\n", line)
                with self.assertRaises((ValueError, OSError)):
                    enc.live_sample(50, Mock())
                self.assertEqual(enc.s.write.call_count, 2)

    def test_live_stops_on_io_failure_or_alarm(self):
        for reply in (OSError("USB removed"), b"!LIMIT 3\n", b"\xff!TOUCH 1\n",
                      b"\xffI encoder_probe 1 ready\n", b"E unknown command\n"):
            with self.subTest(reply=reply):
                enc = self.encoder(reply)
                warn = Mock()
                with self.assertRaises((ValueError, OSError)):
                    enc.live_sample(50, warn)
                warn.assert_not_called()
                enc.s.write.assert_called_once_with(b"r 50\n")

    def test_bad_zero_ack_is_never_replayed(self):
        enc = self.encoder(b"\xff\n")
        with self.assertRaises((ValueError, OSError)):
            enc.zero()
        enc.s.write.assert_called_once_with(b"z\n")

    def test_bad_position(self):
        enc = probe.Encoder.__new__(probe.Encoder)
        enc.cancel = None
        enc.s = Mock()
        for line in (b"P 1", b"P 1\n", b"P 100 0.105 idx=none\n", b"!LIMIT 200\n", b"P 1 0.001 idx=none"):
            with self.subTest(line=line), self.assertRaises((ValueError, OSError)):
                enc.s.read_until.return_value = line
                enc.count()
        enc.s.read_until.return_value = b"P -1 -0.001 idx=none\r\n"
        self.assertEqual(enc.count(), -1)

    def test_reference(self):
        enc = Mock()
        enc.settled.side_effect = [(v, 1) for v in (230, 1230, 231, 1230, 230, 1231, 232)]
        output = StringIO()
        with patch("builtins.input", return_value=""), redirect_stdout(output):
            probe.reference_check(enc, 1.0)
        self.assertIn("999.00..1001.00 counts/mm", output.getvalue())
        self.assertIn("return error 2 counts", output.getvalue())
        enc.zero.assert_not_called()

    def test_bad_reference(self):
        for press, reason in [((-500, 0), "Reversed"), ((0, 0), "No movement"), ((1000, 20), "Unstable")]:
            enc = Mock()
            enc.settled.side_effect = [(0, 0), press]
            with (
                self.subTest(press=press),
                patch("builtins.input", return_value=""),
                redirect_stdout(StringIO()),
                self.assertRaisesRegex(ValueError, reason),
            ):
                probe.reference_check(enc, 1)


class ReaderTest(unittest.TestCase):
    def exchange(self, args, script, *, error=False, interrupt=False):
        master, slave = os.openpty()
        self.addCleanup(os.close, master)
        self.addCleanup(os.close, slave)
        cmd = [sys.executable, str(PROGRAM), "enc", "--enc", os.ttyname(slave), *args]
        with subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True) as proc:
            try:
                pending = b""
                for expected, reply in script:
                    while b"\n" not in pending:
                        self.assertTrue(select.select([master], [], [], 10)[0], f"Missing {expected}")
                        pending += os.read(master, 512)
                    line, pending = pending.split(b"\n", 1)
                    self.assertEqual(expected.encode(), line)
                    if reply is not None:
                        os.write(master, (reply + "\r\n").encode())
                if interrupt:
                    proc.send_signal(signal.SIGINT)
                output, _ = proc.communicate(timeout=10)
                self.assertEqual(proc.returncode, 1 if error else 0, output)
                return output
            finally:
                if proc.poll() is None:
                    proc.kill()

    def test_bare_esp32(self):
        result = self.exchange(
            ["--check-esp32"],
            [("i", READY + "\n" + NEW), ("check-ab", "C 1 2 3 4 3 2 1 0"), ("?", "P 0 0.000 idx=none")],
        )
        self.assertIn("PASS: USB and ESP32 counter only", result)

    def test_wrong_direction(self):
        result = self.exchange(
            ["--check-esp32"], [("i", NEW), ("check-ab", "C -1 -2 -3 -4 -3 -2 -1 0")], error=True
        )
        self.assertIn("Unexpected count sequence", result)

    def test_once_and_zero(self):
        result = self.exchange(
            ["--once", "--zero"],
            [
                ("i", NEW),
                ("z", "Z 0"),
                ("?", "P 0 0.000 idx=none"),
                ("v", "V A=1 B=0"),
                ("r 100", "R 0 0 0 100"),
            ],
        )
        self.assertIn("P 0 0.000 idx=none\nV A=1 B=0\nR 0 0 0 100", result)

    def test_old_firmware(self):
        result = self.exchange(
            ["--once"], [("i", INFO), ("?", "P 1250 1.250 idx=none"), ("r 100", "R 1250 1249 1251 100")]
        )
        self.assertIn("P 1250 1.250 idx=none", result)

    def test_wrong_device(self):
        result = self.exchange(["--zero"], [("i", "I another_device")], error=True)
        self.assertIn("did not identify", result)

    def test_reset(self):
        result = self.exchange([], [("i", NEW), ("r 100", READY)], error=True)
        self.assertIn("Position lost", result)

    def test_live_and_log(self):
        with tempfile.TemporaryDirectory() as folder:
            log = Path(folder) / "readings.csv"
            result = self.exchange(
                ["--csv", str(log)],
                [
                    ("i", NEW),
                    ("r 100", "S 1234 3\nR -1000 -1001 -999 100"),
                    ("r 100", "R 12 0 0 100"),
                    ("i", NEW),
                    ("r 100", "R 0 0 0 100"),
                    ("r 100", None),
                ],
                interrupt=True,
            )
            self.assertIn("-1.000 mm  (-1000 counts, spread 2)", result)
            with log.open(newline="") as f:
                self.assertEqual(
                    list(csv.reader(f))[1:], [["1", "-1000", "-1.000", "2"], ["2", "0", "0.000", "0"]]
                )


if __name__ == "__main__":
    unittest.main()
