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
    assert math.isclose(sum(float(b["blank_mm2"]) for b in boards.values()), 27497.2)
    ports = rows("connectors")
    assert len(ports) == 37 and len(rows("mounts")) == 42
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
        page.locator("#scene").screenshot(path=here / "board-view.png")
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
