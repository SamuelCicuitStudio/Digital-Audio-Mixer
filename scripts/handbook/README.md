# Maintaining the BETTY handbook

Open [DOCUMENTATION.html](../../DOCUMENTATION.html) at the repository root with a regular browser. Keep the folders together to use the tools, downloads and illustrations. Navigation and search work offline. The engineering documents live in their original folders.

## Adding a page

Use a full Git checkout to rebuild the handbook. Reading the published copy only requires the extracted repository and a browser.

1. Edit the appropriate Markdown file, or add a new one to its subsystem. Use relative paths to link to other pages, headings, drawings or reports.
2. Stage new files with Git. Put each new page in one section of [the catalog](catalog.py), using an explicit path or an existing pattern. Set a short label in `TITLES` if its first heading is too long for navigation. Each interactive HTML application needs a title, description and icon in `APPS`.
3. Build and test the handbook from the repository root. Commit source changes and the regenerated root HTML together. The checker reports missing pages, stale generated content and duplicate placement.

```sh
python -m pip install -r scripts/handbook/requirements.txt
python scripts/build_handbook.py
python scripts/build_handbook.py --check
python -m playwright install chromium
python scripts/handbook/tests/check.py
```

## Offline diagrams

The builder reuses previously rendered Mermaid SVGs inside the generated handbook. New or edited diagrams require Chromium and a local copy of Mermaid. From the repository root, run the commands below once. The package stays in the ignored cache. A full refresh is optional when the diagram theme changes.

```sh
python -m playwright install chromium
python scripts/handbook/prepare_diagrams.py
python scripts/build_handbook.py --refresh-diagrams
```

### Architecture views

Keep each diagram in its engineering guide. The handbook uses the same SVG and caption in the guide and in **Architecture**. Give each drawing a unique heading, then a paragraph in the form `**Current RTL** · What the reader should notice.` Choose a scope that distinguishes a proposal, an example, a test and an implementation. Add the exact heading once to `SIGNAL_PATHS` in [the catalog](catalog.py). Order each topic from an operator's question to its underlying signals.

Use a Mermaid flowchart with `flowchart TB` and `config.flowchart.curve` set to `step` in the diagram front matter. Follow one path, with short labels and up to eight rectangular nodes. Use simple unique letter IDs. Put pin lists and numerical limits in the text or tables. If branches cross, split the diagram at the shared interface and name that interface in both drawings.

The [offline renderer](js/orthogonal.js) uses separate attachment points and right-angle bends. GitHub lays out Mermaid independently. Run `python scripts/handbook/tests/check.py` after rebuilding. It checks the embedded geometry, label clearance, navigation and screen layouts. Review the drawings at their displayed size as well.

## Scope

The builder reads tracked paths and the working copy contents at those paths. It excludes private briefs, build outputs, older drawing archives and vendored source trees. It includes the external reference index. Existing Markdown remains usable in GitHub. Hardware and software claims retain the scope of their source document, including historical test results.

The [page shell](shell.html), [stylesheet](css/book.css), [browser logic](js/book.js), [diagram renderer](diagrams.py) and [generator](../build_handbook.py) are maintained separately. The generated HTML is an offline publication. Never edit it by hand.
