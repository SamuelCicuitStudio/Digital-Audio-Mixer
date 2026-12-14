# SPDX-License-Identifier: MIT
"""Landscape console checks. Browser mic input is synthetic throughout."""

import sys
from pathlib import Path

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]


def run(browser, previews=False):
    ctx = browser.new_context(
        offline=True, has_touch=True, viewport={"width": 844, "height": 390}
    )
    pg = ctx.new_page()
    pg.set_default_timeout(3500)
    errors = []
    pg.on("pageerror", lambda e: errors.append(e.stack))
    pg.on(
        "request",
        lambda r: errors.append(r.url) if not r.url.startswith("file:") else None,
    )
    pg.goto((ROOT / "index.html").as_uri())
    pg.evaluate("document.fonts.ready")

    def tap(op, val=None):
        pg.tap(f'[data-op="{op}"]' + (f'[data-val="{val}"]' if val is not None else ""))

    def ok(check):
        assert pg.evaluate(check), check

    def accept():
        pg.tap("dialog .primary")

    def snap(name):
        if previews:
            pg.wait_for_timeout(160)
            pg.screenshot(path=str(ROOT / "assets/previews" / (name + ".png")))

    # Two simultaneous contacts, one undo gesture, no changes to other channels.
    cdp = ctx.new_cdp_session(pg)
    rects = [pg.locator(f"#f{i}").bounding_box() for i in range(2)]
    for event, ratios in [
        ("touchStart", [0.45, 0.6]),
        ("touchMove", [0.78, 0.15]),
        ("touchEnd", []),
    ]:
        cdp.send(
            "Input.dispatchTouchEvent",
            {
                "type": event,
                "touchPoints": [
                    {
                        "x": r["x"] + r["width"] / 2,
                        "y": r["y"] + r["height"] * frac,
                        "id": i + 1,
                    }
                    for i, (r, frac) in enumerate(zip(rects, ratios))
                ],
            },
        )
    ok("ins()[0].fader < -30 && ins()[1].fader > 0 && ins()[2].fader===-4")
    tap("undo")
    ok("ins()[0].fader===-2.5 && ins()[1].fader===-6")
    tap("master", "EQ")
    ok(
        "editingMaster() && !document.querySelector('[data-op=phantom]') && !document.querySelector('[data-val=Input]')"
    )
    pg.press("[data-param=gain]", "ArrowUp")
    ok("box().main.bands[0].gain===.1 && ins()[0].bands[0].gain===-3")
    tap("tab", "Dynamics")
    tap("toggle")
    ok("box().main.comp && ins()[0].comp")
    pg.press("[data-param=threshold]", "ArrowDown")
    ok("box().main.threshold===-19 && ins()[0].threshold===-18")
    snap("main-dynamics")
    tap("mute", -1)
    ok("box().main.outMute && !outs()[0].outMute")
    tap("hide")
    tap("mini", 0)
    pg.wait_for_function(
        "document.getElementById('rtaLine').getAttribute('d')?.length>100"
    )
    tap("freezeSpectrum")
    line = pg.locator("#rtaLine").get_attribute("d")
    pg.wait_for_timeout(150)
    assert line == pg.locator("#rtaLine").get_attribute("d")
    tap("spectrumTap")
    assert line != pg.locator("#rtaLine").get_attribute("d")
    tap("spectrumTap")
    pg.select_option("#spectrumSource", "off")
    ok("!$('rta') && $('graph').querySelectorAll('[data-node]').length===4")
    # Validate logarithmic grouping of known FFT bins at three sample rates.
    ok("""[48000,96000,192000].every(rate=>{
      const x=new Float32Array(4096).fill(-Infinity);
      if(readBins(x,rate,8192).peak!==0)return false;
      x[171]=-12; x[102]=-31;
      const r=readBins(x,rate,8192);
      return r.peak===171*rate/8192 && Math.max(...r.levels.map(row=>row[1]))===-12;
    })""")
    # Use a Web Audio test oscillator instead of asking for real hardware.
    pg.evaluate("""()=>{
        window.testSource=new AudioContext();
        window.testTone=testSource.createOscillator();testTone.frequency.value=1000;
        window.testSink=testSource.createMediaStreamDestination();
        testTone.connect(testSink);testTone.start();testSource.resume();
        Object.defineProperty(navigator,'mediaDevices',{configurable:true,value:{
        getUserMedia:async()=>testSink.stream}});
    }""")
    pg.select_option("#spectrumSource", "mic")
    pg.wait_for_function(
        "spectrum.mode==='mic' && Math.abs(spectrum.frame.peak-1000)<8"
    )
    tap("next")
    ok(
        "testSink.stream.getTracks()[0].readyState==='ended' && !spectrum.stream && spectrum.mode==='demo'"
    )
    pg.evaluate("testSource.close()")
    pg.evaluate(
        "()=>{navigator.mediaDevices.getUserMedia=async()=>{throw Error('Denied')}}"
    )
    pg.select_option("#spectrumSource", "mic")
    pg.wait_for_function("spectrum.mode==='demo' && !spectrum.audio")
    tap("hide")
    tap("goto", "System")
    pg.select_option("#units", "6")
    accept()
    pg.select_option("#pc", "1")
    accept()
    pg.select_option("#focusUnit", "2")
    tap("goto", "Routing")
    pg.select_option("#sourceUnit", "0")
    tap("monitor", 7)
    tap("sendEnable", 0)
    tap("pre", 0)
    ok("ui.unit===2 && ui.source===0 && state.pc===1 && remote() && !activeUSB()")
    ok(
        "mixChannel(0).sends[7].raw && !mixChannel(0).sends[7].pre && mixChannel(0).sends[7].level===-15"
    )
    assert pg.is_disabled('[data-op=auxTap][data-val="0"]')
    pg.select_option("#sourceUnit", "3")
    ok("mixChannel(0).sends[7].level===-80 && ui.bus===7")
    pg.select_option("#sourceUnit", "0")
    ok("mixChannel(0).sends[7].level===-15")
    tap("goto", "Mixer")
    pg.press("#f0", "0")
    ok(
        "mixChannel(0).toMain && mixChannel(0).fader===0 && state.units[0].channels[0].fader===-2.5"
    )
    tap("goto", "Routing")
    tap("panic")
    snap("linked-aux")
    pg.select_option("#targetUnit", "5")
    pg.select_option("#sourceUnit", "0")
    ok("mixChannel(0).sends[7].level===-80 && !mixChannel(0).toMain")
    pg.select_option("#targetUnit", "2")
    pg.select_option("#sourceUnit", "0")
    tap("monitor", 7)
    tap("routeView", "Returns")
    tap("addReturn")
    ok("![...$('returnFrom').options].some(o=>o.value.startsWith('USB'))")
    ok("$('returnFrom').options.length===36")
    pg.keyboard.press("Escape")
    tap("goto", "Scenes")
    tap("save")
    pg.fill("#sceneName", "Chain A")
    accept()
    tap("goto", "Patch")
    pg.select_option("#targetUnit", "0")
    tap("role", "output")
    accept()
    ok(
        "!state.units[2].links[0][0].toMain && state.units[2].links[0][0].sends[7].level===-80"
    )
    tap("goto", "Scenes")
    pg.locator("[data-op=recall]").last.tap()
    accept()
    ok(
        "state.units[2].links[0][0].sends[7].level===-15 && state.mute && state.units[0].main.threshold===-19"
    )
    tap("goto", "System")
    pg.select_option("#units", "2")
    accept()
    ok(
        "state.units.length===2&&state.units.every(u=>Object.keys(u.links).every(j=>+j<2))"
    )
    tap("network")
    accept()
    ok("!state.usb && !activeUSB()")
    # Every possible PC, destination and input bank for lines of one to six.
    count = pg.evaluate("""()=>{
    let cases=0;
    for(let n=1;n<=6;n++){
      state=demo();state.count=n;state.units=Array.from({length:n},unit);
      for(let pc=0;pc<n;pc++)for(let dest=0;dest<n;dest++)for(let src=0;src<n;src++){
        state.pc=pc;ui.unit=dest;ui.source=src;prepareLinks();
        if(activeUSB()!==(pc===dest))throw Error("USB owner");
        const c=mixChannel(0);
        if((c===state.units[src].channels[0])!==(src===dest))throw Error("Aliased source");
        if(src!==dest&&(!c.raw||c.link!==src))throw Error("Unqualified remote tap");
        cases++;
      }
    }
    return cases
    }""")
    assert count == 441
    ok("""(()=>{
      for(let j=0;j<6;j++){ui.source=j;prepareLinks();bankInputs().forEach(c=>{c.toMain=true;c.sends.forEach(s=>s.level=-80)})}
      if(routeCount()!==84)return false;
      ins().slice(0,3).forEach(c=>c.sends[6].level=-9);
      if(routeCount()!==86)return false;
      ins()[3].sends[6].level=-9;
      return routeCount()===87
    })()""")
    # Check real geometry, including ancestors that clip children without a scrollbar.
    sizes = [
        (1911, 851),
        (1530, 681),
        (1275, 567),
        (1024, 768),
        (960, 600),
        (1138, 640),
        (900, 591),
        (844, 390),
        (736, 414),
        (667, 375),
        (640, 360),
        (568, 320),
        (780, 320),
        (1180, 820),
        (1280, 720),
        (1280, 550),
        (800, 600),
        (1366, 768),
        (1280, 640),
        (1080, 810),
        (1100, 731),
        (853, 480),
    ]
    pg.evaluate(
        """()=>{ui.unit=4;ui.source=3;state.mute=true;state.units[3].channels.forEach(c=>{c.role="input";c.name="Long testing 11111"});render();mixChannel(0).solo=true;box().channels[6].auxName="Long moniker xxxxx"}"""
    )
    for w, h in sizes:
        pg.set_viewport_size({"width": w, "height": h})
        for cmd in [
            "ui.source=3;go('Mixer')",
            "openMaster('EQ')",
            "ui.dyn='Auto level';openMaster('Dynamics')",
            "ui.source=3;go('Routing')",
            "go('Patch')",
            "openChannel(0,'Input')",
            "openChannel(0,'EQ')",
            "openChannel(0,'Dynamics')",
            "openChannel(0,'Sends')",
            "go('System')",
            "go('Scenes')",
        ]:
            pg.evaluate("()=>{" + cmd + "}")
            failed = pg.evaluate(
                """()=>[...document.querySelectorAll('#top,#workspace,.strips,.strip,.detail,.parameters,.plot-pane,.editor-top,.console,.desk-head,.monitorHead,.eq-title,.editor-top .tabs,.editor-actions,.patchEdit,.band-head')].filter(e=>e.scrollHeight>e.clientHeight+1||e.scrollWidth>e.clientWidth+1).map(e=>[e.className||e.id,e.scrollHeight-e.clientHeight,e.scrollWidth-e.clientWidth])"""
            )
            assert not failed, (w, h, cmd, failed[:4])
            ok(
                """[...document.querySelectorAll('.strip button,.strip [data-fader],.editor-top button,.parameters button')].filter(e=>e.getClientRects().length).every(e=>{const r=e.getBoundingClientRect();return r.bottom<=innerHeight && r.top>=0 && r.left>=0 && r.right<=innerWidth})"""
            )
    assert not errors, errors
    ctx.close()
    print(
        f"PASS two fingers, Main isolation, spectrum, 1 kHz, mic release/denial, remote patch, recall, {count} chain cases, budget and {len(sizes)} landscape sizes"
    )


if __name__ == "__main__":
    with sync_playwright() as p:
        chromium = p.chromium.launch()
        try:
            run(chromium, "--previews" in sys.argv)
        finally:
            chromium.close()
