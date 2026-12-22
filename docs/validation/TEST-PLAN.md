# Verification plan

## Session storage

Run the [session release tests](../architecture/SESSIONS.md#release-tests) with browser and installed clients. Test device-local saves, browser export without the app, cross-client import, interrupted flash writes, firmware rollback and muted recall. Keep imported content isolated from the live state until explicit confirmation.

## Shared console delivery

For each [BETTY Control release](../architecture/BETTY-CONTROL.md), compare every decoded file on the hotspot, wired recovery page and Flutter packages against the build manifest. Confirm that both radio update slots fit the complete signed image. Roll back and reload with stale browser caches. With internet blocked, exercise local launch, permission denial, unit selection, multitouch, reconnection and conflicting edits from browser and app. Keep test devices simulated until hardware qualification is authorized. Verify that an incompatible app cannot issue writes and that closing the app leaves recording uninterrupted.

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
| V08 | REQ-MON-001/006, REQ-NET-002 | Check default silence, stereo Main, private PFL and AFL at PHONES. Cue and LEVEL never change PA, AUX or recorded feeds. Confirm invalid sources mute, including after a direction change. Test wired band mixes. Verify Wi-Fi exposes no audio stream, including under active computer capture. |
| V09-PD | REQ-USB-007, REQ-AUD-002/009 | Before power release, audit the 20 V / 3 A and AC budgets for 12 XLR microphones, 8 mic / 4 AUX, 12 headphone outputs and every valid intermediate patch. Include fixed Main, PHONES, all processing, NETWORK, Wi-Fi, fan, conversion losses, startup and margin. Check [peak and average analog demand](../../hardware/MAIN-POWER-REVIEW.md) independently. Include synchronized signals on 26 earpieces, sustained thermal loads, fixed Main line loads and P48 regulator versus trip limits at tolerance extremes. Verify the same feature set with a capable PC and charger. Reject an inadequate contract, simultaneous USB export, USB-only LINK, residual P48 during repatching and automatic re-arm after faults. Current C1 is unpowered. |
| V09-LIMIT | REQ-USB-007/008 | Exercise all [15 limited splits](../architecture/USB-POWER.md) at 15 V / 3 A. Reject a fifth request, mixed-role overlap, stale confirmation, missing measurements, mismatch, renegotiation and 20 V / 2.25 A. Test cold boot with U2 absent, invalid U85, stuck GPIO, W13 drop and open return, U91 min/max thresholds and AC priority. D14 and U86 stay out until independent review. |
| V09 | REQ-HW-002/003 | Require a qualified [mains safety review](../research/POWER.md#when-another-betty-is-already-powered) of the sole switched C14, protective bonding, protection, disconnection, inrush, thermal limits and insulation. Include USB attached and another mixer powered. No backfeed through any cable. Keep the prototype unpowered. |
| V10 | REQ-HW-001, REQ-SRC-001 | Rebuild editable CAD, KiCad, logic, firmware and software from the release tag. Record versions, dependencies, licences and reproducibility. |
| V11 | REQ-MECH-001/002/003/004/005/006 | [Mechanical fit](#v11-mixer-fit) on a table and rack tray. |
| V12 | REQ-SYS-001 | Reproduce all five [operating modes](../architecture/PRODUCT-CONCEPT.md#at-the-event). Verify all local wired routes before connecting any PC. |
| V13 | REQ-HW-002/003 | Review reset domains, fault isolation, unpowered connections, emissions, susceptibility and thermal derating before a powered show trial. |
| V14 | REQ-LINK-001/002, REQ-USB-004 | Use one, two, three and six boxes. Exercise all master locations. Confirm one network device with stable channels. Probe USB on each unit before and after forming and leaving the chain. Master USB stays local, secondaries expose no audio. |
| V15 | REQ-LINK-003 | Measure skew, drift, hop delay and recovery. Cut each link, lose the master and reconnect. Preserve unaffected local paths. Flag missing tracks, inhibit stale returns and prevent silent renumbering. |
| V17 | REQ-CTRL-001, REQ-USB-011 | On AC, connect a supported MIDI device, reject unassigned commands and check removal. Repeat with a qualified USB audio peripheral. Block class startup in charge-only mode. Hardware deferred. |
| V24 | REQ-USB-007/008/009/010 | Verify the [role matrix](../../firmware/README.md#usb-audio-and-pd-no-battery). Compare stereo Main against saved samples, then playback against return slots. Test a slow drive, full media, write protection, safe eject, forced removal, loss of AC and loss of USB contract. Check file integrity and mute behavior. Hardware deferred. |
| V18 | REQ-AUD-001/002/003/005/006 | [Socket direction and protection](#v18-socket-direction). |
| V22 | REQ-USB-001/005/006, REQ-HW-003 | [USB audio and charging](#v22-usb-audio-and-charging). |
| V23 | REQ-NET-001/003/004/005, REQ-LINK-002 | [Shared network audio and control](#v23-network-audio-and-control). |
| V26 | REQ-WIFI-001–008, REQ-UPD-003 | [Wireless control and recovery](#v26-wireless-control-and-recovery). Planned. |
| V25 | REQ-UPD-001/002/003, REQ-NET-002 | [Offline update tests](../architecture/OFFLINE-UPDATES.md#release-tests-still-required). Record each old and new version, transport, failed step, recovery decision and confirmation status. Hardware deferred. |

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
| Front strip | Fit both 18 × 12 mm USB plugs with the locking network cable, Wi-Fi antenna, full XLR rows and 16 mm headphone plug. Verify independent plug removal, antenna rotation, latch travel and the full knob sweep. Repeat with actual adapters and check [projected gaps](../../mechanical/board-fit.html#access) against real hands and the handle. |
| Rear | Check the single IEC cutout with an inert module, C13 clearance, local rocker access, recessed setup control and both LINK leads. Check the cord exit with all trays present. |
| Handles | Confirm 278 mm overall width, grip clearance, removal and cover access. Review bracket strength, reinforcement and attachment before any load test. Check pull, twist and fatigue before approving carrying. |
| PCB fit | Fit MAIN with both LINK ports, CORE, TOP, BOT, NET, USB with both ports, HP with LEVEL, the chassis coax and the supply tray. Check solder and connectors in the [board plan](../../mechanical/board-plan.svg). Verify there is no unused radio cut, slot or reserved volume. |
| Controller, unpowered review | Match all 60 assigned pins to the exported CSV and MAIN, including PA8 / F12 for STATUS. Build each ELF independently with `cmake -P firmware/stm32/verify-arm.cmake`. Check W11 to J110 and W12 to J111 in the 3D viewer. Run the [policy tests](../../firmware/README.md#cooling-and-admission) including tach loss, inverted U82 polarity, stale telemetry, temperature derating and sensor faults. |
| Side cooling | After independent power approval, run [passive and fan tests](../../mechanical/PACKAGING.md#fan-position-and-tests) in an occupied tray. Verify side plates, guards, blocked airflow, fan stall, temperatures and fan pickup in mic and headphone paths before adopting vents. |
| Connector sample | Assemble both orientations. Inspect [A, B and C](../architecture/visuals/30-panel-check.svg) on both connector types in a 1.5 mm sample at minimum reference openings. Record seating, contact marks, latch travel and grounding hardware before any alteration. Compare against 0.9 mm lateral and 1.8 mm minimum terminal allowances including solder, bends, insulation and fasteners. Require positive worst-case clearance and tool access. |
| Fully patched front | Fit twelve I/O leads, both mains and PHONES. Release I/O 03, 09, 04 and 10 individually with neighbours attached. Repeat with XLR input and custom output leads, TRS input and output leads and mixed rows. Check labels, local volume access, latch travel, panel flex and cable support. |
| Rack | Fit one box on a 2U tray, with all leads, antenna and both rack lids. Measure the 5.90 mm total vertical allowance with feet, 8.90 mm without. Test release of both LINK plugs, access to the single IEC rocker and airflow. |
| Carry and cooling | Weigh the mixer with handles and leads. Test grip and stability. Compare passive cooling with the fan under sustained rack load. Check derating at the module, blocked air paths, fan stall, speed transitions, cable heating and [audio noise](../research/POWER.md#audio-noise-and-filtering). |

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

## Native audio and STATUS

Use [REQ-TB-001 through 003 and REQ-MECH-003](../REQUIREMENTS.md) with the [transport design](../architecture/HOST-TRANSPORT.md). Hardware qualification remains open.

1. Exercise both receptacles in both orientations, separately and together. Check shell clearance, CC ownership and VBUS isolation with independent computers. Prove that native entry and PCIe audio stay off on PD alone, including 20 V / 3 A. Remove AC during native streaming while the other cable remains connected. Require immediate revocation and a fresh start. Test USB-only mixer startup, phone charging, drive removal and overcurrent separately. Do not enable simultaneous power export and native streaming before qualifying AC capacity and thermal margin.
2. Test every combination of tunnel, PCIe link and driver readiness. Require fresh power, session and explicit start. Interrupt each report before and after commit. Test stale heartbeats, delayed acknowledgement, driver crash, bus-master loss, DMA faults, removal, suspend, USB control loss and sample-rate changes. Prove no stale playback, implicit switch or double capture. Keep the local mix and NETWORK live where powered.
3. Run comparable 12 × 12 capture and playback at 48 and 96 kHz on USB and PCIe. Record round trip, dropouts, CPU utilisation, counter drift and frame continuity with the tablet connected. Check concurrent management on Windows and macOS, authorisation denial and fallback on ordinary USB.
4. Inspect W14 routing and retention on the panel mock-up with antenna and locking network lead installed. Test power-on, stale colour after reset, stage dimming, Identify timeout, warnings, visibility and matching text on the tablet. Measure full-white current, data quality, RF coupling and noise at maximum microphone gain. Check every lamp state without relying on colour for safety.

## V23 Network audio and control

1. Discover one unit, then a chain, using the same NETWORK cable as the DAW. Verify one logical device and stable capture and playback names for each saved profile. Test an interior master with traffic from both branches.
2. At 96 kHz verify a direct 36/36 map against 110.592 Mbit/s per direction of PCM payload. Repeat with 12 added playback streams, a highly asymmetric FLEX patch and different packet intervals. Report actual Ethernet load separately. Check 48 kHz and evaluate 192 kHz only within demonstrated limits.
3. Compete with meter subscriptions, scene edits, discovery, configuration reads, UI downloads and a permitted background transfer. Exercise the [FPGA classifier](../decisions/ADR-010.md#packet-handling) with a stalled controller and full-length management frames. Log queue occupancy, sequence gaps, jitter, clock offset, late packets, control response and dropouts. Verify update activation stays out of a live session.
4. Exercise packet loss, clock changes, host restart and cable removal. Monitor stale playback muting, state restoration and uninterrupted unrelated local audio. Capture traffic on the Wi-Fi side to verify control-only operation.
5. Qualify each OS, driver build and DAW at each supported channel profile. Set measured limits for latency, packet loss, control response and clock alignment before production approval.

## V26 Wireless control and recovery

**Planned tests. No hardware results.** Run with the selected C5 module, regional channel list, an isolated venue AP and multiple clients. Exercise all supported audio rates under a busy mix and maximum supported metering. Capture the applied configuration version, clock lock, FPGA frame counters, digital loopback, dropout counter and latency trace before, during and after **each** case. Compare against the wired baseline with the same deliberate mixer edits. Require zero lost or repeated audio frames, unrequested parameter changes, resets, clock changes, additional pipeline stages or missed deadlines. Verify that real hardware fault inhibits remain effective.

| Test | Requirement | Stimulus and pass condition |
| --- | --- | --- |
| 01 | WIFI-001/002 | Cold start a protected 2.4 GHz AP with internet and Ethernet absent. Join two users, obtain leases and control the mixer. |
| 02 | WIFI-002/004 | Repeat on 5 GHz. Check auto and manual channel settings, preferred 20 MHz operation and rejection of illegal channels. |
| 03 | WIFI-003/006 | Scan and join both bands as STA. Compare scan fields, DHCP, static IP, isolated clients, discovery and direct address access. |
| 04 | WIFI-004 | Run APSTA on each band. Prove same-channel operation and absence of a second independent band. |
| 05 | WIFI-004/007 | Start AP on 6. Join a venue on 11. Confirm actual and external 11, preference 6. Repeat across bands, recording client interruption. |
| 06 | WIFI-004/005 | Change the upstream AP channel. Log CSA where supported and reconnect a client without CSA. Confirm credentials survive. |
| 07 | WIFI-005 | Remove the upstream AP. Keep local clients when possible. Verify bounded retries, stable hotspot, renewed leases and synchronized state on return. |
| 08 | WIFI-006/008 | With multiple musicians and engineers test allowed edits, unauthorized sends, protected controls, stale requests and client limits. |
| 09 | WIFI-006/008 | Send competing edits over both paths. Check a single ordered result. Force subnet overlap. Verify safe renumbering or refusal and no forwarding or NAPT. |
| 10 | WIFI-003/006 | Use wrong credentials, WPA2 and WPA3. Reject open defaults, preserve working settings and verify secret redaction in logs, storage and snapshots. |
| 11 | WIFI-002/005 | Refuse Wired only from AP, STA, stale sessions and non-admin accounts. Test working NETWORK and USB management separately. Confirm wireless retries stop and local access survives. Re-enable over wire or SW1. |
| 12 | WIFI-005/007 | Restart the C5 while mixing. Scope RADIO_EN and FPGA reset, compare uninterrupted audio and reconcile the new boot ID. |
| 13 | WIFI-005/007 | Interrupt SDIO, freeze the heartbeat and inject stale events. Confirm bounded recovery, no reset loop and healthy supervisor servicing. |
| 14 | WIFI-008 | Saturate both control paths with metering, scans, malformed traffic and rate-limited uploads. Record queue maxima, rejects, CPU and heap margin. |
| 15 | WIFI-001–008 | Apply the audio criteria above to all fourteen runs. Record firmware versions and traces for every result. |
| 16 | UPD-001–003 | Check all targets online in STA and APSTA. Exercise captive portal, TLS failure, stale catalog, interrupted fetch and offline mode. No false 'current' status, automatic install or loss of local and drive recovery. Repeat V25. |
| 17 | CTRL-002 | On iPad, Android tablet, iPhone, Android phone, Windows and macOS launch the installed app offline. Find two units, deduplicate paths, select by ID, authenticate and compare the browser mix. Test permission denial, IP entry, spoofed names, stale data and reconnect without replay. |
| 18 | USB-012 | Run UAC2 at each supported profile with active browser edits and metering on USB networking. Check driver binding, endpoint budget, address collisions, unplug, charge-only, host role, no route to other networks, no resampling and no dropouts. |
| 19 | WIFI-009/010 | Check the SW1 axis, tolerance, retention and travel. Exercise 4.999, 5, 14.999 and 15 seconds, bounce, stuck-on-boot and lost radio response. Confirm protected access, unchanged mixes, roles and clocks. Repeat both recoveries with a tablet and no Internet. |

Prefixes in the table expand to REQ-WIFI, REQ-USB, REQ-CTRL and REQ-UPD. Record region, channel, width, client count, reconnect interval and measured limits before setting release thresholds.

## V24 Unified FPGA

Covers REQ-FPGA-001–004 and REQ-LAT-004. Run the [self-checking tests](../../fpga/docs/FPGA-TEST-PLAN.md) and collect the [validation evidence](../../fpga/docs/FPGA-VALIDATION-REPORT.md) for each milestone.

1. Verify the target, testbench completion markers, nonzero clock path coverage and complete routing of the probes and [Phase 1 DSP lane](../../fpga/docs/PHASE-1-RESULTS.md) and [Phase 2 strip](../../fpga/docs/PHASE-2-RESULTS.md). Inspect every warning and unconstrained group.
2. Compare fixed-point and floating-point results for each DSP stage. Qualify the admitted workload at each supported rate before enabling its graph.
3. Exercise one to six devices with worst-case simultaneous local, link, computer and management traffic. Check the 250 µs local and 300 µs remote targets on synchronized analog captures. Track the 150 µs local stretch case separately.
4. Keep simulation, implementation, external I/O qualification and bench evidence separate. Close V02–V04, V15 and V23 independently.
