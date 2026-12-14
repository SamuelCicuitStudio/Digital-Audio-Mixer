# SPDX-License-Identifier: MIT
"""Loopback-only Betty gateway simulator. Counts and discards incoming audio."""

import argparse
import json
import sqlite3
import sys
import uuid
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


GROUP = {"master": "lab-a", "members": ["lab-a", "lab-b"], "scenes": True}
OUTPUTS = ["main", "left", "right"] + [
    f"{board}.{i:02}" for board in GROUP["members"] for i in range(9, 13)
]
BOARDS[0]["destinations"] = OUTPUTS


def validate_snapshot(body):
    if body["version"] != 1 or body["group"] != GROUP:
        raise ValueError
    s = body["scene"]
    if (
        s["roster"] != GROUP
        or s["count"] != len(GROUP["members"])
        or len(s["units"]) != s["count"]
    ):
        raise ValueError
    if (
        not isinstance(s["scene"], str)
        or not 1 <= len(s["scene"].strip()) <= 36
        or not isinstance(s["notes"], str)
        or len(s["notes"]) > 128
    ):
        raise ValueError
    s["mute"] = True
    for unit, board in zip(s["units"], BOARDS, strict=True):
        if s["rate"] not in board["rates"] or len(unit["channels"]) != board["flex"]:
            raise ValueError
        for i, c in enumerate(unit["channels"]):
            if (
                c["i"] != i
                or c["role"] not in ("input", "output")
                or len(c["bands"]) > board["eqBands"]
                or len(c["sends"]) != 12 * s["count"]
            ):
                raise ValueError
            c["phantom"] = c["solo"] = False
    return s


def create_app(storage=":memory:"):
    app = web.Application()
    counters = {"blocks": 0, "left_peak": 0, "right_peak": 0, "active": False}
    db = sqlite3.connect(storage)
    db.execute(
        "CREATE TABLE IF NOT EXISTS scenes (id TEXT PRIMARY KEY, roster TEXT, meta TEXT, payload TEXT)"
    )
    key = json.dumps(GROUP, sort_keys=True)

    async def close(_app):
        db.close()

    app.on_cleanup.append(close)

    async def snapshots(request):
        if request.method == "POST":
            if (
                request.headers.get("Origin") != "http://" + request.host
                or request.content_type != "application/json"
            ):
                raise web.HTTPForbidden()
            try:
                data = await request.json()
                s = validate_snapshot(data)
                uid = uuid.uuid4().hex
                meta = {k: s[k] for k in ("scene", "notes", "count", "rate", "savedAt")}
                meta["inputs"] = sum(
                    c["role"] == "input" for u in s["units"] for c in u["channels"]
                )
                meta["id"] = uid
                with db:
                    db.execute(
                        "INSERT INTO scenes VALUES(?,?,?,?)",
                        (uid, key, json.dumps(meta), json.dumps(data, allow_nan=False)),
                    )
                return web.json_response(meta, status=201)
            except (ValueError, TypeError, KeyError, IndexError, AttributeError):
                raise web.HTTPBadRequest(text="Incompatible master scene")
        uid = request.match_info.get("id")
        if uid:
            row = db.execute(
                "SELECT payload FROM scenes WHERE id=? AND roster=?", (uid, key)
            ).fetchone()
            if row is None:
                raise web.HTTPNotFound()
            return web.json_response(json.loads(row[0]))
        rows = db.execute(
            "SELECT meta FROM scenes WHERE roster=? ORDER BY rowid DESC", (key,)
        )
        return web.json_response(
            {"group": GROUP, "scenes": [json.loads(r[0]) for r in rows]}
        )

    async def roster(request):
        return web.json_response({"version": 1, "boards": BOARDS, "group": GROUP})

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
        output = request.query.get("output")
        if output not in OUTPUTS:
            raise web.HTTPBadRequest(text="Choose a live output")
        if counters["active"]:
            raise web.HTTPConflict()
        ws = web.WebSocketResponse(max_msg_size=3841, compress=False, heartbeat=10)
        counters.update(blocks=0, left_peak=0, right_peak=0, active=True, output=output)
        try:
            await ws.prepare(request)
            await ws.send_str("READY " + FORMAT + " " + output)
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
    app.router.add_get("/api/betty/scenes", snapshots)
    app.router.add_get("/api/betty/scenes/{id}", snapshots)
    app.router.add_post("/api/betty/scenes", snapshots)
    app.router.add_get("/api/betty/stream/{id}", receive)
    app.router.add_get("/test/stats", metrics)
    for folder in ("assets", "css", "js"):
        app.router.add_static("/" + folder, ROOT / folder)
    return app


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--port", type=int, default=8787)
    cli.add_argument(
        "--storage", type=Path, default=Path.home() / ".betty-simulator.sqlite3"
    )
    args = cli.parse_args()
    web.run_app(create_app(args.storage), host="127.0.0.1", port=args.port)
