# Cable, soldering and first power

[Home](../README.md) · [Buy parts](parts.md) · [Print the five bench cards](bench-cards.pdf) · [Record your checks](unit-check.md)

**Start here only after [identifying the probe](identify.md).** The following numbered map is for E1. Run the [bare ESP32 test](software.md#prepare-a-bare-board) before connecting either receiver.

Use a clear, insulated work surface. Remove USB, disconnect the encoder and unplug the low-voltage supply before soldering, moving clips or measuring resistance. Let the capacitors discharge. Check for zero DC voltage first. Keep red in **V/Ω** and black in **COM** for these tests. Never put a meter in current mode across a supply. Use the bench supply display for current. Keep mains equipment closed. See the [meter precautions](https://assets.fluke.com/manuals/88v_____umeng0000.pdf#page=13) and the manual for your own meter.

## Contact map

![Three views of the keyed nine-pin plug and pair assignments](../assets/diagrams/card-1.png)

Hold the key at **12 o’clock**. The encoder's outside pins and the plug's **solder cups** have **2 left, 1 right** at the top. Looking into the loose plug's **holes** gives **1 left, 2 right**. Pin 9 is central. Check the moulded numbers and prove the mirror with a meter.

| Contact | Label / function | Inside E1 | UA9638CP pin or check | LAPP core | Reader end |
|---|---|---|---|---|---|
| 1 | H / +5 V | Red | 1 VCC | Red | Encoder supply +5 V |
| 2 | D / 0 V | Black beside red | 4 GND | Blue | Supply − and ESP32 GND |
| 3 | A / A+ | Green | 8 1Y | Grey | M1 terminal A |
| 8 | K / A− | Orange | 7 1Z | Pink | M1 terminal B |
| 4 | B / B+ | Blue | 6 2Y | Green | M2 terminal A |
| 7 | E / B− | Yellow | 5 2Z | Yellow | M2 terminal B |
| 9 | F / shield | White to eyelet | Eyelet and second black wire | Braid via insulated tail | Insulate here |
| 5, 6 | Unused | Empty cups in photos | No index on E1 | None | Leave empty |

Letters associate nameplate **functions** with the wiring traced on E1. Internal blue goes to 4. Cable blue goes to 2. **Never apply power to 4 and 7.** They are the B signal pair. Signal minus wires carry data and must remain separate from ground.

## Cable

Use one continuous length of [LAPP 0035802](https://www.lapp.com/en_US/us/unitronic-liycy-tp/p/0035802), about 2 m for this build. The [core identification chart](https://imager.lapp.com/e/lapp/cy37ARiqM_0KKX0I8Pbcqg~~/T9_Core_ID_code_as_per_VDE_colour_code_int.pdf#page=2) is a cross-check. Inspect the actual twists. Label both ends if the colours differ.

1. With the plug loose, map each socket to its solder cup. Measure all combinations for unwanted continuity and check each contact against the metal shell. Inspect around the key for stray solder. Confirm an unforced dry fit with the encoder disconnected from everything, then separate the halves.
2. Slide the nut, gland, shell and any overall sleeve onto the cable in assembly order. Expose **15 mm of outer jacket length at the plug end** for this shell. The first 25 mm trial left too much exposed. Avoid nicking the braid or core insulation. Dry-fit the gland so it grips the jacket.
3. Identify the four twisted pairs. Keep twists close to the cups. Slide individual heat-shrink sleeves well back. Strip each conductor only as far as the cup accepts. Tin sparingly and practise on an offcut first.
4. Gather the braid into a short insulated pigtail. Solder that to **9** first. Sleeve the joint and capture every strand. Leave 5 and 6 empty. Insulate white and brown **separately at both ends**.
5. Wire 3/8, 4/7 and 1/2 per the table. Protect each finished joint. No solder spikes or bare wire should reach another contact, the shield or the shell. At the reader end insulate the braid so it cannot make a second bond.
6. With both ends free, check each socket to its intended core or braid for near-lead resistance. Check every other socket against that core, every pair of sockets and each socket to the shell for isolation. **2 to 9 must be open in the loose cable.** E1 itself has continuity there. Do not add a cable jumper.
7. Close the shell and tighten the strain relief on the jacket. Repeat the checks while gently flexing near the gland. Label the plug and cable with the verified instrument variant.

## Reader

**M1** receives channel A and sits farther from the ESP32. **M2** receives channel B and sits closer. The modules are rotated 180° relative to each other. Each board converts one differential pair. [Waveshare's manual](https://files.waveshare.com/upload/9/95/RS485-Board-UserManual.pdf#page=2) describes receive mode. The [schematic](https://files.waveshare.com/upload/b/bf/RS485-Board-Schematic.pdf) shows the built-in termination. Use the [3.3 V SP3485](https://www.maxlinear.com/ds/sp3485.pdf) version.

| Component side, USB left | Solder side, USB right |
|---|---|
| ![Component placement](../assets/photos/placement.jpg) | ![Unwired solder side](../assets/photos/underside.jpg) |

The photos show the module joints **before the links and capacitors**. The overlays below show what to add. If your board is already wired, audit the endpoints before changing anything.

### Place the boards

1. Measure resistance across each unpowered, isolated module's A and B screws. Both E1 receiver modules read about **120 Ω**. No additional terminating resistor is needed with this version.
2. Dry-fit the ESP32 and modules on isolated pads. Keep USB, screw terminals and buttons accessible. Orient the assembly like the photos. Check that the screw terminal accepts the stripped conductor without a neighbouring part blocking entry. Confirm no adjacent holes are joined by tracks.
3. Tack opposite ends, check alignment and clearance, then solder each remaining header pin. Trim sharp leads. Verify continuity from each printed component-side pin to its own underside joint. Avoid soldering on an electrically conductive mat.

### Set receive mode

Count each column of five joints **from the top of the solder-side photo**.

| Board | 1 | 2 | 3 | 4 | 5 | Two short links |
|---|---|---|---|---|---|---|
| M1, upper middle | VCC | GND | RO | DI | RSE | 4–5 and insulated 4–2 |
| M2, left edge | RSE | DI | RO | GND | VCC | 1–2 and insulated 2–4 |

![Four links on the actual underside](../assets/diagrams/card-3.png)

Route **around** the middle RO pad. On each board verify GND, DI and RSE are common. This disables the transmitter and enables the receiver. Ensure RO remains separate. RSE is the direction input on the five-pin header. Leave the modular jacks unused and never connect them to Ethernet or PoE.

### Add seven longer wires

P and Z are the **two rows of 15 ESP32 solder joints**, P above Z. Count each from the **right-hand USB end**. P1 means the first actual ESP32 joint in row P. Ignore the large pads along the edge of the green board. Follow the printed pin names on your DevKit if its layout differs and redraw the plan first.

![All eleven jumpers on the back of the perfboard](../assets/diagrams/card-4.png)

| Wire | From | To | Why |
|---|---|---|---|
| 1 | P2 GND | P8 D25 | Hold unused index low with this sketch |
| 2 | P2 GND | M1 GND | Return |
| 3 | Z2 GND | M2 GND | Return |
| 4 | M1 RO | P10 D32 | A logic input |
| 5 | M2 RO | P9 D33 | B logic input |
| 6 | Z1 3V3 | M1 VCC | Receiver power |
| 7 | Z1 3V3 | M2 VCC | Receiver power |

Check P2 and Z2 already have continuity through the DevKit. Solder just the ends of insulated wires. Crossings in the drawing have no junction. Leave **P1 VIN**, D26 and D27 free. This sketch uses D25 as an input. Remove the D25 ground link before repurposing the board with firmware that might drive it.

### Fit the three capacitors

![C1 and C2 close-ups and the C3 connection](../assets/diagrams/card-5.png)

Use non-polarised **100 nF** ceramics, often marked **104**. Either orientation works. Keep leads short, separated and insulated where needed. Solder one lead to each named pad. Never bridge the two pads with wire.

- **C1** across M1 VCC and GND, top two joints (1–2).
- **C2** across M2 GND and VCC, bottom two joints (4–5).
- **C3** across the separate encoder supply at the cable entry, red to blue. Use separate insulated junctions for positive and return.

### Land the cable

With both supplies off and the probe unplugged, land grey/pink at M1 A/B and green/yellow at M2 A/B. Read the silk screen at each screw. Tug gently on the insulated wire to confirm capture. Connect **red only to encoder +5 V and its side of C3**. Join **blue, supply negative, the other side of C3 and a dedicated wire to ESP32 GND**. Keep the two positive rails separate. Secure the outer jacket to the board. Insulate exposed joints and support the board on nonconductive standoffs.

## First power

![Shared return with separate 5 V and USB supplies](../assets/diagrams/card-2.png)

Use a regulated low-voltage supply suitable for sharing its return with the USB computer. For an unfamiliar instrument use an adjustable, current-limited bench supply and verified limits from the manufacturer or a qualified technician. **There is no established safe startup limit for S558 in this project.** Do not adopt E1's experimental current settings or raise a limit to force 5 V. A wall adapter offers no adjustable limit.

| Stage | What to measure | Proceed only if |
|---|---|---|
| Everything unplugged | Check every wire against the table. Test 3V3, VIN, +5 V, GND and both RO paths for unintended shorts. | The only ground connections are intentional. Capacitors may cause a brief transient. Stop for a persistent short. |
| Cable attached to reader only, no supplies | Across plug sockets 3–8 and 4–7, then socket 2 to ESP32 GND. | About 120 Ω per pair and a direct return. About 60 Ω suggests duplicate termination. |
| USB alone, probe detached | DC volts from each receiver VCC to its GND. Run [one reading](software.md#live-readings) to confirm the reader identity. | Around 3.3 V on both. Idle logic levels without the probe have no diagnostic value. Disconnect USB. |
| Free plug, probe still detached | Attach insulated probes with power off. Looking into the holes, key up, red on **1 upper left**, black on **2 upper right**. Enable USB then the verified 5 V supply. | About **+5.00 V**, correct sign. Check your supply's DC adapter polarity even if marked. Turn off encoder power, then remove USB. |
| Verified probe attached, both supplies initially off | Mate gently. Attach insulated measuring clips at safe near-probe test points or a verified breakout. Power USB first, then encoder. Check **loaded** voltage, current and supply mode. | For a confirmed +5 V ±5% unit, 4.75–5.25 V at the encoder, voltage regulation, expected current, no heating. A reading at the source alone misses cable drop. |

**Stop immediately** for wrong polarity, unusual heat, supply current limiting, unexpected current or out-of-range voltage. Turn off encoder power first, then USB. Disconnect before corrections. Use the same shutdown order at the end of a successful run. Do not change probes live.

**Next** · [Press, release and check direction](software.md#live-readings) · [If a check fails](troubleshooting.md)
