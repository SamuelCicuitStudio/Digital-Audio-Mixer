# Linked mixers · One network audio device

[Product guide](PRODUCT-CONCEPT.md) · [Network architecture](../decisions/ADR-010.md) · [Bandwidth planner](bandwidth.html) · [Tests](../validation/TEST-PLAN.md)

**System target** · One to six identical BETTY units, one master anywhere in the line and one control view. Each unit keeps its own FPGA, analog front end, local Main buses and AC supply.

## How to connect the boxes

1. Connect rear LINK B to LINK A of the next box. For six units use five jumpers. Leave the ends open. Keep these ports off the general LAN.
2. Select one master. Connect its front NETWORK port to the PC directly or through a suitable wired network. The same Gigabit path serves multichannel audio, discovery, configuration and control. Use the Wi-Fi hotspot for browser control only.
3. Confirm unit IDs, channel labels, clock lock and routes. Select a BETTY Virtual Soundcard profile on the computer. The master’s USB-C port is a local interface. Secondary USB audio is disabled.

![End master with two and six modules](visuals/20-daisy.svg)

![Interior master with neighbours on both sides](visuals/21-middle.svg)

The six-box example with M3 as master has two neighbours. M1 traverses two links and M6 traverses three to reach M3. A cross-stage M1-to-M6 route still spans five links. The port names indicate cabling order. Both directions carry audio. The master role is independent of physical position and channel numbering.

## Group channel map

Use stable module IDs and local socket numbers. Store a show order separately. An input can keep its DAW track after a different unit becomes master. Outputs map to playback destinations. A muted or missing channel should stay silent until the operator confirms a remap.

| Example at M3 master | Capture tracks | Playback returns | Local USB |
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

#The [BETTY-Link specification](../../fpga/docs/BETTY-LINK-PROTOCOL.md) separates the common audio record from the two physical candidates. Use CAT5e or CAT6 and the rear RJ45s for this study. Cable performance is unverified.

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
| Master change | Quiesce affected streams, rebuild discovery and clock lock, disable former master USB audio, verify channel identity and restart with explicit confirmation. |

[Six-unit rack drawing](visuals/16-stack.svg) · [USB behaviour](../decisions/ADR-004.md) · [Verification plan](../validation/TEST-PLAN.md#v23-network-audio-and-control)
