# Verification plan — initial backlog

All tests are NOT RUN. Acceptance limits marked TBD must be set during requirements work. No results are implied by the test list.

| Test | Requirement | Verification |
|---|---|---|
| V01 | REQ-AUD-001/002 | Analog gain, headroom, input impedance, EIN, THD+N, phantom switching and fault/hot-plug protection using safe test fixtures; numeric limits TBD. |
| V02 | REQ-AUD-003/004 | Route individual signals to main and AUX; verify fader/pan/mute, processing, independent mixes and clipping behavior. |
| V03 | REQ-LAT-001/002 | Measure analog-to-analog delay and group delay across modes; compare approved target at worst agreed DSP load. |
| V04 | REQ-LAT-003 | Saturate USB/network, stall clients, unplug cables, restart application CPU; check local sample continuity and output artifacts. |
| V05 | REQ-USB-001/003 | Confirm SuperSpeed enumeration; full-duplex isochronous streaming at each approved channel/rate combination, sustained error reporting. |
| V06 | REQ-USB-002/004 | ASIO DAW capture/playback and round trip at supported buffer sizes; routing, sample-rate changes, direct monitoring and reconnect. Verify driver license separately. |
| V07 | REQ-NET-001/002/003 | Check offline Ethernet and hotspot access, authentication, concurrent clients, meter accuracy, reconnect and control consistency. Map coverage, dropouts and private listening across an agreed venue route with the antenna fitted freestanding and in a populated rack, under USB and network load. |
| V08 | REQ-MON-001/002/003 | Hear selectable live input/processing taps remotely; verify per-listener isolation, latency/jitter/loss, no PA/AUX modification, safe volume and reconnect. |
| V09 | REQ-HW-002/003 | Start with no computer connected. Verify clock drift, phase alignment, startup, reset, output mute, input loss and recovery. Log sustained and peak input demand, rail behavior, audio noise and temperature at idle and with simultaneous phantom, audio, USB and network loads. Repeat long runs freestanding and in a populated rack against the [power budget](../research/POWER.md). |
| V10 | REQ-HW-001 | KiCad ERC/DRC, PCB stackup and review, manufacturing package; compliance and safety scope to be defined. |
| V11 | REQ-MECH-001/002 | Weigh the assembled mixer and [complete carry kit](../architecture/PRODUCT-CONCEPT.md#one-box-in-two-setups) separately. Check one-person handling and stability with cables fitted. Compare board mounting, connector alignment, labels and plug access with the approved drawings. Fit the same unit in a populated rack. Check antenna movement, lid clearance, adjacent equipment and both Ethernet plugs. Record installed depth, ventilation and access against agreed limits. |
| V12 | REQ-SYS-001 | Record the enclosure, board, FPGA, firmware and application revisions. Run the [live-show profile](../ROADMAP.md#first-milestone) on that assembly. Trace a labeled input through the application, main and AUX outputs, USB capture and remote listen. Compare routing and timing against the agreed profile. |
| V13 | REQ-SRC-001 | Starting from one public release, locate the editable CAD, KiCad, FPGA and software sources, parts list, build instructions and applicable notices. Rebuild the fabrication outputs and programmable images using the documented tools. Record any missing, inaccessible or incompatible dependency. |
| V14 | REQ-LINK-001/002 | Feed distinct signals to both boxes. Start with Ethernet only between PC and lead mixer. Verify one control view, targeted preamp edits, private cue, one ASIO device and simultaneous recordings mapped to the correct inputs. Repeat with USB as the PC audio path. Check every assigned channel against the [group map](../architecture/LINKED-MIXERS.md#follow-input-17). |
| V15 | REQ-LINK-003 | Send the same test signal to A and B. Measure drift, inter-channel skew, loss and local versus linked latency under full load. Disconnect the PC, interrupt the inter-box cable and restart B separately. Verify uninterrupted A inputs, reserved silent channels for missing sources, fault indication, time to relock and controlled recovery without channel swaps or unintended gain changes. |

Each result must record test ID, date, operator, hardware/firmware/RTL versions, instrument setup/calibration, configuration and load, expected limit, measured values, raw evidence path, result and anomalies. Use FAIL, PASS, BLOCKED or NOT RUN; do not mark an engineering gate passed on incomplete evidence.
