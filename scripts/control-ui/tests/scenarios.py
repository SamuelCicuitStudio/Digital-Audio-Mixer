# SPDX-License-Identifier: MIT
"""Landscape console checks. Browser mic input is synthetic throughout."""

import sys
from pathlib import Path

from playwright.sync_api import sync_playwright

ROOT = (Path(__file__).resolve().parents[3] / "control-ui")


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

    # Strip and button sizes must match the eight-input layout, including
    # when more than one physical device contributes channels.
    for w, h in (
        (1911, 868),
        (1528, 695),
        (1440, 900),
        (1024, 768),
        (844, 390),
        (568, 320),
        (390, 844),
    ):
        pg.set_viewport_size({"width": w, "height": h})
        for surface in ("Mixer", "Routing"):
            result = pg.evaluate(
                """surface=>{
              const rows=[];
              for(const n of [8,1,4,6,9,12,36,71]){
                state=demo();
                state.count=Math.ceil((n+(surface==="Routing"?1:0))/12);
                state.units=Array.from({length:state.count},(_,i)=>unit(i));
                sockets().forEach((c,i)=>c.role=i<n?"input":"output");
                go(surface);
                const row=document.querySelector(".strips");
                const rect=k=>row.querySelector(k).getBoundingClientRect();
                const keys=[".strip",".level",...(surface==="Mixer"?[".mute",".solo",".phantom"]:[".sendEnable",".sendTap button"])];
                if(surface==="Mixer"){
                   const ref=rect(".phantom");
                   const buttons=row.querySelectorAll(".processor-key");
                   if(buttons.length!==n*3) throw Error("Missing processors");
                   for(const key of buttons){
                     const r=key.getBoundingClientRect();
                     if(Math.abs(r.width-ref.width)>.1||r.height!==ref.height)throw Error("Unequal processor controls");
                   }
                }
                const master=document.querySelector(".master").getBoundingClientRect();
                const dimensions=keys.flatMap(k=>[rect(k).width,...(k===".strip"?[]:[rect(k).height])]);
                rows.push([master.x,master.width,...dimensions]);
                if(n>8 && row.scrollWidth<=row.clientWidth)throw Error("Missing overflow");
                if(n===8 && innerWidth>=1440 && row.scrollWidth>row.clientWidth)throw Error("Eight should fit");
              }
              return rows;
            }""",
                surface,
            )
            assert all(row == result[0] for row in result), (w, h, surface, result)
    pg.set_viewport_size({"width": 1528, "height": 695})
    pg.evaluate(
        "()=>{state=demo();sockets().forEach((c,i)=>c.role=i<8?'input':'output');ui.scroll=0; go('Mixer')}"
    )
    snap("eight-inputs")
    pg.set_viewport_size({"width": 844, "height": 390})
    pg.reload()
    pg.evaluate("document.fonts.ready")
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
    ok("state.main.bands[0].gain===.1 && ins()[0].bands[0].gain===-3")
    tap("tab", "Dynamics")
    tap("toggle")
    ok("state.main.comp && ins()[0].comp")
    pg.press("[data-param=threshold]", "ArrowDown")
    ok("state.main.threshold===-19 && ins()[0].threshold===-18")
    snap("main-dynamics")
    tap("mute", -1)
    ok("state.main.outMute && !outs()[0].outMute")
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
    pg.select_option("#mainUnit", "2")
    accept()
    tap("goto", "Mixer")
    ok("state.mainUnit===2 && state.pc===1 && activeUSB(1) && !activeUSB(2)")
    ok(
        "ins().length===48 && document.querySelectorAll('.strips .strip').length===48 && document.querySelectorAll('.master').length===1"
    )
    ok(
        "!$('sourceUnit') && !$('targetUnit') && document.querySelectorAll('.strips [data-op=phantom]').length===48"
    )
    assert pg.is_disabled('[data-op=phantom][data-val="1"]')
    fixed = pg.locator(".master").bounding_box()
    # A sideways swipe across the strip headings must not move any fader.
    before = pg.evaluate("JSON.stringify(ins().map(c=>c.fader))")
    y = pg.locator(".strips .cap").first.bounding_box()["y"] + 9
    for event, x in [
        ("touchStart", 620),
        ("touchMove", 575),
        ("touchMove", 430),
        ("touchMove", 280),
        ("touchMove", 145),
        ("touchEnd", 0),
    ]:
        cdp.send(
            "Input.dispatchTouchEvent",
            {"type": event, "touchPoints": [{"x": x, "y": y, "id": 5}] if x else []},
        )
        pg.wait_for_timeout(30)
    pg.wait_for_function("document.querySelector('.strips').scrollLeft>30")
    assert pg.evaluate("JSON.stringify(ins().map(c=>c.fader))") == before
    assert pg.locator(".master").bounding_box() == fixed
    pg.wait_for_timeout(400)
    pg.evaluate("document.querySelector('.strips').scrollLeft=0")
    tap("scrollRight")
    pg.wait_for_function("document.querySelector('.strips').scrollLeft>60")
    pg.select_option("#jumpInput", "60")
    ok("""document.querySelector('.strips .located').dataset.lane==='60'
        && document.querySelectorAll('.strips .strip').length===48
        && document.querySelector('#f60').getBoundingClientRect().right < document.querySelector('.master').getBoundingClientRect().left""")
    assert pg.evaluate("JSON.stringify(ins().map(c=>c.fader))") == before
    snap("linked-phone")
    snapshot = pg.evaluate("signature()")
    for slot in (60, -1):
        for title in ("Gate", "Limiter", "Compressor"):
            pg.tap(f'[data-op=dynMini][data-val="{slot}"][data-prop="{title}"]')
            ok(
                f"ui.dyn==='{title}' && ui.tab==='Dynamics' && selected()==="
                + ("state.main" if slot == -1 else "mixChannel(60)")
            )
            tap("hide")
    assert pg.evaluate("signature()") == snapshot
    tap("phantom", 60)
    ok(
        "$('dialog').innerText.includes('Betty 06') && $('dialog').innerText.includes('FLEX 01')"
    )
    accept()
    ok(
        "mixChannel(60).phantom && mixChannel(60).mute && !mixChannel(0).phantom && !mixChannel(0).mute"
    )
    assert pg.locator(".master").bounding_box() == fixed
    ok("ins().filter(c=>c.phantom).map(c=>c.id).join(',')==='60'")
    pg.press("#f60", "0")
    ok("mixChannel(60).fader===0 && mixChannel(0).fader===-2.5")
    tap("mini", 60)
    ok("selected().id===60 && selected().box===5")
    tap("rename")
    pg.fill("#channelLabel", "MC")
    accept()
    tap("previous")
    ok("selected().id===55")
    tap("next")
    tap("hide")
    ok("document.querySelector('.strips').scrollLeft>0 && mixChannel(60).name==='MC'")
    tap("master", "EQ")
    ok("selected()===state.main && selected().bands[0].gain===.1")
    tap("hide")
    tap("goto", "Routing")
    pg.select_option("#monitorUnit", "33")
    ok(
        "ui.bus===33 && dest().box===2 && document.querySelectorAll('.strips .strip').length===48"
    )
    assert "B6·01 · MC" in pg.locator('#jumpInput option[value="60"]').inner_text()
    pg.select_option("#jumpInput", "0")
    ok(
        "ui.bus===33 && state.mainUnit===2 && document.querySelector('.strips').scrollLeft<1"
    )
    tap("sendEnable", 0)
    tap("pre", 0)
    ok(
        "mixChannel(0).sends[33].raw && !mixChannel(0).sends[33].pre && mixChannel(0).sends[33].level===-15"
    )
    assert pg.is_disabled('[data-op=auxTap][data-val="0"]')
    assert pg.is_enabled('[data-op=auxTap][data-val="24"]')
    tap("sendEnable", 24)
    pg.select_option("#monitorUnit", "9")
    ok("mixChannel(0).sends[9].level===-80 && mixChannel(24).sends[9].level===-80")
    pg.select_option("#monitorUnit", "33")
    tap("panic")
    snap("linked-aux")
    tap("routeView", "Returns")
    tap("addReturn")
    pg.select_option("#returnFrom", "USB:0:0")
    accept()
    ok("$('dialog').open && $('issue').innerText.includes('local')")
    pg.select_option("#returnFrom", "NETWORK:0:1")
    accept()
    ok("$('dialog').open && $('issue').innerText.includes('output slot')")
    pg.select_option("#returnFrom", "NETWORK:0:8")
    accept()
    ok("state.returns.length===1")
    tap("goto", "Scenes")
    tap("save")
    pg.fill("#sceneName", "Chain A")
    accept()
    tap("goto", "Patch")
    pg.select_option("#targetUnit", "2")
    tap("socket", 9)
    tap("role", "input")
    accept()
    ok(
        "ins().length===49 && mixChannel(33).role==='input' && mixChannel(0).sends[33].level===-80"
    )
    tap("goto", "Scenes")
    pg.locator("[data-op=recall]").last.tap()
    accept()
    ok(
        "mixChannel(0).sends[33].level===-15 && state.mute && state.main.threshold===-19 && !mixChannel(60).phantom && state.mainUnit===2"
    )
    tap("goto", "System")
    pg.select_option("#units", "2")
    accept()
    ok(
        "state.units.length===2&&sockets().every(c=>c.sends.length===24) && state.mainUnit<2"
    )
    tap("network")
    accept()
    ok("!state.usb && !activeUSB()")
    # Every ordered source, physical Main output and PC assignment.
    count = pg.evaluate("""()=>{
    let cases=0;
    for(let n=1;n<=6;n++){
      state=demo();state.count=n;state.units=Array.from({length:n},(_,i)=>unit(i));prepareLinks();
      const master=state.main;
      for(let pc=0;pc<n;pc++)for(let out=0;out<n;out++)for(let src=0;src<n;src++){
        state.pc=pc;state.mainUnit=out;ui.bus=-1;
        const c=mixChannel(src*12);
        if(activeUSB(out)!==(pc===out)||dest()!==master||outputBox(-1)!==out)throw Error("ownership");
        if(c!==state.units[src].channels[0]||crosses(c,out*12+8)!==(src!==out))throw Error("slot");
        cases++;
      }
    }
    return cases
    }""")
    assert count == 441
    ok("""(()=>{
      for(const c of ins())c.sends.forEach(s=>s.level=-80);
      if(routeCount()!==108)return false;
      // Also keep the former six-input stress case at the admission boundary.
      for(const u of state.units)for(const c of u.channels)c.toMain=c.i<6;
      if(routeCount()!==84)return false;
      ins().slice(0,3).forEach(c=>c.sends[68].level=-9);
      if(routeCount()!==86)return false;
      ins()[3].sends[68].level=-9;
      return routeCount()===87
    })()""")
    pg.evaluate("()=>{for(const c of ins())c.toMain=true;state.mainUnit=0;state.pc=2;ui.scroll=0;go('Mixer')}")
    pg.set_viewport_size({"width": 1440, "height": 820})
    pg.wait_for_function(
        "document.getElementById('spanLabel').textContent.includes('48')"
    )
    snap("linked-mixer")
    pg.evaluate("()=>{sockets().forEach(c=>c.role='input');render()}")
    ok(
        "ins().length===72 && document.querySelectorAll('.strips .strip').length===72 && document.querySelectorAll('.master').length===1 && $('budget').dataset.over==='true'"
    )
    pg.press("#f71", "0")
    ok("mixChannel(71).fader===0 && mixChannel(11).fader!==0")
    pg.evaluate(
        "()=>{state.units=Array.from({length:6},(_,i)=>unit(i));prepareLinks();ui.scroll=0;go('Patch')}"
    )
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
        """()=>{ui.unit=4;state.mute=true;state.units[3].channels.forEach(c=>{c.role="input";c.name="Long testing 11111"});render();mixChannel(0).solo=true;box().channels[6].auxName="Long moniker xxxxx"}"""
    )
    for w, h in sizes:
        pg.set_viewport_size({"width": w, "height": h})
        for cmd in [
            "go('Mixer')",
            "openMaster('EQ')",
            "ui.dyn='Auto level';openMaster('Dynamics')",
            "go('Routing')",
            "go('Patch')",
            "openChannel(0,'Input')",
            "openChannel(0,'EQ')",
            "openChannel(0,'Dynamics')",
            "openChannel(0,'Sends')",
            "go('Boards')",
            "go('Player')",
            "go('System')",
            "go('Scenes')",
        ]:
            pg.evaluate("()=>{" + cmd + "}")
            if cmd in ("go('Mixer')", "go('Routing')"):
                ok("""(()=>{const row=document.querySelector('.strips');
                const gap=parseFloat(getComputedStyle(row).columnGap);
                const stride=row.firstElementChild.getBoundingClientRect().width+gap;
                const n=Math.round((row.clientWidth+gap)/stride);
                return n>=3 && Math.abs(n*stride-row.clientWidth-gap)<1})()""")
            failed = pg.evaluate(
                """()=>[...document.querySelectorAll('#top,#workspace,.strips,.strip,.detail,.parameters,.plot-pane,.editor-top,.console,.desk-head,.monitorHead,.eq-title,.editor-top .tabs,.editor-actions,.patchEdit,.band-head')].filter(e=>e.scrollHeight>e.clientHeight+1||(!e.classList.contains("strips")&&e.scrollWidth>e.clientWidth+1)).map(e=>[e.className||e.id,e.scrollHeight-e.clientHeight,e.scrollWidth-e.clientWidth])"""
            )
            assert not failed, (w, h, cmd, failed[:4])
            ok(
                """[...document.querySelectorAll('.strip button,.strip [data-fader],.editor-top button,.parameters button')].filter(e=>e.getClientRects().length).every(e=>{const r=e.getBoundingClientRect();return r.bottom<=innerHeight && r.top>=0 && (e.closest(".strips") || (r.left>=0 && r.right<=innerWidth))})"""
            )
    assert not errors, errors
    ctx.close()
    print(
        f"PASS swipe, two fingers, Main isolation, spectrum, 1 kHz, mic release/denial, remote patch, recall, {count} chain cases, budget and {len(sizes)} landscape sizes"
    )


if __name__ == "__main__":
    with sync_playwright() as p:
        chromium = p.chromium.launch()
        try:
            run(chromium, "--previews" in sys.argv)
        finally:
            chromium.close()
