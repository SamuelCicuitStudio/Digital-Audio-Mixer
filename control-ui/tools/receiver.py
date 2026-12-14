# SPDX-License-Identifier: MIT
"""Loopback-only Betty gateway simulator. Counts and discards incoming audio."""

import argparse
import sys
from array import array
from pathlib import Path

from aiohttp import WSMsgType, web

ROOT = Path(__file__).resolve().parents[1]
FORMAT = "pcm16-stereo-48000-v1"
BOARDS = [
    {
        "id": "lab-a",
        "name": "Stage left",
        "model": "BTY-12",
        "firmware": "Test A",
        "simulated": True,
        "flex": 12,
        "eqBands": 8,
        "phantom": True,
        "network": True,
        "usb": True,
        "rates": [48, 96, 192],
        "playback": FORMAT,
    },
    {
        "id": "lab-b",
        "name": "Stage right",
        "model": "BTY-12",
        "firmware": "Test B",
        "simulated": True,
        "flex": 12,
        "eqBands": 6,
        "phantom": False,
        "network": True,
        "usb": False,
        "rates": [48, 96],
        "playback": None,
    },
]


def create_app():
    app = web.Application()
    counters = {"blocks": 0, "left_peak": 0, "right_peak": 0, "active": False}

    async def roster(request):
        return web.json_response({"version": 1, "boards": BOARDS})

    async def metrics(request):
        return web.json_response(counters)

    async def index(request):
        return web.FileResponse(
            ROOT / "index.html", headers={"Cache-Control": "no-store"}
        )

    async def receive(request):
        if request.headers.get("Origin") != "http://" + request.host:
            raise web.HTTPForbidden()
        if request.match_info["id"] != "lab-a":
            raise web.HTTPNotFound()
        if counters["active"]:
            raise web.HTTPConflict()
        ws = web.WebSocketResponse(max_msg_size=3841, compress=False, heartbeat=10)
        counters.update(blocks=0, left_peak=0, right_peak=0, active=True)
        try:
            await ws.prepare(request)
            await ws.send_str("READY " + FORMAT)
            async for packet in ws:
                if packet.type != WSMsgType.BINARY or len(packet.data) != 3840:
                    await ws.close(code=1003, message=b"Expected 960 stereo frames")
                    break
                words = array("h", packet.data)
                if sys.byteorder != "little":
                    words.byteswap()
                for ch, key in enumerate(("left_peak", "right_peak")):
                    counters[key] = max(counters[key], max(map(abs, words[ch::2])))
                counters["blocks"] += 1
                await ws.send_str(f"ACK {counters['blocks']}")
        finally:
            counters["active"] = False
        return ws

    app.router.add_get("/", index)
    app.router.add_get("/index.html", index)
    app.router.add_get("/api/betty/boards", roster)
    app.router.add_get("/api/betty/stream/{id}", receive)
    app.router.add_get("/test/stats", metrics)
    for folder in ("assets", "css", "js"):
        app.router.add_static("/" + folder, ROOT / folder)
    return app


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--port", type=int, default=8787)
    web.run_app(create_app(), host="127.0.0.1", port=cli.parse_args().port)
