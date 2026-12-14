# BETTY · Operator console

Open [index.html](index.html) from a local copy of this folder. Keep its subfolders alongside it. For a phone or tablet on a local network, serve the same folder as static files. The mixer, fonts and graphics work offline. No installation or build step is needed for the console.

**This is an interactive design preview.** It does not operate a board, apply phantom power, play a mix or stream audio. The moving meters and default spectrum use demo data. Only **Local mic** requests real sound, for a local visualization.

[![Mixer with six inputs and a fixed Main pair](assets/previews/mixer.png)](index.html)

## Mix a show

1. **Patch** selects the twelve FLEX roles on the chosen Betty. Pick a layout or change one socket. Name the port here or tap the header in its channel editor. Direction changes mute the new path and clear affected sends.
2. **Mixer** keeps a single Main L/R beside all linked inputs. Swipe across the channel headers, scroll with a wheel or tap the arrows to move along the row. Tap the visible range between the arrows to jump to a named input in Mixer or AUX mixes. The other channels stay in the row. Drag two faders together, tap a dB number for precise entry, or use the arrow keys for 0.5 dB changes. A focused fader also accepts Home for silence and 0 for unity. Tap a channel header for input setup, its graph for EQ, or G/C/L (Dyn on a phone) for dynamics. Tap **48 V** directly on a mic strip and confirm the unit and FLEX number. The channel stays muted after either change. Line inputs lock this control. The top left button returns to faders.
3. **Routing → AUX mixes** selects one wired monitor. Rename it for the performer. The faders now change only the selected send. Choose pre-fader for an independent stage mix. Post-fader follows channel level. Tap OFF to restore a send or start it at −15 dB. MUTE AUX affects only that output. Channel mute and solo in place affect Main and sends. PHONES follows Main L/R.
4. **Scenes** stores the whole setup in browser storage. Recall starts globally muted, with phantom off and solos cleared. Review the patch before releasing mute. The editor folder button saves or loads EQ and dynamics separately. Full input presets also include digital trim and DC block. Faders, preamp gain, phantom, labels and routing stay with the channel. Private browsing and storage restrictions can limit persistence.

## See what the EQ is doing

![Landscape phone EQ with a spectrum](assets/previews/phone-eq.png)

Read EQ gain on the left and spectral level on the right. Both share 20 Hz to 20 kHz. Drag a numbered point to change frequency and gain. Adjust Q for width. Tap empty graph space to add a bell, up to eight. The dashed curve isolates the selected bell.

**RTA · Demo** shows an illustrative signal. **Local mic** analyzes this browser's microphone after permission. Use **Pre** to see the source or **Post*** for the estimated effect of the EQ curve on those bins. Pause holds the source frame while the EQ remains editable. Select **RTA off**, switch channels, leave EQ or hide the page to release the microphone. Permission failure returns to demo. The preview neither records nor uploads microphone audio. A browser can require a secure context for microphone access.

[Desktop EQ](assets/previews/equalizer.png) · [Input dynamics](assets/previews/dynamics.png) · [Main L/R preview](assets/previews/main-dynamics.png) · [Patch](assets/previews/patch.png) · [Monitor mixes](assets/previews/monitors.png)

## Try a linked stage

![One continuous input row and a single Main L/R](assets/previews/linked-mixer.png)

In **System**, choose six units. Set the PC to Betty 02 and Main L/R to Betty 03. Return to Mixer. Swipe along the 36 inputs in the default 6-in / 6-out layout. Each label gives the box and physical socket. B2·01 is the first FLEX on Betty 02. The master stays on screen. The starting master output is Betty 01 and can be moved independently of the PC. **Patch** selects the box whose physical sockets you want to change.

[See the landscape phone view on Betty 06](assets/previews/linked-phone.png). Tap the input range to reach a named channel without changing Main, the selected AUX or any fader.

![One wired monitor with inputs from several units](assets/previews/linked-aux.png)

Choose **Routing → AUX mixes** and pick a monitor on Betty 03. Raise the vocal from Betty 01, then swipe along the same row to add an input on Betty 03. The master at the right controls that AUX. Select Mixer to return to Main.

The **Matrix** shows group-wide routes. **Returns** selects computer playback. USB stays on the PC unit. Remote NETWORK returns need an output slot. The number beside the scroll controls shows the busiest unit’s estimated routing terms. A red warning means the mix exceeds the integrated graph capacity. The [logical group mix needs further FPGA work](../docs/architecture/LINKED-MIXERS.md#one-console-for-the-entire-line). Raw LINK audio is available in simulation. Delivering the processed signal from every remote input is still a design target.

Older browser snapshots load the first master, input settings, local sends and compatible returns. Per-destination copies of old remote Main faders are superseded by the common input faders. Keep the original snapshot until you have reviewed the merged scene.

## Files and verification

- `index.html` loads classic scripts and local styles. Future secondary documents go in [html](html/README.md).
- `js/` holds state, gestures, console views, signal plots and browser storage. `css/` holds the layouts. `assets/` contains the brand, connector drawings, local fonts and previews. The runtime does not load the preview PNG files.
- [Feature review](FEATURES.md) tracks implemented controls and remaining device work. [Controller hardware](../docs/decisions/ADR-005.md) is open.
- The browser tests require Python, Playwright and Chromium on the development computer. Run from the repository root. Use `--previews` to refresh illustrations. The analyzer test uses an oscillator and a synthetic stream.

```sh
python control-ui/tests/check.py
python control-ui/tests/scenarios.py
```

Project software follows [MIT](../LICENSES/MIT.txt). The bundled Inter Latin variable and IBM Plex Mono Latin medium subsets came from Fontsource. See the [Inter](assets/fonts/inter/LICENSE) and [IBM Plex Mono](assets/fonts/ibm-plex-mono/LICENSE) SIL Open Font License notices. Original artwork and documentation follow the [repository terms](../LICENSE).
