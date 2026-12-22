# SPDX-License-Identifier: MIT
"""Exercise real browser audio with a synthetic file and a loopback gateway."""

import asyncio
import io
import json
import math
import struct
import sys
import wave
import zlib
from pathlib import Path
from tempfile import TemporaryDirectory

from aiohttp import ClientSession, web
from playwright.async_api import async_playwright

ROOT = (Path(__file__).resolve().parents[3] / "control-ui")
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
from receiver import create_app
from scene_record import MIME, decode_record


def metadata(data):
    assert data[0] == 1
    return json.loads(zlib.decompress(data[1:]))


def source():
    buf = io.BytesIO()
    with wave.open(buf, "wb") as wav:
        wav.setparams((2, 2, 48000, 0, "NONE", "NONE"))
        wav.writeframes(
            b"".join(
                struct.pack(
                    "<hh",
                    round(16384 * math.sin(x * math.pi / 24)),
                    round(8192 * math.sin(x * math.pi / 12)),
                )
                for x in range(48000)
            )
            * 12
        )
    return {
        "name": "Line check · stereo.wav",
        "mimeType": "audio/wav",
        "buffer": buf.getvalue(),
    }


async def exercise(browser, url, previews):
    page = await browser.new_page(viewport={"width": 844, "height": 390})
    page.set_default_timeout(10000)
    errors = []
    page.on("pageerror", lambda e: errors.append(e.stack))

    async def go(value):
        await page.locator(f'nav [data-val="{value}"]').click()

    async def click(op):
        await page.locator(f'[data-op="{op}"]').first.click()

    async def snap(name):
        if previews:
            await page.screenshot(path=ROOT / "assets/previews" / (name + ".png"))

    async def upload():
        await page.set_input_files("#trackFile", source())
        await page.wait_for_function("deck.audio.duration===12")

    async def stats():
        return await (await page.request.get(url + "test/stats")).json()

    async def grab(sel):
        loc = page.locator(sel).nth(4)
        rect = await loc.bounding_box()
        y = rect["y"] + rect["height"] / 2
        x = rect["x"] + rect["width"] / 2
        await page.mouse.move(x, y)
        await page.mouse.down()
        await page.mouse.move(x - 304, y + 2, steps=12)
        await page.mouse.up()
        await page.wait_for_function(
            "document.querySelector('.strips')?.scrollLeft>150 && !ui.inspect"
        )

    await page.goto((ROOT / "index.html").as_uri())
    await page.evaluate(
        "()=>{state.count=6;state.units=Array.from({length:6},(_,i)=>unit(i));render()}"
    )
    sig = await page.evaluate("signature()")
    await grab(".strips .cap")
    assert await page.evaluate("signature()") == sig
    await page.select_option("#jumpInput", "60")
    f = await page.locator("#f60").bounding_box()
    x = f["x"] + f["width"] / 2
    await page.mouse.move(x, f["y"] + 5)
    await page.mouse.down()
    await page.mouse.move(x, f["y"] + f["height"] - 2, steps=10)
    await page.mouse.up()
    assert await page.evaluate(
        "mixChannel(60).fader < -50 && mixChannel(0).fader===-2.5"
    )
    await go("Routing")
    await page.select_option("#jumpInput", "0")
    await grab(".strips .cap")
    await go("Boards")
    await click("scanBoards")
    assert await page.locator(".board-list button").count() == 6
    assert await page.evaluate("!streamBoards().length")
    await go("Player")
    await upload()
    await click("playTrack")
    await page.wait_for_function("deck.audio.currentTime>.1")
    await click("playTrack")
    assert await page.evaluate("deck.audio.paused && !deck.socket")
    await page.press("#seekTrack", "End")
    await click("loopTrack")
    await click("stopTrack")
    assert await page.evaluate("deck.audio.currentTime===0 && deck.audio.loop")
    await click("ejectTrack")
    assert await page.evaluate("!deck.url && !deck.audio.src")
    assert (await stats())["blocks"] == 0
    page.on("console", lambda msg: print(msg.text) if msg.type == "error" else None)
    await page.goto(url)
    await go("Boards")
    await click("scanBoards")
    await page.wait_for_function("fleet.boards.length===2 && !fleet.busy")
    assert await page.evaluate(
        "state.count===1 && ins().length===8 && outs().length===4"
    )
    await snap("boards")
    await page.click('[data-op=boardProfile][data-val="lab-b"]')
    assert await page.is_disabled("[data-op=chooseBoard]")
    await page.click('[data-op=boardProfile][data-val="lab-a"]')
    await click("chooseBoard")
    await upload()
    assert await page.locator("#playerTarget option").count() == 2
    await click("playTrack")
    assert not (await stats())["active"]
    await page.click("dialog .primary")
    try:
        await page.wait_for_function("deck.received>=6 && !deck.audio.paused")
    except Exception:
        print(
            await stats(),
            errors,
            await page.evaluate(
                "()=>[deck.message,deck.socket?.readyState,deck.audio.currentTime,deck.audio.paused,deck.sent,deck.received,deck.context?.state,!!deck.node]"
            ),
        )
        raise
    report = await stats()
    assert 1990 < report["left_peak"] < 2130 and 980 < report["right_peak"] < 1080, (
        report
    )
    assert report["output"] == "main"
    print("Loopback received", report)
    await page.wait_for_function(
        "document.getElementById('playMeterL').style.width && deck.received>54"
    )
    await snap("player")
    await click("panic")
    assert await page.evaluate("deck.gain.gain.value===0")
    await click("panic")
    await go("Mixer")
    await page.click("[data-op=master][data-val=EQ]")
    await page.select_option("#spectrumSource", "player")
    await page.wait_for_function("Math.abs(spectrum.frame?.peak-1000)<8")
    await click("hide")
    assert await page.evaluate("deck.context.state==='running' && deck.received>54")
    await go("Player")
    await page.evaluate("deck.socket.close()")
    await page.wait_for_function(
        "deck.audio.paused && !deck.socket && deck.message.includes('disconnected')"
    )
    assert await page.evaluate("deck.target==='lab-a'")
    assert await page.locator("#playerOutput option").count() == 11
    for output in ("left", "right", "lab-b.09"):
        await page.select_option("#playerOutput", output)
        await click("playTrack")
        await page.click("dialog .primary")
        await page.wait_for_function(
            "deck.socket && !deck.audio.paused && deck.received>=9"
        )
        report = await stats()
        print("Output", report)
        assert report["output"] == output
        left, right = report["left_peak"], report["right_peak"]
        if output == "left":
            assert left > 1900 and right == 0
        elif output == "right":
            assert right > 950 and left == 0
        else:
            assert left == right and left > 1000
        await click("stopTrack")
        await page.wait_for_function(
            "async()=>!(await(await fetch('/test/stats')).json()).active"
        )
    await go("Boards")
    await click("joinBoards")
    await page.click("dialog .primary")
    assert await page.evaluate(
        "boundGroup()&&state.mute&&ins().length===16&&outs().length===8"
    )
    await go("System")
    assert not await page.locator('[data-op=rate][data-val="192"]').count()
    await page.select_option("#pc", "1")
    await page.click("dialog .primary")
    assert await page.is_disabled("[data-op=usb]")
    assert await page.evaluate("!state.usb && state.network")
    await go("Mixer")
    assert await page.is_disabled('[data-op=phantom][data-val="12"]')
    await page.click('[data-op=mini][data-val="12"]')
    assert await page.locator(".pointbar button").count() == 6
    await click("hide")
    await go("Scenes")
    await page.evaluate("""()=>{
      const vocal=mixChannel(12);
      vocal.name='Singer "A"';vocal.fader=-8;vocal.phantom=true;vocal.solo=true;
      vocal.sends[20].level=-15;vocal.bands[1].gain=3;
      mixChannel(20).auxName="Drummer";
      state.main.level=-6;
      state.mainUnit=1;
      state.mute=false; render();
    }""")
    await click("save")
    assert await page.input_value("#sceneStore") == "master"
    await page.fill("#sceneName", "Friday stage")
    await page.fill("#sceneNotes", "Hall B · 2 boxes")
    await page.click("dialog .primary")
    await page.wait_for_function("masterLibrary.length===1 && !savingScene")
    await snap("master-scenes")
    # An independent browser context has no local history or shared storage.
    other = await browser.new_page(viewport={"width": 844, "height": 390})
    other.set_default_timeout(8000)
    await other.goto(url)
    await other.click("nav [data-val=Boards]")
    await other.click("[data-op=scanBoards]")
    await other.wait_for_function("masterLibrary.length===1 && !fleet.busy")
    await other.click("nav [data-val=Scenes]")
    await other.click("[data-op=masterRecall]")
    await other.click("dialog .primary")
    assert await other.evaluate("""boundGroup() && state.mute && !mixChannel(12).phantom && !mixChannel(12).solo &&
      mixChannel(12).name==='Singer "A"' && mixChannel(12).fader===-8 && mixChannel(12).bands[1].gain===3 &&
      mixChannel(12).sends[20].level===-15 && mixChannel(20).auxName==='Drummer' &&
      state.main.level===-6 && state.mainUnit===1 && state.notes.includes('Hall B') && !deck.url && !Object.keys(library).length""")
    await other.evaluate("fleet.group.members.reverse()")
    await other.click("[data-op=masterRecall]")
    await other.wait_for_function(
        "document.getElementById('toast').innerText.includes('incompatible')"
    )
    assert not await other.evaluate("document.querySelector('dialog').open")
    roster = metadata(await (await page.request.get(url + "api/betty/boards")).body())
    await other.add_init_script(
        "const fakeRoster = "
        + json.dumps(roster)
        + """; window.BettyApp={request:async(method)=>method==="find"?{version:1,mixers:[{id:"lab-a",name:"Lab A",path:"Hotspot"}]}:["connect","discover"].includes(method)?fakeRoster:{group:fakeRoster.group,scenes:[]}};"""
    )
    await other.goto((ROOT / "index.html").as_uri())
    await other.click("[data-op=connectMixer]")
    await other.wait_for_function(
        "ui.page==='Boards' && fleet.source==='app' && !fleet.busy"
    )
    assert await other.evaluate(
        "fleet.group.master==='lab-a' && !streamBoards().length"
    )
    await other.click("[data-op=scanBoards]")
    await other.wait_for_function("fleet.source==='app' && !fleet.busy")
    await other.close()
    await page.goto(url)
    await go("Boards")
    await click("scanBoards")
    await page.wait_for_function("fleet.source==='gateway' && !fleet.busy")
    await click("chooseBoard")
    await page.route(
        "**/api/betty/boards", lambda r: r.fulfill(json={"version": 55, "boards": []})
    )
    await go("Boards")
    await click("scanBoards")
    await page.wait_for_function("fleet.source==='preview' && !deck.target")
    assert await page.evaluate("!streamBoards().length")
    assert not errors, errors
    await page.close()


async def exercise_server(storage):
    server = web.AppRunner(create_app(storage))
    await server.setup()
    site = web.TCPSite(server, "127.0.0.1", 0)
    await site.start()
    try:
        async with async_playwright() as pl:
            browser = await pl.chromium.launch()
            try:
                await exercise(
                    browser,
                    f"http://127.0.0.1:{server.addresses[0][1]}/",
                    "--previews" in sys.argv,
                )
            finally:
                await browser.close()
    finally:
        await server.cleanup()
    # Restart the gateway with the same master database. No browser is open.
    reboot = web.AppRunner(create_app(storage))
    await reboot.setup()
    await web.TCPSite(reboot, "127.0.0.1", 0).start()
    try:
        async with ClientSession() as client:
            endpoint = f"http://127.0.0.1:{reboot.addresses[0][1]}/api/betty/scenes"
            async with client.get(endpoint) as response:
                info = metadata(await response.read())
                assert (
                    len(info["scenes"]) == 1
                    and info["scenes"][0]["scene"] == "Friday stage"
                )
                uid = info["scenes"][0]["id"]
            async with client.get(endpoint + "/" + uid, headers={"Accept": MIME}) as response:
                assert response.content_type == MIME
                record = await response.read()
                assert decode_record(record)["scene"]["scene"] == "Friday stage"
            headers = {"Origin": endpoint.split("/api")[0], "Content-Type": MIME}
            for broken in [record[:-1], record + b"x", b"\x02" + record[1:]]:
                async with client.post(endpoint, data=broken, headers=headers) as response:
                    assert response.status == 400
            async with client.get(endpoint + "/" + uid) as response:
                assert await response.read() == record
                snapshot = decode_record(record)["scene"]
                assert snapshot["notes"] == "Hall B · 2 boxes"
                assert snapshot["units"][1]["channels"][8]["auxName"] == "Drummer"
                assert snapshot["mute"] and all(
                    not c["phantom"] and not c["solo"]
                    for u in snapshot["units"]
                    for c in u["channels"]
                )
    finally:
        await reboot.cleanup()
    print(
        "PASS drag, local audio, 4 test outputs, mute, disconnect, app bridge, mixed profiles, master recall, wrong roster, database restart"
    )


async def main():
    with TemporaryDirectory() as tmp:
        await exercise_server(Path(tmp) / "lab.sqlite3")


if __name__ == "__main__":
    asyncio.run(main())
