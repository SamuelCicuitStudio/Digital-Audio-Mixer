# BETTY · Operator console

Open [index.html](index.html) from a local copy of this folder. Keep its subfolders alongside it. For a phone or tablet on a local network, serve the same folder as static files. The mixer, fonts and graphics work offline. No installation or build step is needed for the console.

**This is an interactive design preview.** It does not operate a board, apply phantom power, play a mix or stream audio. The moving meters and default spectrum use demo data. Only **Local mic** requests real sound, for a local visualization.

[![Mixer with six inputs and a fixed Main pair](assets/previews/mixer.png)](index.html)

## Mix a show

1. **Patch** selects the twelve FLEX roles on the chosen Betty. Pick a layout or change one socket. Name the port here or tap the header in its channel editor. Direction changes mute the new path and clear affected sends.
2. **Mixer** keeps Main L/R beside the current bank. Drag two faders together, tap a dB number for precise entry, or use the arrow keys for 0.5 dB changes. A focused fader also accepts Home for silence and 0 for unity. Tap a channel header for input setup, its graph for EQ, or G/C/L for dynamics. The top left button returns to faders.
3. **Routing → AUX mixes** selects one wired monitor. Rename it for the performer. The faders now change only the selected send. Choose pre-fader for an independent stage mix. Post-fader follows channel level. Tap OFF to restore a send or start it at −15 dB. MUTE AUX affects only that output. A channel mute and solo in place also affect sends on that destination. PHONES follows Main L/R.
4. **Scenes** stores the whole setup in browser storage. Recall starts globally muted, with phantom off and solos cleared. Review the patch before releasing mute. The editor folder button saves or loads EQ and dynamics separately. Full input presets also include digital trim and DC block. Faders, preamp gain, phantom, labels and routing stay with the channel. Private browsing and storage restrictions can limit persistence.

## See what the EQ is doing

![Landscape phone EQ with a spectrum](assets/previews/phone-eq.png)

Read EQ gain on the left and spectral level on the right. Both share 20 Hz to 20 kHz. Drag a numbered point to change frequency and gain. Adjust Q for width. Tap empty graph space to add a bell, up to eight. The dashed curve isolates the selected bell.

**RTA · Demo** shows an illustrative signal. **Local mic** analyzes this browser's microphone after permission. Use **Pre** to see the source or **Post*** for the estimated effect of the EQ curve on those bins. Pause holds the source frame while the EQ remains editable. Select **RTA off**, switch channels, leave EQ or hide the page to release the microphone. Permission failure returns to demo. The preview neither records nor uploads microphone audio. A browser can require a secure context for microphone access.

[Desktop EQ](assets/previews/equalizer.png) · [Input dynamics](assets/previews/dynamics.png) · [Main L/R preview](assets/previews/main-dynamics.png) · [Patch](assets/previews/patch.png) · [Monitor mixes](assets/previews/monitors.png)

## Try a linked stage

![Inputs from Betty 01 feeding a monitor on Betty 03](assets/previews/linked-aux.png)

In **System**, choose three units and connect the PC to Betty 02. Select Betty 03 as the output. In Routing choose Aux 2 and set **From** to B01. Raise the vocal send. Change From to B03 and add local guitar. Switch back to B01 to see the vocal level preserved. Each box has its own fixed Main pair. The output selector determines which one you are editing. Changing the PC connection and selecting a mix are independent operations.

LINK carries raw sources. A remote fader controls a separate route at the destination. Its source EQ is unavailable on that tap. The **Matrix** shows routes for the selected bank. **Returns** selects computer playback. USB stays on the PC unit. A remote NETWORK return needs a transport slot allocated to an output. An over-budget warning means the preview exceeds the integrated graph capacity.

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
