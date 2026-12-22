# SPDX-License-Identifier: MIT
"""Run real browser downloads and imports with all network access blocked."""

import json
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

from playwright.sync_api import sync_playwright


sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
from scene_record import decode_record


def exercise(browser):
    page = browser.new_page(offline=True, viewport={"width": 1250, "height": 800})
    page.set_default_timeout(6000)
    errors = []
    page.on("pageerror", lambda e: errors.append(str(e)))
    page.goto(((Path(__file__).resolve().parents[3] / "control-ui") / "index.html").as_uri())
    page.evaluate("""() => {
        state.scene='Friday';
        state.units[0].channels[0].phantom=true;
        state.units[0].channels[0].solo=true;
        state.credential='excluded';
        go('Scenes');
    }""")
    with TemporaryDirectory() as directory:
        file = Path(directory) / 'Friday.betty'
        with page.expect_download() as download:
            page.click('[data-op="exportCurrent"]')
        download.value.save_as(file)
        doc = decode_record(file.read_bytes())
        assert doc['version'] == 1
        assert 'credential' not in doc['scene']
        assert all('phantom' not in c and 'solo' not in c for c in doc['scene']['units'][0]['channels'])
        page.evaluate("state.scene='Playing'")
        with page.expect_file_chooser() as chooser:
            page.click('[data-op="importScene"]')
        chooser.value.set_files(file)
        page.locator('#dialog .primary').click()
        assert page.evaluate("state.scene==='Playing' && !state.mute && Object.keys(library).length===1")
        page.click('.sceneList [data-op="recall"]:not([data-val="default"])')
        page.locator('#dialog .primary').click()
        assert page.evaluate("""state.scene==='Friday' && state.mute &&
            !state.units[0].channels.some(c=>c.solo||c.phantom)""")
    page.evaluate("""async () => {
        const good=await encodeSession(state);
        let rejected=false;
        try { await decodeSession(new TextEncoder().encode('{"version":1}')); }
        catch { rejected=true; }
        if(!rejected)throw Error("Accepted a text file");
        for (const edit of [o=>o.version++, o=>o.scene.count=30,
          o=>o.scene.rate=7, o=>o.scene.units[0].channels[0].fader=700,
          o=>o.scene.units[0].channels[0].sends=[],
          o=>o.scene.units[0].channels[0].bands[0].q=-1,
          o=>o.scene.roster={master:'x',members:['y']}]) {
            const doc=await BettyCompact.decode(good); edit(doc);
            try { await decodeSession(await BettyCompact.encode(doc)); } catch { continue; }
            throw Error('Accepted invalid session');
        }
        const rack=demo();
        rack.count=6;
        rack.units=Array.from({length:6},(_,i)=>unit(i));
        rack.roster={master:'a',members:['a','b','c','d','e','f'],scenes:true};
        const previous=state;
        state=rack;prepareLinks();
        const result=await decodeSession(await encodeSession(state));
        state=previous;
        if(result.units[5].channels[0].sends.length!==72)throw Error('Incomplete rack');
        window.BettyFiles={open:async()=>good,save:async(name,text)=>{
          if(name!=='Friday.betty' || (await decodeSession(text)).count!==1)throw Error('bad file');
          window.exported=true;return true;
        }};
    }""")
    page.click('[data-op="exportCurrent"]')
    page.wait_for_function("window.exported")
    page.click('[data-op="importScene"]')
    page.locator('#dialog .primary').click()
    assert page.evaluate("Object.keys(library).length===2")
    for w, h in [(390, 844), (844, 390), (1280, 900)]:
        page.set_viewport_size({"width": w, "height": h})
        assert page.evaluate("document.documentElement.scrollWidth<=innerWidth+1")
    assert page.evaluate("writingLibrary")
    expected = page.evaluate("library")
    size = page.evaluate("""async () => {
      let size = 0;
      await libraryTransaction("readonly", store => {
        const read = store.getAll();
        read.onsuccess = () => {
          for (const record of read.result) {
            if (!(record instanceof Uint8Array)) throw Error("Expected bytes");
            size += record.length;
          }
        };
      });
      return size;
    }""")
    assert 0 < size < len(json.dumps(expected)) // 2
    page.reload()
    page.evaluate("libraryReady")
    assert page.evaluate("library") == expected
    assert page.evaluate("saveLibrary()")
    assert not errors, errors
    page.close()
    print("PASS browser and bridge sessions, 6-unit file, rejection and muted recall")


if __name__ == "__main__":
    with sync_playwright() as p:
        b = p.chromium.launch()
        try:
            exercise(b)
        finally:
            b.close()
