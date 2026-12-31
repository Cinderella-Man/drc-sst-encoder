#!/usr/bin/env python3
"""Build a Markdown shopping guide and an offline checklist from parts.csv."""
import argparse
import csv
from decimal import Decimal
from html import escape
from pathlib import Path
from itertools import groupby

ROOT = Path(__file__).resolve().parents[1]
DOCS = ROOT / "docs"

INTRO = """# Shopping guide

**Start with the plug.** The one used here came with the instrument. A loose probe with no matching plug can be the most expensive option. Read the [seller checklist](identify.md) before paying. Ask for the manufacturer's current limits for your exact unit.

The table preserves the search terms, photos, quantities and prices even if every shop link disappears. Open the **catalogue** for the specified model where available. Local pictures marked as examples illustrate only a feature. **Use the written specification when ordering.** See [photo credits](../assets/credits.md).

## Budget for one reader

The December 2026 Polish shopping list came to **116.43 PLN** for reader parts and cable, or **149.10 PLN** with the optional wall supply and adapter. The reader subtotal includes spare pins, complete packs and 3 m of cable. It excludes the instrument, tools, fixture and shipping. The same reader can check multiple verified probes one at a time.

The prices below are planning examples. The surplus asking price is in **USD**, with no guarantee of availability or of an included plug. A [second listing for the exact suffix](https://www.radwell.de/en-DE/Buy/DYNAMICS%20RESEARCH/DYNAMICS%20RESEARCH/SST-10-N4-96C-S558) identifies the discontinued product. The tool prices are separate examples. Borrow a bench supply and meter if possible.

[Spreadsheet data](parts.csv) · [Local shopping checklist](shopping.html) · [Five printable bench cards](bench-cards.pdf)

Open `docs/shopping.html` from a downloaded copy of the whole repository. Select the items still needed. The totals update locally, with no tracking or account. Reloading may clear your selection.
"""

TOOLS = """## Gather these workshop supplies too

- Temperature-controlled soldering iron with fine tip, stand, solder suitable for electronics, flux, braid for correcting bridges, fume extraction and eye protection.
- Jacket stripper, fine wire stripper, side cutters, tweezers, heat source for tubing, magnifier, helping hands and a small screwdriver sized for the terminals.
- Flexible insulated wire and a covered two-pole junction for the encoder supply and return. Use terminals rated for the actual wire cross-section. Provide a separate ground lead to the reader. Include test points, insulated mini-grabbers and nonconductive standoffs or an enclosure.
- Computer with Linux, a suitable USB host socket, internet for initial package downloads and a ruler for the jacket cut. Use a rigid axial fixture and a known displacement standard for the scale check. A weighing scale is optional for the separate spring exercise.

These are general workshop items. Choose the fixture to fit your probe and reference standard. None of these supplies is included in the subtotals.

## Before accepting substitutes

- Match mating hardware mechanically and electrically. Never buy from contact count alone.
- Check **SP3485, 3.3 V, separate RO and DI, controllable RSE**, accessible terminals and one 120 Ω termination per pair. An automatic UART adapter may hide the raw signals.
- Verify ESP32 pin names and row spacing against [the solder layout](../assets/diagrams/card-4.png). A different family or pin order needs a new layout and firmware review.
- Match the cable construction, gland fit, core size and number of pairs. Build a new colour table if any colour differs. Look at [the exact pair assignment](assembly.md#cable) before stripping.

**Next** · [Identify and verify the encoder](identify.md) · [Prepare the bare ESP32](software.md)
"""

PAGE = """<!doctype html>
<html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>DRC SST · Parts checklist</title>
<style>
*{box-sizing:border-box}body{max-width:1120px;margin:auto;padding:1rem;font:16px/1.5 system-ui;color:#183544;background:#f3f6f7}
header{background:#102e41;color:white;padding:1.5rem;border-radius:12px}
h1,h2,p{margin:.5em 0}h2{margin-top:1.5em}h3{margin:0;font-size:1.06rem}
section{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(300px,100%),1fr));gap:16px}
article{background:white;border:1px solid #d5e0e4;border-radius:12px;padding:1rem;display:flex;flex-direction:column;gap:.45rem}
img{width:100%;height:180px;object-fit:contain}small{color:#485e6b}a{color:#00655f}
label{cursor:pointer;display:flex;gap:.5rem;align-items:center;font-weight:650;margin-top:auto;padding-top:.7rem;border-top:1px solid #c8d6db}
input{width:1.25rem;height:1.25rem;accent-color:#00655f}article:has(:checked){outline:2px solid teal}
aside{position:sticky;top:.35rem;background:#006961;color:white;padding:.7rem 1rem;margin-top:.7rem;border-radius:8px;font-weight:bold}
@media print{aside{position:static}article{break-inside:avoid}section{display:block}img{height:115px}body{font-size:11pt}}
</style>
<header><small style="color:#84d7cd">DRC SST / E1</small><h1>What do you still need?</h1>
<p>Verify the plug and exact probe variant first. Use the written specifications. Some photos show related parts.</p>
<p>Select items to add to your estimate. No shipping, fixture or consumables. Print to keep your selections.</p></header>
<aside aria-live="polite">Selected items · <output id="totals">0.00 PLN + 0.00 USD</output></aside>
<noscript>Enable JavaScript for totals or use the printed prices.</noscript>
"""
FOOT = """<p>December 2026 planning figures. See parts.md for workshop supplies and assumptions. Photo credits in assets/credits.md.</p>
<script>
function update(){
  const sums={PLN:0,USD:0}; let unknown=0;
  for (const item of document.querySelectorAll('input:checked')){
    if(item.value==='quote') unknown++;
    else sums[item.dataset.currency]+=Number(item.value);
  }
  document.getElementById('totals').textContent=Object.entries(sums)
    .map(([unit,cents])=>(cents/100).toFixed(2)+' '+unit).join(' + ')+(unknown?' + plug quote':'');
}
document.addEventListener('change',update);
window.addEventListener('pageshow',update);
</script></html>
"""


def build():
    with (DOCS / 'parts.csv').open(encoding='utf-8', newline='') as file:
        rows = list(csv.DictReader(file))
    md, html = [INTRO], [PAGE]
    for category, items in groupby(rows, key=lambda item: item['group']):
        md += ['## ' + category, '', 'Local photo | What to search for | Quantity × price | What to verify',
               '---|---|---|---']
        html.append(f'<h2>{escape(category)}</h2><section>')
        total = Decimal('0')
        for r in items:
            image = '../assets/' + r['photo']
            if not (DOCS / image).is_file():
                raise FileNotFoundError(image)
            name, note, check = r['name'], r['photo_note'], r['check']
            qty, unit, value = int(r['quantity']), r['currency'], r['unit_price']
            price = Decimal(value or '0') * qty
            total += price
            count = f"{qty} {r['unit']}"
            cost = f'{count} × {value} {unit}' if value else count + ' · quote'
            links = [(label, r[key]) for label,key in [('Listing','listing'),('Catalogue','catalogue')]
                     if r[key].startswith('https://')]
            refs = ' · '.join(f'[{label}]({url})' for label,url in links)
            md.append(f'<img src="{image}" width="175" alt="{escape(note)}"><br>{note} | '
                      f'**{name}**<br>{refs} | {cost} | {check}')
            a = ' · '.join(f'<a href="{escape(url)}">{label}</a>' for label,url in links)
            cents = int(price*100) if value else 'quote'
            html.append(f'<article><a href="{image}"><img src="{image}" loading="lazy" alt="{escape(note)}"></a>'
                        f'<small>{escape(note)}</small><h3>{escape(name)}</h3><div>{a}</div><p>{escape(check)}</p>'
                        f'<label><input type="checkbox" value="{cents}" data-currency="{unit}" '
                        f'aria-label="Include {escape(name)}">{escape(cost)}</label></article>')
        html.append('</section>')
        md.append('')
        if category != 'Instrument':
            md.extend([f'Group subtotal **{total:.2f} {unit}**', ''])
        if category == 'Reader':
            assert total == Decimal('116.43')
        if category == 'Optional supply':
            assert total == Decimal('32.67')
    return {'parts.md':'\n'.join(md+[TOOLS]), 'shopping.html':'\n'.join(html+[FOOT])}


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--check', action='store_true', help='fail if generated documents are stale')
    args = parser.parse_args()
    for name, body in build().items():
        if args.check:
            if (DOCS / name).read_text(encoding='utf-8') != body:
                parser.error(f'Regenerate {name} with python3 scripts/parts.py')
        else:
            (DOCS / name).write_text(body, encoding='utf-8')
