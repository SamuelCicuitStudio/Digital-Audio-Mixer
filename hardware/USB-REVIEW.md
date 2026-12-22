# BETTY · USB-C and Thunderbolt hardware

## Controller for the next design

The [comparison of two Openchips models and the KiCad experiment](ASMEDIA-COMPARISON.md) covers the seven candidate W08 connections, USB ownership, configuration and the limits of the 5 V reference.

**Select the ASMedia ASM2464PDX for engineering review.** The next design has two physical USB-C ports. USB / PD belongs to the STM32. The dedicated AC-powered Thunderbolt port presents a PCIe peripheral to a computer. The existing C1 drawings below still show one opening. The [manufacturer specification](https://www.asmedia.com.tw/product/bDFzXa0ip1YI7Wj1/C64ZX59yu4sY1GW5.html) covers general PCIe peripherals over a tunnel, configurable ×1 lanes, Thunderbolt 3 interoperability, a 100 MHz differential output and an external PD controller over I²C. The 10 × 10 mm package needs its own footprint. The [device comparison](https://www.asmedia.com.tw/products-list/d8cyq6FXzaUH8XJa/C64ZX59yu4sY1GW5.html) distinguishes the PDX from the storage-oriented PD part.

**Why USB-C** · [TI TIDU360](https://www.ti.com/lit/ug/tidu360/tidu360.pdf#page=11) shows a [Thunderbolt 2 peripheral](https://www.ti.com/tool/TIDA-00268) from 2014. That connector has the Mini DisplayPort shape. Thunderbolt 3, 4 and 5 use the USB-C shape. [Universal Audio's Apollo card guide](https://help.uaudio.com/hc/en-us/articles/360061415251-Apollo-Thunderbolt-Option-Card-Info) shows both generations. A computer and cable that support PCIe tunnelling are required for native audio. Ordinary USB hosts use the STM32 path when firmware and power allow it.

| Path for the next schematic | Connection or design change |
| --- | --- |
| USB-C high-speed pairs and sidebands | Keep the bridge, protection, orientation handling and 25 MHz crystal on USB. Confirm the reference design before assigning the connector lanes. Keep these pairs off W08. |
| D− and D+ | W08.2 and W08.3 connect the STM32 receptacle to U2 B9 and A9. Resolve the bridge’s own D− and D+ on the native port separately. Never parallel the two pairs. |
| CC and VBUS | U5 serves only USB / PD. Confirm autonomous CC operation and VBUS sensing on the AC-powered native port, or use its approved policy partner. No connection between port power rails. |
| FPGA → bridge | D7/C7 through C759/C760 and W08.10/11 to lane 0 RX. Check coupling, polarity and the complete cable channel. |
| Bridge → FPGA | Lane 0 TX through front C1/C2 and W08.13/14 to D9/C9. Verify an isolated Gen2 ×1 endpoint with the other lanes unused. |
| Reference clock | Route from the bridge to J2.16/17 and J108.16/17. Replace the U95 output topology with a qualified receiving circuit to F6/E6. Check levels, termination, coupling, spread spectrum and jitter. Leaving U95 empty by itself leaves the two clock nets disconnected. |
| Reset and supervision | Review lane 0 PERST# through W08.19 and U93 to A13. Confirm voltage, assertion on faults, reset duration and reference validity. Provide a separate way for the STM32 to read tunnel state. PCIe link alone is insufficient. |
| Interconnect | W13 carries STM32 port VBUS and return. Plan a separate AC-derived bridge supply, return and status path. Preserve W08.8 CHASSIS separately from the 18 ground contacts and SH. |

**Pin evidence** · The [seven-signal comparison](source/ASM2464PDX-review.csv) matches the [openchips model](../third_party/JITx-ASM2464PDX_design/components/Asmedia/ASM2464PDX.stanza) to the two published drawing files below. The [audit](audit.py) checks 273 distinct model positions and the W08, FPGA and model endpoints. The model is a work in progress. Its numbers are for checking a supplier drawing only. Do not order, create pads or connect the ten open front contacts from this table.

### Bridge startup and communication

[ASMedia](https://www.asmedia.com.tw/product/bDFzXa0ip1YI7Wj1/C64ZX59yu4sY1GW5.html) describes built-in USB4 and Thunderbolt 3 discovery and entry, SPI ROM for custom code and an I²C link to an external PD controller. The downloaded examples establish neither the settings shipped on the PDX nor an STM32 command interface. Keep space for configuration memory and programming access until the firmware requirements are confirmed. The [reference comparison](ASMEDIA-COMPARISON.md) records the SPI options, the missing command guide and the separate ERC results for the downloaded experiment.

The STM32 [policy](../firmware/stm32/Policy/live_spi.c) checks a tunnel flag. Its [test](../firmware/stm32/tests/live_spi.c) supplies that flag directly. For hardware, obtain an event or status output that reports a PCIe tunnel to this particular endpoint, including loss of authorization. A direct STM32 connection to the bridge is only necessary if the paired controllers cannot expose that information another way. Confirm bus ownership, signal levels and the exact protocol before assigning any new MCU pins. Test a host which enters USB4 but denies PCIe tunneling. Audio must stay off PCIe.

### Operating the two ports

| Situation | Required decision before enabling audio |
| --- | --- |
| AC absent, compatible PD charger | The PD controller must start from the cable, reach an admitted contract and establish the protected input rail. A charger grants no native audio or USB host role. Use the local mixer and network control. |
| AC absent, computer | Use USB / PD with the [ordinary power limits](MAIN-POWER-REVIEW.md). Leave the native port off even with a valid contract on the other port. |
| AC present, computer on each port | USB or PCIe may own both stream directions. Select only on explicit request after stopping the previous stream. Require valid power, tunnel, endpoint and driver for PCIe. |
| Native transport disappears | Withdraw the native enable, mute and drain pending work. Confirm valid USB streaming before resuming SAI. A charger-only connection must never select an inactive computer stream. |
| AC present, phone or accessory | Only the STM32 port may source power. Host storage, MIDI or compatible audio devices. A phone may charge alone or operate as data host while drawing power after role agreement. Hold export during native streaming pending combined AC load qualification. |

**Controller decision** · Keep [TPS25751](https://www.ti.com/product/TPS25751) on the STM32 port. Its lack of Alternate Mode support no longer blocks that socket. The [bridge](https://www.asmedia.com.tw/product/bDFzXa0ip1YI7Wj1/C64ZX59yu4sY1GW5.html) needs its own validated entry, isolation and disconnect behavior. A second high-power PD controller is unnecessary for mixer power on that port. Additional mode-control hardware remains an open question.

**Mechanical check** · The [USB board](../mechanical/board-connectors.csv) has a top face at 31.60 mm and two axes at 33.18 mm above the enclosure datum. Target a 1.58 mm centre height on each launch. [Amphenol GSB4D313302Y1HR](https://www.amphenol-cs.com/product/gsb4d313302y1hr.html) meets the height but its [reference pattern on page 2](https://www.codico.com/de/mpattachment/file/download/id/1134/#page=2) specifies 0.80 ± 0.05 mm board thickness. BETTY uses 1.60 mm. The [plug study](../mechanical/board-fit.html#access) places PCIe / AC at X 202 mm and USB / PD at X 223.5 mm. Confirm the left launch and shell anchors before releasing a footprint. Reserve J1 for the right port.

**Before replacing the C1 sheets** · Confirm the production package and pin table, configuration image, self-powered startup, CC and VBUS handling and tunnel-status reporting with ASMedia. Then revise USB and MAIN 36, 49 and 51 together, update the harness and compare the netlists. Require actual endpoint enumeration, audio transfer with simultaneous control, and a safe fallback on removal before reporting support. BETTY has no Thunderbolt certification.

## Before the STM32 can start

MAIN uses U5's SafeMode address 0x21 on the shared I²C bus. U83 on the left AUX row uses 0x23. U85 is the separate boot EEPROM at 0x50 on U5's controller bus. The system I²C pull-ups require 3V3. With AC absent, the system supply depends on the very input being qualified. Keep the mixer disconnected until the port can verify its own contract independently of U2.

The [TI example on pages 91–92](https://www.ti.com/lit/ug/slvucr8b/slvucr8b.pdf#page=91) can select either 15 V at 3 A or 20 V at 2.25 A without signalling a capability mismatch. Both offer 45 W, but only the first matches the limited BETTY profile. Require verification of the active request, a separate assessment of the native load and a defined way to remove permission on a fault. See [the address and startup review](MAIN-POWER-REVIEW.md#i2c1-addresses-and-usb-startup).

## What the reference schematics establish

The [ReThunder index](../third_party/ReThunder/device/asmedia/asm2464pdx/Docs/ASM2464PDX_Docs.json) lists `ASM2464PDX_TI_R03.pdf` and `ASM2464PDX_DataSheet_R0_3.pdf`. The index contains download links only. Its host failed to resolve during this review. If supplied, place the files under `third_party/host_transport/local/ASM2464PDX/` and confirm their revision with ASMedia. The filename alone cannot identify a supported PD controller.

The [second Openchips model](https://github.com/openchips/ASM2464PDX_v2/blob/745524768c46d20bc4f43228f5a059169114834a/components/Asmedia/ASM2464PDX.stanza#L511-L534) exposes I²C and maps USB 2.0, CC and SBU to the bridge. Its [example design](https://github.com/openchips/ASM2464PDX_v2/blob/745524768c46d20bc4f43228f5a059169114834a/main.stanza) gives no external PD pairing or firmware. Do not parallel these nets with U2 and U5 on MAIN. Confirm ownership of D+/D− and CC1/CC2 separately for each power and data role.

Keep the native port separate. A Thunderbolt 3 peripheral can work with newer Thunderbolt hosts at the negotiated speed. An ordinary USB-C port can still serve the separate STM32 path. Check host PCIe tunnelling, cable capability and driver compatibility individually. [Universal Audio's connection matrix](https://help.uaudio.com/hc/en-us/articles/360048570512-Apollo-and-Satellite-Data-Cable-Guide) also explains why the Mini DisplayPort-shaped Thunderbolt 2 connector is unsuitable for modern Windows hosts.

| Drawing | Circuit to review | Limit for BETTY |
| --- | --- | --- |
| [Gatkex Creek, pages 4, 5 and 8](../third_party/VD-USB-THUNDERBOLT-REF/README.md) | A common clock generator feeds both the router and the PCIe slot. Page 4 confirms the C1 lane and clock ball positions on B0. Page 5 assigns reset to a configurable GPIO. Pages 9–11 show the USB 2.0 hub and separate PD controller. | Strong evidence for the C1 clock direction and lane wiring. The part revision, multiport power source and dock firmware require independent review. The FPGA still needs a qualified reset driver. |
| Gargoyle Creek, pages 5, 6 and 14 | The router drives an onboard Ethernet endpoint. This tests the proposed board partition against an embedded peripheral. | The endpoint differs from an Artix-7. Timing, reset levels, USB control and the external cable remain BETTY design work. |
| [Antmicro, pages 2–5](../third_party/thunderbolt-pcie-adapter/doc/thunderbolt-pcie-adapter.pdf) | Editable Type-C, TPS65983B, PCIe slot, Intel router, supplies and flash. | [Intel discontinued the JHL6340](https://www.intel.com/content/www/us/en/products/sku/94032/intel-jhl6340-thunderbolt-3-controller/specifications.html). The project omits configuration images. |
| [ASM2464PDX startup study](../third_party/ASM2464PDX-KiCad/handoff/PDX-Reference.pdf) | The Openchips design supplies a 25 MHz crystal, reset, bias and serial flash example. See the [review notes](../third_party/ASM2464PDX-KiCad/README.md). | The bridge supplies the PCIe clock. Reusing the Intel clock drive could connect two outputs. The [ReThunder catalog](../third_party/ReThunder/device/asmedia/asm2464pdx/Docs/ASM2464PDX_Docs.json) lists a separate PDX reference and datasheet that were unavailable during review. |

Choose one clock architecture before routing. If a supplier confirms current Goshen Ridge silicon, a supported configuration image and self-powered startup, re-evaluate the Intel option against the ASMedia design. The downloaded CCG5 and dock management images alone cannot establish any of those conditions. Power sizing remains a separate step.

### Can the existing Intel layout be retained?

The closest documented pairing is **Goshen Ridge B0 with Infineon CYPD5235-96BZXI**. The [current Intel JHL8440 ordering table](https://www.intel.com/content/www/us/en/products/sku/189982/intel-jhl8440-thunderbolt-4-controller/ordering.html) lists B1 as SRKFJ or SRKFK and retires B0. [Infineon lists the CCG5 part](https://www.infineon.com/part/CYPD5235-96BZXI). Check this B1 pairing first for a design that preserves the existing MAIN clock direction. Do not transfer the B0 footprint, firmware or reset assignment to B1 without confirmation.

| Function | Intel feasibility check |
| --- | --- |
| Native connector | Review CCG5 only for the Intel reference. Verify how its CC, sidebands and controller image behave with local AC. U5 still owns the separate STM32 port. |
| USB with a computer | Preserve a direct U2 path on USB / PD and check management with an independent native session. |
| USB with a peripheral | Use U2 in host mode on USB / PD. Enable accessory power only with qualified AC capacity. |
| Thunderbolt audio | Use the single PCIe lane, separate reset, common clock and configuration memory. Select FPGA audio over PCIe only after negotiation, link and driver readiness. USB audio requires its own connection to the STM32. |
| Power | Review the dock supply drawings against [BETTY's cold-start states](MAIN-POWER-REVIEW.md). Verify the feed from MAIN, local conversions and startup order. The supplied CCG5 and dock images cannot replace a production router image. |

The Intel and ASMedia paths are alternatives for a **single** production bridge. The Infineon reference provides no evidence that its CCG5 firmware can manage an ASM2464PDX.

## Published C1 drawings

See [U5 capacitor limits on MAIN](MAIN-POWER-REVIEW.md#usb-controller-capacitance). Each CC leg has one 330 pF shunt on MAIN. Count the entire path through W08 when selecting front-board ESD parts. C689 is available before U91 turns on. The separate PP5V reservoir at U5 serves the proposed AC-only accessory output. Keep the input steering diode D14 and the output converter U86 unpopulated.

Open the [one-page front drawing](studio/USB/handoff/BETTY-USB.pdf) beside [MAIN page 49](studio/MAIN/handoff/BETTY-MAIN.pdf#page=49). The blue crosses facing each other in the front drawing identify **ten deliberate breaks**. USB U1 is excluded from assembly and the PCB. The rectangle in the [placement study](studio/USB/BETTY-USB.kicad_pcb) reserves body space only. **Do not order or route a native interface from this revision.**

### Can a computer use Thunderbolt audio today?

**No.** The FPGA includes a PCIe audio endpoint and the MAIN schematic brings its lane to J108. USB U1 would have to turn a negotiated Thunderbolt connection into that PCIe link. U1 has no lands, power circuit or configuration memory on this revision. MAIN U95 is unpopulated and W08.19 is held low. Neither a driver nor another FPGA build can establish the missing physical link.

| Connection | What the schematic actually provides |
| --- | --- |
| Computer → STM32 | A separate USB 2.0 data pair. Using a Thunderbolt-capable computer leaves this path in USB mode. Audio and control still need working firmware and hardware tests. |
| Computer → USB U1 | Four fast pairs and two sideband lines remain open at the front connector. The controller study uses an earlier silicon revision. |
| USB U1 → FPGA | W08 carries a proposed PCIe lane, reference clock and reset. The routed FPGA design proves internal implementation. There is no operating link. |

**Why the change** · The available Intel example is a two-port self-powered dock. BETTY reserves one computer-facing port for the self-powered bridge and a separate port for PD and USB 2.0. The [developer portal](https://www.thunderbolttechnology.net/developer-application) remains the contact for Thunderbolt product qualification.

[TI lists no Alternate Mode support for the TPS25751](https://www.ti.com/product/TPS25751). That matters for Thunderbolt 3 compatibility. USB4 entry and router coordination also need separate evidence. [Intel’s JHL9440 ordering page](https://www.intel.com/content/www/us/en/products/sku/225918/intel-jhl9440-thunderbolt-4-accessory-controller/ordering.html) identifies available revisions without giving a replacement circuit for BETTY. Changing the part number alone leaves the port unresolved.

## What reaches MAIN today

| Function | Path in the schematics | Limitation |
| --- | --- | --- |
| USB 2.0 | J1 A7/B7 and A6/B6 → W08 pins 2 and 3 → MAIN U2 B9 and A9 | Keep the STM32 accessible. Confirm simultaneous control on each host. Never parallel router E19/E20 with U2. |
| Configuration channels | J1 A5/B5 → W08 pins 5 and 6 → MAIN U5 | One port owner. No second controller on CC. U5 has no validated native entry sequence. |
| Connector power | J1 VBUS and return → front J4 → W13 → MAIN J113 | W13 carries port voltage. The router lacks a regulated feed and sequencing. |
| FPGA transmit | MAIN U1 D7/C7 → C759/C760 → W08 pins 10/11 → USB U1 H23/H22 | Check the complete channel at 5 GT/s. |
| FPGA receive | USB U1 K23/K22 → C1/C2 → W08 pins 13/14 → MAIN U1 D9/C9 | Confirm the coupling values at the transmitter. |
| Common clock | MAIN U95 → W08 pins 16/17 → USB U1 F22/F23. The second branch feeds MAIN U1 F6/E6. | U95 remains unpopulated pending clock and package review. |
| Reset | W08 pin 19 → MAIN U93 → MAIN U1 A13 | Held low. No approved release driver. Keep the router's own reset separate. |

On both J2 and J108, follow the outer wire from contacts 1, 4, 7, 9, 12, 15, 18 and 20–30 to SH and the downward GND symbol. Contact 8 carries CHASSIS separately. The drawing faces GND pins outward so they do not cross the signal pairs. Physical numbering stays 1 to 1. Keep W13 independent. See [all contacts](studio/harness.csv) and the [system power and mode criteria](../docs/architecture/HOST-TRANSPORT.md#usb-power-without-ac).

## How to read the gap on the front sheet

The table gives logical roles for design review. Every listed connector contact and router ball has its own no-connect marker in the [exported terminals](studio/USB/handoff/terminals.csv). A flipped plug changes sideband routing.

| Port A role | USB J1 | USB U1 candidate | Circuit to resolve |
| --- | --- | --- | --- |
| TX1 + / − | A2 / A3 | A11 / B11 | Outgoing pair conditioning and protection |
| TX2 + / − | B2 / B3 | B9 / A9 | Outgoing pair conditioning and protection |
| RX1 + / − | B11 / B10 | A13 / B13 | Incoming pair conditioning and protection |
| RX2 + / − | A11 / A10 | B7 / A7 | Incoming pair conditioning and protection |
| SBU1 / SBU2 | A8 / B8 | G1 / G2 | Managed sideband switch, protection and plug orientation |

[EIO303 U17D](https://e2e.ti.com/cfs-file/__key/communityserver-discussions-components-files/138/TPS65988DK.pdf#page=1) and [Griffin Creek sheet 5](https://www.infineon.com/assets/row/public/documents/30/60/infineon-griffin-creek-schematics-pcbdesigndata-en.pdf#page=5) agree on the sixteen interface positions. Sheets 5, 8 and 10 show series components on the fast pairs and a switched sideband path. Sheets 6 and 7 show additional clock, configuration, management and supply circuitry. These omissions affect both wiring and available area. The [Intel discontinuance notice](https://cdrdv2-public.intel.com/804501/PCN118263-00.pdf) identifies B0 as retired and gives B1 replacements. Confirm the B1 ball table, land pattern and assembly rules before adding copper.

## Information to request from ASMedia

The [unsent questions](ASM2464PDX-REQUEST.txt) cover self-powered mode, safe detach, bridge firmware, the PCIe endpoint and status reporting. Confirm package dimensions, land pattern, NVM, oscillator, reference clock, reset levels and all rail sequences for the orderable revision. Keep supplier-restricted data private.

The answers determine which circuits fit on USB, which pins must cross to MAIN and whether the current cable can be retained. Keep candidate part data separate from the held C1 design until the package and firmware revision match.

## Reference checks and acceptance

1. **Port ownership.** The [Infineon example](https://www.infineon.com/assets/row/public/documents/24/48/infineon-ez-pd-tm-pmg1-s3-griffin-creek-dock-release-notes-referencedesign-en.pdf#page=3) documents the Intel study only. Require a matching self-powered PDX design. Keep U5 independent.
2. **Local power and management.** Define how the port starts with the router off. Confirm a protected supply path, rail sequence, reference oscillator, NVM, management bus, interrupt and reset ownership. Budget the router, losses and mixer loads together. W08 currently carries neither a regulated supply nor a management bus. Recheck the 28.85 × 32 mm front board, cable pinout and routing space with the complete BOM.
3. **Electrical approval.** Qualify the receptacle, AC coupling, damping, ESD, insertion loss and sideband switching in both orientations. Check the exact clock part, terminations and common-clock requirements on [MAIN page 51](studio/MAIN/handoff/BETTY-MAIN.pdf#page=51). Keep reset asserted through rail faults or clock loss.
4. **End-to-end acceptance.** Verify AC start, PD-only start with the bridge off, unplug, role swaps, link loss and driver restart. Remove AC with a second computer attached. Require a fresh grant for USB audio and inhibit native audio throughout PD-only operation. No hardware results are claimed.

The [pin contract](pin_contract.py) and [audit](audit.py) check the drawing against exported KiCad connectivity. A clean audit can verify the intended gaps and W08 continuity. It cannot establish signal integrity, available power or Thunderbolt compliance.
