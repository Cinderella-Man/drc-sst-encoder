# Buy the right instrument

[Home](../README.md) · [Parts and prices](parts.md) · [Cable and reader](assembly.md)

Look for **Dynamics Research Corporation (DRC) SST-10-N4-96C-S558**. Search both the exact code and the terms *short stroke linear encoder*, *spring return*, *ball tip* and *9638 differential output*. It has a black rectangular housing and a sliding plunger. The original cable was missing. A loose matching plug came with the group of instruments.

| E1 fixed connector | Loose plug, mating face | Loose plug, solder cups |
|---|---|---|
| ![Threaded shell and pins](../assets/photos/connector.jpg) | ![Keyed socket face](../assets/photos/plug-sockets.jpg) | ![Numbered cups behind the sockets](../assets/photos/plug-solder.jpg) |
| Approx. 19.5 mm outside thread diameter | Eight sockets around a centre socket | Blue insert, keyed shell |

**Buy the mating plug with the probe.** The diameter alone does not determine the pitch, key, nose length or contact arrangement. There is no confirmed replacement part number. Ask for a photo of the actual two halves mated with the collar seated. An advertised “9-pin aviation connector” is insufficient evidence.

## Seller checklist

Ask the seller to provide the following before committing to a surplus purchase.

- [ ] Legible full model, modifier, voltage, contact legend and a photo of the actual plunger, tip, connector face and thread. Keep identifying numbers in private correspondence.
- [ ] Confirmation that the rod is straight, moves axially without binding, returns smoothly under spring force and has an intact ball. Avoid side pressure or forcing a hard stop.
- [ ] Matching plug with insert, contacts, coupling nut, shell, cable gland and strain relief, or a tested factory cable with a wiring diagram. Confirm the gland fits the chosen cable.
- [ ] S558-specific pin drawing with key orientation and viewing side. Ask where D and F are joined. Request supply tolerance, startup current, normal and maximum current with two 120 Ω loads, and any restrictions on termination or shielding.
- [ ] Evidence that both differential pairs switch. If accuracy matters, request an inspection report and return terms.

**Unconfirmed electrical data?** You can prepare the reader and run the demo while waiting. Leave the unknown encoder unpowered. Ask [Novanta](https://novanta.com/robotics-automation/contact-us/) or an instrumentation technician for help. The [bench log](bench-log.md) describes the one sample we could test.

## Why the long part number matters

Read pages 2 and 3 of the [DRC SST series sheet](https://novanta.com/robotics-automation/wp-content/uploads/sites/3/2019/05/LP-Data_Sheet-Packaged_DRC-SST.pdf#page=2). Its order key describes the standard family. The voltage field is absent from the observed code.

| Marking | Interpretation and evidence |
|---|---|
| `10` | Spring return, dust-resistant unsealed housing. Protect the mechanism from liquid and swarf. |
| `N4` | Metric N, nominal 1 µm per count with ×4 decoding. Travel option 4 is nominally 4 inches (listed as 100 mm). A hand test approached full travel without a calibrated stop. |
| `96` | No zero-reference output and a differential line driver. E1 contains a UA9638CP. |
| `C` | Standard table lists an Amphenol 165-15. The observed connection is threaded. Do not assume the standard bayonet plug or the option A AMP CPC numbering fits. |
| `S558` | Special modifier, meaning unconfirmed. E1 explicitly says **+5 VDC**. Other SST variants can require different supplies. |

The E1 nameplate maps **H** to +5 V, **D** to GND, **F** to shield, **A / K** to channel A positive / negative and **B / E** to channel B positive / negative. It also reads **D+F JUMPER**. It does not map the letters to the numbered insert or identify the location of that connection. The serial number is irrelevant to wiring.

## How we established the map

Prefer a confirmed drawing for your exact instrument. **Opening a precision encoder can contaminate it and disturb alignment.** Do not open a sealed, warranted or unfamiliar unit to follow the photos. If access requires disturbing optics, sealed adjustments, factory joints or moving parts, stop and use a qualified service shop.

E1 was already accessible for tracing. With all supplies, cable and receivers disconnected and capacitors discharged, the meter was used to trace each external pin to its actual destination. The [TI UA9638 pin functions](https://www.ti.com/lit/ds/symlink/ua9638.pdf#page=3) identify supply, return and complementary outputs. Orient the **top** of the IC with the pin-one dot on the upper left.

```text
       UA9638CP
     ┌────∪────┐
 VCC │1 •     8│ 1Y   positive
  1A │2       7│ 1Z   negative
  2A │3       6│ 2Y   positive
 GND │4       5│ 2Z   negative
     └─────────┘
```

Count down the left and **up** the right. Numbers in this diagram belong to the IC. Compare them to the separate [connector table](assembly.md#contact-map). Check for a direct, near-lead-resistance path. A buzzer sounding through other circuitry alone does not identify a trace. Record both meter directions if uncertain.

| Inside E1 | What to look for |
|---|---|
| <img src="../assets/photos/inside-face.jpg" width="300" alt="Inside the insert with key at bottom"> | Rear of the fixed connector, **key down** in this photo. Rotate the view mentally before comparing. Looking from inside mirrors the external pin face. |
| <img src="../assets/photos/harness.jpg" width="300" alt="Harness from insert to board"> | Follow the whole harness. Internal colours differ from the external cable. |
| <img src="../assets/photos/ground-lug.jpg" width="300" alt="Eyelet near the connector"> | A white wire reaches the eyelet. Of the two black wires, one is near red at the PCB, the other reaches the eyelet. |
| <img src="../assets/photos/line-driver.jpg" width="300" alt="Driver at the harness end of the board"> | Locate the 8-pin 9638 beside the harness. Pin 1 and pin 4 were the decisive supply checks. |
| <img src="../assets/photos/decoder.jpg" width="300" alt="Other signal processing ICs"> | Comparator and logic section. Leave the adjustments and optics untouched. |
| <img src="../assets/photos/signal-wires.jpg" width="300" alt="Complementary output wires"> | Trace both sides of each pair to Y and Z. Colour guesses originally reversed both signs. |
| <img src="../assets/photos/spare-contacts.jpg" width="300" alt="Unused cups at positions 5 and 6"> | Positions 5 and 6 appeared empty on E1. Never assume they are spare on another variant. |

**Decision** — if a function, voltage, key or contact differs, stop using the E1 map. Create a separate [unit record](unit-check.md). Reuse the reader only after electrical compatibility has been verified.
