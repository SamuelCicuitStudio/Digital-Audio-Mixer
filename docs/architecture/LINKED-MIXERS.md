# Linked mixers as one sound board

[Panel layout](PRODUCT-CONCEPT.md#rear-panel) · [Requirements](../REQUIREMENTS.md) · [Architecture](SYSTEM.md) · [Verification](../validation/TEST-PLAN.md)

**Concept for review.** Each module is a complete mixer with twelve individually assignable analog positions and a separate stereo Main pair. Link at most six boxes including the master. The same hardware can run alone, coordinate the group as master or work as a linked processor. The engineer controls one channel list. The DAW selects one audio device.

![One USB connection from the master to the PC and five dedicated audio links between six identical modules.](visuals/16-stack.svg)

## How to connect the boxes

1. Keep LINK and AC at the rear. Patch audio, Ethernet, antennas and USB-C at the front. Power each module separately. Designate module 1 as master and connect its USB-C port to the computer. Leave the other USB-C ports free. The computer is the USB host. The master acts as its audio device.
2. Connect **LINK B** on module 1 to **LINK A** on module 2. Continue the same pattern through module 6. Five cables carry audio, synchronization and control. Leave the first LINK A and last LINK B free.
3. Connect the engineer's laptop to the green **ETHERNET** control port for wired control, or join the master's hotspot on a phone or tablet. The proposed group uses one hotspot. The band uses wired AUX sends on the assigned modules. Every standard mixer has an empty FLEX slot. The group works without a monitor card. The dedicated links have their own connector markings and purpose. The cable drawing does not establish LAN compatibility.

Compare the [two- and six-module chains](visuals/20-daisy.svg) with a [middle master in three or six modules](visuals/21-middle.svg). The case stays the same. Automatic discovery and one group view are goals for verification.

The master presents a single SuperSpeed USB device with Windows ASIO support as a goal. A separate wired Ethernet audio mode remains a research objective. It would need compatible host software and a defined network audio protocol. The ordinary LAN jack is reserved for control and monitoring in the illustrated setup.

## Group channel map

Give each physical position a stable group ID using `12 × (module position − 1) + socket number`. The ID stays with the socket. The software direction determines whether it supplies an input or accepts a send. Either an XLR or a jack can carry either role. The custom cable type never changes the ID. Dedicated mains have separate names such as M3 Main L.

| Module | Local positions | Group IDs | Starting inputs | Starting outputs |
| --- | --- | --- | --- | --- |
| 1 | I/O 01–12 | 1–12 | 1–6 | 7–12 |
| 2 | I/O 01–12 | 13–24 | 13–18 | 19–24 |
| 3 | I/O 01–12 | 25–36 | 25–30 | 31–36 |
| 4 | I/O 01–12 | 37–48 | 37–42 | 43–48 |
| 5 | I/O 01–12 | 49–60 | 49–54 | 55–60 |
| 6 | I/O 01–12 | 61–72 | 61–66 | 67–72 |

For example, M3 I/O 05 has ID 29. Assign that position to input and it can supply the vocal to a recorder or a private cue. Switching it to output must remove the old input assignment, keep ID 29 and leave ID 30 undisturbed. A physical ID need not equal a DAW channel number. Propose stable capture and playback slots with silence in unused directions. Verify host compatibility and the endpoint budget separately.

Save module identity, direction and patch with the show. Review role changes before applying them. Keep recording channel order fixed during a show. Confirm identity and recheck routing and phantom on replacement. A missing unit leaves reserved positions.

## Expansion totals

| Units | Assignable sockets | Inputs at 6/6 | Line outputs at 6/6 | Fixed Main connectors | Link cables |
| ---: | ---: | ---: | ---: | ---: | ---: |
| 1 | 12 | 6 | 6 | 2 | 0 |
| 2 | 24 | 12 | 12 | 4 | 1 |
| 3 | 36 | 18 | 18 | 6 | 2 |
| 4 | 48 | 24 | 24 | 8 | 3 |
| 5 | 60 | 30 | 30 | 10 | 4 |
| 6 | 72 | 36 | 36 | 12 | 5 |

For **N** modules, choose **I** inputs and **12N − I** line outputs. The **2N** Main connectors stay available. The [capacity drawing](visuals/25-scale.svg) counts physical sockets. The number of independent mixes is still open. PHONES and phone or PC monitor playback follow Main L/R. With the optional kit, the engineer can audition a linked source without changing the band’s wired feeds.

Each box can have its own [patch](PRODUCT-CONCEPT.md#assign-a-socket). For example, a 9/3 stage box and a 4/8 monitor box together give 13 inputs, 11 sends and four Main connectors. A six-box group can assign all 72 positions to input, leaving zero assignable sends. It cannot also provide 72 line sends.

## What must run inside each box

| Function | Proposed behavior | Evidence still needed |
| --- | --- | --- |
| Transport | Distinct LINK A and LINK B interfaces exchange audio, timing and commands. The separate Gigabit RJ45 serves the control network. | Cable type, signaling, forwarding delay, error handling, power and heat. |
| Timing | The master establishes group timing. Each unit aligns its samples and reports synchronization. | Measure skew, drift and time to regain lock from the first unit to the last. |
| Distributed mixing | Local engines process their inputs and outputs. The group exchanges the signals needed for shared mixes, USB capture and remote listening. | Compare raw channels and partial mixes. Verify resources, DSP deadlines and the effect of alignment on local sound. |
| Computer | One active PC audio interface represents the group. | Verify stable naming, sample rates, simultaneous channel counts, driver terms and recovery. |

### First bandwidth check

At 96 kHz with four bytes per sample, one stream contributes 3.072 Mbit/s. For six boxes and an end master, five downstream modules share the busiest upstream hop.

| Input distribution | Upstream channels | Upstream Mbit/s | PC capture channels | PC payload Mbit/s |
| --- | ---: | ---: | ---: | ---: |
| Six inputs on every box | 30 | 92.160 | 36 | 110.592 |
| All twelve positions on each box set to input | 60 | 184.320 | 72 | 221.184 |

These are raw active source payloads. A fixed transport slot map can consume bandwidth even for silent channels. Budget downstream sends, Main feeds, playback, any optional engineer cue routed over LINK, timing and overhead separately. The proposed 96 × 96 USB mode would use 294.912 Mbit/s **per direction** before overhead. USB channel capacity does not change the physical I/O count.

Measure local input to local output, linked input to remote output and PC capture separately. The [local latency objective](LATENCY-BUDGET.md) applies only to the local path.

## If a cable or box fails

| Event | Proposed behavior during the show |
| --- | --- |
| A link fails | Mark all unreachable sources offline, silence their slots without a burst and preserve numbering. A break after module 2 in the illustrated chain leaves positions 1–24 reachable and 25–72 unavailable to the master. |
| A unit returns | Check identity, timing and saved routing before restoring affected channels with a controlled ramp. |
| PC or phone disconnects | Recording or control can stop. Keep the configured live mix and inter-box timing running independently. |
| Master loses power | The PC interface and master-dependent routes are lost. Local fallback policies remain open. The diagram assumes no automatic takeover or redundant return path. |

## Reference checks

Checked 13 December 2026 for [R12](../research/README.md). These examples identify work to test. Expansion signaling, protocol and driver remain open.

- The [Yamaha DME7 reference manual, “Daisy-chain connection”](https://manual.yamaha.com/pa/processor/dme7/en/04_about_dante_en.html) describes accumulating delay and the effect of a broken cable in one commercial implementation. Its limits apply to that implementation.
- The [Audinate Dante Virtual Soundcard guide, version 4.5.x, “About Dante Virtual Soundcard”](https://dev.audinate.com/GA/dvs/userguide/webhelp/content/about_the_dante_virtual_soundcard.htm) illustrates how software exposes Ethernet audio to Windows ASIO applications. No dependency on that product is assumed. Compare open implementations and distribution terms before [ADR-010](../decisions/README.md).

## Optional monitoring across the group

[![Six modules with one active TX card on M3 serving one engineer](visuals/28-linked-cue.svg)](WIRELESS-MONITORING.md#from-the-stage-to-the-headphones)

One active FLEX Monitor TX card in any supported module is sufficient. Select M6 input 04 on the app or a compatible surface. With the card in M3, the group matrix routes that source through M5 and M4 to M3. M1 can remain the USB master. The card receives only the selected stereo pair and sends it to the engineer’s RX. The PC interface and number of wired sends stay unchanged. Verify tap identity, timing, routing capacity and loss of the source or TX module under [V20](../validation/TEST-PLAN.md#flex-monitor-validation).
