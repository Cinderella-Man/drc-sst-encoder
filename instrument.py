"""Drawing routines for the GTK monitor. Distances are integer counts (nominal µm)."""
import math

import cairo

WINDOW = 15  # seconds shown on the plot


def value(count, microns=False):
    return str(count) if microns else f"{count / 1000:.3f}"


def _rgb(code):
    return tuple(int(code[i:i+2], 16) / 255 for i in (0, 2, 4))


def _fill(c, color):
    if isinstance(color, str):
        c.set_source_rgb(*_rgb(color))
    else:
        c.set_source(color)
    c.fill()


def _box(c, x, y, w, h, color, radius=0):
    if radius:
        for i, (cx, cy) in enumerate(((x+w-radius, y+radius), (x+w-radius, y+h-radius),
                                       (x+radius, y+h-radius), (x+radius, y+radius))):
            c.arc(cx, cy, radius, (i-1)*math.pi/2, i*math.pi/2)
        c.close_path()
    else:
        c.rectangle(x, y, w, h)
    _fill(c, color)


def _line(c, x0, y0, x1, y1, color, width=1):
    c.set_source_rgb(*_rgb(color))
    c.set_line_width(width)
    c.move_to(x0, y0)
    c.line_to(x1, y1)
    c.stroke()


def _text(c, x, y, text, anchor=0, size=12, color="607582"):
    c.select_font_face("DejaVu Sans")
    c.set_font_size(size)
    c.set_source_rgb(*_rgb(color))
    c.move_to(x - c.text_extents(text).x_advance * anchor, y)
    c.show_text(text)


def _metal(y, h, colors):
    g = cairo.LinearGradient(0, y, 0, y+h)
    for i, col in enumerate(colors):
        g.add_color_stop_rgb(i/(len(colors)-1), *_rgb(col))
    return g


def draw_logo(widget, c):
    _box(c, 0, 0, 36, 36, "007A71", 10)
    c.set_line_join(cairo.LINE_JOIN_ROUND)
    c.set_line_cap(cairo.LINE_CAP_ROUND)
    c.set_line_width(2.4)
    c.set_source_rgb(1, 1, 1)
    for x, y in ((6, 19), (11, 19), (15, 10), (20, 26), (24, 16), (26, 19), (30, 19)):
        c.line_to(x, y)
    c.stroke()


def draw_probe(widget, c, counts):
    """Schematic of the spring plunger. The moving stop follows demo compression."""
    w, h = widget.get_allocated_width(), widget.get_allocated_height()
    _box(c, 0, 0, w, h, "F1F6F7", 9)
    c.translate(w/2, h/2)
    s = min(w/320, h/104)
    c.scale(s, s)
    c.translate(-160, -52)
    for x in range(10, 320, 10):
        for y in range(12, 100, 10):
            c.arc(x, y, 0.8, 0, 2*math.pi)
            _fill(c, "CEDCE0")
    tip = 271 - counts * 0.014
    # Fixed housing, steel plunger, contact ball and moving anvil.
    steel = _metal(44, 16, ("526773", "CEDCE4", "FDFEFE", "91A4B1", "455968"))
    _box(c, 10, 48, 36, 8, "425665")
    _box(c, 29, 42, 18, 20, steel, 3)
    _box(c, 142, 44, tip-142, 16, steel, 2)
    _box(c, tip-13, 46, 13, 12, "435965", 2)
    ball = cairo.RadialGradient(tip-4, 48, 1, tip, 52, 11)
    for step, col in ((0, "FFFFFF"), (.44, "C5D6DE"), (1, "354957")):
        ball.add_color_stop_rgb(step, *_rgb(col))
    c.arc(tip, 52, 11, 0, math.pi*2)
    _fill(c, ball)
    _box(c, tip+11, 18, 23, 68, "1A8F86", 3)
    _box(c, tip+11, 20, 4, 64, "55C7B5", 1)
    for i in range(6):
        _line(c, tip+19, 30+i*10, tip+30, 22+i*10, "54B5A7", 1.5)
    _box(c, 145, 35, 29, 34, _metal(35, 34, ("445866", "A8BEC7", "526977", "243847")), 3)
    _box(c, 159, 34, 3, 36, "102D3D", 1)
    _box(c, 42, 25, 110, 54, _metal(25, 54, ("415A6B", "334B5B", "182E3F")), 5)
    _box(c, 42, 28, 110, 2, "647B88")
    _box(c, 47, 74, 100, 2, "122736")
    _box(c, 137, 24, 10, 56, "183241", 1)
    for i in range(4):
        _box(c, 49+i*5, 37, 2, 30, "192E3D")
    _box(c, 74, 39, 55, 26, "E1EBEB", 2)
    _text(c, 82, 57, "DRC", size=13, color="162F40")
    for i in range(5):
        _box(c, 113+i*2.5, 45, 1.2, 14, "54717E")
    for x in (185, 302):
        _line(c, x, 12, x, 18, "1A8F86")
    _line(c, 185, 15, 302, 15, "91AAB5")
    _box(c, tip+20, 11, 5, 8, "007A71", 1)


def _limits(low, high):
    # Keep a stationary trace readable. Choose an integral tick interval in µm.
    span = max(10, high-low)
    step = 10 ** math.floor(math.log10(span / 4))
    step = max(1, round(next(m*step for m in (1, 2, 2.5, 5, 10) if m*step >= span/4)))
    if high-low < 10:
        mid = (low+high)//2
        low, high = mid-5, mid+5
    return (low // step)*step, -(-high // step)*step, step


def draw_chart(widget, c, history, microns, held):
    w, h = widget.get_allocated_width(), widget.get_allocated_height()
    x0, x1, y0, y1 = 68, w-15, 12, h-31
    if not history or y1 <= y0:
        _text(c, w/2, h/2, "Waiting for measurements", 0.5, 14)
        return
    lo, hi, step = _limits(min(v for _, v in history), max(v for _, v in history))
    left = history[-1][0] - WINDOW

    def y(v):
        return y1 - (v-lo)*(y1-y0)/(hi-lo)

    for i in range(6):
        x = x0 + (x1-x0)*i/5
        _line(c, x, y0, x, y1, "E6ECEE")
        tick = f"−{WINDOW * (5-i) // 5} s" if i < 5 else ("Held" if held else "Now")
        _text(c, x, h-7, tick, 0.5)
    for tick in range(lo, hi+1, step):
        py = y(tick)
        _line(c, x0, py, x1, py, "BCCDD1" if tick == 0 else "E1E9EB")
        _text(c, x0-12, py+4, value(tick, microns), 1)
    trace = [(x0+(t-left)/WINDOW*(x1-x0), y(v)) for t, v in history]
    c.new_path()
    c.move_to(*trace[0])
    for point in trace[1:]:
        c.line_to(*point)
    path = c.copy_path()
    c.line_to(x1, y1)
    c.line_to(trace[0][0], y1)
    c.close_path()
    gradient = cairo.LinearGradient(0, y0, 0, y1)
    gradient.add_color_stop_rgba(0, 0, .66, .56, .19)
    gradient.add_color_stop_rgba(1, 0, .66, .56, .02)
    _fill(c, gradient)
    c.append_path(path)
    c.set_source_rgb(*_rgb("00887B"))
    c.set_line_width(2.4)
    c.set_line_join(cairo.LINE_JOIN_ROUND)
    c.stroke()
    for r, color in ((6, "FFFFFF"), (4.5, "00887B")):
        c.arc(x1, trace[-1][1], r, 0, 2*math.pi)
        _fill(c, color)


def draw_reading(widget, c, count, microns):
    """Fit the signed reading within the display, including at the end of travel."""
    w, h = widget.get_allocated_width(), widget.get_allocated_height()
    digits = "—" if count is None else value(abs(count), microns)
    sign = "" if count is None else ("−" if count < 0 else "+")
    c.select_font_face("Lato", cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD)
    c.set_font_size(100)
    width = max(c.text_extents(sign+digits).x_advance, c.text_extents("+00.000").x_advance)
    size = min((w-65)*100/width, (h-6)/.83, 106)
    c.set_font_size(size)
    base = h*.5 + .35*size
    c.move_to(-1, base)
    c.set_source_rgb(*_rgb("6CE4CA"))
    c.show_text(sign)
    c.set_source_rgb(*_rgb("F8FAFB"))
    c.show_text(digits)
    c.rel_move_to(13, 0)
    c.set_font_size(26)
    c.set_source_rgb(*_rgb("A9C3D0"))
    c.show_text("µm" if microns else "mm")
