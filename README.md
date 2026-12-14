[![Betty logo with three colored faders and the BETTY wordmark](mechanical/labels/Betty-banner.png)](mechanical/labels/README.md)

# Betty · Digital Audio Mixer

**Samuel Circuit Studio · BTY-12**

[Print front and rear stickers on A4](mechanical/labels/Betty-labels-A4.pdf) · [Label artwork and unit identification](mechanical/labels/README.md) · [Open the 3D study](mechanical/README.md)

Betty is a compact open-source live mixer for sound engineers, designed for a table or a 2U rack tray. **Choose the direction of each of twelve sockets, in any order.** Two separate Main L/R outputs keep feeding the PA regardless of that split.

[![Front CAD study showing both metal handles, twelve assignable sockets, fixed Main pair and front controls](mechanical/front-view.png)](docs/architecture/visuals/02-front.svg)

**Product concept** · The render illustrates a proposed connector scheme. Hardware and firmware have yet to be built and tested.

[Product guide](docs/architecture/PRODUCT-CONCEPT.md) · [All images](docs/architecture/visuals/README.md) · [Engineering handbook](docs/README.md) · [Roadmap](docs/ROADMAP.md) · [Status](docs/progress/STATUS.md) · [Development log](docs/progress/SESSION-LOG.md)

## Patch the stage from the front

Start with **6 inputs and 6 outputs, plus Main L/R**. The two rows give each socket a permanent number. Set I/O 02 to output and I/O 09 to input, for example, and you still have a 6/6 mix. Change only I/O 09 from the starting patch for 7 inputs and 5 outputs. Both rows support either direction.

**[Try the offline patch planner](docs/architecture/patch-planner.html)** · Download the HTML file from GitHub and open it in a browser. Select each direction and cable type, check the lead counts or print a patch sheet. It runs locally without hardware.

[![Examples of different directions across the same twelve sockets, with separate fixed mains](docs/architecture/visuals/19-allocation.svg)](docs/architecture/PRODUCT-CONCEPT.md#assign-a-socket)

Each numbered position uses a [Neutrik NCJ6FA-H](https://www.neutrik.com/en/product/ncj6fa-h). **Either XLR or 6.35 mm TRS can carry an input or an output.** Choose IN or OUT in software and use one plug at a time. An XLR send from a numbered socket needs a labelled custom lead with a male plug at the mixer. The two dedicated Main XLRs take standard female cable ends. See the [cable guide and changeover procedure](docs/architecture/PRODUCT-CONCEPT.md#cables-for-the-ncj6fa-h).

## Front controls and rear connections

[![Rear view with LINK A and B and a switched IEC C14 inlet](mechanical/rear-view.png)](docs/architecture/PRODUCT-CONCEPT.md#rear-panel)

Use the **front Ethernet port or Wi-Fi hotspot** for app control and Main L/R monitoring. The front **USB-C + PD** port is designed for USB 3.0 audio and charging a compatible phone over the same cable. Betty runs from its own AC supply. The covered **FLEX** position beside Wi-Fi takes a second antenna with the optional engineer kit. The app shows status and meters. **LEVEL** changes only the volume of the **6.35 mm stereo TRS headphone output**.

The rear has **LINK A/B** for chaining mixers and a switched **IEC C14** inlet with a black plastic rocker. Each unit has its own AC lead and internal supply.

[Front with both antenna sockets](mechanical/kit-view.png) · [Labelled rear view](docs/architecture/visuals/03-rear.svg) · [Standard mixer and optional kit](docs/architecture/visuals/27-flex.svg)

## Chassis and expansion

The [compact layout](docs/decisions/ADR-008.md) measures **238 mm wide × 80 mm high × 140 mm deep**. Two metal handles on removable side brackets bring the total width to **278 mm**. Plan for one module per 2U tray in a 19-inch rack. Case fit, cooling and mounting need physical tests.

[![Dimensioned 3D study of the proposed mixer](mechanical/fit-view.png)](mechanical/README.md)

Choose **Lid detail** in the viewer to inspect the [pressed Betty mark](mechanical/lid-view.png). Choose **PCB plan** to see the proposed USB power electronics in purple.

[Download the offline 3D viewer](mechanical/mixer-3d.html) · [Enclosure STEP](mechanical/ucs-case-study.step) · [Mixer STEP](mechanical/mixer-fit.step) · [Three views at one scale](docs/architecture/visuals/29-envelope.svg)

The [panel part list and board plan](mechanical/PACKAGING.md) show the proposed 142 × 90 mm main PCB beside the proposed power supply and a trial 40 mm side fan. Use **Inside** or **PCB plan** in the viewer to inspect the layout.

The case study uses Takachi catalogue dimensions. With the proposed 3 mm feet, the mixer stands **83 mm high**, leaving **5.9 mm** within 2U for the tray and clearance. Check the [panel contact points](mechanical/README.md#connector-checks) before machining.

[Chassis drawing](docs/architecture/visuals/26-chassis.svg) · [Panel coordinates](docs/architecture/visuals/panel-centres.csv) · [Full-size A4 mock-up](docs/architecture/visuals/mockup-a4.pdf) · [Rack installation](docs/architecture/visuals/23-rack.svg)

Link up to six mixers for **72 assignable sockets plus six Main pairs**. With the starting patch on every unit that gives 36 inputs, 36 line outputs and 12 dedicated Main connectors. One USB-C connection from the master should present one device to the computer. Simultaneous performance and the proposed 96 × 96 USB mode still need verification.

## What the engineer hears

**The standard mixer works on its own.** It includes FPGA mixing, USB audio, Wi-Fi and Ethernet. The dedicated wireless kit is a separate purchase in the product plan. Plug headphones into PHONES or listen to Main L/R through the phone or computer over the normal network. Feed the band with wired AUX outputs connected to stage monitors or in-ear amplifiers.

**FLEX Monitor is a future optional kit for the sound engineer.** It adds a removable TX card, antenna and wearable stereo RX. The motherboard slot ships empty. The engineer could walk the venue listening to a lead vocal while the phone still plays Main L/R and the musicians keep their wired mixes.

[![Compare the standard mixer with the optional FLEX Monitor kit and see how the card would fit](docs/architecture/visuals/27-flex.svg)](docs/architecture/WIRELESS-MONITORING.md)

Select one source from the app or a compatible control surface. **One active TX card anywhere in a chain of up to six mixers sends one stereo cue.** The kit is independent of phone playback. Range, delay and battery life are unverified design goals.

[Listening paths](docs/architecture/visuals/17-listening.svg) · [Six-mixer example](docs/architecture/visuals/28-linked-cue.svg) · [FLEX Monitor concept](docs/architecture/WIRELESS-MONITORING.md) · [Feasibility review](docs/research/WIRELESS-FEASIBILITY.md)

| What would you like to know? | Start here |
| --- | --- |
| How do the enclosure, boards, firmware and applications fit together? | [From design to a finished unit](PROJECT.md#from-design-to-a-finished-unit) |
| How do the microphones, mixer, computer and phone connect? | [Connection drawing and example patch list](docs/architecture/PRODUCT-CONCEPT.md#at-the-event) |
| How does the PC see a group of mixers? | [Expansion links and combined audio interface](docs/architecture/LINKED-MIXERS.md) |
| How do I check the fit before building anything? | [Printable A4 panels](docs/architecture/visuals/mockup-a4.pdf) and [fit checks](docs/architecture/PRODUCT-CONCEPT.md#fit-check) |
| How would the box get power? | [Power connection](docs/architecture/PRODUCT-CONCEPT.md#where-the-power-goes) and [load estimate](docs/research/POWER.md) |
| What happens inside the mixer? | [System diagram](PROJECT.md#3-architectural-concept) |
| Can I charge a phone while recording, and do I need a driver? | [USB power, stereo sound card mode and Windows ASIO](docs/decisions/ADR-004.md) |
| What happens to live audio if USB or Wi-Fi stalls? | [Audio engine and interface design](docs/architecture/SYSTEM.md) |
| How much delay might a musician hear? | [Local latency estimate and measurement plan](docs/architecture/LATENCY-BUDGET.md) |
| Which features are confirmed and which are proposals? | [Product requirements](docs/REQUIREMENTS.md) |
| What will count as evidence that the design works? | [Verification plan](docs/validation/TEST-PLAN.md) |

## Follow development

The [status page](docs/progress/STATUS.md) summarizes the latest work and the next design question. The [development log](docs/progress/SESSION-LOG.md) records how the project has changed over time. The project is sharing progress publicly and is not seeking outside contributions at this stage.

## License

© 2026 Samuel Tshibangu. You may study, modify, share and use the project's original work, including commercially. You may build and sell boards, kits and finished mixers. The project licenses let you keep your modifications private.

| Material | License | When distributing |
| --- | --- | --- |
| Industrial design, enclosure CAD, mechanical drawings, schematics, PCB layouts, manufacturing files and FPGA designs | [CERN-OHL-P 2.0](LICENSES/CERN-OHL-P-2.0.txt) | Keep applicable notices. Date and describe changes to shared design files. Give product recipients access to applicable notices. |
| Firmware, drivers, applications, services and build tools | [MIT](LICENSES/MIT.txt) | Include the copyright and permission notices with copies or substantial portions. |
| Handbook, research, manuals and explanatory diagrams | [CC BY 4.0](LICENSES/CC-BY-4.0.txt) | Credit the author, link to the source and license, and indicate changes. |

See the [license guide](LICENSE) for scope. A finished unit can include parts under several licenses. Third-party components and materials keep their own terms.

Example credit for a translated chapter

> Translated from [Digital Audio Mixer](https://github.com/SamuelCicuitStudio/Digital-Audio-Mixer) © 2026 Samuel Tshibangu, licensed under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/).
