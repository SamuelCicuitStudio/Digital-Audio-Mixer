# SPDX-License-Identifier: MIT
"""Open the standalone placement drawings offline and trace representative contacts."""
import csv
from pathlib import Path
import sys

from playwright.sync_api import sync_playwright


def test(folder):
    errors = []
    with sync_playwright() as player:
        browser = player.chromium.launch()
        page = browser.new_page(offline=True, viewport={"width":1240, "height":820})
        page.set_default_timeout(15000)
        page.on("pageerror",lambda exc: errors.append(str(exc)))
        page.goto((folder/"placement.html").as_uri())
        count = 0
        for key, start in (("NET","F"), ("HP","F"), ("USB","F"), ("TOP","F"), ("BOT","B"), ("MAIN","F")):
            with (folder/key/"locations.csv").open(encoding="utf8",newline="") as f:
                placements = list(csv.DictReader(f))
            page.get_by_role("button", name=key, exact=True).click()
            page.wait_for_function("k=>name===k",arg=key)
            assert page.evaluate("side") == start
            assert page.locator("#parts option").count() == len(placements)
            for face in ("front","back"):
                page.locator("#"+face).click()
                assert page.locator("#plan path").bounding_box()["width"] > 100
            for row in placements:
                ref = row["reference"]
                page.select_option("#parts",ref)
                selected = page.locator('#plan g[data-ref="'+ref+'"]')
                assert selected.is_visible(), (key,ref)
                assert page.locator("#pinlist div").count()>0
                assert page.evaluate("all[name].items.find(x=>x.ref===chosen).origin") == [
                    float(row["x_mm"]), float(row["y_mm"])]
                count += 1
            page.locator("#zoom").click()
            assert page.locator("#plan circle").is_visible()
            page.locator("#zoom").click()
        for board,ref,pin,signal in (("MAIN","U1","D7","PCIE_TX_P"), ("MAIN","J108","10","HOST_TX_P"),
                                     ("USB","J2","10","HOST_TX_P"), ("USB","J2","13","PCIE_RX_P"),
                                     ("MAIN","U6","D3","RAM_DQ0"), ("MAIN","U1","T3","RAM_CK"),
                                     ("MAIN","J101","40","F01_XLR_P"), ("TOP","J8","1","F01_XLR_P"),
                                     ("NET","J1","SH","NET_G"), ("NET","J2","1","NET_LINE_AP")):
            page.get_by_role("button",name=board,exact=True).click()
            page.wait_for_function("k=>name===k",arg=board)
            page.select_option("#parts",ref)
            with page.expect_popup() as popup:
                page.locator("#pinlist").get_by_role("link", name=pin, exact=True).first.click()
            trace = popup.value
            trace.on("pageerror", lambda error: errors.append(str(error)))
            print("Trace", board, ref, pin, trace.url, flush=True)
            trace.locator("#trace-panel").wait_for(state="visible")
            assert signal in trace.locator(".trace-info").inner_text(), (board,ref,pin)
            trace.wait_for_function("""() => [...document.querySelectorAll('.canvas')]
                .some(c => c.querySelector('.trace-map .lit') && c.querySelector('img').naturalWidth
                    && c.getBoundingClientRect().bottom > 0 && c.getBoundingClientRect().top < innerHeight)""")
            assert trace.locator(".trace-map .lit").count()
            trace.close()
        page.set_viewport_size({"width":375,"height":760})
        assert page.evaluate("document.documentElement.scrollWidth<=innerWidth")
        if (folder/"models.html").exists():
            page.goto((folder/"models.html").as_uri())
            assert page.locator("#views button").count()==8
            assert int(page.inner_text("#placed"))==count-6
            assert page.locator("#grid button").count()==30
            assert page.locator("#ramgrid button").count()==4
            for button in page.locator("#views button").all():
                button.click()
                page.locator("#photo").evaluate("img=>img.decode()")
                assert page.locator("#memory").is_visible()==button.inner_text().startswith("MAIN")
            page.locator("#views button").nth(1).click()
            assert page.locator("#gtpgrid button").count()==4
            for cap,ball in zip(("C763","C764","C765","C766"),("D6","D10","B7","B9")):
                page.locator("#"+cap).click()
                assert "U1."+ball in page.inner_text("#gtpout")
            for cap,ball in zip(("C589","C590","C591","C592"),("B4","D1","E4","B4")):
                page.locator("#"+cap).click()
                assert "U6."+ball in page.inner_text("#ramout")
            with (folder/"3dmodels/stm32.csv").open(encoding="utf8") as f:
                caps=list(csv.DictReader(f))
            assert page.locator("#grid button").count()==len(caps)
            for row in caps:
                if row["orientation_review"]:
                    button=page.locator("#"+row["capacitor"])
                    assert row["orientation_review"]==button.get_attribute("title")
                    button.click()
                    text=page.inner_text("#readout")
                    assert all(row[k] in text for k in ("ball","orientation_review","pad2_to_ball_xy_mm"))
            import json
            report = json.loads((folder/"MAIN/report.json").read_text(encoding="utf8"))
            pages = {row["id"]: i for i, row in enumerate(report["sheets"], 1)}
            for readout, sheet in [("#gtpout", "Fabric_Detail"), ("#ramout", "Fabric_Detail"), ("#readout", "Control_1")]:
                assert page.locator(readout+" a").get_attribute("href").endswith(f"#page={pages[sheet]}")
            page.fill("#search","S27KS0642")
            assert page.locator("#items tr").count()==1
            assert page.locator("#items tr td").first.inner_text()=="U6"
            assert page.evaluate("document.documentElement.scrollWidth<=innerWidth")
            print("Eight KiCad views, U1, U2 and U6 supply maps checked offline")
        browser.close()
    assert not errors, errors
    print(count,"footprints on six PCBs, both faces and ten schematic traces checked offline")


if __name__ == "__main__":
    test(Path(sys.argv[1]).resolve() if len(sys.argv)>1 else (Path(__file__).resolve().parents[2] / "hardware")/"studio")
