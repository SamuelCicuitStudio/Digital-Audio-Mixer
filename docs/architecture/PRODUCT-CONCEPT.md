# Compact mixer and wireless monitor

[Overview](../../README.md) · [All images and sources](visuals/README.md) · [Connections](#one-box-in-two-setups) · [Rack](#freestanding-and-rack-use) · [Receiver](#monitoring) · [Event example](#at-the-event) · [Linked mixers](LINKED-MIXERS.md)

![One mixer with two wearable receiver options](visuals/14-family.png)

**External concept · S007.** One engineer can patch the stage on a single module, link more boxes for a larger event and walk the venue while listening. The photographs are generated concept renders. The drawings describe the intended controls and connector positions. All sizes and weights are design targets.

| Product | Size target | Purpose |
| --- | --- | --- |
| Mixer | 240 mm wide × 145 mm deep × 84 mm high | Table, secured stack or one module on a 19-inch tray |
| Receiver, either face | 45 mm wide × 65 mm high × 18 mm deep including closed clip, below 80 g | Select a private feed in the app and listen on wired headphones |

![Front elevations of both products at one scale](visuals/13-comparison.svg)

## One box in two setups

### Front panel

![Front concept with twelve combo sockets and a narrow summary strip](visuals/01-hero.png)

- Each of **IN 1–12** accepts a male XLR plug or a 6.35 mm jack. Balanced TRS is intended. TS compatibility remains open. The app sets gain and individual phantom power on the XLR contacts only.
- **Display** shows a unit ID such as M01, expansion state such as LINK OK and dedicated monitor transmitter state such as CUE TX. These are example messages. USB, LAN, SYNC, SYS and one shared SIG lamp give an at-a-glance check. Read per-input levels, clipping and phantom state in the app.
- **MAIN** is a separate stereo headphone jack for the house mix only. Its level setting and plug size still need a usability review. Changing the receiver cue leaves this jack on Main L/R.

[Front elevation](visuals/02-front.svg) · [Software channel examples](visuals/19-allocation.svg)

### Rear panel

![Rear view with three projecting pins per male output and a cyan divider before the main pair](visuals/03-outputs.png)

The twelve AUX outputs take female cable ends for monitor amplifiers, in-ear systems or speaker zones. MAIN L and MAIN R feed the PA. The two main sockets form a separate column. There are **26 program connectors** per box, plus the front listen jack. Software can disable a route. No socket changes direction.

[Rear elevation](visuals/03-rear.svg) · [Connector identification](visuals/06-connectors.svg)

### Side interfaces

![Two side elevations with computer, host, control, power, audio links, Wi-Fi antenna ports and the monitor transmitter window](visuals/05-side.svg)

| Mark | Connect here |
| --- | --- |
| PC 3.0 | USB-C device to the computer. Use the master for one group interface. |
| HOST | USB-A for a compatible [motorized fader surface](visuals/22-surface.svg). The faders control the mixer and follow app changes. |
| CONTROL | Green Gigabit Ethernet LAN jack for wired control and Main L/R monitor playback |
| LINK A and LINK B | Two dedicated cyan expansion ports. Connect B to the next module’s A. |
| WI-FI 1 and 2 | Two antenna attachment points for the integrated dual-band hotspot |
| DC IN and POWER | Independent supply inlet and switch on every module |
| MON TX | Flush area on the right for dedicated wireless monitoring, separate from hotspot control |

### Hotspot antenna

Keep the Wi-Fi antenna attachments at the left edges between the two connector rows. Mock up both antenna sweeps with the USB and LINK cables inserted. A populated metal rack may require remote placement. Leave the right-side vents and monitor transmitter area exposed. Coverage and interference still need testing.

### Where the power goes

The concept uses a separate DC lead for each mixer. Route it out of the left bay with strain relief and leave the switch reachable. The mixer must work without computer power. The [power study](../research/POWER.md) uses 24 V as an example. Inlet type, supply rating and mounting remain open. The receiver has its own rechargeable battery and a bottom USB-C charging port.

### Freestanding and rack use

![One module in a touring rack with an open access bay on each side](visuals/23-installed.png)

The same matte black metal case sits on a desk or on a retained tray. For the rack study, centre **one mixer** between the rails. Leave a bay on the left for cable bends and fingers, and keep the right open for air and the monitor window. Leave rear access for all fourteen output plugs. The shelf needs positive retention for transport.

![Front and top rack layouts with cable routing to the left](visuals/23-rack.svg)

A nominal 2U pitch allows 88.9 mm. An 84 mm body leaves just **4.9 mm** for tray material, feet, tolerances and clearance combined. Confirm this with the actual tray or reserve more height. Rack width and pitch references come from [Hammond’s chassis drawing](https://www.hammfg.com/files/parts/pdf/RMCS190113BK1.pdf#page=1) and [rack unit table](https://www.hammfg.com/dci/faq). The rack render illustrates access only.

The [lid study](visuals/04-enclosure.svg) places four shallow locating pockets away from plugs. A [six-box stack](visuals/16-stack.svg) has 504 mm of body height before supports. Use a retaining frame for the stack concept. The pockets alone cannot demonstrate stability under cable pull.

### Fit check

![Approximate case dimensions and nominal plug circles at every XLR position](visuals/07-dimensions.svg)

The brief allowed roughly 250 × 150 × 85 mm. Splitting the banks lets the rear use seven columns. A single face with two rows of thirteen at 32 mm pitch would span **384 mm between outer centres** before edge margins. Moving the main pair to a side could shorten the rear, but would put PA plugs in the rack access bay. The split layout keeps the PA pair with the other outputs.

| Study | Front | Rear |
| --- | ---: | ---: |
| Horizontal centre spacing | 33 mm | 32 mm, then 38 mm to Main |
| Row spacing | 38 mm | 38 mm |
| Example cable shell diameter | [19 mm male](https://www.neutrik.com/media/8225/download/nc3mxx-2.pdf?v=1#page=1) | [19.2 mm female](https://www.neutrik.com/media/8223/download/nc3fxx-1.pdf?v=1#page=1) |
| Clear gap between nearest shells | 14 mm across, 19 mm vertically | 12.8 mm across, 18.8 mm vertically |

The socket faces use roughly 25 mm envelopes from the [combo drawing](https://www.neutrik.com/media/8443/download/Drawing%20NCJ6FA-H.pdf?v=4#page=1) and [male XLR drawing](https://www.neutrik.com/media/8308/download/nc3mah-2.pdf?v=1#page=1). These drawings provide scale references only. A shell gap does not establish room for oversize boots, a finger on a release tab or the ends of perpendicular side connectors.

1. Print the [two-page A4 mock-up](visuals/mockup-a4.pdf) at actual size in landscape orientation. Verify the 50 mm bar on each page. Mount the panels on a 240 × 145 × 84 mm dummy.
2. Fit real plug samples in both rows. Try releasing a lower middle input and withdrawing AUX 11 with every neighbour populated. Read each legend from above and from the rack position.
3. Check the two left corners for interference with side connector bodies. Insert both LINK cables, USB, LAN, DC and antenna samples. Reach the power switch, then check rear cable bends, lid clearance and airflow with a second unit in place.
4. Record the tightest gaps and failed operations before shrinking the case. These sheets are visual aids only. They contain no machining or drilling data.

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

The [previous six-input gallery](https://github.com/SamuelCicuitStudio/Digital-Audio-Mixer/tree/66e69529dad3189ee2db8dd3c07eeae50fec1ddee43d8fc97c77468338cc2e5a/docs/architecture/visuals) preserves the earlier panel layout. The [former exploded illustration](archive/06-input-exploded.svg) belongs to that version. The [16-input panel](archive/16-input/mixer-panels.svg), [event connections](archive/16-input/show-connections.svg), [two-box map](archive/16-input/linked-mixers.svg) and [earlier meter study](archive/hero-with-meters.png) remain available for comparison.

[Visual sources](visuals/README.md) · [Requirements](../REQUIREMENTS.md) · [Next review](../ROADMAP.md#first-milestone)
