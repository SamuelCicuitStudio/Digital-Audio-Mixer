# Session log — chronological history

Append one entry per substantial session. Never rewrite old entries to make progress appear more complete. Correct errors with dated addenda; link git commits and evidence if available.

## S000 — 2026-12-13 — Concept baseline and documentation handoff

**Starting point:** Owner reported creating `https://github.com/SamuelCicuitStudio/Digital-Audio-Mixer`. Earlier discussion explored an XR18-inspired electronics project. No local repo inspection is established in this session.

**Objective:** Clarify what is being built and establish a maintainable documentation/history structure.

**Work captured:** Analog XLR acquisition and digitally controlled preamp concept; FPGA-based DSP and independent physical AUX/FOH; minimum latency priority; remote listening through phone/PC; true USB3 peripheral audio with ASIO, Ethernet and standalone Wi-Fi hotspot. Architecture alternatives, proposed 96/192 kHz and latency targets, research risks and validation rules were organized into the charter and supporting documents.

**Artifacts:** `PROJECT.md`, `docs/README.md`, `docs/REQUIREMENTS.md`, `docs/ROADMAP.md`, research index, architecture system and latency budget, decision register/template, validation plan, status and session files. These are generated starter documents, not verified repo commits.

**Evidence and tests:** Conversation-based requirements capture and arithmetic planning estimates only. No source-document audit, synthesis, firmware build, PCB design, or bench testing conducted for this documentation handoff.

**Decisions confirmed:** Product direction (digital mixer with remote listen, USB3/ASIO, Ethernet, hotspot, physical AUX/FOH and low-latency priority). No final component selections or approved ADRs.

**Stopping point:** Initial documentation pack ready for owner to place/merge in the repo. Phase 01 research and requirement clarification remain open.

**Next session:** S001; read STATUS.md, inspect actual repo, then begin requirement clarification and low-delay converter / USB feasibility research.

**Commit:** Not available; no repository write performed.

## S001

**13 December 2026 — Repository review and public handbook plan**

The [first commit](https://github.com/SamuelCicuitStudio/Digital-Audio-Mixer/commit/b8323841e30d53ea0604445d361b1f3baf2e54362f83bbd6ec4f7b1b42eb9c7c) published the S000 concept after the handoff. The local and public `main` branches matched at `b832384` before this update. All 13 tracked files were Markdown. This completes the repository inspection in T01.

The owner chose GitHub for public progress updates, with outside contributions deferred. The [repository overview](../../README.md) introduces the mixer. The [charter](../../PROJECT.md) points to the [handbook](../README.md) for navigation. The [roadmap](../ROADMAP.md) defines the first milestone, and [current progress](STATUS.md) records the outstanding engineering questions.

Local Markdown checks reached all 14 documents from the overview and validated 100 internal links, including 10 section links. All 48 identifiers in the subsystem table matched their registers. The earlier session entry was preserved.

This update covers documentation only. No components, operating limits or architecture decisions were approved. No hardware, firmware or FPGA tests ran.

**Next session** — Begin [T02](../ROADMAP.md#first-milestone) with the physical inputs and stage monitor mixes for a single live show.

## S002

**13 December 2026 — Documentation license**

The owner chose [CC BY-NC-SA 4.0](https://creativecommons.org/licenses/by-nc-sa/4.0/) for the original documentation and diagrams. The published handbook at `95272bd` had no license file. This update adds the [full license](../../LICENSE) and [reuse guidance with an example credit](../../README.md#license). The handbook index and progress page link to that guidance.

The license file matched the official Creative Commons plain text byte for byte. Hardware design files, FPGA source, firmware and software remain outside this grant. No engineering requirements changed or hardware tests ran. The next task remains [T02](../ROADMAP.md#first-milestone).

## S003

**13 December 2026 — Complete product scope and permissive licenses**

The owner confirmed that the project covers the entire finished mixer and requested open reuse. The [current license guide](../../LICENSE) supersedes the [S002 policy at revision 76c4692](https://github.com/SamuelCicuitStudio/Digital-Audio-Mixer/blob/76c4692be107c736e64fff03c3da927d7babd700c5bee42026ecc81359a1c142/README.md#license) for this revision. Original hardware and FPGA designs use CERN-OHL-P 2.0, original firmware and software use MIT, and the original handbook and illustrations use CC BY 4.0. Earlier grants remain valid for copies already received under those terms.

The [charter](../../PROJECT.md#from-design-to-a-finished-unit), [requirements](../REQUIREMENTS.md), [roadmap](../ROADMAP.md) and [handbook](../README.md#find-a-subsystem) now cover mechanical design, integration and editable release sources. Research topics R10–R11 and decision records ADR-008–009 remain open. The [test plan](../validation/TEST-PLAN.md) adds V11–V13 for enclosure fit, operation of the assembled unit and rebuilding from published sources.

The license texts matched the CERN and Creative Commons originals and the MIT template with the project's copyright notice. All 132 local links and 63 subsystem references passed validation. No physical design, fabrication files or code were released. No prototype tests ran. The next step is to define the live-show setup and installation constraints in T02.

## S004

**13 December 2026 — Portable event mixer, panel layout and power concept**

Starting from `7018090`, the owner clarified that a sound engineer will carry a lightweight box between events and should also be able to use it in a rack. The [requirements](../REQUIREMENTS.md) record that direction in REQ-MECH-002. The proposed supply behavior is tracked separately in REQ-HW-003.

The [product concept](../architecture/PRODUCT-CONCEPT.md) shows the two installations, an example event patch, the engineer's listening paths and power distribution. [R08](../research/POWER.md) compares external and internal supplies and estimates the phantom branch. The [roadmap](../ROADMAP.md#first-milestone) puts the concept review ahead of detailed selection. [V09 and V11](../validation/TEST-PLAN.md) cover power, carry weight and rack fit.

The two drawings were rendered for review. Documentation checks covered links, subsystem references, port counts and phantom-load arithmetic. No physical mock-up or hardware tests ran. Port counts, the local headphone output, the external 24 V option and the panel layout remain illustrative. No architecture decision was approved.

**Next session** — Walk one actual event through the [patch list](../architecture/PRODUCT-CONCEPT.md#example-patch-list) and identify changes before agreeing on the minimum operating profile.

## S005

**13 December 2026 — Hotspot antenna and linked mixer operation**

After the first panel draft at `4220c99`, the owner requested chained control and a single PC audio device with more inputs, including a wired Ethernet connection. The [panel drawing](../architecture/PRODUCT-CONCEPT.md#one-box-in-two-setups) reserves space for a detachable antenna and two network ports. The [two-mixer drawing](../architecture/LINKED-MIXERS.md) shows an example combined channel map and traces input 17.

The [requirements](../REQUIREMENTS.md) separate unified control, aggregated audio and the proposed behavior during faults. Research R12 and planned decision ADR-010 cover the transport and PC interface. The [verification plan](../validation/TEST-PLAN.md) adds antenna checks and V14–V15 for recording, synchronization and link loss.

The three drawings were rendered for review. Documentation checks included links, register references, port counts, channel mapping and audio payload arithmetic. No hardware, driver or network tests ran. Antenna count, port layout, protocol, host software, linked latency, maximum chain length and shared output routing remain open.

**Next session** — Walk through a real event with one box and then two. Identify which inputs, outputs and mixes must be shared before selecting the link protocol.

## S006

**13 December 2026 — Six-channel module and eight product views**

Starting at `e5764e6`, the owner specified a standalone module with six combo inputs, six AUX outputs, stereo mains, a separate control LAN, two dedicated audio links and two antenna connectors. A follow-up removed the per-input LED meters. The [current front panel](../architecture/visuals/02-front.svg) keeps four status indicators. Channel levels and phantom state appear in software.

The [product guide](../architecture/PRODUCT-CONCEPT.md) now covers one mixer, the live setup, the internal functions and an example of six linked modules. The [channel map](../architecture/LINKED-MIXERS.md) assigns 36 physical inputs to the group. The 64 × 64 USB objective, timing, power arrangement, dimensions and board layout remain provisional.

### Files in this update

- Revised `README.md`, `PROJECT.md`, `docs/README.md`, `docs/REQUIREMENTS.md` and `docs/ROADMAP.md`.
- Revised `docs/architecture/PRODUCT-CONCEPT.md`, `LINKED-MIXERS.md`, `SYSTEM.md` and `LATENCY-BUDGET.md`.
- Added `docs/architecture/visuals/01-hero.png`, `02-front.svg`, `03-rear.svg`, `04-enclosure.svg`, `05-chain.svg`, `06-ecosystem.svg`, `07-exploded.svg`, `08-scale.svg`, `README.md` and `build.mjs`.
- Moved the original `mixer-panels.svg`, `linked-mixers.svg` and `show-connections.svg` into `docs/architecture/archive/16-input/`. Saved the intermediate render as `docs/architecture/archive/hero-with-meters.png`.
- Revised `docs/research/POWER.md`, `docs/research/README.md`, `docs/decisions/README.md`, `docs/validation/TEST-PLAN.md`, `docs/progress/STATUS.md` and this log.

Reviewed the render, regenerated the vector views and checked connector counts, expansion cables, channel ranges, load arithmetic, handbook links and archived originals. No CAD fit check, hardware test, USB enumeration or acoustic measurement has run.

**Next session** — Review the panel with actual plugs and antenna clearance. Define the routing, latency and recovery requirements for the first two linked units.

## S007

**13 December 2026 — Compact mixer, rack placement and dedicated monitor receiver**

Starting at `66e6952`, updated the [external concept](../architecture/PRODUCT-CONCEPT.md) for twelve female XLR/TRS inputs at the front, twelve male AUX outputs and a male Main L/R pair at the rear. Moved digital and power connections to the left. Added a small summary display, a fixed Main headphone jack and a shared signal light. Preserved software-only channel meters. The [stack](../architecture/visuals/16-stack.svg) stops at six including the master.

The owner clarified that the mixer jack and phone or PC monitoring always play Main L/R. Only the [receive-only belt unit](../architecture/visuals/17-listening.svg) gets an app-selected feed. Its arrows select a wireless range. Both proposed faces retain physical mute, volume and power. No frequencies or protocols were selected.

Published the [visual index](../architecture/visuals/README.md), [print sheets](../architecture/visuals/mockup-a4.pdf) and [file and review report](S007-REPORT.md). The previous visuals remain in Git. Moved the former exploded view unchanged to the archive. No internal design work or physical tests were part of this concept revision.

**Next session** — Run the T02 panel, rack and receiver mock-up review described in [status](STATUS.md).

## S008

**13 December 2026 — All stage audio on the front**

The owner chose a single front patch panel for the rack mixer. The [two rows of thirteen](../architecture/visuals/02-front.svg) put twelve combo inputs on the left, twelve AUX outputs beside them and the Main L/R pair next to the status display and headphone jack. The [rear](../architecture/visuals/03-rear.svg) carries USB, control, expansion, antennas and power. Both sides are available for ventilation.

Updated the [product guide](../architecture/PRODUCT-CONCEPT.md), [renders and drawings](../architecture/visuals/README.md), example rack, six-module wiring, handbook, requirements and test plan. The [split-panel concept](https://github.com/SamuelCicuitStudio/Digital-Audio-Mixer/tree/8ea26e7421b3dd84af3e1fa4041f3dbdc69f1d93e445aa2c94c69550e10ba5ec/docs/architecture/visuals) is preserved at `8ea26e7`. The wearable receiver and Main-only monitoring rules are unchanged.

The 19-inch 2U mounting arrangement, 442 × 160 × 86 mm case and 30 mm spacing within each bank are proposals. No mechanical fit or performance test has run.

**Next session** — Assemble the [three-page print study](../architecture/visuals/mockup-a4.pdf) and test release tabs, labels, cable bends and rack cover clearance at full occupancy under T02.

## S009

**13 December 2026 — 2U chassis and space allocation**

The owner asked for a concrete chassis size and a plan for the space. [ADR-008](../decisions/ADR-008.md) uses the Hammond RMCS19038BK1 as the working fit model, with a 431.80 mm wide, 88.34 mm high, 203.44 mm deep body and removable rack ears. Its brackets leave 61.77 mm behind the panels. The previous 39 mm row pitch exceeded that opening with the reference socket bodies.

Updated the [drawing](../architecture/visuals/26-chassis.svg), [coordinate list](../architecture/visuals/panel-centres.csv) and [mock-up sheets](../architecture/visuals/mockup-a4.pdf) for 29 mm spacing within banks and 34 mm between rows. The rotated lower row leaves 2 mm between nominal terminal fields and 1.085 mm at each bracket. The prior [S008 layout](https://github.com/SamuelCicuitStudio/Digital-Audio-Mixer/tree/d1987d628975a26cd3727393f42e0ca7051ef008f311f076ac35384b091e6345/docs/architecture/visuals) remains in Git.

Checked the projected rectangles, SVG views and PDF calibration. Physical fit, weight, heat and production approval remain open.

**Next session** — Measure the opening and fasteners and test real connector pairs under [V11](../validation/TEST-PLAN.md#v11-mixer-fit).

## S010

**13 December 2026 — Twelve assignable sockets plus dedicated Main L/R**

The owner clarified that six inputs and six outputs describe the starting assignment. Both rows take either direction on each numbered socket. The Main pair is additional. This replaces the [S009 full-width fixed banks](https://github.com/SamuelCicuitStudio/Digital-Audio-Mixer/tree/5be0c62c548f56bb712f0605f6a0b3644966b07d59d5b6992a2a0507e57c1f69).

Updated the [product guide](../architecture/PRODUCT-CONCEPT.md), [chassis study](../decisions/ADR-008.md), [linked totals](../architecture/LINKED-MIXERS.md#expansion-totals), power estimates, requirements, verification plan, [gallery and print sheets](../architecture/visuals/README.md). The proposed compact box uses 238 × 80 × 140 mm, with one module per 2U tray. The owner specified the NCJ6FA-H for all twelve positions. Either plug type carries either direction under software control. Custom XLR output leads have male plugs at the mixer. The [voltage review](../research/POWER.md#connector-voltage-review) remains open.

The [offline planner](../architecture/patch-planner.html) was exercised across all 4,096 direction maps in a browser. The cable inventory also passed checks for both directions and both plug types at each of the twelve positions. These checks cover the planning interface only. No electrical, mechanical or real-time performance test has run.

**Next session** — Test cable handling on the compact model under V11 and validate one physical role change under [V18](../validation/TEST-PLAN.md#v18-socket-direction).

## S011

**14 December 2026 — Separate hotspot and monitor antennas, USB-C to PC only**

The owner clarified the [rear panel](../architecture/PRODUCT-CONCEPT.md#rear-panel). One Wi-Fi antenna serves the hotspot. A separate RF transmit antenna sends the app-selected audio to the receiver. The PC is the USB host. The mixer has one USB-C device port, Ethernet for control, two LINK ports for chaining, a DC inlet and an on/off switch. Direct USB peripherals and V17 are deferred.

Replaced the [previous rear concept](../architecture/archive/03-compact-rear-s010.png) with a [new render](https://github.com/SamuelCicuitStudio/Digital-Audio-Mixer/blob/a13ad8b03f84b5924951018ca3ca7994eb8d73a2f1983ed96550fcaa36b7f217/docs/architecture/visuals/03-rear-antennas.png), [labelled drawing](../architecture/visuals/03-rear.svg) and [radio paths](https://github.com/SamuelCicuitStudio/Digital-Audio-Mixer/blob/a13ad8b03f84b5924951018ca3ca7994eb8d73a2f1983ed96550fcaa36b7f217/docs/architecture/visuals/22-radio.svg). Updated the handbook, power study, fit checks and [print sheets](../architecture/visuals/mockup-a4.pdf). The front patch remains unchanged.

The panel model checks 29 nominal reservations across both faces. The [chassis study](../decisions/ADR-008.md) reserves space for the two antenna mounts only. Antenna motion, rack clearance, USB performance and simultaneous radio operation still need physical testing.

**Next session** — Check the populated rear panel and both antennas on the tray under [V11](../validation/TEST-PLAN.md#v11-mixer-fit). Continue the single-socket test under [V18](../validation/TEST-PLAN.md#v18-socket-direction).

## S012

**14 December 2026 — Wireless monitoring for the engineer and wired mixes for the band**

The owner reserved the wireless receiver for the sound engineer in this revision. The band uses wired AUX sends. The front PHONES jack and phone or PC monitor playback remain on Main L/R. The two receiver designs are alternatives for the engineer.

Updated [REQ-MON-002 and REQ-MON-006](../REQUIREMENTS.md), the [listening paths](../architecture/visuals/17-listening.svg), [show setup](../architecture/visuals/18-ecosystem.svg) and [example patch](../architecture/PRODUCT-CONCEPT.md#example-patch-list). The patch illustrates two powered monitors and a stereo wired in-ear amplifier. The physical panel and software-selectable directions are unchanged.

[V08](../validation/TEST-PLAN.md) now checks that cue selection, receiver mute and RF loss leave the band’s wired AUX mixes and Main L/R unchanged. Hardware verification remains open.

**Next session** — Count the wired mono and stereo mixes for a real show under [T02](../ROADMAP.md#first-milestone) and continue the planned V11 and V18 fit and changeover checks.

## S013

**14 December 2026 — Standard mixer first, FLEX Monitor as a future option**

The owner separated the standard mixer from the engineer’s monitoring kit. The standard motherboard reserves an empty slot. Wi-Fi and Ethernet still provide control and Main L/R software playback. Wired AUX feeds serve the band. One optional FLEX Monitor TX in any supported unit can supply one stereo cue to FLEX Monitor RX across a group of up to six. This supersedes the built-in transmitter in [S012](https://github.com/SamuelCicuitStudio/Digital-Audio-Mixer/tree/aecab58ffcd4318b874a612fd71960de5b7bba555504a5f0f8baf46c22917ff4).

Removed the engineer event photo. Updated the [standard rear](../architecture/visuals/03-rear.svg), coordinates, [kit and insertion illustration](https://github.com/SamuelCicuitStudio/Digital-Audio-Mixer/blob/a13ad8b03f84b5924951018ca3ca7994eb8d73a2f1983ed96550fcaa36b7f217/docs/architecture/visuals/27-flex.svg), receiver and use drawings, [six-mixer path](https://github.com/SamuelCicuitStudio/Digital-Audio-Mixer/blob/a13ad8b03f84b5924951018ca3ca7994eb8d73a2f1983ed96550fcaa36b7f217/docs/architecture/visuals/28-linked-cue.svg) and [print sheets](../architecture/visuals/mockup-a4.pdf). The receiver now targets 40 × 50 × 18 mm. The mixer dimensions and front patch are unchanged.

Revised the charter, requirements, handbook, architecture, linked operation, latency, power and chassis studies, research and decision registers, status and roadmap. Added the [kit and slot concept](https://github.com/SamuelCicuitStudio/Digital-Audio-Mixer/blob/a13ad8b03f84b5924951018ca3ca7994eb8d73a2f1983ed96550fcaa36b7f217/docs/architecture/WIRELESS-MONITORING.md), [component evidence and provisional budgets](https://github.com/SamuelCicuitStudio/Digital-Audio-Mixer/blob/a13ad8b03f84b5924951018ca3ca7994eb8d73a2f1983ed96550fcaa36b7f217/docs/research/WIRELESS-FEASIBILITY.md) and [separate checks for the base and optional releases](https://github.com/SamuelCicuitStudio/Digital-Audio-Mixer/blob/a13ad8b03f84b5924951018ca3ca7994eb8d73a2f1983ed96550fcaa36b7f217/docs/validation/TEST-PLAN.md#v19-standard-mixer-with-empty-slot). No component, physical fit, RF protocol or performance figure has been validated. No production design was started.

Rebuilt all 26 SVGs, checked the standard and kit antenna counts and single-card group drawing, and verified local links across 22 Markdown files. The exported RX outlines measured 40.02 × 50.02 mm and each 50 mm calibration bar measured 50.02 mm. Recalculated the two PCM payloads and illustrative free-space margins. These checks cover the documents and arithmetic only.

**Next session** — Review the standard event patch and the physical and power reservations. Keep the empty-slot assessment independent of a working radio.

## S014

**14 December 2026 — Case dimensions, CAD and connector seating**

Configured UCS238-80-140BB3KS as a black, unvented reference with R3 corners and S feet. Takachi’s configurators recognized the code but returned empty CAD responses. Added the [project STEP models, DXF and offline viewer](../../mechanical/README.md) using published dimensions and documented assumptions. Downloaded the NCJ6FA-H and NC3MAH supplier STEP files for a separate local assembly. Supplier files and that assembly remain outside the public release.

Updated the [case record](../decisions/ADR-008.md), overview, handbook, product guide, gallery, research status and [fit test](../validation/TEST-PLAN.md#v11-mixer-fit). Revised the shared drawing geometry, panel coordinates and [four-page A4 mock-up](../architecture/visuals/mockup-a4.pdf). Added [three views at the same scale](../architecture/visuals/29-envelope.svg) and a [panel contact detail](../architecture/visuals/30-panel-check.svg).

Reimported the STEP exports and checked their solids, bounds and DXF reference circles. The simplified model does not capture the small contacts seen with the supplier solids. Opposed model gaps are about 1.884 mm for the combo sockets and 1.800 mm for the mains. The 83 mm height with feet leaves 5.90 mm of a 2U pitch. These are model checks. No panel, tray or physical fit has been approved.

**Next session** — Obtain the configured blank drawing and check both connector types on a 1.5 mm sample. Resolve the seating contacts, solder access, latch movement and tray allowance before releasing cutouts.

## S015

**14 December 2026 — Panel components and PCB fit**

Added the [mechanical parts list](../../mechanical/docs/PACKAGING.md), [board plan](../../mechanical/assets/board-plan.svg), trial panel openings, eight board outlines and a side fan option. The detailed local STEP and browser model use Neutrik front and rear sockets, a Crystalfontz display, four KiCad connector models and a Noctua fan. The toggle and indicators follow drawings. The public build includes the sources and reproduction instructions.

The original PHONES position caused 1.0 mm shoulder contact. Moving the jack and carrier 1.10 mm inside cleared it. Checked board windows, fan bracket, accessory seating and reserved FLEX space. The opposing Main pin gap remains 1.8 mm. Review the front connector and control Ethernet fixing contacts in [V11](../validation/TEST-PLAN.md#v11-mixer-fit). The panel pattern, component choices, board sizes and cooling remain provisional.

## S016

**14 December 2026 — Front control strip, handles and switched AC**

Kept the 238 × 80 × 140 mm body and all fourteen analog positions. Moved Ethernet, USB-C and both antenna positions to the [front](../architecture/visuals/02-front.svg). Removed the mixer display and LEDs. Added local PHONES level and a pair of metal handles on separate brackets. The [rear](../architecture/visuals/03-rear.svg) holds LINK A/B and a C14 inlet with a black plastic rocker.

The [fit model](../../mechanical/docs/PACKAGING.md) allows 278 mm across handles and 142 × 90 mm for the main PCB beside the internal supply. Reimported the public and detailed STEP assemblies, checked the DXF, exercised the two viewers and verified the print scale. Both viewers can swap the standard cap for an SMA fit check. The proposed socket bodies clear by 5.48 mm. The detailed build uses the Alps rotary control model. The inlet, supply, brackets, handles and knob cap use project geometry.

**Next check** — Use the unpowered [V11 mock-up](../validation/TEST-PLAN.md#v11-mixer-fit) for plug and hand clearance, antenna movement, handle mounting and panel seating. Review mains safety, heat and board space before hardware release. Refresh the older photographic concepts after the physical layout review.

## S017

**14 December 2026 — Betty, panel labels and full-size PHONES**

The owner named the mixer **Betty** and specified **Samuel Circuit Studio**. The [silver B logo](../../mechanical/labels/Betty.svg) has three faders with turquoise, blue and amber caps. The [paper stickers](../../mechanical/labels/README.md) propose BTY-12 as the model reference. The rear includes writable revision and serial fields, a QR link to the handbook and a prototype notice pending AC review. Both viewers map the graphics to the panel surfaces, with the printable sheet embedded.

Changed the mixer PHONES connector to 6.35 mm stereo TRS. A Neutrik NRJ6HF on a vertical board fits the trial Ø11.2 opening. Moving the LEVEL assembly 0.60 mm forward cleared a pin intersection in both builds. Reimported the STEP files, matched the 57 opening references to the DXF and checked the two A4 scales, handbook QR and both viewer downloads.

**Next check** — Print on paper first. Check the bottom label margin, latch clearance, full-size plugs, board solder clearance and knob access in [V11](../validation/TEST-PLAN.md#v11-mixer-fit). Leave serial, revision and final electrical information for the actual hardware.

## S018

**14 December 2026 — Betty on GitHub**

Placed the [Betty banner](../../mechanical/labels/Betty-banner.png) at the top of the [repository README](../../README.md). It uses the faceplate emblem and lettering on a dark background. The [label generator](../../scripts/mechanical/labels/build.py) exports the banner alongside the panel artwork. The physical fit checks from [S017](#s017) remain open.

## S019

**14 December 2026 — Formed Betty lid and shared USB-C port**

Recessed the three-fader mark in the upper cover of both mixer assemblies. Added the Lid detail view and a purple power delivery reservation on Main. Reimported the blank case and both mixers. The logo probes confirmed 0.60 mm displacement on both metal faces. All 57 panel references matched the DXF. The known [panel contacts](../../mechanical/README.md#connector-checks) still need review.

Updated the front USB-C + PD legend, label sheet and illustrations. Checked QR decoding, print scales, viewer controls and both local downloads. [ADR-004](../decisions/ADR-004.md) proposes the TPS25751D, SuperSpeed lane switching, class-compliant stereo and a separate Windows ASIO evaluation.

**Next check** — Request a forming assessment, measure the [supply margin](../research/POWER.md#usb-charging-budget) and run [V22](../validation/TEST-PLAN.md#v22-usb-audio-and-charging) on evaluation hardware. PD charging, USB firmware and driver performance remain unverified.

## S020

**14 December 2026 — Local USB, shared Ethernet and wired monitoring**

Confirmed the two fixed MAIN L/R XLRs and kept the proposed USB-C PD output. Switched local audio and service to USB 2.0 High-Speed. Only the master can expose local USB audio in a chain. [NETWORK](../decisions/ADR-010.md) now combines system audio and management for the planned BETTY Virtual Soundcard. LINK A/B remain dedicated to intermodule audio and timing. The master may occupy any position.

Removed the wireless monitoring product, second antenna, cutout, slot and power reservation. Wi-Fi now serves control only. Rebuilt the [handbook](../README.md), panel artwork, CAD, viewer, diagrams and print sheets. Preserved earlier work through revision links. The [bandwidth planner](../architecture/bandwidth.html) distinguishes FLEX counts and separately mapped Main returns.

**Checks** — Reimported the blank case and both populated assemblies. Matched 42 analog references and 14 trial cuts. Existing analog and NETWORK connector contacts still require physical review. Verified the scale bars, handbook QR, single antenna and local viewer controls. The planner passed 1,638 network payload scenarios plus USB profile and mixed-patch checks.

**Next checks** — Compare HS controllers and Ethernet traffic separation on evaluation hardware. Verify clocking, service isolation, local latency, network drivers and charging margin before claiming supported modes. See [V05, V14, V22 and V23](../validation/TEST-PLAN.md).

## S021

**14 December 2026 — One Artix-7 per unit and the first routed RTL**

Started from 036f12c on main. [ADR-003](../decisions/ADR-003.md) selects XC7A200T-2FBG484I for audio processing, routing and real-time communication. Retired the multi-FPGA and dedicated DSP alternatives. Updated the charter, requirements, architecture, timing model, validation and roadmap. Preserved S020 port and monitoring decisions.

Added the [FPGA workspace](../../fpga/README.md) with ISE project, Verilog, UCF, reference models, reproducible tests, budget sweep, specifications and evidence. Verified part resources against AMD documentation. The initial isolated environment had a licence mismatch at MAP. Repeated the regression successfully in the licensed ISE 14.7 environment.

Four Python tests, full ISim and Icarus passed. Both targets completed XST, NGDBuild, MAP, PAR and TRCE at an 8 ns internal constraint. The [report](../../fpga/docs/FPGA-VALIDATION-REPORT.md) records paths, resources, slack, warnings and exclusions. No board timing, hardware measurements or complete mixer are claimed.

**Next** — Continue phase 1 with a wider accumulator, FIR and biquad validation and metering. Defer remaining component choices pending the [hardware requirements](../../fpga/docs/HARDWARE-REQUIREMENTS.md).

## S022

**14 December 2026 — DSP foundations and filter precision**

Started on main at c06b3c6. Added the [Phase 1 ISE project](../../fpga/projects/ise/foundations.xise), wide MAC comparison, parameterized FIR, direct-form I biquad, timestamped peak and RMS meter, integer and SciPy models and deterministic regressions. The 64-bit sum retained cancellation after a 48-bit overload. Corrected DC gain in quantized Butterworth coefficients and carried the biquad rounding remainder to suppress the tested impulse tails.

All nine Python tests passed. ISim and Icarus agreed across nine benches including 3,857 completed lane samples and 84,000 decay samples. The combined lane completed XST, NGDBuild, MAP, PAR and TRCE on the XC7A200T. The [report](../../fpga/docs/PHASE-1-RESULTS.md) records internal timing, the FIR resource comparison, numerical checks, warnings and open physical tests.

**Next** — Begin Phase 2 with cascaded filter sections and a single channel strip. Recheck the small hold margin under integration. Leave board I/O constraints and hardware performance open.

## S023

**14 December 2026 — Stereo channel strip**

Added a seven-section filter sequencer, linked dynamics, optional automatic gain, protected configuration and aligned bypass. Revised error feedback after a low-frequency precision failure. Sixteen Python tests passed and eleven benches passed in ISim and Icarus. ISE routed one stereo pair with 26 DSP blocks, 3,120 LUTs and a 223-clock path. Check the narrow 0.010 ns hold margin again at integration. See the [Phase 2 results](../../fpga/docs/PHASE-2-RESULTS.md).

**Next** — Verify routing, mixing, atomic scene changes and sample deadlines across all FLEX direction masks.

## S024

**14 December 2026 — Programmable audio fabric**

Added a graph compiler, double-buffered routing table, scheduled 61-bit bus accumulator and 16-frame crossfade. All 21 Python tests passed. Two simulators verified all FLEX masks, loss isolation, allocation rejection, frame wrap and concurrent configuration. The largest local mix consumed 128 clocks per pass. See the [Phase 3 results](../../fpga/docs/PHASE-3-RESULTS.md).

**Next** — Verify serial audio, asynchronous FIFOs and the external USB controller interface.

## S025

**14 December 2026 — Serial audio and clock crossings**

Added independent ADC and DAC models, serial audio framing, dual-clock queues, a role-gated USB peer and timestamped feedback. Corrected the TX slot load after a bit mismatch. ISim and Icarus checked 1,224 channel transactions, two clock drift trials and 19 USB peer ticks. The Python controller model quantified missed service and recovery. See the [Phase 4 results](../../fpga/docs/PHASE-4-RESULTS.md).

**Next** — Test BETTY-Link framing, multi-unit scheduling, clock recovery and topology faults.

## S026

**14 December 2026 — BETTY-Link and synchronization**

Built full-duplex audio framing, CRC, scheduled forwarding and alignment, topology discovery, map activation, wrap-safe timestamp arithmetic and lock supervision. ISim and Icarus tested eleven master placements. A six-box line takes five sample periods to align. The direct 491.52 Mbit/s candidate cannot carry 72 slots at 192 kHz. See the [Phase 5 results](../../fpga/docs/PHASE-5-RESULTS.md).

**Next** — Check duplex Ethernet PCM and Linux management sharing against a Python UDP peer.

## S027

**14 December 2026 — Computer Ethernet audio**

Ran a Python PCM peer first, then verified FPGA Ethernet timing in cycles, CRC, IPv4 and UDP checksums, reorder and playout, management priority and overflow. ISim and Icarus matched the 12-channel fault and 72-channel duplex benches. These tests used a synchronous MAC interface and local sockets. See the [Phase 6 results](../../fpga/docs/PHASE-6-RESULTS.md).

**Next** — Integrate mandatory functions in one Artix-7 project and check actual timing, capacity and clock boundaries.

## S027A

**14 December 2026 — Audible example of the mixer**

[Rendered a 3.2-second stereo example](../../fpga/docs/HEAR-THE-MIXER.md) with the previously published Phase 3 fabric. Icarus switched four scenes while processing 153,600 input pairs. Each output matched an independent matrix calculation before 16-bit WAV export. The example demonstrates digital routing and summing. Phase 7 remains in progress.

## S027B

**14 December 2026 — Computer connection and local USB**

Separated the timing leader and the PC gateway. Added a time slot for requests and grants, a group mailbox, full-system ISE project and [two-box simulation](../../fpga/simulation/system/tb_linked.v). Confirmed that only the gateway offers its local USB audio while a NETWORK session is live. The proposed PC chooser offers both paths on that unit. USB protocol and the virtual soundcard remain outside FPGA scope.

ISim and Icarus passed the [gateway test](../../fpga/reports/implementation/S027B-gateway.json) at 2 + 3 + 6 connection positions, including a competing session, corruption and reconnection. Icarus also passed a full two-box digital path and a USB-to-NETWORK transition at three rates. These checks assume known neighbours, a valid clock and a PC session indication. The [operator guide](../architecture/LINKED-MIXERS.md) explains channel scope and loss behaviour.

**Next** — Finish Phase 7 regression and check routed timing before judging combined capacity.

## S027C

**14 December 2026 — Independent mono inputs**

Updated the integrated build to twelve mono strips. Each has eight movable parametric bells plus separate cut filters, DC rejection and a de-esser detector. Software can copy control settings. No adjacent channel controls the gain detector. Stereo Main and panning remain. The earlier Phase 2 pair remains a standalone comparison. Added a [browser sketch](../architecture/channel-eq.html) and tested twelve channel selections, adding, moving and removing points, the eight-band cap, bypass and undo at desktop and mobile widths.

Icarus checked 3,456 input samples across three rates with twelve live changes. The [numerical results](../../fpga/docs/MONO-INPUTS.md#numerical-checks) flag a narrow bass filter at 192 kHz above the 0.05 dB target. This is a design study. The complete ISim comparison and ISE 14.7 timing run for this revision are still in progress.

**Next** — Verify the integrated mono configuration and extract actual implementation limits.

## S027D

**14 December 2026 — Channel feature inventory and first integrated mono synthesis**

Published an [operator-facing inventory](../../fpga/docs/FEATURES.md) separating controls per input, shared resources and external work. XST synthesized all twelve eight-band input strips in the complete system. The [estimate](../../fpga/docs/FPGA-RESOURCE-BUDGET.md#s027d--twelve-independent-input-strips) is 78.9% of LUTs and 32.2% of DSP slices. Preserve the eight-band profile while checking placement pressure. Compared the build manifest against the actual synthesis inputs.

**Next** — Record mapping, routing, timing and both complete simulation runs for this revision.

## S027E

**14 December 2026 — Live FLEX map and full digital regression**

Verified the full digital top changing 09 to input, 02 to output, then every FLEX bit both ways without a reset. Both HDL simulators passed 26 changes and 960 slot checks with Main preserved. The [planner](../architecture/patch-planner.html) displays the resulting input mask. A browser check walked 4,096 masks one bit at a time and retained the cable choices. Physical switching, phantom and queued-audio transitions remain [V18 work](../validation/TEST-PLAN.md#v18-socket-direction).

Compared [all 29 benches](../../fpga/reports/implementation/S028-regression.json) in Icarus and ISim, including twelve mono strips and the two-box return path. The new direction bench ran as a separate additional test in each simulator. Translation completed without errors. The high-fanout reset/control global buffer warning requires review.

**Next** — Check actual placement, routing and static timing in ISE.

## S027F

**14 December 2026 — FPGA audit baseline**

Verified the integrated implementation inputs and repeated all 29 existing Icarus benches on a8a760f. The recorded dual-engine evidence matched, including 11 queue and timing traces. Added an [elaborated inventory](../../fpga/reports/audit/baseline-structure.json) and [prioritized audit](../../fpga/docs/FPGA-ENGINEERING-AUDIT.md). An additional test reproduced a stale source during interrupted loading and an invalid initial scene. The licensed ISE implementation continues on its original input set.

**Next** — Recheck disappearing sources and FLEX transitions before running the revised integrated design.

## S027G

**14 December 2026 — Guarded mixer changes**

Fixed interrupted source loads and invalid first-scene dimensions. Added busy and high-water diagnostics, a [staged FLEX transition](../../fpga/docs/INTEGRATION-INTERFACE.md#changing-flex-direction-while-powered) and [line-wide admission](../../fpga/docs/AUDIO-FABRIC.md#admission-for-the-integrated-mixer). The independent controller remains responsible for physical voltage and switching safety. Eight targeted Icarus benches and 32 Python tests passed. The revised 96 kHz system exercised two handoffs through 1,752 socket checks. The separate guard test exercised 26 changes. The ongoing ISE run uses the original, frozen RTL.

**Next** — Verify clock and memory requirements, metering, simultaneous workload and timing on the revised system.

## S027H

**14 December 2026 — Signal metering**

Measured 250 clocks for a parallel observer scanning 50 taps. Eight targeted Icarus benches including the integrated and linked systems passed. The [readout protocol](../../fpga/docs/INTEGRATION-INTERFACE.md#meter-readout) distinguishes instantaneous gain from windowed peaks and mean square. The control model converts levels for display. Revised implementation timing and physical acquisition remain untested.

## S027I

**14 December 2026 — Timestamped PC queue and bounded management**

The [integrated NETWORK profile](../../fpga/docs/FPGA-INTERFACES.md#computer-audio-contract) now accepts 256 device timestamps and exposes fill, peak, late and duplicate counts. Icarus checked 4,718,592 channel words through rollover. A stress test reproduced a stuck management sender at 192 kHz. Rejecting oversize bodies restored progress with audio launch unchanged. [Six Icarus checks](../../fpga/reports/audit/network.json) and 34 Python tests passed. [Host simulations](../../fpga/reports/audit/host-model.json) compare ring sizes and drift. Local UDP has no physical PHY or driver coverage.

**Next** — Combine all six complete mixers and investigate the timing cost of the integrated changes.

## S027J

14 December 2026 · [Six-box integration](../../fpga/docs/FPGA-VALIDATION-REPORT.md#six-box-integrated-run) passed nine rate and gateway combinations. [Audio comparison](../../fpga/reports/audio_quality/README.md) covers 78 profiles and the difference between a sample ceiling and a reconstructed peak. The original placement job continues separately.

## S027K

14 December 2026 · [Clock review](../../fpga/docs/CLOCK-ARCHITECTURE.md#clock-crossing-inventory) checks four queues and 12 reset releases before mapping. The measured trim loop lost lock in some drift cases. A separate frequency pre-lock model sustained the 24 selected offsets. [Restart tests](../../fpga/reports/audit/restart.json) exercise six directed rate changes at four group sizes.

## S027L

14 December 2026 · [Optional storage](../../fpga/docs/MEMORY-ARCHITECTURE.md#optional-storage-experiment) covers 16,384 bursts and separates mandatory mixing from effects. [Package inventory](../../fpga/reports/audit/mig-catalog.json) confirms the six populated bank groups in the installed MIG catalog. No generated controller or component selection.

## S027M

14 December 2026 · [Final MAP counts for the original integration](../../fpga/docs/FPGA-RESOURCE-BUDGET.md#integrated-placement-before-the-audit-repairs) reveal 75.10% slice occupancy. A second Yosys synthesis measures changes after the FLEX UI guard, metering and network queue work. [Isolated timing recheck](../../fpga/docs/FPGA-VALIDATION-REPORT.md#historical-timing-recheck) keeps the old strip numbers separate.

## S027N

14 December 2026 · [Verilog transition tests](../../fpga/docs/MONO-INPUTS.md#live-edit-limits) reproduced a large internal peak when switching EQ settings abruptly. Added a control planner for incremental steps and faded replacement. [Precision checks](../../fpga/docs/FIXED-POINT-STRATEGY.md#coherent-sums-and-stability) include accumulator bounds, pole locations and residual tails. All 37 Python regression tests passed.

## S027O

14 December 2026 · [Sustained traffic](../../fpga/reports/audit/soak.json) exercised six mixers over 8,192 sample frames. [Isolation and digital timing](../architecture/LATENCY-BUDGET.md#serial-impulse-and-mixer-scheduling) measured twelve distinct input presets per rate and three serial sample periods independent of bypass. These results apply to the guarded revision before cumulative FIFO counters.

## S027P

14 December 2026 · [Cumulative bridge counters](../../fpga/docs/INTEGRATION-INTERFACE.md#cumulative-audio-bridge-diagnostics) preserve fault history across handover and link loss. Seven Icarus tests and a structural synchronizer check passed for this change.

## S027Q

14 December 2026 · [LINK timing](../../fpga/docs/BETTY-LINK-PROTOCOL.md#measured-transport-window) now allows 134 clocks of additional fixed transport delay in both directions at all three rates. The original schedule allowed 22. Four related Icarus benches passed.

## S027R

14 December 2026 · [Membership checks](../../fpga/docs/BETTY-LINK-PROTOCOL.md#admission-before-map-activation) enforce consistent topology and return assignments in a software reference model. Forty Python tests passed including every six-member order and each link partition. Deployment of the controller remains open.

## S027S

14 December 2026 · Repeated the [six-mixer run](../../fpga/reports/audit/full-line-Q.json) after the diagnostic counters and grant-window change. Both simulator checks passed. [All 34 Icarus benches](../../fpga/reports/audit/regression-Q.json) also passed on the same RTL. The [receive test](../../fpga/docs/FPGA-INTERFACES.md#control-isolation-and-receive-limits) exercises the 72-slot format and a full management queue. [USB payload sizes](../../fpga/docs/FPGA-INTERFACES.md#local-usb-admission) include small clock differences and packed samples.

## S027T

14 December 2026 · [The integrated reference route](../../fpga/docs/FPGA-RESOURCE-BUDGET.md#integrated-timing-before-the-audit-repairs) completed with −3.517 ns worst core setup slack, 62,904 setup and 260 additional unconstrained hold findings. Hardware selection remains gated.

## S027U

14 December 2026 · The [crossfade review](../../fpga/docs/AUDIO-FABRIC.md#check-the-fade-as-a-separate-graph) found a loop that exists only during interpolation. Added two-bank admission to the reference controller. All 43 Python tests passed including three transition cases.

## S028

**14 December 2026 — Integrated mixer and timing review**

The integrated reference missed the 8 ns core period. The revision changes LINK history access, strip control storage, gain calculation scheduling and network memory writes. All 34 Icarus benches passed. Verilator and Icarus also checked the new history path and six-mixer case. Yosys maps 9,476 fewer LUTs and 4,641 more flip-flops. A fresh ISE route is required to assess timing. See the [Phase 7 results](../../fpga/docs/PHASE-7-RESULTS.md).

**Next** — Keep hardware selection on hold until the revised implementation, clock crossings and external timing are verified.

## S029

**14 December 2026 — Shared effects feasibility**

Kept optional effects separate from the mandatory path. Tested 19 models per rate, dry fallback and insert/send patches, and a signed shared arithmetic engine in Icarus and ISim. An aligned echo cancellation example deteriorated with a single sample of reference error. Published the rejected combinations alongside the viable model budgets. No optional effect is qualified for the product. See the [Phase 8 results](../../fpga/docs/PHASE-8-RESULTS.md).

**Next** — Extract board requirements while the mandatory FPGA timing gate stays open.

## S030

**14 December 2026 — Board requirements and package checks**

Converted measured digital limits into converter, clock, transport and control comparisons. Checked the actual ISE package for capacity and reserved shared functions. Recorded optional DDR capacity, boot image space and datasheet current requirements. The provisional bank study excludes pin assignments, controller generation and release files. See the [Phase 9 results](../../fpga/docs/PHASE-9-RESULTS.md).

**Next** — Keep the hardware decision on hold while verifying revised timing, physical crossings and the controller interfaces.

## S030A

**14 December 2026 — RTL quality, rounding proofs and ASIC portability**

[Generic synthesis](../../fpga/docs/ASIC-MIGRATION-STRATEGY.md) repeated identically across six modules. Recorded 128 [lint warnings](../../fpga/reports/audit/quality.json) and reviewed guard conditions, inferred technology, IP and library boundaries. [Independent SAT comparisons](../../fpga/reports/audit/round-sat.json) proved the integer result and clip for every input of all seven rounding formats. Each deliberate error in the comparison failed. Corrected meter readout bandwidth to include all three register reads. These results cannot establish whole-mixer equivalence, foundry timing or ASIC licensing clearance.

## S030B

**14 December 2026 — FLEX state proof and repeat audio tests**

Proved the [FLEX state invariant](../../fpga/docs/INTEGRATION-INTERFACE.md#flex-proof-and-controller-boundary) and demonstrated token reuse at change 4,097 plus loss of recovery on an injected illegal state. Replayed the actual register traces through an offline authority model including 12,506 rejection trials. A board still needs independent inhibit and supervision. Repeated the [audio](../../fpga/reports/audio_quality/numeric-T.json) and [latency](../../fpga/reports/audit/latency-T.json) tests on the timing revision. All 405,441 resulting samples and the slot-normalized latency matched the earlier profiles.

## S030C

**14 December 2026 — Integrated and isolated synthesis**

[ISE XST](../../fpga/reports/audit/synthesis-T.json) completed the revised mixer. The net estimate fell by 9,651 LUTs with an increase of 6,786 registers, 14 DSP48E1 blocks and 83 RAMB36 equivalents. [Memory shapes and review](../../fpga/docs/FPGA-RESOURCE-BUDGET.md#xst-comparison-of-the-two-integrated-revisions) show how those resources changed. The [separate arithmetic engine](../../fpga/reports/implementation/S029-dot.json) used four DSP48s in XST. Neither synthesis period proves timing.

## S030D

**14 December 2026 — Coverage index and six-box DSP workload**

The [dashboard](../../fpga/docs/FPGA-VALIDATION-REPORT.md#engineering-dashboard) ties 24 bounded digital capabilities to integrated modules and related tests. It distinguishes the 34-bench regression from independent experiments and board requirements. The [six-box run](../../fpga/reports/audit/line-dsp-T.json) exercised 42 driven positions, 30 inactive strips, 12 distinct parameter sets at each rate, 86 terms and simultaneous host and routing activity. All 49,248 strip comparisons and 9,360 processed send checks matched. Physical timing, real controllers and analog operation remain open.

## S030E

**14 December 2026 — Original route endpoint analysis**

Reanalyzed the completed original placement and checked all 62,904 unique failing endpoint names and sites against the primary TRCE and PAR counts. [Setup TNS and destination groups](../../fpga/docs/FPGA-RESOURCE-BUDGET.md#where-the-original-route-missed-setup) derive from the verified XML. The 125 MHz core missed by −3.517 ns at worst and −79,451.159 ns in total. Three mode and membership signals started 45,142 worst endpoint paths. Prioritize control distribution alongside arithmetic in the revised review.

## S030F

**14 December 2026 — LINK admission**

The offline scene compiler now rejects records that miss the [audio or grant deadline](../../fpga/docs/BETTY-LINK-PROTOCOL.md#record-deadlines-and-cable-direction) even when the average bit rate fits. All 45 Python tests passed. The transport screen exercised 1,260 cases and enumerated 140 directed segment positions. No electrical interface or cable length has been approved.

## S030G

**14 December 2026 — Static EQ accuracy**

Added an optional [control-side check](../../fpga/docs/FIXED-POINT-STRATEGY.md#checking-a-whole-eq-curve) of all frequencies for a specified one-to-eight-bell curve. Checked 6,174 individual settings at two tolerances, a mixed cascade and a repeated narrow cut. The latter exceeds both tolerances at all rates. All 48 Python regression tests passed. The check leaves the frozen RTL, eight available bands and existing sound settings intact.

## S030H

**14 December 2026 — Hardware decision and review index**

The [61-topic index](../../fpga/docs/FPGA-ENGINEERING-AUDIT.md#review-index) connects each area to tests, decisions and open limits. The [18 decision gates](../../fpga/docs/FPGA-DEVELOPMENT-ROADMAP.md#hardware-selection-gate) keep final hardware selection on hold. The [review checker](../../fpga/audit/review.py) verified the cross-references and dispositions of 28 findings. Six were resolved in their specified scope. Three of the four critical findings still need independent supervision, validation or control of external paths.

## S030I

**14 December 2026 — Intermediate repair regression**

ISim and Icarus matched across the [34 benches at checkpoint I](../../fpga/reports/implementation/S028I-regression.json), including the larger NETWORK queue and guarded FLEX transition. All 151 recorded source files were checked against 961d8b9. This is a separate checkpoint before the later bridge, scheduling and timing changes.

## S030J

**14 December 2026 — Timing revision regression**

Icarus and ISim 14.7 agreed on [all 34 benches and 11 saved traces](../../fpga/reports/implementation/S028T-regression.json) for timing revision T. [Source checks](../../fpga/audit/README.md#timing-revision-t) matched 155 files to Git, including two earlier offline policy files. The separate Python regression exercises current policy. This comparison covers functional simulation only.

## S030K

**14 December 2026 — Any eligible PC connection**

Verified [270 full-system configurations](../../fpga/docs/FPGA-VALIDATION-REPORT.md#every-leader-and-pc-position) with all timing-leader and PC positions on lines of two through six at three rates. The 68,640 mixer frame checks passed. All 14,040 NETWORK capture packets matched including slot order, playback returns, unused channels and checksums. A deliberately swapped pair with valid checksums was rejected. These are stable sessions with ideal clocks.

## S030L

**14 December 2026 — Standalone NETWORK feedback**

The [offline compiler](../../fpga/docs/FPGA-ENGINEERING-AUDIT.md#b29) now distinguishes a remembered LINK block from a standalone capture index. [Icarus captured 360 complete audio packets](../../fpga/reports/audit/standalone.json) from the system top. They matched for all six block settings. The older compiler accepted 360 of 432 closed NETWORK loops. The revised compiler rejected all 432 and admitted all 432 matching open cases. Linked NETWORK and standalone USB retained the expected results. All 50 Python tests passed. Repeating the 1,260 transport admission cases changed only the source digest. The frozen implementation RTL is unchanged.

## S030M

**14 December 2026 — FPGA interface map**

Published a [review snapshot](../../fpga/contracts/README.md) of the integrated RTL boundary. The checker identified 36 ports with 107 input and 80 output bits. It rejects drift in the port list, clocks, evidence and bank totals. Chromium exercised the offline viewer at five widths, all six banks, eleven groups and a filtered USB export. Both board profiles keep six additional clock mates free. The study assigns no physical pins and leaves the external adapters open.

## S030N

**14 December 2026 — Separate board UI and logical connections**

Moved the [board UI](../../fpga/board-ui/README.md) into separate HTML, CSS, JavaScript and asset directories. Open `fpga/board-ui/html/index.html` with the rest of its folder intact. The generator leaves interface code untouched. A [Yosys connectivity check](../../fpga/reports/audit/port-map.json) accounted for every bit of all 36 ports. The signal table and CSV now identify the direct internal connection. Browser checks passed on the local files at five widths.

## S030O

**14 December 2026 — EQ scheduling comparison**

Five [isolated variants](../../fpga/docs/EQ-SCHEDULE-STUDY.md) passed the mono and integrated Icarus tests. The six-band skip saved 24 clocks inside a strip and no clocks at the unchanged mixer deadline. Both versions used four DSP48E1 primitives in the isolated filter. Earlier capture with eight bands reduced the mixer peak from 616 to 592 clocks. At all three rates and three PC positions, the Verilator test retained the reference six-unit trace hash covering 4,104 snapshots. Keep eight bands. This study does not change RTL under implementation or establish clock closure.

## S030P

**14 December 2026 — Group scene acknowledgements**

Added [controller staging and readback](../../fpga/docs/AUDIO-FABRIC.md#coordinated-scene-changes) with tests for stale receipts, rollback, incomplete writes, generation wrap and interrupted activation. Verilator and Icarus each passed 8,448 mixer frame checks with identical readbacks. Of 64 possible sets of commit recipients, 62 produced different active generations across the group. Only full delivery was accepted. Seven corruptions of each report were rejected. The experiment excludes physical controllers and does not guarantee atomic activation.

## S030Q

**14 December 2026 — Offline console and control platform**

Added the [operator console](../../control-ui/README.md) and [feature review](../../control-ui/FEATURES.md). The tests exercise a separate destination and source bank, a PC on a third unit, independent monitor sends, Main processing controls, multi-touch and a spectrum overlay. Chromium passed 22 landscape sizes and 441 ordered unit combinations. The analyzer test used a generated 1 kHz signal. The web preview controls no equipment. [ADR-005](../decisions/ADR-005.md) keeps controller hardware open. The FPGA board map retains its 36 port groups and 187 bits. No changes were made to the implementation sources in the running ISE job.

## S030R

**14 December 2026 — Revision T placement and spectrum capture**

The [second MAP](../../fpga/docs/FPGA-RESOURCE-BUDGET.md#map-comparison-of-the-two-integrated-revisions) uses 79,184 LUTs and 25,354 occupied slices. This is placement evidence. Separately, [a selected meter tap](../../fpga/experiments/spectrum/README.md) passed Icarus and Verilator with matching 7,168-word captures, a deliberate late-reader test and a Python FFT check at all three rates. The observer remains outside the integrated RTL. No changes were made to the running job.

## S030S

**14 December 2026 — One linked mixer and stereo output study**

[The console](../../control-ui/README.md#try-a-linked-stage) now scrolls across every channel on a single row. One pinned Main L/R controls the group. A System setting assigns the physical pair independently of PC location. Each mic strip has its own guarded 48 V control. Chromium checked a horizontal swipe, multi-touch, 72 input positions, recall, 441 source/PA/PC assignments and 22 landscape sizes.

[An isolated stereo output study](../../fpga/experiments/main_pair/README.md) produced matching words in Icarus and Verilator, including shared gain, independent eight-band filter histories and a bypass ramp. Its 199-clock latency exceeds the 35 clocks remaining in the 192 kHz peak schedule. Group summation, final placement and output alignment remain open. Neither the mono input design nor the running FPGA build was changed.

## S030T

**14 December 2026 — Parallel output timing trial**

The [Main observer](../../fpga/experiments/main_pair/README.md#parallel-timing-experiment) ran alongside the full-system test without changing its DAC signals. Icarus and Verilator agreed on 60 original frames, 57 stereo results, 54 delayed publications and three mute observations. The fixed-point replay passed. The study costs one additional sample tick. [B31](../../fpga/docs/FPGA-ENGINEERING-AUDIT.md#b31) tracks the separate group summation, transport and single-owner problem.

## S030U

**14 December 2026 — Linked input access and group sum study**

[The linked preview](../../control-ui/README.md#try-a-linked-stage) fits whole strips beside the master and jumps to a named input across devices. The updated landscape tests passed. An isolated [group sum](../../fpga/experiments/main_pair/README.md#collecting-one-group-main) matched 1,008 rational stereo results in two simulators. The proposed packet layout preserved raw slots in a Python study. B31 stays open. The integrated hardware and running ISE job are unchanged.

## S030V

**14 December 2026 — Fixed strips, file playback and board profiles**

[Console 0.3](../../control-ui/README.md) preserves the eight-input control widths as inputs are added. Each strip has separate Gate, Comp, Limit and 48 V targets. On a phone the four keys share a row. Mouse dragging, touch scrolling and fader motion have independent tests. Chromium compared Mixer and AUX dimensions at seven screen sizes across eight input counts. The broader console checks include 22 landscape sizes.

The [loopback receiver](../../control-ui/tools/README.md) advertises two illustrative profiles. Only one accepts the Player stream. The browser test measured left and right PCM16 peaks of 2,063 and 1,031 for a synthetic stereo WAV at −18 dB. The Main graph detected the 1 kHz component. The transport stops on disconnect. Tests caught a receiver length boundary that rejected full blocks and a race between socket close and queued audio. The console still needs a real gateway, validated device controls, clock adaptation and an admitted playback return before hardware use.

## S030W

**14 December 2026 — Output tests and shared show settings**

[Console 0.4](../../control-ui/README.md) opens each new unit with eight FLEX inputs and four FLEX outputs beside a separate Main pair. The [Player](../../control-ui/README.md#play-a-track) can address stereo Main, either side or a named AUX. Loopback PCM peaks measured 2,063/0 on left, 0/1,031 on right and 1,340/1,340 for the mono test on the second unit’s FLEX 09. The simulator checked the target and discarded the audio.

The [master scene test](../../scripts/control-ui/tests/playback.py) restored saved channel and AUX labels, EQ, sends, Main settings and notes in a second client. A restarted gateway retained the scene. Reversing the unit order prevented recall. Startup discovery used an injected app provider. The two simulated boards have different EQ, USB and phantom capabilities. This trial supplies the [app and gateway interface](../../control-ui/tools/README.md), with native discovery, physical audio delivery and coordinated device recall still open.

## S030X

**14 December 2026 — Supervisor and USB controller shortlist**

[ADR-005](../decisions/ADR-005.md) compares the STM32H7S3L8 and an ESP32-C5 radio against an integrated ESP32-S31 option. The [sizing tool](../../scripts/control-ui/tools/controller_budget.py) measured the current offline files and three example scene sizes. The STM32 slave transmit specification excludes the current 192 kHz TDM8 layout. Neither option has been tested on hardware. No GPIO, controller or pinout was committed for manufacture.

The [startup test](../../fpga/audit/boot_profile.sh) exercised the same FLEX guard as the ongoing ISE run. Icarus and Verilator agreed on six pre-tick combinations for 8 inputs and 4 outputs and two late requests. The guard still resets to 6/6. A supervisor needs to write the requested profile before starting audio. No changes were made to the implementation sources.

## S030Y

**14 December 2026 — Reusing placement after a routing interruption**

The first revision T routing attempt stopped on request after 2 h 44 min. Its last update showed 12,559 connections left. PAR left a byte-for-byte copy of the placed design in the route file and returned success. We stopped the ensuing timing analysis and excluded that run. The [four-CPU retry](../../fpga/audit/README.md#restart-after-map) started from the original single-CPU placement. SHA-256 checks passed before and after the transfer for both files.

| Input | SHA-256 |
| --- | --- |
| `mapped.ncd` | `6f5a98f7b981bd1f8f2a14d63c38979d2bb21adac01abdcaa74968bee0a76262` |
| `design.pcf` | `7ac439456d0837e18d22050510fca9a20b308900df75ada202f7812f71d5be92` |

ISE confirmed multithreaded routing. The VM clock fell behind the host, making the displayed elapsed times unsuitable for comparing speed. No timing result is inferred from intermediate counts.

The [launcher](../../fpga/scripts/ise.sh) now records placement hashes and checks for complete routing before TRCE. The [exporter](../../fpga/scripts/summarize.py) previously accepted a truncated copy of a passing timing report. It now accepts the four completed reference runs and rejects all eight damaged copies. The [replay tests](../../fpga/audit/launcher_test.py) preserve the originals. All 59 Python regression tests passed and the revision T checkpoint matched 155 input digests. The running implementation uses unchanged RTL and constraints.

## S030Z

**14 December 2026 — Independent clock edges and queue order**

The [FIFO induction checks](../../fpga/reports/audit/fifo-proof.json) passed for the full eight by 384-bit queue, including independent stalls, simultaneous edges, reset and preservation of every stored bit outside the accepted write. Two one-bit control runs reached a refused ninth write and a simultaneous read and write across pointer wrap. Icarus and Verilator also agreed on all counters in the existing [40,000-clock trials](../../fpga/simulation/unit/tb_fifo.v) at both drift signs. The [clock review](../../fpga/docs/CLOCK-ARCHITECTURE.md#queue-behavior-with-independent-clocks) keeps physical skew, reset recovery and metastability open. No design change or ISE restart was required.

## S031A

**15 December 2026 — Single-CPU routing retry**

The four-CPU experiment reached the fourth PAR phase with 215,505 connections outstanding. This was the last count before the requested stop, roughly four hours after launch by the host clock. The guest reported less than one elapsed hour. After the stop signal PAR aborted with exit code 134. Its output NCD still matched the [saved MAP digest](#s030y). The launcher rejected the incomplete route and skipped TRCE. Neither interrupted run qualifies a clock rate. The two runs used different guest clock settings and stopped at different points, so these observations cannot establish a general speedup.

After a clean shutdown we restored one virtual CPU, the original KVM clock and 6 GiB of RAM. All twelve saved implementation files passed SHA-256 verification. A fresh [routing-only run](../../fpga/audit/README.md#restart-after-map) verified the copies of the NCD and PCF again before launching PAR. This preserves the [revision T placement](../../fpga/reports/audit/map-T.json), including all eight parametric bands on each input.

## S031B

**15 December 2026 — Completed routing on T**

The single-CPU retry routed every connection in 9 h 57 min 34 s. The 8 ns core constraint failed with −5.741 ns setup slack and −0.214 ns hold slack. The endpoint report confirmed 62,299 setup failures and 15 hold failures in the core group. TRCE reported 238 additional hold findings beyond the three PERIOD groups. The converter and USB serial clock groups passed their 20 ns constraints. [Timing review](../../fpga/docs/FPGA-RESOURCE-BUDGET.md#completed-route-on-revision-t).

The largest observed setup deficit starts at the LINK map lease and ends in the Ethernet send path. The audio workload still has a measured peak of 616 cycles in the six-unit test. The next implementation needs to reduce control fan-out while preserving handoffs and that deadline. The measured route covers T. Later revisions have separate simulation and generic synthesis evidence.
