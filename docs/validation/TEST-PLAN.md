# Verification plan

[Product requirements](../REQUIREMENTS.md) · [Engineering decisions](../decisions/README.md) · [Progress](../progress/STATUS.md)

**Status · Hardware tests not run.** See the [FPGA regression](../../fpga/docs/FPGA-VALIDATION-REPORT.md) for the first logic and timing results. A numerical example or a passing CAD check cannot qualify hardware. Retired test numbers are left unused.

| Test | Requirements | Acceptance evidence |
| --- | --- | --- |
| V01 | REQ-AUD-001/002/003/007/008 | Measure all twelve analog positions as inputs and outputs, both plug types, noise, gain, headroom, impedance, THD+N, crosstalk, P48, clipping, word alignment and fixed Main L/R at 96 kHz. |
| V02 | REQ-AUD-004/005 | Load the full agreed DSP graph. Check gain, EQ, dynamics, pan, sends, mute, metering and peak arithmetic. Exercise all 4,096 direction masks in logic tests. |
| V03 | REQ-LAT-001/002 | Measure local analog-to-analog impulse delay and frequency-dependent group delay under agreed maximum load at 96 kHz. Target ≤250 µs. Record bypass, DSP and linked results separately. |
| V04 | REQ-LAT-003 | Stall USB and management, reset the controller, remove the LAN and disconnect clients. Require continuous local audio and correct clock alignment. |
| V05 | REQ-USB-001/003/004/006 | Verify High-Speed enumeration, UAC2 descriptor sets, bidirectional streaming, feedback and host recovery. Measure direct and universal profiles at 48 and 96 kHz. Gate 192 kHz on endpoint and scheduling evidence. Confirm service separation. With FPGA configuration held inactive, verify USB recovery enumeration, rejected invalid images and recovery after an interrupted transfer under mute. |
| V06 | REQ-USB-002/006 | Test native drivers and real DAWs. Check stable channel order, buffer sizes, timestamps, reconnect and round-trip latency. Compare ASIO options and licensing separately from the network driver. |
| V07 | REQ-NET-001/002/003, REQ-MECH-003 | Discover and edit the correct device via Ethernet and the offline hotspot. Verify app meters, clipping, role, sync and fault indication. Check concurrent clients, state recovery, authorisation and both intended Wi-Fi bands in a rack. |
| V08 | REQ-MON-001/006, REQ-NET-002 | PHONES always follows Main L/R. LEVEL never changes PA, AUX or recorded feeds. Test wired band mixes. Verify Wi-Fi exposes no audio stream, including under active computer capture. |
| V09 | REQ-HW-002/003 | Require a qualified electrical safety review of the [mains inlet and parallel operation](../research/POWER.md#when-another-betty-is-already-powered), including protective earth continuity, insulation, touch current, fault protection and absence of backfeed with another unit or USB powered. Keep C1 unpowered. Review [power and thermal margins](../research/POWER.md), sequencing, mute, noise and restart before planning powered qualification. |
| V10 | REQ-HW-001, REQ-SRC-001 | Rebuild editable CAD, KiCad, logic, firmware and software from the release tag. Record versions, dependencies, licences and reproducibility. |
| V11 | REQ-MECH-001/002/003/004/005/006 | [Mechanical fit](#v11-mixer-fit) on a table and rack tray. |
| V12 | REQ-SYS-001 | Reproduce all five [operating modes](../architecture/PRODUCT-CONCEPT.md#at-the-event). Verify all local wired routes before connecting any PC. |
| V13 | REQ-HW-002/003 | Review reset domains, fault isolation, unpowered connections, emissions, susceptibility and thermal derating before a powered show trial. |
| V14 | REQ-LINK-001/002, REQ-USB-004 | Use one, two, three and six boxes. Exercise all master locations. Confirm one network device with stable channels. Probe USB on each unit before and after forming and leaving the chain. Master USB stays local, secondaries expose no audio. |
| V15 | REQ-LINK-003 | Measure skew, drift, hop delay and recovery. Cut each link, lose the master and reconnect. Preserve unaffected local paths. Flag missing tracks, inhibit stale returns and prevent silent renumbering. |
| V17 | REQ-CTRL-001 | Deferred. No USB host port for control surfaces. |
| V18 | REQ-AUD-001/002/003/005/006 | [Socket direction and protection](#v18-socket-direction). |
| V22 | REQ-USB-001/005/006, REQ-HW-003 | [USB audio and charging](#v22-usb-audio-and-charging). |
| V23 | REQ-NET-001/003/004/005, REQ-LINK-002 | [Shared network audio and control](#v23-network-audio-and-control). |

Each result must record test ID, date, operator, hardware/firmware/RTL versions, instrument setup/calibration, configuration and load, expected limit, measured values, raw evidence path, result and anomalies. Use FAIL, PASS, BLOCKED or NOT RUN; do not mark an engineering gate passed on incomplete evidence.

## Offline concept checks

Run `python docs/validation/check-concept.py` for panel identities, diagram references, PDF scale, both offline planners and 3D viewer checks. The bandwidth test sweeps 21 chain and master combinations × 13 uniform input counts × three rates × two Main return policies. It also checks a mixed patch with an interior master. The [rebuild instructions](../architecture/visuals/README.md#rebuild-and-print) cover preview regeneration.

## V11 mixer fit

Use the [panel positions and space limits](../decisions/ADR-008.md) and the [paper procedure](../architecture/PRODUCT-CONCEPT.md#fit-check). Record a separate result for each step. The [CAD checks](../../mechanical/README.md#connector-checks) use nominal connector solids and an assumed panel position. Hardware acceptance is pending.

| Check | Record and acceptance condition |
| --- | --- |
| Pressed lid | Compare a [formed sample](../../mechanical/PACKAGING.md#cover-forming) with the 84 mm artwork, centred at X 119, D 70. Check 0.60 mm displacement on both faces, tool radii, fader gaps, film adhesion, flatness, slide fit and internal clearance. Confirm the mark faces the front. |
| USB power | Confirm the [36 × 26 × 12 mm reservation](../../mechanical/PACKAGING.md#pcb-placement-limits) above Main, mounting posts, carrier, cable bends and access for both plug orientations. |
| Chassis | Check 238 × 80 × 140 mm against the chosen UCS case. Record panel thickness, grooves, retainers, side plates and opening offsets. Verify available internal depth and cable exits. |
| Labels | Print the [Betty overlays](../../mechanical/labels/Betty-labels-A4.pdf) at 100%. Check both scale bars, 232 × 74 mm trim, all openings, grip clearance and readability on the mounted box. Scan the handbook QR. Verify model and serial fields against the app, including in a stack. |
| Front strip | Check the single Wi-Fi SMA, antenna hinge and nut access, NETWORK latch, USB-C boots, PHONES nut and LEVEL pointer. Test both plugs together at the 0.68 mm reserve overlap and check W04 against the bracket at 0.15 mm nominal clearance. |
| Rear | Keep the mock-up unpowered. Fit the four NAC3PX-TOP screws, both TRUE1 ends and both LINK leads. Check operation of the rocker beneath them with gloved fingers. Separately fit a straight and angled IEC C13 plug, measure latch clearance, snap retention, insulation barriers and terminal access. Confirm that the actual selector, open-frame supply supports and harness fit. Require independent safety review before any mains test. |
| Handles | Confirm 278 mm overall width, grip clearance, removal and cover access. Review bracket strength, reinforcement and attachment before any load test. Check pull, twist and fatigue before approving carrying. |
| PCB fit | Fit MAIN with both LINK ports, TOP, BOT, NET, USB with LEVEL, HP, the chassis coax and the supply tray. Check solder and connectors in the [board plan](../../mechanical/board-plan.svg). Verify there is no unused radio cut, slot or reserved volume. |
| Side cooling | Run [passive and fan tests](../../mechanical/PACKAGING.md#fan-position-and-tests) in an occupied tray. Verify side plates, guards, blocked airflow, fan stall, temperatures and fan pickup in mic and headphone paths before adopting vents. |
| Connector sample | Assemble both orientations. Inspect [A, B and C](../architecture/visuals/30-panel-check.svg) on both connector types in a 1.5 mm sample at minimum reference openings. Record seating, contact marks, latch travel and grounding hardware before any alteration. Compare against 2.4 mm lateral and 1.8 mm minimum terminal allowances including solder, bends, insulation and fasteners. Require positive worst-case clearance and tool access. |
| Fully patched front | Fit twelve I/O leads, both mains and PHONES. Release I/O 03, 09, 04 and 10 individually with neighbours attached. Repeat with XLR input and custom output leads, TRS input and output leads and mixed rows. Check labels, local volume access, latch travel, panel flex and cable support. |
| Rack | Fit one box on a 2U tray, with all leads, antenna and both rack lids. Measure the 5.90 mm total vertical allowance with feet, 8.90 mm without. Test release of both LINK plugs, access to IN and OUT and airflow. Resolve the separate rocker requirement. |
| Carry and cooling | Weigh the mixer with handles and leads. Test grip and stability. Compare passive cooling with the fan under sustained rack load. |

## V18 socket direction

The [planner](../architecture/patch-planner.html) exercises the operator’s choices and shows the 12-bit input mask. The [running FPGA simulation](../../fpga/docs/INTEGRATION-INTERFACE.md#changing-flex-direction-while-powered) verifies the register and digital slot gates. Hardware tests require an instrumented fixture and agreed electrical limits.

1. Independently vary the XLR or TRS selection while holding direction constant. Check cable totals and confirm the lead format stays selected when direction changes. Enumerate the 4,096 twelve-bit direction maps in control software. Verify one direction per number, the correct totals in the app, two unchanged Main outputs and independent assignments across rows. Confirm that a change to one position preserves all eleven others.
2. Starting at 6/6, change I/O 09 to input for 7/5, then I/O 02 to output for a different 6/6. Check physical signal direction at both ends. Repeat on every NCJ6FA-H for XLR input, TRS input, custom-lead XLR output and TRS output. Test both directions on the same plug format and after changing formats. Record 48 individual position and role/plug cases. Check the same FLEX socket number on a second module for unintended changes.
3. Resolve the [NCJ6FA-H voltage rating](../research/POWER.md#connector-voltage-review) for the intended operating envelope. Measure input and output isolation, phantom decay, switch timing and transients under load. Require mute through changeover, no simultaneous drive and input connection, no phantom on TRS or output paths, and no unexpected changes on Main, PHONES or unrelated cues. Establish voltage and transient limits before acceptance.
4. Test mislabelled custom leads and external phantom exposure using protected test fixtures. Simulate a connected source on an intended send, conflicting client edits, show recall, restart, disconnection during changeover and a missing linked unit. Verify that a rejected change cannot enable a driver or restore phantom. Keep affected paths muted until resolved. An unchanged live patch must survive control loss.
5. Check stable group IDs, DAW ordering and inactive capture or playback slots. Verify manual reassignment never redirects a wired AUX mix to an unintended source. Record evidence separately for the planner, control software and physical signal paths.

## V22 USB audio and charging

For REQ-USB-007/008, record actual source capabilities, negotiated profile, input current, inrush, peak rail demand, margin and mute timing. The [mode explorer](../architecture/power-modes.html) illustrates the target. Start hardware trials only after circuit and protection review.

- With one unit and no AC, verify cold start from an approved PC, USB enumeration, local playback and capture. Exercise weak ports, charge-only cables, contract loss and cable removal. No main rail enable on insufficient power.
- With both sources, confirm AC priority, source isolation, controlled mute on transfer and no charge output into the computer.
- For two through six units, deny entry to each unit missing AC. Drop the affected member on AC loss. Observe the other units and verify USB local audio ownership.
- With a phone only, prove explicit charge mode, correct negotiated current, no enumeration, fault shutdown and no output without AC. Then test an audio host that accepts and one that rejects a power swap.

Record host, OS, firmware, cable, orientation, charger policy, negotiated power and roles, actual current, attach order and audio state. Test a compatible High-Speed audio host while it receives charging power. Compare with ordinary PC data, declined role change, a sink-only load, a charge-only cable, both orientations, PD reset and loss of mixer power.

After power review, compare disabled, idle and full approved load under simultaneous phantom, Wi-Fi, LINK, USB and NETWORK activity. Measure rail margin, port temperature, preamp noise, USB dropouts and live audio continuity. Confirm no reverse powering with AC absent and clean recovery. Repeat under V14 role changes. Publish only validated host combinations.

## V23 Network audio and control

1. Discover one unit, then a chain, using the same NETWORK cable as the DAW. Verify one logical device and stable capture and playback names for each saved profile. Test an interior master with traffic from both branches.
2. At 96 kHz verify a direct 36/36 map against 110.592 Mbit/s per direction of PCM payload. Repeat with 12 added playback streams, a highly asymmetric FLEX patch and different packet intervals. Report actual Ethernet load separately. Check 48 kHz and evaluate 192 kHz only within demonstrated limits.
3. Compete with meter subscriptions, scene edits, discovery, configuration reads, UI downloads and a permitted background transfer. Exercise the [FPGA classifier](../decisions/ADR-010.md#packet-handling) with a stalled controller and full-length management frames. Log queue occupancy, sequence gaps, jitter, clock offset, late packets, control response and dropouts. Verify update activation stays out of a live session.
4. Exercise packet loss, clock changes, host restart and cable removal. Monitor stale playback muting, state restoration and uninterrupted unrelated local audio. Capture traffic on the Wi-Fi side to verify control-only operation.
5. Qualify each OS, driver build and DAW at each supported channel profile. Set measured limits for latency, packet loss, control response and clock alignment before production approval.

## V24 Unified FPGA

Covers REQ-FPGA-001–004 and REQ-LAT-004. Run the [self-checking tests](../../fpga/docs/FPGA-TEST-PLAN.md) and collect the [validation evidence](../../fpga/docs/FPGA-VALIDATION-REPORT.md) for each milestone.

1. Verify the target, testbench completion markers, nonzero clock path coverage and complete routing of the probes and [Phase 1 DSP lane](../../fpga/docs/PHASE-1-RESULTS.md) and [Phase 2 strip](../../fpga/docs/PHASE-2-RESULTS.md). Inspect every warning and unconstrained group.
2. Compare fixed-point and floating-point results for each DSP stage. Qualify the admitted workload at each supported rate before enabling its graph.
3. Exercise one to six devices with worst-case simultaneous local, link, computer and management traffic. Check the 250 µs local and 300 µs remote targets on synchronized analog captures. Track the 150 µs local stretch case separately.
4. Keep simulation, implementation, external I/O qualification and bench evidence separate. Close V02–V04, V15 and V23 independently.
