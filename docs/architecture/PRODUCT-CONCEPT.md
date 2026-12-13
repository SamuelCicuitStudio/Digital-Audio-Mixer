# Compact mixer and wireless monitor

[Overview](../../README.md) · [All images and sources](visuals/README.md) · [Connections](#one-box-in-two-setups) · [Rack](#freestanding-and-rack-use) · [Receiver](#monitoring) · [Event example](#at-the-event) · [Linked mixers](LINKED-MIXERS.md)

![One mixer with two wearable receiver options](visuals/14-family.png)

**External concept · S008.** One engineer can patch the stage on a single module, link more boxes for a larger event and walk the venue while listening. The photographs are generated concept renders. The drawings describe the intended controls and connector positions. All sizes and weights are design targets.

| Product | Size target | Purpose |
| --- | --- | --- |
| Mixer | 442 mm wide × 160 mm deep × 86 mm high | Table or 19-inch rack with removable ears, 2U target |
| Receiver, either face | 45 mm wide × 65 mm high × 18 mm deep including closed clip, below 80 g | Select a private feed in the app and listen on wired headphones |

![Front elevations of both products at one scale](visuals/13-comparison.svg)

## One box in two setups

### Front panel

![Full-width mixer with two rows of thirteen XLR connectors and the status strip at right](visuals/01-hero.png)

All **26 program connectors** now face the operator. The top row reads IN 1–6, AUX 1–6 and MAIN L. The bottom row reads IN 7–12, AUX 7–12 and MAIN R. Cyan dividers separate the banks. The additional front headphone jack always follows Main L/R.

| Bank | Plug and purpose |
| --- | --- |
| IN 1–12 | Female combo sockets accept male XLR plugs or 6.35 mm TRS jacks. TS compatibility remains open. Gain and phantom settings live in the app. Phantom power applies to XLR contacts only. |
| AUX 1–12 | Male three-pin XLR outputs take female cable ends for monitor amplifiers, in-ear systems and speaker zones. |
| MAIN L and R | Two dedicated male XLR outputs in their own column feed the left and right PA channels. |
| Status and MAIN jack | The small screen shows the module ID, link state and monitor transmitter status. Five shared lamps indicate USB, LAN, SYNC, SYS and SIG. The headphone jack plays the stereo mains even while a private receiver cue is active. |

The software shows levels, clipping and phantom state for each input. Disabling a route never changes a socket’s direction. The listen jack size and level control remain open.

[Front elevation](visuals/02-front.svg) · [Connector identification](visuals/06-connectors.svg) · [Software channel examples](visuals/19-allocation.svg)

### Rear panel

![Rear equipment connections, antenna fittings, monitor window, power inlet and switch](visuals/03-equipment.png)

Keep the equipment wiring in the rack. A change of microphone, monitor send or PA cable should require access only to the front. The [rear elevation](visuals/03-rear.svg) shows every service connection. The [side walls](visuals/05-side.svg) carry vents only.

| Mark | Connect here |
| --- | --- |
| PC 3.0 | USB-C device to the computer. Use the master for one group interface. |
| HOST | USB-A for a compatible [motorized fader surface](visuals/22-surface.svg). The faders control the mixer and follow app changes. |
| CONTROL | Green Gigabit Ethernet LAN jack for wired control and Main L/R monitor playback |
| LINK A and LINK B | Two dedicated cyan expansion ports. Connect B to the next module’s A. |
| WI-FI 1 and 2 | Two antenna attachment points for the integrated dual-band hotspot |
| DC IN and POWER | Independent supply inlet and switch on every module |
| MON TX | Flush area above the rear USB ports for dedicated wireless monitoring, separate from hotspot control |

### Hotspot antenna

The two Wi-Fi fittings sit at opposite ends of the rear panel. Check antenna movement with the rear rack cover, power leads and adjacent modules in place. Keep cable bundles clear of the MON TX window. Test coverage in the loaded rack before deciding whether to bring antennas outside the case.

### Where the power goes

The concept uses a separate DC lead for each mixer. Route it along the rear of the rack with strain relief and leave the switch reachable. The mixer must work without computer power. The [power study](../research/POWER.md) uses 24 V as an example. Inlet type, supply rating and mounting remain open. The receiver has its own rechargeable battery and a bottom USB-C charging port.

### Freestanding and rack use

![Mixer mounted directly to a touring rack by its ears](visuals/23-installed.png)

The proposed 442 mm body spans most of the rack opening. Two removable ears bring the overall front width to 482.6 mm. The same module can sit on a table with the ears removed. The [lid study](visuals/04-enclosure.svg) retains four locating pockets.

![Rack front and plan view with analog leads in front and equipment connections at the back](visuals/23-rack.svg)

**One module targets 2U.** At 44.45 mm per rack unit, 2U allows 88.9 mm. An 86 mm case leaves 2.9 mm for vertical clearance and tolerances. The [six-unit rack](visuals/16-stack.svg) occupies 12U nominally, excluding cable supports and any extra ventilation space. The concept uses a 466 × 76.2 mm mounting pattern. Check the actual rails, screw access, loaded weight and any need for rear support before specifying the mounting hardware. References include [Hammond’s rack unit table](https://www.hammfg.com/dci/faq) and [Cliff’s 2U XLR panel drawing](https://www.cliffuk.co.uk/products/feedthrough/racks/Rack2U.pdf#page=1).

At a show, dress input cables toward the left and output cables toward the right. Support both bundles below the face so they do not pull on the connectors. Keep the display and headphone jack accessible. Include both front plug depth and rear cable bends when checking a flight case.

### Fit check

![Approximate case dimensions and cable shells overlaid on the front sockets](visuals/07-dimensions.svg)

The earlier 240 mm case split analog connections across two faces. Getting all thirteen positions in one row takes 366 mm between the outer centres alone. The wider, shallow enclosure prioritizes changing stage connections from one side.

| Spacing study | Front inputs | Front outputs |
| --- | ---: | ---: |
| Horizontal centre spacing | 30 mm | 30 mm |
| Row spacing | 39 mm | 39 mm |
| Example cable shell diameter | [19 mm male](https://www.neutrik.com/media/8225/download/nc3mxx-2.pdf?v=1#page=1) | [19.2 mm female](https://www.neutrik.com/media/8223/download/nc3fxx-1.pdf?v=1#page=1) |
| Clear gap between nearest shells | 11 mm across, 20 mm vertically | 10.8 mm across, 19.8 mm vertically |

Allow 33 mm centre spacing at the input-to-AUX and AUX-to-Main boundaries. The socket faces use roughly 25 mm envelopes from the [combo drawing](https://www.neutrik.com/media/8443/download/Drawing%20NCJ6FA-H.pdf?v=4#page=1) and [male XLR drawing](https://www.neutrik.com/media/8308/download/nc3mah-2.pdf?v=1#page=1). These drawings provide scale references only. A shell gap does not establish room for oversize boots, a finger on a release tab or a hand reaching through a cable bundle.

1. Print the [three-page A4 mock-up](visuals/mockup-a4.pdf) at actual size in landscape orientation. Verify the 50 mm reference on each sheet. Trim the left margin of sheet 2 along the two crosses. Lay it on sheet 1, aligning both crosses. The front joins between AUX 1 and AUX 2. Sheet 3 contains the side walls and receiver faces.
2. Check that the joined front measures 482.6 mm across the ears. Mount the faces on a 442 × 160 × 86 mm dummy. Use physical connector samples to test the latches. Paper alone cannot establish fit.
3. Populate both rows. Unplug IN 9 and AUX 10 with the adjacent plugs in place. Check the top row labels, the headphone jack and the visibility of the screen from above and at rack height.
4. Fit the rear cables and antenna samples, reach the power switch and check both rack covers. Repeat with a second unit above and below. Record clearance problems before freezing dimensions. The sheets are for handling studies only.

## Monitoring

![Engineer controlling the mixer with a phone and listening through a wired headset connected to the receiver](visuals/15-engineer.png)

**Only the dedicated receiver gets a selectable cue.** Changing the highlighted channel in the editor must never redirect the house mix, a musician’s AUX send or the sound in another listener’s headphones.

![Fixed Main monitoring and the app-controlled receiver path](visuals/17-listening.svg)

| Destination | What it plays | Who selects it |
| --- | --- | --- |
| Front MAIN jack | Main L/R only | Fixed |
| Phone or PC monitor playback | Main L/R only | Fixed, even when the app is editing IN 04 |
| Wireless receiver headphone output | An individual input, AUX, Main L/R or personal mix | The app assigns a feed to a particular receiver |
| Musician’s physical AUX | Assigned stage mix through a suitable amp or in-ear system | Separate mix routing |

Multitrack recording and DAW returns are separate from the fixed phone and PC listening feature. For the receiver, proposed input choices include pre/post EQ, pre/post compression, pre-fader listen (PFL) and after-fader listen (AFL). Review the available taps and number of independent cues before promising simultaneous use.

### Receiver controls

![Screen-free and small-display receivers](visuals/08-receiver-hero.png)

Both variants are receive-only. An integrated antenna leaves the top clear for a 3.5 mm stereo headphone plug. Roll the side wheel for volume, use the recessed power switch and press MUTE to silence only this pack. The two arrows select the **wireless frequency range**. The receiver has no mix browser.

- **Screen-free** uses LINK and BAT lights. A proposed blink count identifies the selected range during setup. Check that users can read it in a dark room.
- **Display version** shows the source assigned by the app. The arrows temporarily show the range instead. Returning to the source readout does not change the mix.

[Front comparison](visuals/08-receivers.svg) · [Clip, controls and ports](visuals/09-receiver-views.svg) · [Receiver dimensions](visuals/10-receiver-dimensions.svg)

| In hand | On a belt |
| --- | --- |
| ![Screen-free receiver resting in a palm](visuals/11-hand.png) | ![Receiver on a belt with the headphone cable pointing upward](visuals/12-belt.png) |

Allow 15 mm for the body and 3 mm for a closed clip in the first mock-up. Test clip retention, seated comfort, cable snags and access to the wheel with one hand. Weight, battery life and range remain unverified.

### Selecting a cue and avoiding congestion

![Phone selects IN 04, receiver selects example range B, then displays the same vocal cue](visuals/24-range.svg)

1. In the app, choose **Receiver 01 → IN 04 → Vocal**. The phone sends the selection to the mixer. The mixer sends audio directly to the pack. The phone can stay in a pocket without playing or relaying the cue.
2. If the venue is crowded, select a different supported range for the mixer’s monitor transmitter in the app. Use the pack’s arrows to match it. A receive-only pack cannot retune the mixer. Coordinate other packs sharing the transmitter before changing it.
3. Check LINK, confirm the same vocal cue and restore listening volume. A mismatch can interrupt listening. The proposed behaviour keeps the pack muted until the correct feed returns.

A and B are example range names. Regional availability, congestion indication, recovery, receiver identification and the number of simultaneous feeds remain open. No frequency, radio protocol, distance or delay is specified.

## At the event

![Standalone mixer, linked group, control clients, DAW, monitors and receivers](visuals/18-ecosystem.svg)

### Example patch list

| Connection | Example show |
| --- | --- |
| IN 1–3, 4, 5–6 | Three microphones, lead vocal, stereo keyboard |
| AUX 1–2, 3–4, 5–6 | Two wired monitor amplifiers and a stereo in-ear system |
| MAIN L/R | Left and right PA feeds |
| HOST and PC 3.0 | External eight-fader controller and computer respectively |
| Tablet and phone | Tablet mixes the show. Phone assigns Receiver 01 to the vocal. Its own monitor still plays Main L/R. |
| Receiver 02 | Example personal mix for another listener, subject to independent feed capacity |

[Operating examples](visuals/19-allocation.svg) use 6/6, 9/3, 12/0, 3/9 or 0/12 active inputs/AUX plus two mains. Simultaneous 12/12 plus mains is a full-duplex candidate requiring validation. The [group map](LINKED-MIXERS.md#group-channel-map) counts physical sockets separately.

## Earlier drawings

The [split-panel mixer and open tray](https://github.com/SamuelCicuitStudio/Digital-Audio-Mixer/tree/8ea26e7421b3dd84af3e1fa4041f3dbdc69f1d93e445aa2c94c69550e10ba5ec/docs/architecture/visuals) document the earlier twelve-input design. The [previous six-input gallery](https://github.com/SamuelCicuitStudio/Digital-Audio-Mixer/tree/66e69529dad3189ee2db8dd3c07eeae50fec1ddee43d8fc97c77468338cc2e5a/docs/architecture/visuals) preserves the earlier panel layout. The [former exploded illustration](archive/06-input-exploded.svg) belongs to that version. The [16-input panel](archive/16-input/mixer-panels.svg), [event connections](archive/16-input/show-connections.svg), [two-box map](archive/16-input/linked-mixers.svg) and [earlier meter study](archive/hero-with-meters.png) remain available for comparison.

[Visual sources](visuals/README.md) · [Requirements](../REQUIREMENTS.md) · [Next review](../ROADMAP.md#first-milestone)
