# Computer audio through two USB-C ports

**Approved architecture · 22 December 2026.** Use a dedicated AC-powered Thunderbolt device port and a separate STM32 USB 2.0 High-Speed port with bidirectional power capability. The FPGA includes an XDMA endpoint. The [front panel](../../mechanical/board-fit.html#access) places PCIe / AC on the left and USB / PD on the right. The C1 schematic still needs the second receptacle, the bridge and the CORE interface. No host, cable, driver or native latency is qualified.

![Front panel with STATUS beside WI-FI](../../mechanical/front-view.png)

## What compiles today

**Current FPGA change** · The playback receiver now checks all 96 reserved bits in each frame. Simulation rejected each possible single-bit padding error at 48 and 96 kHz, checked four additional framing errors and recovered with a new session. The host fixture and grant trace still match Windows. The implementation below includes this check and the same 102 package contacts.

The revised EQ and Gen 2 ×1 PCIe endpoint passed the **125 MHz combined implementation** in Vivado 2025.2. All 131,803 routable nets connected with zero route errors. Worst setup slack was +0.021 ns and worst hold was +0.033 ns. All twelve pointer-skew checks passed. The [implementation record](../../fpga/reports/audit/host-c1.json) ties the result to the source, MAIN netlist, synthesis checkpoint and final reports.

The updated EQ matched all 13,312 simulated section evaluations. After routing the design used 66,469 LUTs, 70,512 registers, 205 block RAM tiles, 312 DSPs, one of four GTP channels and the PCIe hard block. The 96 LVCMOS18 contacts and six dedicated pins match MAIN. Two critical clock crossings and two asynchronous reset warnings in generated PCIe logic remain under review. The [timing coverage notes](../../fpga/docs/LIVE-C1.md#current-combined-build) explain why physical release remains on hold.

Vivado 2025.2 synthesized the [Gen 2 ×1 XDMA endpoint](../../fpga/projects/vivado/endpoint.tcl) on xc7a200tfbg484-2. The [live mixer build](../../fpga/projects/vivado/c1_live.tcl) includes that endpoint, the PD limiter, one bidirectional stream pair, an AXI-Lite control window and the existing SAI, DSP and network logic. The Ethernet and LINK **physical** adapters are still held in reset. This build has no rack PCIe aggregation. Time and resource figures for the earlier 95-pin mixer cannot qualify this design.

The [stream and supervisor simulation](../../fpga/scripts/pcie.sh) uses Vivado's generated port stub. It exercises 48 and 96 kHz, a 32-frame period, buffer stalls, stale tokens, watchdog loss, PCI command revocation and re-entry to SAI. The separate 25 existing simulation manifests compiled. A passing simulation says nothing about real link training, driver performance or hardware readiness.

## Driver and supervisor contract

Use one 125 MHz AXI user clock and the separate 125 MHz mixer clock. The interface follows [AMD PG195](https://docs.amd.com/r/en-US/pg195-pcie-dma/Configuration-Management-Interface-Ports). The FPGA polls PCI Command dword 1 for memory decoding and bus mastering, checks link and reset, and watches clock progress. It cannot tell which upstream protocol enabled PCIe. The STM32 must verify the router's live tunnel report, adequate power and operator permission on **every** grant. Do not set these from cable detection or driver claims.

| Supervisor SPI | Word or bit | Meaning |
| --- | --- | --- |
| 0x0C00 | Existing computer power lease | A full computer grant is required. Inhibit native operation in limited, export and storage modes. This register alone cannot select PCIe. |
| 0x0F00 | 1 | Keep the mixer running. Stop SAI after an approved transition and wait until bit 5 reads zero. |
| 0x0F04 write | 0xB7010000 OR session | Offer a new nonzero 16-bit session or refresh the same one. Renew in under 10 ms. Never reuse a session after failure. |
| 0x0F04 write | 0xB7030000 OR session | Request commit after verification of readiness and prefill. Repeat while running. Read back active before reporting a switch. |
| 0x0F04 write | 0 | Stop. Wait for the previous acknowledgement and driver to clear. A new SAI start is explicit. |
| 0x0F04 read | 31–16, 7–0 | Session, then fault, active, commit accepted, prefilled, driver alive, offer seen, offer sent, PCIe healthy. Bits 15–8 are reserved. |

Read the following offsets from the XDMA user AXI-Lite aperture. Discover the aperture using the controller configuration. Do not hardcode a production PCI ID or BAR number. All accesses are aligned 32-bit transfers.

| Offset | Operation | Description |
| --- | --- | --- |
| 0x00 | Read | ABI identity 0x42545901 |
| 0x04 | Read | Zero while idle. Otherwise 0xB1000000 OR (96 kHz flag shifted left 16) OR session. |
| 0x08 | Read | Bits 5 to 0 report draining, active, malformed or expired session, driver alive, offer and operational link. |
| 0x0C, 0x10 | Read | Playback frames queued and capture frames staged in this session. Neither counter proves host consumption. |
| 0x14 | Write | Full-word echo of the exact token after mapping buffers and posting both queues. Renew in under 20 ms. A bad token invalidates the stream. |

The local SPI controller checks CRC and accepts one transaction per select. The power guard hands the mixer a registered command on the following 125 MHz cycle. Leave select high for at least 16 cycles. Read back both 0x0F00 and 0x0F04 on the subsequent transfers. A valid reply cannot establish router authorisation.

The computer-side C codec in `software/BETTY-Audio/src/pcie/betty_pcie.h` and the BETTY Audio tests define packing, sign extension, padding and frame rejection. The STM32 policy in `firmware/stm32/Policy/live_spi.c` checks local AC on every grant and renewal along with the budget and controller observations. BETTY Audio independently requires the supervisor’s local AC report. A qualified USB supply alone cannot maintain a heartbeat. The host reply check requires a matching ABI and rate, two consistent token reads, a start request and both queues posted. Only BAR state 3, 7 or 23 can yield a nonzero heartbeat. Never use a zero result to refresh the session. Neither file installs a driver.

Use the [stream format](../../fpga/rtl/audio_interfaces/pcie_audio.v) in both directions. Each 64-byte frame contains eight little-endian 64-bit beats. Beat 0 carries the 32-bit token in the low half and a sequence starting at zero in the high half. Beats 1–6 carry slots 1–12 in order, earlier slot low, signed 24-bit samples in bits 31–8 of each 32-bit slot. Keep both low bytes zero on every PCM beat. The FPGA rejects a nonzero padding bit, stops accepting data for that session and revokes the mixer grant. The token, sequence and capture timestamp retain all 32 bits. Beat 7 is zero toward the mixer. Capture reports the low 32 bits of the mixer frame counter there. Assert all byte strobes and mark only the end of every 32nd frame with TLAST. Each packet occupies 2,048 bytes. Payload with framing at 96 kHz is 6.144 MB/s per direction.

Both FIFOs hold 128 frames. Queue at least 32 valid playback frames before commit. A capture-only application still sends timed zeroes. Playback-only clients drain capture. The first 16 capture frames are muted to exclude earlier converter data. On loss stop submissions, drain or reset XDMA, discard incomplete periods and clear both OS queues before accepting a fresh session. A stalled beat remains stable until acknowledged or endpoint reset. The FPGA gates its audio queues. Only the OS driver can tear down DMA mappings. Hardware validation must check stop ordering and in-flight transfers.

Current handover uses an explicit stop followed by a frame-aligned start. Seamless fades, automatic OS device switching, full controller telemetry and physical drivers remain open. Keep returns muted through the transition until the control layer implements and verifies the gain ramp.

## What the musician connects

| Use | Audio | Control and power |
| --- | --- | --- |
| Computer using USB, including a Thunderbolt socket in USB mode | Local UAC2 over USB 2.0 HS and STM32 SAI | USB management when enumerated, Wi-Fi or NETWORK. Apply the [USB power rules](USB-POWER.md). |
| Computer on the dedicated Thunderbolt port | PCIe audio to the FPGA after tunnel, endpoint and driver checks. Start with 12 capture and 12 playback slots at 48 or 96 kHz. | Local AC required. For control use NETWORK, Wi-Fi or a separate USB management connection. |
| Computer on NETWORK | BETTY Virtual Soundcard over Ethernet for one mixer or the linked system | Front Ethernet also carries control. Each linked unit requires its own AC. LINK A/B stays dedicated to the rack. |
| Charger with no computer | Standalone mixer or Ethernet audio on adequate PD | Control by tablet, phone or computer over Wi-Fi or NETWORK. No PCIe peer exists. |
| Phone, drive or peripheral on USB / PD | Supported USB class or charge only, one device at a time | AC required for export. No simultaneous export and native streaming until the AC budget is qualified. |

**First scope recommendation.** Keep native PCIe local, like USB. NETWORK remains available for rack recording. A single selected local transport owns both directions of the local computer stream. Ethernet can coexist on the serving unit under REQ-USB-004. Keep its return bank distinct and choose one return per destination by default. If multibox PCIe is needed, review LINK capacity, clock ownership and the driver channel map separately.

## Two connectors and three data paths

**Proposed host paths** · The two local audio inputs share one selector for capture and playback. Ethernet has its own sample banks.

```mermaid
flowchart TB
    PORT["USB / PD"] <--> STM["USB 2.0 · STM32<br/>Control and UAC2"]
    TB["Thunderbolt · AC only"] <--> T["ASM2464PDX candidate<br/>USB4 and Thunderbolt"]
    STM <--> SAI["SAI slots"]
    T <--> EP["PCIe DMA<br/>FPGA buffers"]
    SAI <--> SEL["Local selector<br/>One active path"]
    EP <--> SEL
```

### Local and network audio

**Local and rack paths** · Network buffers remain separate when the local selector switches between SAI and PCIe. The STM32 will drive the STATUS light through W14.

```mermaid
flowchart TB
    NET["Front NETWORK"] <--> MAC["Ethernet PHY and MAC"]
    MAC <--> BANK["Network buffers"]
    LOCAL["SAI or PCIe"] <--> SEL["Local selector"]
    SEL <--> MIX["FPGA mixer<br/>Audio clock"]
    BANK <--> MIX
```

U2 supervises audio selection over a board-local control link. It never has to copy PCIe samples. The FPGA owns the sample counter. Ethernet has independent buffering and routing. Wi-Fi carries control only. Preserve maintenance access when the FPGA is unavailable.

- **USB / PD** · Keep D+ and D− via W08 and J108 to U2, CC to U5, and VBUS with return via W13. The STM32 owns this pair exclusively. Check both orientations, USB host and device operation, recovery and isolation from the second port.
- **Thunderbolt** · Select the [ASMedia ASM2464PDX](https://www.asmedia.com.tw/product/bDFzXa0ip1YI7Wj1/C64ZX59yu4sY1GW5.html) for the next schematic review. Its PCIe tunnelling mode supports general peripherals. Check a single Gen2 ×1 endpoint, self-powered peripheral mode, CC and VBUS handling and the 100 MHz clock path in the [controller review](../../hardware/USB-REVIEW.md). C1 still contains the unpopulated Intel study.
- **Power and signalling** · U5 and U85 remain on the STM32 port. Use independent CC handling, VBUS detection and protection for the native connector. Confirm whether the bridge can handle mode entry in this self-powered topology. Never join the two VBUS nets. Loss of local AC must revoke the native session and disable the bridge even if the USB-powered mixer can restart.
- **Placement** · The [plug study](../../mechanical/board-fit.html#access) places both sockets on a 38 × 26 mm shelf at 21.5 mm pitch. LEVEL and its W04 lead move to HP. Check both anchors, the bridge launch and the underside W08 tail before freezing footprints. Qualify the entire PCIe, reset and reference clock channel through MAIN to CORE. The C1 electrical export still shows one socket.

### Interface drawing and holds

The table records the existing Intel study. For the next design use the [ASM2464PDX comparison](../../hardware/source/ASM2464PDX-review.csv). The reference clock reverses direction and the MAIN clock circuit needs new wiring.

| W08, USB J2 to MAIN J108 | Function | Physical destination |
| --- | --- | --- |
| 2, 3 | D−, D+ | U2 B9, A9. Keep USB management physically independent of the PCIe stream. |
| 5, 6 | CC1, CC2 | U5. Only one qualified PD controller may own the port. |
| 8 | Chassis | J1 shell. Review shield bond separately. |
| 10, 11 | Host-bound data +, − | FPGA D7, C7 through C759, C760 to router H23, H22. |
| 13, 14 | Mixer-bound data +, − | Router K23, K22 through front C1, C2 to FPGA D9, C9. |
| 16, 17 | 100 MHz +, − | MAIN U95 output 2 to router F22, F23. Output 1 reaches FPGA F6, E6 through C768, C769. |
| 19 | Reset request | Both ends pulled low. U93 drives FPGA A13 at 1.8 V. No reset release source is approved. |
| 1, 4, 7, 9, 12, 15, 18, 20–30, shield | Ground | Returns only. W13 remains the only VBUS harness. |

**Front port review.** [Griffin Creek sheets 5–10](https://www.infineon.com/assets/row/public/documents/30/60/infineon-griffin-creek-schematics-pcbdesigndata-en.pdf#page=5) corroborate the sixteen candidate ball positions on B0. [Intel retired B0](https://cdrdv2-public.intel.com/804501/PCN118263-00.pdf). The [reference dock is self-powered](https://www.infineon.com/assets/row/public/documents/24/48/infineon-ez-pd-tm-pmg1-s3-griffin-creek-dock-release-notes-referencedesign-en.pdf#page=3). Ten contact pairs on the [USB schematic](../../hardware/studio/USB/handoff/BETTY-USB.pdf) intentionally stop at open markers. Four differential pairs need coupling and protection. SBU1 and SBU2 need managed orientation switching. The [contact table and release tests](../../hardware/USB-REVIEW.md) separate these requirements from the six wired PCIe and clock pins. For a PC without local AC use the separate USB / PD port with a suitable source.

**Release blockers.** USB U1 lacks a qualified land pattern, regulator tree, supply feed, startup, ESD network, dedicated port policy and management link. No spare return can become a power or data contact without a new cable check. Get the controller design and assign the missing nets before layout. [TI TPS65987DDK](https://www.ti.com/product/TPS65987DDK) references Intel design 631605 and is marked unsuitable for new designs. Do not equate it with the installed TPS25751 or approve it by analogy. MAIN U95 is held for clock termination, spread, jitter, reference layout and exposed pad checks. Verify U94 heat and sequencing, GTP filtering and the [AMD calibration rule](https://docs.amd.com/v/u/en-US/ug482_7Series_GTP_Transceivers) for F8 via R601. See `third_party/host_transport` for the study sources and their scope.

## USB power without AC

A suitable charger or computer on the STM32 port can power a local mixer after qualification. A charger provides no audio connection. A computer must supply the required PD profile and support data. With no AC, leave the entire Thunderbolt path off even if both cables are present.

**C1 electrical limit** · [MAIN sheet 53](../../hardware/studio/MAIN/handoff/BETTY-MAIN.pdf#page=53) leaves D14 and U86 out of assembly. Neither USB power input to the mixer nor accessory charging is operational. R596 sets a nominal 2.77 A overload limit at U91, equivalent to about 55.5 W at 20 V before losses. A higher negotiated current on its own cannot remove that limit. See the [power review](../../hardware/MAIN-POWER-REVIEW.md) for the admission criteria.

| Source | Mixer and USB / PD | Dedicated Thunderbolt |
| --- | --- | --- |
| Local AC | Self-powered USB device, or one supported host or charging role after power approval | Computer-facing peripheral only. Validate bridge power, tunnel, endpoint and driver. |
| Fixed 20 V / 3 A | Target full local USB audio and mixer functions including phantom and AUX. LINK off. | Off |
| Fixed 15 V / 3 A | Confirm limited operation with four powered FLEX positions shared by P48 and AUX. | Off |
| Other or uncertain USB contract | Keep the mixer load disconnected. | Off |

**AC budget** · Measure the complete mixer, STATUS, controller rails and losses together before enabling PCIe audio. Maintain an independent reserve for accessory output. The [USB budget](USB-POWER.md#load-estimate) covers mixer operation only. Charging a phone or hosting a drive alongside Thunderbolt is a separate test and stays disabled pending power and firmware qualification.

**Two cables** · A second computer may attach without taking ownership. Require an explicit stop and start before changing streams. Disconnecting Thunderbolt cannot create a USB stream. A computer must already be connected and enumerated on USB / PD. Wi-Fi and NETWORK remain available while the mixer has power.

## Who selects the stream

Three independent, fresh reports plus the normal power and safety permissions are required. Reset the session number on every attach, role change, link reset, driver restart or invalidation. Only accept reports from the current session.

| Report | Producer | Proof the STM32 needs |
| --- | --- | --- |
| Tunnel negotiated | Dedicated port controller and router | Current authorised PCIe tunnel to this device, distinct from PD success, cable capability or USB enumeration. Verify the accessible event or register on real silicon. |
| PCIe operational | FPGA | Link trained, endpoint out of reset, enumeration and bus mastering valid, no fatal error. Synchronise status into the local management domain. |
| Driver ready | Host driver via endpoint mailbox to FPGA | Matching session, ABI, channels and rate. Mapped rings, buffers primed, explicit start request and live heartbeat. Read back via the local link even when USB control is absent. |

1. **Prepare**. Default to no local owner. Select SAI only for a ready, admitted USB stream. A newly plugged cable or loaded driver cannot take over a live show. Require a stopped stream or explicit operator handover. Allow the driver to prepare without sending live samples.
2. **Commit**. U2 checks all reports and permissions, requests a numbered switch and waits for FPGA acknowledgement. Ramp down the local return, stop the old stream, invalidate stale buffers, switch capture and playback together on a sample boundary and ramp up after valid prefill. Suppress duplicate UAC2 audio while retaining the management function where possible. Verify the composite descriptors and OS behaviour before choosing the exact USB mechanism.
3. **Revoke**. Hardware must block invalid DMA immediately on reset, bus-master loss or link failure. On watchdog expiry, bad session or power fault, invalidate the stream, silence its return and report the cause. Keep independent local mixing and NETWORK running when powered. Discard stale capture data. No automatic switch to another live feed. Re-arm USB only after the host has a valid stream and the operator accepts recovery. If USB management alone disappears, keep valid PCIe audio running.

### FPGA and clock work

[AMD PG054](https://docs.amd.com/r/en-US/pg054-7series-pcie/Artix-7-Devices) maps the XC7A200T FBG484 PCIe block to X0Y0 and lane 0 to GTPE2_CHANNEL_X0Y7. Vivado 2025.2 package queries on xc7a200tfbg484-2 confirmed the following candidates. The generated XDMA core also constrains lane 0 to X0Y7.

| Bank 216 candidate | P / N balls | C1 source |
| --- | --- | --- |
| FPGA TX lane 0, MGTPTX3 | D7 / C7 | AC coupling on MAIN to J108 contacts 10 / 11 and the proposed router RX pair. |
| FPGA RX lane 0, MGTPRX3 | D9 / C9 | J108 contacts 13 / 14 from the front board TX coupling capacitors. |
| MGTREFCLK0 | F6 / E6 | U95 output 1 via C768 / C769. Output 2 runs to the router via J108 contacts 16 / 17. Hold both pending clock review. Keep F10 / E10 spare. |
| PERST# | A13 in bank 16 | U93 drives 1.8 V. W08 contact 19 is pulled low until a qualified reset source is designed. |

The [MAIN design](../../hardware/README.md) proposes R602 from 1V0 to MGTAVCC, U94 for MGTAVTT and R601 from F8 to MGTAVTT. These connections are under review. Check rail sequencing, filtering, thermal load, bias, decoupling, return paths, reference clock jitter, reset and endpoint readiness at FPGA boot. Validate the common clock plan against the router design before fitting U95. Compare the combined run with the [mixer baseline](../../fpga/docs/LIVE-C1.md).

Start with Gen 2 ×1. Twelve 32-bit slots × 96,000 frames/s need 4.608 MB/s in each direction before overhead. Even at that rate a 32-frame period lasts only 333 µs. Measure deadlines, capture-to-playback round trip, jitter and dropouts against USB on the same computer. The link rate alone cannot establish an improvement.

Keep PCIe user clock, control, audio and network domains separate. Use bounded dual-clock FIFOs, sample timestamps, reset synchronisers, coherent request/acknowledge transfers and read-only underrun counters. Keep the mixer clock authoritative. Size queues from measured host stalls and report occupancy to the driver. Never stall the sample engine on a late host. Test reset during transfer, counter wrap, clock loss and independent capture or playback shutdown.

### Computer driver plan

Use the [Windows software feature freeze](WINDOWS-AUDIO.md) for the supported use cases, proposed interfaces and limits.

- Define a versioned BAR map for identity, session, format, sample position, ring lengths, producer and consumer indices, interrupt masks, heartbeat and errors. Bound every transfer to OS-mapped buffers. Test cancellation, surprise removal, suspend and IOMMU protection. Release mappings only after stopping DMA. Keep management and firmware update authority separate.
- First prove enumeration, interrupts, bidirectional loopback and removal on a development endpoint. A [Linux ALSA test driver](https://docs.kernel.org/sound/kernel-api/writing-an-alsa-driver.html) can exercise period deadlines. This is a bring-up option.
- For Windows evaluate [ACX](https://learn.microsoft.com/windows-hardware/drivers/audio/acx-audio-class-extensions-overview) and WASAPI, then a professional ASIO path. Test [DMA remapping](https://learn.microsoft.com/en-us/windows-hardware/drivers/pci/enabling-dma-remapping-for-device-drivers), signing, hot-plug and DAW recovery.
- For macOS confirm entitlement and distribution eligibility for [PCIDriverKit](https://developer.apple.com/documentation/PCIDriverKit) and [AudioDriverKit](https://developer.apple.com/documentation/audiodriverkit) before committing to a shipping driver. Validate Core Audio channel mapping, system extension approval, sleep and reconnect.
- Retain class USB audio for fallback and the separate network soundcard. Identify the same physical serial consistently across paths. Show active ownership, negotiation failures and a recovery action in the app.

## Front port marking

![Two front USB-C ports with their printed legends and operating limits](../../mechanical/labels/port-marking.svg)

Use legible words on both ports even when printed in one colour. The [panel drawing](../../mechanical/labels/README.md) places **PCIe / AC** above the left socket and **USB / PD** above the right. Keep the [Thunderbolt symbol](https://www.intel.com/content/www/us/en/support/articles/000098893/software.html) off the prototype until certification and marking requirements are met.

## Front STATUS lamp

Choose **Front** in the [3D viewer](../../mechanical/board-fit.html) to compare static colour samples. The [mechanical study](../../mechanical/BOARD-FIT.md#status-and-w14) places one diffused 5 mm addressable RGB package beside the antenna. W14 carries 5 V, data and return directly from MAIN. There is no LED PCB. MAIN U2 PA8 at F12 drives U92 through a line with a pull-down. U92 translates to 5 V and feeds R599. J114 contacts 1, 2 and 3 carry 5 V, data and ground. Keep the GPIO low until timer/DMA, pulse widths, load and reset have been verified for the chosen LED. Place a bypass at the LED leads, insulate the unused output and secure the tail. Measure reset behaviour, RF coupling, audible interference and maximum current. A latched pixel can keep a stale colour if firmware stops. It cannot indicate electrical safety or prove phantom is off.

Proposed priority runs from top to bottom. Show the exact text in the tablet, browser and wired control views. Dim steady colours for stage use. Use a timed identification pulse only below faults, update and power warnings.

| Indication | Meaning |
| --- | --- |
| Red repeated double flash | Fault or unexpected loss of the active stream. Read the reason before re-arming. |
| Violet slow pulse | Update in progress. Keep power connected. |
| Amber pulse | Power insufficient, restricted mode or session waiting. |
| White short identifying pulses | Find this unit in a rack. End automatically. |
| Blue steady | USB audio selected. |
| Cyan steady | Native PCIe audio selected and acknowledged. |
| Green steady | Ethernet audio active without a local computer stream. |
| Soft white steady | Local mixer ready. |

When both local and Ethernet audio are running, show the local owner on STATUS and list both in the app. A dark lamp is inconclusive. The CAD colour is illustrative. W14 uses JST B3B-ZR on MAIN. The pixel order code and active timer output remain open. The console previews the states. The [shared indicator values](../../firmware/stm32/Policy/front_status.h) are display information only. The radio discards a torn read or stalled sequence and has no right to select PCIe. A supervisor snapshot or a cyan preview does not prove audio is flowing.

## Decision gates

1. Confirm self-powered peripheral mode, cable entry and safe disconnect for the dedicated bridge. Verify independent startup from PD on the STM32 socket with the bridge disabled.
2. Prove FPGA endpoint, DMA loopback, stream selection and failure handling in isolation. Record resources, timing, thermal load and latency beside the current baseline.
3. Prove STM32 supervision, driver readiness and uninterrupted control in both cable orders. Test removal of AC with a separate USB power source attached.
4. Update the schematic, PCB, native power model, enclosure and manufacturing data together after the electrical and placement reviews. Release only after [verification](../validation/TEST-PLAN.md#native-audio-and-status).
