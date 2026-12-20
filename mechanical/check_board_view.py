# SPDX-License-Identifier: MIT
"""Check the public C1 mechanical viewer without a server or network."""

import csv
import itertools
import math
from pathlib import Path

from playwright.sync_api import sync_playwright

here = Path(__file__).resolve().parent


def rows(key):
    with (here / f"board-{key}.csv").open(encoding="utf8") as f:
        return list(csv.DictReader(f))


def coordinates():
    boards = {b["id"]: b for b in rows("sizes")}
    assert set(boards) == {"MAIN", "TOP", "BOT", "NET", "USB", "HP"}
    assert math.isclose(sum(float(b["blank_mm2"]) for b in boards.values()), 27515.9)
    ports = rows("connectors")
    mounts = rows("mounts")
    assert len(ports) == 42 and len(mounts) == 46
    gaps = {(g["object_a"], g["object_b"]): float(g["nominal_mm"]) for g in rows("gaps")}
    assert gaps["BAY/tray", "BAY/entry space"] >= 5
    assert {(float(m["X"]),float(m["D"]),float(m["diameter_mm"])) for m in mounts
            if m["key"]=="RPS-65"} == set(itertools.product((9.175,79.025),(45.175,89.625),(3.2,)))
    for key in ("Fan_support", "IEC-IN", "entry space"):
        assert gaps["BAY/supply", "BAY/" + key] > 0, key
    jack, = [p for p in ports if p["key"]=="IEC-IN"]
    assert [float(jack[k]) for k in ("X","D","Y")] == [48,135.25,40]
    assert gaps["MAIN/LINK-B","BAY/IEC-IN"] > 0
    switch, = [p for p in ports if p["key"]=="WIFI-SETUP"]
    assert switch["board"]=="MAIN" and switch["part"]=="EVQP7A01P"
    assert [float(switch[k]) for k in ("X","D","Y")]==[209,135.25,28.1]
    for p in ports:
        if p["board"] in boards:
            b = boards[p["board"]]
            for axis, local in zip(
                b["u_v_normal"].split(), ("u", "v", "normal"), strict=True
            ):
                assert math.isclose(
                    float(b[axis + "0"]) + float(p[local]),
                    float(p[axis]),
                    abs_tol=0.001,
                )
    for r in rows("cables"):
        pts = [list(map(float, t.split())) for t in r["X_D_Y_mm"].split("|")]
        for k, owner in ((0, r["from"]), (-1, r["to"])):
            if owner == "CASE":  # RF lead starts at the rear of the bulkhead.
                assert r["id"] == "W10" and pts[k] == [210.5, 13.75, 69.5]
                continue
            p = next(a for a in ports if a["board"] == owner and a["key"] == r["id"])
            assert pts[k] == [float(p[a]) for a in "XDY"]
        assert round(
            sum(math.dist(a, b) for a, b in itertools.pairwise(pts)), 1
        ) == float(r["sampled_mm"])
    assert all(float(g["nominal_mm"]) > 0 for g in rows("gaps"))


def capture_readme(page):
    """Use the same meshes, panel decals and camera presets as the handbook."""
    style = page.add_style_tag(content="""
        #scene {position:fixed!important;inset:0!important;width:100vw!important;
                height:100vh!important;z-index:50}
        #scale,#read {display:none!important}
    """)
    for mode, name, height in (
        ("angle", "fit", 846), ("front", "front", 606),
        ("rear", "rear", 606), ("inside", "board", 900),
    ):
        page.set_viewport_size({"width": 1440, "height": height})
        page.evaluate("""async name=>{
            camera(name);
            document.querySelector("#dims").checked=false;
            draw();
            await new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(r)));
        }""", mode)
        page.wait_for_function("m=>mode===m && !queued && hit.some(Boolean)", arg=mode)
        page.locator("#scene").screenshot(path=here / f"{name}-view.png")
    style.evaluate("el=>el.remove()")
    page.set_viewport_size({"width": 1360, "height": 812})


def run():
    coordinates()
    errors = []
    with sync_playwright() as driver:
        browser = driver.chromium.launch()
        page = browser.new_page(offline=True, viewport={"width": 1360, "height": 812})
        page.on("pageerror", lambda e: errors.append(str(e)))
        page.set_default_timeout(6500)
        page.goto((here / "board-fit.html").as_uri())
        page.wait_for_function("typeof hit !== 'undefined' && hit.some(Boolean)")
        assert page.evaluate("parts.length===model.meshes.length && keys.length===6")
        limits = {r["id"]:[float(r[k]) for k in ("X0","X1","D0","D1","Y0","Y1")] for r in rows("sizes")}
        assert page.evaluate("Object.fromEntries(keys.map(k=>[k,boards[k].bounds]))") == limits
        assert page.evaluate("model.usbReserveOverlap") == 0.68
        assert page.evaluate("ports.find(p=>p.key==='USB-C').Y") == 25.18
        capture_readme(page)
        page.click("[data-mode=ac]")
        page.wait_for_function("!queued && parts.some(p=>p.k==='IEC-IN'&&hit.includes(p.i))")
        assert page.evaluate("!parts.some(p=>['AC-IO','guard','crank','selector'].includes(p.k))")
        page.click("[data-mode=angle]")
        page.uncheck("#cover")
        page.wait_for_function("!queued")
        assert page.evaluate("!parts.some(p=>p.type==='cover'&&shown(p))&&parts.filter(p=>p.type==='board'&&shown(p)).length===6")
        page.click("[data-mode=inside]")
        page.select_option("#pick", "STRIP")
        page.wait_for_function("!queued")
        page.locator("#scene").screenshot(path=here / "cluster-view.png")
        for board in ["MAIN", "NET", "TOP", "BOT", "USB", "HP"]:
            page.select_option("#pick", board)
            page.click("[data-measure]")
            page.wait_for_function("!queued")
            assert page.evaluate(
                "hit.some(Boolean)&&mode===(focus==='HP'?'right':'top')"
            )
            page.check("#mount")
            assert "fixings" in page.inner_text("#detail").lower()
        page.click("#home")
        for r in rows("cables"):
            page.click('[data-key="' + r["id"] + '"]')
            page.wait_for_function("!queued")
            assert page.evaluate("selected") == r["id"]
            assert r["sampled_mm"] + " mm path" in page.inner_text("#detail")
        page.click("[data-mode=spread]")
        page.wait_for_function("!queued")
        assert page.evaluate("!parts.some(p=>p.type==='lead'&&shown(p))")
        page.select_option("#pick", "MAIN")
        with (here.parent / "hardware/studio/MAIN/locations.csv").open(encoding="utf8") as stream:
            parts = {row["reference"]:row for row in csv.DictReader(stream) if row["constraint"]=="study"}
        packages=page.evaluate("model.packages")
        assert packages.keys()==parts.keys()
        for ref, row in parts.items():
            front = row["face"]=="F"
            box = limits["MAIN"]
            assert packages[ref]["origin"]==[round(box[0]+float(row["x_mm"]),3),
                round(box[3]-float(row["y_mm"]),3),box[5 if front else 4]], ref
        page.click("[data-key=U6]")
        assert "S27KS0642" in page.inner_text("#detail") and page.evaluate("selected")=="U6"
        page.evaluate("mark('C589')")
        assert page.evaluate("mode==='below'&&selected==='C589'")
        page.click("[data-key=U1]")
        assert page.evaluate("mode==='top'&&selected==='U1'")
        page.click("[data-key=LINK-A]")
        assert "106.00 / 40.00" in page.inner_text("#detail")
        for w, h in [(390, 844), (680, 340), (950, 625)]:
            page.set_viewport_size({"width": w, "height": h})
            page.click("[data-mode=rear]")
            page.wait_for_function("!queued")
            assert page.evaluate(
                "document.documentElement.scrollWidth<=innerWidth&&hit.some(Boolean)"
            )
        assert not errors, errors
        browser.close()
    print(
        "Verified coordinate transforms, all endpoints, boards, route selection, rear frame and responsive views."
    )


if __name__ == "__main__":
    run()
