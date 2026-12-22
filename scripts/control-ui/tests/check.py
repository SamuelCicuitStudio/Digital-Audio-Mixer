# SPDX-License-Identifier: MIT
"""Offline behavior and layout checks. Playwright is only needed here."""

import sys
from pathlib import Path
from tempfile import TemporaryDirectory

from playwright.sync_api import sync_playwright

ROOT = (Path(__file__).resolve().parents[3] / "control-ui")


def test_bundle(browser):
    sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
    import console_bundle

    with TemporaryDirectory() as folder:
        out = Path(folder) / "release"
        package = console_bundle.build(out)
        assert package == console_bundle.package()
        for name in ("manifest.json", "resources.bin", "console/index.html", "console/extra.js"):
            asset = out / name
            original = asset.read_bytes() if asset.is_file() else None
            asset.write_bytes(b"changed")
            try:
                console_bundle.check(out, *package)
            except ValueError:
                pass
            else:
                raise AssertionError(f"Accepted altered output {name}")
            if original is None:
                asset.unlink()
            else:
                asset.write_bytes(original)
        console_bundle.check(out, *package)
        page = browser.new_page(offline=True)
        errors = []
        page.on("requestfailed", lambda request: errors.append(request.url))
        page.on("pageerror", lambda error: errors.append(str(error)))
        page.goto((out / "console/index.html").as_uri())
        page.evaluate("document.fonts.ready")
        assert page.evaluate("ins().length === 8 && outs().length === 4")
        assert not errors, errors
        page.close()
    print("PASS installed console, firmware asset parity and changed file rejection")


def test_console(browser, preview=False):
    context = browser.new_context(offline=True, viewport={"width": 1440, "height": 900})
    page = context.new_page()
    page.set_default_timeout(4000)
    errors = []
    page.on("pageerror", lambda e: errors.append(str(e)))
    page.on("requestfailed", lambda request: errors.append(request.url))
    page.on(
        "request",
        lambda request: (
            errors.append(request.url) if not request.url.startswith("file:") else None
        ),
    )
    page.goto((ROOT / "index.html").as_uri())
    page.evaluate("document.fonts.ready")
    assert page.evaluate("Array.from(document.fonts).every(f=>f.status==='loaded')")

    def op(name, val=None):
        attr = f'[data-val="{val}"]' if val is not None else ""
        page.click(f'[data-op="{name}"]' + attr)

    def check(js):
        if not page.evaluate(js):
            raise AssertionError(js)

    def shot(name):
        if preview:
            page.wait_for_timeout(220)
            page.screenshot(path=str(ROOT / "assets/previews" / (name + ".png")))

    def accept():
        page.click("dialog .primary")

    def tab(name):
        op("tab", name)

    def viewport(w, h):
        page.set_viewport_size({"width": w, "height": h})
        check(
            "document.documentElement.scrollWidth<=innerWidth && workspace.scrollWidth<=workspace.clientWidth+1"
        )

    check(
        "ins().length===8 && outs().length===4 && document.querySelectorAll('[data-fader]').length===9"
    )
    shot("mixer")
    for w, h in (
        (1920, 1080),
        (1280, 720),
        (1024, 768),
        (768, 1024),
        (390, 844),
        (320, 720),
        (1440, 900),
    ):
        viewport(w, h)
        check(
            "Array.from(document.querySelectorAll('.strip')).every(el=>el.scrollHeight<=el.clientHeight+1)"
        )
    page.press("#f0", "ArrowUp")
    check("selected().fader===-2")
    op("undo")
    check("selected().fader===-2.5")
    op("redo")
    r = page.locator("#f0").bounding_box()
    page.mouse.move(r["x"] + 10, r["y"] + 20)
    page.mouse.down()
    page.mouse.move(r["x"] + 8, r["y"] + r["height"] - 5, steps=6)
    page.mouse.up()
    check("selected().fader < -60")
    op("undo")
    op("mute", 1)
    check("box().channels[1].mute && !selected().mute")
    op("solo", 0)
    op("clearSolo")
    op("panic")
    check("state.mute")
    op("panic")
    op("mini", 0)
    shot("equalizer")
    op("rename")
    page.fill("#channelLabel", "Solo vocal")
    accept()
    check("selected().name==='Solo vocal'")
    op("presets")
    page.fill("#presetLabel", "Vocal EQ")
    accept()
    op("next")
    op("presets")
    page.locator("button[data-load]").first.click()
    check(
        "JSON.stringify(selected().bands)===JSON.stringify(ins()[0].bands) && selected().name==='Guitar'"
    )
    op("previous")
    # Preserve channel isolation and all eight points while editing.
    r = page.locator("#graph [data-node='2']").bounding_box()
    page.mouse.move(r["x"] + r["width"] / 2, r["y"] + r["height"] / 2)
    page.mouse.down()
    page.mouse.move(r["x"] - 38, r["y"] - 11, steps=5)
    page.mouse.up()
    check("selected().bands[2].freq < 2500 && selected().bands[2].gain>4")
    page.locator("#graph").click(position={"x": 65, "y": 98})
    check("selected().bands.length===5")
    for n in range(5, 8):
        op("point", n)
    check("selected().bands.length===8 && box().channels[1].bands.length===4")
    page.press("[data-param=q]", "ArrowRight")
    check("selected().bands[7].q>1")
    op("deleteBand")
    check("selected().bands.length===7")
    tab("Dynamics")
    page.press("[data-param=threshold]", "ArrowRight")
    check("selected().threshold===-17 && box().channels[1].threshold===-18")
    shot("dynamics")
    for stage in ("Gate", "Expander", "Limiter", "De-esser", "Auto level"):
        op("processor", stage)
    op("auto", "AGC")
    op("auto", "ALC")
    check("selected().auto==='ALC'")
    tab("Input")
    op("phantom")
    page.keyboard.press("Escape")
    check("!selected().phantom")
    op("phantom")
    accept()
    check("selected().phantom && selected().mute")
    page.select_option("#source", "Line TRS")
    accept()
    check("!selected().phantom && selected().mute")
    assert page.is_disabled("[data-op=phantom]")
    page.select_option("#dca", "1")
    op("hide")
    op("groups")
    page.fill("#group0", "-5")
    accept()
    check("groupOf(selected()).level===-5")
    op("select", 0)
    op("copy")
    op("next")
    op("paste")
    check(
        "selected().auto==='ALC' && selected().bands.length===7 && selected().group===0"
    )
    tab("Sends")
    page.press("[data-send='8']", "ArrowRight")
    op("sendPre", 8)
    check("!selected().sends[8].pre")
    op("hide")
    page.select_option("#bus", "8")
    check("ui.page==='Routing' && ui.bus===8")
    op("monitor", 9)
    original = page.evaluate("JSON.stringify(ins().map(c=>[c.fader,c.sends[8]]))")
    page.press("#f0", "ArrowUp")
    page.press("#f0", "0")
    op("pre", 0)
    op("auxTap", 0)
    op("sendEnable", 0)
    check(
        "!ins()[0].sends[9].pre && ins()[0].sends[9].raw && ins()[0].sends[9].level===-80"
    )
    op("sendEnable", 0)
    check("ins()[0].sends[9].level===0")
    op("mute", -1)
    check("dest().outMute && !state.main.outMute && !box().channels[8].outMute")
    op("monitor", 8)
    assert original == page.evaluate(
        "JSON.stringify(ins().map(c=>[c.fader,c.sends[8]]))"
    )
    op("auxRename")
    page.fill("#newAuxName", "Drum mix")
    accept()
    check("dest().auxName==='Drum mix'")
    op("routeView", "Matrix")
    page.click("[data-op=route][data-val='0'][data-to='9']")
    page.fill("#value", "-16")
    accept()
    check("box().channels[0].sends[9].level===-16")
    op("routeView", "Returns")
    op("addReturn")
    accept()
    check("state.returns.length===1")
    op("addReturn")
    page.select_option("#returnFrom", "NETWORK:0:1")
    accept()
    check("document.querySelector('dialog').open && state.returns.length===1")
    page.keyboard.press("Escape")
    op("goto", "Patch")
    check("document.querySelectorAll('.socket').length===12")
    op("socket", 0)
    op("role", "output")
    accept()
    check("ins().length===7 && box().channels[0].outMute")
    page.select_option("#preset", "12")
    accept()
    op("goto", "Mixer")
    op("scrollRight")
    check(
        "ins().length===12 && document.querySelectorAll('.strips .strip').length===12"
    )
    op("goto", "Patch")
    page.select_option("#preset", "0")
    accept()
    op("goto", "Mixer")
    check("ins().length===0 && dest()===state.main")
    op("goto", "System")
    op("settingsTab", "Details")
    assert page.locator('#power-preview [data-power-mode="single"]').count() == 1
    ports = page.inner_text("#ports-preview")
    for requirement in ("Left · COMPUTER", "Right · HOST", "USB 3.0", "USB 2.0 High Speed",
                        "PD input", "charging require AC", "Wi-Fi or NETWORK"):
        assert requirement in ports
    assert page.locator("#ports-preview button").count() == 0
    assert "20 V / 3 A" in page.text_content("#power-preview")
    assert "no telemetry" in page.text_content("#power-preview")
    assert "15 V / 3 A" in page.text_content("#power-preview")
    op("powerTier", "full")
    accept()
    check("pdPreview==='full'")
    assert "Full USB power runs the local mixer only" in page.inner_text("#ports-preview")
    op("powerTier", "limited")
    accept()
    check("pdPreview==='limited' && state.mute")
    assert "Amber pulse" in page.inner_text("[data-status-preview]")
    assert "Limited power allows four powered FLEX positions" in page.inner_text("#ports-preview")
    check("""(() => {
        const channels=outs();
        for (const c of channels.slice(0,4)) phoneMixes.set(c.id,{trim:-60,ceiling:-12});
        const veto=poweredFlex()===4 && pdVeto(channels[4]) && !pdVeto(channels[0]);
        resetPhones();
        return veto && !pdVeto(channels[4]);
    })()""")
    op("powerTier", "ac")
    accept()
    check("pdPreview==='ac'")
    assert "Amber pulse" not in page.inner_text("[data-status-preview]")
    op("settingsTab", "Session")
    before_wifi = page.evaluate("JSON.stringify(state)")
    op("settingsTab", "Wi-Fi")
    page.select_option('[data-radio="mode"]', "APSTA")
    page.click('[data-rf="scan"]')
    page.click('[data-rf="connect"]')
    assert "CH 11" in page.inner_text(".rf-readout")
    assert page.input_value('[data-radio="channel"]') == "6"
    page.click('[data-rf="loss"]')
    assert "CH 11" in page.inner_text(".rf-readout")
    page.click('[data-rf="pick"][data-id="1"]')
    page.click('[data-rf="connect"]')
    assert "5 GHz" in page.inner_text(".rf-readout")
    assert page.input_value('[data-radio="channel"]') == "6"
    op("settingsTab", "Update")
    assert page.is_disabled('[data-rf="check"]')
    page.select_option('[data-radio="online"]', "true")
    page.click('[data-rf="check"]')
    assert "unknown" in page.inner_text(".radio-console [role=status]")
    page.select_option('[data-radio="source"]', "Local file")
    page.set_input_files("#release-preview", {"name": "demo.bin", "mimeType": "application/octet-stream", "buffer": b"preview"})
    assert "demo.bin" in page.inner_text(".radio-console [role=status]")
    page.select_option('[data-radio="source"]', "USB drive")
    page.click('[data-rf="drive"]')
    assert page.is_disabled('[data-rf="install"]')
    op("settingsTab", "Wi-Fi")
    assert page.locator('[data-radio="mode"] option[value="Off"]').evaluate("option => option.disabled")
    page.locator('[data-radio="mode"]').evaluate("""el=>{
        el.value='Off';
        el.dispatchEvent(new Event('change',{bubbles:true}));
    }""")
    assert page.input_value('[data-radio="mode"]') == "APSTA"
    path = page.locator('[data-radio="path"]')
    assert not path.locator('option[value="usb"]').count()
    path.evaluate("""el=>{
        el.add(new Option('Invalid','usb'));
        el.value='usb';
        el.dispatchEvent(new Event('change',{bubbles:true}));
    }""")
    assert path.input_value() == "wireless"
    assert page.locator('[data-radio="mode"] option[value="Off"]').evaluate("option => option.disabled")
    path.select_option("ethernet")
    page.select_option('[data-radio="mode"]', "Off")
    assert not page.locator('[data-rf="scan"]').count()
    page.click('[data-rf="recover"]')
    assert page.input_value('[data-radio="mode"]')=="AP"
    page.fill('[data-radio="name"]', "My stage")
    page.locator('[data-radio="name"]').press("Tab")
    page.click('[data-rf="recover"]')
    assert page.input_value('[data-radio="name"]')=="My stage"
    page.click('[data-rf="defaults"]')
    assert page.input_value('[data-radio="name"]')!="My stage"
    assert page.evaluate("JSON.stringify(state)") == before_wifi
    op("settingsTab", "Session")
    page.select_option("#units", "6")
    accept()
    op("settingsTab", "Details")
    assert page.locator('#power-preview [data-power-mode="rack"]').count() == 1
    assert "USB cannot power a chain" in page.text_content("#power-preview")
    assert "20 V / 3 A" not in page.text_content("#power-preview")
    op("settingsTab", "Session")
    page.select_option("#pc", "2")
    accept()
    page.select_option("#mainUnit", "4")
    accept()
    check("activeUSB() && state.count===6 && state.mute")
    check("!activeUSB(4) && state.pc===2 && state.mainUnit===4")
    op("rate", 192)
    accept()
    check("state.rate===192")
    op("goto", "Scenes")
    op("save")
    page.fill("#sceneName", "Late set")
    accept()
    page.reload()
    op("goto", "Scenes")
    page.locator("[data-op=recall]").last.click()
    accept()
    check(
        "state.scene==='Late set' && state.mute && state.units.every(u=>u.channels.every(c=>!c.phantom))"
    )
    op("recall", "default")
    accept()
    op("panic")
    viewport(390, 844)
    op("goto", "Mixer")
    shot("mobile")
    op("goto", "Patch")
    viewport(1440, 900)
    shot("patch")
    op("goto", "Routing")
    shot("monitors")
    op("goto", "Mixer")
    viewport(390, 844)
    op("select", 2)
    tab("EQ")
    assert page.is_visible("#graph")
    op("hide")
    for route in ("Patch", "Routing", "Scenes", "System", "Mixer"):
        op("goto", route)
        viewport(390, 844)
    for w, h in (
        (844, 390),
        (1024, 768),
        (667, 375),
        (1280, 720),
        (1920, 864),
        (568, 320),
    ):
        viewport(w, h)
        op("goto", "Patch")
        check(
            "document.querySelector('.fixed img').width<=42 && new Set([...document.querySelectorAll('.socket')].map(s=>s.getBoundingClientRect().top)).size===2"
        )
        check(
            "document.querySelector('.patchEdit').getBoundingClientRect().bottom<=innerHeight"
        )
        op("goto", "Routing")
        check(
            "document.querySelector('.sendEnable').getBoundingClientRect().top>=document.querySelector('.level').getBoundingClientRect().bottom"
        )
        if w == 844:
            shot("phone-monitors")
        op("goto", "Mixer")
        op("mini", 0)
        if w == 844:
            shot("phone-eq")
        check("document.querySelector('#graph').getBoundingClientRect().height>=105")
        check(
            "document.querySelector('.editor-top').scrollWidth<=document.querySelector('.editor-top').clientWidth+1"
        )
        tab("Dynamics")
        r = page.locator("#curve").bounding_box()
        page.mouse.click(r["x"] + r["width"] * 0.43, r["y"] + r["height"] / 2)
        check("selected().threshold < -30")
        tab("Input")
        tab("Sends")
        op("hide")
    assert not errors, errors
    context.close()
    print(
        "PASS offline mixer, desktop, portrait and landscape, EQ drag, faders, dynamics, DCA, patch, phantom, buses, scenes, USB and linked PC"
    )


if __name__ == "__main__":
    with sync_playwright() as p:
        chromium = p.chromium.launch()
        try:
            test_bundle(chromium)
            test_console(chromium, "--previews" in sys.argv)
        finally:
            chromium.close()
