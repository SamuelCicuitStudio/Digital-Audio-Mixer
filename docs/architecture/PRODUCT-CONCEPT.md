# Compact mixer and optional FLEX Monitor

[Overview](../../README.md) · [All images and sources](visuals/README.md) · [Connections](#one-box-in-two-setups) · [Rack](#freestanding-and-rack-use) · [Receiver](#monitoring) · [Event example](#at-the-event) · [Linked mixers](LINKED-MIXERS.md)

**External concept · S015.** A sound engineer can patch twelve analog sockets in any combination of inputs and outputs. Main L/R has its own pair of physical connectors. The starting layout uses six inputs, six line sends and both mains. The standard mixer has Wi-Fi and Ethernet, plus an empty slot for the [future FLEX Monitor kit](WIRELESS-MONITORING.md).

[![Compact tabletop mixer with twelve numbered I/O sockets and a dedicated Main column](visuals/01-compact.png)](visuals/02-front.svg)

| Product | Working dimensions | Installation |
| --- | --- | --- |
| Mixer | 238 mm wide × 80 mm high × 140 mm deep | Table or one per 19-inch 2U tray |
| Optional FLEX Monitor TX | About 35 × 25 mm before connector, retention and antenna space | Power-off installation only |
| Optional FLEX Monitor RX | About 40 × 50 × 18 mm including closed clip | Wearable, under 80 g target |

[3D case and mixer models](../../mechanical/README.md) · [Three views at one scale](visuals/29-envelope.svg) · [Compare at the same scale](visuals/13-comparison.svg) · [Full-size print sheets](visuals/mockup-a4.pdf) · [Case selection and coordinates](../decisions/ADR-008.md)

## One box in two setups

The [component selection and board plan](../../mechanical/PACKAGING.md) use a 64 × 48 OLED, five shared status lamps and a 3.5 mm stereo PHONES jack. The rear uses a maintained toggle and separate B-series control and D-series chain connectors. Treat these part numbers as mechanical candidates.

### Front panel

![Upper row I/O 01–06, lower row I/O 07–12, separate Main L and R, summary screen and PHONES](visuals/02-front.svg)

Read the numbers left to right. Each row holds six assignable sockets. The seventh column holds the two fixed male XLRs. A slim strip beside them carries the screen, five shared lamps and the Main headphone jack. This gives **14 program connections plus PHONES**.

| Mark | Starting patch | What can change |
| --- | --- | --- |
| I/O 01–06 | Six mic or line inputs | Any individual position can become a line output. |
| I/O 07–12 | Six balanced line outputs | Any individual position can become a mic or line input. |
| MAIN L and R | Stereo PA feed | Always outputs. They consume zero positions from the twelve. |
| PHONES | Main L/R only | An optional engineer cue never changes this jack. |
| Screen and shared indicators | Module ID, input and output totals, USB, LAN, SYNC, SYS and SIG | Show channel levels, clipping, phantom state and the port map in software. No individual meter lamps on the panel. |

### Assign a socket

[Open the patch planner source](patch-planner.html) and download the HTML file from GitHub. Open it locally. Tap a numbered socket to change direction and its XLR/TRS button to choose a cable. The planner totals the leads for each role and prints a show patch. The planner simulates the choices. It has no connection to a mixer.

![Direction examples with one IN or OUT per numbered position and the same Main L and R](visuals/19-allocation.svg)

**Example.** A guest needs another microphone. Starting at 6/6, free I/O 09 from its send and assign it to input. The same box now has seven inputs and five sends, plus both mains. If I/O 02 is no longer needed as an input, set it to output for a new send. You are back to 6/6 with a different socket map. Every other position keeps its number.

The operator chooses the direction of a physical socket separately from the signal routed to it. An output can take a monitor mix or another permitted line feed. The number of independent mixes still depends on the audio engine. Each socket has one role at a time, so inputs + assignable outputs = 12. A role can be muted or unused. All 4,096 binary assignments are in scope, including 12/0 with Main L/R available and 0/12 fed from playback or linked sources.

### Cables for the NCJ6FA-H

All twelve numbered positions use the same [Neutrik NCJ6FA-H](https://www.neutrik.com/en/product/ncj6fa-h). Each combines a female three-pin XLR receptacle and a 6.35 mm TRS jack. **Software selects IN or OUT for the whole socket.** The engineer chooses one plug. Changing the plug style does not set the direction or add another channel.

| Software role | Mixer end of the cable | Other end | Phantom |
| --- | --- | --- | --- |
| IN · XLR | Male XLR into the numbered combo | Microphone or balanced source | Off by default. Enable only for a compatible XLR microphone. |
| IN · jack | 6.35 mm TRS plug | Balanced line source | Off |
| OUT · XLR | Male XLR into the numbered combo | Custom lead matched to a balanced line input | Off at both devices |
| OUT · jack | 6.35 mm TRS plug | Balanced line destination | Off at both devices |
| Fixed MAIN L or MAIN R | Female XLR cable end | PA line input | Off |

**Custom XLR output example.** For a numbered combo feeding a female XLR line input, the lead needs a male XLR plug at each end. Mark both ends with the socket ID, destination and signal direction. For example, label one end “M1 I/O 09 OUT” and the other “Monitor amp LINE IN”. Keep these leads separate from microphone cables. Check the destination for external phantom or another active output before connecting. Never connect two driven outputs.

The [connector drawing](visuals/06-connectors.svg) shows the four intended combinations. Balanced TRS is the working jack format. Unbalanced TS compatibility remains open. Neutrik specifies the physical receptacle. Software-controlled direction, contact selection, level handling, muting and protection depend on mixer hardware that still needs validation. Check [phantom voltage limits](../research/POWER.md#connector-voltage-review) before approving the design.

### Changing direction

1. In the proposed app, select a module and I/O number. Review the existing route, phantom state and any affected recorder, monitor or cue before choosing the new direction.
2. Confirm the change. The mixer mutes that position, disables phantom and the previous path, and verifies the previous drive or phantom voltage has cleared. Incompatible routing stays disconnected.
3. Follow the repatch prompt. Check the cable and the device at the other end. Neither plug type identifies whether the far end is a source or a destination.
4. Confirm the new role and route. Verify the input level or send destination before unmuting. On a fault or interrupted change, leave that path muted and show the reason. Keep other routes running. Apply the same checks to show recall and linked modules.

See [V18](../validation/TEST-PLAN.md#v18-socket-direction) for verification. The app workflow, switching circuitry, sensing method and timing remain proposals.

### Rear panel

![Standard rear with the hotspot antenna at left and covered FLEX position at right](visuals/03-rear.svg)

Facing the back of the mixer, read the panel from left to right. Only the Wi-Fi antenna is present as standard. The [dimensioned layout](../decisions/ADR-008.md#rear-coordinates) reserves space for eight features in one row.

| Panel label | What connects here |
| --- | --- |
| WI-FI · HOTSPOT | The purple antenna serves the built-in dual-band Wi-Fi hotspot. Connect a phone, tablet or computer to control the mixer. |
| USB-C · TO PC | The mixer is a USB 3.0 audio device. The PC is the host for recording and playback. In a chain, connect only the master to the PC. |
| ETHERNET · CONTROL | The green Gigabit Ethernet port gives the app a wired control path and Main L/R monitoring. |
| LINK A | Connect the previous mixer’s LINK B here. Leave A open on the first unit. |
| LINK B | Connect to the next mixer’s LINK A. Leave B open on the last unit. |
| DC IN | Connect the mixer’s own DC supply here. The fit model uses a PJ-063AH barrel jack. Final voltage, current and retention remain open. |
| POWER · ON / OFF | Use the toggle to request power on or off for this mixer. Each linked unit has its own switch. |
| FLEX · RESERVED | Covered on the standard mixer. With the future kit fitted, this position takes the external RF TX antenna. |

A standalone mixer leaves both LINK sockets open. The [chain drawing](visuals/16-stack.svg) shows why a middle mixer uses both. The green network port stays available in either setup. The current mixer has no USB-A connector or USB host mode. Direct USB control surfaces are deferred.

### Hotspot antenna

The purple antenna serves the standard hotspot. Control and Main L/R playback use the ordinary network. Ethernet provides a wired alternative. Both work with the slot empty.

[![Standard mixer and a mixer with the removable FLEX Monitor transmitter](visuals/27-flex.svg)](WIRELESS-MONITORING.md)

Only a module fitted with FLEX Monitor TX needs the second, amber antenna. It carries one stereo cue directly to the sound engineer. The antenna hardware and clearances remain open.

### Where the power goes

The concept uses a separate DC lead for each mixer. Route it along the rear of the rack with strain relief and leave the switch reachable. The mixer must work without computer power. The [power study](../research/POWER.md) uses 24 V as an example. Inlet type, supply rating and mounting remain open. The optional receiver has its own rechargeable battery and a bottom USB-C charging port.

### Freestanding and rack use

![Compact mixer secured on a 19-inch tray with open space on either side](visuals/23-rack.svg)

Use the [238 × 80 × 140 mm case study](../decisions/ADR-008.md) on a table or a secured rack tray. The two dedicated mains add a seventh column and 28 mm to the previous 210 mm sketch. Two boxes would require 476 mm of clear shelf width before fasteners or gaps. Plan **one box per 2U tray**. A six-box stack needs 12U nominally before additional ventilation or supports.

The S feet raise the body to 83 mm. That leaves 5.9 mm within 2U before the shelf and gaps. The proposed front recess places the combo release about 3 mm beyond the bare case. Dress stage leads below the panel. Keep the microphone releases, screen and PHONES accessible. Measure rear cable bends, the standard Wi-Fi antenna and any installed kit antenna and the front and rear covers under load.

### Fit check

![XLR shell overlay and nominal cable spacing on the compact enclosure](visuals/07-dimensions.svg)

1. Print the [A4 mock-up](visuals/mockup-a4.pdf) at actual size, landscape. Check each 50 mm bar. Page 1 contains the complete front and rear. Page 2 has both sides and the receiver views. Page 3 shows the footprint. Page 4 adds a [front reference pattern](visuals/print-reference.svg) with the 14 central openings and 28 fixings.
2. Review the [sample-panel contact checks](../../mechanical/README.md#connector-checks) before cutting metal. Confirm the 238 mm face width and 80 mm height. Wrap the sheets around a 140 mm deep model. Compare the [coordinates](visuals/panel-centres.csv) with a real case, including its panel grooves and joints.
3. Fit all twelve I/O leads, both mains and PHONES. Test all four XLR and TRS input and output combinations, including custom XLR sends and mixed rows. Release I/O 03 and 09 without removing neighbours. Test labels, plugs and screen visibility with the unit above and below eye level.
4. Secure the box on its tray. Check neighbouring equipment, covers, the Wi-Fi antenna and every rear cable. Check clearance for a future monitor antenna with a mock-up. Test stability separately on a table. Record results under [V11](../validation/TEST-PLAN.md#v11-mixer-fit).

## Monitoring

**Standard mixer.** PHONES and ordinary phone or PC playback always follow Main L/R. The software listening feature uses the normal network. No dedicated TX card, receiver or monitor antenna is required.

**Live band.** Route each AUX mix to numbered sockets set to OUT. A mono feed uses one line output and a stereo feed uses two. Connect powered monitors or a wired in-ear monitor (IEM) amplifier. Plug the musician’s earpieces into the amplifier.

**Optional engineer kit.** The engineer can audition a vocal on FLEX Monitor RX while the audience hears the house mix and the band keeps its wired feeds. The private cue consumes no numbered output. Multitrack capture and DAW returns remain separate.

![Main playback, optional engineer cue and wired band AUX feeds](visuals/17-listening.svg)

### Receiver controls

[![Alternative screen-free and display faces for FLEX Monitor RX](visuals/08-receivers.svg)](WIRELESS-MONITORING.md#two-optional-products)

The engineer selects the source in the app or on a compatible surface. The receiver controls power, pairing, mute, volume and wireless range. A screen is optional. See [controls and clip](visuals/09-receiver-views.svg), [size targets](visuals/10-receiver-dimensions.svg) and the [full kit concept](WIRELESS-MONITORING.md).

### Selecting a cue and avoiding congestion

![Select the vocal on the app and match the radio range on the optional receiver](visuals/24-range.svg)

1. With the kit fitted, select **Engineer RX → IN 04 → Vocal**. The phone sends the selection. The TX card sends the audio directly to the receiver.
2. To try another supported radio range, select it for the transmitter and use the receiver arrows to match. The range controls leave the audio source unchanged.
3. Check LINK and confirm the vocal returns. Require automatic muting or fade on loss and reconnection to the intended feed. A and B illustrate possible labels. Region, usable ranges and feedback remain open.

## At the event

![Standalone and linked mixers, wired band monitors and the engineer’s wireless receiver](visuals/18-ecosystem.svg)

### Example patch list

| Connection | Example show |
| --- | --- |
| I/O 01–03, 04, 05–06 as inputs | Three microphones, lead vocal, stereo keyboard |
| I/O 07–08 as outputs | Two mono AUX mixes on custom XLR leads to two powered stage monitors |
| I/O 09–10 as outputs | Left and right of a stereo AUX mix on TRS cables to a wired IEM amplifier for a musician |
| I/O 11–12 as outputs | Two line sends to a stereo zone |
| MAIN L/R | Left and right PA feeds |
| USB-C · TO PC | Record and play back through the PC. Use the master’s device port in a group. |
| ETHERNET and LINK A/B | Wired app control on Ethernet. For a second mixer, patch the first B to the second A. |
| WI-FI | Connect the tablet to the hotspot for control. The phone can monitor Main L/R over the same network. |
| DC IN and POWER | Connect a separate DC supply and switch on each module. |
| Optional FLEX Monitor | With TX and its antenna fitted, select lead vocal IN 04 in the app. Only the engineer’s RX follows that selection. |

The [group map](LINKED-MIXERS.md#group-channel-map) keeps socket identities stable when directions change.

## Earlier drawings

The [S009 full-width layout](https://github.com/SamuelCicuitStudio/Digital-Audio-Mixer/tree/5be0c62c548f56bb712f0605f6a0b3644966b07d59d5b6992a2a0507e57c1f69/docs/architecture/visuals) and [S008 renders](visuals/README.md#earlier-mixer-renders) show the retired fixed banks.

The [split-panel mixer and open tray](https://github.com/SamuelCicuitStudio/Digital-Audio-Mixer/tree/8ea26e7421b3dd84af3e1fa4041f3dbdc69f1d93e445aa2c94c69550e10ba5ec/docs/architecture/visuals) document the earlier twelve-input design. The [previous six-input gallery](https://github.com/SamuelCicuitStudio/Digital-Audio-Mixer/tree/66e69529dad3189ee2db8dd3c07eeae50fec1ddee43d8fc97c77468338cc2e5a/docs/architecture/visuals) preserves the earlier panel layout. The [former exploded illustration](archive/06-input-exploded.svg) belongs to that version. The [16-input panel](archive/16-input/mixer-panels.svg), [event connections](archive/16-input/show-connections.svg), [two-box map](archive/16-input/linked-mixers.svg) and [earlier meter study](archive/hero-with-meters.png) remain available for comparison.

[Visual sources](visuals/README.md) · [Requirements](../REQUIREMENTS.md) · [Next review](../ROADMAP.md#first-milestone)
