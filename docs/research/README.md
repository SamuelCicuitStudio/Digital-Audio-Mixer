# Research index and evidence policy

This index links to research as it begins. Candidate parts are leads to verify against primary documents, current availability and licensing.

| ID | Report / topic | Questions / leads | Status |
|---|---|---|---|
| R01 | Reference mixers | XR18, X32, M32, Allen & Heath SQ/CQ, Soundcraft Ui24R, Yamaha DM3; verified latency, features, service information, legal reference access | OPEN |
| R02 | [Assignable mic, line and send paths](../architecture/PRODUCT-CONCEPT.md#assign-a-socket) | Validate both roles on both plug types of the NCJ6FA-H, custom cables, [voltage rating](POWER.md#connector-voltage-review), phantom interlocks, muting and output drive. Compare THAT1580/5263/5171, TI PGA2500; phantom power protection, gain range, input noise, line headroom, RF immunity | OPEN |
| R03 | ADC and DAC | AK5578EN, AK4458VN, TI PCM1840/PCM1865 and alternatives; official group delay by rate/filter, actual TDM modes, phase, noise, availability | OPEN |
| R04 | [XC7A200T resource study](../../fpga/docs/FPGA-RESOURCE-BUDGET.md) | [Device confirmed](../decisions/ADR-003.md). Measure precision, DSP and RAM cost, timing, clock resources, bank limits and IP compatibility. | [IN PROGRESS](../../fpga/docs/FPGA-VALIDATION-REPORT.md) |
| R05 | [Local USB audio and service](../decisions/ADR-004.md) | Compare HS controller choices, asynchronous UAC2 feedback, high-bandwidth endpoints, DMA, OS compatibility, service and ASIO. | IN PROGRESS |
| R06 | [Shared Gigabit Ethernet](../decisions/ADR-010.md) | Verify direct PHY timing and FPGA classification. Check controller and browser traffic, queue priority, clocking, driver compatibility and discovery. | IN PROGRESS |
| R07 | [Clock and synchronization](../../fpga/docs/CLOCK-ARCHITECTURE.md) | Audio oscillator, jitter, reset, framing, USB feedback, Ethernet timing, LINK clock recovery, alignment and failure containment. | OPEN |
| R08 | [Power, EMI and PCB](POWER.md) | Rate the supply and control noise under P48, USB PD, simultaneous audio, hotspot and packet load. | IN PROGRESS |
| R09 | Browser control and wired listening | Multi-client state, permissions, hotspot coverage, control-only isolation, PHONES and band AUX verification. | OPEN |
| R10 | [Industrial design and mechanical integration](../decisions/ADR-008.md) | Check UCS grooves and joints, 1.8 mm minimum nominal terminal gap, 50 mm centre depth, control strip, handle brackets, tray restraint, cooling, weight and service access. | IN PROGRESS — [component CAD, board and fan placement](../../mechanical/docs/PACKAGING.md) |
| R11 | Complete product release | Identify editable formats, build tools, programming steps and third-party dependencies. Check redistribution rights and whether a reader can reproduce the build using public inputs. | OPEN |
| R12 | [Combined network audio and LINK](../architecture/LINKED-MIXERS.md) | Test master placement, group discovery, routing, latency, channel mapping and loss recovery. Compare host soundcard implementations. | IN PROGRESS |

## Required structure for each research report

1. Question and linked requirement IDs.
2. Scope and date checked.
3. Primary-source table: issuer, document title/part number, revision/date, page/table/section, URL, local filename if lawfully stored.
4. Extracted facts and units; quote only what is necessary. Clearly distinguish datasheet specifications, estimates and bench measurements.
5. Alternatives and comparison with consistent operating conditions.
6. Calculations (formula, inputs, assumptions), risks, unknowns and recommended follow-up.
7. Conclusion: proposed decision, not approved until ADR review.

Useful source leads: manufacturer documentation at https://www.ti.com/, https://thatcorp.com/, https://www.akm.com/, https://www.infineon.com/, https://www.amd.com/, https://www.thesycon.de/, and https://www.usb.org/. These are starting locations, not proof that any particular part or mode satisfies our requirements.
