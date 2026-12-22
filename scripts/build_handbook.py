# SPDX-License-Identifier: MIT
"""Build BETTY's offline engineering handbook. See scripts/handbook/README.md."""

import argparse
import base64
import csv
import fnmatch
import html
import io
import json
import posixpath
import re
import subprocess
import sys
from pathlib import Path
from urllib.parse import unquote, urlsplit

from markdown_it import MarkdownIt

ROOT = Path(__file__).resolve().parents[1]
HERE = ROOT / "scripts/handbook"
BOOK = ROOT / "DOCUMENTATION.html"
sys.path.insert(0, str(HERE))
from catalog import APPS, CHAPTERS, SIGNAL_PATHS, TITLES
from diagrams import cache, key, render


def read(path):
    return path.read_text(encoding="utf-8-sig")


def tracked():
    # Include the explicit panel and interface deliverables even during a
    # local redesign. Discover all other files strictly from the Git index.
    required = {
        "mechanical/assets/access-view.png",
        "hardware/controller/README.md",
        "hardware/controller/balls.csv",
        "hardware/controller/contacts.csv",
        "hardware/controller/ownership.csv",
        "hardware/studio/CORE/README.md",
        "hardware/studio/CORE/interfaces.svg",
        "hardware/system/README.md",
        "hardware/system/current-sources.md",
    }
    data = subprocess.check_output(["git", "ls-files", "-z"], cwd=ROOT)
    return required | {
        p
        for p in data.decode().split("\0")
        if p
        and (
            p in {"README.md", "scripts/README.md", "protocol/README.md", "PROJECT.md", "LICENSE", "third_party/README.md",
                  "third_party/live_audio/README.md", "software/README.md", "software/BETTY-Control/README.md",
                  "software/BETTY-Control/tools/windows-preview/README.md",
                  "software/BETTY-Audio/README.md",
                  "third_party/windows_development/README.md"}
            or p in {
                "DOCUMENTATION-FR-EN-WIFI.pdf",
                "hardware/README.md",
                "hardware/docs/PCB.md",
                "hardware/studio/3dmodels/README.md",
                "hardware/studio/placement.html",
                "hardware/studio/models.html",
                "hardware/docs/REVIEW.md",
                "hardware/docs/WORK-PLAN.md",
                "hardware/docs/USB-REVIEW.md",
                "hardware/docs/MAIN-POWER-REVIEW.md",
                "hardware/studio/index.html",
                "hardware/studio/harness.csv",
            }
            or p.startswith(
                (
                    "docs/",
                    "mechanical/",
                    "electronics/",
                    "firmware/",
                    "fpga/",
                    "control-ui/",
                    "LICENSES/",
                    "scripts/handbook/",
                )
            )
        )
        and not p.startswith(("docs/briefs/", "docs/architecture/archive/"))
        and not {"build", ".cache", "node_modules"}.intersection(p.split("/"))
    }


def catalog(files):
    used = set()
    groups = []
    for slug, title, icon, intro, sections in CHAPTERS:
        rows = []
        for label, patterns in sections.items():
            items = []
            for pattern in patterns:
                matches = sorted(p for p in files if fnmatch.fnmatchcase(p, pattern))
                if not matches:
                    raise ValueError("No matching tracked files for " + pattern)
                for name in matches:
                    if name in used:
                        raise ValueError("Repeated catalog entry " + name)
                    used.add(name)
                    items.append(name)
            rows.append([label, items])
        groups.append(
            {"id": slug, "title": title, "icon": icon, "intro": intro, "sections": rows}
        )
    required = {
        p
        for p in files
        if p.endswith((".md", ".html", ".pdf", ".csv", ".wav", ".step", ".dxf"))
        or p.startswith("fpga/reports/")
        and p.endswith((".json", ".txt"))
    }
    required.difference_update(
        # Print templates are fragments with unresolved translation keys.
        {"scripts/handbook/shell.html", "scripts/handbook/review/pages.html",
         "scripts/handbook/review/setups.html"}
    )
    if required - used:
        raise ValueError(
            f"Place these files in scripts/handbook/catalog.py: {sorted(required - used)}"
        )
    return groups, used


def slugify(text):
    return re.sub(r"\s", "-", re.sub(r"[^\w\s-]", "", text.lower()))


def link(origin, href, pages, image=False):
    url = urlsplit(href)
    if url.scheme or url.netloc:
        if image or url.scheme not in ("https", "http", "mailto"):
            raise ValueError((origin, href))
        return href
    path = (
        posixpath.normpath(posixpath.join(posixpath.dirname(origin), unquote(url.path)))
        if url.path
        else origin
    )
    if path.startswith(("../", "/", "docs/briefs/")) or "\\" in path or ":" in path:
        raise ValueError((origin, href))
    if (ROOT / path).is_dir() and path + "/README.md" in pages:
        path += "/README.md"
    if not (ROOT / path).exists() and path != BOOK.name:
        raise ValueError(f"{origin} points to missing {path}")
    anchor = ("#" + url.fragment) if url.fragment else ""
    if path == BOOK.name:
        return anchor or "#/"
    if not image and path == "control-ui/index.html" and url.query == "demo=tablet":
        return path + "?" + url.query + anchor
    if not image and path in pages:
        return "#/" + path + anchor
    return path + anchor


def short(token):
    return "".join(
        c.content
        for c in (token.children or [])
        if c.type in ("text", "code_inline", "image")
    ).strip()


def system_gallery():
    import base64
    import fitz

    source = "hardware/system/BETTY-system-C3.pdf"
    manifest = json.loads(read(ROOT / "hardware/system/BETTY-system.json"))
    figures = []
    with fitz.open(ROOT / source) as pdf:
        sheets = [*manifest["pages"], {"title": "Cable", "caption": "Harness verification"}]
        for number, (page, spec) in enumerate(zip(pdf, sheets, strict=True), 1):
            title = spec["title"]
            if title.lower() not in page.get_text().lower():
                raise ValueError(f"System PDF page {number} differs from {title}")
            pix = page.get_pixmap(alpha=False)
            data = base64.b64encode(pix.tobytes("png")).decode("ascii")
            label = f"{number:02} / {html.escape(spec.get('caption', title))}"
            figures.append(
                f'<figure id="system-sheet-{number}"><figcaption>'
                f'<a href="{source}#page={number}" target="_blank" rel="noopener noreferrer">'
                f'{label} · Open PDF</a></figcaption>'
                f'<img loading="lazy" decoding="async" width="{pix.width}" height="{pix.height}" '
                f'style="width:100%;height:auto" alt="{label}" src="data:image/png;base64,{data}"></figure>'
            )
    return "".join(figures)


def markdown(path, pages, blocks):
    md = MarkdownIt("commonmark", {"html": False}).enable(["table", "strikethrough"])
    seen = {}
    labels = []
    figures = []
    title = ""
    # Convert the handbook's native GitHub disclosure to a regular, printable section.
    source = re.sub(
        r"(?ms)^<details>\s*<summary>([^<>]+)</summary>\s*(.*?)^</details>",
        r"## \1\n\n\2",
        read(ROOT / path),
    )
    tokens = md.parse(source)
    for i, t in enumerate(tokens):
        if t.type == "heading_open":
            label = short(tokens[i + 1])
            slug = slugify(label)
            n = seen.get(slug, 0)
            seen[slug] = n + 1
            anchor = slug + (f"-{n}" if n else "")
            t.attrSet("id", anchor)
            if t.tag == "h1" and not title:
                title = label
            else:
                labels.append([int(t.tag[1]), label, anchor])
        if t.type == "fence" and t.info.strip() == "mermaid":
            code = t.content.strip()
            ident = key(code)
            blocks[ident] = code
            if not labels or i < 2 or tokens[i - 2].type != "inline":
                raise ValueError(
                    f"Give the diagram in {path} its own heading and scope"
                )
            _, name, anchor = labels[-1]
            scope, sep, note = short(tokens[i - 2]).partition(" · ")
            if not sep or not scope or not note:
                raise ValueError(f"Missing scope and caption for {name}")
            figures.append(
                {
                    "name": name,
                    "anchor": anchor,
                    "scope": scope,
                    "note": note,
                    "key": ident,
                }
            )
            alt = html.escape(name, quote=True)
            t.type = "html_block"
            t.content = (
                f'<figure><img alt="{alt}" data-diagram="{ident}">'
                f'<figcaption><a href="#/architecture#{anchor}">View in architecture</a>'
                "</figcaption></figure>"
            )
        for c in t.children or []:
            if c.type == "link_open":
                target = link(path, c.attrGet("href"), pages)
                c.attrSet("href", target)
                if not target.startswith("#/"):
                    c.attrSet("target", "_blank")
                    c.attrSet("rel", "noopener noreferrer")
            if c.type == "image":
                c.attrSet("src", link(path, c.attrGet("src"), pages, True))
                c.attrSet("loading", "lazy")
    body = md.renderer.render(tokens, md.options, {})
    if path == "hardware/system/README.md":
        gallery = system_gallery()
        for i in range(1, gallery.count("<figure") + 1):
            body = body.replace(f'href="hardware/system/BETTY-system-C3.pdf#page={i}" target="_blank"',
                                f'href="#/{path}#system-sheet-{i}"')
        body = body.replace("</table>", "</table>" + gallery, 1)
    return {
        "title": TITLES.get(path, title or path),
        "kind": "doc",
        "body": body,
        "headings": labels,
        "figures": figures,
    }


def page(path, pages, blocks):
    if path.endswith(".md"):
        return markdown(path, pages, blocks)
    p = ROOT / path
    kind = p.suffix.lstrip(".") or "txt"
    title = TITLES.get(
        path, re.sub(r"^\d+-", "", p.stem).replace("-", " ").capitalize()
    )
    # Different Git line-ending settings must yield the same snapshot.
    size = (
        p.stat().st_size
        if kind in {"png", "wav", "step", "dxf", "pdf"}
        else len(p.read_bytes().replace(b"\r\n", b"\n"))
    )
    entry = {"title": title, "kind": kind, "size": size}
    if path in APPS:
        entry.update(zip(("title", "intro", "icon"), APPS[path]))
    elif kind in ("txt", "json", "csv"):
        data = read(p)
        if kind == "json":
            json.loads(data)
            if path not in TITLES:
                entry["title"] = p.stem.replace("-", " ")
        if kind == "csv":
            data = list(csv.reader(io.StringIO(data)))
        entry["raw"] = data
    return entry


def serialize(value):
    return json.dumps(value, ensure_ascii=False, separators=(",", ":")).replace(
        "<", "\\u003c"
    )


def signal_index(pages):
    # A single source block serves the article and the diagram browser.
    figures = {}
    anchors = set()
    for path, page in pages.items():
        for view in page.get("figures", []):
            if view["anchor"] in anchors or view["name"] in figures:
                raise ValueError(f"Repeated diagram heading in {path}")
            anchors.add(view["anchor"])
            figures[view["name"]] = path, view["anchor"]
    for group, names in SIGNAL_PATHS.items():
        for name in names:
            if name not in figures:
                raise ValueError(f"Missing or repeated view {name} in {group}")
            figures.pop(name)
    if figures:
        raise ValueError(f"Add to SIGNAL_PATHS in catalog.py: {list(figures)}")
    return SIGNAL_PATHS


def build(refresh=False):
    chapters, paths = catalog(tracked())
    blocks = {}
    pages = {path: page(path, paths, blocks) for path in sorted(paths)}
    topics = signal_index(pages)
    diagrams = render(blocks, {} if refresh else cache(BOOK))
    assets = {}
    for filename in [
        "control-ui/assets/brand/betty.svg",
        "mechanical/assets/fit-view.png",
        "mechanical/assets/board-view.png",
        "fpga/reports/audit/advanced-audio.svg",
        "mechanical/assets/front-view.png",
        "mechanical/assets/access-view.png",
        "mechanical/assets/rear-view.png",
        "mechanical/assets/top-view.png",
        "mechanical/assets/bay-view.png",
        "mechanical/assets/supply-view.png",
        "control-ui/assets/previews/tablet-guide.png",
        "control-ui/assets/previews/tablet-find.png",
        "control-ui/assets/previews/tablet-mix.png",
        "control-ui/assets/previews/tablet-monitor.png",
    ]:
        raw = (ROOT / filename).read_bytes()
        if filename.endswith(".svg"):
            raw = raw.replace(b"\r\n", b"\n")
        data = base64.b64encode(raw).decode()
        mime = "svg+xml" if filename.endswith("svg") else "png"
        assets[filename] = f"data:image/{mime};base64,{data}"
    parts = {
        "STYLE": read(HERE / "css/book.css"),
        "SCRIPT": read(HERE / "js/book.js"),
        "CATALOG": serialize(
            {"chapters": chapters, "apps": list(APPS), "topics": topics}
        ),
        "PAGES": "{\n"
        + ",\n".join(serialize(p) + ":" + serialize(d) for p, d in pages.items())
        + "\n}",
        "DIAGRAMS": serialize(diagrams),
        "ASSETS": serialize(assets),
    }
    result = re.sub(r"@@([A-Z]+)@@", lambda m: parts[m[1]], read(HERE / "shell.html"))
    print(
        f"{len(chapters)} chapters, {len(pages)} entries, {len(blocks)} diagrams, {len(APPS)} interactive tools"
    )
    return result.encode()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--check",
        action="store_true",
        help="Verify tracked sources against the generated book",
    )
    parser.add_argument(
        "--refresh-diagrams", action="store_true", help="Render all diagrams again"
    )
    args = parser.parse_args()
    content = build(args.refresh_diagrams)
    if args.check:
        if not BOOK.exists() or content != BOOK.read_bytes():
            raise SystemExit("Handbook out of date. Run python scripts/build_handbook.py")
    else:
        BOOK.write_bytes(content)
        print(BOOK)
