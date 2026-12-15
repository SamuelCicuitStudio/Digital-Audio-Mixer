# BETTY BTY-12 · System wiring and signal guide

**Start here.** A microphone, a laptop and a phone enter BETTY through different paths. The FPGA moves and mixes samples. The STM32 supervises the physical controls and handles local USB. The ESP32 serves the wireless interface. These are proposed board connections around the [current FPGA](../rtl/top/betty_system.v). No production pinout, PCB or firmware is implied.

| Level | What you want to trace | Open the section |
| --- | --- | --- |
| 1 · System | Which block talks to which, and what travels between them? | [Whole mixer](#whole-mixer) · [Three boxes](#example-with-the-pc-on-the-middle-box) |
| 2 · Analog audio | What is inside one assignable channel? Where do the relay, preamp and 48 V controls go? | [FLEX 01–12](#one-flex-socket) · [Changing direction](#turning-flex-09-from-an-output-into-a-microphone-input) |
| 2 · Monitoring | Which signal does the physical knob change? | [Main, AUX, PHONES and LEVEL](#main-aux-phones-and-level) |
| 3 · Digital audio | How do the converter lanes, clocks and mixer fit together? | [Converters and clocks](#converter-wiring-and-clocks) · [Inside the FPGA](#how-audio-moves-inside-one-betty) |
| 3 · External ports | Which chips connect to each cable? | [Overview](#where-each-cable-goes) · [NETWORK](#front-network-electrical-connections) · [LINK A and B](#rear-link-connections) · [USB-C](#front-usb-c-electrical-connections) |
| 3 · Control | How does a fader move reach the FPGA? | [Wi-Fi and SDIO](#controller-to-wi-fi-connection) · [STM32 to FPGA](#supervisor-and-fpga-control) |
| 4 · Support | What happens on power-up, overheating or a failed update? | [Power, fan and boot](#power-cooling-and-recovery) |
| 4 · Signal allocation | How many FPGA wires are used? Which resources are still available? | [Bank budget](#fpga-signal-budget) · [Detailed signal list](../contracts/board-signals.csv) · [Current Verilog ports](../contracts/README.md) |

## Whole mixer

```mermaid
flowchart TB
    sockets["12 FLEX sockets<br/>XLR or TRS"] <--> afe["Analog front end ×12<br/>Input or output"]
    afe <-->|Analog audio| conv["ADC and DAC banks"]
    conv <-->|TDM| fpga["Artix-7 FPGA<br/>Mixer and routing"]
    conv --> main["Main L/R and PHONES"]
    lan["NETWORK<br/>PC audio"] <-->|PHY| fpga
    link["LINK A and B<br/>Other mixers"] <--> fpga
    fpga <-->|Local TDM and control| stm["STM32H7S3L8H6<br/>Supervisor"]
    stm <-->|USB 2.0 HS| usb["USB-C<br/>Local PC"]
    stm <-->|SDIO| wifi["ESP32-C5<br/>Browser and app"]
    stm <-->|Gain, relays and readback| afe
    safety["Independent inhibit<br/>Power and faults"] --> afe
    safety --> main
    classDef audio fill:#d6f7ec,stroke:#08765c,color:#073e32
    classDef cpu fill:#e0eaff,stroke:#3453ab,color:#102759
    classDef guard fill:#fff1cf,stroke:#ad6604,color:#633807
    class afe,conv,fpga,main audio
    class stm,wifi cpu
    class safety guard
```

This first drawing groups **audio** in green, **controllers** in blue and the **independent inhibit** in amber. It shows the proposed system. The detailed interface diagrams below distinguish existing logic from parts still to build.

| Example | Signal path | Result |
| --- | --- | --- |
| Record FLEX 03 | Mic → preamp → ADC → FPGA raw slot 03 → USB controller or NETWORK | The fader and EQ leave raw recording unchanged. |
| Raise a vocal in a wedge | Phone → C5 → STM32 → FPGA send gain → assigned FLEX DAC → line driver | This changes the selected AUX mix. The monitor needs suitable external amplification. |
| Change physical gain | Phone → C5 → STM32 → analog gain control | The ADC level changes. This reaches both the recording and the mix. |
| Turn the headphone knob | Potentiometer → STM32 analog input → headphone gain | Both ears change together. The PA and recordings keep their levels. |

**How to read the signal names.** Lowercase names such as `adc_in` match Verilog. Uppercase names such as `P48_REQ[n]` describe proposed board signals. A suffix `_N` means active low. Index `n` is the front-panel socket 01–12. A request, a measured condition and an FPGA pin are different things. A serial control transaction can set twelve independent bits.

## One FLEX socket

Repeat this cell for all twelve [NCJ6FA-H sockets](../../docs/architecture/PRODUCT-CONCEPT.md#cables-for-the-ncj6fa-h). Each socket accepts one plug in one direction. The operator default uses 01–08 as inputs and 09–12 as outputs. Any of the 4,096 direction masks is possible in the digital model. A physical role change also needs a safe analog switching circuit.

```mermaid
flowchart TB
    x["XLR contacts"] <--> k["Contact selection and isolation<br/>Break before make"]
    j["6.35 mm TRS contacts"] <--> k
    k -->|Input only| inamp["Mic preamp or line receiver"]
    inamp --> adc["ADC channel n"]
    dac["DAC channel n"] --> outamp["Muted balanced line driver"]
    outamp -->|Output only| k
    p["Protected P48 switch<br/>Mic XLR only"] --> x
    ctrl["Local drivers and interlocks"] --> p
    ctrl --> k
    ctrl --> outamp
    stm["STM32"] <-->|Serial commands and readback| ctrl
    stm -->|Gain command| inamp
```

The paths through the contact selector are mutually exclusive. The drawing represents functions. A relay implementation may need several poles and driver outputs per socket. Both balanced conductors must follow the selected path. The shield and chassis treatment needs its own review.

### Front-end control signals

| Proposed signal per socket | Source → destination | Reset or fault state |
| --- | --- | --- |
| `CONTACT_SEL[n]` | STM32 → control latch → XLR/TRS path selector | Keep both paths disconnected until the contact choice is verified. |
| `IN_CONNECT[n]`, `OUT_CONNECT[n]` | STM32 → interlocked relay or switch drivers | Both off. Reject both-on commands in hardware. Open the old path and verify isolation before closing the new path. |
| `IN_FB[n]`, `OUT_FB[n]` | Contact or path sensing → supervisor | Unknown feedback holds mute. Reading a command latch cannot prove that a relay moved. |
| `PRE_GAIN[n]`, `LINE_MODE[n]` | STM32 → preamp control register or gain element | Start at a known low gain under mute. Validate the gain range against the chosen analog circuit. |
| `P48_REQ[n]` | STM32 → independent interlock → protected phantom switch | Off at boot, during recall, on line inputs, on TRS, on outputs and on fault. Require explicit mic enable. |
| `P48_PRESENT[n]`, `EXT_VOLT[n]` | Protected voltage sensing → supervisor | Hold isolated until residual or externally applied voltage is verified safe. |
| `OUT_MUTE[n]`, `DRV_FAULT[n]` | Inhibit logic → driver, fault detector → supervisor | Muted until the direction, clock and signal path agree. |
| `PLUG_TYPE[n]` if measurable | Independent plug detection → supervisor | Unknown blocks phantom. The selected connector alone does not establish reliable plug detection. |

**Proposed local wiring.** Use STM32-controlled serial expanders or latches near the analog circuits. Reserve `AFE_SCK`, `AFE_MOSI`, `AFE_MISO`, `AFE_CS_N`, `AFE_LATCH`, `AFE_OE_N` and `AFE_FAULT_N` as functional connections. Use staged writes and a separate output-enable inhibit to avoid switching while shifting data. Separate chip selects or buses may be needed for gain ICs, converters and monitors. For scale, two connect requests, one mute and one phantom request per socket already represent **48 control bits** before gain, selection and feedback. The expander approach keeps those bits local. No FPGA output directly powers a relay, fan or phantom circuit.

**Open connector check.** [Neutrik lists the NCJ6FA-H below 50 V](https://www.neutrik.com/en/product/ncj6fa-h). The [Schoeps P48 reference](https://schoeps.de/fileadmin/user_upload/user_upload/Downloads/Bedienungsanleitungen/Schoeps_Manual_V4_U_DE_1388740809.pdf#page=15) includes open-circuit operation up to 52 V. Resolve the connector rating, protection, plug identification and discharge sensing before enabling physical phantom. See [voltage review](../../docs/research/POWER.md#connector-voltage-review).

### Turning FLEX 09 from an output into a microphone input

1. The operator selects FLEX 09 on the intended unit. The supervisor validates the new routes and the physical cable change. Keep phantom disabled.
2. With the 8/4 profile running, change only bit 8 in the requested direction mask from `0x0FF` to `0x1FF`. Preserve the sample-rate and group bits. The FPGA fades that path down for 32 ticks and queues a muted frame.
3. Wait for state 3. The supervisor must inhibit the physical output, verify the old audio has drained, check voltage and confirm isolation. Only then acknowledge the current transaction with `0x51`.
4. Prepare the isolated input and verify the new route. In state 4 acknowledge readiness with `0xA2` and the same token. Check the applied mask and return from mute. A separate verified request is required for phantom.
5. If the clock stops, the transaction expires or feedback disagrees, retain the inhibit and require recovery. The [implemented FLEX guard](INTEGRATION-INTERFACE.md#changing-flex-direction-while-powered) handles the digital ramp and tokens. It cannot measure a voltage or a relay contact.

## Main, AUX, PHONES and LEVEL

```mermaid
flowchart LR
    pair["DAC slots 13 and 14<br/>Main L/R"] --> split["Buffered stereo feed"]
    split --> line["Balanced drivers<br/>Two fixed XLRs"]
    split --> hp["Stereo headphone amp<br/>Ganged gain and mute"]
    hp --> jack["PHONES<br/>6.35 mm TRS"]
    pot["LEVEL knob<br/>10 kΩ pot"] -->|HP_LEVEL_ADC| stm["STM32 ADC<br/>Filter and ramp"]
    stm -->|HP_GAIN| hp
```

- **Main.** `MAIN_L+/−` and `MAIN_R+/−` are balanced analog outputs on the two fixed [NC3MAH sockets](../../mechanical/PACKAGING.md#panel-selections). Use a hardware `MAIN_MUTE` and a verified PA assignment. The group target is one Main L/R. Present RTL still computes a pair per box. Never assume all PA drivers should open when connecting a chain.
- **PHONES.** Feed a dedicated stereo amplifier from buffered Main L/R. Its output uses tip for left, ring for right and sleeve for the headphone return. `HP_MUTE` defaults asserted. Check `HP_FAULT` if the amplifier provides it. This output never carries a separate AUX or solo mix.
- **LEVEL.** The [Alps RK09K1130A5R](https://tech.alpsalpine.com/e/products/detail/RK09K1130A5R/) is a single 10 kΩ position control. Proposed connections are reference, analog return and filtered wiper to a spare STM32 ADC channel. Map position to a ramped stereo gain command. Bias an open wiper toward minimum, start muted and test the failure behaviour. This uses **zero FPGA pins**. Validate ADC settling, channel tracking and noise. The amplifier and gain interface remain open.
- **AUX.** Route each monitor mix to a FLEX output. Its level belongs to that mix. No separate wireless monitor receiver, front LEDs or display are allocated.

## Converter wiring and clocks

| Proposed connection | Direction | Function |
| --- | --- | --- |
| `ADC_SD0`, `ADC_SD1` | ADCs → FPGA `adc_in[1:0]` | Lane 0 carries FLEX 01–08. Lane 1 carries 09–12 and four unused positions. |
| `DAC_SD0`, `DAC_SD1` | FPGA `dac_out[1:0]` → DACs | Same FLEX order. Lane 1 adds Main L and R in positions 13–14, then two zeros. Input-configured FLEX outputs are zero. |
| `AUDIO_MCLK` | Clock generator → converters | Master clock selected for the converter family. No FPGA pad in the current budget. |
| `ADC_BCLK`, `ADC_FS` | Clock fanout → converters and FPGA `adc_clk`, `adc_fs` | Two TDM8 lanes per direction, 256 bit clocks per sample. Keep the separate USB clock inputs coherent. |
| `CODEC_RESET_N`, `CODEC_MUTE`, `CODEC_CFG`, `CODEC_FAULT_N` | Supervisor ↔ converters | Hold reset or mute through configuration and clock acquisition. Bus type and device count depend on the converters. |
| `CORE_CLK`, `FRAME_TICK`, `CLK_LOCK`, `SYNC_IN` | Timing circuitry → FPGA | 125 MHz target, sample event, reference status and alignment event. Generate or synchronise events in the core domain. |
| `CLK_SCL`, `CLK_SDA` | Clock controller ↔ programmable generator | Two-wire control reservation. Establish startup clocks without requiring already-running DSP. |

Converter capacity must cover **12 ADC channels and 14 DAC channels** across all possible patches. The headphone amplifier reuses Main. The 8/4 profile activates eight analog inputs and four FLEX outputs plus Main L/R. Clock acquisition, recovery after a LINK interruption and the generator part remain open. See [clock domains](CLOCK-ARCHITECTURE.md).

## Where each cable goes

**The front NETWORK port has an Ethernet MAC in the FPGA. The two rear LINK ports have their own BETTY protocol.** All three use RJ45 sockets in the enclosure design. Only NETWORK is for a computer or LAN switch.

The MAC builds and checks Ethernet frames. A PHY is the chip that sends and receives the electrical signals on the cable. The current FPGA stops at a byte interface. Connecting an Ethernet PHY still requires an FPGA adapter for the PHY signals and clocks.

In the cable and controller diagrams, solid green boxes show logic in [revision T](../reports/implementation/S028T-regression.json). Dashed amber boxes mark missing interfaces. Grey boxes show equipment or connections outside the FPGA. Arrows show data flow, independent of physical pin count.

```mermaid
flowchart LR
    pc["Front NETWORK<br/>PC or switch"] <--> phy["Ethernet PHY<br/>and magnetics"]
    phy <--> na["PHY interface<br/>and clock crossing"]
    na <-->|Ethernet bytes| net["betty_network<br/>MAC and UDP audio"]
    prev["Rear LINK A<br/>Previous box B"] <--> la["LINK A<br/>physical adapter"]
    next["Rear LINK B<br/>Next box A"] <--> lb["LINK B<br/>physical adapter"]
    la <-->|A records| grp["system_group<br/>BETTY-Link and grant"]
    lb <-->|B records| grp
    usb["Front USB-C<br/>PC"] <--> dev["External USB<br/>device controller"]
    dev <-->|Local TDM| u["audio_bridge<br/>controller"]
    sup["External<br/>supervisor"] <--> bridge["Controller<br/>bus adapter"]
    bridge <-->|Management| net
    bridge <-->|Settings| reg["Registers<br/>and status"]
    classDef core fill:#d6f7ec,stroke:#08765c,color:#073e32,stroke-width:2px
    classDef gap fill:#fff1cf,stroke:#ad6604,color:#633807,stroke-dasharray:5 3,stroke-width:2px
    classDef ext fill:#e8eef5,stroke:#68798e,color:#182636
    class net,grp,u,reg core
    class na,la,lb,bridge gap
    class pc,phy,prev,next,usb,dev,sup ext
```

The USB controller and supervisor are roles. One MCU could perform both. The FPGA only sees local audio, management bytes and register transactions. NETWORK audio goes straight to the FPGA without passing through the MCU. No Wi-Fi or web server is implemented here.

**Can we wire a Gigabit PHY to this build today?** No. The [MAC receiver](../rtl/ethernet/mac_rx.v) and [transmitter](../rtl/ethernet/mac_tx.v) each move one byte per core clock. At the 125 MHz target that represents 1 Gbit/s in each direction. Both use the same internal clock in simulation. The top has no PHY receive clock, forwarded transmit clock, RGMII data pins, MDC or MDIO. The [16 positions per port](PHASE-9-RESULTS.md#bank-capacity) are a space reservation. No physical pins are assigned.

**Do we need three Ethernet PHYs?** Only if the rear links also use Ethernet physical interfaces. The [LINK protocol](BETTY-LINK-PROTOCOL.md) leaves that choice open. The front MAC never forwards ordinary LAN frames to the rear sockets.

See the [twelve-channel simulation](FPGA-INTERFACES.md#local-usb-admission) for the local recording and playback checks. The [gateway example](#example-with-the-pc-on-the-middle-box) shows both PC connections in a chain.

## Front NETWORK electrical connections

**Prototype choice for NETWORK** · [TI DP83867IRRGZR](https://www.ti.com/lit/ds/symlink/dp83867ir.pdf#page=5), 48-pin RGZ VQFN. Use the existing FPGA Ethernet MAC. The PHY converts the short digital PCB bus to four bidirectional copper pairs. There is one MAC on this PHY. The STM32 can process management packets forwarded by the FPGA. Its own [10/100 Ethernet MAC](https://www.st.com/resource/en/datasheet/stm32h7s3l8.pdf#page=75) stays unused.

```mermaid
flowchart TB
    mac["FPGA · betty_network<br/>8-bit TX and RX streams"]
    io["FPGA · RGMII adapter to build<br/>DDR pins and receive FIFO"]
    phy["TI DP83867IRRGZR<br/>Gigabit copper PHY"]
    jack["Neutrik NE8FBH-M-Gb<br/>Transformers inside the jack"]
    pc["PC or Gigabit LAN switch"]
    mac <-->|One byte per clock| io
    io -->|TXD 0–3 · TX_CTRL · GTX_CLK| phy
    phy -->|RXD 0–3 · RX_CTRL · RX_CLK| io
    io <-->|MDC · MDIO · RESET_N · INT| phy
    phy <-->|Four MDI pairs| jack
    jack <-->|Front NETWORK cable| pc
    classDef core fill:#d6f7ec,stroke:#08765c,color:#073e32,stroke-width:2px
    classDef gap fill:#fff1cf,stroke:#ad6604,color:#633807,stroke-dasharray:5 3,stroke-width:2px
    classDef ext fill:#e8eef5,stroke:#68798e,color:#182636
    class mac core
    class io gap
    class phy,jack,pc ext
```

### The 16 FPGA connections to the front PHY

Use **1.8 V single-ended RGMII** on the FPGA side. The [board study](PHASE-9-RESULTS.md#bank-capacity) reserves 16 positions for NETWORK in bank 15 at 1.8 V. Connect the PHY's VDDIO to that same signalling voltage. Numbers below are **TI RGZ pins**, with the lowest data bit first. FPGA package locations remain unassigned. See [TI Table 5-1](https://www.ti.com/lit/ds/symlink/dp83867ir.pdf#page=5).

| PCB signals | TI pin numbers | Driver → receiver | What crosses the board |
| --- | --- | --- | --- |
| `TX_D0…3` | 28, 27, 26, 25 | FPGA → PHY | Four data bits per clock edge |
| `TX_CTRL` | 37 | FPGA → PHY | Transmit enable on rising edge, enable XOR error on falling edge |
| `GTX_CLK` | 29 | FPGA → PHY | Continuous 125 MHz transmit clock at Gigabit speed |
| `RX_D0…3` | 33, 34, 35, 36 | PHY → FPGA | Four received bits per edge |
| `RX_CTRL` | 38 | PHY → FPGA | Receive valid on rising edge, valid XOR error on falling edge |
| `RX_CLK` | 32 | PHY → FPGA | Recovered 125 MHz receive clock at Gigabit speed. Reserve a clock-capable input. |
| `MDC` | 16 | FPGA → PHY | Management clock. Start at 2.5 MHz. |
| `MDIO` | 17 | FPGA ↔ PHY | Register data with bus turnaround and pull-up to VDDIO |
| `RESET_N` | 43 | FPGA → PHY | Active-low reset. Provide defined startup behaviour before FPGA configuration. |
| `INT/PWDN` | 44 | PHY → FPGA after setup | Pull high to VDDIO. Initially a power-down input. Configure as an active-low interrupt through MDIO. |

**One byte on four wires.** For byte `0xA5`, send `0x5` on the rising edge and `0xA` on the falling edge. At 125 MHz that is 4 bits × 2 edges × 125 million clocks = 1 Gbit/s per direction. The twelve RGMII signals carry traffic. The four remaining signals configure and supervise the PHY. The FPGA sends audio frames without any STM32 copy.

**Clocking inside the FPGA.** Launch TX data, control and the forwarded clock using output DDR registers. Capture RX data and control with input DDR registers clocked by `RX_CLK`. The recovered clock and the core can drift even though both are nominally 125 MHz. Reassemble bytes, reject errored or incomplete frames and transfer complete frames through a bounded asynchronous FIFO into `rx_data/rx_valid`. Preserve preamble and FCS. This MAC expects uninterrupted valid bytes within a frame. On overflow drop the whole frame and count it. Measure the extra buffering latency. See [TI RGMII timing](https://www.ti.com/lit/ds/symlink/dp83867ir.pdf#page=27) and [AMD 7-series RGMII](https://docs.amd.com/r/en-US/tri_mode_ethernet_mac/RGMII).

### What surrounds the Ethernet PHY

- **Reference and power.** Provide a 25 MHz reference at XI (15), with XO (14) open for an external oscillator. The 125 MHz transmit clock still comes from the FPGA. Budget 1.0 V and 2.5 V PHY rails, 1.8 V VDDIO, the selected VDDA1P8 configuration, bias and local decoupling per [TI pages 7–9](https://www.ti.com/lit/ds/symlink/dp83867ir.pdf#page=7).
- **Startup.** Keep FPGA pins from disturbing the sampled straps. Use [RX_CTRL strap mode 3](https://www.ti.com/lit/ds/symlink/dp83867ir.pdf#page=43) for auto-negotiation. Read the PHY ID and link status over MDIO. Only enable this audio profile at 1000BASE-T full duplex. A slower link must remain ineligible. A live cable establishes `network_up` only. A verified PC session supplies `host_session` separately.
- **Timing trial.** Start with PHY delay enabled in both directions via RGMIICTL `0x0032` bits 1 and 0. Try 2 ns each via [RGMIIDCTL](https://www.ti.com/lit/ds/symlink/dp83867ir.pdf#page=88) low byte `0x77`. Avoid adding the same delay again in the FPGA or PCB. Verify register readback, board skew, input/output timing constraints and setup/hold over operating corners before accepting the delays.
- **Cable side.** Route four 100 Ω differential pairs from TI pins A (1/2), B (4/5), C (7/8), D (10/11), positive first, to the matching transformer windings. The [NE8FBH-M-Gb](https://www.neutrik.com/en/product/ne8fbh-m-gb) already includes magnetics. Fit only one transformer stage. [TI Figure 9-2](https://www.ti.com/lit/ds/symlink/dp83867ir.pdf#page=115) requires individually isolated, capacitively grounded PHY-side centre taps. The [Neutrik mechanical drawing](https://www.neutrik.com/media/16786/download/20003659_-_NE8FBH-M-GB.pdf?v=2) alone cannot confirm this. Verify the internal circuit, winding polarity and contact mapping before approving the jack. No PoE.

## Rear LINK connections

The two [NE8FDH-M-Gb](../../mechanical/PACKAGING.md#panel-selections) jacks connect adjacent boxes, B to A. The FPGA has one 22-bit input bus and one 22-bit output bus. Each carries two 11-bit interfaces. The [forwarding logic](../rtl/betty_link/management/system_group.v) separates grants from audio. These signals are internal.

| Connection | Proposed electrical path if using Gigabit PHYs | Purpose |
| --- | --- | --- |
| Rear A | FPGA bank 15 ↔ LINK A adapter ↔ dedicated PHY A ↔ jack A | Neighbour on the A side |
| Rear B | FPGA bank 13 ↔ LINK B adapter ↔ dedicated PHY B ↔ jack B | Neighbour on the B side |

Each adapter would need its own 4+4 data lines, two controls, two clocks, MDC, MDIO, reset and interrupt. No external Ethernet switch sits between the boxes. **Rear LINK A and B remain separate.** Reusing this PHY family there would require two more PHYs and separate framing and clock adapters. The existing eleven-bit record buses cannot directly drive RGMII. Check both [LINK timing windows](BETTY-LINK-PROTOCOL.md#measured-transport-window) before making that choice. The NETWORK receive FIFO above is specific to the computer port.

## Front USB-C electrical connections

**Prototype choice for USB** · [STM32H7S3L8H6](https://www.st.com/en/microcontrollers-microprocessors/stm32h7s3l8.html), TFBGA225. Its [OTG_HS peripheral includes the 480 Mbit/s USB 2.0 PHY](https://www.st.com/resource/en/datasheet/stm32h7s3l8.pdf#page=74). Configure it as a device. The PC is the host. This saves an external USB PHY and ULPI bus. The planned STM32 firmware converts USB Audio Class 2.0 packets into timed audio samples and back.

```mermaid
flowchart TB
    jack["USB-C receptacle<br/>Amphenol 12401610E4#2A"]
    mcu["STM32H7S3L8H6 · 3.3 V I/O<br/>USB HS PHY, UAC2, DMA and SAI"]
    pd["TPS25751D candidate<br/>Power negotiation and switching"]
    shift["Fixed-direction level translation<br/>3.3 V and 1.8 V"]
    clock["Common audio clock source<br/>BCLK and FS to both chips"]
    fpga["FPGA · audio_bridge<br/>Two TDM8 lanes each way"]
    jack <-->|D+ and D−| mcu
    jack <-->|CC1 · CC2 · VBUS| pd
    pd <-->|Status and policy| mcu
    mcu <-->|Two record and two play lines| shift
    shift <-->|Four serial data lines| fpga
    clock -->|3.3 V clocks| mcu
    clock -->|1.8 V clocks| fpga
    classDef core fill:#d6f7ec,stroke:#08765c,color:#073e32,stroke-width:2px
    classDef gap fill:#fff1cf,stroke:#ad6604,color:#633807,stroke-dasharray:5 3,stroke-width:2px
    classDef ext fill:#e8eef5,stroke:#68798e,color:#182636
    class fpga core
    class shift,clock gap
    class jack,mcu,pd ext
```

### USB-C receptacle to STM32

| Receptacle contacts | Proposed destination | Electrical function |
| --- | --- | --- |
| A6 and B6 | PM6, ball A9, `OTG_HS_DP` | Join D+ contacts close to the socket |
| A7 and B7 | PM5, ball B9, `OTG_HS_DM` | Join D− contacts close to the socket |
| A5 and B5 | Separate CC1 and CC2 inputs on [TPS25751D](https://www.ti.com/lit/ds/symlink/tps25751.pdf) | Cable orientation, attach and power negotiation |
| VBUS contacts | Protected power path and valid VBUS sensing | Default to no power output to a PC. Charge a compatible load only after an authorised power role and supply check. |
| GND and shell | Signal return and chassis connection per EMC design | Keep a continuous reference under the USB pair. Leave SuperSpeed and SBU lanes unused. |

Route D+/D− together as a short 90 Ω differential pair with low-capacitance ESD protection by the connector. See [ST Type-C routing](https://www.st.com/resource/en/application_note/dm00294046-usb-type-c-protection-and-filtering-stmicroelectronics.pdf#page=6) and [STM32 ball assignments](https://www.st.com/resource/en/datasheet/stm32h7s3l8.pdf#page=124). The USB transceiver has dedicated supply requirements. Check VDD50USB, VSSUSB and DVDD against the [H7RS hardware guide](https://www.st.com/resource/en/application_note/an5935-getting-started-with-stm32h7rx7sx-mcus-hardware-development-stmicroelectronics.pdf#page=11) for this package. The PD controller handles power separately from the audio pair. Keep the STM32 and its recovery image powered independently of FPGA configuration.

### The six FPGA connections for USB audio

For this trial, use 3.3 V STM32 GPIO to match the Wi-Fi module. [FPGA bank 16](PHASE-9-RESULTS.md#bank-capacity) is budgeted for 1.8 V. **Do not connect 3.3 V outputs to this FPGA bank.** Evaluate a [TI SN74AXC4T774](https://www.ti.com/lit/ds/symlink/sn74axc4t774.pdf) on the four data lines with two fixed directions each way and outputs disabled during startup. Use clock fanout with the correct voltage for each side. Shared ground and decoupling are additional to the signal count.

| FPGA port | Proposed STM32 function and ball | Signal direction |
| --- | --- | --- |
| `usb_out[0]` | SAI1_SD_A · PE6 / E1 | FPGA → STM32, recording slots 1–8 |
| `usb_out[1]` | SAI1_SD_B · PE3 / F5 | FPGA → STM32, recording slots 9–12 and four zeros |
| `usb_in[0]` | SAI2_SD_A · PD11 / M12 | STM32 → FPGA, playback slots 1–8 |
| `usb_in[1]` | SAI2_SD_B · PE7 / M6 | STM32 → FPGA, playback slots 9–12 and four unused slots |
| `usb_clk` | SAI1_SCK_A · PE5 / F4 and SAI2_SCK_A · PD13 / P14 | External bit clock → FPGA and both STM32 A blocks |
| `usb_fs` | SAI1_FS_A · PE4 / E2 and SAI2_FS_A · PD12 / N13 | External frame sync → FPGA and both STM32 A blocks |

These are **six FPGA pins and eight STM32 audio pins**. Each SAI B block takes its timing internally from its A block. Both A blocks run as slaves. The proposal uses the same audio timebase as the converters. Neither device should drive the clock nets in this arrangement. See [ST SAI features](https://www.st.com/resource/en/datasheet/stm32h7s3l8.pdf#page=71) and [FPGA serial framing](PHASE-4-RESULTS.md).

- Each lane uses eight 32-bit slots. Send signed 24-bit PCM first, MSB first, then eight zero bits. Frame sync is a one-bit pulse one bit clock before the first MSB. Change data on falling edges and sample on rising edges.
- At **48 kHz** use 12.288 MHz BCLK. At **96 kHz** use 24.576 MHz. At 96 kHz only 20.35 ns separates launch and capture. The [STM32 slave transmit limit](https://www.st.com/resource/en/datasheet/stm32h7s3l8.pdf#page=281) permits up to 14 ns output delay under the specified conditions. That leaves about **6.35 ns** for translation, skew, routing and FPGA setup. Prove both paths and hold times. At 192 kHz the required 49.152 MHz exceeds the 35 MHz transmit rating.
- The [six simulation cases](FPGA-INTERFACES.md#local-usb-admission) verify the FPGA side at 48 and 96 kHz. Test four simultaneous DMA streams, USB endpoint memory, explicit feedback, clock drift and sustained 12-in/12-out with a real host before accepting this MCU.

**Service path.** The six TDM signals carry audio only. Carry settings, attachment state and acknowledgements over a separate controller interface. [USB recovery](../../docs/decisions/ADR-004.md) needs controller access to configuration storage even with the FPGA inactive. The flash arbitration circuit, boot firmware, update endpoints and physical controller bus remain open.

## Controller to Wi-Fi connection

**Recommendation for the prototype** · Use **four-bit SDIO** between the STM32H7S3L8H6 and [ESP32-C5-WROOM-1U](https://documentation.espressif.com/esp32-c5-wroom-1_wroom-1u_datasheet_en.pdf#page=29). The [STM32 SDMMC1 peripheral](https://www.st.com/resource/en/datasheet/stm32h7s3l8.pdf#page=72) is the host. The C5 is an SDIO device running its own hotspot, HTTP server and WebSockets. It serves BETTY's web files from its own flash. Only commands, acknowledgements, state, meter samples and requested data need to cross the bus. No Linux computer is required for this split.

```mermaid
flowchart TB
    phone["Phone or tablet<br/>Browser or app"] <-->|Wi-Fi| radio["ESP32-C5-WROOM-1U<br/>Hotspot and web server"]
    radio <-->|4-bit SDIO| stm["STM32H7S3L8H6<br/>USB and control"]
    stm <-->|Separate control bus| bus["FPGA bus<br/>adapter to build"]
    bus <-->|Status and settings| dsp["FPGA<br/>Mixer and meters"]
    classDef core fill:#d6f7ec,stroke:#08765c,color:#073e32,stroke-width:2px
    classDef gap fill:#fff1cf,stroke:#ad6604,color:#633807,stroke-dasharray:5 3,stroke-width:2px
    classDef ext fill:#e8eef5,stroke:#68798e,color:#182636
    class dsp core
    class bus gap
    class phone,radio,stm ext
```

### Six SDIO signals and one reset control

Both chips use **3.3 V I/O** for this bus. The six bus wires stay on the board between the two controllers. They consume zero FPGA pins. Use one additional STM32 GPIO to restart the radio independently. The radio's external antenna connects to the front WI-FI SMA.

| Signal | STM32 host · GPIO / ball | ESP32-C5-WROOM-1U · GPIO / module pad | Direction |
| --- | --- | --- | --- |
| SDMMC1_CK | PC12 / D12 | GPIO9 / 11 | STM32 → C5 |
| SDMMC1_CMD | PD2 / A14 | GPIO10 / 12 | Bidirectional commands and responses |
| SDMMC1_D0 | PC8 / D15 | GPIO8 / 10 | Bidirectional data |
| SDMMC1_D1 | PC9 / E14 | GPIO7 / 9 | Bidirectional data and device interrupt |
| SDMMC1_D2 | PC10 / B14 | GPIO14 / 14 | Bidirectional data |
| SDMMC1_D3 | PC11 / B15 | GPIO13 / 13 | Bidirectional data |
| Radio enable | GPIO to allocate | EN / 3 | STM32 → C5, defined reset and power-up timing |

The C5 pins are fixed. Follow [Espressif's SDIO pull-up and layout guidance](https://docs.espressif.com/projects/esp-hardware-design-guidelines/en/latest/esp32c5/schematic-checklist.html#sdio). Check GPIO25 and MTDI for SDIO clock-edge selection, GPIO7 for JTAG selection and the EN reset circuit. GPIO13 and GPIO14 are occupied by SDIO, so keep separate UART test pads for radio service. These pins have no connection to the front USB port. See [module pad and strap tables](https://documentation.espressif.com/esp32-c5-wroom-1_wroom-1u_datasheet_en.pdf#page=14).

### Bus speed and actual workload

| Interface to the C5 | Example clock or baud | Theoretical ceiling | Use in BETTY |
| --- | ---: | ---: | --- |
| UART, 8N1 | 1 Mbaud | 0.10 MB/s per direction after start/stop bits | Logs and service |
| Standard full-duplex SPI | 20 MHz | 2.5 MB/s each way before framing | Simpler fallback with a ready signal |
| Four-bit SDIO | 25 MHz | 12.5 MB/s or 100 Mbit/s shared | First target after initialisation |
| Four-bit SDIO high speed | 50 MHz | 25 MB/s or 200 Mbit/s shared | Test only after high-speed negotiation and timing checks |

SDIO carries data in one direction at a time. Commands, turnarounds, software copies and Wi-Fi airtime reduce delivered throughput. These are calculated bus ceilings. Delivered throughput needs measurement. A proposed feed of 50 meter points × 12 bytes × 30 refreshes/s × 6 units would use **108 kB/s** before framing. SPI could carry those meters. SDIO leaves room for bursts of scene data and spectrum updates without using another general-purpose SPI port. The six-unit meter feed itself is still a proposal.

### What the firmware does

1. Initialise the C5 SDIO function at low speed, negotiate four data lines, then test 25 MHz. Use the [STM32 SDIO HAL](https://github.com/STMicroelectronics/stm32h7rsxx-hal-driver/blob/580b47200c8d757a72ecfc38abb59f9db7041a29/Inc/stm32h7rsxx_hal_sdio.h#L432-L447) with [ESP-IDF's SDIO device driver](https://docs.espressif.com/projects/esp-idf/en/stable/esp32c5/api-reference/peripherals/sdio_slave.html). Use CMD52 for status and configuration and CMD53 with DMA for longer transfers. The STM32 host still needs a driver for the C5 FIFO and interrupt protocol.
2. When the user moves a fader, the C5 queues a request and signals the STM32 on DAT1. The STM32 reads it, checks the unit, channel, permissions and scene, writes the FPGA and returns the applied state. Keep control replies ahead of meters and replace stale meter frames. USB DMA must continue during radio traffic.
3. A C5 restart drops the wireless session. Preserve the live mix and USB stream, then resynchronise the page from STM32 state. A wired native client can reach the STM32 through the FPGA management path once implemented. A wired browser would need a proxy to the C5 web service or a second copy of the assets. That path remains open.
4. Verify both bus directions under load, including reconnects, dropped interrupts and repeated radio resets. Measure throughput, command latency and USB underruns while recording and playing twelve channels. Avoid running audio through Wi-Fi.

**Pin check completed.** The installed CubeMX device description `STM32H7S3L8Hx.xml` lists all 16 proposed STM32 signals on distinct balls (two USB, eight SAI, six SDIO). This checks the alternate functions only. Reserve EN, flash, debugging, the PD control link and the FPGA management interface before the full CubeMX and CMake build. Clock trees, DMA, memory, board timing and simultaneous operation still need validation.

## How audio moves inside one BETTY

```mermaid
flowchart TB
    adc["ADC data<br/>adc_in"] --> raw["FLEX inputs<br/>and mask"]
    raw -->|Local inputs| mix["system_mixer<br/>Mono strips and routing"]
    raw -->|Local capture| usb["USB audio bridge"]
    usb -->|Local playback| mix
    raw -->|Local contribution| grp["system_group<br/>LINK A and B"]
    raw -->|Standalone| sel["Capture mux"]
    grp -->|Aligned group| sel
    sel --> net["betty_network<br/>NETWORK audio"]
    net -->|Playback| mix
    net -->|Reserved return slots| grp
    grp -->|Aligned slots| mix
    mix --> out["dac_out<br/>FLEX and Main L/R"]
    classDef core fill:#d6f7ec,stroke:#08765c,color:#073e32,stroke-width:2px
    classDef ext fill:#e8eef5,stroke:#68798e,color:#182636
    class raw,mix,usb,grp,sel,net core
    class adc,out ext
```

One converter bridge handles both ADC and DAC data. Capture branches off before channel processing. Changing a fader or EQ does not change those recorded samples. Each box currently computes its own Main L/R. A single processed Main bus for the whole chain remains [open](PHASE-7-RESULTS.md).

| Interface at [`betty_system`](../rtl/top/betty_system.v) | What the present logic exchanges |
| --- | --- |
| Front NETWORK | `rx_data[7:0]` with `rx_valid` and `tx_data[7:0]` with `tx_valid`. Includes preamble and frame checksum. The [test profile](PHASE-6-RESULTS.md) carries audio over IPv4/UDP port 40112. |
| Rear LINK A and B | Each of `link_in` and `link_out` contains A in bits 10–0 and B in bits 21–11. Each 11-bit group carries valid, first, last and eight data bits. [Forwarding](../rtl/betty_link/management/system_group.v) runs A to B and B to A. [Gateway grants](../rtl/betty_link/management/gateway.v) share those lanes. |
| Local USB audio | `usb_in[1:0]` takes playback from the controller. `usb_out[1:0]` sends capture to it. `usb_clk` and `usb_fs` are inputs. Two TDM8 lanes each way carry 12 local positions. Capture pads four spare slots with zero. No USB packets or D+/D− signals reach this [bridge](../rtl/audio_interfaces/audio_bridge.v). |
| Converters | `adc_in[1:0]` and `dac_out[1:0]` share `adc_clk` and `adc_fs`. FLEX slots 1–12 are direction gated. DAC slots 13 and 14 carry fixed Main L/R. |
| Controller | `wr`, `addr`, `data` and `status` access the [registers](INTEGRATION-INTERFACE.md). The separate management byte streams carry one short frame per direction. The [mailbox](PHASE-6-RESULTS.md#scheduling-and-management) accepts 60–256 byte bodies with an 80-byte transmit ceiling in the 72-slot, 192 kHz test. A physical MCU bus, web server and update service are outside this build. |

## Example with the PC on the middle box

```mermaid
flowchart TB
    pc["Computer"]
    pc <-->|NETWORK · group audio| b["BETTY 02<br/>Granted gateway"]
    pc <-->|USB · local audio only| b
    a["BETTY 01"] <-->|LINK B to A| b
    b <-->|LINK B to A| c["BETTY 03"]
    classDef ext fill:#e8eef5,stroke:#68798e,color:#182636
    class pc,a,b,c ext
```

With the group running, a valid PC session and the grant active, BETTY 02 collects aligned slots from both neighbours and itself. The integrated NETWORK frame has **72 positions** for up to six units of twelve. With all three boxes set to eight inputs and four outputs, the PC can receive **24 physical inputs over NETWORK**. Over USB it gets **only the eight local inputs on BETTY 02** within a fixed 12-position capture. The other four USB capture slots are silent. USB audio stays disabled on 01 and 03.

The [gateway test bench](../simulation/system/tb_gateway.v) models link and session state. The integrated FPGA takes both as inputs, `network_up` and `host_session`. The FPGA arbitrates who serves the computer. Detecting the cable and establishing the host session still require external logic. The simulation does not test physical cables, USB enumeration or a network driver.

## Supervisor and FPGA control

Keep sample transport, controller traffic and the physical inhibit separate. The [Phase 9 study](PHASE-9-RESULTS.md#signal-definitions) budgets both a small supervisor interface and a wider management bus. Treat them as separate reservations during the experiment. Neither adapter exists in the current top. Use voltage-compatible buffers where 3.3 V controller signals meet 1.8 V FPGA I/O.

| Proposed connection | Driver → receiver | Use after startup |
| --- | --- | --- |
| `SUP_SCK`, `SUP_CS_N`, `SUP_MOSI` | FPGA → STM32 | FPGA clocks a small supervisor exchange. The STM32 prepares its reply in advance. |
| `SUP_MISO` | STM32 → FPGA | Return health, permissions and queued supervisor messages. This bus cannot recover a stopped FPGA. |
| `HW_MUTE`, `AUDIO_PERMIT` | Independent supervisor logic → FPGA and analog inhibit | Default mute asserted and permit low. The hardware must independently block the drivers and phantom permission during faults. |
| `MGMT_D[7:0]` | STM32 ↔ FPGA, one driver at a time | Byte transfers for register transactions, discovery, meters and management frames. Allow a turnaround interval. |
| `MGMT_CLK`, `MGMT_CS_N`, `MGMT_DIR` | FPGA → STM32-side bridge in this trial | Forwarded clock, transfer selection and direction. Both ends release the data bus on reset. |
| `MGMT_VALID`, `MGMT_READY`, `MGMT_IRQ_N` | Producer → consumer, consumer → producer, FPGA → STM32 | Bound each transfer and report pending work. Verify MCU peripheral support before committing to this bus. |

**First controller experiment.** Prove startup and command round trips on the small SPI bus. The 14-wire bus above is a capacity study. A clocked parallel interface needs a compatible STM32 peripheral or bridge and a proven turnaround protocol. Evaluate measured throughput before committing those pads. Replacing it with an STM32-master bus would change the clock-input budget. Do not bit-bang live network traffic.

### How board controls reach the current Verilog

| Logical port group | Present behaviour and missing connection |
| --- | --- |
| `wr`, `addr[15:0]`, `data[31:0]`, `status[31:0]` | Internal register access, 81 bits. A controller adapter must turn a bus packet into a write pulse or two-clock read. Use [the register map](INTEGRATION-INTERFACE.md). |
| `write`, `last`, `mgmt_byte[7:0]`, `writable` | Controller → Ethernet transmit queue, with space indication returned to the controller. |
| `management`, `mgmt_head[7:0]`, `mgmt_last`, `consume` | Ethernet receive queue → controller, with an explicit consume strobe. Both management streams together use 22 logical bits. |
| `clk`, `rst`, `tick`, `heartbeat` | Synchronous system controls. A clock and reset adapter must generate these from stable sources and validated group timing. |
| `mute`, `audio_ready` | The existing mute gates the digital converter frame. Audio ready indicates mixer completion. Neither proves analog isolation. The proposed external permit is additional. |
| `attached`, `usb_enabled`, `network_up`, `host_session` | USB attach, USB permission, negotiated link and active host state. Carry qualified state through adapters. The actual USB and Ethernet data pins are described above. |

A wired fader command arrives through the front PHY and MAC, enters the management queue and reaches the supervisor for validation. A wireless command reaches the same supervisor via SDIO. Both should use the same command sequence, acknowledgement and state readback. The current mailbox cannot carry ordinary full-size web frames. Expand buffering or provide a bounded transport before offering Ethernet updates or browser access.

## Power, cooling and recovery

| Block | Proposed signals or nets | What must happen |
| --- | --- | --- |
| Rear AC inlet and rocker | Switched AC into an isolated supply, protective earth and chassis bonding | Physical power control. No mains voltage reaches a controller or FPGA pin. The [supply model](../../docs/research/POWER.md) only reserves space. Power, isolation and thermal design remain open. |
| Power supervision | `POWER_GOOD`, `BROWNOUT_N`, `THERM_TRIP_N`, `WATCHDOG_OK` → independent inhibit | Hardware holds mute, disables phantom requests and prevents unsafe switching before FPGA configuration, through faults and as rails fall. |
| Rail groups | FPGA core, auxiliary and I/O banks, 3.3 V controllers, PHY rails, converters, analog supply, phantom, fan and protected USB source | Budget startup and worst simultaneous load. Keep noisy switching returns away from microphone inputs. No production regulator or PSU rating is assigned. |
| Optional fan | Fan supply and ground, `FAN_PWM` from STM32 timer, `FAN_TACH` to timer input | Evaluate the [four-wire fan](../../mechanical/PACKAGING.md#panel-selections) with suitable voltage interfaces. Test stall detection, airflow and audio noise. A fan alarm must work without Wi-Fi. |
| Temperature and rail monitors | `MON_SCL`, `MON_SDA`, `MON_ALERT_N`, protected analog sense inputs | STM32 reads temperatures and power status. Keep critical trip action independent of polling. |
| FPGA boot | Mode straps, `CCLK`, `CFG_DQ[3:0]`, `CFG_CS_N`, `PUDC_B`, `PROGRAM_B`, `INIT_B`, `DONE` | Dedicated configuration flash. Boot a known image, then read live status. DONE alone cannot release audio. |
| Recovery and debugging | Flash ownership request, grant and mux enable, FPGA JTAG, STM32 SWD, C5 UART | Guarantee one flash master at a time. Preserve access if the FPGA never starts. These are service functions, separate from audio transport. |
| Nonvolatile settings | Controller application storage, unit identity, calibration, scene library and C5 web assets | Restore only compatible settings. Clear active grants, solo, playback and phantom requests. Keep a verified fallback after interrupted updates. |

**Power-up sequence.** Start inhibited. Check rails and clocks. Boot the controller and FPGA, verify the image and recover the selected profile. The current FPGA resets to the six-input mask `0x03F`. For the operator's 8/4 standalone default at 96 kHz, write `0x000400FF` to address `0000` before the first sample tick and verify `000D`. Start under mute, confirm physical routing, converter activity, valid scene and group ownership, then release only verified destinations. See [startup and recall](../../docs/decisions/ADR-005.md#remembering-a-setup-after-power-loss).

**Power loss or recovery.** Assert hardware inhibit without waiting for the browser or the next tick. A failed FPGA boot leaves NETWORK unavailable. The proposed USB service path uses the STM32 to validate a replacement image, obtain exclusive flash access, restore and verify it, return the flash to the FPGA and reboot under mute. Retain a rollback image. The [boot study](PHASE-9-RESULTS.md#boot-and-recovery) counts 19,461,304 bytes for two uncompressed FPGA images before metadata. No image was generated for this guide.

## FPGA signal budget

The [signal list](../contracts/board-signals.csv) and [reproducible checks](../contracts/README.md#proposed-board-signals) break out every group in the [bank study](../reports/audit/board.json). The numbers are capacity reservations. No package ball has been chosen on the FPGA. Internal register widths do not transfer directly to board pin counts.

| Bank | Candidate I/O rail | Reserved use | Pads | Extra clock mates held | Unreserved |
| --- | --- | --- | ---: | ---: | ---: |
| 16 | 1.8 V | Converter 6, USB audio 6, supervisor 6, timing 6, diagnostics 4, expansion 8 | 36 | 3 | 11 |
| 15 | 1.8 V | NETWORK 16 and LINK A 16 | 32 | 2 | 16 |
| 13 | 1.8 V | LINK B 16 and management 14 | 30 | 1 | 4 |
| 14 | 1.8 V | Configuration 6 and debug 8 | 14 | 0 | 36 |
| 35 | 1.5 V trial | Optional DDR data 22 and VREF 2 | 24 | 0 | 26 |
| 34 | 1.5 V trial | Optional DDR command 26, clocks 4 and VREF 2 | 32 | 0 | 18 |

**112 positions** for the four base banks. With optional memory, **168 positions** plus six held clock mates leave 111 of 285. Dedicated JTAG, configuration-only connections, supply and ground are outside that count. The two rear RGMII reservations are conditional. The [current top](../contracts/betty-system-v0.1.json) exposes 36 logical ports with 187 bits.

### What the FPGA could control directly

- Use four diagnostic outputs for frame deadline, latched fault, audio ready and gateway ownership. Keep the eight expansion positions unused at startup.
- If deterministic per-channel control is needed, study bank 14 for twelve `FLEX_REQ` signals and twelve `FLEX_FB` inputs. That would consume 24 of its 36 unreserved positions, leaving 12 there. This alternative is excluded from the totals above. Check configuration conflicts, voltage and timing first.
- Keep phantom authorisation, relay drive, voltage checks, knob sampling and cooling with the supervisor and local circuitry. A future FPGA request can coordinate the sample boundary. Independent hardware retains veto authority.

### Checks before a schematic freeze

1. Resolve the connector voltage and magnetics questions. Choose and test the actual preamps, switches, converters, gain controls and clock source.
2. Verify STM32 pin multiplexing, flash, SDIO, USB, simultaneous SAI DMA, level translation and controller traffic in one build. Confirm valid clock and reset states at both ends.
3. Implement the missing FPGA adapters and external timing constraints. Repeat placement, routing, timing, fault injection and multi-unit audio tests. Check physical mute, isolation and recovery separately.
4. Keep [simulation evidence](PHASE-7-RESULTS.md), [open concerns](FPGA-CONCERNS-TRACKER.md) and [physical acceptance tests](../../docs/validation/TEST-PLAN.md) separate.
