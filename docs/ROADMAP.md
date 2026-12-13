# Roadmap and phase gates

All stages are planned, except the initial conversation-based concept baseline. Phases 01–02 may overlap after their dependencies are understood.

| Phase | Work | Exit gate | State |
|---|---|---|---|
| 00 | Project origin and concept capture | Charter, initial requirements, status and research backlog recorded | Baseline drafted; owner review pending |
| 01 | Requirements and reference research | Confirm priority features, performance targets and reference evidence; identify open constraints | NEXT |
| 02 | Architecture and feasibility | Converter/latency budget, FPGA workload, USB/ASIO path and network architecture assessed; ADRs reviewed | OPEN |
| 03 | Independent subsystem prototypes | Analog, FPGA, USB and networking demonstrate defined critical functions with recorded measurements | OPEN |
| 04 | Integrated engineering prototype | Simultaneous live mixing, USB and remote listen; clock/reset/fault isolation validated | OPEN |
| 05 | Custom hardware design | Reviewed KiCad schematics, BOM, layout, SI/PI, thermal and manufacturing checks | OPEN |
| 06 | Hardware bring-up and verification | Physical prototype passes agreed audio, latency, USB, network and safety tests | OPEN |
| 07 | Product readiness | Enclosure, compliance, release documents, production testing, service/recovery workflow | OPEN |

## Priority feasibility tasks

- T01: Inspect local repository and reconcile this documentation with existing work.
- T02: Confirm physical I/O, AUX and internal channel counts, rates and USB formats as separate quantities; assign targets.
- T03: Collect official ADC/DAC filter and serial timing data; calculate realistic latency candidates across rates and modes.
- T04: Compare dedicated SuperSpeed USB peripheral vs Linux gadget; obtain driver compatibility and licensing information and evaluate isochronous endpoint limits.
- T05: Derive FPGA operations/frame, data rates, pipeline deadlines, numeric precision, memory and pin needs under worst-case load.
- T06: Compare network CPU/MCU and Wi-Fi module AP support; prototype independent monitor streaming and reconnect.
- T07: Review system clock, power/reset, failure handling and analog/digital physical partition; record ADRs.

Do not interpret completion of a document as passing an engineering phase. Gate evidence must be linked in STATUS and the relevant session log entry.
