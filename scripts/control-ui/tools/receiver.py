# SPDX-License-Identifier: MIT
"""Loopback-only Betty gateway simulator. Counts and discards incoming audio."""

import argparse
import json
import sqlite3
import sys
import uuid
import zlib

from scene_record import MIME, LIMIT, decode_record
from array import array
from pathlib import Path

from aiohttp import WSMsgType, web

ROOT = (Path(__file__).resolve().parents[3] / "control-ui")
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


def metadata(value, status=200):
    data = json.dumps(value, ensure_ascii=False, separators=(",", ":"), allow_nan=False).encode()
    if len(data) > LIMIT:
        raise web.HTTPRequestEntityTooLarge(max_size=LIMIT, actual_size=len(data))
    return web.Response(body=b"\x01"+zlib.compress(data), status=status,
                        content_type="application/vnd.betty.metadata.v1")


def create_app(storage=":memory:"):
    app = web.Application(client_max_size=LIMIT + 1)
    counters = {"blocks": 0, "left_peak": 0, "right_peak": 0, "active": False}
    db = sqlite3.connect(storage)
    db.execute(
        "CREATE TABLE IF NOT EXISTS scenes (id TEXT PRIMARY KEY, roster TEXT, meta BLOB, payload BLOB)"
    )
    key = json.dumps(GROUP, sort_keys=True)

    async def close(_app):
        db.close()

    app.on_cleanup.append(close)

    async def snapshots(request):
        if request.method == "POST":
            if (
                request.headers.get("Origin") != "http://" + request.host
                or request.content_type != MIME
            ):
                raise web.HTTPForbidden()
            try:
                record = await request.read()
                data = decode_record(record)
                scene = data["scene"]
                # A durable record is immutable. Never retain unsafe original flags.
                if scene["mute"] is not True or any(
                    c["phantom"] is not False or c["solo"] is not False
                    for unit in scene["units"] for c in unit["channels"]
                ):
                    raise ValueError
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
                        (uid, key, zlib.compress(json.dumps(meta, allow_nan=False).encode()), record),
                    )
                return metadata(meta, status=201)
            except (ValueError, TypeError, KeyError, IndexError, AttributeError, zlib.error, RecursionError):
                raise web.HTTPBadRequest(text="Incompatible master scene")
        uid = request.match_info.get("id")
        if uid:
            row = db.execute(
                "SELECT payload FROM scenes WHERE id=? AND roster=?", (uid, key)
            ).fetchone()
            if row is None:
                raise web.HTTPNotFound()
            record = row[0]
            if not isinstance(record, bytes) or record[:1] != b"\x01":
                raise web.HTTPBadRequest()
            return web.Response(body=record, content_type=MIME)
        rows = db.execute(
            "SELECT meta FROM scenes WHERE roster=? ORDER BY rowid DESC", (key,)
        )
        return metadata(
            {"group": GROUP, "scenes": [json.loads(zlib.decompress(r[0])) for r in rows]}
        )

    async def roster(request):
        return metadata({"version": 1, "boards": BOARDS, "group": GROUP})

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
        "--storage", type=Path, default=Path.home() / ".betty-v1.sqlite3"
    )
    args = cli.parse_args()
    web.run_app(create_app(args.storage), host="127.0.0.1", port=args.port)
