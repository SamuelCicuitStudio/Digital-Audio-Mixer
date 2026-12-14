# FLEX Monitor · optional engineer monitoring

[Product guide](PRODUCT-CONCEPT.md#monitoring) · [Evidence and budgets](../research/WIRELESS-FEASIBILITY.md) · [Planned tests](../validation/TEST-PLAN.md#flex-monitor-validation) · [Release sequence](../ROADMAP.md#optional-flex-monitor)

**The standard mixer is a complete live mixer with an empty expansion slot.** Its price and operation should be independent of the dedicated radio kit. A sound engineer who wants to walk the venue while checking a single source could add the kit later. No transmitter, monitor antenna or wearable comes with the standard mixer.

[![Standard mixer, empty slot, optional card insertion, fitted mixer and receiver](visuals/27-flex.svg)](visuals/27-flex.svg)

## What changes at a show

| Task | Standard mixer | With the future kit |
| --- | --- | --- |
| Mix the show | Use a phone, tablet or computer over Wi-Fi or Ethernet. The FPGA runs the mix. | Same controls and live signal path |
| Hear the house mix | PHONES, phone and PC monitoring play Main L/R. Phone playback is a software feature over the ordinary network. | Same destinations and fixed sources, even when auditioning another source |
| Feed the band | Assign physical line outputs to wired AUX mixes. | Same cables, outputs and mixes |
| Check a vocal while walking the room | The private radio cue is unavailable. | Choose the vocal on the app or a compatible control surface. Hear it in wired headphones plugged into FLEX Monitor RX. |
| Add more mixers | Link up to six, each with an empty slot. | One active TX card in any supported module serves one engineer across the group. |

The kit consists of **FLEX Monitor TX**, a removable transmitter card with a compatible external antenna, and **FLEX Monitor RX**, a wearable stereo receiver with a belt clip and USB-C charging cable. The mixer keeps all twelve assignable sockets and the separate Main pair. The cue takes no analog output. Wireless stage mixes for musicians, wireless microphones and wireless instrument receivers are outside this project phase.

## What the engineer selects

The FPGA monitoring matrix selects **one stereo feed**. The engineer may audition a microphone or instrument channel before or after processing, a physical or virtual AUX bus, Main L/R, a subgroup, an effects return or another available source on any linked mixer. Include pre-fader listen (PFL) and after-fader listen (AFL). Specify the tap, mono presentation, gain and switching fade before user tests.

The app or a compatible control surface sends a source selection. A surface would use a supported control interface. USB-C remains a device connection to the PC. Browsing channels, choosing a cue or muting the pack must leave the PA, band, recording and Main-only listening feeds alone. Show the module, source and tap in the app. If the source vanishes, mute the cue and report it. Never substitute a different channel with the same local number.

![An engineer uses a phone to select a vocal and hears the dedicated receiver through wired headphones](visuals/22-radio.svg)

## From the stage to the headphones

Suppose M1 connects to the computer and M3 contains the only TX card. The engineer selects M6 input 04. The group routes the selected audio over LINK through M5 and M4 to M3. The transmitter can move to another supported unit with power off. Its location is independent of the USB master. With zero cards, leave the optional function unavailable. Behaviour for multiple fitted cards remains open, with at most one active transmitter for this use.

[![One stereo route from M6 to M3 and the engineer’s headphones](visuals/28-linked-cue.svg)](visuals/28-linked-cue.svg)

In the proposed 96 kHz operating mode, convert the selected stereo pair to 48 kHz with a low-delay filter before the card. The FPGA supplies digital PCM over I²S. The TX radio sends only this pair. The RX recovers timing, buffers jitter and converts to analog for the headphone output. Continued listening must work with phone playback stopped, without Linux audio processing or conventional Bluetooth audio. A phone used as the controller never relays the private stream.

## Motherboard reservation

Reserve the **same empty slot on every module** during the standard design. Evaluate a keyed edge connector similar in handling to compact memory cards, or a locking board-to-board connector. The drawing illustrates insertion only. Mechanical and electrical compatibility with PC memory or M.2 is outside the concept.

| Interface group | Conceptual purpose |
| --- | --- |
| Stereo I²S from FPGA | PCM data, bit clock, word select and an audio master clock reference if needed |
| SPI and I²C | Configuration and status, with I²C EEPROM for card type and revision |
| Interrupt and synchronization | Service events and timing alignment with the mixer |
| Presence, reset and enable | Detect a fitted card and keep an absent or unrecognized option inactive |
| Power, ground and spare contacts | Reserve supply capacity, returns and contacts for future expansion |

**Install or remove only with mixer power off.** At startup, detect and identify the card before enabling it. If absent or unsupported, keep the normal audio clocks, mute control, boot process, links, network control and USB independent. A failed card must not stall the FPGA. Validate the power margin and fault isolation before approving a motherboard.

Allow approximately **35 × 25 mm** for the TX board alone. Reserve additional volume for the socket, retention, removal, shielding and antenna lead. Evaluate the front reservation at [X 225.5, Y 10.5 mm](../decisions/ADR-008.md#front-coordinates) behind the FLEX cap. The Wi-Fi mount sits 15 mm away. Check radio coexistence and both hinge sweeps. Keep RF and power noise away from preamps, phantom circuitry, clocks and USB 3.0. Check a loaded rack and antenna movement. The exact position, connector, pin count, pinout, voltage levels, power allocation, keep-outs and attachment remain open. No board fit is established.

## Two optional products

**FLEX Monitor TX** takes stereo PCM directly. It needs no analog input, preamp, ADC or audio DAC. Evaluate a Nordic nRF54L15 to handle packetization, scheduling, pairing, synchronization, encryption and transmission. Compare its own output with an nRF21540 front end and adjustable power. Provide for a Nordic-recommended RF reference oscillator, local regulation, card ID and an external 2.4 GHz antenna. The audio clock and RF reference have different jobs.

**FLEX Monitor RX** is a lightweight battery-powered headphone receiver for the engineer. Aim for **40 × 50 × 18 mm** including the closed clip. Prioritize comfort, battery runtime and small size over a display. Compare an internal PCB or chip antenna, nRF54L15, optional nRF21540 receive front end, TAD5212 stereo DAC/headphone driver, nPM1300 power management and a 500–800 mAh rechargeable LiPo. Include USB-C charging, a 3.5 mm stereo jack and provision for SWD test pads.

![FLEX Monitor RX front, clip, edge, top and charging port](visuals/09-receiver-views.svg)

Use physical power, volume wheel or encoder, mute and pairing controls. Show battery and link status without requiring a screen. The arrows choose a compatible range where supported. A display may identify the selected source. The receiver cannot browse mixer channels. Pairing and any return control traffic are separate questions from the one-way audio path.

Require a hearing-protection limiter, controlled fade or mute on signal loss and automatic reconnection to the intended feed. Validate output limits, loss and recovery on instrumented loads before listening tests. These are requirements awaiting verification.

## What must be proven

The [feasibility review](../research/WIRELESS-FEASIBILITY.md) separates candidate parts, manufacturer data, calculations and performance targets. A stable link with predictable recovery takes priority over minimum delay. The [kit tests](../validation/TEST-PLAN.md#flex-monitor-validation) govern the optional release. The standard mixer only needs its [empty-slot and reservation checks](../validation/TEST-PLAN.md#v19-standard-mixer-with-empty-slot).
