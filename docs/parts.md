# Shopping guide

**Start with the plug.** The one used here came with the instrument. A loose probe with no matching plug can be the most expensive option. Read the [seller checklist](identify.md) before paying. Ask for the manufacturer's current limits for your exact unit.

The table preserves the search terms, photos, quantities and prices even if every shop link disappears. Open the **catalogue** for the specified model where available. Local pictures marked as examples illustrate only a feature. **Use the written specification when ordering.** See [photo credits](../assets/credits.md).

## Budget for one reader

The December 2026 Polish shopping list came to **116.43 PLN** for reader parts and cable, or **149.10 PLN** with the optional wall supply and adapter. The reader subtotal includes spare pins, complete packs and 3 m of cable. It excludes the instrument, tools, fixture and shipping. The same reader can check multiple verified probes one at a time.

The prices below are planning examples. The surplus asking price is in **USD**, with no guarantee of availability or of an included plug. A [second listing for the exact suffix](https://www.radwell.de/en-DE/Buy/DYNAMICS%20RESEARCH/DYNAMICS%20RESEARCH/SST-10-N4-96C-S558) identifies the discontinued product. The tool prices are separate examples. Borrow a bench supply and meter if possible.

[Spreadsheet data](parts.csv) · [Local shopping checklist](shopping.html) · [Five printable bench cards](bench-cards.pdf)

Open `docs/shopping.html` from a downloaded copy of the whole repository. Select the items still needed. The totals update locally, with no tracking or account. Reloading may clear your selection.

## Instrument

Local photo | What to search for | Quantity × price | What to verify
---|---|---|---
<img src="../assets/photos/connector.jpg" width="175" alt="E1 body connector"><br>E1 body connector | **Dynamics Research Corp. (DRC) SST-10-N4-96C-S558**<br>[Catalogue](https://www.radwell.com/Brand/DYNAMICS%20RESEARCH?CategoryId=6042&Page=2&TopCategoryId=61) | 1 probe × 600.00 USD | Surplus asking price in USD. Require the exact suffix, +5 V marking, spring return, intact ball tip and seller confirmation of pinout and current. Get a fresh quote.
<img src="../assets/photos/plug-sockets.jpg" width="175" alt="E1 mating face"><br>E1 mating face | **Matching threaded nine-socket cable plug with shell, nut and gland**<br> | 1 set · quote | Require it with the probe. No separate price or confirmed part number. Check key, 8 + 1 contacts, thread pitch, gland size and solder cups.

## Reader

Local photo | What to search for | Quantity × price | What to verify
---|---|---|---
<img src="../assets/photos/components.jpg" width="175" alt="Black board, USB at right"><br>Black board, USB at right | **ESP32 DevKit V1 • ESP-WROOM-32 • 30 pins • 4 MB • CP2102**<br>[Listing](https://allegro.pl/oferta/18973894111) · [Catalogue](https://imzstore.pl/produkt/esp32-devkitc-30-pin-cp2102/) | 1 board × 33.27 PLN | Classic ESP32. Verify two rows of 15, Micro-B and the GPIO labels on card 4. Reject a different footprint for this layout.
<img src="../assets/photos/placement.jpg" width="175" alt="Two blue boards on the right"><br>Two blue boards on the right | **Waveshare RS485 Board (3.3V) • SKU 4777 • SP3485**<br>[Listing](https://allegro.pl/oferta/12945513408) · [Catalogue](https://www.waveshare.com/product/rs485-board-3.3v.htm) | 2 boards × 13.64 PLN | One per channel. Match VCC, GND, RO, DI, RSE and A/B screw terminals. Check for 120 Ω on each. Avoid the 5 V MAX485 version.
<img src="../assets/photos/underside.jpg" width="175" alt="Green board, solder side"><br>Green board, solder side | **Double-sided isolated-pad perfboard • 70 × 90 mm**<br>[Listing](https://allegro.pl/oferta/12447860495) | 1 board × 8.26 PLN | 2.54 mm pitch. Match 31 columns × 26 rows of separate plated holes. Avoid stripboard with connected tracks.
<img src="../assets/parts/cable.jpg" width="175" alt="Pair example only. Different jacket, colours and foil shield."><br>Pair example only. Different jacket, colours and foil shield. | **LAPP UNITRONIC LiYCY (TP) • 0035802 • 4 × 2 × 0.25 mm²**<br>[Listing](https://allegro.pl/oferta/18112216836) · [Catalogue](https://www.lapp.com/en_US/us/unitronic-liycy-tp/p/0035802) | 3 m × 5.42 PLN | Buy one continuous piece of flexible cable with copper braid. Cut about 2 m and reserve 1 m. Check red/blue, grey/pink, green/yellow and white/brown. Avoid Ethernet cable for this plan.
<img src="../assets/parts/cap.jpg" width="175" alt="Through-hole example"><br>Through-hole example | **100 nF (0.1 µF) 50 V radial ceramic capacitors • 104**<br>[Listing](https://allegro.pl/oferta/8428944889) | 1 10-pack × 2.90 PLN | Use three non-polarised parts. Check lead spacing for adjacent pads. 104 means 100,000 pF.
<img src="../assets/parts/ff.jpg" width="175" alt="Wire example with two female ends"><br>Wire example with two female ends | **Insulated jumper wires • 17 cm • male to female • 2.54 mm**<br>[Listing](https://allegro.pl/oferta/17961472674) | 1 40-pack × 7.54 PLN | Cut off the ends for the soldered layout or use flexible insulated hookup wire. Allow 11 links plus a common return and shield pigtail.
<img src="../assets/parts/pins.jpg" width="175" alt="Shorter 16-pin example"><br>Shorter 16-pin example | **Breakaway straight male pin header • 1 × 40 • 2.54 mm**<br>[Listing](https://allegro.pl/oferta/18833011004) | 1 strip × 2.52 PLN | Spare for unpopulated holes. Check supplied headers first. Two lengths of 15 and two of 5 use the whole strip.
<img src="../assets/parts/shrink.jpg" width="175" alt="Tubing example"><br>Tubing example | **YATO YT-06866 assorted heat-shrink tubing**<br>[Listing](https://allegro.pl/oferta/17391618658) | 1 kit × 9.51 PLN | Choose diameters that slip over the cups and shrink around each wire. Cover the braid tail and unused ends too.
<img src="../assets/parts/tie.jpg" width="175" alt="Similar cable ties"><br>Similar cable ties | **Vorel 73892 nylon cable ties • 2.5 × 100 mm**<br>[Listing](https://allegro.pl/oferta/15959293296) | 1 100-pack × 2.60 PLN | Strain relief at the reader. Clamp the jacket clear of sharp edges and give the conductors slack.
<img src="../assets/parts/micro.jpg" width="175" alt="Micro-B connector example"><br>Micro-B connector example | **Akyga AK-USB-01 • USB-A to Micro-B • 1.8 m**<br>[Listing](https://allegro.pl/oferta/17618810595) · [Catalogue](https://www.akyga.com/products/136-cable-usb-a-usb-micro-b-1-8m-ak-usb-01.html) | 1 cable × 6.29 PLN | Check data support and both computer and board sockets. An LED can light with a charge-only cable.

Group subtotal **116.43 PLN**

## Optional supply

Local photo | What to search for | Quantity × price | What to verify
---|---|---|---
<img src="../assets/parts/dc5.jpg" width="175" alt="Shape only. Different 4 A UK adapter."><br>Shape only. Different 4 A UK adapter. | **Akyga AK-TB-08 regulated 5 V DC 1 A • 5.5 × 2.1 mm**<br>[Listing](https://allegro.pl/oferta/14468753761) · [Catalogue](https://www.akyga.com/products/538-power-supply-ak-tb-08-5v-1-0a-5w-5-5-x-2-1-mm.html) | 1 supply × 28.97 PLN | Later use only, after validating current and polarity. Check local mains plug, DC barrel and centre polarity. 1 A is capacity. This adapter cannot set a bench current limit.
<img src="../assets/parts/jack.jpg" width="175" alt="Choose female. Screw version shown."><br>Choose female. Screw version shown. | **Female DC barrel socket • 5.5 × 2.1 mm to two terminals**<br>[Listing](https://allegro.pl/oferta/17622343270) | 1 adapter × 3.70 PLN | Spring or screw terminals. Check the centre and sleeve paths with a meter. Secure all strands and insulate the terminals.

Group subtotal **32.67 PLN**

## Workshop

Local photo | What to search for | Quantity × price | What to verify
---|---|---|---
<img src="../assets/parts/rigol2.jpg" width="175" alt="Control example. Rigol DP832 shown."><br>Control example. Rigol DP832 shown. | **KORAD KD3005P adjustable DC bench supply with leads**<br>[Listing](https://allegro.pl/oferta/11449378091) · [Catalogue](https://kamami.pl/zasilacze-laboratoryjne/561739-korad-kd3005p-5906623435517.html) | 1 set × 390.00 PLN | Borrow if possible. Need 5 V DC, adjustable current limit, output switch, current and voltage display, CV/CC indication and insulated leads.
<img src="../assets/parts/utm.jpg" width="175" alt="Related UT33C model shown"><br>Related UT33C model shown | **UNI-T UT33C+ digital multimeter with leads**<br>[Catalogue](https://termoplus.pl/ut33c-plus.html) | 1 set × 47.17 PLN | DC volts including 5 V, resistance and audible continuity. Add fine insulated clips for the connector. Use the V/Ω and COM jacks here.

Group subtotal **437.17 PLN**

## Gather these workshop supplies too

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
