# SPDX-License-Identifier: MIT
"""Size BETTY operator payloads and screen the STM32H7S3 TDM rate limits.

Run from the checkout with the existing browser-test dependencies. This does
not measure MCU memory utilization, USB performance or electrical timing.
"""

import base64
import gzip
import json
import random
from pathlib import Path

from playwright.sync_api import sync_playwright
from console_bundle import package
from scene_record import decode_record

ROOT = (Path(__file__).resolve().parents[3] / "control-ui")


def snapshot_sizes(page, body):
    """Compare full mock requests. These fixtures are not a production format."""
    raw = body.encode("utf8")
    packed = gzip.compress(raw, compresslevel=6, mtime=0)
    if gzip.decompress(packed) != raw:
        raise ValueError("Scene round trip failed")
    result = page.evaluate("""async body => {
        const bytes = await BettyCompact.encode(body);
        return {data: BettyCompact.base64(bytes), restored: await BettyCompact.decode(bytes)};
    }""", json.loads(body))
    record = base64.b64decode(result["data"], validate=True)
    if result["restored"] != json.loads(body) or decode_record(record) != json.loads(body):
        raise ValueError("Different browser and gateway snapshots")
    return {"utf8_bytes": len(raw), "gzip_bytes": len(packed),
            "record_bytes": len(record)}


def varied_sends(body):
    """Exercise a less repetitive matrix, changing only input to AUX sends."""
    obj = json.loads(body)
    rng = random.Random(12)
    for unit in obj["scene"]["units"]:
        for channel in unit["channels"]:
            if channel["role"] == "input":
                for index, send in enumerate(channel["sends"]):
                    if index % 12 >= 8:
                        send["level"] = rng.randint(-790, 100) / 10
                        send["pre"] = bool(rng.getrandbits(1))
    return json.dumps(obj, ensure_ascii=False, separators=(",", ":"))


def measure():
    files, manifest, resources = package()
    scenes = {}
    with sync_playwright() as pw:
        browser = pw.chromium.launch()
        try:
            page = browser.new_page(offline=True)
            page.goto((ROOT / "index.html").as_uri())
            for n in (1, 2, 6):
                scenes[n] = page.evaluate(
                    """count => {
                  state=demo();
                  state.count=count;
                  state.units=Array.from({length:count}, (_,i)=>unit(i));
                  prepareLinks();
                  const group={master:'b1', members:state.units.map((_,i)=>'b'+(i+1)), scenes:true};
                  state.roster=group;
                  state.savedAt=1700000000000;
                  state.notes='Example';
                  const body={version:1,group,scene:sceneCopy(state)};
                  return {inputs:ins().length, outputs:outs().length,
                     body:JSON.stringify(body)};
                }""",
                    n,
                )
                if (scenes[n]["inputs"], scenes[n]["outputs"]) != (8 * n, 4 * n):
                    raise ValueError("Review the default 8/4 profile")
                body = scenes[n].pop("body")
                scenes[n].update(snapshot_sizes(page, body))
                scenes[n]["varied_sends"] = snapshot_sizes(page, varied_sends(body))
        finally:
            browser.close()
    board = json.loads(
        (ROOT.parent / "fpga/reports/audit/board.json").read_text(encoding="utf-8")
    )
    # STM32H7Sxx8 DS14359 Rev 8 Table 132 at VOS High, externally clocked.
    tx, rx = 35_000_000, 50_000_000
    rates = {}
    for fs, record in board["rates"].items():
        bclk = int(fs) * 8 * 32
        if bclk != record["tdm8_hz"]:
            raise ValueError("Revisit TDM slot geometry")
        rates[fs] = {
            "bclk_hz": bclk,
            "tx_margin_hz": tx - bclk,
            "rx_margin_hz": rx - bclk,
            "minimum_apb_hz": 2 * bclk,
            "tdm_duplex_bytes_s": 2 * record["controller_tdm_bytes_per_second_one_way"],
            "usb_duplex_bytes_s": 2 * record["usb_pcm_bytes_per_second_one_way"],
        }
    return {
        "offline_files": len(files),
        "offline_bytes": sum(row["size"] for row in files),
        "resource_bytes": len(resources),
        "manifest_bytes": len(manifest),
        "example_scenes": scenes,
        "stm32h7s3_slave_clock_screen": rates,
    }


if __name__ == "__main__":
    print(json.dumps(measure(), indent=2))
