# SPDX-License-Identifier: MIT
"""Check offline planning tools and optionally refresh BETTY's printable sheets and CAD previews."""

import argparse
import csv
import tempfile
from pathlib import Path
from xml.etree import ElementTree

import fitz
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[2]
ARCH = ROOT / "docs" / "architecture"
VIEWS = ARCH / "visuals"
MECH = ROOT / "mechanical"


def drawings():
    with (VIEWS / "panel-centres.csv").open(encoding="utf8") as src:
        rows = list(csv.DictReader(src))
    front = [r["feature"] for r in rows if r["face"] == "front"]
    assert len(front) == 19 and sum(n.startswith("I/O ") for n in front) == 12
    assert set(front) - {n for n in front if n.startswith("I/O ")} == {
        "MAIN L",
        "MAIN R",
        "WI-FI",
        "NETWORK",
        "USB-C",
        "MAIN PHONES",
        "PHONES LEVEL",
    }
    assert [r["feature"] for r in rows if r["face"] == "rear"] == [
        "LINK A",
        "LINK B",
        "AC IN",
    ]
    for f in VIEWS.glob("*.svg"):
        tree = ElementTree.parse(f)
        ids = [e.get("id") for e in tree.iter() if e.get("id")]
        assert len(set(ids)) == len(ids), f
        for use in tree.iterfind(".//{*}use"):
            ref = use.get("{http://www.w3.org/1999/xlink}href") or use.get("href")
            assert ref and ref.startswith("#") and ref[1:] in ids, (f, ref)


def print_sheets(page, write):
    pdf = VIEWS / "mockup-a4.pdf"
    if write:
        with tempfile.TemporaryDirectory() as tmp:
            html = Path(tmp) / "print.html"
            html.write_text(
                "<style>@page{size:A4 landscape;margin:0}*{padding:0;margin:0}"
                "img{width:297mm;height:210mm;display:block;break-after:page}"
                "img:last-child{break-after:auto}</style>"
                + "".join(
                    f'<img src="{VIEWS.as_uri()}/print-{sheet}.svg">'
                    for sheet in ("panels", "sides", "plan", "reference")
                ),
                encoding="utf8",
            )
            page.goto(html.as_uri())
            assert page.evaluate(
                "Array.from(document.images).every(i=>i.complete && i.naturalWidth)"
            )
            data = page.pdf(print_background=True, prefer_css_page_size=True)
    else:
        data = pdf.read_bytes()
    with fitz.open(stream=data, filetype="pdf") as doc:
        assert len(doc) == 4
        for sheet in doc:
            assert any(
                abs(d["rect"].width * 25.4 / 72 - 50) < 0.1
                for d in sheet.get_drawings()
            )
    if write:
        pdf.write_bytes(data)


def planner(page):
    page.goto((ARCH / "bandwidth.html").as_uri())
    assert page.locator("#up").inner_text() == "110.59 Mbit/s"
    page.locator("#extra").check()
    assert page.locator("#down").inner_text() == "147.46 Mbit/s"
    page.locator("#master").select_option("3")
    page.locator("#patches select").nth(2).select_option("9")
    assert page.locator("#local").inner_text().startswith("9 capture + 3")
    assert page.locator("#hops").inner_text().endswith("3 hops")
    page.locator("#profile").select_option("fixed")
    page.locator("#rate").select_option("192")
    assert "147.456 Mbit/s" in page.locator("#local").inner_text()
    assert "1152 bytes" in page.locator("#bytes").inner_text()
    # Evaluate in-page to avoid thousands of browser round trips.
    checked = page.evaluate("""() => {
      let tests = 0;
      for (let n = 1; n <= 6; n++) {
        by('units').value = n; units();
        for (let m = 1; m <= n; m++) {
          by('master').value = m; patch();
          for (const rate of [48,96,192]) for (let inputs=0; inputs<=12; inputs++)
            for (const returns of [true,false]) {
              ins.fill(inputs); by('rate').value=rate; by('extra').checked=returns; compute();
              const mbps = count => (count * n * rate * 32 / 1000).toFixed(2) + ' Mbit/s';
              if (by('up').textContent !== mbps(inputs) ||
                  by('down').textContent !== mbps(12-inputs+2*returns))
                throw Error([n,m,rate,inputs,returns].join('/'));
              tests++;
            }
        }
      }
      return tests;
    }""")
    assert checked == 1638
    page.locator("#reset").click()
    assert page.locator("#rec").inner_text() == "36 channels"
    page.set_viewport_size({"width": 375, "height": 770})
    assert page.evaluate("document.documentElement.scrollWidth<=375")
    page.goto((ARCH / "patch-planner.html").as_uri())
    page.locator('[data-map="IIIIIIIIIIII"]').click()
    assert "12 inputs" in page.locator("#counts").inner_text()
    assert "Main L/R" in page.locator("#counts").inner_text()
    assert page.evaluate("document.documentElement.scrollWidth<=375")


def viewer(page, vendor, write):
    file = MECH / ("vendor/mixer-detailed.html" if vendor else "mixer-3d.html")
    page.set_viewport_size({"width": 1370, "height": 870})
    page.goto(file.as_uri())
    page.wait_for_function("get('rack').textContent || get('err').textContent")
    assert not page.locator("#err").inner_text()
    names = page.evaluate("groups.map(g=>g[4])")
    assert names.count("WI_FI_132289") == 1
    assert {"WiFi", "NETWORK", "LINK", "USB_PD_reserve"} <= set(names)
    assert not any(n.startswith("FLEX_") for n in names)
    assert sum("_NE8" in n for n in names) == 3
    assert all(any(n.startswith(k) for n in names) for k in ("MAIN_L_", "MAIN_R_"))
    assert not page.locator("#tx").count()
    with page.expect_download() as download:
        page.locator("#printLabels").click()
    assert (
        download.value.path().read_bytes()
        == (MECH / "labels/Betty-labels-A4.pdf").read_bytes()
    )
    for view in (
        "angle",
        "front",
        "rear",
        "top",
        "lid",
        "inside",
        "plan",
        "air",
        "right",
    ):
        page.locator(f"[data-view={view}]").click()
        if write and not vendor and view in {"angle", "front", "rear", "top", "lid"}:
            stem = "fit" if view == "angle" else view
            page.locator("section").screenshot(path=str(MECH / f"{stem}-view.png"))
    page.locator("#reset").click()
    assert page.evaluate(
        "Array.from(document.querySelectorAll('input')).every(e=>e.checked)"
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--write",
        action="store_true",
        help="Refresh four-page PDF and public preview PNGs",
    )
    parser.add_argument(
        "--with-vendor",
        action="store_true",
        help="Also check the local supplier viewer",
    )
    args = parser.parse_args()
    drawings()
    with sync_playwright() as p:
        browser = p.chromium.launch(channel="msedge", headless=True)
        tab = browser.new_page()
        errors = []
        tab.on("pageerror", lambda e: errors.append(str(e)))
        print_sheets(tab, args.write)
        planner(tab)
        viewer(tab, False, args.write)
        if args.with_vendor:
            viewer(tab, True, False)
        assert not errors, errors
        browser.close()
    print(
        "Panel schedule, SVGs, four scale bars, 1,638 payload cases, planners and viewer checks passed."
    )
