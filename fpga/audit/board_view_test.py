# SPDX-License-Identifier: MIT
"""Optional Chromium interaction test. Run in fpga/ after the generator check."""

import csv
import io
import sys
from pathlib import Path

from playwright.sync_api import sync_playwright


def check(ok, message):
    if not ok:
        raise ValueError(message)


def exercise(page, preview):
    errors = []
    page.on("pageerror", lambda err: errors.append(str(err)))
    page.set_default_timeout(5000)
    page.goto(Path("board-ui/html/index.html").resolve().as_uri())
    page.wait_for_selector("#bank16")
    if preview:
        page.screenshot(path=preview, full_page=True)
    for width in (1410, 1024, 768, 390, 320):
        page.set_viewport_size({"width": width, "height": 920})
        for tab in ("ports", "freeze", "allocation"):
            page.click(f'[data-tab="{tab}"]')
            check(page.is_visible("#" + tab), tab)
            check(
                page.evaluate("document.documentElement.scrollWidth <= innerWidth"),
                width,
            )
    page.click("#bank35")
    page.click("#enable")
    check("168 / 285" in page.inner_text("#stats"), "optional DDR")
    check("111" in page.inner_text("#stats"), "held mates")
    ids = set()
    for n in (16, 15, 13, 14, 35, 34):
        page.click("#bank" + str(n))
        for btn in page.locator("#use button").evaluate_all(
            "items=>items.map(b=>b.id)"
        ):
            page.click("#" + btn)
            check(page.get_attribute("#" + btn, "aria-pressed") == "true", btn)
            ids.add(btn)
    check(len(ids) == 11, "feature groups")
    page.click("#base")
    check("112 / 285" in page.inner_text("#stats"), "mixer only")
    page.click("#bank13")
    page.click("#use-host")
    page.click("#reason button")
    check(
        "60 input bits · 43 output bits" in page.inner_text("#summary"), "control bits"
    )
    page.click("#clear")
    check(page.locator("#lines tr").count() == 36, "port coverage")
    page.fill("#query", "converters.sd_in")
    check(
        page.locator("#lines tr").count() == 1
        and "adc_in" in page.inner_text("#lines"),
        "RTL connection",
    )
    page.fill("#query", "usb")
    page.select_option("#direction", "output")
    check(page.locator("#lines tr").count() == 2, "USB outputs")
    with page.expect_download() as csv_file:
        page.click("#download")
    text = csv_file.value.path().read_text(encoding="utf8")
    rows = list(csv.DictReader(io.StringIO(text)))
    check({r["port"] for r in rows} == {"usb_enabled", "usb_out"}, "CSV filter")
    check(all(r["physical_pin"] == "Unassigned" for r in rows), "pin claim")
    page.fill("#query", "missing-port")
    check(page.is_disabled("#download"), "empty filter")
    page.click('[data-tab="freeze"]')
    page.click("#seeSignals")
    check("107 input bits" in page.inner_text("#summary"), "all inputs")
    check("80 output bits" in page.inner_text("#summary"), "all outputs")
    check(not errors, errors)
    print("PASS board explorer, 5 widths, 6 banks, 11 groups, 36 ports, filtered CSV")


if __name__ == "__main__":
    with sync_playwright() as p:
        browser = p.chromium.launch()
        try:
            exercise(
                browser.new_page(viewport={"width": 1410, "height": 1020}),
                sys.argv[1] if len(sys.argv) > 1 else None,
            )
        finally:
            browser.close()
