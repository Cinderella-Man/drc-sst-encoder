#!/usr/bin/env python3
"""Draw the hand-press traces against row number with no plotting dependencies."""
from pathlib import Path
from trace import read_trace, summary

root = Path(__file__).resolve().parents[1]


def plot(name, title, start, stop, stride, tick, width):
    rows = read_trace(root/'examples'/f'{name}.csv')
    _, _, high, peak, end, stable = summary(rows)
    assert start <= peak <= stop <= len(rows) and high <= 5*tick
    out = [f'''<svg xmlns="http://www.w3.org/2000/svg" width="1000" height="424" viewBox="0 0 1000 424"
    role="img" aria-labelledby="heading info">
    <title id="heading">{title}, rows {start}–{stop}</title>
    <desc id="info">Dark teal is the median. Light teal spans each minimum to maximum. Peak {high:,} counts. Final reading {end:+d} counts.</desc>
    <rect width="1000" height="424" fill="#f3f7f8" rx="14"/>
    <g font-family="DejaVu Sans, sans-serif" fill="#15354b">
    <text x="32" y="40" font-weight="bold" font-size="24">{title}</text>
    <text x="32" y="66" font-size="15">Encoder counts by recording row</text>
    <path d="M653 46h32" stroke="#007567" stroke-width="4"/><text x="695" y="51">Median</text>
    <path d="M792 46h32" stroke="#8bd4c8" stroke-width="10"/><text x="835" y="51">Min to max</text>''']


    def x(n):
        return round(100+(n-start)*855/(stop-start), 2)


    def y(value):
        return round(335-value*235/(5*tick), 2)


    for level in range(0,5*tick+1,tick):
        out.append(f'<path d="M100 {y(level)}H955" stroke="#d1dfe3"/>'
                   f'<text x="87" y="{y(level)+5}" text-anchor="end">{level:,}</text>')
    for row in range(start,stop+1,stride):
        out.append(f'<text x="{x(row)}" y="364" text-anchor="middle">{row}</text>')
    curve = []
    for r in rows[start-1:stop]:
        px = x(r['row'])
        out.append(f'<path d="M{px} {y(r["min"])}V{y(r["max"])}" stroke="#8bd4c8" stroke-width="{width}"/>')
        curve.append(f'{px},{y(r["median"])}')
    out.append('<polyline points="'+' '.join(curve)+'" fill="none" stroke="#007567" stroke-width="3" stroke-linejoin="round"/>')
    out.append(f'''<circle cx="{x(peak)}" cy="{y(high)}" r="5" fill="#b94e09"/>
    <text x="{x(peak)+14}" y="{y(high)-9}" fill="#923a02" font-weight="bold">{high:,} counts at row {peak}</text>
    <text x="32" y="403" font-size="16">First {rows[0]["median"]:+d}   •   Last {end:+d}   •   Final {stable:,} windows constant   •   Horizontal axis shows row order only</text>
    </g></svg>''')
    (root/'assets/diagrams'/f'{name}.svg').write_text('\n'.join(out)+'\n', encoding='utf-8')


plot('hand-press', 'E1  /  First hand test', 620, 715, 10, 5000, 7)
plot('monitor-presses', 'E1  /  Live monitor retest', 1, 3626, 500, 22000, .8)
