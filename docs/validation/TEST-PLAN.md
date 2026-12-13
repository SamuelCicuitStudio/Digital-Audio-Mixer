# Verification plan — initial backlog

All tests are NOT RUN. Acceptance limits marked TBD must be set during requirements work. No results are implied by the test list.

| Test | Requirement | Verification |
|---|---|---|
| V01 | REQ-AUD-001/002 | Analog gain, headroom, input impedance, EIN, THD+N, phantom switching and fault/hot-plug protection using safe test fixtures; numeric limits TBD. |
| V02 | REQ-AUD-003/004/005 | Check active and disabled slots for every approved channel mode. Route individual signals to main and AUX; verify fader/pan/mute, processing, independent mixes and clipping behavior. |
| V03 | REQ-LAT-001/002 | Measure analog-to-analog delay and group delay across modes; compare approved target at worst agreed DSP load. |
| V04 | REQ-LAT-003 | Saturate USB/network, stall clients, unplug cables, restart application CPU; check local sample continuity and output artifacts. |
| V05 | REQ-USB-001/003 | Confirm SuperSpeed enumeration; full-duplex isochronous streaming at each approved channel/rate combination, sustained error reporting. |
| V06 | REQ-USB-002/004 | ASIO DAW capture/playback and round trip at supported buffer sizes; routing, sample-rate changes, direct monitoring and reconnect. Verify driver license separately. |
| V07 | REQ-NET-001/002/003 | Check the summary display, shared USB, LAN, SYNC, SYS and SIG indications and software-only input meters. Check offline Gigabit control and dual-band hotspot access, authentication, concurrent clients, meter accuracy, reconnect and control consistency. Map coverage, dropouts and Main playback across an agreed venue route with the antenna fitted freestanding and in a populated rack, under USB and network load. |
| V08 | REQ-MON-001/002/003 | Send different signals to Main L/R, IN 04, AUX 2 and a personal mix. Switch receiver cues in the app. Confirm that the front jack, phone and PC still reproduce only Main L/R and that PA, physical AUX and other receivers stay unchanged. Verify the pack works with phone playback stopped. Check any approved processing taps on the pack only. |
| V09 | REQ-HW-002/003 | Start with no computer connected. Verify clock drift, phase alignment, startup, reset, output mute, input loss and recovery. Log sustained and peak input demand, rail behavior, audio noise and temperature at idle and with simultaneous phantom, audio, USB and network loads. Repeat long runs freestanding and in a populated rack against the [power budget](../research/POWER.md). |
| V10 | REQ-HW-001 | KiCad ERC/DRC, PCB stackup and review, manufacturing package; compliance and safety scope to be defined. |
| V11 | REQ-MECH-001/002/003/004/005 | Follow the [2U fit test](#v11-mixer-fit) on the table and in a populated 19-inch rack. Record the measured minimum gaps, obstruction checks, loaded dimensions and carry weight. |
| V12 | REQ-SYS-001 | Record the enclosure, board, FPGA, firmware and application revisions. Run the [live-show profile](../ROADMAP.md#first-milestone) on that assembly. Trace a labeled input through the application, main and AUX outputs, USB capture and remote listen. Compare routing and timing against the agreed profile. |
| V13 | REQ-SRC-001 | Starting from one public release, locate the editable CAD, KiCad, FPGA and software sources, parts list, build instructions and applicable notices. Rebuild the fabrication outputs and programmable images using the documented tools. Record any missing, inaccessible or incompatible dependency. |
| V14 | REQ-LINK-001/002 | Feed distinct signals to one, two, three and six units in stages. Connect each LINK B to the next LINK A. Use one USB cable from the master. Verify discovery, targeted gain, shared control, receiver cue, one ASIO device and simultaneous recording of each [mapped input](../architecture/LINKED-MIXERS.md#group-channel-map). Check control LAN independently. Test PC Ethernet audio separately when a driver and protocol are available. |
| V15 | REQ-LINK-003 | Send a common signal to the first and last units. Measure drift, skew, dropouts and local versus linked delay under load. Disconnect the PC, interrupt the chain and restart a middle mixer separately. Check local continuity, silent reserved channels for missing units, fault indication, synchronization recovery and stable channel assignments. |
| V16 | REQ-MON-002/003/004/005 | Compare both faces for grip, pocket fit, closed thickness, weight, clip security and volume, mute and power access. Verify charging and status feedback. Change the range using the arrows, check mismatched and matched states, confirm the app’s cue stays assigned and no pack button can change it. Check isolation, recovery, audio delay and dropouts. |
| V17 | REQ-CTRL-001 | Connect an external surface via USB-A. Confirm fader, bank and button feedback on the phone, tablet and controller. Disconnect it and verify that the audio mix continues. Record tested models and modes individually. |

Each result must record test ID, date, operator, hardware/firmware/RTL versions, instrument setup/calibration, configuration and load, expected limit, measured values, raw evidence path, result and anomalies. Use FAIL, PASS, BLOCKED or NOT RUN; do not mark an engineering gate passed on incomplete evidence.

## V11 mixer fit

Use the [panel positions and space limits](../decisions/ADR-008.md) and the [paper procedure](../architecture/PRODUCT-CONCEPT.md#fit-check). Record a separate result for each step. The drawing checks cover nominal rectangles only.

| Check | Record and acceptance condition |
| --- | --- |
| Chassis | Measure the opening at the left, centre and right of both panels. Record offsets from the top and sides, panel thickness, all screw positions and required tool access. Check the assumed 61.77 mm opening against these readings. |
| Connector sample | Mount both orientations with the intended supports. Measure outer gap to each bracket and minimum gap between opposing terminals, including hardware, insulation and bends. Compare with 1.085 mm and 2.00 mm nominally. Require positive clearance at worst-case tolerances and adequate assembly access. |
| Fully patched front | Fit all 26 leads plus the headphone plug. Release IN 3, IN 9, AUX 4 and AUX 10 individually with neighbours connected and without rear access. Check label and display visibility, latch travel, panel deflection and plug support. |
| Rack | Fit the supplied ears without feet. Install adjacent units at 2U pitch. Check mounting screw access, support, both covers, both antennas, power switch, USB, LAN and both LINK plugs. Measure cable projection from both panels and overall depth. Require free access and no pinched cables. |
| Carry and cooling | Weigh the assembled mixer and [complete kit](../architecture/PRODUCT-CONCEPT.md#one-box-in-two-setups) separately. Check stability on feet with cables fitted, safe one-person handling, stacking, board mounting and lid clearance. Link V09 temperature results for the unvented case on a table and in a rack. Keep acceptance open where limits are undecided. |
