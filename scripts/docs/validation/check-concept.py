# SPDX-License-Identifier: MIT
"""Check offline planning tools and optionally refresh BETTY's printable sheets and CAD previews."""

import argparse
import csv
import tempfile
import sys
from pathlib import Path
from xml.etree import ElementTree

import fitz
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[3]
ARCH = ROOT / "docs" / "architecture"
VIEWS = ARCH / "visuals"
MECH = ROOT / "mechanical"


def drawings():
    with (VIEWS / "panel-centres.csv").open(encoding="utf8") as src:
        rows = list(csv.DictReader(src))
    front = [r["feature"] for r in rows if r["face"] == "front"]
    assert len(front) == 21 and sum(n.startswith("I/O ") for n in front) == 12
    assert set(front) - {n for n in front if n.startswith("I/O ")} == {
        "MAIN L",
        "MAIN R",
        "WI-FI", "STATUS",
        "NETWORK",
        "USB-C", "COMPUTER",
        "MAIN PHONES",
        "PHONES LEVEL",
    }
    assert [r["feature"] for r in rows if r["face"] == "rear"] == [
        "WIFI SETUP", "LINK A",
        "LINK B",
        "IEC IN",
    ]
    for f in VIEWS.glob("*.svg"):
        tree = ElementTree.parse(f)
        ids = [e.get("id") for e in tree.iter() if e.get("id")]
        assert len(set(ids)) == len(ids), f
        for use in tree.iterfind(".//{*}use"):
            ref = use.get("{http://www.w3.org/1999/xlink}href") or use.get("href")
            assert ref and ref.startswith("#") and ref[1:] in ids, (f, ref)


def print_sheets(page, write):
    pdf = VIEWS / "mockup-a4.pdf"
    if write:
        with tempfile.TemporaryDirectory() as tmp:
            html = Path(tmp) / "print.html"
            html.write_text(
                "<style>@page{size:A4 landscape;margin:0}*{padding:0;margin:0}"
                "img{width:297mm;height:210mm;display:block;break-after:page}"
                "img:last-child{break-after:auto}</style>"
                + "".join(
                    f'<img src="{VIEWS.as_uri()}/print-{sheet}.svg">'
                    for sheet in ("panels", "sides", "plan", "reference")
                ),
                encoding="utf8",
            )
            page.goto(html.as_uri())
            assert page.evaluate(
                "Array.from(document.images).every(i=>i.complete && i.naturalWidth)"
            )
            data = page.pdf(print_background=True, prefer_css_page_size=True)
    else:
        data = pdf.read_bytes()
    with fitz.open(stream=data, filetype="pdf") as doc:
        assert len(doc) == 4
        for sheet in doc:
            assert any(
                abs(d["rect"].width * 25.4 / 72 - 50) < 0.1
                for d in sheet.get_drawings()
            )
    if write:
        pdf.write_bytes(data)


def planner(page):
    page.goto((ARCH / "bandwidth.html").as_uri())
    assert page.locator("#up").inner_text() == "110.59 Mbit/s"
    page.locator("#extra").check()
    assert page.locator("#down").inner_text() == "147.46 Mbit/s"
    page.locator("#master").select_option("3")
    page.locator("#patches select").nth(2).select_option("9")
    assert page.locator("#local").inner_text().startswith("9 capture + 3")
    assert page.locator("#hops").inner_text().endswith("3 hops")
    page.locator("#profile").select_option("fixed")
    page.locator("#rate").select_option("192")
    assert "147.456 Mbit/s" in page.locator("#local").inner_text()
    assert "1152 bytes" in page.locator("#bytes").inner_text()
    # Evaluate in-page to avoid thousands of browser round trips.
    checked = page.evaluate("""() => {
      let tests = 0;
      for (let n = 1; n <= 6; n++) {
        by('units').value = n; units();
        for (let m = 1; m <= n; m++) {
          by('master').value = m; patch();
          for (const rate of [48,96,192]) for (let inputs=0; inputs<=12; inputs++)
            for (const returns of [true,false]) {
              ins.fill(inputs); by('rate').value=rate; by('extra').checked=returns; compute();
              const mbps = count => (count * n * rate * 32 / 1000).toFixed(2) + ' Mbit/s';
              if (by('up').textContent !== mbps(inputs) ||
                  by('down').textContent !== mbps(12-inputs+2*returns))
                throw Error([n,m,rate,inputs,returns].join('/'));
              tests++;
            }
        }
      }
      return tests;
    }""")
    assert checked == 1638
    page.locator("#reset").click()
    assert page.locator("#rec").inner_text() == "36 channels"
    page.set_viewport_size({"width": 375, "height": 770})
    assert page.evaluate("document.documentElement.scrollWidth<=375")
    page.goto((ARCH / "patch-planner.html").as_uri())
    page.locator('[data-map="IIIIIIIIIIII"]').click()
    assert "12 inputs" in page.locator("#counts").inner_text()
    assert "Main L/R" in page.locator("#counts").inner_text()
    assert page.evaluate("document.documentElement.scrollWidth<=375")


def power_modes(page):
    page.goto((ARCH / "power-modes.html").as_uri())
    # Compare the UI against the complete saved envelope independently of
    # the user-entered manual override. Changing the voltage clears consent.
    with (ROOT/"hardware"/"power/usb-budget.csv").open(encoding="ascii") as stream:
        loads = list(csv.DictReader(stream))
    assert len(loads)==91
    assert page.evaluate("""rows => {
        let cases=0;
        for(const row of rows) {
            el('p48count').value=row.p48;
            el('auxcount').value=row.powered_aux;
            el('pd').value="45";
            el('limited').value="yes";
            refresh();
            const watts=Number(el('micbudget').textContent.split('needs ')[1].split(' ')[0]);
            if (Math.abs(watts-Number(row.port_plus_20pct_W))>.0056 ||
                (el('state').textContent==="Limited local candidate")!==!!Number(row.limited_eligible_counts_only))
                throw Error(JSON.stringify(row));
        }
        for (const role of ['solo','master','member'])
        for (const port of ['pc','charger'])
        for (const pd of [-45,0,15,27,45,60])
        for (const confirmed of [false,true])
        for (let powered=0;powered<=12;powered++)
        for (const load of [10,40.5,40.51,54,54.1]) {
            const [s]=evaluate({role,port,pd,load,confirmed,powered,ac:false});
            if ((s==="USB power candidate")!==(role==="solo" && pd===60 && load<=54) ||
              (s==="Limited local candidate")!==(role==="solo" && pd===45 && load<=40.5 && confirmed && powered<=4))
                throw Error(JSON.stringify({role,port,pd,load,confirmed,powered,s}));
            cases++;
        }
        el('pd').value='0';
        el('p48count').value=el('auxcount').value='0';
        refresh();
        return cases;
    }""", loads)==4680
    # Exercise the admission boundaries independently of the visible examples.
    # This checks the proposed policy only. No hardware rating is implied.
    assert page.evaluate("""() => {
        let cases=0;
        for (const role of ['solo','master','member'])
        for (const ac of [true,false])
        for (const port of ['pc','charger','none'])
        for (const host of ['none','charge','drive','midi','device'])
        for (const pd of [0,15,27,45,60])
        for (const [temp,limit] of [[25,65],[50,65],[55,56.875],[60,48.75],[65,40.625],[70,32.5],[71,0],[NaN,0]])
        for (const load of [1,30.75,30.76,35,47,47.01,54,54.01,65,300]) {
            const [s,,a]=evaluate({role,ac,port,host,pd,load,temp});
            const input=role==='solo'&&!ac&&['pc','charger'].includes(port)&&pd===60&&load<=54;
            const output=ac&&load<=limit-18&&host!=='none';
            const charge=host==='charge'||role==='member';
            if ((s==='USB power candidate')!==input ||
                (s==='5 V charging candidate')!==(output&&charge) ||
                (s==='Host candidate')!==(output&&!charge) ||
                (!ac&&role!=='solo'&&!s.includes('AC required')) ||
                ((s==='AC budget unavailable')!==(ac&&load>limit)) ||
                (a.includes('FX3 DAW audio')!==(port==='pc'&&role!=='member'&&(input||(ac&&load<=limit)))) ||
                (ac&&load<=limit&&role==='member'&&port==='pc'&&!a.includes('suppressed')))
                throw Error(JSON.stringify({role,ac,port,host,pd,load,temp,s,a}));
            cases++;
        }
        return cases;
    }""")==36000
    assert "Use the internal supply" in page.inner_text("#state")
    page.select_option("#pd","45")
    assert "Use the internal supply" in page.inner_text("#state")
    page.select_option("#limited","yes")
    page.fill("#auxcount","2")
    page.fill("#p48count","2")
    assert "Limited local candidate" in page.inner_text("#state")
    page.fill("#p48count","3")
    assert "Use the internal supply" in page.inner_text("#state")
    page.fill("#auxcount","0")
    page.fill("#p48count","4")
    assert "43.53 W" in page.inner_text("#micbudget")
    page.select_option("#pd","-45")
    assert "Use the internal supply" in page.inner_text("#state")
    assert page.input_value("#limited")=="no"
    page.select_option("#pd","60")
    assert "USB power candidate" in page.inner_text("#state")
    page.fill("#p48count","12")
    assert "0 AUX outputs" in page.inner_text("#micbudget")
    assert "USB power candidate" in page.inner_text("#state")
    assert "50.19 W" in page.inner_text("#micbudget")
    page.fill("#load","55")
    assert "Use the internal supply" in page.inner_text("#state")
    page.fill("#p48count","13")
    assert "whole number" in page.inner_text("#micbudget")
    page.fill("#p48count","0")
    page.fill("#load","48")
    assert "USB power candidate" in page.inner_text("#state")
    page.fill("#load","55")
    assert "Use the internal supply" in page.inner_text("#state")
    page.fill("#load","35")
    page.select_option("#role","member")
    assert "AC required" in page.inner_text("#state")
    page.select_option("#ac","yes")
    assert "suppressed" in page.inner_text("#audio")
    page.select_option("#host","charge")
    assert "12.00 W margin" in page.inner_text("#budget")
    page.select_option("#temp","60")
    assert "Charging disabled" in page.inner_text("#state")
    for host in ("drive","midi","device"):
        page.select_option("#role","solo")
        page.select_option("#host",host)
        assert "Host power unavailable" in page.inner_text("#state")
        page.select_option("#temp","50")
        assert "Host candidate" in page.inner_text("#state")
        page.select_option("#temp","60")
    page.select_option("#host","charge")
    page.select_option("#temp","unknown")
    assert "AC budget unavailable" in page.inner_text("#state")
    page.select_option("#temp","50")
    page.fill("#load","47")
    assert "charging candidate" in page.inner_text("#state")
    assert "FX3 DAW audio" in page.inner_text("#audio")
    page.fill("#load","47.01")
    assert "Charging disabled" in page.inner_text("#state")
    page.fill("#load","27")
    page.select_option("#role","solo")
    assert "FX3 DAW audio" in page.inner_text("#audio")
    page.select_option("#ac","no")
    page.select_option("#pd","60")
    assert "USB power candidate" in page.inner_text("#state")
    assert "HOST requires AC" in page.inner_text("#why")
    page.select_option("#port","none")
    assert "No power source" in page.inner_text("#state")
    for inputs in (8,6,0):
        page.select_option("#patch", str(inputs))
        assert page.locator("#sockets button:disabled").count()==inputs
        assert page.locator("#sockets button:enabled").count()==12-inputs
    for i in range(12):
        page.locator("#sockets button").nth(i).click()
        page.select_option("#use","phones")
        assert page.inner_text("#silence")=="Unmute"
        page.fill("#trim",str(-60+i))
        page.click("#silence")
    assert "750.0 mW" in page.inner_text("#auxPower")
    for i in range(12):
        page.locator("#sockets button").nth(i).click()
        assert page.input_value("#trim")==str(-60+i) and page.inner_text("#silence")=="Mute"
    page.select_option("#use","line")
    assert page.is_disabled("#trim") and page.inner_text("#silence")=="Unmute"
    page.select_option("#patch","8")
    assert "0 of 12" in page.inner_text("#auxPower")
    assert page.evaluate("document.documentElement.scrollWidth<=innerWidth")


def viewer(page, write):
    page.set_viewport_size({"width": 1370, "height": 870})
    page.goto((MECH / "board-fit.html").as_uri())
    page.wait_for_function("typeof hit!=='undefined'&&hit.some(Boolean)")
    assert page.evaluate("keys.length===7&&parts.filter(p=>p.type==='board').length===7")
    assert page.evaluate("""skins.length===2 && parts.filter(p=>p.type==='cover').length===1
        && !parts.some(p=>p.k.startsWith('Betty_fill_')) && !('fill' in model.lid)
        && model.lid.depth>0""")
    with page.expect_download() as download:
        page.locator("#printLabels").click()
    assert download.value.path().read_bytes() == (MECH / "labels/Betty-labels-A4.pdf").read_bytes()
    if write:
        # The handbook and README share one set of camera presets and crops.
        sys.path.insert(0, str(ROOT / "scripts/mechanical"))
        try:
            from check_board_view import capture_readme
        finally:
            sys.path.pop(0)
        capture_readme(page)
        page.set_viewport_size({"width": 1370, "height": 870})
        page.reload()
        page.wait_for_function("typeof hit!=='undefined'&&hit.some(Boolean)")
    for view in ("angle","front","rear","ac","bay","top","lid","inside","air","right"):
        page.locator(f"[data-mode={view}]").click()
        if view=="top":
            page.check("#cover")
            page.uncheck("#tags")
        page.wait_for_function("!queued")
        assert page.evaluate("hit.some(Boolean)&&parts.filter(p=>p.type==='board'&&shown(p)).length===7")
        if view=="bay":
            assert "RPS-65-24" in page.inner_text("#detail") and "CN2" in page.inner_text("#detail")
            assert page.evaluate("['IEC-IN','supply'].every(k=>parts.some(p=>p.k===k&&hit.includes(p.i)))")
        if view=="ac":
            assert "C14" in page.inner_text("#detail")
            assert page.evaluate("iec.X===48 && iec.Y===40 && parts.some(p=>p.k==='IEC-IN'&&hit.includes(p.i))")
        if write and view in {"ac","bay","top","lid"}:
            page.locator("#scene").screenshot(path=str(MECH / f"assets/{view}-view.png"))
        if view=="bay":
            page.locator("#options summary").click()
            page.uncheck("#spaces")
            page.locator("#options summary").click()
            page.evaluate("heading=2.95; tilt=1.18; draw()")
            page.wait_for_function("!queued")
            assert page.evaluate("['CN1','W09','supply'].every(k=>parts.some(p=>p.b==='BAY'&&p.k===k&&hit.includes(p.i)))")
            if write:
                page.locator("#scene").screenshot(path=str(MECH / "assets/supply-view.png"))
        if view in ("front","rear"):
            before = page.locator("#mesh").screenshot()
            page.uncheck("#decals")
            page.wait_for_function("!queued")
            assert before != page.locator("#mesh").screenshot()
            page.check("#decals")
            page.wait_for_function("!queued")
            assert before == page.locator("#mesh").screenshot()


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--write",
        action="store_true",
        help="Refresh four-page PDF and public preview PNGs",
    )
    args = parser.parse_args()
    drawings()
    with sync_playwright() as p:
        browser = p.chromium.launch(channel="msedge", headless=True)
        tab = browser.new_page()
        errors = []
        tab.on("pageerror", lambda e: errors.append(str(e)))
        print_sheets(tab, args.write)
        planner(tab)
        power_modes(tab)
        viewer(tab, args.write)
        assert not errors, errors
        browser.close()
    print(
        "Panel schedule, SVGs, four scale bars, 1,638 payload cases, 91 load splits and 40,680 power policy cases, planners and viewer checks passed."
    )
