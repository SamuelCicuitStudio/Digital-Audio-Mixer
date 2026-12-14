# SPDX-License-Identifier: MIT
"""Exercise real browser audio with a synthetic file and a loopback gateway."""

import asyncio
import io
import math
import struct
import sys
import wave
from pathlib import Path

from aiohttp import web
from playwright.async_api import async_playwright

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
from receiver import create_app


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
    await page.wait_for_function("fleet.boards.length===2")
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
        await page.wait_for_function("deck.received>=6")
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
    await page.route(
        "**/api/betty/boards", lambda r: r.fulfill(json={"version": 55, "boards": []})
    )
    await go("Boards")
    await click("scanBoards")
    await page.wait_for_function("fleet.source==='preview' && !deck.target")
    assert await page.evaluate("!streamBoards().length")
    assert not errors, errors
    await page.close()


async def main():
    server = web.AppRunner(create_app())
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
    print(
        "PASS mouse drag, linked fader, local audio, profiles, stream, mute, lost connection"
    )


if __name__ == "__main__":
    asyncio.run(main())
