# BETTY · Modular digital audio system

[Handbook](../README.md) · [Requirements](../REQUIREMENTS.md) · [Hardware fit](../../mechanical/README.md) · [Gallery](visuals/README.md)

**Concept · BTY-12**. A sound engineer can run a show from one box with a browser, or connect up to six units for a shared stage patch. Each unit uses a single [Artix-7 XC7A200T](../decisions/ADR-003.md) for real-time sound and intermodule audio. The controller hosts the interface and configuration.

![Local USB, shared NETWORK, two LINK ports and Wi-Fi control](visuals/18-ecosystem.svg)

## One box in two setups

Use the same lightweight chassis on a table or secure it to a rack tray. The front is the patch side. The two rear LINK ports and power connectors stay accessible for installed cabling.

### Front panel

![Two rows of six FLEX sockets, fixed Main XLRs, Wi-Fi, NETWORK, USB-C and headphones](visuals/02-front.svg)

Read I/O 01–06 above 07–12. Each FLEX position takes one plug. The two male XLRs always carry **MAIN L and MAIN R**. They stay available in every patch, even with all twelve FLEX sockets used for microphones. Six boxes provide twelve fixed Main outputs in addition to 72 FLEX positions.

### Assign a socket

[Try the offline patch planner](patch-planner.html). The operator default is 8/4. The example below starts from a 6/6 preset. A guest microphone can replace the send on I/O 09, giving seven inputs and five sends. Positions keep their numbers. Each FLEX socket has a single direction, giving 4,096 binary maps per unit. Plug type and signal route are separate choices.

![Six patches using the same twelve sockets](visuals/19-allocation.svg)

### Cables for the NCJ6FA-H

All twelve numbered positions use the same [Neutrik NCJ6FA-H](https://www.neutrik.com/en/product/ncj6fa-h). Each combines a female three-pin XLR receptacle and a 6.35 mm TRS jack. **Software selects IN or OUT for the whole socket.** The engineer chooses one plug. Changing the plug style does not set the direction or add another channel.

| Software role | Mixer end of the cable | Other end | Phantom |
| --- | --- | --- | --- |
| IN · XLR | Male XLR into the numbered combo | Microphone or balanced source | Off by default. Enable only for a compatible XLR microphone. |
| IN · jack | 6.35 mm TRS plug | Balanced line source | Off |
| OUT · XLR | Male XLR into the numbered combo | Custom lead matched to a balanced line input | Off at both devices |
| OUT · jack | 6.35 mm TRS plug | Balanced line destination | Off at both devices |
| Fixed MAIN L or MAIN R | Female XLR cable end | Balanced line destination | Off |

**Custom XLR output example.** For a numbered combo feeding a female XLR line input, the lead needs a male XLR plug at each end. Mark both ends with the socket ID, destination and signal direction. For example, label one end “M1 I/O 09 OUT” and the other “Monitor amp LINE IN”. Keep these leads separate from microphone cables. Check the destination for external phantom or another active output before connecting. Never connect two driven outputs.

The [connector drawing](visuals/06-connectors.svg) shows the four intended combinations. Balanced TRS is the working jack format. Unbalanced TS compatibility remains open. Neutrik specifies the physical receptacle. Software-controlled direction, contact selection, level handling, muting and protection depend on mixer hardware that still needs validation. Check [phantom voltage limits](../research/POWER.md#connector-voltage-review) before approving the design.

### Changing direction

1. In the proposed app, select a module and I/O number. Review the existing route, phantom state and any affected recorder, monitor or cue before choosing the new direction.
2. Confirm the change. The mixer mutes that position, disables phantom and the previous path, and verifies the previous drive or phantom voltage has cleared. Incompatible routing stays disconnected.
3. Follow the repatch prompt. Check the cable and the device at the other end. Neither plug type identifies whether the far end is a source or a destination.
4. Confirm the new role and route. Verify the input level or send destination before unmuting. On a fault or interrupted change, leave that path muted and show the reason. Keep other routes running. Apply the same checks to show recall and linked modules.

See [V18](../validation/TEST-PLAN.md#v18-socket-direction) for verification. The app workflow, switching circuitry, sensing method and timing remain proposals.

The PHONES jack takes the same 6.35 mm plug diameter as the centre of each combo socket. PHONES carries stereo headphones. A numbered TRS socket carries one balanced line channel in the direction selected in the app.

### Front control strip

| Mark | Purpose |
| --- | --- |
| WI-FI | One hotspot antenna for browser control, settings and meters. |
| NETWORK | One Gigabit RJ45 for computer audio, control, configuration and discovery. The PC may connect here on any member of a locked chain. |
| USB-C + PD | One USB 2.0 High-Speed device for local audio and service. Charging remains a separate power proposal. |
| PHONES and LEVEL | Local 6.35 mm stereo headphone output for Main L/R. The knob changes only this jack. |

There is no display or panel meter. The browser should show unit identity, role, socket map, levels, phantom state, clock lock, link health and faults. Keep the last validated mix running when the browser closes.

### Rear panel

![LINK A and B with IEC, local power rocker and rack AC IN and OUT](visuals/03-rear.svg)

Connect LINK B to the next unit’s LINK A. Leave the two ends open. These two RJ45s are dedicated to intermodule audio and timing. Keep them separate from the computer LAN. Every module gets its own power lead. The [chain guide](LINKED-MIXERS.md) covers master placement and disconnections.

### Hotspot antenna

The single WI-FI connection serves mixer control. Test the hotspot on both intended bands with a populated rack and a fitted lid. There is no wireless audio path, wearable accessory, auxiliary antenna connector or internal radio expansion slot.

### Where the power goes

Use the lower IEC inlet for a standard PC power cord or the upper TRUE1 pair for rack power. Choose only one feed. The rocker controls this mixer in either mode. AC OUT may remain live. Each linked mixer requires its own internal supply. The [rear-panel study](../research/POWER.md#can-several-mixers-share-one-ac-feed) proposes one incoming lead to the top or bottom mixer and a dedicated AC OUT to the next AC IN. The permitted chain length remains open. A single BETTY targets one-cable playback and capture from a PC with sufficient USB-C power output. The current circuit still needs the separate DC feed. [Explore the proposed operating modes](power-modes.html). Budget the analog stages, P48, converter rails, FPGA, management controller, clocking, three wired interfaces, Wi-Fi, local USB interface, PHONES, cooling and possible USB charge load together. The internal 24 V rail and illustrative 45 W load budget are [sizing examples](../research/POWER.md).

### Phone charging only

Use local AC and choose charging without USB audio. After a valid attachment, offer the approved 5 V output. A phone and PC cannot use the same socket at the same time. The current power controller lacks both power paths.

### Recording while charging

A compatible host may be able to receive charging power while it runs a local audio session. Test the [proposed power roles](../decisions/ADR-004.md#role-changes) independently of USB speed. A charge refusal must leave a valid audio session usable. No charging rating has been approved.

### Freestanding and rack use

![One unit secured to a 2U tray](visuals/23-rack.svg)

The [238 × 80 × 140 mm enclosure](../decisions/ADR-008.md) includes the pressed BETTY mark. Handles and feet bring the detailed assembly to 278 × 83 × 177.35 mm before cables and antenna. One unit per 2U tray gives a nominal 12U stack for six units. Verify tray thickness, airflow and cable clearance.

### Fit check

1. Print the [four sheets](visuals/mockup-a4.pdf) and [panel labels](../../mechanical/labels/Betty-labels-A4.pdf) at 100%. Measure each 50 mm bar.
2. On an unpowered mock-up, check latch release and plug access in both rows with the output pair, antenna, NETWORK, USB-C and PHONES occupied. Try the largest cable boots with LEVEL at both extremes.
3. Check handle strength, cover removal, air path and rear power and link access on the tray. Resolve the known [panel contacts](../../mechanical/README.md#connector-checks) before machining. Record [V11](../validation/TEST-PLAN.md#v11-mixer-fit).

## Monitoring

![Main L/R at PHONES, AUX to the band and Main to the PA](visuals/17-listening.svg)

Listen to Main L/R through the engineer’s wired PHONES output. Feed the band with balanced AUX sends into powered wedges or wired in-ear amplifiers. Wi-Fi changes the mix and displays meters. Audio to a computer travels over a cable.

The proposed [mono headphone mode](CONTROL-PLAN.md#mono-headphones-on-flex) would let each musician plug into a FLEX jack and hear an individual AUX in both ears. With eight inputs, four jacks remain for monitoring. A box receiving its audio from another unit could devote all twelve to musicians. [Try the silent controls](power-modes.html#auxStudy). C1 still needs external amps.

## At the event

| Mode | Computer audio | Mixer control |
| --- | --- | --- |
| Standalone | No host needed | Wi-Fi or NETWORK |
| Local audio interface | USB-C on this unit | Wi-Fi or NETWORK |
| Single network interface | NETWORK | Same cable or Wi-Fi |
| Linked system | BETTY Virtual Soundcard via NETWORK on the serving unit | Same cable or Wi-Fi |
| USB on the NETWORK serving unit | That unit’s local channels only | Wi-Fi or NETWORK |

Disable USB audio on every secondary while linked. The USB service policy during a live show is still open. See [USB profiles](../decisions/ADR-004.md) and [shared Ethernet](../decisions/ADR-010.md).

### Example patch list

| Destination | Example |
| --- | --- |
| FLEX 01–06 | Four microphones and a stereo keyboard |
| FLEX 07–08 | Two mono AUX sends for stage monitors |
| FLEX 09–10 | A stereo AUX pair for a wired in-ear amplifier |
| FLEX 11–12 | Two zone feeds |
| MAIN L/R | Main L/R to the PA |
| PHONES | Main L/R for the engineer |
| NETWORK | Computer running the DAW and browser |
| WI-FI | Tablet for stage adjustments |

With six identical patches the direct computer profile has 36 recording and 36 playback channels before any additional virtual returns. [Change the counts and sample rate](bandwidth.html) to plan another show.
