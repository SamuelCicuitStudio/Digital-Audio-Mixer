# Linked mixers as one sound board

[Panel layout](PRODUCT-CONCEPT.md#rear-panel) · [Requirements](../REQUIREMENTS.md) · [Architecture](SYSTEM.md) · [Verification](../validation/TEST-PLAN.md)

**Concept for review.** Each module is a complete six-input mixer. The same hardware can run alone, coordinate the group as master or work as a linked processor. The engineer controls one channel list. The DAW selects one audio device.

![One USB connection from the master to the PC and five dedicated audio links between six identical modules.](visuals/05-chain.svg)

## How to connect the boxes

1. Power each module separately. Designate module 1 as master and connect its USB-C port to the computer. The remaining USB ports stay free.
2. Connect **LINK B** on module 1 to **LINK A** on module 2. Continue the same pattern through module 6. Five cables carry audio, synchronization and control. Leave the first LINK A and last LINK B free.
3. Connect the engineer's laptop to **CONTROL / LAN** for wired control, or join the master's hotspot on a phone or tablet. The proposed group uses one hotspot. The dedicated links have their own connector markings and purpose. The cable drawing does not establish LAN compatibility.

The master presents a single SuperSpeed USB device with Windows ASIO support as a goal. A separate wired Ethernet audio mode remains a research objective. It would need compatible host software and a defined network audio protocol. The ordinary LAN jack is reserved for control and monitoring in the illustrated setup.

## Group channel map

| Module | Physical inputs | Control and recording channels | Proposed role |
| --- | --- | --- | --- |
| 1 | IN 1–6 | 1–6 | Master and PC interface |
| 2 | IN 1–6 | 7–12 | Linked processor |
| 3 | IN 1–6 | 13–18 | Linked processor |
| 4 | IN 1–6 | 19–24 | Linked processor |
| 5 | IN 1–6 | 25–30 | Linked processor |
| 6 | IN 1–6 | 31–36 | Linked processor |

For consecutive assignments, use `global input = 6 × (module position − 1) + local input`. A vocal on module 3, input 5 becomes **channel 17**. The engineer should see the same source in preamp controls, a private phone cue and the recording application. Test routing it to the master's main outputs without changing unrelated monitor sends.

Save module identities and channel assignments with the show. Keep the map fixed while recording. Confirm a replacement module before restoring gain, phantom or routing settings.

## Expansion totals

| Units | Mic / line inputs | AUX outputs | Main connectors | Balanced XLR outputs | Inter-box cables |
| ---: | ---: | ---: | ---: | ---: | ---: |
| 1 | 6 | 6 | 2 | 8 | 0 |
| 2 | 12 | 12 | 4 | 16 | 1 |
| 3 | 18 | 18 | 6 | 24 | 2 |
| 6 | 36 | 36 | 12 | 48 | 5 |

Main connectors form stereo pairs. The [scale drawing](visuals/08-scale.svg) counts physical connectors. Shared bus count, independent output routing, actual maximum group size and simultaneous USB formats are open.

## What must run inside each box

| Function | Proposed behavior | Evidence still needed |
| --- | --- | --- |
| Transport | Distinct LINK A and LINK B interfaces exchange audio, timing and commands. The separate Gigabit RJ45 serves the control network. | Cable type, signaling, forwarding delay, error handling, power and heat. |
| Timing | The master establishes group timing. Each unit aligns its samples and reports synchronization. | Measure skew, drift and time to regain lock from the first unit to the last. |
| Distributed mixing | Local engines process their inputs and outputs. The group exchanges the signals needed for shared mixes, USB capture and remote listening. | Compare raw channels and partial mixes. Verify resources, DSP deadlines and the effect of alignment on local sound. |
| Host | One active PC audio interface represents the group. | Verify stable naming, sample rates, simultaneous channel counts, driver terms and recovery. |

### First bandwidth check

At 96 kHz with four bytes per sample, each stream contributes 3.072 Mbit/s of payload. If every downstream input is sent to the master, the busiest expansion hop carries 30 inputs upstream, or 92.160 Mbit/s. Capturing all 36 inputs at the PC needs 110.592 Mbit/s. A proposed 64 × 64 USB mode needs 196.608 Mbit/s **per direction** before overhead. Add playback, shared mixes, private listening, timing, packet overhead and margin to the relevant links.

Measure local input to local output, linked input to remote output and PC capture separately. The [local latency objective](LATENCY-BUDGET.md) applies only to the local path.

## If a cable or box fails

| Event | Proposed behavior during the show |
| --- | --- |
| A link fails | Mark all unreachable sources offline, silence their slots without a burst and preserve numbering. A break after module 2 in the illustrated chain leaves channels 1–12 reachable and 13–36 unavailable to the master. |
| A unit returns | Check identity, timing and saved routing before restoring affected channels with a controlled ramp. |
| PC or phone disconnects | Recording or control can stop. Keep the configured live mix and inter-box timing running independently. |
| Master loses power | The PC interface and master-dependent routes are lost. Local fallback policies remain open. The diagram assumes no automatic takeover or redundant return path. |

## Reference checks

Checked 13 December 2026 for [R12](../research/README.md). These examples identify work to test. Expansion signaling, protocol and driver remain open.

- The [Yamaha DME7 reference manual, “Daisy-chain connection”](https://manual.yamaha.com/pa/processor/dme7/en/04_about_dante_en.html) describes accumulating delay and the effect of a broken cable in one commercial implementation. Its limits apply to that implementation.
- The [Audinate Dante Virtual Soundcard guide, version 4.5.x, “About Dante Virtual Soundcard”](https://dev.audinate.com/GA/dvs/userguide/webhelp/content/about_the_dante_virtual_soundcard.htm) illustrates how software exposes Ethernet audio to Windows ASIO applications. No dependency on that product is assumed. Compare open implementations and distribution terms before [ADR-010](../decisions/README.md).
