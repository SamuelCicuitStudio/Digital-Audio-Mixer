# Compact mixer and wireless monitor

[Overview](../../README.md) · [All images and sources](visuals/README.md) · [Connections](#one-box-in-two-setups) · [Rack](#freestanding-and-rack-use) · [Receiver](#monitoring) · [Event example](#at-the-event) · [Linked mixers](LINKED-MIXERS.md)

**External concept · S012.** A sound engineer can patch twelve analog sockets in any combination of inputs and outputs. Main L/R has its own pair of physical connectors. The starting layout uses six inputs, six line sends and both mains.

[![Compact tabletop mixer with twelve numbered I/O sockets and a dedicated Main column](visuals/01-compact.png)](visuals/02-front.svg)

| Product | Working dimensions | Installation |
| --- | --- | --- |
| Mixer | 238 mm wide × 80 mm high × 140 mm deep | Table or one per 19-inch 2U tray |
| Receiver, either face | 45 mm wide × 65 mm high × 18 mm deep with closed clip | Wearable, under 80 g target |

[Compare at the same scale](visuals/13-comparison.svg) · [Full-size print sheets](visuals/mockup-a4.pdf) · [Case selection and coordinates](../decisions/ADR-008.md)

## One box in two setups

### Front panel

![Upper row I/O 01–06, lower row I/O 07–12, separate Main L and R, summary screen and PHONES](visuals/02-front.svg)

Read the numbers left to right. Each row holds six assignable sockets. The seventh column holds the two fixed male XLRs. A slim strip beside them carries the screen, five shared lamps and the Main headphone jack. This gives **14 program connections plus PHONES**.

| Mark | Starting patch | What can change |
| --- | --- | --- |
| I/O 01–06 | Six mic or line inputs | Any individual position can become a line output. |
| I/O 07–12 | Six balanced line outputs | Any individual position can become a mic or line input. |
| MAIN L and R | Stereo PA feed | Always outputs. They consume zero positions from the twelve. |
| PHONES | Main L/R only | The app-selected wireless cue never changes this jack. |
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

[![Compact mixer with the hotspot antenna at left and the wireless monitor antenna at right](visuals/03-rear-antennas.png)](visuals/03-rear.svg)

Facing the back of the mixer, read the panel from left to right. Each antenna has a different job. The [dimensioned layout](../decisions/ADR-008.md#rear-coordinates) reserves space for eight features in one row.

| Panel label | What connects here |
| --- | --- |
| WI-FI · HOTSPOT | The purple antenna serves the built-in dual-band Wi-Fi hotspot. Connect a phone, tablet or computer to control the mixer. |
| USB-C · TO PC | The mixer is a USB 3.0 audio device. The PC is the host for recording and playback. In a chain, connect only the master to the PC. |
| ETHERNET · CONTROL | The green Gigabit Ethernet port gives the app a wired control path and Main L/R monitoring. |
| LINK A | Connect the previous mixer’s LINK B here. Leave A open on the first unit. |
| LINK B | Connect to the next mixer’s LINK A. Leave B open on the last unit. |
| DC IN | Connect the mixer’s own DC supply here. Voltage, current and plug details remain open. |
| POWER · ON / OFF | Switch power to this mixer. Each linked unit has its own switch. |
| RF TX · MONITOR | The amber antenna transmits the app-selected audio directly to the sound engineer’s receiver. |

A standalone mixer leaves both LINK sockets open. The [chain drawing](visuals/16-stack.svg) shows why a middle mixer uses both. The green network port stays available in either setup. The current mixer has no USB-A connector or USB host mode. Direct USB control surfaces are deferred.

### Hotspot antenna

![The phone chooses a feed through Wi-Fi. The mixer sends audio to the receiver through the separate monitor antenna.](visuals/22-radio.svg)

**Left, purple.** Join the hotspot to control the mixer locally. For a wired connection use Ethernet. The app can select a vocal for the receiver while phone or PC monitor playback remains on Main L/R.

**Right, amber.** RF TX means radio transmitter. It sends the selected vocal to the belt receiver, which has its own internal antenna. The mixer supplies the audio. The phone sends the selection and can stop its own playback without interrupting the receiver.

The coloured rings and text identify the two connections. Antenna dimensions, mounting hardware and monitor frequencies remain open. Check both installed antennas against neighbouring modules, cable looms and the rear cover. Verify coverage with both radios active and USB audio running.

### Where the power goes

The concept uses a separate DC lead for each mixer. Route it along the rear of the rack with strain relief and leave the switch reachable. The mixer must work without computer power. The [power study](../research/POWER.md) uses 24 V as an example. Inlet type, supply rating and mounting remain open. The receiver has its own rechargeable battery and a bottom USB-C charging port.

### Freestanding and rack use

![Compact mixer secured on a 19-inch tray with open space on either side](visuals/23-rack.svg)

Use the [238 × 80 × 140 mm case study](../decisions/ADR-008.md) on a table or a secured rack tray. The two dedicated mains add a seventh column and 28 mm to the previous 210 mm sketch. Two boxes would require 476 mm of clear shelf width before fasteners or gaps. Plan **one box per 2U tray**. A six-box stack needs 12U nominally before additional ventilation or supports.

Dress stage leads below the panel. Keep the microphone releases, screen and PHONES accessible. Measure rear cable bends, both antenna positions and the front and rear covers under load.

### Fit check

![XLR shell overlay and nominal cable spacing on the compact enclosure](visuals/07-dimensions.svg)

1. Print the [A4 mock-up](visuals/mockup-a4.pdf) at actual size, landscape. Check each 50 mm bar. Page 1 contains the complete front and rear. Page 2 has both sides and the receiver views. Page 3 shows the footprint.
2. Confirm the 238 mm face width and 80 mm height. Wrap the sheets around a 140 mm deep model. Compare the [coordinates](visuals/panel-centres.csv) with a real case, including its panel grooves and joints.
3. Fit all twelve I/O leads, both mains and PHONES. Test all four XLR and TRS input and output combinations, including custom XLR sends and mixed rows. Release I/O 03 and 09 without removing neighbours. Test labels, plugs and screen visibility with the unit above and below eye level.
4. Secure the box on its tray. Check neighbouring equipment, covers, the Wi-Fi and monitor antennas and every rear cable. Test stability separately on a table. Record results under [V11](../validation/TEST-PLAN.md#v11-mixer-fit).

## Monitoring

![Engineer controlling the mixer with a phone and listening through a wired headset connected to the receiver](visuals/15-engineer.png)

**The wireless receiver (RX) is for the sound engineer only in this revision.** The engineer can check the lead vocal or listen to a musician’s AUX mix without changing what the band or the audience hears.

**The band monitors over cables.** Route each AUX mix to numbered sockets set to OUT. A mono feed uses one line output and a stereo feed uses two. Connect these to powered stage monitors or a wired in-ear monitor (IEM) amplifier. Plug the musician’s earpieces into the amplifier. The engineer’s cue uses no numbered output.

![Main L/R playback, the engineer’s wireless cue and the band’s wired AUX mix](visuals/17-listening.svg)

| Destination | What it plays | Who selects it |
| --- | --- | --- |
| Front PHONES jack | Main L/R only | Fixed |
| Phone or PC monitor playback | Main L/R only | Fixed, even when the app is editing IN 04 |
| Engineer’s wireless RX | An individual input, AUX, Main L/R or personal mix | The engineer selects the cue in the app |
| Band’s wired monitors | Assigned AUX mix through a powered monitor or wired IEM amplifier | The engineer routes the mix to physical outputs |

Multitrack recording and DAW returns are separate from the fixed phone and PC listening feature. For the receiver, proposed input choices include pre/post EQ, pre/post compression, pre-fader listen (PFL) and after-fader listen (AFL). Verify that cue changes, receiver mute and RF loss leave all wired sends and Main L/R unchanged.

### Receiver controls

![Screen-free and small-display receivers](visuals/08-receiver-hero.png)

The two designs are alternative versions of the engineer’s receive-only pack. An integrated antenna leaves the top clear for a 3.5 mm stereo headphone plug. Roll the side wheel for volume, use the recessed power switch and press MUTE to silence only this pack. The two arrows select the **wireless frequency range**. The receiver has no mix browser.

- **Screen-free** uses LINK and BAT lights. A proposed blink count identifies the selected range during setup. Check that users can read it in a dark room.
- **Display version** shows the source assigned by the app. The arrows temporarily show the range instead. Returning to the source readout does not change the mix.

[Front comparison](visuals/08-receivers.svg) · [Clip, controls and ports](visuals/09-receiver-views.svg) · [Receiver dimensions](visuals/10-receiver-dimensions.svg)

| In hand | On a belt |
| --- | --- |
| ![Screen-free receiver resting in a palm](visuals/11-hand.png) | ![Receiver on a belt with the headphone cable pointing upward](visuals/12-belt.png) |

Allow 15 mm for the body and 3 mm for a closed clip in the first mock-up. Test clip retention, seated comfort, cable snags and access to the wheel with one hand. Weight, battery life and range remain unverified.

### Selecting a cue and avoiding congestion

![Phone selects IN 04, receiver selects example range B, then displays the same vocal cue](visuals/24-range.svg)

1. In the app, choose **Engineer RX → IN 04 → Vocal**. The phone sends the selection to the mixer. The mixer sends audio directly to the pack. The phone can stay in a pocket without playing or relaying the cue.
2. If the venue is crowded, select a different supported range for the mixer’s monitor transmitter in the app. Use the pack’s arrows to match it. A receive-only pack cannot retune the mixer.
3. Check LINK, confirm the same vocal cue and restore listening volume. A mismatch can interrupt listening. The proposed behaviour keeps the pack muted until the correct feed returns.

A and B are example range names. Regional availability, congestion indication, recovery and receiver identification remain open. No frequency, radio protocol, distance or delay is specified.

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
| WI-FI and RF TX | Connect the tablet to the hotspot. Send the lead vocal from IN 04 to the engineer’s RX over the monitor radio. |
| DC IN and POWER | Connect a separate DC supply and switch on each module. |
| Tablet and phone | Mix the show on the tablet. Select the engineer’s cue on the phone. Phone playback stays on Main L/R. |

The [group map](LINKED-MIXERS.md#group-channel-map) keeps socket identities stable when directions change.

## Earlier drawings

The [S009 full-width layout](https://github.com/SamuelCicuitStudio/Digital-Audio-Mixer/tree/5be0c62c548f56bb712f0605f6a0b3644966b07d59d5b6992a2a0507e57c1f69/docs/architecture/visuals) and [S008 renders](visuals/README.md#earlier-mixer-renders) show the retired fixed banks.

The [split-panel mixer and open tray](https://github.com/SamuelCicuitStudio/Digital-Audio-Mixer/tree/8ea26e7421b3dd84af3e1fa4041f3dbdc69f1d93e445aa2c94c69550e10ba5ec/docs/architecture/visuals) document the earlier twelve-input design. The [previous six-input gallery](https://github.com/SamuelCicuitStudio/Digital-Audio-Mixer/tree/66e69529dad3189ee2db8dd3c07eeae50fec1ddee43d8fc97c77468338cc2e5a/docs/architecture/visuals) preserves the earlier panel layout. The [former exploded illustration](archive/06-input-exploded.svg) belongs to that version. The [16-input panel](archive/16-input/mixer-panels.svg), [event connections](archive/16-input/show-connections.svg), [two-box map](archive/16-input/linked-mixers.svg) and [earlier meter study](archive/hero-with-meters.png) remain available for comparison.

[Visual sources](visuals/README.md) · [Requirements](../REQUIREMENTS.md) · [Next review](../ROADMAP.md#first-milestone)
