# Repeat the build checks on another probe

Use one verified reader and cable with compatible probes **one at a time**. No reflash or low-voltage sweep is required. Power the encoder off first, then unplug USB before swapping. Use a local code for each unit. Keep serial numbers, seller details, raw photos and unfiltered logs outside the repository.

Copy this page into the ignored `private` directory for each unit. Change the filename before starting another record.

```bash
mkdir -p private
cp -n docs/unit-check.md private/unit-02.md
```

## Identification and power

| Record | Entry |
|---|---|
| Unit code, date, operator | |
| Exact model and voltage on this unit | |
| Pin drawing, orientation and verification method | |
| VCC, return and shield contacts, measured bond | |
| A+, A−, B+, B− and any other signals | |
| Lead resistance and resistance both ways with power off | |
| Rated startup, running and maximum current with two loads, source | |
| Supply type, verified limit, empty plug polarity and voltage | |
| Loaded voltage at probe, current, mode and any heating | |

- [ ] Key, thread and plug match. The probe moves axially and returns freely.
- [ ] [Pinout and electrical conditions](identify.md) are independently confirmed. Resolve discrepancies before applying power.
- [ ] Isolated cable passes continuity and short checks, including 2 to 9 open for this harness.
- [ ] [Assembly and power checks](assembly.md#first-power) pass. Both differential pairs have the expected load, both receiver rails are correct, returns are common.
- [ ] The [firmware settings](software.md#live-readings) match. A gentle hand press gives positive counts and returns near zero. No unexpected index, resets or alarms.
- [ ] Record the reference check below. Power down in order after use.

## Mechanical reference

Fixture, reference standard, measured step, uncertainty, temperature and preload ____________________

| Cycle | Initial count | Pressed count | Travel counts | Return count | Error from original start | Stationary spread |
|---|---|---|---|---|---|---|
| 1 | | | | | | |
| 2 | | | | | | |
| 3 | | | | | | |

Run [the reference command](software.md#reference-check). Repeat at different positions. Travel equals pressed count minus the preceding start. Divide travel by the known step in mm. Compare with 1,000 counts/mm nominal. Record any drift, reversals, unexplained offsets, loose hardware or changes to the wiring.

**Result for this unit** — unchecked / stop for investigation / functional hand test passed / checked against stated reference.

This form documents your observations. A successful hand test alone cannot establish accuracy.
