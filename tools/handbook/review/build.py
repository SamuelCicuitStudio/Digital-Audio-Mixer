# SPDX-License-Identifier: MIT
"""Build the self-contained sound engineer edition, including a 3D annotation."""

import argparse
import json
import math
import re
import struct
import zlib
from pathlib import Path

import fitz
import model
from playwright.sync_api import sync_playwright

HERE = Path(__file__).resolve().parent
BOOK = HERE.parent
ROOT = model.ROOT
FILE = ROOT / "DOCUMENTATION-FR-EN-WIFI.pdf"
CHECKS = [
    "Flexible sockets",
    "Tablet mixing",
    "Monitor sends",
    "Scene recall",
    "Linked mixers",
    "Multitrack recording",
]


def source(f):
    return f.read_text(encoding="utf8")


SIZE = 15
LANGS = ("fr", "en")
FR_CHECKS = [
    "Prises FLEX",
    "Mixage sur tablette",
    "Retours de scène",
    "Rappel de scènes",
    "Boîtiers reliés",
    "Enregistrement multipiste",
]


def maps(fr):
    rows = []
    for title, inputs in (("Original", 8), ("With guest", 9), ("All inputs", 12)):
        if fr:
            title = {8: "Départ", 9: "Avec invité", 12: "Tout en entrée"}[inputs]
        row = f'<div class="mapline"><strong>{title}</strong>'
        for i in range(1, 13):
            guest = inputs == 9 and i == 12
            assigned = i <= 8 or inputs == 12 or guest
            cls = "changed" if guest else ("" if assigned else "out")
            row += f'<span class="{cls}">{i:02d}</span>'
        summary = (
            f"{inputs} E / {12 - inputs} S"
            if fr
            else f"{inputs} in / {12 - inputs} out"
        )
        rows.append(row + f"<label>{summary}</label></div>")
    return "".join(rows)


def localize(lang):
    body = source(HERE / "pages.html")
    if lang == "fr":
        lookup = json.loads(source(HERE / "fr.json"))

        def translate(match):
            raw = next(x for x in match.groups() if x is not None)
            key = raw.strip()
            if not re.search(r"[a-zA-Z]", key) or re.fullmatch(r"(@\w+\s*)+", key):
                return match[0]
            return match[0].replace(raw, raw.replace(key, lookup[key]))

        body = re.sub(
            r'(?:data-(?:nav|title|field)="([^"]+)"|alt="([^"]+)"|>([^<>]+)<)',
            translate,
            body,
        )
    before, after = body.rsplit("<section ", 1)
    extra = re.sub(
        r"\[\[([^|]+)\|(.+?)\]\]",
        lambda m: m[1 if lang == "fr" else 2],
        source(HERE / "setups.html"),
    )
    return before + extra + "<section " + after


def compose(cache):
    # Front callouts follow the actual projected connector axes on the 930 px plate.
    front = json.loads(source(cache / "ports.json"))["front"]
    leaders = {}
    for tag, key, offset in (("main","MAIN-L",-28), ("radio","RF",-13),
                             ("phones","PHONES",23)):
        u,v = front[key]
        leaders[tag+"_x"] = round(930*u)
        leaders[tag+"_y"] = round(8+930*576/1500*v+offset)
    leaders["flex_left"] = round(930*front["F01"][0]-30)
    leaders["flex_right"] = round(930*front["F06"][0]+30)
    assert front["THUNDERBOLT"][0] < front["USB-C"][0]
    assert front["PHONES"][1] > front["THUNDERBOLT"][1]
    # Source the handbook's own light-theme tokens, typefaces and navigation icons.
    theme = source(BOOK / "css/book.css").split('body[data-theme="dark"]')[0]
    theme = theme.replace('url("control-ui/', f'url("{ROOT.as_uri()}/control-ui/')
    assets = source(BOOK / "js/book.js").split("const icons = {")[1].split("};")[0]
    icons = dict(re.findall(r'(\w+): "([^"]+)"', assets))
    html = [
        '<!DOCTYPE html><html lang="fr"><meta charset="utf-8"><title>BETTY · FR / EN</title>',
        "<style>",
        theme,
        source(HERE / "review.css"),
        source(HERE / "setups.css"),
        "</style><body>",
    ]
    titles = []
    for which, lang in enumerate(LANGS):
        fr = lang == "fr"
        guide = "Guide de scène" if fr else "Live sound guide"
        sections = re.findall(
            r'<section data-nav="(.*?)" data-icon="(.*?)" data-title="(.*?)">(.*?)</section>',
            localize(lang),
            re.S,
        )
        assert len(sections) == SIZE
        start = which * SIZE
        choices = "".join(
            f'<label><div data-check="{name}"></div>{name}</label>'
            for name in (FR_CHECKS if fr else CHECKS)
        )
        for no, (label, icon, title, body) in enumerate(sections, 1):
            for key, value in leaders.items():
                body = body.replace("@"+key,str(value))
            titles.append(title)
            nav = "".join(
                f'<a class="{"active" if n == no else ""}" data-to="{start + n}">@{item[1]} {item[0]}</a>'
                for n, item in enumerate(sections, 1)
            )
            arrows = "".join(
                f'<a class="turn" data-to="{start + n}">@{symbol}</a>'
                for n, symbol in ((no - 1, "back"), (no + 1, "arrow"))
                if 1 <= n <= SIZE
            )
            target = no + (SIZE if fr else 0)
            switch = (
                f'<b>Français</b><a data-to="{target}">English</a>'
                if fr
                else f'<a data-to="{target}">Français</a><b>English</b>'
            )
            body = re.sub(
                r'data-to="(\d+)"', lambda m: f'data-to="{start + int(m[1])}"', body
            )
            body = body.replace("@choices", choices).replace("@layouts", maps(fr))
            html.append(f"""
            <div class="sheet" lang="{lang}"><aside>
             <a class="brand" data-to="{start + 1}"><img src="{ROOT.as_uri()}/control-ui/assets/brand/betty.svg" alt="BETTY">
               <div>BETTY<small>{guide}</small></div></a>
             <div class="railhead">{"SOMMAIRE" if fr else "IN THIS GUIDE"}</div><nav>{nav}</nav>
             <div class="studio"><div><i></i> Samuel Circuit Studio</div><small>BTY-12 &nbsp;/&nbsp; {"DÉC." if fr else "DEC"} 2026</small></div>
            </aside><main><header><a data-to="{start + 1}">{guide}</a> @right {label}
              <div class="switch">{switch}</div><span class="count">{no:02d} &nbsp;/&nbsp; {SIZE:02d}</span>{arrows}</header>
            <section>{body}</section></main></div>""")
    doc = "".join(html)
    doc = doc.replace("@ui/", ROOT.as_uri() + "/control-ui/assets/previews/")

    def inline_icon(match):
        return f'<svg viewBox="0 0 24 24"><path d="{icons[match[1]]}"/></svg>'

    doc = re.sub(r"@(?!font\b|page\b|media\b)([a-z]+)\b", inline_icon, doc)
    site = cache / "sound.html"
    site.write_text(doc + "</body></html>", encoding="utf8")
    return site, titles


def render(browser, cache, site):
    page = browser.new_page(offline=True, viewport={"width": 1150, "height": 805})
    page.emulate_media(media="print")
    page.goto(site.as_uri())
    page.evaluate(
        "async()=>{await document.fonts.ready; await Promise.all([...document.images].map(i=>i.decode()))}"
    )
    assert page.evaluate(
        "document.fonts.check('bold 15px Inter')&&document.fonts.check('13px Plex')"
    )
    layout = page.evaluate("""() => Array.from(document.querySelectorAll('.sheet'),(sheet,i)=>{
        const r=sheet.getBoundingClientRect(), section=sheet.querySelector('section');
        const items=[...section.children].map(c=>c.getBoundingClientRect());
        const geo=e=>{
            const {left,top,right,bottom}=e.getBoundingClientRect();
            return [(left-r.left)/r.width,(top-r.top)/r.height,
                    (right-r.left)/r.width,(bottom-r.top)/r.height];
        };
        const targets=[...sheet.querySelectorAll('[data-to],[data-check],[data-field],.heroModel')].map(
            e=>({rect:geo(e),...e.dataset}));
        const gaps=items.slice(1).map((a,j)=>a.top-items[j].bottom);
        const overflow=items.at(-1).bottom-section.getBoundingClientRect().bottom;
        const wide=[...section.querySelectorAll('div,p,h1,h2,h3,figure')].filter(e=>e.scrollWidth>e.clientWidth+2)
            .map(e=>e.className||e.tagName);
        return {targets,gaps,overflow,wide};
    })""")
    for idx, item in enumerate(layout, 1):
        print(
            idx,
            "gaps",
            [round(g, 1) for g in item["gaps"]],
            "overflow",
            round(item["overflow"]),
            item["wide"],
        )
    assert all(
        min(d["gaps"]) >= 8 and d["overflow"] < 1 and not d["wide"] for d in layout
    )
    for item in layout:
        assert all(0 <= v <= 1 for target in item["targets"] for v in target["rect"])
    # The printed LINK leaders must finish inside the two jacks.
    rear = json.loads(source(cache / "ports.json"))["rear"]
    for port, base, x in (("LINK-B", 0, 258), ("LINK-A", 0.51, 680)):
        u, v = rear[port]
        assert (
            abs(930 * (base + 0.49 * u) - x) < 3
            and abs(33 + 930 * 0.49 * 576 / 1500 * v - 118) < 3
        ), port
    assert page.evaluate("""() => {
      const label=document.querySelector('.lead text').getBBox();
      const box=document.querySelector('.lead rect').getBBox();
      return label.x>box.x+6 && label.x+label.width<box.x+box.width-6;
    }""")
    page.pdf(
        path=str(cache / "pages.pdf"),
        prefer_css_page_size=True,
        print_background=True,
        tagged=True,
        display_header_footer=False,
    )
    page.close()
    return layout


def new_obj(pdf, fields, stream=None):
    ref = pdf.get_new_xref()
    pdf.update_object(ref, "<< " + fields + " >>")
    if stream is not None:
        pdf.update_stream(ref, stream, compress=True)
    return f"{ref} 0 R"


def view(pdf, name, angle, elevation, distance):
    # PDF's camera matrix has left, up, forward and orbit offset in that order.
    c, s = math.cos(angle), math.sin(angle)
    a, b = math.cos(elevation), math.sin(elevation)
    f = (-s * a, -b, -c * a)
    mat = (-c, 0, s, -s * b, a, -c * b, *f, *(-distance * v for v in f))
    values = " ".join(f"{n:.8f}" for n in mat)
    return new_obj(
        pdf,
        f"""/Type /3DView /XN ({name}) /IN ({name})
        /MS /M /C2W [{values}] /CO {distance}
        /P << /Subtype /P /FOV 26 /PS /Min >>
        /BG << /Type /3DBG /Subtype /SC /CS /DeviceRGB /C [.9294 .9529 .9608] >>
        /LS << /Type /3DLightingScheme /Subtype /CAD >>
        /RM << /Type /3DRenderMode /Subtype /Solid >>""",
    )


def check_prc(prc):
    # One model file structure, six sections and one model-file footer.
    assert prc[:3] == b"PRC"
    header = struct.unpack_from("<26I", prc, 3)
    assert header[10] == 1 and header[16] == 6 and header[24] == len(prc)
    offsets = header[17:24]
    assert sorted(offsets) == list(offsets) and offsets[0] == 107
    assert prc.count(b"\x89PNG\r\n\x1a\n") == 2
    for offset in offsets[1:]:
        assert zlib.decompress(prc[offset:])


def embed_model(pdf, page, rect, prc):
    check_prc(prc)
    cameras = [
        view(pdf, *args)
        for args in [
            ("Perspective", 0.46, 0.37, 520),
            ("Front", 0, 0, 476),
            ("Rear", math.pi, 0, 476),
            ("Above", 0, math.pi / 2, 500),
        ]
    ]
    data = new_obj(pdf, f"/Type /3D /Subtype /PRC /VA [{' '.join(cameras)}] /DV 0", prc)
    # The printed image stays on the page even if the reader ignores 3D.
    # An empty transparent stamp avoids a doubled print or a second image.
    appearance = new_obj(
        pdf, "/Type /XObject /Subtype /Form /BBox [0 0 1 1] /Resources <<>>", b"q Q"
    )
    native = rect * ~page.transformation_matrix
    bounds = " ".join(f"{v:.4f}" for v in native)
    annotation = new_obj(
        pdf,
        f"""/Type /Annot /Subtype /3D /Rect [{bounds}]
        /P {page.xref} 0 R /Contents (BETTY enclosure. Select to rotate in a 3D-capable reader.)
        /NM (BETTY-{page.number}) /F 0 /3DD {data} /3DV {cameras[0]} /3DI true
        /3DA << /A /XA /AIS /L /D /PI /DIS /U /TB true /NP false >>
        /AP << /N {appearance} >>""",
    )
    kind, arr = pdf.xref_get_key(page.xref, "Annots")
    assert kind == "array"
    pdf.xref_set_key(page.xref, "Annots", arr[:-1] + " " + annotation + "]")


def field(page, rect, target):
    w = fitz.Widget()
    is_text = "field" in target
    w.field_name = target.get("field") or target["check"]
    w.field_label = w.field_name
    w.border_width = 0
    w.text_color = (0, 0.35, 0.32)
    if is_text:
        w.field_type = fitz.PDF_WIDGET_TYPE_TEXT
        w.field_flags = (
            fitz.PDF_TX_FIELD_IS_MULTILINE | fitz.PDF_TX_FIELD_IS_DO_NOT_SCROLL
        )
        w.text_font = "Helv"
        w.text_fontsize = 10.5
        w.text_maxlen = 260
        rect = rect + (5, 2, -5, -2)
    else:
        w.field_type = fitz.PDF_WIDGET_TYPE_CHECKBOX
        w.field_value = False
    w.rect = rect
    page.add_widget(w)


def publish(cache, titles, layout, dest):
    pdf = fitz.open(cache / "pages.pdf")
    assert len(pdf) == len(layout), len(pdf)
    pdf.set_metadata(
        {
            "title": "BETTY en concert | BETTY for live sound · FR / EN",
            "author": "Samuel Circuit Studio",
            "subject": "BTY-12 concept, console walkthrough and feedback",
            "keywords": "live sound, stage patch, monitor mixes, recording",
        }
    )
    pdf.set_toc(
        [
            [
                1 if (i - 1) % SIZE == 0 else 2,
                (
                    ("Français · " if i == 1 else "English · ")
                    if (i - 1) % SIZE == 0
                    else ""
                )
                + title,
                i,
            ]
            for i, title in enumerate(titles, 1)
        ]
    )
    cat = pdf.pdf_catalog()
    pdf.xref_set_key(cat, "PageMode", "/UseNone")
    pdf.xref_set_key(cat, "PageLayout", "/SinglePage")
    pdf.xref_set_key(cat, "Version", "/1.7")
    pdf.xref_set_key(cat, "OpenAction", f"[{pdf[0].xref} 0 R /Fit]")
    for i, items in enumerate(layout):
        page = pdf[i]
        units = fitz.Matrix(page.rect.width, page.rect.height)
        actions = items["targets"]
        links = [x for x in actions if "to" in x]
        for link in links:
            rect = fitz.Rect(link["rect"]) * units
            page.insert_link(
                {
                    "kind": fitz.LINK_GOTO,
                    "from": rect,
                    "page": int(link["to"]) - 1,
                    "to": fitz.Point(0, 0),
                }
            )
        page = pdf.reload_page(page)
        for item in actions:
            if "to" in item:
                continue
            rect = fitz.Rect(item["rect"]) * units
            if "field" in item or "check" in item:
                field(page, rect, item)
            else:
                assert i in (0, SIZE)
                embed_model(pdf, page, rect, (cache / "betty.prc").read_bytes())
    pdf.save(dest, garbage=4, deflate=True, deflate_fonts=True)
    pdf.close()


def verify(dest, cache):
    pdf = fitz.open(dest)
    data = dest.read_bytes()
    assert not any(
        tag in data
        for tag in (b"file://", b"/Launch", b"/JavaScript", b"/EmbeddedFiles")
    )
    assert len(pdf) == 2 * SIZE and len(pdf.get_toc()) == 2 * SIZE
    links = 0
    for i, page in enumerate(pdf, 1):
        assert "Samuel Circuit Studio" in page.get_text()
        ll = page.get_links()
        assert {l["page"] for l in ll} == set(
            range(0 if i <= SIZE else SIZE, SIZE if i <= SIZE else 2 * SIZE)
        ) | {(i - 1 + SIZE) % (2 * SIZE)}
        links += len(ll)
        page.get_pixmap(matrix=fitz.Matrix(1.16, 1.16)).save(cache / f"p{i}.png")
        assert all(link["kind"] == fitz.LINK_GOTO for link in ll)
    assert not pdf.embfile_count()
    annotations = [
        x
        for x in range(1, pdf.xref_length())
        if pdf.xref_get_key(x, "Subtype")[1] == "/3D"
    ]
    assert len(annotations) == 2
    stream = int(pdf.xref_get_key(annotations[0], "3DD")[1].split()[0])
    prc = pdf.xref_stream(stream)
    assert prc == (cache / "betty.prc").read_bytes()
    check_prc(prc)
    assert len(re.findall(r"(\d+) 0 R", pdf.xref_get_key(stream, "VA")[1])) == 4
    for idx in (SIZE - 1, 2 * SIZE - 1):
        final = pdf[idx]
        widgets = list(final.widgets())
        assert len(widgets) == 10
        for widget in widgets:
            assert not widget.field_value or widget.field_value == "Off"
            widget.field_value = (
                "Écoute scène"
                if widget.field_type == fitz.PDF_WIDGET_TYPE_TEXT
                else widget.on_state()
            )
            widget.update()
    test = fitz.open(stream=pdf.tobytes(), filetype="pdf")
    for idx in (SIZE - 1, 2 * SIZE - 1):
        filled = test[idx]
        assert all(w.field_value in ("Yes", "Écoute scène") for w in filled.widgets())
        filled.get_pixmap().save(cache / f"filled{idx}.png")
    test.close()
    pdf.close()
    print(
        f"FR and EN, {2 * SIZE} pages, {links} internal links, two models, 12 checks and 8 text responses verified"
    )
    print(dest, dest.stat().st_size)


def main():
    cli = argparse.ArgumentParser()
    cli.add_argument("--cache", type=Path, default=BOOK / ".cache/review")
    mode = cli.add_mutually_exclusive_group(required=True)
    mode.add_argument("--model", type=Path, help="path to the compiled PRC encoder")
    mode.add_argument(
        "--reuse",
        action="store_true",
        help="reuse the previous assembly renders and PRC for text-only edits",
    )
    cli.add_argument("--output", type=Path, default=FILE)
    args = cli.parse_args()
    cache = args.cache.resolve()
    cache.mkdir(parents=True, exist_ok=True)
    with sync_playwright() as app:
        browser = app.chromium.launch()
        if args.model:
            model.views(browser, cache)
            model.encode(cache, args.model.resolve())
        site, titles = compose(cache)
        layout = render(browser, cache, site)
        browser.close()
    draft = cache / "review-proof.pdf"
    publish(cache, titles, layout, draft)
    verify(draft, cache)
    args.output.write_bytes(draft.read_bytes())
    print("Published", args.output)


if __name__ == "__main__":
    main()
