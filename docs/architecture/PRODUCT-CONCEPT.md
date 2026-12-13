# Six-channel digital mixer

[Handbook](../README.md) · [Panels](#one-box-in-two-setups) · [Expansion](#six-modules-one-interface) · [Live show](#at-the-event) · [Electronics](#inside-the-box) · [Earlier drawings](#earlier-drawings)

**Concept 02 · 13 December 2026.** One lightweight module can mix a small event by itself. For a larger show the engineer can link identical units, keep one channel list and record through the master module. The drawings describe the intended product. No hardware, performance or interoperability tests have run.

![Three-quarter concept render of a matte black six-channel mixer. Six inputs, six AUX outputs and two mains sit beside four status lights and a local headphone control.](visuals/01-hero.png)

## One box in two setups

### Front panel

![Straight front view with six combo inputs, eight male line outputs and optional headphones. Only the system status area has LEDs.](visuals/02-front.svg)

| Section | What the engineer connects or adjusts |
| --- | --- |
| IN 1–6 | Six balanced XLR/TRS combo sockets. Each accepts one mic or line source. Each preamp has digitally controlled analog gain and independent 48 V phantom switching on the microphone contacts. |
| AUX 1–6 | Six balanced male XLR line outputs for musician monitors, in-ear monitor (IEM) transmitters and independent speaker feeds. |
| MAIN L and MAIN R | Two additional balanced male XLR outputs for the audience PA. That gives eight XLR outputs per module. |
| PHONES | Optional local headphone socket and a single level knob. Excluded from the eight line outputs. |
| STATUS | Four indicators for USB, LAN, synchronization and system state. The app shows input levels, clipping and phantom status. The faceplate has no per-input LEDs. |

### Rear panel

![Two antenna connectors, one USB-C socket, one control LAN jack, two distinct locking expansion ports, proposed DC input and power switch.](visuals/03-rear.svg)

| Panel label | Intended function |
| --- | --- |
| USB-C | One USB 3.0 SuperSpeed **device** port per module. The standalone or master unit connects to the recording PC. Windows ASIO support is a goal. Verify link speed independently of connector shape in [V05](../validation/TEST-PLAN.md). See [USB-IF guidance, p. 3](https://www.usb.org/sites/default/files/usb_type-c_language_product_and_packaging_guidelines_20230320.pdf#page=3). |
| CONTROL / LAN | One Gigabit Ethernet RJ45 for wired control, meters and private listening. The separate goal of a PC network audio interface needs a protocol and driver study. |
| LINK A and LINK B | Two dedicated digital audio expansion ports. The illustration uses locking surrounds with cyan rings to distinguish them from the plain LAN jack. Electrical interface, cable specification and protocol remain open. |
| WI-FI 1 and WI-FI 2 | Two external antenna connectors for the built-in dual-band hotspot. Antennas are detached in the product views. |
| DC IN and POWER | One power inlet and one switch per unit. The 24 V adapter is an option under study. |

### Freestanding and rack use

![Top and side concept with closed metal lid, feet, side ventilation, guards and optional mounting brackets.](visuals/04-enclosure.svg)

Use a matte black powder-coated metal shell with protective sides, brushed aluminum edges, white labels and cyan section markings. Feet support the box on a table. Keep the lid clear for stacking and leave the side vents unobstructed. The same module can use optional rack brackets.

**Drawing assumptions.** The body is drawn at 330 × 180 × 108 mm (width × depth × height). Input centers are 39 mm apart, output centers 36.5 mm apart and the row pitch is 45.5 mm. For scale, compare the front views on page 1 of the Neutrik [combo receptacle drawing](https://www.neutrik.com/media/8456/download/ncj6fi-s-0-1.pdf?v=1#page=1) and [male XLR drawing](https://www.neutrik.com/media/8414/download/nc3md-lx-2.pdf?v=1#page=1). These are reference envelopes only. No component, cutout, rack height or tolerance has been selected.

For [V11](../validation/TEST-PLAN.md), measure the assembled box and full carry kit separately. Include leads, supply, antennas and brackets once each. Try releasing the center plug with its neighbors fitted. Check stability under cable pull, stacked cooling, bracket loads, lid clearance and installed depth including cable bends.

### Hotspot antenna

The study reserves the rear corners for two removable antennas. Test them with the mixer freestanding and inside a populated rack. Compare direct mounting and remote placement clear of the metalwork. The [u-blox NINA-W1 integration manual, R17, §3.3](https://content.u-blox.com/sites/default/files/NINA-W1_SIM_UBX-17005730.pdf#page=30) illustrates enclosure constraints for specific radio modules. Select antennas and feed cables with the intended radio. Repeat [V07](../validation/TEST-PLAN.md) under USB and expansion traffic on both bands.

## Six modules, one interface

![Six instances of the same rear panel connected with five links and one USB cable from the master to a DAW.](visuals/05-chain.svg)

Connect each unit's LINK B to the next unit's LINK A. The master coordinates the group and connects to the computer. Each processor contributes to the mix. The [group map and failure cases](LINKED-MIXERS.md) describe the proposed timing and routing. Start with two units before testing all six.

## At the event

![A laptop on the control LAN, a tablet and phone on the hotspot, headphones on the phone, two vocal mics, two IEM transmitters and an active PA pair.](visuals/06-ecosystem.svg)

### Example patch list

| Connection | Example use |
| --- | --- |
| IN 4 and IN 5 | Two vocal microphones. The remaining four inputs are free. |
| AUX 4 and AUX 5 | Two independent mono feeds to IEM transmitters. Two stereo mixes could use the other four outputs. |
| MAIN L and MAIN R | Left and right powered loudspeakers. The speakers and IEM transmitters have their own supplies. |
| CONTROL / LAN | The laptop controls channels and shows meters from the wired connection. |
| Hotspot | The tablet edits faders and parametric EQ. The engineer selects vocal 4 on the phone and listens through headphones connected to the phone. |

**Follow vocal 4.** Gain changes act at the preamp. Local processing feeds the main mix and monitor sends. The phone or computer can listen to a private copy while the engineer adjusts gain, EQ and compression. Selecting a cue leaves the PA and musician mixes unchanged. Deliberate processing edits still affect the selected channel.

If the phone disconnects, local mixing should continue. USB loss should affect recording and playback returns while live microphones stay on the PA and monitors. Test those cases separately from losing a module.

## Inside the box

![Exploded concept showing separate power, Ethernet and link, USB, Wi-Fi, Linux, FPGA, clock, analog gain, conversion and output areas.](visuals/07-exploded.svg)

The diagram separates sensitive analog circuits from switching supplies, radio and high-speed digital electronics. It shows six controlled preamps and phantom circuits feeding the ADC, FPGA processing, DAC and eight balanced line drivers. An embedded Linux processor handles applications. A dedicated USB controller and low-jitter audio clock are shown for the architecture study. The [alternatives](SYSTEM.md) remain open. Component positions and board outlines are illustrative.

### Where the power goes

Each box has its own supply. The proposed external adapter moves mains conversion outside the enclosure and adds a separate item to carry. Compare it with an internal supply for rack use.

```text
Venue AC → external adapter → proposed 24 V DC inlet and power control
  ├─ Analog supplies → six preamps, eight line drivers and optional phones
  ├─ Converter and clock supplies → ADC, DAC and timing
  ├─ Switched 48 V phantom → enabled microphone inputs only
  ├─ Local digital supplies → FPGA and memory
  ├─ Communications → USB, control LAN, both links, Linux and Wi-Fi
  └─ Supervision → rail checks, reset, four status lights and output mute
```

Keep outputs muted until rails, routing and clocks are valid. Mute on loss of valid audio power. A network service restart should leave local mixing running. The [power study](../research/POWER.md) estimates the phantom branch. Total watts, input rating, connector type and cooling remain open.

## How the system scales

![Connector totals for one, two, three and six modules. Six modules have 36 inputs, 36 AUX and 12 main outputs.](visuals/08-scale.svg)

The proposed **64 recording and 64 playback channels** describe USB transport capacity. Six modules supply 36 physical mic/line inputs. Additional USB routes could carry buses or other internal signals. The number of independent mixes and supported sample-rate combinations still need agreement.

The primary design point is 96 kHz, with optional 192 kHz operation under study. The [local latency objective](LATENCY-BUDGET.md) is below 0.25 ms from analog input to physical AUX or main output. Measure linked paths, DAW round trips and remote listening separately. All figures are preliminary.

## Earlier drawings

The earlier [16-input panel](archive/16-input/mixer-panels.svg), [event connections](archive/16-input/show-connections.svg) and [two-box map](archive/16-input/linked-mixers.svg) remain available for comparison. The [first six-channel render](archive/hero-with-meters.png) had input LEDs. The current design moves that information into software.

The [illustration notes](visuals/README.md) include the editable drawing source and render prompts. Return to the [requirements](../REQUIREMENTS.md) or [next review](../ROADMAP.md#first-milestone).
