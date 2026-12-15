# SPDX-License-Identifier: MIT
"""Exercise the generated handbook directly from disk, with the network off."""

import json
import re
from html import unescape
from pathlib import Path
from urllib.parse import unquote

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[3]
BOOK = ROOT / "DOCUMENTATION.html"
GUIDE = "fpga/docs/FPGA-INTERCONNECT.md"
USB = "front-usb-c-electrical-connections"


def inventory():
    source = BOOK.read_text(encoding="utf8")
    pages = json.loads(
        re.search('<script id="pages" type="application/json">([^<]+)', source)[1]
    )
    links = 0
    assert "docs/briefs/" not in source
    for p, entry in pages.items():
        assert (ROOT / p).is_file(), p
        body = entry.get("body", "")
        assert "&lt;details&gt;" not in body
        for target in re.findall('href="#/([^"]+)"', body):
            dest, _, anchor = unquote(unescape(target)).partition("#")
            assert dest in pages, (p, target)
            if anchor:
                assert f'id="{anchor}"' in pages[dest].get("body", ""), (p, target)
            links += 1
    print("Checked", len(pages), "indexed paths and", links, "cross-references")
    return pages


def exercise(browser, entries):
    page = browser.new_page(offline=True, viewport={"width": 1366, "height": 840})
    errors = []
    page.set_default_timeout(6000)
    page.on("pageerror", lambda err: errors.append(str(err)))
    page.on(
        "request",
        lambda r: (
            errors.append(r.url[:120])
            if r.url.startswith(("http:", "https:"))
            else None
        ),
    )

    def visit(path):
        page.goto(BOOK.as_uri() + "#/" + path)
        page.wait_for_function("dest => current===dest", arg=path.split("#")[0])

    def fits():
        assert page.evaluate("document.documentElement.scrollWidth<=innerWidth+1"), (
            page.url
        )

    visit("")
    assert page.locator(".chapterGrid a").count() >= 8
    for i in range(4):
        page.click(f'[data-view="{i}"]')
        page.locator("#case").evaluate("el => el.decode()")
    page.click("#photo")
    page.click("#more")
    page.keyboard.press("Escape")
    page.keyboard.press("Control+k")
    page.fill("#query", "USB-C electrical")
    assert (
        page.locator("#results a").first.get_attribute("href")
        == "#/" + GUIDE + "#" + USB
    )
    page.keyboard.press("Enter")
    page.wait_for_selector("#" + USB)
    assert page.locator("#" + USB).bounding_box()["y"] < 180
    page.click("#save")
    page.click("#theme")
    page.click("#foldAll")
    assert not page.locator(".fold[open]").count()
    page.evaluate("window.dispatchEvent(new Event('beforeprint'))")
    assert not page.locator(".fold:not([open])").count()
    page.evaluate("window.dispatchEvent(new Event('afterprint'))")
    assert not page.locator(".fold[open]").count()
    page.click("#foldAll")
    page.click("#settings")
    page.uncheck("#expanded")
    visit("docs/ROADMAP.md")
    assert not page.locator(".fold[open]").count()
    page.reload()
    assert page.locator("body").get_attribute("data-theme") == "dark"
    page.click("#settings")
    page.check("#expanded")
    page.click("#settings")
    visit("saved")
    assert page.locator(".row").first.get_attribute("href") == "#/" + GUIDE
    page.click(".row")
    page.wait_for_selector("#article")
    page.locator("figure img").first.click()
    page.click("#more")
    assert page.inner_text("#reset") != "Fit"
    page.keyboard.press("Escape")
    page.click("#nextPage")
    page.wait_for_function("p=>current!==p", arg=GUIDE)
    page.click("#prevPage")
    page.wait_for_function("p=>current===p", arg=GUIDE)
    page.click("#theme")
    for w, h in ((844, 390), (667, 320), (390, 844), (1024, 768)):
        page.set_viewport_size({"width": w, "height": h})
        for p in (
            "",
            "tools",
            "mechanical",
            "data",
            GUIDE,
            "fpga/docs/FPGA-ENGINEERING-AUDIT.md",
            "fpga/contracts/board-signals.csv",
        ):
            visit(p)
            fits()
        visit(GUIDE)
        page.select_option("#jump", USB)
        page.wait_for_function("a=>currentAnchor===a", arg=USB)
        assert page.locator("#" + USB).bounding_box()["y"] < 120
    page.set_viewport_size({"width": 1366, "height": 840})
    for p in page.evaluate("apps"):
        visit(p)
        page.wait_for_selector("iframe")
        child = page.frame_locator("#tool")
        child.locator("body").wait_for()
        assert child.locator("body").inner_text().strip(), p
        page.click("#maximize")
        assert page.locator("#tool").bounding_box()["height"] > 760
        page.click("#maximize")
        fits()
    for p, item in entries.items():
        if item["kind"] == "wav":
            visit(p)
            page.eval_on_selector("audio", "e=>{e.preload='metadata';e.load()}")
            page.wait_for_function("document.querySelector('audio').duration>0")
    # Parse and decode every figure, even a distant one in a folded section.
    issues = page.evaluate("""async () => {
       let errors=[];
       for(const p of order.filter(p=>['doc','png','svg'].includes(pages[p].kind))){
         history.replaceState(null,"",link(p));render();
         for(const img of document.querySelectorAll("article img, .plate")){
           img.loading="eager";
           try{await img.decode()}catch{errors.push([p,"image",img.src.slice(0,70)])}
         }
         if(document.documentElement.scrollWidth>innerWidth+1)errors.push([p,"overflow"]);
       }
       return errors
    }""")
    assert not issues, issues
    assert not errors, errors
    print(
        "PASS offline tools, search, sections, navigation, zoom, audio, bookmarks, themes, print controls and five viewport sizes"
    )
    page.close()


if __name__ == "__main__":
    with sync_playwright() as pw:
        instance = pw.chromium.launch()
        exercise(instance, inventory())
        instance.close()
