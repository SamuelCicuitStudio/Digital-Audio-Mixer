# BETTY · Modular digital audio system

[Handbook](../README.md) · [Requirements](../REQUIREMENTS.md) · [Hardware fit](../../mechanical/README.md) · [Gallery](visuals/README.md)

**Concept · BTY-12**. A sound engineer can control one BETTY or a group of up to six from an iPad, Android tablet, phone or computer. Use the installed app or open the local mixer page in a browser. Each unit uses a single [Artix-7 XC7A200T](../decisions/ADR-003.md) for real-time sound and intermodule audio. The controller hosts the interface and configuration.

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
| WI-FI | One dual-band antenna for control from a tablet, phone or computer. Use the browser or installed app. |
| NETWORK | One Gigabit RJ45 for computer audio, control, configuration and discovery. The PC may connect here on any member of a locked chain. |
| USB-C + PD | One dual-role port. Use local UAC2 with USB network management or, on AC, charge a phone or host USB storage, MIDI or supported audio hardware. |
| PHONES and LEVEL | Local 6.35 mm stereo headphone output for Main L/R. The knob changes only this jack. |

There is no display or panel meter. Both the browser and installed apps show unit identity, role, socket map, levels, phantom state, clock lock, link health and faults. Keep the last validated mix running when a browser or app closes.

## Mix from a tablet

Take an **iPad or Android tablet** into the room. Join BETTY’s protected hotspot, even at a venue with no router or Internet. Open the local console in a browser, or launch the installed BETTY app and tap **Find BETTY**. Choose the mixer by name and unit ID, connect and sign in. On a shared network the same app can find the stage rack and monitor desk separately.

![Two tablet views showing mixer discovery and a drummer’s independent monitor mix](../../control-ui/assets/previews/tablet-guide.png)

The planned apps for **Android phones and tablets, iPhone, iPad, Windows and macOS** carry their own controls, artwork and fonts. They open without a browser. In either interface an engineer can adjust the room mix and musicians can control their assigned sends. Wi-Fi carries commands and meters. Audio stays on the mixer and its wired connections.

**Available for review** · The touch interface and discovery demonstration use simulated devices. Installed application packages, real discovery, pairing and live control still require integration.

### Rear panel

Release **WIFI SETUP** after 5 seconds to restore the hotspot. A 15-second hold restores network defaults only. The mixer keeps its settings.

![LINK A and B with IEC, local power rocker and rack AC IN and OUT](visuals/03-rear.svg)

Connect LINK B to the next unit’s LINK A. Leave the two ends open. These two RJ45s are dedicated to intermodule audio and timing. Keep them separate from the computer LAN. Every module gets its own power lead. The [chain guide](LINKED-MIXERS.md) covers master placement and disconnections.

### Hotspot antenna

The single WI-FI connection serves mixer control. Test the hotspot on both intended bands with a populated rack and a fitted lid. There is no wireless audio path, wearable accessory, auxiliary antenna connector or internal radio expansion slot.

### Where the power goes

Use the lower IEC inlet for a standard PC power cord or a removable TRUE1 rack dock occupying that same IEC inlet. Keep the mock-up unpowered. The design requires [mechanical exclusion of a second feed](../research/POWER.md#keeping-the-blades-beside-the-rocker-safe). The rocker controls only this mixer. Rack OUT may remain live with the rocker off. Each linked mixer requires its own internal supply. The [rear-panel study](../research/POWER.md#can-several-mixers-share-one-ac-feed) proposes one incoming lead to the top or bottom mixer and a dedicated AC OUT to the next AC IN. The permitted chain length remains open. A single BETTY targets one-cable playback and capture from a PC with sufficient USB-C power output. The current circuit still needs the separate DC feed. [Explore the proposed operating modes](power-modes.html). Budget the analog stages, P48, converter rails, FPGA, management controller, clocking, three wired interfaces, Wi-Fi, local USB interface, PHONES, cooling and possible USB charge load together. The [RPS-65-24 power study](../research/POWER.md#power-bay-selection) uses a purchased 24 V, 65 W board. Temperature and the combined load determine the available USB budget.

### Phone charging only

On AC, choose charge-only to keep USB data off. Target up to 5 V at 3 A after attachment, power and protection checks. The current harness cannot support that target.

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

Disable USB audio on every secondary while linked. A qualified 20 V charger can run one local mixer with Wi-Fi control and wired NETWORK audio. Each rack unit requires AC. See the [feature and power matrix](../FEATURES.md).

### Direct recording and updates

With AC, record stereo Main to a USB drive or play a stereo WAV. For [offline updates](OFFLINE-UPDATES.md), stop the show and isolate one mixer. Download the release elsewhere, then transfer it over the mixer’s Wi-Fi or choose it on a USB drive. Confirm the serial number and the affected controller, FPGA and radio versions. The installer is still in development.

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
