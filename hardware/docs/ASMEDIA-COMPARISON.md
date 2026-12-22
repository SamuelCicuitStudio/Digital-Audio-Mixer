# Retired bridge study · ASM2464PDX

Historical reference only. [C3 computer and accessory paths](USB-REVIEW.md) use FX3 and STM32. This comparison has no active circuit, firmware or purchasing role.

**Design question** · Can an ASM2464PDX boot as a self-powered peripheral, expose the Artix-7 PCIe audio endpoint and provide a reliable tunnel status indication? The independent USB / PD connector handles mixer power, UAC2, service, USB hosting and charging. Neither data nor power needs to switch between receptacles.

The [ASMedia product specification](https://www.asmedia.com.tw/product/bDFzXa0ip1YI7Wj1/C64ZX59yu4sY1GW5.html) describes an integrated 5 V sink and an I²C interface for a separate PD controller. Confirm self-powered operation, VBUS sensing and entry with the bridge’s own CC interface before deciding if a dedicated partner is needed. The [TPS25751D](https://www.ti.com/product/TPS25751) serves only the STM32 port.

## What has to start before the FPGA can carry audio

[ASMedia](https://www.asmedia.com.tw/product/bDFzXa0ip1YI7Wj1/C64ZX59yu4sY1GW5.html) assigns USB4 and Thunderbolt 3 discovery and entry to the bridge and describes external SPI ROM for custom code. BETTY does not need to implement the Thunderbolt protocol in the STM32. The public specification leaves one production question open. Does the orderable PDX revision start a general PCIe endpoint in self-powered mode on its factory settings, or must we program a particular image?

| Owner | Startup responsibility | Evidence needed before release |
| --- | --- | --- |
| ASM2464PDX | Enter the negotiated mode and expose the FPGA as a PCIe device through the tunnel. | Confirm the factory configuration, strap levels and non-storage support. If external code is required, obtain the matching image, memory voltage, size, pin directions and programming procedure. Reserve space and programming access until resolved. |
| USB power controller U5 | Boot independently of U2 and qualify a contract on the STM32 port. | Verify both power roles. MAIN U85 is reserved for U5 configuration. USB power cannot authorize a native session. |
| STM32, FPGA and PC | Check AC, tunnel, link and driver readiness before selecting PCIe. | Test each failure independently and remove AC while USB power remains connected. |

Only the dedicated native connector communicates with the ASM2464PDX. The STM32 is reachable through a second cable or the network. No hub or D+/D− sharing is required between ports.

## How the STM32 learns about the tunnel

The retired PCIe concept required a verified tunnel status signal before selecting that audio source. The current [FPGA register driver](../../firmware/stm32/Drivers/FPGA/live_spi.c) and [COMPUTER admission policy](../../firmware/stm32/Policy/computer_audio.c) serve the FX3 design. The [supervisor tests](../../firmware/stm32/tests/supervisor.c) exercise the USB permission exchange.

ASMedia lists I²C, GPIO and UART and describes I²C communication with an external PD controller. That does not establish that a second device can query the bridge. The [ReThunder catalog](../../third_party/ReThunder/device/asmedia/asm2464pdx/Docs/ASM2464PDX_Docs.json) lists two PDX PDFs. Neither the catalog nor the Openchips and KiCad projects provides a verified host command guide. The available ASM2464PD document is for a different variant.

1. Prefer a documented status pin or event from the paired controllers if it identifies an authorized PCIe tunnel for this device. Confirm voltage, polarity, timing, reset behavior and how disconnect revokes the indication.
2. If a direct MCU interface is supported, obtain its controller and target roles, power domain, address, register definitions, framing, interrupt handling and initialization sequence for the matching firmware. Do not attach the STM32 to the PD management bus on pin names alone.
3. Test mode entry with PCIe tunneling denied. The [three readiness reports](../../docs/architecture/HOST-TRANSPORT.md) must stay independent. Hold PCIe audio off when the tunnel report is absent or stale, even with a power contract and trained local link.

## What to open

| Snapshot | Inspect | What it demonstrates |
| --- | --- | --- |
| [Openchips v2](https://github.com/openchips/ASM2464PDX_v2/tree/745524768c46d20bc4f43228f5a059169114834a) | [Bridge definition](../../third_party/ASM2464PDX_v2/components/Asmedia/ASM2464PDX.stanza) and [top level](../../third_party/ASM2464PDX_v2/main.stanza) | The bridge model exposes I²C, SPI and USB-C functions. Its example constrains one fast lane, puts 100 nF on its TX pair and connects USB 2.0 to the bridge. An M.2 connector instance alone does not establish PCIe operation. |
| [a-little-wifi KiCad](https://github.com/a-little-wifi/ASM2464PD-test/tree/35a5ef7008b2bfee73c337c96b3437d4665330be) | Open `third_party/ASM2464PD-test/ASM2464PD-test.kicad_pro`. Inspect [main](https://github.com/a-little-wifi/ASM2464PD-test/blob/35a5ef7008b2bfee73c337c96b3437d4665330be/main.kicad_sch) and [power](https://github.com/a-little-wifi/ASM2464PD-test/blob/35a5ef7008b2bfee73c337c96b3437d4665330be/power.kicad_sch). | This PD experiment includes PDX-only annotations, PCIe connector J3, SPI footprints and an I²C header. Its author identifies the high-speed layout as unfinished. |
| [First Openchips snapshot](../../third_party/ASM2464PDX-KiCad/README.md) | [Startup excerpt](../../third_party/ASM2464PDX-KiCad/handoff/PDX-Reference.pdf) and [candidate pins](../source/archive/ASM2464PDX-review.csv) | Cross-check the proposed lane against BETTY W08. The excerpt covers only the oscillator, reset, bias and flash study. |

## What the downloads actually contain

The first Openchips study includes a W25Q32JVSSIQ at U5. The [v2 interface](https://github.com/openchips/ASM2464PDX_v2/blob/745524768c46d20bc4f43228f5a059169114834a/components/Asmedia/ASM2464PDX.stanza#L511-L534) exposes SPI without a flash connection in the top-level example. The KiCad experiment shows two SPI package options, U2 and U3. None of these snapshots includes a verified bridge firmware image. Flash footprints alone settle neither the required part nor what to program into it.

On a separate copy of the **a-little-wifi experiment**, KiCad 10 exported 93 components and 162 nets. Comparing net names by reference and pad matched 584 of 584 schematic terminals to the PCB, including 273 of 273 on U1. ERC on that copy reported 102 errors and 62 warnings. The errors cover 46 unconnected pins, 41 undriven inputs, eight undriven power pins and seven dangling labels. The match establishes consistency between the two files. It cannot establish correct startup or operation. These counts apply only to the downloaded example.

## What agrees

The two Openchips bridge definitions each name 273 physical positions. AA3 changes from UREXT to REXT. Comparing the v2 names against the KiCad experiment gives 12 literal matches, 31 differences in indexing or punctuation, 196 supply, ground or NC pins without indices and 34 entries with an additional function name. A matching GPIO number does not confirm the alternate function selected at boot.

All seven W08 candidates agree by position. The live USB drawing shows fourteen USB functions on U1A and seven PCIe contacts on U1B. J5, U1, R1–R6 and C1–C10 remain on assembly hold. The bridge has no footprint.

### What the two-port split resolves

J1 owns mixer power negotiation and STM32 USB. J5 can have its own CC and sideband path without sharing U5. J5 still needs to detect the host while its electronics run on local AC. The example's connector-powered rail cannot establish that behavior.

The [J5 comparison](../source/archive/ASM2464PDX-front-review.csv) maps sixteen contacts to fourteen candidate functions. Both orientations of D+ and D− share the same two functions. The two PDX models agree on the ball names. The [v2 top level](../../third_party/ASM2464PDX_v2/main.stanza) instantiates only lane zero. The [controller definition](../../third_party/ASM2464PDX_v2/components/Asmedia/ASM2464PDX.stanza) describes a second lane, CC and SBU without demonstrating a working connection in that example.

Run `python -B scripts/hardware/audit.py --interfaces` to compare the two models and receptacle numbering. With the local ASM2464PD-test download and sexpdata installed, the same command traces each series part in the PD experiment. The CSV's PD references belong to that experiment. They are not BETTY designators. The PD example uses 330 nF on both directions of both lanes. Openchips v2 uses 100 nF on lane zero TX and connects lane zero RX directly. Keep the coupling choice open pending a PDX reference covering both orientations.

| Direction | W08 | Bridge model | Artix-7 | Check before wiring |
| --- | --- | --- | --- | --- |
| FPGA TX → bridge RX | 10 / 11 | N21 / N20 | D7 / C7 | Coupling at the FPGA transmitter |
| Bridge TX → FPGA RX | 13 / 14 | R20 / R21 | D9 / C9 | Coupling at the bridge transmitter |
| Bridge reference → FPGA | 16 / 17 | AA8 / Y8 | F6 / E6 | Receiver levels, termination, spread spectrum and direction. Remove the competing source topology when approved. |
| Endpoint reset | 19 | G21 | A13 via U93 | Check active-low reset drive, level and timing. Keep the bridge reset separate. |

## Where the examples diverge from BETTY

| Function | Evidence from the KiCad study | BETTY decision |
| --- | --- | --- |
| CC and management | R3/R4 connect CC1/CC2 to U1. U1 E1/F1 terminate on J6 pins 3/4. | A header exposes the bus. Verify self-powered CC operation, firmware and orientation handling independently of U5. |
| USB 2.0 | R5/R6 route D−/D+ to U1 M2/M1. | Confirm local USB requirements on the native connector. Route only the other receptacle to STM32 U2 B9/A9. |
| Power sensing | The reference labels the rail +5V_VBUS. R9 and R10 divide the voltage for U1 G1. | Confirm VBUS sensing, isolation and unpowered leakage on the native port. Keep this rail separate from W13. |
| Fast pairs | C2–C9 are 330 nF on both directions. The Openchips example uses 100 nF on TX only. | The two examples disagree. Obtain the correct coupling and termination per lane, revision and orientation. |
| Power and firmware | The experiment has SPI footprints, connector power and rail labels. | A working flash image, the native rail sequence, independent tunnel state and full power budget remain outstanding. |

Use the [host reference manifest](../../third_party/host_transport/README.md) to restore these projects. The [front board](../studio/USB/handoff/BETTY-USB.pdf) shows the PD experiment’s signal paths for review, with the PDX VBUS sense and operating supply still open. See [USB and Thunderbolt review](USB-REVIEW.md) for the current electrical boundaries.
