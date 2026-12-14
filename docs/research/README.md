# Research index and evidence policy

This index links to research as it begins. Candidate parts are leads to verify against primary documents, current availability and licensing.

| ID | Report / topic | Questions / leads | Status |
|---|---|---|---|
| R01 | Reference mixers | XR18, X32, M32, Allen & Heath SQ/CQ, Soundcraft Ui24R, Yamaha DM3; verified latency, features, service information, legal reference access | OPEN |
| R02 | [Assignable mic, line and send paths](../architecture/PRODUCT-CONCEPT.md#assign-a-socket) | Validate both roles on both plug types of the NCJ6FA-H, custom cables, [voltage rating](POWER.md#connector-voltage-review), phantom interlocks, muting and output drive. Compare THAT1580/5263/5171, TI PGA2500; phantom power protection, gain range, input noise, line headroom, RF immunity | OPEN |
| R03 | ADC and DAC | AK5578EN, AK4458VN, TI PCM1840/PCM1865 and alternatives; official group delay by rate/filter, actual TDM modes, phase, noise, availability | OPEN |
| R04 | FPGA engine | Artix-7, Kintex-7, Zynq and alternatives; DSP widths, synthesis, timing, BRAM, pin count, IP licensing | OPEN |
| R05 | [USB 3.0, PD and ASIO](../decisions/ADR-004.md) | CYUSB3014/FX3 and successors, RK3568-class gadget; XMOS USB2 as comparator; USB descriptors, endpoint bandwidth, clock feedback, Thesycon licensing, native stereo and role-swap tests | IN PROGRESS — proposal, hardware untested |
| R06 | CPU and networking | Compare processor options, peripheral USB, operating systems, Ethernet forwarding, hotspot support, [antenna placement](../architecture/PRODUCT-CONCEPT.md#hotspot-antenna) and ordinary Main L/R streaming with the FLEX slot empty. | OPEN |
| R07 | Clock and synchronization | Audio oscillator, fanout, jitter, reset, framing, USB async feedback, independent network clock, optional ASRC/PTP | OPEN |
| R08 | [Power, EMI and PCB](POWER.md) | Review switched AC entry and the internal power bay. Complete the load budget, analog rails, sequencing, chassis and shielding, return paths, USB3 RF interaction and thermal review. | IN PROGRESS — phantom and USB load estimates |
| R09 | Remote audio and UI | Main-only phone and computer playback, optional engineer cue selection by app or compatible surface, isolation from wired band mixes, control feedback, per-client state, headphone safety and authentication | OPEN |
| R10 | [Industrial design and mechanical integration](../decisions/ADR-008.md) | Check UCS grooves and joints, 1.8 mm minimum nominal terminal gap, 50 mm centre depth, control strip, handle brackets, tray restraint, cooling, weight and service access. | IN PROGRESS — [component CAD, board and fan placement](../../mechanical/PACKAGING.md) |
| R11 | Complete product release | Identify editable formats, build tools, programming steps and third-party dependencies. Check redistribution rights and whether a reader can reproduce the build using public inputs. | OPEN |
| R12 | [Linked mixer audio and control](../architecture/LINKED-MIXERS.md) | Compare signaling for the dedicated audio links, synchronization, hop delay, master USB aggregation and separate PC Ethernet audio options. Check host licensing, grouping, link capacity and loss recovery. | IN PROGRESS — example payload and reference checks |
| R13 | [Optional receiver and rack ergonomics](../architecture/PRODUCT-CONCEPT.md#fit-check) | Check both row orientations with actual cable shells, latches, front cable bundles, rear plug clearance, clip retention and source readout. Compare range feedback with and without a display. | IN PROGRESS — drawings and mock-up sheets only |
| R14 | [FLEX Monitor feasibility](WIRELESS-FEASIBILITY.md) | Manufacturer evidence for four candidates, slot and RF isolation, 4 Mbps payload and timing, link and power budgets, headphone protection and release tests | IN PROGRESS — calculations only |

## Required structure for each research report

1. Question and linked requirement IDs.
2. Scope and date checked.
3. Primary-source table: issuer, document title/part number, revision/date, page/table/section, URL, local filename if lawfully stored.
4. Extracted facts and units; quote only what is necessary. Clearly distinguish datasheet specifications, estimates and bench measurements.
5. Alternatives and comparison with consistent operating conditions.
6. Calculations (formula, inputs, assumptions), risks, unknowns and recommended follow-up.
7. Conclusion: proposed decision, not approved until ADR review.

Useful source leads: manufacturer documentation at https://www.ti.com/, https://thatcorp.com/, https://www.akm.com/, https://www.infineon.com/, https://www.amd.com/, https://www.thesycon.de/, and https://www.usb.org/. These are starting locations, not proof that any particular part or mode satisfies our requirements.
