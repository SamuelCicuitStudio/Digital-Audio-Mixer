# SPDX-License-Identifier: MIT
"""Exercise additive DAW returns with touch, keyboard, recall and linked boxes."""

import sys
from pathlib import Path

from playwright.sync_api import sync_playwright

ROOT = (Path(__file__).resolve().parents[3] / "control-ui")


def run(browser):
    page = browser.new_page(
        offline=True, has_touch=True, viewport={"width": 844, "height": 390}
    )
    errors = []
    page.on("pageerror", lambda error: errors.append(str(error)))
    page.set_default_timeout(10000)
    page.goto((ROOT / "index.html").as_uri())
    page.evaluate("document.fonts.ready")

    def tap(op, value=None):
        sel = f'[data-op="{op}"]'
        if value is not None:
            sel += f'[data-val="{value}"]'
        page.tap(sel)

    def accept():
        page.tap("dialog .primary")

    def shot(name):
        if "--previews" in sys.argv:
            page.wait_for_timeout(200)
            page.screenshot(path=str(ROOT / "assets/previews" / (name + ".png")))

    def ok(expr):
        assert page.evaluate(expr), expr

    tap("goto", "Routing")
    tap("auxRename")
    page.fill("#newAuxName", "Singer")
    accept()
    before = page.evaluate("JSON.stringify([state.units,state.main])")
    tap("routeView", "Returns")
    page.select_option("#dawSignal", "USB:0:2")
    ok(
        "!state.returns.length && document.querySelector('.signalPreview output').textContent.includes('Unassigned')"
    )
    tap("routeView", "Sends")
    tap("auxReturn")
    assert page.input_value("#returnFrom") == "USB:0:2"
    assert page.is_disabled("#returnTo")
    assert page.input_value("#returnTo") == "8"
    page.select_option("#returnFrom", "USB:0:2")
    page.fill("#returnName", "Backing")
    accept()
    ok(
        "state.returns.length===1 && state.returns[0].to===8 && state.returns[0].level===-80"
    )
    ok(
        "document.querySelector('.dawLane').getBoundingClientRect().right<=document.querySelector('.master').getBoundingClientRect().left+1"
    )
    ok(
        "document.querySelector('.dawLane [data-present=true]') && state.returns[0].level===-80"
    )
    tap("returnToggle", 0)
    page.press("#f-2", "ArrowUp")
    ok(
        "state.returns[0].level===-19.5 && document.querySelector('.dawBadge').dataset.on==='true'"
    )
    tap("level", -2)
    page.fill("#level", "-12")
    accept()
    ok("state.returns[0].level===-12")
    shot("daw-aux")
    tap("routeView", "Returns")
    tap("copyReturn", 0)
    assert page.input_value("#returnTo") == "9"
    page.fill("#value", "-24")
    accept()
    ok(
        "state.returns.length===2 && state.returns[1].level===-24 && state.returns[1].name==='Backing'"
    )
    ok(
        "document.querySelector('.signalPreview output').textContent.includes('2 sends on')"
    )
    shot("daw-returns")
    page.select_option("#dawSignal", "")
    ok(
        "state.returns[0].level===-12 && state.returns[1].level===-24 && document.querySelector('.signalPreview output').textContent==='No signal'"
    )
    page.select_option("#dawSignal", "USB:0:2")
    # Neither a duplicate nor a competing source may replace the singer's send.
    tap("addReturn")
    page.select_option("#returnTo", "8")
    for source, message in (("USB:0:2", "Already"), ("NETWORK:0:2", "already uses")):
        page.select_option("#returnFrom", source)
        accept()
        assert message in page.inner_text("#issue")
    page.keyboard.press("Escape")
    tap("showReturn", 1)
    ok(
        "ui.bus===9 && !document.querySelector('#f-2') && !!document.querySelector('#f-3')"
    )
    tap("returnToggle", 1)
    ok("state.returns[1].level===-80 && state.returns[0].level===-12")
    assert page.evaluate("JSON.stringify([state.units,state.main])") == before
    # Master scene decoder and muted recall, including remembered OFF gain.
    ok("""() => {
      const group={members:["a"],master:"a",scenes:true};
      fleet.boards=[{id:"a",rates:[96],network:true,usb:true,eqBands:8}];
      const s=sceneCopy(state);s.roster=group;
      const restored=readScene(s,group);
      if(restored.returns[1].previous!==-24 || restored.returns[0].name!=="Backing")return false;
      for(const patch of [{to:8},{to:1},{slot:12},{unit:2},{level:100},{to:8,from:"NETWORK"}]){
        const bad=clone(s);
        Object.assign(bad.returns[1],patch);
        try{readScene(bad,group);return false;}catch{}
      }
      restoreScene(restored);return state.mute;
    }""")
    tap("monitor", 9)
    tap("returnToggle", 1)
    ok("state.returns[1].level===-24")
    for w, h in ((667, 320), (844, 390), (1024, 600), (1440, 850)):
        page.set_viewport_size({"width": w, "height": h})
        page.evaluate("jumpInput(-3)")
        page.wait_for_timeout(170)
        ok("""[...document.querySelectorAll('.dawLane button,.dawLane .fader,.monitorLane.master button')].every(e=>{
          const r=e.getBoundingClientRect();
          return r.height>0 && r.left>=0 && r.right<=innerWidth && r.top>=0 && r.bottom<=innerHeight;
        })""")
    page.evaluate(
        """() => {state=demo();state.count=2;state.units.push(unit(1));prepareLinks();chooseMonitor(20)}"""
    )
    tap("auxReturn")
    for source, message in (("USB:0:0", "local"), ("NETWORK:0:0", "output slot")):
        page.select_option("#returnFrom", source)
        accept()
        assert message in page.inner_text("#issue")
    page.select_option("#returnFrom", "NETWORK:0:8")
    accept()
    ok(
        "state.returns[0].to===20 && state.returns[0].slot===8 && state.returns[0].level===-80"
    )
    tap("routeView", "Returns")
    tap("removeReturn", 0)
    ok("!state.returns.length && mixChannel(20).role==='output'")
    assert not errors, errors
    page.close()
    print(
        "PASS additive DAW sends, OFF, isolated faders, recall, conflicts, remote ownership, four landscape sizes"
    )


if __name__ == "__main__":
    with sync_playwright() as p:
        browser = p.chromium.launch()
        try:
            run(browser)
        finally:
            browser.close()
