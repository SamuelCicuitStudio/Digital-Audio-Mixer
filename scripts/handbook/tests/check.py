# SPDX-License-Identifier: MIT
"""Exercise the generated handbook directly from disk, with the network off."""

import base64
import csv
import json
import re
from html import unescape
from pathlib import Path
from urllib.parse import unquote

from geometry import verify
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[3]
BOOK = ROOT / "DOCUMENTATION.html"
GUIDE = "fpga/docs/FPGA-INTERCONNECT.md"
USB = "front-usb-c-electrical-connections"
ASSEMBLY = "mechanical/board-fit.html"
POWER = "docs/architecture/power-modes.html"


def inventory():
    source = BOOK.read_text(encoding="utf8")
    pages = json.loads(
        re.search('<script id="pages" type="application/json">([^<]+)', source)[1]
    )
    links = 0
    assert "docs/briefs/" not in source
    for folder, entrypoint in (("BETTY-Control", "pubspec.yaml"), ("BETTY-Audio", "CMakeLists.txt")):
        project = "software/" + folder
        assert project + "/README.md" in pages
        assert (ROOT / project / entrypoint).is_file()
    assert not any(path.startswith("software/windows/") for path in pages)
    board = pages["hardware/controller/README.md"]["body"]
    for table, expected in (("balls",709), ("contacts",600), ("ownership",None)):
        path = f"hardware/controller/{table}.csv"
        assert f'href="#/{path}"' in board, path
        with (ROOT / path).open(encoding="utf-8-sig", newline="") as stream:
            rows = list(csv.reader(stream))
        assert len(rows) > 1 and pages[path]["raw"] == rows, path
        if expected is not None:
            assert len(rows) == expected + 1, path
    for origin in ("docs/README.md", "docs/FEATURES.md", "control-ui/README.md"):
        assert 'href="control-ui/index.html?demo=tablet"' in pages[origin]["body"], origin
    views = {
        fig["anchor"] for page in pages.values() for fig in page.get("figures", [])
    }
    for p, entry in pages.items():
        assert (ROOT / p).is_file(), p
        body = entry.get("body", "")
        assert "&lt;details&gt;" not in body
        for target in re.findall('href="#/([^"]+)"', body):
            dest, _, anchor = unquote(unescape(target)).partition("#")
            if dest == "architecture":
                assert not anchor or anchor in views, (p, target)
                links += 1
                continue
            assert dest in pages, (p, target)
            if dest == ASSEMBLY and anchor:
                # The viewer resolves camera names and board names at run time.
                pages[dest].setdefault("view_links", set()).add(anchor)
            elif dest == POWER and anchor:
                assert f'id="{anchor}"' in (ROOT / POWER).read_text(encoding="utf8")
                pages[dest].setdefault("power_links", set()).add(anchor)
            elif anchor:
                assert f'id="{anchor}"' in pages[dest].get("body", ""), (p, target)
            links += 1
    print("Checked", len(pages), "indexed paths and", links, "cross-references")
    return pages


def check_paths(page):
    page.click(".archLink")
    page.wait_for_selector("#pathImage")
    count = page.evaluate("figures.length")
    assert count == page.evaluate("Object.keys(diagrams).length")
    assert page.locator(".pathTabs a").count() == 6
    page.click('[aria-label="Next diagram"]')
    page.wait_for_function("currentAnchor===figures[1].anchor")
    page.click('[aria-label="Previous diagram"]')
    page.wait_for_function("currentAnchor===figures[0].anchor")
    page.locator(".pathTabs a").nth(3).click()
    page.wait_for_function("currentAnchor===paths[3].views[0].anchor")
    page.click("#expandPath")
    page.wait_for_selector("#zoom[open]")
    page.keyboard.press("Escape")
    page.click("#readPath")
    page.wait_for_function("current===paths[3].views[0].path")
    page.locator(
        f'figure a[href="#/architecture#{page.evaluate("currentAnchor")}"]'
    ).click()
    page.wait_for_selector("#pathImage")
    for width, height in ((1366, 840), (1024, 768), (844, 390), (667, 320), (390, 844)):
        page.set_viewport_size({"width": width, "height": height})
        issues = page.evaluate("""async () => {
          const issues=[];
          for(const fig of figures){
            history.replaceState(null,"",link("architecture",fig.anchor));
            render();
            const img=$("pathImage");
            await img.decode();
            await new Promise(resolve=>requestAnimationFrame(resolve));
            const r=img.getBoundingClientRect();
            const fontSize=16*r.width/img.naturalWidth;
            if (img.alt!==fig.name || !img.src.endsWith(diagrams[fig.key].data) ||
                $("readPath").getAttribute("href")!==link(fig.path,fig.anchor))
                issues.push([fig.name,"wrong source"]);
            // Short phones may scroll if fitting would shrink type below 13px.
            const minHeight=Math.ceil(img.naturalHeight*13/16)+1;
            if ((innerHeight>=390 || r.top+minHeight<=innerHeight) &&
                r.bottom>innerHeight+1)
                issues.push([fig.name,innerHeight,"avoidable scrolling",r.bottom]);
            if (fontSize<13 || r.left<0 || r.right>innerWidth+1 ||
                document.documentElement.scrollWidth>innerWidth+1 ||
                r.width>img.parentElement.clientWidth+1)
                issues.push([fig.name,innerWidth,"bounds or font",fontSize]);
          }
          return issues;
        }""")
        assert not issues, issues
    page.select_option("#choosePath", index=0)
    page.wait_for_function("currentAnchor===figures[0].anchor")
    page.select_option("#chooseView", index=1)
    page.wait_for_function("currentAnchor===figures[1].anchor")
    page.click("#pathImage")
    page.wait_for_selector("#zoom[open]")
    page.keyboard.press("Escape")
    page.set_viewport_size({"width": 1366, "height": 840})
    print(
        f"PASS {count} diagrams in five layouts, two-way navigation, zoom and mobile selectors"
    )


def check_system_gallery(page):
    import fitz

    source = "hardware/system/BETTY-system-C3.pdf"
    with fitz.open(ROOT / source) as pdf:
        figures = page.locator('article figure[id^="system-sheet-"]')
        assert figures.count() == len(pdf)
        for number, sheet in enumerate(pdf, 1):
            anchor = f"system-sheet-{number}"
            figure = figures.nth(number - 1)
            assert figure.get_attribute("id") == anchor
            target = f"#/hardware/system/README.md#{anchor}"
            assert page.locator(f'article table a[href="{target}"]').count() == 1, target
            assert figure.locator("a").get_attribute("href") == f"{source}#page={number}"
            img = figure.locator("img")
            img.scroll_into_view_if_needed()
            img.evaluate("el => el.decode()")
            prefix, data = img.get_attribute("src").split(",", 1)
            assert prefix == "data:image/png;base64"
            actual = fitz.Pixmap(base64.b64decode(data, validate=True))
            expected = sheet.get_pixmap(alpha=False)
            assert (actual.width, actual.height) == (expected.width, expected.height)
            assert actual.digest == expected.digest, anchor
        print(f"PASS {len(pdf)} offline system sheets match the PDF and page links")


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
    assert page.locator(".chapterGrid a").count() >= 10
    for section, projects in (
        ("firmware", ("firmware/stm32", "firmware/esp32")),
        ("software", ("software/BETTY-Control", "software/BETTY-Audio")),
    ):
        group = page.locator(f'#nav .navGroup[data-id="{section}"]')
        assert group.count() == 1
        for folder in projects:
            assert group.locator(f'a[href="#/{folder}/README.md"]').count() == 1
            assert (ROOT / folder / "README.md").is_file()
    for name in ("BETTY-CONTROL", "SESSIONS"):
        link = f'#nav .navGroup[data-id="software"] a[href="#/docs/architecture/{name}.md"]'
        assert page.locator(link).count() == 1
    assert page.locator("[data-view]").count() == 5
    for i in range(5):
        page.click(f'[data-view="{i}"]')
        page.locator("#case").evaluate("el => el.decode()")
        if i == 2:
            assert page.locator("#photo").get_attribute("data-angle") == "access"
    check_paths(page)
    visit("hardware/system/README.md")
    check_system_gallery(page)
    fits()
    visit("data")
    topic = page.locator('#nav .navGroup[data-id="data"] .subgroup').last
    topic.locator("summary").click()
    report = topic.locator("a").first
    target = report.get_attribute("href")[2:]
    report.click()
    page.wait_for_function("dest => current===dest", arg=target)
    assert report.is_visible() and report.get_attribute("aria-current") == "page"
    visit("")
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
    saved_views = entries[ASSEMBLY]["view_links"]
    assert {"ac", "bay", "MAIN", "CORE", "access"} <= saved_views
    for view in sorted(saved_views):
        target = ASSEMBLY + "#" + view
        visit(target)
        page.wait_for_function("view => currentAnchor === view", arg=view)
        assert page.locator(".assetTop a.primary").get_attribute("href") == target
        # Opening the embedded assembly can block the renderer while it
        # decodes all bodies. Keep the fast timeout on ordinary tool pages.
        frame = page.locator("#tool").element_handle(timeout=24000).content_frame()
        frame.wait_for_function("""v => location.hash === '#' + v &&
            (Object.hasOwn(choices, v) ? focus === v :
                [...document.querySelectorAll('[data-mode]')].some(b =>
                    b.dataset.mode === v && mode === v))""", arg=view)
        fits()
    print("PASS", len(saved_views), "enclosure links in embedded and standalone URLs")
    for table, term, target in (("balls", "u2.a9", "HOST_DP"),
                                ("contacts", "j401.a49 host", "U2.A9"),
                                ("ownership", "c346 core", "U4")):
        visit(f"hardware/controller/{table}.csv")
        search = page.locator("#registerSearch")
        search.fill(term)
        visible = page.locator("#registerTable tbody tr:visible")
        assert visible.count() == 1 and target in visible.first.inner_text()
        search.fill("no-such-site")
        assert visible.count() == 0
        search.fill("")
        assert visible.count() == len(entries[f"hardware/controller/{table}.csv"]["raw"])-1
        fits()
    assert "auxStudy" in entries[POWER]["power_links"]
    for anchor in entries[POWER]["power_links"]:
        target = POWER + "#" + anchor
        visit(target)
        page.wait_for_function("a => currentAnchor === a", arg=anchor)
        assert page.locator(".assetTop a.primary").get_attribute("href") == target
        frame = page.locator("#tool").element_handle().content_frame()
        frame.wait_for_function("""a => location.hash === '#' + a &&
            document.getElementById(a)?.getBoundingClientRect().top < innerHeight""", arg=anchor)
        if anchor == "auxStudy":
            assert frame.locator("#sockets button").count() == 12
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
         for(const fig of pages[p].figures||[]){
           const img=document.querySelector(`article [data-diagram="${fig.key}"]`);
           const dest=img?.closest("figure").querySelector("a").getAttribute("href");
           if(dest!==link("architecture",fig.anchor))errors.push([p,fig.name,"missing return"]);
         }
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
    verify(BOOK)
    with sync_playwright() as pw:
        instance = pw.chromium.launch()
        exercise(instance, inventory())
        instance.close()
