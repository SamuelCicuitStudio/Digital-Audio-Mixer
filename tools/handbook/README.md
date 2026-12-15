# Maintaining the BETTY handbook

Open [DOCUMENTATION.html](../../DOCUMENTATION.html) at the repository root with a regular browser. Keep the folders together to use the tools, downloads and illustrations. Navigation and search work offline. The engineering documents live in their original folders.

## Adding a page

Use a full Git checkout to rebuild the handbook. Reading the published copy only requires the extracted repository and a browser.

1. Edit the appropriate Markdown file, or add a new one to its subsystem. Use relative paths to link to other pages, headings, drawings or reports.
2. Stage new files with Git. Put each new page in one section of [the catalog](catalog.py), using an explicit path or an existing pattern. Set a short label in `TITLES` if its first heading is too long for navigation. Each interactive HTML application needs a title, description and icon in `APPS`.
3. Build and test the handbook from the repository root. Commit source changes and the regenerated root HTML together. The checker reports missing pages, stale generated content and duplicate placement.

```sh
python -m pip install -r tools/handbook/requirements.txt
python tools/build_handbook.py
python tools/build_handbook.py --check
python -m playwright install chromium
python tools/handbook/tests/check.py
```

## Offline diagrams

The builder reuses previously rendered Mermaid SVGs inside the generated handbook. New or edited diagrams require Chromium and a local copy of Mermaid. From the repository root, run the commands below once. The package stays in the ignored cache. A full refresh is optional when the diagram theme changes.

```sh
python -m playwright install chromium
python tools/handbook/prepare_diagrams.py
python tools/build_handbook.py --refresh-diagrams
```

## Scope

The builder reads tracked paths and the working copy contents at those paths. It excludes private briefs, build outputs, older drawing archives and vendored source trees. It includes the external reference index. Existing Markdown remains usable in GitHub. Hardware and software claims retain the scope of their source document, including historical test results.

The [page shell](shell.html), [stylesheet](css/book.css), [browser logic](js/book.js), [diagram renderer](diagrams.py) and [generator](../build_handbook.py) are maintained separately. The generated HTML is an offline publication. Never edit it by hand.
