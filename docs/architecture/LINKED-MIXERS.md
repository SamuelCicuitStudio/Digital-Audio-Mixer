# Linked mixers as one sound board

[Panel layout](PRODUCT-CONCEPT.md#rear-panel) · [Requirements](../REQUIREMENTS.md) · [Architecture](SYSTEM.md) · [Verification](../validation/TEST-PLAN.md)

**Concept for review.** Each module is a complete mixer with twelve dedicated input sockets, twelve AUX outputs and a stereo main pair. Link at most six boxes including the master. The same hardware can run alone, coordinate the group as master or work as a linked processor. The engineer controls one channel list. The DAW selects one audio device.

![One USB connection from the master to the PC and five dedicated audio links between six identical modules.](visuals/16-stack.svg)

## How to connect the boxes

1. Connect equipment at the rear and patch all analog audio at the front. Power each module separately. Designate module 1 as master and connect its USB-C port to the computer. Leave the other USB-C ports free. Each USB-A host is a separate control surface connection.
2. Connect **LINK B** on module 1 to **LINK A** on module 2. Continue the same pattern through module 6. Five cables carry audio, synchronization and control. Leave the first LINK A and last LINK B free.
3. Connect the engineer's laptop to the green **CONTROL** LAN port for wired control, or join the master's hotspot on a phone or tablet. The proposed group uses one hotspot. The dedicated links have their own connector markings and purpose. The cable drawing does not establish LAN compatibility.

Compare the [two- and six-module chains](visuals/20-daisy.svg) with a [middle master in three or six modules](visuals/21-middle.svg). The case stays the same. Automatic discovery and one group view are goals for verification.

The master presents a single SuperSpeed USB device with Windows ASIO support as a goal. A separate wired Ethernet audio mode remains a research objective. It would need compatible host software and a defined network audio protocol. The ordinary LAN jack is reserved for control and monitoring in the illustrated setup.

## Group channel map

| Module | Physical inputs | Control and recording channels | Proposed role |
| --- | --- | --- | --- |
| 1 | IN 1–12 | 1–12 | Master and PC interface |
| 2 | IN 1–12 | 13–24 | Linked processor |
| 3 | IN 1–12 | 25–36 | Linked processor |
| 4 | IN 1–12 | 37–48 | Linked processor |
| 5 | IN 1–12 | 49–60 | Linked processor |
| 6 | IN 1–12 | 61–72 | Linked processor |

For consecutive assignments, use `global input = 12 × (module position − 1) + local input`. A vocal on module 3, input 5 becomes **channel 29**. The engineer should see the same source in preamp controls, a private cue assigned to the wireless receiver and the recording application. Test routing it to the master's main outputs without changing unrelated monitor sends.

Save module identities and channel assignments with the show. Keep the map fixed while recording. Confirm a replacement module before restoring gain, phantom or routing settings.

## Expansion totals

| Units | Mic / line inputs | AUX outputs | Main connectors | Balanced XLR outputs | Inter-box cables |
| ---: | ---: | ---: | ---: | ---: | ---: |
| 1 | 12 | 12 | 2 | 14 | 0 |
| 2 | 24 | 24 | 4 | 28 | 1 |
| 3 | 36 | 36 | 6 | 42 | 2 |
| 4 | 48 | 48 | 8 | 56 | 3 |
| 5 | 60 | 60 | 10 | 70 | 4 |
| 6 | 72 | 72 | 12 | 84 | 5 |

The [capacity drawing](visuals/25-scale.svg) shows physical connector counts. The extra front MAIN listening jack on every box mirrors Main L/R and adds no program channel. The [allocation examples](visuals/19-allocation.svg) illustrate active routes. Full duplex, bus counts and simultaneous recording still need verification. The phone and PC monitor mix stays on Main L/R. Only the dedicated receiver gets the app-selected cue.

## What must run inside each box

| Function | Proposed behavior | Evidence still needed |
| --- | --- | --- |
| Transport | Distinct LINK A and LINK B interfaces exchange audio, timing and commands. The separate Gigabit RJ45 serves the control network. | Cable type, signaling, forwarding delay, error handling, power and heat. |
| Timing | The master establishes group timing. Each unit aligns its samples and reports synchronization. | Measure skew, drift and time to regain lock from the first unit to the last. |
| Distributed mixing | Local engines process their inputs and outputs. The group exchanges the signals needed for shared mixes, USB capture and remote listening. | Compare raw channels and partial mixes. Verify resources, DSP deadlines and the effect of alignment on local sound. |
| Host | One active PC audio interface represents the group. | Verify stable naming, sample rates, simultaneous channel counts, driver terms and recovery. |

### First bandwidth check

At 96 kHz with four bytes per sample, each stream contributes 3.072 Mbit/s of payload. If every downstream input is sent to the master, the busiest expansion hop carries 60 inputs upstream, or 184.320 Mbit/s. Capturing all 72 inputs at the PC needs 221.184 Mbit/s. A proposed 96 × 96 USB mode needs 294.912 Mbit/s **per direction** before overhead. Add playback, shared mixes, private listening, timing, packet overhead and margin to the relevant links.

Measure local input to local output, linked input to remote output and PC capture separately. The [local latency objective](LATENCY-BUDGET.md) applies only to the local path.

## If a cable or box fails

| Event | Proposed behavior during the show |
| --- | --- |
| A link fails | Mark all unreachable sources offline, silence their slots without a burst and preserve numbering. A break after module 2 in the illustrated chain leaves channels 1–24 reachable and 25–72 unavailable to the master. |
| A unit returns | Check identity, timing and saved routing before restoring affected channels with a controlled ramp. |
| PC or phone disconnects | Recording or control can stop. Keep the configured live mix and inter-box timing running independently. |
| Master loses power | The PC interface and master-dependent routes are lost. Local fallback policies remain open. The diagram assumes no automatic takeover or redundant return path. |

## Reference checks

Checked 13 December 2026 for [R12](../research/README.md). These examples identify work to test. Expansion signaling, protocol and driver remain open.

- The [Yamaha DME7 reference manual, “Daisy-chain connection”](https://manual.yamaha.com/pa/processor/dme7/en/04_about_dante_en.html) describes accumulating delay and the effect of a broken cable in one commercial implementation. Its limits apply to that implementation.
- The [Audinate Dante Virtual Soundcard guide, version 4.5.x, “About Dante Virtual Soundcard”](https://dev.audinate.com/GA/dvs/userguide/webhelp/content/about_the_dante_virtual_soundcard.htm) illustrates how software exposes Ethernet audio to Windows ASIO applications. No dependency on that product is assumed. Compare open implementations and distribution terms before [ADR-010](../decisions/README.md).
