# Linked mixers · One network audio device

[Product guide](PRODUCT-CONCEPT.md) · [Network architecture](../decisions/ADR-010.md) · [Bandwidth planner](bandwidth.html) · [Tests](../validation/TEST-PLAN.md)

**System target** · One to six identical BETTY units, one timing leader, one PC connection anywhere in the line and one control view. Each unit keeps its own FPGA, analog front end, physical XLR connectors and AC supply. The group presents **one logical Main L/R**.

## One console for the entire line

The [operator preview](../../control-ui/README.md#try-a-linked-stage) uses one sideways-scrolling strip row across all members. Every input has one fader, name, pan, independent EQ, dynamics and guarded phantom state. Unit and FLEX numbers identify the socket. The master and global mute stay accessible while the row moves. Monitor sends use the same ordering and one chosen AUX at a time.

New units start with FLEX 01–08 as inputs and 09–12 as outputs. A two-unit default has 16 inputs, eight monitor outputs and one separate Main L/R. The controller should expose stable member IDs, their order, capabilities and the scene master to both web and native clients. The [scene trial](../../control-ui/README.md#save-a-linked-show) saves a named snapshot on that master. Recall checks membership and restores the labels, patch, processing, sends, faders and Main assignment in a muted preview. Phantom power, solo and file playback stay off. A changed chain must never silently map settings to different physical ports. The [simulator](../../control-ui/tools/README.md) tests persistence across clients and restarts. Production storage, master replacement, control ownership, readback and synchronized activation across devices remain open.

The current preview assigns one PA pair to Betty 01 by default. In System the engineer can select another unit. This is a proposed physical policy. The PC gateway and timing leader do not choose the PA output. Other fixed XLR pairs are reserved and silent in the preview. The other PHONES endpoints would need the same Main mix distributed to them. Never silently repurpose a pair as AUX. On removal of the PA unit require a muted review before resuming.

**FPGA gap.** Current systems exchange raw slots and compute separate local output rows. A single mix with every input processed needs new transport or synchronized partial stereo sums. The [wide stereo sum experiment](../../fpga/experiments/main_pair/README.md#collecting-one-group-main) evaluates a possible byte layout and final adder. Prove equal sample alignment and headroom across contributions, apply Main dynamics once, preserve the individual AUX taps, and measure the extra LINK and schedule cost. The [resource screen](../../control-ui/FEATURES.md#admission-and-control) explains why 72 input positions alone cannot guarantee 72 simultaneous panned routes into a single existing bus engine.

## How to connect the boxes

1. Connect rear LINK B to LINK A of the next box. For six units use five jumpers. Leave the ends open. Keep these ports off the general LAN.
2. Connect the front NETWORK port of **any** unit to the PC directly or through a suitable wired network. Establish a BETTY session. The serving box is the computer-facing master, also called the gateway. The same Gigabit path serves multichannel audio, discovery, configuration and control. Use the Wi-Fi hotspot for browser control only.
3. Confirm unit IDs, channel labels, clock lock and routes. Select a BETTY Virtual Soundcard profile on the computer. Use USB-C on that same box for local audio. The timing leader can be a different box.

## When both cables are connected

Example with three units in their default 6-in, 6-out layout and the PC using NETWORK on M3. These are proposed names for the PC software.

| Connection | What the engineer should see | Available channels |
| --- | --- | --- |
| NETWORK on M3 | BETTY Network · Full chain | 18 inputs and 18 returns in this direct profile |
| USB-C on M3 as well | BETTY M3 USB · Local | M3’s six inputs and six returns |
| USB-C on M1 instead | No active USB audio on M1 | M3 continues to serve NETWORK |

Let the engineer choose the interface. Default to NETWORK for a new group session and keep a running choice until explicitly changed. Do not add the USB channels to the group count. The same microphone could be present on both devices. Use one playback source per destination by default. Change the return with a short transition. Never silently switch a running show to a different computer return after a disconnect.

The standard USB device and the installed BETTY Virtual Soundcard have separate software paths. A DAW can limit its active devices. Windows provides [USB Audio 2.0 support](https://learn.microsoft.com/en-us/windows-hardware/drivers/audio/usb-2-0-audio-drivers). For example, [Steinberg’s built-in ASIO driver](https://helpcenter.steinberg.de/hc/en-us/articles/17863730844946-About-the-Steinberg-built-in-ASIO-Driver) limits device selection. BETTY’s network driver, USB firmware, device chooser and operating-system enumeration are future work.

## How the serving box changes

A stable line elects one timing leader. The FPGA model uses a shared preferred ID if present, otherwise the lowest valid ID. After synchronization and route activation, the leader grants PC service to a box with Ethernet carrier and a confirmed PC session. A bare switch connection cannot take over. The grant stays with the current box while its session is live. With no session, local USB defaults to the timing leader after a guard interval. USB cables alone never move the NETWORK role.

Moving the PC from M3 to M1 releases M3’s grant and enables M1’s local USB audio when the new grant arrives. The local mixer continues. Computer audio can pause during the handoff. Re-establish the stream with the same channel map before unmuting. See the [FPGA handoff and its assumptions](../../fpga/docs/INTEGRATION-INTERFACE.md#pc-connection-handoff).

## Connection examples

![End master with two and six modules](visuals/20-daisy.svg)

![Interior master with neighbours on both sides](visuals/21-middle.svg)

The six-box example with M3 as master has two neighbours. M1 traverses two links and M6 traverses three to reach M3. A cross-stage M1-to-M6 route still spans five links. The port names indicate cabling order. Both directions carry audio. The master role is independent of physical position and channel numbering.

## Group channel map

Use stable module IDs and local socket numbers. Store a show order separately. An input can keep its DAW track after a different unit becomes master. Outputs map to playback destinations. A muted or missing channel should stay silent until the operator confirms a remap.

| Example with PC at M3 | Capture tracks | Playback returns | Local USB |
| --- | --- | --- | --- |
| M1 | 01–06 | 01–06 | Disabled |
| M2 | 07–12 | 07–12 | Disabled |
| M3 | 13–18 | 13–18 | Its own six inputs and six sends |
| M4 | 19–24 | 19–24 | Disabled |
| M5 | 25–30 | 25–30 | Disabled |
| M6 | 31–36 | 31–36 | Disabled |

This is one direct 6/6 profile. A fixed-slot or custom virtual profile may allocate inactive slots and additional buses. A fixed MAIN L/R XLR carries its corresponding local bus in every profile. The connector itself consumes no computer payload. Add two playback streams per unit only if the DAW explicitly returns a stereo feed to every Main bus.

## Expansion totals

![One to six modules and default payload](visuals/25-scale.svg)

For U units and I FLEX inputs, physical FLEX outputs = 12U − I. Fixed Main outputs = 2U. At U = 6 there are 72 FLEX positions and 12 dedicated Main outputs. With 36 inputs that is 36 FLEX outputs and 12 fixed outputs, or 48 physical line outputs. There are still only 36 computer playback streams in the default profile.

The [BETTY-Link specification](../../fpga/docs/BETTY-LINK-PROTOCOL.md) separates the common audio record from the two physical candidates. Use CAT5e or CAT6 and the rear RJ45s for this study. Cable performance is unverified.

## First bandwidth check

Use 32 bits per transported sample for 24-bit audio. For each direction, payload in Mbit/s = streams × sample rate in Hz × 32 / 1,000,000. Divide by 1,000 Mbit/s per direction for the fraction of nominal full-duplex Gigabit throughput.

| Rate | 36 capture, Mbit/s | 36 playback, Mbit/s | Nominal share each way | 48 playback with Main returns, Mbit/s | 72 streams in one direction, Mbit/s |
| --- | ---: | ---: | ---: | ---: | ---: |
| 48 kHz | 55.296 | 55.296 | 5.53% | 73.728 | 110.592 |
| **96 kHz** | **110.592** | **110.592** | **11.06%** | **147.456** | **221.184** |
| 192 kHz | 221.184 | 221.184 | 22.12% | 294.912 | 442.368 |

The last column models an extreme FLEX assignment, independent of the 36/36 example. With all 72 FLEX positions as outputs and twelve additional computer returns at 192 kHz, 84 playback streams would require 516.096 Mbit/s. The 192 kHz rows are feasibility calculations only.

[Try different splits, master locations and rates](bandwidth.html). Packet headers, timing, management, link-layer overhead, buffers and guard bands are extra. Do not interpret unused nominal bandwidth as guaranteed headroom.

## What must run inside each box

The FPGA processes local channels and forwards scheduled intermodule samples. Determine link coding, framing and timing separately from the NETWORK budget. For a direct map with six inputs per box, an end master receives 30 remote inputs on its nearest link. With M3 as master, its two branches deliver 12 and 18 remote inputs. At 96 kHz these represent 92.160 Mbit/s versus 36.864 and 55.296 Mbit/s of sample payload. Reverse streams, cross-stage sends, timing, reserved slots and control need their own budget.

Define deterministic transfer slots, sample sequence and time reference. Bound per-hop delay and align local and remote feeds before summing. Reserve a bounded mechanism for topology and commands so the master can discover and control remote units. Do not expose the rear ports as general LAN connections. Compare clock recovery and failure modes on a two-unit bench before scaling.

## If a cable or box fails

| Event | Intended containment |
| --- | --- |
| PC or NETWORK loss | Mute stale computer returns, retain autonomous live paths and last validated settings. |
| Wi-Fi or browser loss | Keep mixing. Restore authoritative state on reconnect. |
| LINK interruption or missing unit | Flag affected routes, silence invalid samples and hold track identities. Keep unaffected local paths. |
| Duplicate master or sync loss | Inhibit unsafe group routes. Do not reassign control silently. Decide recovery policy after fault tests. |
| PC moves | Retire the old grant and its USB audio. Keep clock lock and stable slot identities. Reconnect computer streams explicitly. |
| Timing leader lost | Quiesce group streams, rebuild topology and lock, confirm channel identity and restart with a new epoch. |

[Six-unit rack drawing](visuals/16-stack.svg) · [USB behaviour](../decisions/ADR-004.md) · [Verification plan](../validation/TEST-PLAN.md#v23-network-audio-and-control)
