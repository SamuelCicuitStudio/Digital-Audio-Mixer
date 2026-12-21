# One port for USB and Thunderbolt audio

**Design review · 21 December 2026.** Keep one front USB-C receptacle. The product target includes native Thunderbolt audio on a compatible, sufficiently powered USB-C connection without AC. This changes the hardware requirements. The live FPGA now includes an XDMA endpoint. The board still requires a qualified Thunderbolt router and power design. The control console is a preview. No host, cable, driver or native latency is qualified.

![Front panel with STATUS beside WI-FI](../../mechanical/front-view.png)

## What compiles today

The last completed Vivado run routed all **128,465 nets** with zero routing errors. **Setup failed** on 11 endpoints at 125 MHz. Worst slack is −0.130 ns and total negative slack is −0.535 ns. Worst hold slack is +0.012 ns. The remaining paths involve EQ history and coefficient writes. The earlier run had 226 failing endpoints. Registering PCIe status, separating reset sources and staging matrix publication removed the five critical CDC-10 paths and reduced the number of timing failures. Do not release a bitstream.

The updated EQ matched all 13,312 simulated section evaluations. Combined synthesis after that change used 69,654 LUTs, 69,873 registers, 205 block RAM tiles and 312 DSPs. Placement succeeded. The provisional post-placement estimate is −0.858 ns. Wait for the routed timing report before comparing this result with the previous route. The part has four GTP channels and one PCIe hard block. This build uses one of each. Vivado resolved 96 LVCMOS18 contacts and six dedicated pins. On the previous route Vivado counted 63,880 LUTs, 67,093 registers, 235 block RAM tiles and 312 DSPs. All twelve pointer-skew checks passed. Two generated PCIe clock crossings and two generated reset paths remain under review, along with asynchronous pin coverage. See [the combined implementation](../../fpga/docs/LIVE-C1.md#current-combined-build).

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

The computer-side C codec in `software/BETTY-Audio/src/pcie/betty_pcie.h` and the BETTY Audio tests define packing, sign extension, padding and frame rejection. The STM32 policy in `firmware/stm32/Policy/live_spi.c` tests the complete grant including budget and controller observations. The host reply check requires a matching ABI and rate, two consistent token reads, a start request and both queues posted. Only BAR state 3, 7 or 23 can yield a nonzero heartbeat. Never use a zero result to refresh the session. Neither file installs a driver.

Use the [stream format](../../fpga/rtl/audio_interfaces/pcie_audio.v) in both directions. Each 64-byte frame contains eight little-endian 64-bit beats. Beat 0 carries the 32-bit token in the low half and a sequence starting at zero in the high half. Beats 1–6 carry slots 1–12 in order, earlier slot low, signed 24-bit samples in bits 31–8 of each 32-bit slot. Use zero padding. Beat 7 is zero toward the mixer. Capture reports the low 32 bits of the mixer frame counter there. Assert all byte strobes and mark only the end of every 32nd frame with TLAST. Each packet occupies 2,048 bytes. Payload with framing at 96 kHz is 6.144 MB/s per direction.

Both FIFOs hold 128 frames. Queue at least 32 valid playback frames before commit. A capture-only application still sends timed zeroes. Playback-only clients drain capture. The first 16 capture frames are muted to exclude earlier converter data. On loss stop submissions, drain or reset XDMA, discard incomplete periods and clear both OS queues before accepting a fresh session. A stalled beat remains stable until acknowledged or endpoint reset. The FPGA gates its audio queues. Only the OS driver can tear down DMA mappings. Hardware validation must check stop ordering and in-flight transfers.

Current handover uses an explicit stop followed by a frame-aligned start. Seamless fades, automatic OS device switching, full controller telemetry and physical drivers remain open. Keep returns muted through the transition until the control layer implements and verifies the gain ramp.

## What the musician connects

| Use | Audio | Control and power |
| --- | --- | --- |
| Computer using USB, including a Thunderbolt socket in USB mode | Local UAC2 over USB 2.0 HS and STM32 SAI | USB management when enumerated, Wi-Fi or NETWORK. Apply the [USB power rules](USB-POWER.md). |
| Computer with native Thunderbolt, authorised PCIe tunnel and ready driver | Direct PCIe audio to the FPGA. Start with the same local 12 capture and 12 playback slots at 48 or 96 kHz. | Keep USB 2.0 management where the controller and host support both. Otherwise use Wi-Fi or NETWORK. Qualify AC and USB-powered operation independently. |
| Computer on NETWORK | BETTY Virtual Soundcard over Ethernet for one mixer or the linked system | Front Ethernet also carries control. Each linked unit requires its own AC. LINK A/B stays dedicated to the rack. |
| Charger with no computer | Standalone mixer or Ethernet audio on adequate PD | Control by tablet, phone or computer over Wi-Fi or NETWORK. No PCIe peer exists. |
| Phone charging, thumb drive or USB peripheral | Separate AC-powered roles | Stop computer streams before changing port roles. Never source VBUS while using it as operating power. |

**First scope recommendation.** Keep native PCIe local, like USB. NETWORK remains available for rack recording. A single selected local transport owns both directions of the local computer stream. Ethernet can coexist on the serving unit under REQ-USB-004. Keep its return bank distinct and choose one return per destination by default. If multibox PCIe is needed, review LINK capacity, clock ownership and the driver channel map separately.

## One connector and three data paths

**Proposed host paths** · Both audio paths on USB-C share one local selection. Ethernet has its own sample banks.

```mermaid
flowchart TB
    PORT["Front USB-C"] <--> STM["USB 2.0 · STM32<br/>Control and UAC2"]
    PORT <--> T["Thunderbolt router<br/>High-speed pairs"]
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

- **USB 2.0**. Preserve the existing logical path to U2. C1 routes D+ and D− via W08 and J108, CC to U5, and VBUS with return via W13. EIO303 also identifies router Port A USB 2.0 D− and D+ at E19 and E20. They are deliberately absent from the partial symbol. Confirm whether upstream use permits bypassing them or requires a hub or switch for U2. Never parallel two USB devices on D+ and D−. Check simultaneous control, both plug orientations, cable types, USB fallback, host mode and recovery. [USB-IF signal overview](https://www.usb.org/sites/default/files/D1T1-2%20-%20USB%20Type-C%20System%20Overview.pdf#page=7)
- **Thunderbolt**. Use [Intel JHL8440](https://www.intel.com/content/www/us/en/products/sku/189982/intel-jhl8440-thunderbolt-4-controller/specifications.html) as the study part. Intel specifies a 10.7 mm square package and an independent PCIe ×1 interface. Confirm Gen2 training, upstream-only use, Port A wiring, power, grounding, NVM, clocks, reset, configuration and qualification with the supplier. [EIO303 sheet 5, U17D](https://e2e.ti.com/cfs-file/__key/communityserver-discussions-components-files/138/TPS65988DK.pdf#page=1) identifies 16 signal balls used here. The USB schematic deliberately omits power and other unverified balls. USB U1 is excluded from the order and PCB. The board marks its envelope. Never route against a partial symbol.
- **Power and signalling**. [TI lists no Alternate Mode for TPS25751](https://www.ti.com/product/TPS25751). That field alone cannot qualify USB4 entry or a specific router combination. Keep C1 U5 and its U85 boot requirements scoped to C1. Select the new port policy, dead-battery path, safe isolation, SBU routing, ESD and clocks together with the reference design. Requalify the [current USB 3.2 Gen 2 receptacle](https://www.amphenol-cs.com/product/12401610e42a.html) or replace it.
- **Placement**. The one USB/LEVEL project grows to 28.85 × 32 mm. J1 and the controls retain their panel positions. No SuperSpeed line leaves this board. [Hirose FH41-30S-0.5SH(05)](https://www.hirose.com/en/product/p/CL0580-2218-5-05) provides a shielded tail for the PCIe lane, common clock and USB control signals. Confirm the actual cable stack, insertion allowance, differential impedance, crosstalk and eye margin at 5 GT/s. J1 still needs explicit approval for USB4, orientation, current, protection and launch geometry.

### Interface drawing and holds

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

**Front port review.** [Griffin Creek sheets 5–10](https://www.infineon.com/assets/row/public/documents/30/60/infineon-griffin-creek-schematics-pcbdesigndata-en.pdf#page=5) corroborate the sixteen candidate ball positions on B0. [Intel retired B0](https://cdrdv2-public.intel.com/804501/PCN118263-00.pdf). The [reference dock is self-powered](https://www.infineon.com/assets/row/public/documents/24/48/infineon-ez-pd-tm-pmg1-s3-griffin-creek-dock-release-notes-referencedesign-en.pdf#page=3). Ten contact pairs on the [USB schematic](../../hardware/studio/USB/handoff/BETTY-USB.pdf) intentionally stop at open markers. Four differential pairs need coupling and protection. SBU1 and SBU2 need managed orientation switching. The [contact table and release tests](../../hardware/USB-REVIEW.md) separate these requirements from the six wired PCIe and clock pins. USB-powered native audio remains a requirement.

**Release blockers.** USB U1 lacks a qualified land pattern, regulator tree, supply feed, startup, ESD network, PD partner and management link. No spare return can become a power or data contact without a new cable check. Get the controller design and assign the missing nets before layout. [TI TPS65987DDK](https://www.ti.com/product/TPS65987DDK) references Intel design 631605 and is marked unsuitable for new designs. Do not equate it with the installed TPS25751 or approve it by analogy. MAIN U95 is held for clock termination, spread, jitter, reference layout and exposed pad checks. Verify U94 heat and sequencing, GTP filtering and the [AMD calibration rule](https://docs.amd.com/v/u/en-US/ug482_7Series_GTP_Transceivers) for F8 via R601. See `third_party/host_transport` for the study sources and their scope.

## USB power without AC

A suitable cable, data connection and **source capability toward BETTY** all have to coincide. Intel gives [15 W minimum accessory power on Thunderbolt 4 PC ports](https://www.intel.com/content/www/us/en/architecture-and-technology/thunderbolt/overview.html). A dock advertised for laptop charging may deliver that rating only toward the laptop. Verify the exact downstream port. For example, the [Satechi Thunderbolt 4 Slim Hub](https://satechi.com/products/thunderbolt-4-slim-hub) advertises 60 W upstream and only 15 W per downstream Thunderbolt port. It cannot provide the C1 full-load target to BETTY. A high-power charger alone cannot make a native audio connection.

| Input case | Decision before qualification |
| --- | --- |
| AC, local mixer | Budget the router, GTP, clocks, logic, LED and losses against the derated supply. Keep export disabled during the native session. |
| USB 20 V / 3 A | First native target if the full measured configuration fits. Keep the C1 standalone feature target, including phantom and powered AUX. Otherwise isolate the added loads and offer USB audio or NETWORK if qualified. |
| Higher USB contract | Design the new sink path for evaluation up to 20 V / 5 A. Request only a validated profile offered by the source. Require a suitable electronically marked 5 A cable above 3 A with qualified Thunderbolt data capability. |
| USB 15 V / 3 A | C1 limited operation after explicit confirmation. Four P48 and powered AUX positions combined. Leave native disabled. |
| Other, lost or unverified power | Hold high loads. Stop DMA, mute affected paths, withdraw permission and show the reason where supervision remains powered. A battery-free mixer may restart. |

The [C1 estimate](USB-POWER.md#load-estimate) is 50.19 W including 20% margin at the highest load. At nominal 60 W this leaves 9.81 W **including** margin or about 8.17 W extra input before applying that same margin. At 45 W limited the 43.53 W estimate leaves only 1.47 W including margin. Add LED demand even during USB fallback. As a screening example 5 V × 60 mA is 0.30 W before conversion. Replace this allowance with the selected part's worst case.

A sweep in `hardware/native-power-sweep.csv` tests extra input power without assigning an invented consumption to the controller. At 20 V / 3 A the ceiling before reserve is 8.172 W. An extra 8 W yields 59.794 W with reserve. At 10 W the target rises to 62.194 W, or 3.110 A. At 15 V / 3 A only 1.225 W remains before reserve with the restricted mixer. All native grants remain held.

Calculate the new requirement at the receptacle as 1.20 × (C1 high input + added worst-case input including power conversion and any change to the previous path). Divide by minimum delivered voltage under load. Check startup separately. A nominal 10 W extra input would move the 50.19 W estimate to 62.19 W before cable derating. This is a sensitivity example. **The required contract is still unknown.** [USB-IF power delivery](https://usb.org/usb-charger-pd) describes the 20 V, 5 A envelope.

Do not grant higher current in C1 firmware. Review every contact, conductor, protection limit, inrush, discharge, reverse-current block, copper path and thermal margin. Test the worst P48, AUX and mixed loads, loss of AC and PD renegotiation while streaming. Preserve the mixer on supported USB power if the extra path can be independently disabled. Verify the router can be isolated without losing cable detection, USB 2.0 or the sink contract. A native-only failure must never silently remove a musician's phantom or headphone feed.

## Who selects the stream

Three independent, fresh reports plus the normal power and safety permissions are required. Reset the session number on every attach, role change, link reset, driver restart or invalidation. Only accept reports from the current session.

| Report | Producer | Proof the STM32 needs |
| --- | --- | --- |
| Tunnel negotiated | Port controller and router | Current authorised PCIe tunnel to this device, distinct from PD success, cable capability or USB enumeration. Verify the accessible event or register on real silicon. |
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

![Proposed location for the certified port symbol](../../mechanical/labels/port-marking.svg)

The [panel drawing](../../mechanical/labels/README.md) reserves a 3 × 4 mm area beside USB-C. The prototype leaves this area and the space above the socket blank. Apply the official port artwork only once [Intel certification](https://www.intel.com/content/www/us/en/support/articles/000098893/software.html) and marking requirements have been verified. The symbol identifies a certified interface. It cannot guarantee a particular power contract.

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

1. Obtain the controller reference and confirm USB-powered accessory operation with an actual source, router and cable. If no suitable source exists, report that limitation before releasing the design. A second power inlet is outside the one-port requirement.
2. Prove FPGA endpoint, DMA loopback, stream selection and failure handling in isolation. Record resources, timing, thermal load and latency beside the current baseline.
3. Prove STM32 supervision, driver readiness and uninterrupted management on representative hosts. Validate a working control fallback when parallel USB enumeration fails.
4. Update the schematic, PCB, native power model, enclosure and manufacturing data together after the electrical and placement reviews. Release only after [verification](../validation/TEST-PLAN.md#native-audio-and-status).
