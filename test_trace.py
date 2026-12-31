"""Test diagnostic recording, replay and the offline parts list without USB."""
from contextlib import redirect_stderr, redirect_stdout
from io import StringIO
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from scripts import parts, trace
import test_reader


class TraceTest(unittest.TestCase):
    def test_linux_usb_route(self):
        # Report only the route. An interface suffix must not count as a hub.
        self.assertEqual(trace.usb_route('3-1'), 'Direct USB connection')
        self.assertEqual(trace.usb_route('3-1:1.0'), 'Direct USB connection')
        self.assertEqual(trace.usb_route('1-2.1'), 'USB via hub')
        self.assertEqual(trace.usb_route('1-2.1.3:1.0'), 'USB via hub')
        for location in (None, '', 'unknown', 'usb-x'):
            self.assertEqual(trace.usb_route(location), 'USB route unknown')

    def test_clean_link(self):
        enc = test_reader.ProtocolTest().encoder(b'R 5 5 5 50\n', b'R 6 5 8 50\n')
        with patch('probe.Encoder', return_value=enc), redirect_stdout(StringIO()) as out:
            trace.check_link('test', 2)
        self.assertIn('2 clean windows', out.getvalue())
        self.assertEqual([x.args[0] for x in enc.s.write.call_args_list], [b'r 50\n'] * 2)
        enc.s.close.assert_called_once()

    def test_link_fails_even_after_successful_recovery(self):
        # Captured serial sequence. The first identity line carried 64 extra bytes.
        info = test_reader.NEW.encode() + b'\n'
        enc = test_reader.ProtocolTest().encoder(
            b'', b'\xff' * 64 + info, info, b'R 5 5 5 50\n', b'R 5 5 5 50\n')
        with patch('probe.Encoder', return_value=enc), redirect_stderr(StringIO()) as err:
            with self.assertRaisesRegex(ValueError, '1 of 2 windows'):
                trace.check_link('test', 2)
        self.assertIn('No reply', err.getvalue())
        self.assertIn('Non-ASCII byte 0xff', err.getvalue())
        self.assertEqual([x.args[0] for x in enc.s.write.call_args_list],
                         [b'r 50\n', b'i\n', b'i\n', b'r 50\n', b'r 50\n'])
        enc.s.close.assert_called_once()

    def test_link_stops_on_reset(self):
        enc = test_reader.ProtocolTest().encoder(b'\xff' * 64 + test_reader.READY.encode() + b'\n')
        with patch('probe.Encoder', return_value=enc), self.assertRaisesRegex(OSError, 'Position lost'):
            trace.check_link('test', 2)
        enc.s.write.assert_called_once_with(b'r 50\n')
        enc.s.close.assert_called_once()

    def test_monitor_windows(self):
        windows = trace.read_trace(trace.ROOT / 'examples/monitor-presses.csv')
        self.assertEqual(trace.summary(windows), (3626, [], 104764, 248, 2, 1180))
        self.assertEqual(windows[0]['median'], 1)
        enc = test_reader.ProtocolTest().encoder(b'R 1 1 1 50\n', b'R 3 2 4 50\n')
        with tempfile.TemporaryDirectory() as folder, patch('probe.Encoder', return_value=enc):
            file = Path(folder)/'windows.csv'
            with redirect_stdout(StringIO()):
                trace.record('test', file, 2, monitor=True)
            self.assertEqual(trace.summary(trace.read_trace(file)), (2, [], 4, 2, 3, 0))
            self.assertEqual([x.args[0] for x in enc.s.write.call_args_list], [b'r 50\n'] * 2)

    def test_examples(self):
        for name, result in [
            ('hand-press', (842, ['00','01','10','11'], 24444, 640, -2, 135)),
            ('reopened', (177, ['01'], 0, 1, 0, 177)),
        ]:
            with self.subTest(name=name):
                rows = trace.read_trace(trace.ROOT / 'examples' / (name + '.csv'))
                self.assertEqual(trace.summary(rows), result)
                self.assertTrue(all(r['index']=='none' for r in rows))

    def test_record_and_read_back(self):
        enc = test_reader.ProtocolTest().encoder(b'V A=1 B=0\n', b'P 0 0.000 idx=none\n',
                                     b'R 1 0 2 100\n', b'V A=0 B=1\n',
                                     b'P -2 -0.002 idx=none\n', b'R -2 -2 -2 60\n')
        enc.settings = {'check_ab':'1'}
        with tempfile.TemporaryDirectory() as folder, patch('probe.Encoder', return_value=enc) as make:
            file = Path(folder)/'new.csv'
            with redirect_stdout(StringIO()):
                trace.record('test', file, 2)
            result = trace.summary(trace.read_trace(file))
            self.assertEqual(result, (2, ['01','10'], 2, 1, -2, 1))
            self.assertEqual([x.args[0] for x in enc.s.write.call_args_list],
                             [b'v\n',b'?\n',b'r 100\n',b'v\n',b'?\n',b'r 60\n'])
            enc.s.close.assert_called_once()
            with self.assertRaises(FileExistsError):
                trace.record('test', file, 1)
            make.assert_called_once_with('test')

    def test_damaged_sample_stops_without_retry(self):
        enc = test_reader.ProtocolTest().encoder(b'V A=0 B=1\n',b'P 0 0.000 idx=none\n',b'\xff\n')
        enc.settings = {'check_ab':'1'}
        with tempfile.TemporaryDirectory() as folder, patch('probe.Encoder', return_value=enc):
            file = Path(folder)/'broken.csv'
            with self.assertRaisesRegex(ValueError,'Non-ASCII'), redirect_stdout(StringIO()):
                trace.record('test', file, 2)
            self.assertEqual(enc.s.write.call_count, 3)
            enc.s.close.assert_called_once()
            with self.assertRaisesRegex(ValueError,'No complete readings'):
                trace.read_trace(file)

    def test_parts_and_photos(self):
        for name, body in parts.build().items():
            self.assertEqual((parts.DOCS / name).read_text(encoding='utf-8'), body)
