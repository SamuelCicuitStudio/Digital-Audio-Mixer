# BETTY BTY-12 · System wiring and signal guide

**[Prototype parts and quantities](#prototype-parts-per-betty) · [Three Ethernet connections](#where-each-cable-goes) · [FPGA wire list](../contracts/board-signals.csv)**

**Start here.** A microphone, a laptop and a phone enter BETTY through different paths. The FPGA moves and mixes samples. The STM32 supervises the physical controls and handles local USB. The ESP32 serves the wireless interface. These are proposed board connections around the [current FPGA](../rtl/top/betty_system.v). No production pinout, PCB or firmware is implied.

| Level | What you want to trace | Open the section |
| --- | --- | --- |
| 1 · System | Which block talks to which, and what travels between them? | [Whole mixer](#whole-mixer) · [Three boxes](#example-with-the-pc-on-the-middle-box) |
| 2 · Analog audio | What is inside one assignable channel? Where do switching, preamp and 48 V controls go? | [FLEX 01–12](#one-flex-socket) · [Changing direction](#turning-flex-09-from-an-output-into-a-microphone-input) |
| 2 · Monitoring | Which signal does the physical knob change? | [Main, AUX, PHONES and LEVEL](#main-aux-phones-and-level) · [Six live monitors](#six-musicians-and-a-recording-computer) |
| 3 · Digital audio | How do the converter lanes, clocks and mixer fit together? | [Converters and clocks](#converter-wiring-and-clocks) · [Inside the FPGA](#how-audio-moves-inside-one-betty) |
| 3 · External ports | Which chips connect to each cable? | [Overview](#where-each-cable-goes) · [NETWORK](#front-network-electrical-connections) · [LINK A and B](#rear-link-connections) · [USB-C](#front-usb-c-electrical-connections) |
| 3 · Control | How does a fader move reach the FPGA? | [Wi-Fi and SDIO](#controller-to-wi-fi-connection) · [STM32 to FPGA](#supervisor-and-fpga-control) |
| 4 · Support | What happens on power-up, overheating or a failed update? | [Power, fan and boot](#power-cooling-and-recovery) |
| 4 · Signal allocation | How many FPGA wires are used? Which resources are still available? | [Bank budget](#fpga-signal-budget) · [One or two FPGAs](#should-a-second-fpga-handle-communications) · [Detailed signal list](../contracts/board-signals.csv) · [Current Verilog ports](../contracts/README.md) |

## Prototype parts per BETTY

**Use three [Texas Instruments DP83867IRRGZR](https://www.ti.com/product/DP83867IR/part-details/DP83867IRRGZR) Gigabit copper PHYs.** One serves the front computer port. The other two serve the neighbours on LINK A and LINK B independently. Each has its own 1.8 V RGMII connection to the FPGA. USB uses the PHY inside the STM32.

These are the parts to draw and evaluate on the first prototype. The labels below identify each chip throughout this guide. Final footprints and production approval depend on the tests in [Hardware requirements](HARDWARE-REQUIREMENTS.md).

| Block | Quantity and exact part | Where it connects |
| --- | --- | --- |
| Audio processing | 1 × AMD **XC7A200T-2FBG484I** | [FPGA target](PHASE-9-RESULTS.md) for the twelve strips, mix, routing, front MAC and both LINK paths |
| Front NETWORK · U_NET | 1 × TI **DP83867IRRGZR** | [Bank 15 → front NE8FBH-M-Gb](#front-network-electrical-connections) → PC or Gigabit switch |
| Rear LINK A · U_LA | 1 × TI **DP83867IRRGZR** | [Bank 15 → rear NE8FDH-M-Gb](#rear-link-connections) → previous BETTY's B |
| Rear LINK B · U_LB | 1 × TI **DP83867IRRGZR** | [Bank 13 → rear NE8FDH-M-Gb](#rear-link-connections) → next BETTY's A |
| Control, USB audio and recovery | 1 × ST **STM32H7S3L8H6** | [USB 2.0 High Speed device](#front-usb-c-electrical-connections), two SAI blocks, supervisory control and SDMMC1 |
| USB power negotiation | 1 × TI [**TPS25751DREFR**](https://www.ti.com/product/TPS25751/part-details/TPS25751DREFR) | CC1, CC2 and protected VBUS path. The STM32 handles D+ and D− |
| USB audio logic levels | 1 × TI [**SN74AXC4T774**](https://www.ti.com/lit/ds/symlink/sn74axc4t774.pdf) | [Four TDM data lines](#the-six-fpga-connections-for-usb-audio) between 3.3 V and 1.8 V. Separate clock fanout |
| Wireless control | 1 × Espressif [**ESP32-C5-MINI-1U-N4**](https://documentation.espressif.com/esp32-c5-mini-1_mini-1u_datasheet_en.pdf#page=4) | [Four-bit SDIO](#controller-to-wi-fi-connection), 4 MiB flash, no PSRAM and one external dual-band antenna |
| FLEX input conversion | 2 × Cirrus Logic [**CS5308P-DN**](https://statics.cirrus.com/pubs/proDatasheet/CS5308P_Datasheet.pdf#page=93) | [Two eight-channel ADCs](#converter-wiring-and-clocks), twelve positions used |
| FLEX and Main conversion | 2 × Cirrus Logic [**CS4308P-DN**](https://statics.cirrus.com/pubs/proDatasheet/CS4308P_DS1317A3.pdf#page=73) | [Two eight-channel DACs](#converter-wiring-and-clocks), fourteen positions used |
| Headphone LEVEL | 1 × Alps Alpine **RK09K1130A5R** | [Knob → STM32 ADC](#main-aux-phones-and-level) → stereo headphone level |

**Still open.** The mic preamp and gain range, analog switch isolation, P48 switching and sensing, line drivers, headphone amplifier, clock generator, configuration memory and power circuitry need separate electrical decisions. The ADCs alone provide neither microphone gain nor phantom power. See the [panel parts](../../mechanical/PACKAGING.md#panel-selections) and [per-socket signals](#front-end-control-signals).

## Whole mixer

The three overview drawings use green for audio, blue for controllers and amber for the independent inhibit. The cable diagrams below use a separate key for implementation status.

### The analog signal chain

**Prototype proposal** · Each converter bank serves the same twelve assignable positions. The two Main outputs have dedicated DAC slots.

```mermaid
---
config:
  flowchart:
    curve: step
---
flowchart TB
    A["12 FLEX sockets<br/>XLR or TRS"] <--> B["Analog front end ×12<br/>One direction per socket"]
    B <--> C["2 × CS5308P ADC<br/>2 × CS4308P DAC"]
    C <--> D["TDM to FPGA<br/>Mixer and routing"]
    C --> E["Main L/R<br/>and PHONES"]
    classDef audio fill:#d6f7ec,stroke:#08765c,color:#073e32
    class B,C,D,E audio
```

### Supervision and inhibit

**Prototype proposal** · The STM32 requests changes. The independent inhibit can mute the output stages when power or control is unreliable.

```mermaid
---
config:
  flowchart:
    curve: step
---
flowchart TB
    A["STM32 supervisor<br/>Gain and selection"] <--> B["FLEX switching<br/>and readback"]
    C["Inhibit<br/>Power and faults"] --> B
    C --> D["Main and PHONES<br/>Output mute"]
    classDef audio fill:#d6f7ec,stroke:#08765c,color:#073e32
    classDef cpu fill:#e0eaff,stroke:#3453ab,color:#102759
    classDef guard fill:#fff1cf,stroke:#ad6604,color:#633807
    class B,D audio
    class A cpu
    class C guard
```

### Controllers and audio interfaces

**Prototype proposal** · Each NETWORK and LINK port has its own DP83867IRRGZR PHY. The STM32 handles USB and supervision. The ESP32 serves the web interface.

```mermaid
---
config:
  flowchart:
    curve: step
---
flowchart TB
    A["NETWORK<br/>One PHY"] <--> C["XC7A200T FPGA<br/>Three RGMII adapters"]
    B["LINK A and B<br/>Two PHYs"] <--> C
    C <-->|Local TDM and control| D["STM32H7S3L8H6"]
    D <--> E["USB-C<br/>USB 2.0 HS device"]
    D <--> F["SDIO to ESP32-C5<br/>Wi-Fi hotspot"]
    classDef audio fill:#d6f7ec,stroke:#08765c,color:#073e32
    classDef cpu fill:#e0eaff,stroke:#3453ab,color:#102759
    class C audio
    class D,F cpu
```

| Example | Signal path | Result |
| --- | --- | --- |
| Record FLEX 03 | Mic → preamp → ADC → FPGA raw slot 03 → USB controller or NETWORK | The fader and EQ leave raw recording unchanged. |
| Raise a vocal in a wedge | Phone → C5 → STM32 → FPGA send gain → assigned FLEX DAC → line driver | This changes the selected AUX mix. The monitor needs suitable external amplification. |
| Change physical gain | Phone → C5 → STM32 → analog gain control | The ADC level changes. This reaches both the recording and the mix. |
| Turn the headphone knob | Potentiometer → STM32 analog input → headphone gain | Both ears change together. The PA and recordings keep their levels. |

**How to read the signal names.** Lowercase names such as `adc_in` match Verilog. Uppercase names such as `P48_REQ[n]` describe proposed board signals. A suffix `_N` means active low. Index `n` is the front-panel socket 01–12. A request, a measured condition and an FPGA pin are different things. A serial control transaction can set twelve independent bits.

## One FLEX socket

Repeat this cell for all twelve [NCJ6FA-H sockets](../../docs/architecture/PRODUCT-CONCEPT.md#cables-for-the-ncj6fa-h). Each socket accepts one plug in one direction. The operator default uses 01–08 as inputs and 09–12 as outputs. Any of the 4,096 direction masks is possible in the digital model. A physical role change also needs a safe analog switching circuit.

### FLEX in input mode

**Prototype proposal** · Select either the XLR or the 6.35 mm jack. Phantom power is available only on the compatible microphone path.

```mermaid
---
config:
  flowchart:
    curve: step
---
flowchart TB
    A["XLR contacts<br/>Microphone or line"] --> C["Contact selection<br/>and isolation"]
    B["6.35 mm TRS<br/>Line input"] --> C
    C --> D["Mic preamp or line receiver"]
    D --> E["ADC channel n"]
```

### FLEX in output mode

**Prototype proposal** · The output driver stays muted while the selector changes direction. The input circuit must be isolated.

```mermaid
---
config:
  flowchart:
    curve: step
---
flowchart TB
    A["DAC channel n"] --> B["Muted balanced line driver"]
    B --> C["Break-before-make selector"]
    C --> D["Selected XLR or TRS contacts"]
```

### FLEX switching and phantom power

**Prototype proposal** · The supervisor also sets preamp gain. Driver readback lets it check the contact state before releasing mute.

```mermaid
---
config:
  flowchart:
    curve: step
---
flowchart TB
    A["STM32"] <-->|Commands and readback| B["Local drivers and interlocks"]
    B --> C["Role selector<br/>and driver mute"]
    B --> D["Protected P48 switch<br/>Mic XLR only"]
```

The paths through the contact selector are mutually exclusive. The drawings show the switching functions. MAIN uses [solid-state TRS switches](../../hardware/MAIN-POWER-REVIEW.md#solid-state-flex-switching) with separate mode and enable requests. Both balanced conductors must follow the selected path. The shield and chassis treatment needs its own review.

### Front-end control signals

| Proposed signal per socket | Source → destination | Reset or fault state |
| --- | --- | --- |
| `CONTACT_SEL[n]` | STM32 → control latch → XLR/TRS path selector | Keep both paths disconnected until the contact choice is verified. |
| `IN_CONNECT[n]`, `OUT_CONNECT[n]` | STM32 → interlocked switch drivers | Both off. Reject both-on commands in hardware. Open the old path and verify isolation before closing the new path. |
| `IN_FB[n]`, `OUT_FB[n]` | Contact or path sensing → supervisor | Unknown feedback holds mute. Reading a command latch cannot prove which path is conducting. |
| `PRE_GAIN[n]`, `LINE_MODE[n]` | STM32 → preamp control register or gain element | Start at a known low gain under mute. Validate the gain range against the chosen analog circuit. |
| `P48_REQ[n]` | STM32 → independent interlock → protected phantom switch | Off at boot, during recall, on line inputs, on TRS, on outputs and on fault. Require explicit mic enable. |
| `P48_PRESENT[n]`, `EXT_VOLT[n]` | Protected voltage sensing → supervisor | Hold isolated until residual or externally applied voltage is verified safe. |
| `OUT_MUTE[n]`, `DRV_FAULT[n]` | Inhibit logic → driver, fault detector → supervisor | Muted until the direction, clock and signal path agree. |
| `PLUG_TYPE[n]` if measurable | Independent plug detection → supervisor | Unknown blocks phantom. The selected connector alone does not establish reliable plug detection. |

**C1 update.** [MAIN sheet 55](../../hardware/studio/MAIN/handoff/BETTY-MAIN.pdf#page=55) uses U82 on the STM32 I²C bus for twelve P48 requests. The twelve local P48 feeds occupy the corresponding Flex01–12 sheets. The independent voltage and discharge feedback in the table are still requirements. Keep physical phantom disabled. The [mono headphone study](../experiments/aux_phones/README.md) reuses existing playback words without altering the pin map. The [power bay](../../mechanical/board-fit.html#bay) is outside digital control.

**Proposed local wiring.** Use STM32-controlled serial expanders or latches near the analog circuits. Reserve `AFE_SCK`, `AFE_MOSI`, `AFE_MISO`, `AFE_CS_N`, `AFE_LATCH`, `AFE_OE_N` and `AFE_FAULT_N` as functional connections. Use staged writes and a separate output-enable inhibit to avoid switching while shifting data. Separate chip selects or buses may be needed for gain ICs, converters and monitors. For scale, two connect requests, one mute and one phantom request per socket already represent **48 control bits** before gain, selection and feedback. The expander approach keeps those bits local. No FPGA output directly powers a switch, fan or phantom circuit.

**Open connector check.** [Neutrik lists the NCJ6FA-H below 50 V](https://www.neutrik.com/en/product/ncj6fa-h). The [Schoeps P48 reference](https://schoeps.de/fileadmin/user_upload/user_upload/Downloads/Bedienungsanleitungen/Schoeps_Manual_V4_U_DE_1388740809.pdf#page=15) includes open-circuit operation up to 52 V. Resolve the connector rating, protection, plug identification and discharge sensing before enabling physical phantom. See [voltage review](../../docs/research/POWER.md#connector-voltage-review).

### Turning FLEX 09 from an output into a microphone input

1. The operator selects FLEX 09 on the intended unit. The supervisor validates the new routes and the physical cable change. Keep phantom disabled.
2. With the 8/4 profile running, change only bit 8 in the requested direction mask from `0x0FF` to `0x1FF`. Preserve the sample-rate and group bits. The FPGA fades that path down for 32 ticks and queues a muted frame.
3. Wait for state 3. The supervisor must inhibit the physical output, verify the old audio has drained, check voltage and confirm isolation. Only then acknowledge the current transaction with `0x51`.
4. Prepare the isolated input and verify the new route. In state 4 acknowledge readiness with `0xA2` and the same token. Check the applied mask and return from mute. A separate verified request is required for phantom.
5. If the clock stops, the transaction expires or feedback disagrees, retain the inhibit and require recovery. The [implemented FLEX guard](INTEGRATION-INTERFACE.md#changing-flex-direction-while-powered) handles the digital ramp and tokens. It cannot measure voltage or switch conduction.

## Main, AUX, PHONES and LEVEL

### Main and headphones

**Prototype proposal** · The LEVEL knob changes headphone volume. It leaves the fixed Main XLR level alone.

```mermaid
---
config:
  flowchart:
    curve: step
---
flowchart TB
    A["Main L/R<br/>DAC slots 13 and 14"] --> B["Buffered stereo feed"]
    B --> C["Balanced drivers<br/>Two fixed XLRs"]
    F["Cue L/R<br/>DAC slots 15 and 16"] --> G["Separate reconstruction"]
    G --> D["Headphone amplifier<br/>Independent mute"]
    D --> E["PHONES<br/>6.35 mm TRS"]
```

### Headphone level control

**Prototype proposal** · The controller filters the knob reading and ramps the gain of both headphone channels together.

```mermaid
---
config:
  flowchart:
    curve: step
---
flowchart TB
    A["LEVEL<br/>10 kΩ pot"] -->|HP_LEVEL_ADC| B["STM32 ADC<br/>Filter and ramp"]
    B -->|SPI1| C["FPGA cue gain<br/>0x0D00"]
```

### Output levels and signal names

- **Main.** `MAIN_L+/−` and `MAIN_R+/−` are balanced analog outputs on the two fixed [NC3MAH sockets](../../mechanical/PACKAGING.md#panel-selections). Use a hardware `MAIN_MUTE` and a verified PA assignment. The group target is one Main L/R. Present RTL still computes a pair per box. Never assume all PA drivers should open when connecting a chain.
- **PHONES.** [U33 OUT7/8](LIVE-C1.md#main-schematic-handoff) feed U244/U245 and stereo amplifier U243. Tip carries left, ring carries right and sleeve carries the return. U82 P16 requests audio through U246. U43 can veto both outputs. Require a silent start and verify independent muting and fault behavior.
- **LEVEL.** The [Alps RK09K1130A5R](https://tech.alpsalpine.com/e/products/detail/RK09K1130A5R/) is a single 10 kΩ position control. Proposed connections are reference, analog return and filtered wiper to a spare STM32 ADC channel. Map position to a ramped stereo gain command. Bias an open wiper toward minimum, start muted and test the failure behaviour. This uses **zero FPGA pins**. Validate ADC settling, channel tracking and noise. The amplifier and gain interface remain open.
- **AUX.** Route each monitor mix to a FLEX output. Its level belongs to that mix. No separate wireless monitor receiver or display is allocated. The [single STATUS lamp](../../docs/architecture/HOST-TRANSPORT.md#front-status-lamp) belongs to STM32. See the [proposed PCIe bank](../../docs/architecture/HOST-TRANSPORT.md#fpga-and-clock-work) before revising C1 pin contracts.

## Six musicians and a recording computer

Set FLEX 01–06 to inputs and FLEX 07–12 to six balanced line outputs. Assign a **separate mono AUX bus** to each output. Each musician can hear a different mix of all six inputs. Using two outputs per listener allows three stereo feeds instead. Main L/R has its own two XLRs. The separate PHONES path is intended for Main or a private cue. The engineer changes levels from the control app. The FPGA carries the live samples.

### Six independent stage mixes

**Example patch** · This example assigns six inputs and six outputs. The fixed Main pair is additional.

```mermaid
---
config:
  flowchart:
    curve: step
---
flowchart TB
    A["FLEX 01–06<br/>Six sources"] --> B["ADC and FPGA<br/>Local mixing"]
    B --> C["AUX 1–6<br/>Six mixes"]
    B --> D["House mix<br/>Main L/R"]
    B --> F["Engineer cue<br/>PHONES"]
    C --> E["FLEX 07–12<br/>Wired monitors"]
```

### Recording a six-piece band

**Example patch** · Turn off DAW track monitoring for the local mix. Add a cue or a wet effect only where the musician or the audience needs it.

```mermaid
---
config:
  flowchart:
    curve: step
---
flowchart TB
    A["Six pre-strip inputs"] --> B["STM32 USB audio<br/>Six raw tracks"]
    B --> C["Recording PC"]
    C -.-> D["Optional USB playback<br/>Assign each return"]
    D -.-> E["Selected AUXes"]
    D -.-> F["Optional Main L/R"]
```

### Soundcheck and recording setup

**At soundcheck.** Select AUX 1 for the singer and raise the vocal and keys sends. Switch to AUX 2 for the drummer and raise the bass and click. Use independent pre-fader sends so a house fader move leaves those levels alone. Physical preamp changes still affect every copy. Use powered monitors or suitable headphone amplifiers on the line outputs. Keep click out of Main.

**For recording.** Keep the [twelve-position local USB layout](FPGA-INTERFACES.md#local-usb-admission). Record channels 1–6. Capture positions 7–12 carry zeros in this patch. These tracks contain the individual inputs, before EQ and AUX mixing. Six monitor outputs do not consume six USB returns or create six recorded AUX stems. A recording of Main or of each monitor feed would need different capture routing.

**Stage test.** At 48 and 96 kHz the [FPGA test](FPGA-INTERFACES.md#six-inputs-and-six-aux-outputs) passed in [Icarus and Verilator](../reports/audit/local-duplex.txt). One scene mixed six USB returns with six local inputs. A second kept six local monitor feeds and Main L/R running through a simulated USB disconnect. A processed pre-fader preset needs its own coefficient and listening checks. The local analog target is [250 µs at 96 kHz](../../docs/architecture/LATENCY-BUDGET.md). Actual converter, USB and monitoring delays remain unmeasured.

**For live software.** With local monitoring, turn off track monitoring in the DAW. For a PC reverb, return just the wet effect into selected buses. For a PC amp simulator replacing the dry sound, remove the parallel dry send where that processed signal is wanted. The PC path adds buffers, driver scheduling and plug-in delay. With one 64-sample block in each direction at 96 kHz, those two blocks alone account for 1.33 ms. Measure the actual round trip. Keep a local fallback scene and exclude playback from its own recording path.

**Why USB 2.0 High Speed.** At 96 kHz with 24-bit audio in 32-bit containers, six recorded and six returned channels total 36.864 Mbit/s. The proposed stable 12 + 12 stream uses 73.728 Mbit/s before overhead, even with silent channels. The [packet model](FPGA-INTERFACES.md#local-usb-admission) peaks at 624 bytes per direction per 125 µs interval. Keep USB-C, [High Speed UAC2](../../docs/decisions/ADR-004.md) and the integrated STM32 PHY. Revisit SuperSpeed if the USB channel requirement grows or measurements establish a bus limit. SuperSpeed would require a different device interface and extra board routing.

For comparison, [Allen & Heath SQ](https://support.allen-heath.com/hc/en-gb/articles/4402940155793-SQ-Understanding-SQ-USB-recording-and-playback) provides a 32 × 32 computer interface over USB 2.0. [Ableton's monitoring guide](https://help.ableton.com/hc/en-us/articles/360011924559-How-to-reduce-latency-while-monitoring) describes the parallel mixer and recording setup. [Focusrite explains](https://support.focusrite.com/hc/en-gb/articles/208095469-Why-are-Focusrite-interfaces-USB-2-0-not-USB-3-0) why extra USB bandwidth alone does not shorten the round trip on its interfaces.

## Converter wiring and clocks

Use **U_ADC0 and U_ADC1 (CS5308P-DN)** for inputs and **U_DAC0 and U_DAC1 (CS4308P-DN)** for outputs. Give each converter its own data wire. Use 1.8 V digital I/O to match bank 16. Drive all four as clock followers from the same audio timing source.

| Converter pin | FPGA data pin | Slots 0–3 | Slots 4–5 | Slots 6–7 |
| --- | --- | --- | --- | --- |
| U_ADC0 `ASP_DOUT1` | → `adc_in[0]` | FLEX 01–04 | FLEX 05–06 | FLEX 07–08 |
| U_ADC1 `ASP_DOUT1` | → `adc_in[1]` | FLEX 09–12 | Ignore | Ignore |
| U_DAC0 `ASP_DIN1` | ← `dac_out[0]` | FLEX 01–04 | FLEX 05–06 | FLEX 07–08 |
| U_DAC1 `ASP_DIN1` | ← `dac_out[1]` | FLEX 09–12 | **Main L, Main R** | Send zeros |

Use 8 slots × 32 bits. The [ADC format](https://statics.cirrus.com/pubs/proDatasheet/CS5308P_Datasheet.pdf#page=33) and [DAC format](https://statics.cirrus.com/pubs/proDatasheet/CS4308P_DS1317A3.pdf#page=29) place the first MSB on the second rising BCLK edge after frame sync rises. Check this against the [one-bit offset in the FPGA](../rtl/audio_interfaces/audio_bridge.v). The FPGA keeps the top 24 bits and pads outgoing words with eight zeros. Test low-level signals and truncation noise.

**Rate limit for this choice.** BCLK is 12.288 MHz at 48 kHz and 24.576 MHz at 96 kHz. The latter is the specified maximum in secondary mode at 1.8 V for the [ADC](https://statics.cirrus.com/pubs/proDatasheet/CS5308P_Datasheet.pdf#page=13) and [DAC](https://statics.cirrus.com/pubs/proDatasheet/CS4308P_DS1317A3.pdf#page=13). Check tolerance, edge placement, duty cycle, loading and hold time. At 192 kHz this wiring needs 49.152 MHz. A two-lane 192 kHz simulation cannot qualify these parts in this mode. More lanes would need a new FPGA budget. Confirm control addressing for four devices, startup muting, analog full scale, filter delay and noise before freezing the converters.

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

**The front NETWORK port has an Ethernet MAC in the FPGA. The two rear LINK ports have their own BETTY protocol.** All three use RJ45 sockets in the enclosure design. Only NETWORK is for a computer or LAN switch. For local computer audio, follow the [USB-C path](#usb-audio-from-connector-to-fpga).

The MAC builds and checks Ethernet frames. A PHY is the chip that sends and receives the electrical signals on the cable. The current FPGA stops at a byte interface. Connecting an Ethernet PHY still requires an FPGA adapter for the PHY signals and clocks.

In the cable and controller diagrams, solid green boxes show logic in [revision T](../reports/implementation/S028T-regression.json). Dashed amber boxes mark missing interfaces. Grey boxes show equipment or connections outside the FPGA. Arrows show data flow, independent of physical pin count.

### Front NETWORK to FPGA

**Interface study** · The front jack serves the PC or a network switch. The adapter must cross the PHY clock boundary.

```mermaid
---
config:
  flowchart:
    curve: step
---
flowchart TB
    A["Front NETWORK<br/>PC or switch"] <--> B["NE8FBH-M-Gb and U_NET<br/>DP83867IRRGZR"]
    B <--> C["RGMII and clock crossing"]
    C <-->|Ethernet bytes| D["betty_network<br/>MAC and UDP audio"]
    classDef core fill:#d6f7ec,stroke:#08765c,color:#073e32,stroke-width:2px
    classDef gap fill:#fff1cf,stroke:#ad6604,color:#633807,stroke-dasharray:5 3,stroke-width:2px
    classDef ext fill:#e8eef5,stroke:#68798e,color:#182636
    class D core
    class C gap
    class A,B ext
```

### Rear LINK A and LINK B

**Interface study** · The two rear NE8FDH-M-Gb jacks face adjacent BETTY units. Each needs its own PHY and framing adapter.

```mermaid
---
config:
  flowchart:
    curve: step
---
flowchart TB
    A["Previous box B<br/>to rear LINK A"] <--> C["U_LA<br/>DP83867IRRGZR"]
    B["Next box A<br/>to rear LINK B"] <--> D["U_LB<br/>DP83867IRRGZR"]
    C <--> E["A framing<br/>and RGMII"]
    D <--> F["B framing<br/>and RGMII"]
    E <--> G["system_group<br/>BETTY-Link and grant"]
    F <--> G
    classDef core fill:#d6f7ec,stroke:#08765c,color:#073e32,stroke-width:2px
    classDef gap fill:#fff1cf,stroke:#ad6604,color:#633807,stroke-dasharray:5 3,stroke-width:2px
    classDef ext fill:#e8eef5,stroke:#68798e,color:#182636
    class G core
    class E,F gap
    class A,B,C,D ext
```

### Supervisor commands and status

**Interface study** · The same STM32 handles the front USB peripheral. Its control traffic needs a bus adapter separate from the serial audio lines.

```mermaid
---
config:
  flowchart:
    curve: step
---
flowchart TB
    A["STM32 supervisor"] <--> B["Controller bus adapter"]
    B <--> C["betty_network<br/>Management queue"]
    B <--> D["FPGA registers<br/>Settings and status"]
    classDef core fill:#d6f7ec,stroke:#08765c,color:#073e32,stroke-width:2px
    classDef gap fill:#fff1cf,stroke:#ad6604,color:#633807,stroke-dasharray:5 3,stroke-width:2px
    classDef ext fill:#e8eef5,stroke:#68798e,color:#182636
    class C,D core
    class B gap
    class A ext
```

### Prototype interface responsibilities

One STM32H7S3L8H6 handles both USB and supervision in this proposal. The FPGA only sees local audio, management bytes and register transactions. NETWORK audio goes straight to the FPGA without passing through the MCU. No Wi-Fi or web server is implemented here.

**Can we wire a Gigabit PHY to this build today?** No. The [MAC receiver](../rtl/ethernet/mac_rx.v) and [transmitter](../rtl/ethernet/mac_tx.v) each move one byte per core clock. At the 125 MHz target that represents 1 Gbit/s in each direction. Both use the same internal clock in simulation. The top has no PHY receive clock, forwarded transmit clock, RGMII data pins, MDC or MDIO. The [16 positions per port](PHASE-9-RESULTS.md#bank-capacity) are a space reservation. The [board proposal](../../docs/architecture/BOARD-HANDOFF.md) assigns candidate balls for the future adapters.

**Why three Ethernet PHYs?** All three cables must work simultaneously. Each DP83867IRRGZR drives one cable. The rear adapters transport [BETTY-Link records](BETTY-LINK-PROTOCOL.md) independently. The front MAC never forwards ordinary LAN frames to the rear sockets.

See the [twelve-channel simulation](FPGA-INTERFACES.md#local-usb-admission) for the local recording and playback checks. The [gateway example](#example-with-the-pc-on-the-middle-box) shows both PC connections in a chain.

## Front NETWORK electrical connections

**Prototype choice for NETWORK** · [TI DP83867IRRGZR](https://www.ti.com/lit/ds/symlink/dp83867ir.pdf#page=5), 48-pin RGZ VQFN. Use the existing FPGA Ethernet MAC. The PHY converts the short digital PCB bus to four bidirectional copper pairs. There is one MAC on this PHY. The STM32 can process management packets forwarded by the FPGA. Its own [10/100 Ethernet MAC](https://www.st.com/resource/en/datasheet/stm32h7s3l8.pdf#page=75) stays unused.

### From Ethernet bytes to copper

**Interface study** · NETWORK carries traffic in both directions. Four differential MDI pairs connect the PHY to the transformer jack.

```mermaid
---
config:
  flowchart:
    curve: step
---
flowchart TB
    A["betty_network<br/>8-bit TX and RX streams"] <-->|One byte per clock| B["RGMII adapter to build<br/>DDR pins and receive FIFO"]
    B <--> C["TI DP83867IRRGZR<br/>Gigabit copper PHY"]
    C <-->|Four MDI pairs| D["Neutrik NE8FBH-M-Gb<br/>Integrated transformers"]
    D <--> E["PC or Gigabit switch"]
    classDef core fill:#d6f7ec,stroke:#08765c,color:#073e32,stroke-width:2px
    classDef gap fill:#fff1cf,stroke:#ad6604,color:#633807,stroke-dasharray:5 3,stroke-width:2px
    classDef ext fill:#e8eef5,stroke:#68798e,color:#182636
    class A core
    class B gap
    class C,D,E ext
```

### RGMII transmit and receive

**Interface study** · The two directions have separate clocks. The management signals MDC, MDIO, RESET_N and INT are listed with their directions below.

```mermaid
---
config:
  flowchart:
    curve: step
---
flowchart TB
    A["FPGA transmit pins"] --> B["TXD 0–3<br/>TX_CTRL<br/>GTX_CLK"]
    B --> C["PHY transmit input"]
    D["PHY receive output"] --> E["RXD 0–3<br/>RX_CTRL<br/>RX_CLK"]
    E --> F["FPGA receive pins"]
    classDef gap fill:#fff1cf,stroke:#ad6604,color:#633807,stroke-dasharray:5 3,stroke-width:2px
    classDef ext fill:#e8eef5,stroke:#68798e,color:#182636
    class A,F gap
    class C,D ext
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

- **Reference and power.** [MAIN pages 44–46](../../hardware/studio/MAIN/handoff/BETTY-MAIN.pdf#page=44) connect Y2–Y4 to XI (15) at 25 MHz and 1.8 V. XO (14) stays open. U20–U22 use 1V0_PHY, 2V5 and separate 1V8 VDDIO. Leave VDDA1P8 pins 13 and 48 open per [TI figure 9-7](https://www.ti.com/lit/ds/symlink/dp83867ir.pdf#page=120). The FPGA supplies the 125 MHz transmit clock in the target design.
- **Startup.** The routed proof holds NET_RESET_N, LA_RESET_N and LB_RESET_N low. Keep RX_CTRL, RX_D0 and RX_D2 high impedance without FPGA pulls. [R603–R614](../../hardware/REVIEW.md#ethernet-startup) select mode 3 and address 0 on three independent MDIO buses. Allow at least 1 µs of stable XI during reset. Begin the management preamble only after both 200 ms from power-up and 195 µs from reset release per [TI sections 6.6–6.8](https://www.ti.com/lit/ds/symlink/dp83867ir.pdf#page=13).
- **Audio eligibility.** Read the PHY ID, straps, timing registers and link status over MDIO. Require 1000BASE-T full duplex. A live cable establishes `network_up` only. A verified PC session supplies `host_session` separately. The rear expansion links cannot grant a PC session.
- **Timing trial.** Start with PHY delay enabled in both directions via RGMIICTL `0x0032` bits 1 and 0. Try 2 ns each via [RGMIIDCTL](https://www.ti.com/lit/ds/symlink/dp83867ir.pdf#page=88) low byte `0x77`. Avoid adding the same delay again in the FPGA or PCB. Verify register readback, board skew, input/output timing constraints and setup/hold over operating corners before accepting the delays.
- **Cable side.** Route four 100 Ω differential pairs from TI pins A (1/2), B (4/5), C (7/8), D (10/11), positive first, to the matching transformer windings. The [NE8FBH-M-Gb](https://www.neutrik.com/en/product/ne8fbh-m-gb) already includes magnetics. Fit only one transformer stage. [TI Figure 9-2](https://www.ti.com/lit/ds/symlink/dp83867ir.pdf#page=115) requires individually isolated, capacitively grounded PHY-side centre taps. The [Neutrik mechanical drawing](https://www.neutrik.com/media/16786/download/20003659_-_NE8FBH-M-GB.pdf?v=2) alone cannot confirm this. Verify the internal circuit, winding polarity and contact mapping before approving the jack. No PoE.

## Rear LINK connections

For the first prototype, use **two more DP83867IRRGZR PHYs** and two [NE8FDH-M-Gb](https://www.neutrik.com/en/product/ne8fdh-m-gb) jacks with integrated magnetics. Connect B to the next A. These are dedicated point-to-point BETTY ports. Plug a computer or switch into NETWORK only.

| Path from this FPGA | Logic inside `system_group` | Board signals | Copper side |
| --- | --- | --- | --- |
| LINK A · bank 15 | `ingress[10:0]`, `egress[10:0]` | `LA_*` ↔ U_LA | Four pairs ↔ jack A ↔ previous B |
| LINK B · bank 13 | `ingress[21:11]`, `egress[21:11]` | `LB_*` ↔ U_LB | Four pairs ↔ jack B ↔ next A |

Each [11-bit interface](../rtl/betty_link/management/system_group.v) carries valid, first, last and eight data bits. A new adapter must wrap each record in a private Layer 2 frame, schedule transmission, check received framing and FCS, cross clock domains and supply a valid record or an erasure. The PHY handles the copper signalling. It cannot perform this conversion or elect the computer gateway.

**Repeat the same physical circuit three times.** Apply the [RGZ pin table](#the-16-fpga-connections-to-the-front-phy) with the appropriate prefix. For example, pin 32 on U_NET drives `NET_RX_CLK`, pin 32 on U_LA drives `LA_RX_CLK`, and pin 32 on U_LB drives `LB_RX_CLK`. Keep all three recovered clocks separate. Provide each chip with an appropriate 25 MHz reference input, local bias, decoupling, straps and its own reset, interrupt, MDC and MDIO. A dedicated management bus per PHY allows repeating the strap address. Read back each ID, link mode and delay configuration individually. Confirm centre-tap compatibility on both Neutrik jack types before PCB release.

**Count per box.** Three ports × (12 RGMII + 4 control) = **48 FPGA signals**. Bank 15 takes 32 and bank 13 takes 16 for these ports. The twelve copper pairs terminate at the PHYs. They consume no FPGA pins. See the [signal list](../contracts/board-signals.csv).

### Can the rear PHYs meet the LINK deadline?

The [ideal byte-stream test](BETTY-LINK-PROTOCOL.md#measured-transport-window) tolerated 134 additional 125 MHz clocks per hop for audio, or **1,072 ns**. Use the following estimate to decide what to measure first.

| One direction across one cable | Time | Basis |
| --- | ---: | --- |
| Transmitting PHY · RGMII to copper | 88 ns | [TI nominal 1000BASE-T figure](https://www.ti.com/lit/ds/symlink/dp83867ir.pdf#page=14) |
| Receiving PHY · copper to RGMII | 288 ns | Same table, nominal |
| Remaining after both PHYs | 696 ns | 1,072 − 88 − 288 |
| Example leading Ethernet bytes | 176 ns | 8 preamble/SFD + 14 untagged header bytes at 8 ns each, if sent after dispatch |
| Remaining in this example | **520 ns** | Must also cover cable, skew, buffering, adapter logic, integrity checks, variation and margin |

These figures are an estimate. [TI describes latency changes after a new link](https://www.ti.com/lit/ds/symlink/dp83867ir.pdf#page=26). A full 325-byte store-and-forward wait alone costs 2,600 ns. Test streaming reception with a final validity check before use. Confirm how to suppress an otherwise valid inner record on a bad outer FCS. Measure both directions through reconnects, phase changes and five hops, including the separate grant window. If the delay budget fails, revise the schedule or physical interface before releasing the design.

## Front USB-C electrical connections

**Prototype choice for USB** · [STM32H7S3L8H6](https://www.st.com/en/microcontrollers-microprocessors/stm32h7s3l8.html), TFBGA225. Its [OTG_HS peripheral includes the 480 Mbit/s USB 2.0 PHY](https://www.st.com/resource/en/datasheet/stm32h7s3l8.pdf#page=74). Configure it as a device. The PC is the host. This saves an external USB PHY and ULPI bus. The planned STM32 firmware converts USB Audio Class 2.0 packets into timed audio samples and back.

### USB audio from connector to FPGA

**Interface study** · The STM32 handles USB packets. Two TDM8 lanes in each direction carry the twelve local slots between the controller and the FPGA.

```mermaid
---
config:
  flowchart:
    curve: step
---
flowchart TB
    A["USB-C receptacle<br/>Amphenol 12401610E4#2A"] <-->|D+ and D−| B["STM32H7S3L8H6<br/>HS PHY, UAC2, DMA and SAI"]
    B <-->|2 record + 2 playback lanes| C["SN74AXC4T774<br/>3.3 V ↔ 1.8 V"]
    C <-->|Four serial data lines| D["FPGA audio_bridge<br/>Local PCM"]
    classDef core fill:#d6f7ec,stroke:#08765c,color:#073e32,stroke-width:2px
    classDef gap fill:#fff1cf,stroke:#ad6604,color:#633807,stroke-dasharray:5 3,stroke-width:2px
    classDef ext fill:#e8eef5,stroke:#68798e,color:#182636
    class D core
    class C gap
    class A,B ext
```

### USB clock distribution

**Interface study** · BCLK and FS share a common reference. Both ends must see the correct logic level.

```mermaid
---
config:
  flowchart:
    curve: step
---
flowchart TB
    A["Common audio clock source<br/>BCLK and FS"] --> B["3.3 V clocks<br/>STM32 SAI"]
    A --> C["1.8 V clocks<br/>FPGA audio_bridge"]
    classDef core fill:#d6f7ec,stroke:#08765c,color:#073e32,stroke-width:2px
    classDef gap fill:#fff1cf,stroke:#ad6604,color:#633807,stroke-dasharray:5 3,stroke-width:2px
    classDef ext fill:#e8eef5,stroke:#68798e,color:#182636
    class C core
    class A gap
    class B ext
```

### USB-C power negotiation

**Interface study** · Keep charging policy and voltage switching separate from USB audio data.

```mermaid
---
config:
  flowchart:
    curve: step
---
flowchart TB
    A["USB-C receptacle"] <-->|CC1, CC2 and VBUS| B["TPS25751DREFR<br/>Negotiation and switching"]
    B <-->|Status and policy| C["STM32 supervisor"]
    classDef ext fill:#e8eef5,stroke:#68798e,color:#182636
    class A,B,C ext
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
- Use 12.288 MHz at 48 kHz and 24.576 MHz at 96 kHz. The original half-cycle playback plan leaves too little margin for the two translators and the STM32 transmitter. The [live SAI path](LIVE-C1.md#why-usb-playback-samples-a-full-cycle-later) samples playback on the next falling edge. Verify the 7.5–28 ns window and both external frame markers. At 192 kHz the required 49.152 MHz exceeds the [STM32 slave TX rating](https://www.st.com/resource/en/datasheet/stm32h7s3l8.pdf#page=281).
- The [six simulation cases](FPGA-INTERFACES.md#local-usb-admission) verify the FPGA side at 48 and 96 kHz. Test four simultaneous DMA streams, USB endpoint memory, explicit feedback, clock drift and sustained 12-in/12-out with a real host before accepting this MCU.

**Service path.** The six TDM signals carry audio only. Carry settings, attachment state and acknowledgements over a separate controller interface. [USB recovery](../../docs/decisions/ADR-004.md) needs controller access to configuration storage even with the FPGA inactive. The flash arbitration circuit, boot firmware, update endpoints and physical controller bus remain open.

## Controller to Wi-Fi connection

Use SDMMC1 on STM32H7S3L8H6 as the 3.3 V host for a single ESP32-C5-MINI-1U-N4 SDIO device. The installed app and local browser console reach the same supervisor in Standalone, Join and Hybrid modes. Wired only leaves wireless access disabled. Transfer bounded commands, observations, assets and maintenance chunks over [SDIO](../../firmware/README.md#sdio-message-contract). See [REQ-WIFI-008](../../docs/REQUIREMENTS.md). Wireless traffic, scans, channel changes, reconnection and PG6 resets are outside every FPGA clock, enable and reset path. Keep processing the last valid mix under the original latency and safety constraints.

### Wi-Fi to FPGA controls

**Interface study** · A phone or tablet can send settings and read meters. The audio clock remains independent of web traffic.

```mermaid
---
config:
  flowchart:
    curve: step
---
flowchart TB
    A["Phone or tablet<br/>Browser or app"] <-->|Wi-Fi| B["ESP32-C5-MINI-1U-N4<br/>Hotspot or venue Wi-Fi"]
    B <-->|4-bit SDIO| C["STM32H7S3L8H6<br/>USB and control"]
    C <--> D["Separate control bus<br/>FPGA adapter to build"]
    D <--> E["FPGA mixer<br/>Settings and meters"]
    classDef core fill:#d6f7ec,stroke:#08765c,color:#073e32,stroke-width:2px
    classDef gap fill:#fff1cf,stroke:#ad6604,color:#633807,stroke-dasharray:5 3,stroke-width:2px
    classDef ext fill:#e8eef5,stroke:#68798e,color:#182636
    class E core
    class D gap
    class A,B,C ext
```

### Six SDIO signals and one reset control

Both chips use **3.3 V I/O** for this bus. The six bus wires stay on the board between the two controllers. They consume zero FPGA pins. Use one additional STM32 GPIO to restart the radio independently. The radio's external antenna connects to the front WI-FI SMA.

| Signal | STM32 host · GPIO / ball | ESP32-C5-MINI-1U · GPIO / module pad | Direction |
| --- | --- | --- | --- |
| SDMMC1_CK | PC12 / D12 | GPIO9 / 21 | STM32 → C5 |
| SDMMC1_CMD | PD2 / A14 | GPIO10 / 22 | Bidirectional commands and responses |
| SDMMC1_D0 | PC8 / D15 | GPIO8 / 20 | Bidirectional data |
| SDMMC1_D1 | PC9 / E14 | GPIO7 / 19 | Bidirectional data and device interrupt |
| SDMMC1_D2 | PC10 / B14 | GPIO14 / 24 | Bidirectional data |
| SDMMC1_D3 | PC11 / B15 | GPIO13 / 23 | Bidirectional data |
| Radio enable | PG6 / M7 | EN / 45 | STM32 → C5, defined reset and power-up timing |

The C5 pins are fixed. Follow [Espressif's SDIO pull-up and layout guidance](https://docs.espressif.com/projects/esp-hardware-design-guidelines/en/latest/esp32c5/schematic-checklist.html#sdio). Check GPIO25 and MTDI for SDIO clock-edge selection, GPIO7 for JTAG selection and the EN reset circuit. GPIO13 and GPIO14 are occupied by SDIO, so keep separate UART test pads for radio service. These pins have no connection to the front USB port. See [module pad and strap tables](https://documentation.espressif.com/esp32-c5-mini-1_mini-1u_datasheet_en.pdf#page=14).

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

**Pin check completed.** The installed CubeMX device description `STM32H7S3L8Hx.xml` lists the original 16 STM32 signals on distinct balls (two USB, eight SAI, six SDIO). This checks the alternate functions only. The [additional 30 assignments](../contracts/controller-pins.csv) also passed the combined mux check. PA8 / F12 is the STATUS output, held low during development. PG10 / R13 reads SW1. PB6 / E5, PG11 / F3 and PA1 / M2 supervise cooling on the STM32. These functions consume no FPGA pads. See the [full 60-pin check and CMake builds](../../firmware/README.md). Clock trees, DMA, memory, board timing and simultaneous operation still need validation.

## How audio moves inside one BETTY

### Local mix and dry capture

**Current RTL** · The raw input branch precedes channel processing. On a linked line the serving box alone can use its local USB stream.

```mermaid
---
config:
  flowchart:
    curve: step
---
flowchart TB
    A["ADC data<br/>adc_in"] --> B["FLEX input mask<br/>and valid samples"]
    B --> C["system_mixer<br/>Strips and routing"]
    B --> D["Local USB<br/>capture"]
    C --> E["dac_out<br/>FLEX and Main L/R"]
    classDef core fill:#d6f7ec,stroke:#08765c,color:#073e32,stroke-width:2px
    classDef ext fill:#e8eef5,stroke:#68798e,color:#182636
    class B,C,D core
    class A,E ext
```

### Selecting the NETWORK capture

**Current RTL** · A single box sends its valid local slots. In a group the serving FPGA collects the aligned samples from the line.

```mermaid
---
config:
  flowchart:
    curve: step
---
flowchart TB
    A["Standalone<br/>Local inputs"] --> B["Capture selector"]
    C["Linked<br/>Aligned group slots"] --> B
    B --> D["betty_network<br/>PC recording"]
    classDef core fill:#d6f7ec,stroke:#08765c,color:#073e32,stroke-width:2px
    class A,B,C,D core
```

### Routing computer playback

**Current RTL** · NETWORK can play locally or fill reserved LINK slots. USB playback enters the same source bank only on the authorized unit. Each send still needs an explicit route.

```mermaid
---
config:
  flowchart:
    curve: step
---
flowchart TB
    A["NETWORK playback"] --> B["Direct local slots"]
    A --> C["Reserved returns<br/>via system_group"]
    B --> D["system_mixer<br/>Source bank"]
    C --> D
    classDef core fill:#d6f7ec,stroke:#08765c,color:#073e32,stroke-width:2px
    class A,B,C,D core
```

### Interfaces at the FPGA boundary

One converter bridge handles both ADC and DAC data. Capture branches off before channel processing. Changing a fader or EQ does not change those recorded samples. Each box currently computes its own Main L/R. A single processed Main bus for the whole chain remains [open](PHASE-7-RESULTS.md).

| Interface at [`betty_system`](../rtl/top/betty_system.v) | What the present logic exchanges |
| --- | --- |
| Front NETWORK | `rx_data[7:0]` with `rx_valid` and `tx_data[7:0]` with `tx_valid`. Includes preamble and frame checksum. The [test profile](PHASE-6-RESULTS.md) carries audio over IPv4/UDP port 40112. |
| Rear LINK A and B | Each of `link_in` and `link_out` contains A in bits 10–0 and B in bits 21–11. Each 11-bit group carries valid, first, last and eight data bits. [Forwarding](../rtl/betty_link/management/system_group.v) runs A to B and B to A. [Gateway grants](../rtl/betty_link/management/gateway.v) share those lanes. |
| Local USB audio | `usb_in[1:0]` takes playback from the controller. `usb_out[1:0]` sends capture to it. `usb_clk` and `usb_fs` are inputs. Two TDM8 lanes each way carry 12 local positions. Capture pads four spare slots with zero. No USB packets or D+/D− signals reach this [bridge](../rtl/audio_interfaces/audio_bridge.v). |
| Converters | `adc_in[1:0]` and `dac_out[1:0]` share `adc_clk` and `adc_fs`. FLEX slots 1–12 are direction gated. DAC slots 13 and 14 carry fixed Main L/R. |
| Controller | `wr`, `addr`, `data` and `status` access the [registers](INTEGRATION-INTERFACE.md). The separate management byte streams carry one short frame per direction. The [mailbox](PHASE-6-RESULTS.md#scheduling-and-management) accepts 60–256 byte bodies with an 80-byte transmit ceiling in the 72-slot, 192 kHz test. A physical MCU bus, web server and update service are outside this build. |

### Should a second FPGA handle communications?

**Keep one FPGA for the first prototype study.** Keep mixing, audio routing, NETWORK and the two LINK paths together. Test local USB 2.0 High Speed on the proposed STM32, which can also provide recovery when the mixer FPGA cannot boot. The [one-box tests](FPGA-INTERFACES.md#losing-usb-during-a-live-mix) reach the controller's TDM interface. USB Audio Class enumeration, sustained duplex streaming on a PC and recovery firmware still need a controller prototype. No USB 3.0 core is included in these figures.

The [U synthesis estimate](../reports/audit/structure-U.json) shows where a split would help. A lookup table (LUT) is a unit of programmable logic. The percentages below are shares of the **estimated design**, measured by the same Yosys run throughout.

| Work in the current FPGA | Estimated LUTs | Share |
| --- | ---: | ---: |
| LINK A and B, timing, group membership and gateway choice | 36,295 | 37.16% |
| Front NETWORK | 9,156 | 9.37% |
| Frame checksums across those paths | 490 | 0.50% |
| Channel DSP, meters and audio routing | 45,487 | 46.57% |
| Both TDM bridges combined, including ADC, DAC and local USB | 2,540 | 2.60% |
| Top level and FLEX direction guard | 3,699 | 3.79% |
| **Whole design** | **97,667** | **100%** |

The three communications rows together account for **45,941 LUTs, 37,859 flip-flops and 24 RAMB36 blocks**. Most of that logic serves the chain. Moving local USB alone would leave it in place. A separate FPGA for all three Ethernet paths would still need the three copper PHYs, plus clocking, configuration, buffering and a new link to the mixer. Neither the physical RGMII adapters nor that new link is included. These estimates cannot establish part size or timing closure. From `fpga/`, reproduce the table with [the hierarchy check](../audit/partition.py) using `python3 audit/partition.py reports/audit/structure-U.json`. It counts each module type once across all instances. Shares are rounded.

**What would cross between chips?** On the box connected to the PC, the [mixer](../rtl/mixer/system_mixer.v) can read two separate banks of 72 samples, one aligned across the group and one from PC playback. The [top level](../rtl/top/betty_system.v#L86-L97) also feeds the group with 12 local inputs. A straightforward split preserving these banks could require the following payload at 96 kHz with 32-bit slots.

| Direction | Slots per sample period | Payload |
| --- | ---: | ---: |
| Mixer to communications FPGA, local inputs | 12 | 36.864 Mbit/s |
| Communications FPGA to mixer, group audio | 72 | 221.184 Mbit/s |
| Communications FPGA to mixer, PC playback | 72 | 221.184 Mbit/s |

That gives **442.368 Mbit/s toward the mixer** when both banks are sent in full. At 48 kHz these figures halve. This assumes fixed slots and excludes headers, clock tolerance, control, validity masks and integrity checks. It is one possible internal interface, independent of the USB channel count. A different packing scheme or sending only selected sources would change the budget.

**When to revisit the split.** First measure the failing paths after placement and routing with the actual I/O adapters. If the LINK and NETWORK logic still causes missed deadlines after optimization, benchmark a separate FPGA for all three ports. Test a complete audio frame crossing in both directions under maximum load, including lost clocks and restarting either chip. Keep the audio matrix on the mixer and require a measured latency and timing benefit before changing the board.

## Example with the PC on the middle box

### The PC on BETTY 02

**Example patch** · The timing leader and the box serving the PC may differ. The front port can serve the full chain from the middle.

```mermaid
---
config:
  flowchart:
    curve: step
---
flowchart TB
    A["BETTY 01<br/>Rear LINK B"] <--> C["BETTY 02<br/>Granted gateway"]
    B["BETTY 03<br/>Rear LINK A"] <--> C
    C <--> D["NETWORK to PC<br/>Group audio"]
    C <--> E["USB to same PC<br/>Local audio only"]
    classDef ext fill:#e8eef5,stroke:#68798e,color:#182636
    class A,B,C,D,E ext
```

With the group running, a valid PC session and the grant active, BETTY 02 collects aligned slots from both neighbours and itself. The integrated NETWORK frame has **72 positions** for up to six units of twelve. With all three boxes set to eight inputs and four outputs, the PC can receive **24 physical inputs over NETWORK**. Over USB it gets **only the eight local inputs on BETTY 02** within a fixed 12-position capture. The other four USB capture slots are silent. USB audio stays disabled on 01 and 03.

The [gateway test bench](../simulation/system/tb_gateway.v) models link and session state. The integrated FPGA takes both as inputs, `network_up` and `host_session`. The FPGA arbitrates who serves the computer. Detecting the cable and establishing the host session still require external logic. The simulation does not test physical cables, USB enumeration or a network driver.

## Supervisor and FPGA control

Keep sample transport, controller traffic and the physical inhibit separate. The current C1 interface uses STM32 SPI1 through MAIN U11 with interrupt and readiness through U12. The wider MGMT signals below belong to the [earlier Phase 9 capacity study](PHASE-9-RESULTS.md#signal-definitions) and have no C1 pin allocation.

| Proposed connection | Driver → receiver | Use after startup |
| --- | --- | --- |
| `SUP_SCK`, `SUP_CS_N`, `SUP_MOSI` | STM32 → FPGA | U2 SPI1 supplies clock, active-low select and command data via U11 A1–A3. |
| `SUP_MISO` | FPGA → STM32 | U11 B4 returns status on a host-initiated transaction. This bus cannot recover a stopped FPGA. |
| `SUP_IRQ_N`, `CTRL_READY`, `HOST_ALIVE` | IRQ to STM32, ready and host heartbeat to FPGA | U12 B1 to A1 and A2–A3 to B2–B3. Keep separate from hardware inhibit. |
| `HW_MUTE`, `AUDIO_PERMIT` | Independent supervisor logic → FPGA and analog inhibit | Default mute asserted and permit low. The hardware must independently block the drivers and phantom permission during faults. |
| `MGMT_D[7:0]` | STM32 ↔ FPGA, one driver at a time | Byte transfers for register transactions, discovery, meters and management frames. Allow a turnaround interval. |
| `MGMT_CLK`, `MGMT_CS_N`, `MGMT_DIR` | FPGA → STM32-side bridge in this trial | Forwarded clock, transfer selection and direction. Both ends release the data bus on reset. |
| `MGMT_VALID`, `MGMT_READY`, `MGMT_IRQ_N` | Producer → consumer, consumer → producer, FPGA → STM32 | Bound each transfer and report pending work. Verify MCU peripheral support before committing to this bus. |

**Live C1 controller.** The [eight-byte SPI transaction](LIVE-C1.md#supervisor-packets) and clock-loss handling are simulated. Verify timing and continuous selection on the board. The 14-wire bus above is a capacity study. A clocked parallel interface needs a compatible STM32 peripheral or bridge and a proven turnaround protocol. Evaluate measured throughput before committing those pads. Replacing it with an STM32-master bus would change the clock-input budget. Do not bit-bang live network traffic.

### How board controls reach the current Verilog

| Logical port group | Present behaviour and missing connection |
| --- | --- |
| `wr`, `addr[15:0]`, `data[31:0]`, `status[31:0]` | Internal register access, 81 bits. The [live SPI adapter](../rtl/live/live_spi.v) produces a write pulse or waits four clocks for registered status. Use [the register map](INTEGRATION-INTERFACE.md). |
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
- Keep phantom authorisation, switch control, voltage checks, knob sampling and cooling with the supervisor and local circuitry. A future FPGA request can coordinate the sample boundary. Independent hardware retains veto authority.

### Checks before a schematic freeze

1. Resolve the connector voltage and magnetics questions. Choose and test the actual preamps, switches, converters, gain controls and clock source.
2. Verify STM32 pin multiplexing, flash, SDIO, USB, simultaneous SAI DMA, level translation and controller traffic in one build. Confirm valid clock and reset states at both ends.
3. Implement the missing FPGA adapters and external timing constraints. Repeat placement, routing, timing, fault injection and multi-unit audio tests. Check physical mute, isolation and recovery separately.
4. Keep [simulation evidence](PHASE-7-RESULTS.md), [open concerns](FPGA-CONCERNS-TRACKER.md) and [physical acceptance tests](../../docs/validation/TEST-PLAN.md) separate.
