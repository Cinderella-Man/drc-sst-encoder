# E1 bench log

[Home](../README.md) · [Assembly instructions](assembly.md) · [Recording formats](protocol.md#data-files)

**What worked** — one SST-10-N4-96C-S558 drove both 3.3 V receivers. The hardware counter increased on compression and came back close to the starting reading. The corrected monitor completed a live session on 31 December 2026. A reference displacement, rated current under load and the factory S558 connector drawing are still missing. Two other probes remain unverified.

> These are historical observations, including failed guesses. Use the [first power checklist](assembly.md#first-power) for a new unit. Do not copy the sequence of voltage and current settings below.

## 23–25 December 2026 · Identify the connector

The instruments came without the original cable. The loose threaded plug matched E1 mechanically. Its origin was unknown. We recorded the electrical legend, matched the solder cups to the holes and removed a stray solder bead near the key. We sought manufacturer and supplier confirmation. No authoritative S558 drawing was available during the build.

Early designs considered a Cat 6 cable and a separate AM26LV32C receiver. The final plan uses shielded LAPP twisted pairs and two complete SP3485 boards with screw terminals. Do not mix the colour schemes. A suggestion that 4 and 7 might supply power was withdrawn. **They carry channel B.**

### Early resistance checks

M was a point on the metal rim. The first column lists red then black. OL means the meter had no reading on that range.

| Red / black | As listed | Reversed |
|---|---|---|
| 4 / M and 7 / M | OL on both | 2.7 MΩ each |
| 5 / M and 6 / M | OL on both | OL on both |
| 5 / 7, 4 / 6, 4 / 7, 5 / 6 | All OL | All OL |

The last handwritten digit for 5/6 was corrected. Separate cross-checks between meters produced 11 MΩ on a YATO YT-730893 and 0.54 V and 0.65 V on two other instruments. An early “0.1” had no reliable unit. Those instrument checks give no encoder rating.

## 29–30 December · Trace the board

The [seven internal views](identify.md#how-we-established-the-map) helped identify the return, shield and 9638. Early guesses based on insulation colour reversed the polarity of **both** signal pairs. Direct continuity from contacts 3, 8, 4, 7 to driver pins 8, 7, 6, 5 respectively established Y and Z. Contact 1 reached VCC on IC pin 1, contact 2 reached GND on IC pin 4. We assigned 3/8 to A and 4/7 to B. The [complete table](assembly.md#contact-map) separates external numbering, internal colours and cable colours. A meter alone cannot prove phase order.

### Resistance after access to the board

| Black lead | Red lead | Reported reading |
|---|---|---|
| Leads together | — | Continuity, no numeric value |
| 2 | 1 | 50 Ω initially |
| 1 | 2 | 8 Ω initially |
| 2 and 9 | Orientation unspecified | Continuity twice |
| 1 and case | Orientation unspecified | 10 Ω, possible painted contact |
| 2 and case | Orientation unspecified | Continuity |
| 1 | 9 | 47 Ω initially |
| 9 | 1 | 8 Ω initially |
| 1 held still | 2 → 9 → 2 | 43 → 43 → 43 Ω |
| 2 → 9 → 2 | 1 held still | 8 → 8 → 8 Ω |

The initial orientation reports disagreed. The controlled repeats put 2 and 9 at the same potential for these checks, consistent with the D+F note. The physical jumper location and exact bond resistance remain unknown. Inside the loose cable they must remain separate. The semiconductor circuit gives polarity-dependent resistance readings. Applying Ohm's law to the 8 Ω reading would give a misleading supply current.

### Supply trials before the receivers were connected

A star means the limit came from the suggested setting. Only the 185 mA setting at a 5 V request was explicitly confirmed. A dash means no separate report. A displayed zero can be below the instrument's resolution. [CV means voltage regulation. CC means the current limit is active.](https://www.keysight.com/us/en/assets/7018-03105/application-notes/5990-8888.pdf#page=14)

| Reported V | Limit mA | Display mA | Mode | Observation |
|---|---|---|---|---|
| 0.10 | 5* | 0 | CV | Meter also showed 0.10 V at 1–2 |
| 0.20 | 5* | 0 | CV | Supply showed 0.000 A |
| 0.30, 0.40, 0.50 | 5* | 0 each | CV | At 0.50 V, IC pin 1 relative to 4 was +0.50 V |
| 0.60 | 5* | — | — | No individual result |
| 0.70 | 5* | 1.9 | — | First nonzero display |
| 0.80 | 5* | 3.1 | — | |
| 0.90 | 5* | 4.7 | — | |
| 1.00 | 10* | 6.4 | — | |
| 1.10 | 10* | — | — | 8 mA was hypothetical |
| 1.18 | 10* | 9.8 | CC | Requested 1.20 V |
| 1.20 | 12* | 9.0 | CV | Stable on repeat for 5 seconds |
| 1.27 | 12* | 12 | CC | Requested 1.30 V |
| 1.30 | 15* | 13.2 | CV | |
| 1.35 | 15* | 12.2 | CV | First report |
| 1.35 | 15* | 14.3 | — | Stable after switching back on |
| 2, 3, 4, 4.5 requested | 180* | — | — | Reported together as OK before 5 V |
| 5 requested | 180* | — | CC | No actual voltage reported |
| 4.90 | 185 | 184.3 | CC | Requested 5.00 V |
| 4.50 | — | 165 | CV | Below operating range, reported later |
| 4.80 | 185* | 177 | CV | Followed by channel checks |

**Why the estimate failed.** The photo suggested a [UA9638CP](https://www.ti.com/lit/ds/symlink/ua9638.pdf#page=5), two [SN7486N](https://www.ti.com/lit/ds/symlink/sn74ls86a.pdf#page=3) and two [LM339N](https://www.ti.com/lit/ds/symlink/lm339-n.pdf#page=6). Using example currents of 45, 30 and 0.8 mA per package respectively gave 106.6 mA. The corresponding 65, 50 and 2 mA maximum entries apply only under the IC data sheets' own test conditions. The estimate allowed another 20–60 mA for two unidentified ICs, the light source and other circuitry. E1 already exceeded the resulting rough 130–170 mA forecast at 4.80 V. The driver's 40 mA output figure cannot set the supply limit. Startup and loading two pairs add uncertainty.

The 4.90 V reading in CC does not establish a regulated 5 V operating point. Incrementing the voltage in tiny steps did not establish a safe limit for another unit. The historical tests ended without a confirmed rated current.

### Signal and cable checks

With the reader still absent, the user saw approximately **+3 V and −3 V across 3/8**, then the same change across **4/7** at different stationary positions. For repeat measurements the convention is red on 3 or 4, black on the other member of the pair. Lead orientation was not independently recorded. This established switching, without measuring timing or phase.

The plug needed **15 mm** of jacket removed. The first 25 mm trial was too long. Continuity and isolation passed on the completed loose cable. No short was reported. The pair assignments and strain relief are on [card 1](../assets/diagrams/card-1.png).

## 30 December · Build and hand test

- On the first USB cable the power LED lit but the computer saw no device. Changing to a data cable revealed the CP2102. Device permissions had to be restored after reconnections.
- A private flash backup preceded installation of the ESP32 Dev Module sketch with core 3.3.13. The four images verified at offsets 0x1000, 0x8000, 0xe000 and 0x10000. Two bare counter tests returned `C 1 2 3 4 3 2 1 0`. After reopening, A and B were high with all 100 position samples at zero.
- Each module measured 120 Ω across A/B. The [assembly photos](assembly.md#reader) predate cross-wiring. Links and capacitors were subsequently soldered. Two USB-only snapshots after assembly returned `P 0 0.000 idx=none`, `V A=1 B=1` and `R 0 0 0 100`. The bare check was skipped after assembly.
- A meter showed **+5 V at the empty plug**. During motion the probe used a wall adapter, the reader used USB and they shared a return. No supply mode, loaded voltage, loaded current or measured receiver voltage was recorded.

![E1 hand presses plotted against window number](../assets/diagrams/hand-press.svg)

| Rows in [first recording](../examples/hand-press.csv) | What happened |
|---|---|
| 1–629 | A=1, B=0 and position 0 |
| 630–685 | Several movements. Highest individual count 24,444 in window 640. Its median was 24,404. All four A/B combinations occurred in the recording. |
| 686–706 | −1 count with A=1, B=1 |
| 707 | Position −1, later window median and minimum −2, maximum −1 |
| 708–842 | Final 135 windows constant at −2 with A=0, B=1 |

There was no zero command during capture. With the nominal scale the maximum was 24.444 mm and the return was −0.002 mm. No independent displacement standard was present. A non-ASCII byte (`0xFF` at the start of an `r 60` reply) terminated the old recorder after row 842. [Reopening](../examples/reopened.csv) produced 177 windows with A=0, B=1 and count zero. A new session can reset zero. These readings cannot establish mechanical repeatability.

### Separating USB and software failures

| Event on 30 December | Evidence |
|---|---|
| Initial enumeration | Linux reported USB −32 and −71. After a cable change the bridge appeared but configuration failed. Retrying USB configuration restored the port. No root cause was proved. |
| Desktop session | The [live screenshot](../assets/photos/live.png) shows +0.001 mm and an 8.679 mm maximum. A later maximum was 12.978 mm. These were separate movements from the diagnostic recording. |
| Application disconnect | The monitor showed DISCONNECTED. Its old log preserved a previous spread of 155 counts instead of the reason. There was no corresponding Linux removal event. |
| Application restart | Restarting the application restored USB LIVE without changing firmware. A subsequent frame had −0.001 mm, minimum −0.003 mm and maximum 13.582 mm. |
| Later manual unplug | The operator unplugged USB after the trial. Linux reported −32, removal and −19. That physical unplug was a later event. |

The old log cannot tell us why the first disconnect happened. Both a bad byte and a missing sample reproduced the symptom on a simulated port. The [updated recovery logic](troubleshooting.md#usb-retry) discards a failed sample, rechecks identity on the same connection and tries a fresh window. It stops on reset, alarm, changed identity or actual port loss. The firmware did not need to change.

## 31 December · Live hardware retest

![Monitor retest with inward movement and a stable final reading](../assets/diagrams/monitor-presses.svg)

The updated desktop monitor ran against the existing USB reader and powered probe. A local observer saved only numeric window statistics from the normal reader. The opening logic levels were A=1, B=0. No automatic zero, input-drive test, firmware upload or forced disconnect was performed.

[All 3,626 windows](../examples/monitor-presses.csv) contain 50 samples each. The operator confirmed roughly full-travel movement. The wider recording also contains shorter movements. The first median was **+1 count**. Among the first three large excursions the window maxima were **104,764**, **104,746** and **104,730** counts. Subsequent peaks included 75,338, 78,145, 82,115 and 104,758 counts. The highest displayed median was 104,736. The final 1,180 windows were constant at **+2 counts**, a change of **+1 count** from the start.

There were **no logged retries, resets or disconnects** in this run. The counter passed the ±30,000 hardware range in the positive direction and returned near its start. The operator's estimate of travel and a peak reading near 105 mm do not establish the true stroke, calibration, repeatability or permissible overtravel. Do not use the peak as a travel target. This first session did not trigger a corrupted reply.

Run `python3 scripts/trace.py replay` to check all three recordings. The remaining measurement is a [known step on a rigid fixture](software.md#reference-check).

### Second live session · Recovery observed on the real device

After the recorded run, a separate desktop session encountered the same sequence **three times**. In each case the monitor logged a missing reply to `r 50`, a non-ASCII `0xFF` byte in the reply to `i` on the first recovery attempt, then restored readings after the second attempt. No corresponding USB removal was logged. The reader retained its open port. This second session is separate from the 3,626-window CSV.

The sequence is covered by `test_live_hardware_retry_sequence` in [test_reader.py](../test_reader.py). Recovery was observed on real hardware. Continued display alone cannot guarantee that no counts were lost. Verify your mechanical reference after any suspicious reading.

### Why the screen appeared stuck

The old live reader repeated empty serial reads until the general command timeout expired. During that wait, GTK still presented the previous position as USB LIVE. The host now starts resynchronising on the first empty read in continuous mode. A separate display watchdog marks a stale value as **USB WAITING** and disables zeroing. Startup, single readings, reference checks and zero acknowledgements retain their own policies.

We tested the updated GTK reader on the physical ESP32 with a controlled fault on the host. The test withheld one good window from the application and substituted a non-ASCII byte for the next identity reply. The worker requested identity again, verified it, requested a fresh sample and returned to USB LIVE on the original connection. The test never sent zero, manipulated input pins or changed firmware. This checks the software response to the observed fault sequence. It does not locate the electrical or transport fault.

### Where the 0xFF bytes appeared

On the original USB path the reader shared a hub. Three live captures showed the same sequence even with the tip steady at five counts. The serial read for `r 50` returned nothing. The next read began with **64 bytes of `0xFF`**, followed by a complete, correct identity line. A second identity check and fresh window succeeded.

We repeated the same requests directly on the CP2102 USB bulk endpoint with the Linux serial driver temporarily detached. In two of 1,479 requests, the host received a full 64-byte packet of `0xFF` **before sending any recovery command**. No sample line arrived. Both subsequent identity requests succeeded. This rules out GTK, the Python serial parser and the Linux CP210x serial driver as the source of those bytes.

Why did the serial log blame the identity request? The endpoint's maximum packet size was 64 bytes. The [Linux CP210x driver](https://github.com/torvalds/linux/blob/v7.0/drivers/usb/serial/cp210x.c#L307) requests 256 bytes. One full packet can leave a read pending until a [short packet completes the transfer](https://docs.kernel.org/driver-api/usb/usb.html). That would explain why the bad packet and the next line appeared together.

We moved the same cable to a socket on a different USB controller with no intermediate hub. The direct USB capture recorded at least **2,200 valid windows** without the fault before the capture job ended early. After we restored the normal driver, the desktop monitor accepted **5,000 windows with zero retries, resets or disconnects**, including movement and rest. The operator reported smooth tracking during presses.

The practical fix for this setup was to use the direct socket. Moving sockets also changes the controller, power path and connector contact. The evidence cannot distinguish those factors from the hub itself. The firmware and encoder wiring stayed the same. [Repeat the link check](software.md#check-the-usb-link) after moving the reader.
