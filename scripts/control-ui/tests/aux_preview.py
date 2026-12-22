# SPDX-License-Identifier: MIT
"""Exercise the twelve local mono headphone previews, independently of any device."""
from pathlib import Path
import sys
from playwright.sync_api import sync_playwright

root = (Path(__file__).resolve().parents[3] / "control-ui")


def check(page):
    errors = []
    page.on("pageerror", lambda e: errors.append(str(e)))
    page.goto((root / "index.html").as_uri())
    page.evaluate("document.fonts.ready")
    run = page.evaluate

    def op(key, value=None):
        slot = f'[data-val="{value}"]' if value is not None else ""
        page.locator(f'[data-op="{key}"]{slot}').first.click()

    def apply():
        page.click("#dialog .primary")
        assert not page.locator("#dialog").is_visible()

    def set_mode(mode):
        op("auxMode")
        page.select_option("#auxMode", mode)
        apply()

    op("goto", "Patch")
    assert not page.locator('[data-op="auxMode"]').count()
    op("socket", 8)
    set_mode("phones")
    assert run("phoneMixes.size===1 && phoneMix(mixChannel(8)).trim===-60 && mixChannel(8).outMute")
    op("openPort")
    op("auxMode")
    page.fill("#listenLimit", "-6")
    page.locator("#listenTrim").fill("-18")
    if "--preview" in sys.argv:
        page.screenshot(path=str(root / "assets/previews/aux-headphones.png"))
    apply()
    assert run("phoneGain(dest())===8250/65536 && phoneGain(state.main)===1")
    op("mute", -1)
    assert run("!dest().outMute")
    op("auxMode")
    page.fill("#listenLimit", "-3")
    apply()
    assert run("dest().outMute && !phoneMix(mixChannel(9))")
    op("auxMode")
    page.locator("#listenTrim").fill("-80")
    apply()
    assert run("phoneGain(dest())===0")
    run("""() => {
        deck.output='b0.09';
        deck.gain={gain:{value:1},disconnect(){}};
        state.mute=false; dest().outMute=false; applyPlaybackMute();
    }""")
    assert run("deck.gain.gain.value===0 && sceneCopy(state).units[0].channels[8].outMute")
    run("deck.gain=null")
    for width, height in ((390, 844), (844, 390), (1366, 840)):
        page.set_viewport_size(dict(width=width, height=height))
        op("auxMode")
        assert run("document.documentElement.scrollWidth<=innerWidth && $('dialog').scrollWidth<=$('dialog').clientWidth+1")
        page.click("#dialog [data-dismiss]")
    set_mode("line")
    assert run("!phoneMixes.size && dest().outMute")
    op("goto", "Patch")
    page.select_option("#preset", "0")
    apply()
    op("openPort")
    assert run("outs().length===12 && ins().length===0")
    for i in range(12):
        page.select_option("#monitorUnit", str(i))
        set_mode("phones")
        op("auxMode")
        page.locator("#listenTrim").fill(str(-55 + i))
        apply()
    assert run("outs().every((c,i)=>phoneMix(c).trim===-55+i && c.outMute && !c.phantom)")
    assert run("!JSON.stringify(sceneCopy(state)).includes('listenTrim')")
    op("goto", "Patch")
    op("socket", 11)
    op("role", "input")
    apply()
    assert run("phoneMixes.size===11 && !phoneMixes.has(11) && mixChannel(11).mute")
    run("restoreScene(sceneCopy(state))")
    assert run("state.mute && phoneMixes.size===0 && outs().every(c=>c.outMute)")
    run("chooseMonitor(0)")
    set_mode("phones")
    run("selectPlayerTarget('test')")
    assert run("phoneMixes.size===0 && dest().outMute")
    assert not errors, errors
    print("PASS AUX mode, local playback, trim, mute, 12 sends, role change, recall and receiver lock")


if __name__ == "__main__":
    with sync_playwright() as pw:
        browser = pw.chromium.launch()
        page = browser.new_page(offline=True, viewport={"width": 1280, "height": 800})
        page.set_default_timeout(3500)
        check(page)
        browser.close()
