# Research index and evidence policy

The following topics are queued. Create a folder or report when research actually begins; this index is not a completed research report. Parts and links mentioned previously are leads to verify against primary documents, current availability and licensing.

| ID | Report / topic | Questions / leads | Status |
|---|---|---|---|
| R01 | Reference mixers | XR18, X32, M32, Allen & Heath SQ/CQ, Soundcraft Ui24R, Yamaha DM3; verified latency, features, service information, legal reference access | OPEN |
| R02 | Analog input front end | THAT1580/5263/5171, TI PGA2500; phantom power protection, gain range, input noise, line headroom, RF immunity | OPEN |
| R03 | ADC and DAC | AK5578EN, AK4458VN, TI PCM1840/PCM1865 and alternatives; official group delay by rate/filter, actual TDM modes, phase, noise, availability | OPEN |
| R04 | FPGA engine | Artix-7, Kintex-7, Zynq and alternatives; DSP widths, synthesis, timing, BRAM, pin count, IP licensing | OPEN |
| R05 | USB 3.0 and ASIO | CYUSB3014/FX3 and successors, RK3568-class gadget; XMOS USB2 as comparator; USB descriptors, endpoint bandwidth, clock feedback, Thesycon licensing, driver tests | OPEN — high risk |
| R06 | CPU and networking | RK3566/RK3568-class or SoC FPGA/MCU alternatives; USB role, Linux support, Ethernet, AP-mode Wi-Fi, WebRTC/Opus | OPEN |
| R07 | Clock and synchronization | Audio oscillator, fanout, jitter, reset, framing, USB async feedback, independent network clock, optional ASRC/PTP | OPEN |
| R08 | Power, EMI and PCB | Low-noise analog rails, phantom 48 V, digital sequencing, chassis/shield, return paths, USB3 RF interaction, thermal and mechanical split | OPEN |
| R09 | Remote audio and UI | Independent monitor bus, protocol, per-client state, latency, headphone safety, user authentication | OPEN |
| R10 | Industrial design and mechanical integration | Compare exterior forms, panel arrangements, cable access, board mounting, cooling, manufacturing processes and service access for the intended installation. | OPEN |
| R11 | Complete product release | Identify editable formats, build tools, programming steps and third-party dependencies. Check redistribution rights and whether a reader can reproduce the build using public inputs. | OPEN |

## Required structure for each research report

1. Question and linked requirement IDs.
2. Scope and date checked.
3. Primary-source table: issuer, document title/part number, revision/date, page/table/section, URL, local filename if lawfully stored.
4. Extracted facts and units; quote only what is necessary. Clearly distinguish datasheet specifications, estimates and bench measurements.
5. Alternatives and comparison with consistent operating conditions.
6. Calculations (formula, inputs, assumptions), risks, unknowns and recommended follow-up.
7. Conclusion: proposed decision, not approved until ADR review.

Useful source leads: manufacturer documentation at https://www.ti.com/, https://thatcorp.com/, https://www.akm.com/, https://www.infineon.com/, https://www.amd.com/, https://www.thesycon.de/, and https://www.usb.org/. These are starting locations, not proof that any particular part or mode satisfies our requirements.
