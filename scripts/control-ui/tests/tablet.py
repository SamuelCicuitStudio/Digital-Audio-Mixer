# SPDX-License-Identifier: MIT
"""Touch discovery and mixer walkthrough on the bundled UI with an offline app bridge."""
from pathlib import Path
import sys
from playwright.sync_api import sync_playwright

ROOT = (Path(__file__).resolve().parents[3] / "control-ui")


def run(browser):
    ctx = browser.new_context(offline=True, has_touch=True, viewport={"width": 1180, "height": 820})
    page = ctx.new_page()
    page.set_default_timeout(5000)

    errors = []
    page.on("pageerror", lambda error: errors.append(str(error)))
    page.on("request", lambda req: errors.append(req.url) if not req.url.startswith("file:") else None)
    page.goto((ROOT / "index.html").as_uri()+"?demo=tablet")
    page.evaluate("document.fonts.ready")
    page.wait_for_selector("[data-op=connectMixer]")
    def tap(name, value=None):
        value = "" if value is None else f'[data-val="{value}"]'
        page.locator(f'[data-op="{name}"]{value}').first.tap()
    def capture(name):
        page.wait_for_timeout(240)
        assert page.evaluate("document.documentElement.scrollWidth<=innerWidth && workspace.scrollWidth<=workspace.clientWidth+1")
        if "--preview" in sys.argv:
            page.screenshot(path=str(ROOT / "assets/previews" / ("tablet-" + name + ".png")))
    assert page.locator('[data-op="boardProfile"]').count()==2
    assert page.evaluate("fleet.boards.length===0 && fleet.candidates[0].paths.length===2")
    capture("find")
    # Inject a wrong response into the test only. No invalid test behavior in the app.
    page.evaluate("""() => {
      const original=window.BettyApp.request;
      window.BettyApp.request=async (method,body) =>
        method==="connect" && body.id==="BTY-0216" ?
          {version:1,boards:[{id:"other",name:"Other",model:"BTY-12",firmware:"0"}]} :
          original(method,body);
    }""")
    tap("boardProfile","BTY-0216")
    tap("connectMixer")
    page.wait_for_function("!fleet.busy && fleet.note.includes('Could not verify')")
    assert page.evaluate("fleet.boards.length===0 && !fleet.group")
    tap("boardProfile","BTY-0073")
    tap("connectMixer")
    page.wait_for_function("fleet.source==='app' && !fleet.busy")
    assert page.evaluate("fleet.boards[0].id==='BTY-0073' && !streamBoards().length")
    tap("scanBoards")
    page.wait_for_function("!fleet.busy && fleet.source==='app' && fleet.note.includes('Stage left')")
    assert page.evaluate("fleet.boards.length===1 && fleet.boards[0].id==='BTY-0073'")
    tap("goto","Mixer")
    capture("mix")
    page.select_option("#bus", "8")
    tap("auxRename")
    page.fill("#newAuxName", "Drum mix")
    page.locator("dialog .primary").tap()
    assert page.evaluate("dest().auxName==='Drum mix'")
    capture("monitor")
    for w,h in ((1024,768),(820,1180),(1280,800)):
        page.set_viewport_size({"width":w,"height":h})
        assert page.evaluate("document.documentElement.scrollWidth<=innerWidth")
    if "--preview" in sys.argv:
        # Render the two live screenshots in the handbook's tablet presentation.
        root=ROOT / "assets/previews"
        gallery=ctx.new_page()
        gallery.set_viewport_size({"width":1590,"height":590})
        gallery.goto((ROOT / "index.html").as_uri())
        gallery.set_content(f"""<!doctype html><style>
          body{{display:flex;margin:0;background:#edf3f5;gap:36px;padding:25px 21px}}
          figure{{width:756px;height:540px;box-sizing:border-box;margin:0;
             display:grid;place-items:center;border-radius:34px;background:#101317;
             border:3px solid #576472;box-shadow:0 9px 15px #0c253626;position:relative}}
          figure:before{{content:'';position:absolute;top:6px;width:7px;height:7px;
             background:#273950;border:1px solid #020609;border-radius:50%}}
          img{{display:block;width:714px;height:496px;border-radius:15px}}
          </style><figure><img src="{(root/'tablet-find.png').as_uri()}"></figure>
          <figure><img src="{(root/'tablet-monitor.png').as_uri()}"></figure>""")
        gallery.evaluate("Promise.all(Array.from(document.images,i=>i.decode()))")
        gallery.screenshot(path=str(root/"tablet-guide.png"))
        gallery.close()
    assert not errors, errors
    ctx.close()

if __name__=="__main__":
    with sync_playwright() as p:
        browser=p.chromium.launch()
        run(browser)
        browser.close()
    print("PASS tablet discovery, duplicate paths, mismatched identity, touch mixing and monitor view")

