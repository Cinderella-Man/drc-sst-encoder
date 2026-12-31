"""Functional checks for the native monitor. Run from a Linux graphical session."""
import csv
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from monitor import GLib, Gtk, Monitor, Readings, save_trace
from test_reader import NEW, READY


class WindowTests(unittest.TestCase):
    def window(self, port=None):
        window = Gtk.OffscreenWindow()
        self.addCleanup(window.destroy)
        self.monitor = Monitor(port)
        self.addCleanup(self.monitor.close)
        window.add(self.monitor.view)
        window.show_all()
        return self.monitor

    def wait_for(self, condition):
        # Pump the actual GTK main loop. The timeout is only a watchdog for hangs.
        loop = GLib.MainLoop()
        def poll():
            if condition():
                loop.quit()
                return False
            return True
        poll_id = GLib.timeout_add(10, poll)
        def abort():
            GLib.source_remove(poll_id)
            loop.quit()
            return False
        watchdog = GLib.timeout_add_seconds(10, abort)
        loop.run()
        if condition():
            GLib.source_remove(watchdog)
        else:
            self.fail("GUI did not reach expected state: " + self.monitor.message.get_text())

    def test_demo_controls(self):
        with patch("monitor.Encoder", side_effect=AssertionError("Unexpected USB access")) as device:
            m = self.window()
            self.assertTrue(m.auto.get_active())
            self.assertGreater(m.live.high, m.live.low)
            m.slider.set_value(2100)
            self.assertFalse(m.auto.get_active())
            m.zero.clicked()
            self.assertEqual(m.live.trace[-1][1], 0)
            m.slider.set_value(1100)
            self.assertEqual(m.live.trace[-1][1], -1000)
            self.assertEqual(m.stat_values[0].get_text(), "-1.000")
            m.micro_tab.set_active(True)
            self.assertEqual(m.stat_values[0].get_text(), "-1000")
            m.hold.clicked()
            self.assertFalse(m.zero.get_sensitive())
            self.assertFalse(m.slider.get_sensitive())
            self.assertIsNotNone(m.frozen)
            m.hold.clicked()
            m.clear.clicked()
            self.assertEqual((m.live.low, m.live.high), (-1000, -1000))
            m.auto.set_active(True)
            m.zero.clicked()
            self.assertFalse(m.auto.get_active())
            self.assertEqual(m.stat_values[-1].get_text(), "0")
            device.assert_not_called()

    def usb_session(self):
        # Drive the real pySerial worker through a PTY. No external devices are opened.
        master, slave = os.openpty()
        self.addCleanup(os.close, master)
        self.addCleanup(os.close, slave)
        os.set_blocking(master, False)
        m = self.window(os.ttyname(slave))
        self.assertEqual(m.side.get_visible_child_name(), "usb")
        self.assertFalse(m.zero.get_sensitive())
        self.assertIsNone(m.reader)
        def command(expected, reply=None):
            data = bytearray()
            def received():
                try:
                    data.extend(os.read(master, 2048))
                except BlockingIOError:
                    pass
                return data.endswith(b"\n") or m.reader is None
            self.wait_for(received)
            self.assertIsNotNone(m.reader, m.status.get_text() + " " + m.message.get_text())
            self.assertEqual(data, (expected+"\n").encode())
            if reply:
                os.write(master, reply if isinstance(reply, bytes) else (reply+"\n").encode())
        m.connect.clicked()
        command("i", NEW)
        command("r 50", "R 1250 1249 1251 50")
        return m, command, master

    def test_stalled_worker_cannot_leave_live_position_on_screen(self):
        m = self.window("/dev/test-only")
        # A connected worker with no new events. Use a synthetic clock so
        # this exercises UI state transitions independently of USB timing.
        from monitor import Reader
        m.reader = Reader("/dev/test-only")
        with patch("monitor.time.monotonic", return_value=10.0):
            m.reader.events.put(("sample", (10.0, 100, 0)))
            m.tick()
        self.assertIn("USB LIVE", m.status.get_text())
        with patch("monitor.time.monotonic", return_value=10.5):
            m.tick()
        self.assertIn("WAITING", m.status.get_text())
        self.assertEqual(m.stat_values[-1].get_text(), "—")
        self.assertFalse(m.zero.get_sensitive())
        self.assertTrue(m.connect.get_sensitive())
        with patch("monitor.time.monotonic", return_value=11.0):
            m.reader.events.put(("sample", (11.0, 101, 0)))
            m.tick()
        self.assertIn("USB LIVE", m.status.get_text())
        self.assertEqual(m.stat_values[-1].get_text(), "101")
        self.assertEqual(m.live.low, 100)

    def test_usb_bad_sample(self):
        m, command, master = self.usb_session()
        with self.assertLogs("encoder_probe.monitor", level="INFO") as messages:
            command("r 50", b"\xff\n")
            command("i")
            self.wait_for(lambda: "RETRY" in m.status.get_text())
            self.assertFalse(m.zero.get_sensitive())
            self.assertEqual(m.stat_values[-1].get_text(), "—")
            self.assertIn("0xff", m.message.get_text())
            os.write(master, (NEW+"\n").encode())
            command("r 50", "R 1252 1252 1252 50")
            self.wait_for(lambda: m.live.high == 1252)
        self.assertIn("0xff", messages.output[0])
        self.assertIn("restored", messages.output[-1])
        self.assertIn("USB LIVE", m.status.get_text())
        self.assertEqual(m.live.low, 1250)
        self.assertTrue(m.zero.get_sensitive())

    def test_usb_missing_sample(self):
        m, command, _ = self.usb_session()
        command("r 50")  # Let this reply time out, then deliver it during resync.
        command("i", "R 9999 9999 9999 50\n" + NEW)
        command("r 50", "R 1240 1240 1240 50")
        self.wait_for(lambda: m.live.low == 1240)
        self.assertEqual([n for _, n in m.live.trace], [1250, 1240])
        self.assertIn("USB LIVE", m.status.get_text())

    def test_usb_reset_during_recovery(self):
        m, command, _ = self.usb_session()
        command("r 50", b"R 100")  # No line ending.
        command("i", READY + "\n" + NEW)
        self.wait_for(lambda: m.reader is None)
        self.assertIn("Position lost", m.message.get_text())
        self.assertFalse(m.live.trace)
        self.assertFalse(m.zero.get_sensitive())

    def test_usb_limit_stops_and_reports_cause(self):
        m, command, _ = self.usb_session()
        messages = []
        m.status.connect("notify::label", lambda *_: messages.append(m.message.get_text()))
        command("r 50", "!LIMIT 2500")
        self.wait_for(lambda: m.reader is None)
        self.assertIn("!LIMIT 2500", messages[-1])
        self.assertFalse(m.live.trace)

    def test_disconnect_cancels_recovery(self):
        m, command, _ = self.usb_session()
        reader = m.reader
        command("r 50", "R invalid")
        command("i")
        self.wait_for(lambda: "RETRY" in m.status.get_text())
        m.connect.clicked()
        self.wait_for(lambda: not reader.is_alive())
        self.assertIsNone(m.reader)
        self.assertIn("DISCONNECTED", m.status.get_text())
        self.assertFalse(m.live.trace)

    def test_usb_commands(self):
        m, command, master = self.usb_session()
        # Leave one sample in flight across zero. It must not enter the new trace.
        command("r 50")
        self.wait_for(lambda: m.zero.get_sensitive())
        self.assertEqual(m.live.trace[-1][1], 1250)
        m.zero.clicked()
        self.assertFalse(m.zero.get_sensitive())
        os.write(master, b"R 1251 1251 1251 50\n")
        command("z", "Z 0")
        command("r 50", "R 0 0 0 50")
        self.wait_for(lambda: m.zero.get_sensitive())
        self.assertEqual((m.live.low, m.live.high), (0, 0))
        m.hold.clicked()
        command("r 50", "R -250 -250 -250 50")
        self.wait_for(lambda: m.live.low == -250)
        self.assertEqual(m.shown.trace[-1][1], 0)
        m.hold.clicked()
        self.assertEqual(m.shown.trace[-1][1], -250)
        command("r 50", READY)
        self.wait_for(lambda: m.reader is None)
        self.assertIn("Position lost", m.message.get_text())
        self.assertFalse(m.live.trace)
        self.assertFalse(m.zero.get_sensitive())
        self.assertFalse(m.save.get_sensitive())
        next(b for b in m.usb_tab.get_group() if b != m.usb_tab).clicked()
        self.assertIn("SIMULATED", m.status.get_text())

    def test_export_and_history(self):
        data = Readings()
        data.add(0, 3000)
        data.add(10, -5)
        data.add(16, 1050)
        self.assertEqual(data.high, 3000)
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "trace.csv"
            save_trace(path, "demo", data.trace)
            with self.assertRaises(FileExistsError):
                save_trace(path, "usb", data.trace)
            with path.open(newline="") as output:
                self.assertEqual(list(csv.reader(output)), [
                    ["source", "elapsed_s", "counts", "mm"],
                    ["demo", "0.000", "-5", "-0.005"], ["demo", "6.000", "1050", "1.050"]])


if __name__ == "__main__":
    unittest.main()
