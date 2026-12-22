# BETTY control console

The [v1 protocol](../protocol/README.md) defines the binary command and session formats. [control-wire.js](js/control-wire.js) handles commands on an already authenticated link. [compact.js](js/compact.js) handles local and master saves. Real mixer authentication is pending.

**Edit the mixer here once.** The [delivery plan](../docs/architecture/BETTY-CONTROL.md) uses this runtime tree for BETTY’s hosted page and one Flutter app across Windows, Android and Apple devices. Dart will handle the platform bridge. Keep shared controls in HTML, CSS and JavaScript and verify them in the browser and packaged web views.

## Audio transport and the front lamp

Open **System → Details** to see the power, native audio and STATUS previews. Left PCIe / AC requires local AC throughout the stream. Right USB / PD handles USB audio, control and compatible power. Both USB power tiers block native audio. Selecting limited power turns the text indication amber. The console has no live telemetry. It keeps native audio unavailable and cannot send a grant or drive the lamp.

### Requirements for hardware integration

The [native audio design](../docs/architecture/HOST-TRANSPORT.md) calls for separate fields for available power, negotiated tunnel, PCIe link, driver readiness, active local audio and NETWORK. Show the blocking reason in words. Request handover from the supervisor, show pending until acknowledged and offer explicit recovery on loss. Keep tablet access independent of the audio driver.

Add a timed **Identify** action and brightness control for the [front STATUS lamp](../docs/architecture/HOST-TRANSPORT.md#front-status-lamp). Preserve warnings above identification and present the same state in text. These controls are pending. The preview does not drive hardware.

## Mix from a tablet

Take an **iPad or Android tablet** into the room. Join BETTY’s protected hotspot, even at a venue with no router or Internet. Open the local console in a browser, or launch the installed BETTY app and tap **Find BETTY**. Choose the mixer by name and unit ID, connect and sign in. On a shared network the same app can find the stage rack and monitor desk separately.

![Two tablet views showing mixer discovery and a drummer’s independent monitor mix](assets/previews/tablet-guide.png)

The planned apps for **Android phones and tablets, iPhone, iPad, Windows and macOS** carry their own controls, artwork and fonts. They open without a browser. In either interface an engineer can adjust the room mix and musicians can control their assigned sends. Wi-Fi carries commands and meters. Audio stays on the mixer and its wired connections.

**Available for review** · The touch interface and discovery demonstration use simulated devices. Installed application packages, real discovery, pairing and live control still require integration.

[Launch the offline tablet walkthrough](index.html?demo=tablet) from the extracted project. Tap **Stage left → Connect**, open **Mixer**, then choose a monitor send. The simulated discovery adapter is active only for this local preview. Use [the browser demo](index.html) for ordinary browser behavior.

### Preview wireless operation and updates

Open **System → Wi-Fi**. Choose **Hybrid**, scan examples and preview a venue connection. Compare the saved preference with the actual channel, then simulate a lost venue connection. Try **Join network** and **Standalone**. Select a simulated USB-C or NETWORK administrator session to enable **Wired only**. Simulate the rear button to recover the hotspot. The preview uses example networks and addresses. No passwords are collected and it makes no radio changes.

Under **System → Update**, compare an online check with **Local file** and **USB drive**. In the connected station example select reachable internet to preview the check. The offline file selector displays only the filename. There is no release server, drive reader or installer connected. See [wireless behavior](../docs/decisions/ADR-005.md#wireless-operating-contract) and [offline recovery](../docs/architecture/OFFLINE-UPDATES.md).

Open [index.html](index.html) from a local copy of this folder. Keep its subfolders alongside it. For a phone or tablet on a local network, serve the same folder as static files. The mixer, fonts and graphics work offline. No installation or build step is needed for the console.

**Console 0.4** starts each BETTY with **eight inputs and four outputs**. Fixed Main L/R is separate. Select an output for a file test or save a labelled setup on the simulated group master. The mixer is a design preview. Its strip meters and default spectrum are simulated. The Player meters measure decoded file audio. Only **Local mic** requests microphone access. No hardware controls, phantom switching or physical audio outputs have been commissioned.

[![Eight inputs with equal processor and phantom buttons beside the fixed Main pair](assets/previews/eight-inputs.png)](index.html)

[Mixer](assets/previews/mixer.png) · [Linked phone view](assets/previews/linked-phone.png) · [Player](#play-a-track) · [Boards](#find-boards) · [Scenes](#save-a-linked-show)

## Preview a headphone mix

1. Open **Routing → AUX mixes**, select FLEX 09 and tap **Line**. Alternatively, select an output in **Patch** and open its mode button.
2. Choose **Headphones · mono in both ears**. Apply the preview. The output starts muted at −60 dB. Reopen **Phones** to set its listening trim and ceiling, then unmute that AUX separately. Raising the ceiling mutes the AUX.
3. Select another send. Each physical socket keeps its own level across AUX selections. The AUX master still controls the mix. The front PHONES jack still follows stereo Main. **Patch → 0 in / 12 out** gives twelve mono sends and leaves no local FLEX inputs.
4. For a local file check, select that output in Player. It sums left and right equally and feeds the same mono signal to both browser channels. Its listening trim uses the [FPGA study](../fpga/experiments/aux_phones/README.md) gain format. The browser does not model analog power, acoustic level, the hardware ramp or the digital clipper.

[![FLEX 09 listening controls](assets/previews/aux-headphones.png)](index.html)

**Preview only.** C1 requires an external amp on FLEX. The app never sends headphone mode, trim, ceiling or a phantom command to the hardware. Recall, group reconfiguration and choosing a gateway receiver clear headphone settings. Reassigning a socket clears its own settings. The preview is unavailable in a gateway group or with a receiver selected.

The [power study](../docs/research/POWER.md#local-power-and-service) explains the single switched C14 on each mixer. **System → Details** shows a single-unit USB input target or an AC requirement for each linked mixer. No telemetry is simulated. The System USB control represents audio only. It cannot select mains, power BETTY over USB or charge a phone.

## Mix a show

1. **Patch** selects the twelve FLEX roles on the chosen Betty. FLEX 01–08 start as inputs and 09–12 as AUX outputs. Pick a layout or change one socket. Name the port here or tap the header in its channel editor. Direction changes mute the new path and clear affected sends.
2. **Mixer** keeps a single Main L/R beside all linked inputs. Strip width follows the eight-input layout on a wide display. Smaller screens show fewer full strips. Adding inputs extends the row without shrinking its controls. Swipe across the channel headers, drag the headers or meter area with a mouse, scroll with a wheel or tap the arrows to move along the row. Tap the visible range between the arrows to jump to a named input in Mixer or AUX mixes. The other channels stay in the row. Drag two faders together, tap a dB number for precise entry, or use the arrow keys for 0.5 dB changes. A focused fader also accepts Home for silence and 0 for unity. Tap a channel header for input setup, its graph for EQ, or Gate, Comp or Limit for the corresponding dynamics editor. On a compact phone these buttons read G, C and L. Opening an editor leaves the audio setting unchanged. Tap **48 V** directly on a mic strip and confirm the unit and FLEX number. The channel stays muted after either change. Line inputs lock this control. The top left button returns to faders.
3. **Routing → AUX mixes** selects one wired monitor. Rename it for the performer. The faders now change only the selected send. Choose pre-fader for an independent stage mix. Post-fader follows channel level. Tap OFF to restore a send or start it at −15 dB. MUTE AUX affects only that output. Channel mute and solo in place affect Main and sends. The browser preview follows Main L/R. The [private cue](../fpga/docs/LIVE-C1.md) is currently an FPGA function awaiting UI integration and analog wiring.
4. **Scenes** stores a setup on this device or on a [compatible group master](#save-a-linked-show). Recall starts globally muted, with phantom off and solos cleared. Review the patch before releasing mute. The editor folder button saves or loads EQ and dynamics separately. Full input presets also include digital trim and DC block. Faders, preamp gain, phantom, labels and routing stay with the channel. Private browsing and storage restrictions can limit persistence.

## Add DAW playback to a wired monitor

Suppose the singer already has vocal and keys in AUX 1 on FLEX 09. The recording computer plays a backing track on USB output 03. **USB 03 names a source. FLEX 09 remains the singer's output.** Playing the track cannot take that socket away from the mix or put the backing track on Main L/R.

![Singer's wired mix with the backing track on a separate purple fader](assets/previews/daw-aux.png)

1. In **Routing → Returns**, set **Demo signal** to USB 03. The preview shows **Signal · Unassigned**. You can also prepare sends without any signal present.
2. In **Routing → AUX mixes**, select the singer. Press **+ DAW** on the AUX master. Choose USB 03, name it *Backing* and keep the initial level at −80 dB (off). The destination is locked to the selected mix.
3. Press **Add send**. The console scrolls to the purple return fader. Raise it to taste, for example −12 dB. The singer's microphone levels, AUX master, Main L/R and FLEX directions stay unchanged. The send switch recalls the last audible level. For a new send with no prior level it starts at −20 dB.
4. In **Returns**, find *Backing* and press **+ Send**. Pick the drummer's AUX 2 and set −24 dB. Both sends share a name and source, with independent levels. Select a destination to jump to that mix. Tap a dB value to edit the send, or remove just that route.
5. Switch **Demo signal** to **None**. The return goes quiet and keeps its settings. A stored send with a nonzero gain can play again when audio resumes. Switch it off if you want the next cue held back. Saved scenes keep the patch, labels and levels and recall muted. Simulated activity is temporary.

![One computer output mixed into two separate monitor destinations](assets/previews/daw-returns.png)

The DAW badge on an AUX shows a configured return. It brightens when a send is enabled. Check the separate signal indication, AUX mute and master level before assuming the musician can hear it. A click track can use the same arrangement with a send only to the drummer. Choose **Main L/R** explicitly in **Returns** for anything the audience should hear. Each numbered return is one mono slot.

**Connections.** USB is local to the unit serving the PC. A remote NETWORK return uses a chain slot allocated to output, leaving the local AUX mix in charge of its physical connector. Duplicate sends and mixing USB and NETWORK playback on one destination are rejected. A digital slot can feed multiple mixes. If all FLEX sockets are inputs, there is no wired AUX destination until the patch changes.

**What has been tested.** A [separate FPGA simulation](../fpga/docs/FPGA-INTERFACES.md#one-daw-return-in-two-monitor-mixes) uses USB 03 at the two levels above. Turning off the drummer’s send preserves the singer’s backing track, both local mixes, Main and dry recording. This preview still uses a demo signal and has no connection to a computer audio driver.

**Monitoring a virtual instrument or effect.** If the upstream rig already supplies line audio, patch one input for mono or two for stereo. Use those input strips directly. A recording from BETTY includes upstream effects. Save a separate clean track before the external processing if needed. Avoid returning the same live source twice. See the [monitoring and DAW latency guide](../docs/architecture/LATENCY-BUDGET.md#playing-live-through-daw-effects).

**Preview boundary.** The simulator models one selected playback slot. It does not detect host applications or send mixer commands. A controller must report slot validity, metering, connection and loss separately from the saved patch. A signal meter cannot identify a track name. Missing audio should silence only that contribution. Local inputs still mix. The controller must validate the full graph before delivery and manage recovery when a session changes.

## Play a track

![Player sending a test file to the simulator](assets/previews/player.png)

1. Select **Player → Load audio** or drop a file on the page. Choose a format the browser can decode. **This device** uses the browser's audio output. The initial player level is −18 dB.
2. Select **Receiver** and **Test output**. Choose Main L/R, only the left or right channel, or a specific AUX by board, socket and label. A side test silences the opposite side. An AUX test averages the left and right channels into one mono feed. Local audition plays through this device. A [gateway](#find-boards) lists only the targets it advertises.
3. Tap **Play** locally or confirm **Stream** for the receiver. Changing the receiver or output stops playback. Seek, pause, loop or stop. The track continues while you mix. The green dot in the navigation bar shows activity. The selected mix level and mute apply when the bus is in this session. Mute all always applies. Combined gain is capped at unity. The preview EQ, dynamics, pan and AUX sends do not process the track.
4. Open **Main L/R → EQ** while playing and set the spectrum source to **Player**. This measures the file after playback gain in the browser. The stereo meters show separate channels. The graph uses a mono analysis signal, so antiphase content can cancel.
5. Remove the file with the × button. A scene never stores the file, starts playback or authorizes a stream.

## Find boards

![Two different capability profiles returned by the test gateway](assets/previews/boards.png)

**Boards → Scan boards** asks the gateway serving the page for its current roster. Compare unit identity, model, firmware, FLEX count, EQ bands, phantom, USB, NETWORK, rates and playback support. A local HTML file can only show the current preview units. They are marked **Preview**. An empty gateway response reports no devices. An unavailable or invalid gateway falls back to preview profiles and removes its stream targets.

In an app that supplies the [discovery bridge](tools/README.md#phone-and-tablet-bridge), the console opens Find BETTY. Select a discovered unit, verify its ID and connect to see the authenticated roster. Scan again after changing the chain. The native app and real controller discovery service are still to be built.

Select a receiver with compatible playback and choose **Use in Player**. Check the output name, load a file and tap **Stream**. Confirm the receiver before transmission. The browser sends only stereo samples from that file. Local monitoring is off while streaming. Changing the destination stops the current transport. A connection error never reroutes to local speakers.

## Session storage and backup

The [storage plan](../docs/architecture/SESSIONS.md) adds **Save on BETTY**, **Save on this device**, **Export file** and **Import file** to Scenes in both browser and installed clients. A portable backup can move from a phone browser to a computer. Import opens a review. Choose **Export current** or **Export** beside a saved copy. Select **Import file**, check the summary and choose **Save a copy**. Import leaves the active mix unchanged. Browser downloads and the shared file bridge use compact binary `.betty` records with a 512 KiB limit. Master saves still use the test gateway.

## Save a linked show

![Master library on a linked stage](assets/previews/master-scenes.png)

1. Choose **Boards → Scan boards → Open chain → Open muted**. This opens a new 8/4 setup per unit. Check the master name and order. For a previously saved setup, go straight to Scenes after the scan.
2. Name the channels and monitor outputs. Adjust the patch, processing, faders, sends, Main output and computer routes. Choose **Scenes → Save scene**, enter a name and notes, and choose **Master** or **This device**. Each save adds a dated snapshot. The default is Master when the open group supports it.
3. On a second client, scan the same gateway, open **Scenes**, and choose **Recall → Recall muted**. Use **Refresh** to see saves from another client. Master recall checks the master ID, ordered board IDs, rate and processing limits. Replacing or reordering a unit requires review.
4. Check the patch and levels before unmuting. Playback stops, solos clear and 48 V stays off. The test gateway stores settings in its own database. Local snapshots belong to that browser. There is no automatic recall on connection.

### Try two profiles on this computer

The optional [test gateway](tools/receiver.py) needs Python 3.11 and aiohttp. It listens on loopback and serves this folder. From the repository root run the following command.

```sh
python control-ui/tools/receiver.py
```

Open [the local simulator](http://127.0.0.1:8787/). Scan Boards. **Stage left** holds the scenes and accepts a stream. **Stage right** has six EQ bands, no phantom and no direct file receiver. Open the chain to see 16 inputs, eight AUX outputs and one Main pair. To check a remote monitor, select Stage left as receiver and **Stage right · 09** as the test output. The muted starting state must be released to see nonzero receiver levels. The two example profiles describe test cases only. The simulator counts blocks and checks peaks, then discards the samples. Stop the server with Ctrl+C. See [gateway behavior](tools/README.md) for the test interface and the remaining work on a real controller.

## See what the EQ is doing

![Landscape phone EQ with a spectrum](assets/previews/phone-eq.png)

Read EQ gain on the left and spectral level on the right. Both share 20 Hz to 20 kHz. Drag a numbered point to change frequency and gain. Adjust Q for width. Tap empty graph space to add a bell, up to eight. The dashed curve isolates the selected bell.

**RTA · Demo** shows an illustrative signal. **Local mic** analyzes this browser's microphone after permission. Use **Pre** to see the source or **Post*** for the estimated effect of the EQ curve on those bins. Pause holds the source frame while the EQ remains editable. Select **RTA off**, switch channels, leave EQ or hide the page to release the microphone. Permission failure returns to demo. The preview neither records nor uploads microphone audio. A browser can require a secure context for microphone access.

[Desktop EQ](assets/previews/equalizer.png) · [Input dynamics](assets/previews/dynamics.png) · [Main L/R preview](assets/previews/main-dynamics.png) · [Patch](assets/previews/patch.png) · [Monitor mixes](assets/previews/monitors.png)

## Try a linked stage

![One continuous input row and a single Main L/R](assets/previews/linked-mixer.png)

In **System**, choose six units. Set the PC to Betty 02 and Main L/R to Betty 03. Return to Mixer. Swipe along the 48 inputs in the default 8-in / 4-out layout. These six units provide 24 assignable outputs. Routing all 48 inputs to Main exceeds the current FPGA route budget. Each label gives the box and physical socket. B2·01 is the first FLEX on Betty 02. The master stays on screen. The starting master output is Betty 01 and can be moved independently of the PC. **Patch** selects the box whose physical sockets you want to change.

[See the landscape phone view on Betty 06](assets/previews/linked-phone.png). Tap the input range to reach a named channel without changing Main, the selected AUX or any fader.

![One wired monitor with inputs from several units](assets/previews/linked-aux.png)

Choose **Routing → AUX mixes** and pick a monitor on Betty 03. Raise the vocal from Betty 01, then swipe along the same row to add an input on Betty 03. The master at the right controls that AUX. Select Mixer to return to Main.

The **Matrix** shows group-wide routes. **Returns** selects computer playback. USB stays on the PC unit. Remote NETWORK returns need an output slot. The number beside the scroll controls shows the busiest unit’s estimated routing terms. A red warning means the mix exceeds the integrated graph capacity. The [logical group mix needs further FPGA work](../docs/architecture/LINKED-MIXERS.md#one-console-for-the-entire-line). Raw LINK audio is available in simulation. Delivering the processed signal from every remote input is still a design target.

Older browser snapshots load the first master, input settings, local sends and compatible returns. Per-destination copies of old remote Main faders are superseded by the common input faders. Keep the original snapshot until you have reviewed the merged scene.

## Files and verification

- `index.html` loads classic scripts and local styles. Future secondary documents go in [html](html/README.md).
- `js/` holds state, gestures, console views, signal plots and browser storage. `css/` holds the layouts. `assets/` contains the brand, connector drawings, local fonts and previews. The runtime does not load the preview PNG files.
- [Feature review](FEATURES.md) tracks implemented controls and remaining device work. [Controller hardware](../docs/decisions/ADR-005.md) is open.
- The browser tests require Python, Playwright and Chromium on the development computer. [Test dependencies](requirements-dev.txt) record the versions used here. They are optional for browser-only use. Run from the repository root. Use `--previews` to refresh illustrations. The analyzer test uses an oscillator and a synthetic stream. The playback test also needs aiohttp. It starts and stops a temporary local receiver.

```sh
python control-ui/tests/check.py
python control-ui/tests/scenarios.py
python control-ui/tests/returns.py
python control-ui/tests/playback.py
```

Project software follows [MIT](../LICENSES/MIT.txt). The bundled Inter Latin variable and IBM Plex Mono Latin medium subsets came from Fontsource. See the [Inter](assets/fonts/inter/LICENSE) and [IBM Plex Mono](assets/fonts/ibm-plex-mono/LICENSE) SIL Open Font License notices. Original artwork and documentation follow the [repository terms](../LICENSE).
