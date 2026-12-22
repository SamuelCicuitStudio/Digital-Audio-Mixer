# BETTY sound engineer edition

[DOCUMENTATION-FR-EN-WIFI.pdf](../../../DOCUMENTATION-FR-EN-WIFI.pdf) is the only file a reviewer needs. French opens on page 1 and English on page 16. Each language link opens the equivalent topic. Both covers have a PRC model with four camera positions. The illustrations work without 3D support. Pages 15 and 30 have independent PDF checkboxes and multi-line text fields with no submit action.

The tablet walkthrough on pages 14 and 29 shows the offline app preview on an iPad-sized screen. Run `python -B scripts/control-ui/tests/tablet.py --preview` before rebuilding it. Verify Android tablet widths separately.

## Updating the guide

- Edit the original topics in `pages.html` and their translations in `fr.json`. The four use cases in `setups.html` use paired French and English strings. Leave console names in the language shown on screen.
- The exporter reads the handbook colors, fonts, logo and icons directly. Use `review.css` for print layout.
- The views and 3D surfaces come from the current `mechanical/board-fit.html`. Rebuild the enclosure first when it changes. Check each leader if a port moves.
- The patch image comes from the offline console with FLEX 12 selected. The other screen captures come from `control-ui/assets/previews`.

## Building

Use Python 3.11 with Playwright 1.60, Chromium and PyMuPDF 1.27. The encoder uses the PRC library from [Asymptote](https://github.com/vectorgraphics/asymptote/tree/6a0277facfaefa82a001b02e38b074cf1267b431/prc) and zlib. The library and build products stay outside the source tree. With a C++17 compiler, a local Asymptote checkout and zlib development files on the compiler path, run from the project root in PowerShell.

```powershell
$prc = Join-Path $env:ASYMPTOTE_SOURCE 'prc'
$cache = 'scripts/handbook/.cache/review'
New-Item -ItemType Directory -Path $cache -Force | Out-Null
g++ -std=c++17 -O1 "-I$prc/include" scripts/handbook/review/model.cc "$prc/oPRCFile.cc" "$prc/PRCbitStream.cc" "$prc/PRCdouble.cc" "$prc/writePRC.cc" -lz -o "$cache/model.exe"
python -B scripts/handbook/review/build.py --model "$cache/model.exe"
```

For text-only edits after a full build, use `python -B scripts/handbook/review/build.py --reuse`. The exporter checks layout, language links, camera entries, PRC sections and saved form values before writing the PDF. Inspect the page renders in the cache. Use a compatible desktop PDF reader to check model interaction. The PDF opens on the static cover and contains no launch scripts.
