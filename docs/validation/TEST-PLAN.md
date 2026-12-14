# Verification plan — initial backlog

Active hardware tests are NOT RUN. The standard mixer must pass V19. V16, V20 and V21 apply only to the future FLEX Monitor kit. V17 is deferred with USB control surface support. Acceptance limits marked TBD must be set during requirements work. No results are implied by the test list.

| Test | Requirement | Verification |
|---|---|---|
| V01 | REQ-AUD-001/002 | Analog gain, headroom, input impedance, EIN, THD+N, phantom switching and fault/hot-plug protection using safe test fixtures; numeric limits TBD. |
| V02 | REQ-AUD-003/004/005 | Exercise 6/6, unequal splits, mixed rows and all-input and all-output assignments. Where outputs are available, route wired band mixes to line sends. Check a stereo AUX pair and separate mono sends in the 6/6 patch. Check fader, mute, pan, clips and Main L/R in each case. Supply playback or linked sources when no local inputs are assigned. |
| V03 | REQ-LAT-001/002 | Measure analog-to-analog delay and group delay across modes; compare approved target at worst agreed DSP load. |
| V04 | REQ-LAT-003 | Saturate USB/network, stall clients, unplug cables, restart application CPU; check local sample continuity and output artifacts. |
| V05 | REQ-USB-001/003 | Confirm a single USB-C connection to the PC with the mixer enumerating as a SuperSpeed audio device. Verify device-only operation, no downstream host port, full-duplex streaming at each approved rate and channel count, and sustained error reporting. |
| V06 | REQ-USB-002/004 | ASIO DAW capture/playback and round trip at supported buffer sizes; routing, sample-rate changes, direct monitoring and reconnect. Verify driver license separately. |
| V07 | REQ-NET-001/002/003 | Check the summary display, shared USB, LAN, SYNC, SYS and SIG indications and software-only input meters. Check offline Gigabit control and dual-band hotspot access, authentication, concurrent clients, meter accuracy, reconnect and control consistency. Map coverage, dropouts and Main playback across an agreed venue route with the Wi-Fi antenna fitted on a table and in a populated rack. Repeat with USB audio and Ethernet active and the slot empty. |
| V08 | REQ-MON-001/006/008 | With no card, use the [example patch](../architecture/PRODUCT-CONCEPT.md#example-patch-list). Send distinct signals to Main L/R, IN 04 and the band’s wired sends on I/O 07–10. Check PHONES and ordinary phone or PC monitoring reproduce only Main L/R. Browse and edit channels, stop network playback and reconnect over Wi-Fi and Ethernet. Verify routing stays correct and wired mixes continue. |
| V09 | REQ-HW-002/003 | Start with no computer connected. Verify clock drift, phase alignment, startup, reset, output mute, input loss and recovery. Log sustained and peak input demand, rail behavior, audio noise and temperature at idle and with simultaneous phantom, audio, USB and network loads. Repeat long runs freestanding and in a populated rack against the [power budget](../research/POWER.md). |
| V10 | REQ-HW-001 | KiCad ERC/DRC, PCB stackup and review, manufacturing package; compliance and safety scope to be defined. |
| V11 | REQ-MECH-001/002/003/004/005 | Follow the [2U fit test](#v11-mixer-fit) on the table and in a populated 19-inch rack. Record the measured minimum gaps, obstruction checks, loaded dimensions and carry weight. |
| V12 | REQ-SYS-001 | Record the enclosure, board, FPGA, firmware and application revisions. Run the [live-show profile](../ROADMAP.md#first-milestone) on that assembly. Trace a labeled input through the application, Main and wired band AUX outputs, USB capture and network Main L/R playback with the slot empty. Compare routing and timing against the agreed profile. |
| V13 | REQ-SRC-001 | Starting from one public release, locate the editable CAD, KiCad, FPGA and software sources, parts list, build instructions and applicable notices. Rebuild the fabrication outputs and programmable images using the documented tools. Record any missing, inaccessible or incompatible dependency. |
| V14 | REQ-LINK-001/002 | Feed distinct signals to one, two, three and six units in stages. Connect each LINK B to the next LINK A. Use one USB cable from the master. Verify discovery, targeted gain, shared control, continuity of wired band sends with every slot empty, one ASIO device and simultaneous recording of each [mapped input](../architecture/LINKED-MIXERS.md#group-channel-map). Check control LAN independently. Test PC Ethernet audio separately when a driver and protocol are available. |
| V15 | REQ-LINK-003 | Send a common signal to the first and last units. Measure drift, skew, dropouts and local versus linked delay under load. Disconnect the PC, interrupt the chain and restart a middle mixer separately. Check local continuity, silent reserved channels for missing units, fault indication, synchronization recovery and stable channel assignments. |
| V16 | REQ-MON-002/003/004/005 | **Future kit** · Compare both faces for grip, pocket fit, closed thickness, weight, clip security and volume, mute and power access. Verify charging and status feedback. Change the range using the arrows, check mismatched and matched states, confirm the app or surface cue stays assigned and no pack button can change it. Check isolation, recovery, audio delay and dropouts. |
| V17 | REQ-CTRL-001 | DEFERRED. Direct USB control surface tests apply only if host support returns in a later revision. |
| V18 | REQ-AUD-001/002/003/005/006 | Test [manual direction changes](#v18-socket-direction), cable compatibility and phantom isolation across all positions. |
| V19 | REQ-MON-007/008 | [Standard mixer with empty slot](#v19-standard-mixer-with-empty-slot). Check complete operation plus the physical and power reservations. |
| V20 | REQ-MON-001/002/003/006/007 | **Future kit** · [One cue across the group](#flex-monitor-validation), source selection, link loss and isolation. |
| V21 | REQ-MON-004/005/007 | **Future kit** · [Wireless performance](#flex-monitor-validation), clock stability, headphone protection, power, RF and compliance. |

Each result must record test ID, date, operator, hardware/firmware/RTL versions, instrument setup/calibration, configuration and load, expected limit, measured values, raw evidence path, result and anomalies. Use FAIL, PASS, BLOCKED or NOT RUN; do not mark an engineering gate passed on incomplete evidence.

## V11 mixer fit

Use the [panel positions and space limits](../decisions/ADR-008.md) and the [paper procedure](../architecture/PRODUCT-CONCEPT.md#fit-check). Record a separate result for each step. The [CAD checks](../../mechanical/README.md#connector-checks) use nominal connector solids and an assumed panel position. Hardware acceptance is pending.

| Check | Record and acceptance condition |
| --- | --- |
| Chassis | Check 238 × 80 × 140 mm against the chosen UCS case. Record panel thickness, grooves, retainers, side plates and opening offsets. Verify available internal depth and cable exits. |
| Rear panel and controls | Compare [candidate parts](../../mechanical/PACKAGING.md#panel-seating) with physical samples. Inspect B-series fixing contact, D-series seating, all three latch travels and wrong-port insertion. Confirm full USB-C, DC and PHONES engagement, toggle sweep, SMA nut access and FLEX cover retention. Check OLED viewing angle, tail clearance and LED readability. |
| PCB fit | Place the [carrier outlines](../../mechanical/board-plan.svg) with real footprints and mounts. Confirm 13.33 mm nominally above the main PCB to the data pins and check final heights including solder, board bow and cables. Verify extraction of the top cover, fan and FLEX card. Record actual clearances and adjustment. |
| Side cooling | Run [passive and fan tests](../../mechanical/PACKAGING.md#fan-position-and-tests) in an occupied tray. Verify side plates, guards, blocked airflow, fan stall, temperatures and fan pickup in mic and headphone paths before adopting vents. |
| Connector sample | Assemble both orientations. Inspect [A, B and C](../architecture/visuals/30-panel-check.svg) on both connector types in a 1.5 mm sample at minimum reference openings. Record seating, contact marks, latch travel and grounding hardware before any alteration. Compare against 2.4 mm lateral and 1.8 mm minimum terminal allowances including solder, bends, insulation and fasteners. Check screen and lamp mounts. Require positive worst-case clearance and tool access. |
| Fully patched front | Fit twelve I/O leads, both mains and PHONES. Release I/O 03, 09, 04 and 10 individually with neighbours attached. Repeat with XLR input and custom output leads, TRS input and output leads and mixed rows. Check labels, summary screen, latch travel, panel flex and cable support. |
| Rack | Secure one box on a tray within 2U. Measure tray thickness, adjacent clearance, loaded depth and both covers. Check the 5.9 mm remaining in 2U with S feet and 8.9 mm without. Fit Wi-Fi, DC, USB-C, Ethernet and both LINK leads with FLEX covered. Check antenna movement, switch access and LINK latch release with neighbouring units fitted. Require free access without strain or pinching. |
| Carry and cooling | Weigh the assembled mixer and [complete kit](../architecture/PRODUCT-CONCEPT.md#one-box-in-two-setups) separately. Check stability on feet with cables fitted, safe one-person handling, stacking, board mounting and lid clearance. Link V09 temperature results for the unvented case on a table and in a rack. Keep acceptance open where limits are undecided. |

## V18 socket direction

The [planner](../architecture/patch-planner.html) exercises the operator’s choices. Hardware tests require an instrumented fixture and agreed electrical limits.

1. Independently vary the XLR or TRS selection while holding direction constant. Check cable totals and confirm the lead format stays selected when direction changes. Enumerate the 4,096 twelve-bit direction maps in control software. Verify one direction per number, the correct display totals, two unchanged Main outputs and independent assignments across rows. Confirm that a change to one position preserves all eleven others.
2. Starting at 6/6, change I/O 09 to input for 7/5, then I/O 02 to output for a different 6/6. Check physical signal direction at both ends. Repeat on every NCJ6FA-H for XLR input, TRS input, custom-lead XLR output and TRS output. Test both directions on the same plug format and after changing formats. Record 48 individual position and role/plug cases. Check the same slot number on a second module for unintended changes.
3. Resolve the [NCJ6FA-H voltage rating](../research/POWER.md#connector-voltage-review) for the intended operating envelope. Measure input and output isolation, phantom decay, switch timing and transients under load. Require mute through changeover, no simultaneous drive and input connection, no phantom on TRS or output paths, and no unexpected changes on Main, PHONES or unrelated cues. Establish voltage and transient limits before acceptance.
4. Test mislabelled custom leads and external phantom exposure using protected test fixtures. Simulate a connected source on an intended send, conflicting client edits, show recall, restart, disconnection during changeover and a missing linked unit. Verify that a rejected change cannot enable a driver or restore phantom. Keep affected paths muted until resolved. An unchanged live patch must survive control loss.
5. Check stable group IDs, DAW ordering and inactive capture or playback slots. Verify manual reassignment never redirects an existing cue to an unintended source. Record evidence separately for the planner, control software and physical signal paths.

## V19 standard mixer with empty slot

1. Inspect the [reservation](../architecture/WIRELESS-MONITORING.md#motherboard-reservation) in each module. Check the covered antenna position, slot clearance, retention and service path with a nonfunctional size model. Document power allowance, clock isolation, shielding and thermal margin separately. No working TX is needed.
2. With all slots empty, cold boot one mixer, then linked groups through six units. Verify no card dependency, false presence, missing clocks or boot delay waiting for a card. The UI must show no active private radio cue. Confirm the standard configuration contains no dedicated monitor transmitter or antenna.
3. Exercise analog mixing, wired AUX, Main L/R, PHONES, USB capture and playback, LINK, Wi-Fi and Ethernet simultaneously. Confirm network Main playback and control without a kit. Stop network clients and confirm local mixing continues.

## FLEX Monitor validation

These tests gate only the future accessory. Compare against [V19](#v19-standard-mixer-with-empty-slot) and the [targets and calculations](../research/WIRELESS-FEASIBILITY.md). Record the configuration, repetitions, limits and measurement uncertainty before interpreting results.

**V20 · routing and isolation**

1. Power off for each installation or removal. Verify card ID, presence, enable, reset and fault handling. Check an unknown card leaves standard mixing available. Repeat with a single card in each of the six positions, including a USB master elsewhere.
2. Use distinguishable sources for pre/post microphone and instrument inputs, physical and virtual AUX, Main L/R, subgroups, effects returns, PFL and AFL. Select local and remote taps from the app and a compatible control surface. Confirm the right source, stereo order and one stereo stream at the TX boundary. Verify no other channels travel over the radio.
3. Repeat [M6 to M3](../architecture/visuals/28-linked-cue.svg) and the longest linked route. Stop phone playback and disconnect the controller. Confirm continued private audio without a Linux audio relay. Mute the pack, change range, interrupt RF and restore it. Disconnect the source module separately. Confirm correct indication, mute on missing source and no unintended reassignment. Check unaffected Main, PHONES, USB, network Main playback and wired band sends throughout.

**V21 · performance and recovery**

1. Record payload and real overhead, DMA timing, clock drift, buffer occupancy, recovery attempts, missed deadlines, audible gaps and longest stable run at both PCM widths. Measure distributions of analog input to headphone delay, including tails, across all latency modes and link distances.
2. Compare standalone radio and front-end options. Measure sensitivity at the chosen PHY, conducted power, spectrum and coexistence on the bench. Under applicable test conditions, record losses and recovery at 50 m indoors and 100 m line of sight, with body shadow, loaded racks, other radios, both Wi-Fi bands, Ethernet and USB 3.0 traffic. Measure preamp noise and distortion with TX off and active.
3. On instrumented loads verify stereo separation, intended load range, noise, distortion, output limits, limiter action, startup, fades, mute on loss, reconnection and wrong-peer rejection. Define acceptable levels and transients before any listening trial.
4. Measure peak and average draw, ten-hour runtime objective, thermal rise, charging, depleted-cell behaviour and low-battery feedback. Include pairing, status indication, display variants and realistic headphone loads. Record EMC, RF, battery and regional compliance evidence before release.
