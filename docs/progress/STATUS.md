# Current project status — start here

**Updated:** 2026-12-13  
**Current phase:** 00 → 01 (concept baseline to requirements/research)  
**Latest session:** S000 — [Session log](SESSION-LOG.md)  
**Hardware/RTL/software maturity:** unknown in local repo; no implementation or measurement established by this handoff.  
**Git baseline:** not inspected; commit hash unknown.

## Where we started

The owner created the `Digital-Audio-Mixer` GitHub repository and defined an electronics project inspired by Behringer XR18. Discussion expanded the scope to FPGA streaming DSP, analog microphone circuitry, low-latency physical AUX/FOH, live phone/PC headphone monitoring, USB 3.0 with ASIO, Ethernet and a Wi-Fi hotspot.

## Where we stopped

The product direction and architecture options have been discussed. This documentation baseline captures those discussions. No component, complete latency budget, USB driver solution or processor partition is approved. There are no verified hardware tests in this handoff.

| Area | State | Next evidence |
|---|---|---|
| Charter and docs | Drafted | Owner/repo review |
| Product requirements | Initial baseline | Confirm I/O count, priorities and limits |
| Analog front end | Candidate concepts | Official source comparison, noise/headroom/fault analysis |
| Local latency | Proposed targets and example budget | Verified converter modes and full-load scheduling |
| FPGA | Leading concept | Workload/resource/timing model |
| USB3 / ASIO | Requirement confirmed; implementation OPEN | Device role, endpoint, driver/license and feasibility prototype |
| Ethernet / Wi-Fi AP | Requirement confirmed; architecture OPEN | Chipset/driver and topology checks |
| Remote listening | Requirement confirmed; architecture OPEN | Tap routing, independent clients, transport and latency test |
| KiCad / implementation / validation | Not established | Repo inspection then prototype gates |

## Next session — S001

1. Inspect local repo: git status, branches, README, file tree and existing work; do not overwrite user files.
2. Merge the documentation baseline into the repo and update this status with actual findings.
3. Resolve T02 requirements: physical microphone/line outputs and input counts, mono/stereo AUX count, internal channels, USB channel counts per sample rate, must-have vs optional features. Mark unconfirmed items proposed.
4. Start R03 and R05 in parallel: low-delay converter/filter/TDM feasibility and true SuperSpeed USB/ASIO architecture. Collect primary-source evidence and document uncertainties.
5. End with a concrete session log entry, changed files, evidence, actual test status and next action.

## Risks and blockers

Local repository content has not been inspected; actual files/progress may differ. Hardware and OS/driver support must be verified. Channel count, price target and release configuration are unspecified. Driver licensing, converter availability and FPGA timing are open technical risks. None has yet been shown to be an absolute blocker.
