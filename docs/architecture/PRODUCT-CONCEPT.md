# Portable live mixer for the sound engineer

[Handbook](../README.md) · [Connections](#at-the-event) · [Power](#where-the-power-goes) · [What to review](#review-before-choosing-parts)

**Concept 01 · For discussion · 13 December 2026**

The sound engineer brings one lightweight mixer to an event, places it near the stage or installs it in a rack, and patches the whole show into it. The engineer can walk the room with a phone or mix from a computer. The box runs the live audio locally.

**Confirmed direction.** A portable, rack-mountable mixer for an event, with main and independent stage outputs, multitrack USB audio, Ethernet, built-in Wi-Fi and private listening on a phone or PC.

**Example for review.** The drawings use 16 shared inputs, six auxiliary outputs, a stereo main pair, local headphones and an external 24 V supply. The numbers, sockets, positions and supply are proposals. The [requirements](../REQUIREMENTS.md) track what has been agreed.

## One box in two setups

![Example front panel with removable rack ears, 16 shared inputs, six AUX outputs, main L and R and headphones. The rear view on feet shows USB, Ethernet, vents, DC input and a power switch.](mixer-panels.svg)

[Open the panel drawing at full size](mixer-panels.svg)

| Setup | How the engineer uses it | What the mock-up must reveal |
| --- | --- | --- |
| Freestanding | Remove the rack ears, set the mixer on its feet and patch from the front. Carry it between venues with the accessories needed to run it. | Can one person grip it comfortably? Does a heavy cable bundle drag or tilt the box? Can the engineer read the labels and release a plug between two occupied sockets? |
| In a rack | Fit the side brackets to the same chassis. Keep show patching at the front and route longer-term power, recording and network cables at the rear. | Will the feet clear adjacent equipment? Can the rack close with cables fitted? Can the engineer reach the switch, power inlet and network connection? Check cooling and Wi-Fi with the rack populated. |

Weigh the complete box and the full carry kit separately. The kit includes the power supply, required leads and mounting hardware, counting each piece once. Record the installed depth **with plugs and cable bends**. Set mass, depth and rack height targets after reviewing how the engineer transports and installs the mixer.

## At the event

![Microphones and line sources feed the mixer. USB carries recording and playback. Main goes to the PA, AUX feeds stage equipment, and the engineer monitors locally or over the network. A separate adapter powers the mixer.](show-connections.svg)

[Open the connection drawing at full size](show-connections.svg)

### Example patch list

| Panel label | What connects here | Use in one example show |
| --- | --- | --- |
| IN 1–4 | Vocal microphones on balanced XLR | Lead vocal on 1 and three backing vocals on 2–4 |
| IN 5–12 | Microphones or direct injection (DI) boxes on XLR | Six drum mics on 5–10, bass DI on 11 and guitar mic on 12 |
| IN 13–16 | Line sources on 6.35 mm TRS | Stereo keyboard on 13/14 and a stereo playback source on 15/16 |
| MAIN L / R | Two balanced XLR line outputs | Left and right inputs of the PA processor, amplifiers or active speakers |
| AUX 1–2 | Two balanced XLR line outputs | Two independent mono mixes feeding two active stage wedges |
| AUX 3–6 | Four balanced XLR line outputs | Two stereo in-ear monitor (IEM) mixes, one transmitter on 3/4 and another on 5/6 |
| PHONES | Stereo headphone socket and level knob | The engineer selects a channel in the control app and listens beside the box. This local listening option is proposed. |
| USB AUDIO | One SuperSpeed device connection to a computer | Record the 16 inputs to separate tracks while returning a stereo pair for playback. Keep the returns out of their own recording feeds. |
| ETHERNET | RJ45 cable to a control computer or local switch | Wired control and meters, with a private listening stream available to the engineer |
| WI-FI | Built-in access point, no cable | Walk the room with a phone, adjust a channel and hear it in the phone's headphones without internet access |
| DC IN / POWER | Retained low-voltage cable from the external adapter and a local power switch | Run the mixer with the USB computer disconnected |

Each proposed combo socket takes **one** mic or line source at a time. In this example, 12 XLR sources plus four line sources occupy all 16 sockets. Phantom power would be selectable on the microphone contacts only. A separate line input bank would change the panel and the input count.

Four independent stage mixes consume six outputs here. Two mono mixes use one each and two stereo mixes use two each. With the main pair, that makes **eight balanced line outputs**. The stage equipment provides its own amplification. The engineer's headphones and network listening stream use separate paths.

The USB example needs 16 capture channels and two playback channels. The [32×32 USB proposal](../REQUIREMENTS.md) remains open. USB transport capacity, analog sockets and internal processing channels are separate counts. The Type-C shape in the sketch is a candidate. Verify actual SuperSpeed operation in [V05](../validation/TEST-PLAN.md), consistent with the [USB-IF connector guidance, p. 3](https://www.usb.org/sites/default/files/usb_type-c_language_product_and_packaging_guidelines_20230320.pdf#page=3).

### Follow the lead vocal

1. **Soundcheck.** IN 1 feeds the preamp, analog-to-digital converter and local mix engine. The engineer sets the audience level and four independent monitor sends. Each physical mix goes through its own output conversion and line driver.
2. **During the show.** The engineer selects IN 1 on the phone. A private copy goes to the engineer's headphones. Selecting or clearing that cue leaves every main and AUX send untouched. A deliberate gain or EQ edit can still affect mixes using that channel.
3. **Recording.** A separate copy reaches track 1 on the recording computer. USB playback enters the mixer on separately assigned returns.
4. **If a connection drops.** Losing Wi-Fi should end the phone session while wired control remains available. Losing USB should silence the affected playback returns and interrupt recording. In either case, the live microphone should continue to the PA and monitors at the existing settings. [V04, V06 and V08](../validation/TEST-PLAN.md) will check this behavior.

## Where the power goes

For the first mock-up, allow space for a **retained 24 V DC input** and an external, enclosed AC-to-DC adapter. This keeps the mains conversion outside the box and lets us compare supply options before fixing the enclosure. The engineer must also carry and secure the adapter. An internal supply with a single mains lead remains an option for frequent rack use.

```text
Venue AC
  └─ External adapter                         outside the mixer
       └─ 24 V DC candidate → inlet, protection and power control
            ├─ Analog supplies → mic preamps, line drivers and headphone amp
            ├─ Converter and clock supplies → ADCs, DACs and timing
            ├─ Switchable 48 V phantom → enabled mic inputs only
            ├─ Local digital supplies → mix engine and memory
            ├─ Interface supplies → USB, network processor and Wi-Fi
            └─ Supervision → rail checks, reset, indicators and output mute
```

These are groups of loads. The number of regulators and the voltages for each device remain open. The box supplies its own power. USB and Ethernet carry data in this proposal. PA amplifiers, powered monitors and IEM transmitters have their own supplies.

Keep the outputs muted at startup until the rails, audio clock and routing are ready. Mute on loss of valid audio power. A network service restart should leave the live audio path running. A loss of input power stops the mixer. No backup supply is assumed.

**How big is the adapter?** The [power estimate](../research/POWER.md) shows how the number of powered microphones changes the load. The other loads, startup demand, conversion losses and thermal limits still have to be established before specifying current or watts.

## Review before choosing parts

| First review | What to settle |
| --- | --- |
| Walk through an actual event | List the sources, powered microphones, independent mixes, recording tracks, playback returns and engineer listening needs that must work together. Mark any missing or unnecessary sockets. |
| Try both installations | Check carrying and rack fit with a full-size paper panel, real plugs and a representative bundle of cables. Decide whether USB, Ethernet or the power switch should move to the front. |
| Compare power arrangements | Compare the complete carry weight and setup time with an external adapter versus an internal supply. Include cable retention, heat, service access and electrical safety review. |

Carry the reviewed answers into the [first operating profile](../ROADMAP.md#first-milestone). The [internal architecture](SYSTEM.md) and [decision register](../decisions/README.md) cover the engineering choices that follow.
