#!/usr/bin/env python3
"""Native Linux readout for the DRC SST probe. Starts offline in demo mode."""
import argparse
import csv
import logging
import math
import os
import queue
import threading
import time
from collections import deque
from logging.handlers import RotatingFileHandler
from pathlib import Path

try:
    import gi
    gi.require_version("Gtk", "3.0")
    gi.require_version("Gdk", "3.0")
    gi.require_foreign("cairo")
    from gi.repository import Gdk, GLib, Gtk, Pango
except (ImportError, ValueError):
    raise SystemExit("Use /usr/bin/python3 with GTK 3. On Ubuntu install python3-gi, "
                     "python3-gi-cairo and gir1.2-gtk-3.0.")

import instrument
from probe import Encoder


log = logging.getLogger("encoder_probe.monitor")
STALE_AFTER = 0.30  # UI watchdog, independent of the worker and serial driver


def configure_logging():
    """Keep USB failures available even if the desktop launcher has no console."""
    log.setLevel(logging.INFO)
    state = Path(os.environ.get("XDG_STATE_HOME") or Path.home() / ".local/state")
    path = state / "encoder_probe" / "monitor.log"
    handlers = [logging.StreamHandler()]
    try:
        path.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
        handlers.append(RotatingFileHandler(path, maxBytes=256 * 1024, backupCount=2, encoding="utf-8"))
    except OSError as error:
        log.warning("Cannot open USB log: %s", error)
    logging.basicConfig(format="%(asctime)s %(levelname)s %(message)s", handlers=handlers)


class Readings:
    """Keep one reference frame at a time. Extrema outlive the plotted window."""
    def __init__(self):
        self.trace = deque()
        self.low = self.high = None

    def add(self, now, count):
        if not self.trace:
            self.low = self.high = count
        self.low, self.high = min(self.low, count), max(self.high, count)
        self.trace.append((now, count))
        while self.trace[0][0] < now - instrument.WINDOW:
            self.trace.popleft()

    def snapshot(self):
        frozen = Readings()
        frozen.trace = self.trace.copy()
        frozen.low, frozen.high = self.low, self.high
        return frozen


def save_trace(path, source, samples):
    """Save exactly the visible trace, independently of the selected display unit."""
    with open(path, "x", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(["source", "elapsed_s", "counts", "mm"])
        for t, n in samples:
            writer.writerow([source, f"{t-samples[0][0]:.3f}", n, f"{n/1000:.3f}"])


def demo_position(t):
    # Three simulated presses to different depths with a smooth approach and release.
    cycle, phase = divmod(t, 5)
    depth = (3750, 1650, 2900)[int(cycle) % 3]
    ramp = min(1, max(0, min((phase-.45)/1.3, (4.45-phase)/1.4)))
    return round(depth * (1-math.cos(math.pi*ramp)) / 2)


class Reader(threading.Thread):
    """Only this thread touches the serial port. A fresh queue belongs to each connection."""
    def __init__(self, port):
        super().__init__(daemon=True)
        self.port = port
        self.stop_requested = threading.Event()
        self.zero_requested = threading.Event()
        self.events = queue.SimpleQueue()

    def retry(self, message):
        log.warning("%s: %s", self.port, message)
        self.events.put(("retry", message))

    def run(self):
        enc = None
        try:
            enc = Encoder(self.port, cancel=self.stop_requested)
            while not self.stop_requested.is_set():
                if self.zero_requested.is_set():
                    self.zero_requested.clear()
                    enc.zero()
                    self.events.put(("zero", None))
                count, spread = enc.live_sample(50, self.retry)
                self.events.put(("sample", (time.monotonic(), count, spread)))
        except (OSError, ValueError, ImportError) as error:
            if not self.stop_requested.is_set():
                log.error("%s: %s: %s", self.port, type(error).__name__, error)
                self.events.put(("error", str(error)))
        finally:
            if enc:
                enc.s.close()


def style(widget, name):
    widget.get_style_context().add_class(name)
    return widget


def box(spacing=0, vertical=False):
    return Gtk.Box(spacing=spacing, orientation=Gtk.Orientation.VERTICAL if vertical
                   else Gtk.Orientation.HORIZONTAL)


def label(text, name="", align=0):
    return style(Gtk.Label(label=text, xalign=align), name) if name else Gtk.Label(label=text, xalign=align)


def add(parent, widget, grow=False):
    parent.pack_start(widget, grow, True, 0)
    return widget


def button(text, callback, icon=None, css=None):
    b = Gtk.Button(label=text)
    if icon:
        b.set_image(Gtk.Image.new_from_icon_name(icon, Gtk.IconSize.BUTTON))
        b.set_always_show_image(True)
    if css:
        style(b, css)
    b.connect("clicked", callback)
    return b


def tabs(names, css, callback):
    group = style(box(2), css)
    group.set_valign(Gtk.Align.CENTER)
    first = Gtk.RadioButton.new_with_label_from_widget(None, names[0])
    second = Gtk.RadioButton.new_with_label_from_widget(first, names[1])
    for item in (first, second):
        item.set_mode(False)
        add(group, item)
    first.set_active(True)
    second.connect("toggled", lambda item: callback(item.get_active()))
    return group, second


class Monitor:
    def __init__(self, port=None):
        self.reader = None
        self.retrying = self.waiting = False
        self.live = Readings()
        self.frozen = None
        self.usb = self.microns = self.zero_pending = self.updating_slider = False
        self.raw = self.offset = 0
        self.view = style(box(vertical=True), "monitor")
        provider = Gtk.CssProvider()
        provider.load_from_path(str(Path(__file__).with_name("monitor.css")))
        Gtk.StyleContext.add_provider_for_screen(
            Gdk.Screen.get_default(), provider, Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION)

        header = add(self.view, style(box(13), "header"))
        logo = add(header, Gtk.DrawingArea())
        logo.set_size_request(36, 36)
        logo.connect("draw", instrument.draw_logo)
        add(header, label("Probe Monitor", "brand"))
        model = add(header, label("DRC SST-10-N4-96C-S558", "model"), True)
        model.set_valign(Gtk.Align.CENTER)
        modes, self.usb_tab = tabs(("Demo", "USB device"), "switcher", self.change_mode)
        add(header, modes)
        body = add(self.view, style(box(18, vertical=True), "body"), True)
        top = add(body, box(18))
        self.build_readout(add(top, style(box(12, vertical=True), "display"), True))
        self.side = add(top, Gtk.Stack())
        self.side.set_size_request(326, -1)
        self.build_demo()
        self.build_usb()
        self.side.show_all()  # Stack children must be visible before --port can select USB.
        self.build_chart(add(body, style(box(10, vertical=True), "panel"), True))
        self.start_demo()
        if port is not None:
            self.usb_tab.set_active(True)
            self.port.set_text(port)
        self.timer = GLib.timeout_add(50, self.tick)

    def build_readout(self, panel):
        row = add(panel, box(8))
        self.status = add(row, label("", "tag"), True)
        unit_tabs, self.micro_tab = tabs(("mm", "µm"), "units", self.change_units)
        add(row, unit_tabs)
        self.number = add(panel, Gtk.DrawingArea(), True)
        self.number.set_size_request(385, 93)
        self.number.connect("draw", self.draw_number)
        stats = add(panel, style(box(), "stats"))
        stats.set_homogeneous(True)
        self.stat_values = []
        for title in ("Minimum", "Maximum", "Span", "Counts"):
            col = add(stats, box(4, vertical=True), True)
            add(col, label(title, "stat-name"))
            self.stat_values.append(add(col, label("—", "stat")))
        buttons = add(panel, box(12))
        buttons.set_homogeneous(True)
        self.zero = add(buttons, button("Set zero", self.on_zero, "find-location-symbolic", "zero"), True)
        self.zero.set_tooltip_text("Set the current position to zero and clear history (Z)")
        self.hold = add(buttons, button("Hold", self.on_hold, "media-playback-pause-symbolic", "hold"), True)
        self.hold.set_tooltip_text("Freeze or resume the displayed readings (H)")

    def build_demo(self):
        panel = style(box(10, vertical=True), "panel")
        self.side.add_named(panel, "demo")
        add(panel, label("Probe simulator", "title"))
        self.picture = add(panel, Gtk.DrawingArea(), True)
        self.picture.set_size_request(250, 94)
        self.picture.connect("draw", lambda w, cr: instrument.draw_probe(w, cr, self.raw))
        row = add(panel, box())
        add(row, label("Compression"), True)
        self.travel = add(row, label("", "compression"))
        self.slider = add(panel, Gtk.Scale.new_with_range(Gtk.Orientation.HORIZONTAL, 0, 5000, 1))
        self.slider.set_draw_value(False)
        self.slider.set_increments(1, 100)
        self.slider.connect("value-changed", self.on_slide)
        self.slider.set_tooltip_text("Drag to pause automatic motion. Arrow keys move 1 µm.")
        bounds = add(panel, box())
        add(bounds, label("0 mm", "muted"), True)
        add(bounds, label("5 mm", "muted"))
        row = add(panel, box(8))
        add(row, label("Auto motion"), True)
        self.auto = add(row, Gtk.Switch())
        self.auto.set_active(True)
        self.auto.connect("notify::active", self.motion_changed)

    def build_usb(self):
        panel = style(box(12, vertical=True), "panel")
        self.side.add_named(panel, "usb")
        add(panel, label("ESP32 reader", "title"))
        notice = add(panel, label("Choose the ESP32 USB port. Never select the CNC controller.", "muted"))
        notice.set_line_wrap(True)
        notice.set_max_width_chars(28)
        ports = add(panel, box(6))
        self.combo = add(ports, Gtk.ComboBoxText.new_with_entry(), True)
        self.port = self.combo.get_child()
        self.port.set_placeholder_text("Select a serial port")
        self.port.set_width_chars(13)
        self.port.connect("changed", lambda *_: self.sync_controls())
        self.refresh = add(ports, button("", self.refresh_ports, "view-refresh-symbolic"))
        self.refresh.set_tooltip_text("Refresh USB serial devices")
        self.connect = add(panel, button("Connect", self.toggle_connection, css="primary"))
        self.message = add(panel, label("", "muted"), True)
        self.message.set_line_wrap(True)
        self.message.set_line_wrap_mode(Pango.WrapMode.WORD_CHAR)
        self.message.set_max_width_chars(28)
        self.message.set_lines(4)
        self.message.set_ellipsize(Pango.EllipsizeMode.END)
        self.message.set_yalign(0)

    def build_chart(self, panel):
        row = add(panel, box(12))
        add(row, label("Position history", "title"))
        self.legend = add(row, label("", "muted"), True)
        self.clear = add(row, button("Clear", self.on_clear, "edit-clear-symbolic"))
        self.clear.set_tooltip_text("Reset the graph and extrema without changing zero")
        self.save = add(row, button("Save CSV", self.on_save, "document-save-as-symbolic"))
        self.save.set_tooltip_text("Save the visible samples in counts and mm")
        self.plot = add(panel, Gtk.DrawingArea(), True)
        self.plot.set_size_request(-1, 111)
        self.plot.connect("draw", self.draw_trace)

    @property
    def shown(self):
        return self.frozen or self.live

    def draw_number(self, widget, cr):
        trace = self.shown.trace
        n = trace[-1][1] if trace and self.fresh else None
        instrument.draw_reading(widget, cr, n, self.microns)

    @property
    def fresh(self):
        return not (self.retrying or self.waiting or self.zero_pending)

    def draw_trace(self, widget, cr):
        instrument.draw_chart(widget, cr, self.shown.trace, self.microns, bool(self.frozen))

    def change_units(self, micro):
        self.microns = micro
        self.render()

    def sync_controls(self):
        active = self.reader is not None
        held = bool(self.frozen)
        ready = bool(self.live.trace) and self.fresh
        self.zero.set_sensitive(ready and not held)
        self.clear.set_sensitive(ready and not held)
        self.hold.set_sensitive(ready)
        self.save.set_sensitive(ready)
        self.auto.set_sensitive(not held)
        self.slider.set_sensitive(not held)
        self.hold.set_label("Resume" if held else "Hold")
        self.hold.set_image(Gtk.Image.new_from_icon_name(
            "media-playback-start-symbolic" if held else "media-playback-pause-symbolic",
            Gtk.IconSize.BUTTON))
        self.combo.set_sensitive(not active)
        self.refresh.set_sensitive(not active)
        self.connect.set_sensitive(active or bool(self.port.get_text().strip()))
        self.connect.set_label("Disconnect" if active else "Connect")
        self.render()

    def render(self):
        data = self.shown
        ready = bool(data.trace) and self.fresh
        unit = "µm" if self.microns else "mm"
        self.legend.set_text(f"Last {instrument.WINDOW} s  ·  {unit}")
        if self.usb:
            status = "USB LIVE" if ready else ("CONNECTING" if self.reader else "DISCONNECTED")
        else:
            status = "SIMULATED"
            self.travel.set_text(f"{instrument.value(self.raw)} mm")
            self.updating_slider = True
            self.slider.set_value(self.raw)
            self.updating_slider = False
            self.picture.queue_draw()
        if self.zero_pending:
            status = "ZEROING"
        if self.frozen:
            status = "USB HELD" if self.usb else "SIMULATED · HELD"
        if self.waiting:
            status = "USB WAITING"
        if self.retrying:
            status = "USB RETRY"
        self.status.set_text("●  " + status)
        styles = self.status.get_style_context()
        for name, flag in (("held", self.frozen), ("waiting", not ready)):
            (styles.add_class if flag else styles.remove_class)(name)
        values = ["—"] * 4
        if ready:
            values = [instrument.value(n, self.microns) for n in
                      (data.low, data.high, data.high-data.low)] + [str(data.trace[-1][1])]
        for item, text in zip(self.stat_values, values):
            item.set_text(text)
        self.number.queue_draw()
        self.plot.queue_draw()

    def change_mode(self, usb):
        self.disconnect()
        self.usb = usb
        self.side.set_visible_child_name("usb" if usb else "demo")
        if usb:
            self.refresh_ports()
            self.sync_controls()
        else:
            self.start_demo()

    def start_demo(self):
        self.offset = 0
        now = time.monotonic()
        self.origin = now - 2.25
        self.live = Readings()
        self.auto.set_active(True)
        for i in range(instrument.WINDOW*20, -1, -1):
            t = now - i/20
            self.raw = demo_position(t-self.origin)
            self.live.add(t, self.raw)
        self.sync_controls()

    def motion_changed(self, *_):
        if self.auto.get_active():
            # Rejoin the rising portion of a cycle near the manual setting.
            ramp = math.acos(1 - 2*min(self.raw/3750, 1)) / math.pi
            self.origin = time.monotonic() - (.45 + 1.3*ramp)

    def on_slide(self, scale):
        if self.updating_slider or self.usb:
            return
        self.auto.set_active(False)
        self.raw = round(scale.get_value())
        self.sample_demo(time.monotonic())

    def sample_demo(self, now):
        if self.auto.get_active():
            self.raw = demo_position(now-self.origin)
        self.live.add(now, self.raw-self.offset)
        self.render()

    def on_hold(self, *_):
        if not self.hold.get_sensitive():
            return
        if self.frozen and not self.usb:
            # Resume the same demo phase without drawing a false gap in simulated time.
            shift = time.monotonic() - self.live.trace[-1][0]
            self.origin += shift
            self.live.trace = deque((t+shift, n) for t, n in self.live.trace)
        self.frozen = None if self.frozen else self.live.snapshot()
        self.sync_controls()

    def on_clear(self, *_):
        if not self.clear.get_sensitive():
            return
        last = self.live.trace[-1]
        self.live = Readings()
        self.live.add(*last)
        self.sync_controls()

    def on_zero(self, *_):
        if not self.zero.get_sensitive():
            return
        if self.usb:
            self.zero_pending = True
            self.reader.zero_requested.set()
        else:
            self.auto.set_active(False)
            self.offset = self.raw
            self.live = Readings()
            self.live.add(time.monotonic(), 0)
        self.sync_controls()

    def key(self, window, event):
        if event.state & (Gdk.ModifierType.CONTROL_MASK | Gdk.ModifierType.MOD1_MASK):
            return False
        if window.get_focus() == self.port:
            return False
        if event.keyval in (Gdk.KEY_z, Gdk.KEY_Z):
            self.on_zero()
        elif event.keyval in (Gdk.KEY_h, Gdk.KEY_H):
            self.on_hold()
        else:
            return False
        return True

    def on_save(self, *_):
        samples = list(self.shown.trace)
        source = "usb" if self.usb else "demo"
        dialog = Gtk.FileChooserNative.new("Save position history", self.view.get_toplevel(),
                                           Gtk.FileChooserAction.SAVE, "Save", "Cancel")
        dialog.set_current_name(time.strftime(f"probe-{source}-%Y%m%d-%H%M%S.csv"))
        dialog.set_local_only(True)
        try:
            if dialog.run() == Gtk.ResponseType.ACCEPT:
                save_trace(dialog.get_filename(), source, samples)
        except OSError as error:
            alert = Gtk.MessageDialog(transient_for=self.view.get_toplevel(), modal=True,
                                      message_type=Gtk.MessageType.ERROR, buttons=Gtk.ButtonsType.CLOSE,
                                      text="Could not save CSV. Choose a new filename.")
            alert.format_secondary_text(str(error))
            alert.run()
            alert.destroy()
        finally:
            dialog.destroy()

    def usb_message(self, text, error=False):
        self.message.set_text(text)
        self.message.set_tooltip_text(text)
        ctx = self.message.get_style_context()
        (ctx.add_class if error else ctx.remove_class)("danger")

    def refresh_ports(self, *_):
        self.combo.remove_all()
        self.port.set_text("")
        try:
            from serial.tools import list_ports
            available = [p for p in list_ports.comports()
                         if p.device.startswith(("/dev/ttyUSB", "/dev/ttyACM"))]
        except ImportError:
            self.usb_message("Install python3-serial for USB mode.", True)
            return
        for port in sorted(available):
            self.combo.append_text(port.device)
        self.usb_message("Select the port that appeared when you plugged in the ESP32."
                         if available else "No USB serial ports found. Plug in the ESP32 and refresh.")

    def toggle_connection(self, *_):
        if self.reader:
            self.usb_message("Disconnected. Set a new zero when you reconnect.")
            self.disconnect()
            return
        port = self.port.get_text().strip()
        if not port.startswith("/dev/"):
            self.usb_message("Choose a device under /dev/.", True)
            return
        self.reader = Reader(port)
        self.reader.start()
        self.usb_message("Checking ESP32 firmware…")
        self.sync_controls()

    def disconnect(self):
        if self.reader:
            self.reader.stop_requested.set()
        self.reader = self.frozen = None
        self.retrying = self.waiting = False
        self.zero_pending = False
        self.live = Readings()
        self.sync_controls()

    def tick(self):
        now = time.monotonic()
        if not self.usb:
            if not self.frozen:
                self.sample_demo(now)
        elif self.reader:
            while not self.reader.events.empty():
                kind, payload = self.reader.events.get_nowait()
                if kind == "error":
                    self.usb_message(payload, True)
                    self.disconnect()
                    break
                if kind == "retry":
                    self.waiting = False
                    self.retrying = True
                    self.usb_message(payload, True)
                    self.sync_controls()
                    continue
                if kind == "zero":
                    self.live = Readings()
                    self.zero_pending = False
                    self.sync_controls()
                elif not self.zero_pending:
                    t, count, spread = payload
                    update_controls = not self.live.trace or self.retrying or self.waiting
                    self.live.add(t, count)
                    self.waiting = False
                    if self.retrying:
                        self.retrying = False
                        log.info("%s: USB readings restored.", self.reader.port)
                    if self.frozen and update_controls:
                        self.usb_message("USB readings restored. Display held.")
                    if not self.frozen:
                        self.usb_message(f"ESP32  ·  115200 baud\nSpread over 50 samples: {spread} counts")
                    if update_controls:
                        self.sync_controls()
                    elif not self.frozen:
                        self.render()
            # A stalled worker cannot notify GTK. Never present its previous
            # position as live while waiting for the next valid measurement.
            if (self.reader and self.fresh and self.live.trace
                    and now - self.live.trace[-1][0] >= STALE_AFTER):
                self.waiting = True
                self.usb_message("Waiting for a fresh USB reading…")
                self.sync_controls()
        return True

    def close(self):
        GLib.source_remove(self.timer)
        if self.reader:
            self.reader.stop_requested.set()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    source = parser.add_mutually_exclusive_group()
    source.add_argument("--demo", action="store_true", help="start in demo mode (default)")
    source.add_argument("--port", help="preselect an ESP32 serial port without opening it")
    args = parser.parse_args()
    if not Gtk.init_check(None)[0]:
        parser.error("Open the monitor from a Linux graphical session.")
    configure_logging()
    window = Gtk.Window(title="Probe Monitor")
    window.set_default_size(980, 716)
    monitor = Monitor(args.port)
    window.add(monitor.view)
    window.connect("key-press-event", monitor.key)
    window.connect("destroy", lambda *_: (monitor.close(), Gtk.main_quit()))
    window.show_all()
    Gtk.main()


if __name__ == "__main__":
    main()
