# SPDX-License-Identifier: MIT
"""Size BETTY operator payloads and screen the STM32H7S3 TDM rate limits.

Run from the checkout with the existing browser-test dependencies. This does
not measure MCU memory utilization, USB performance or electrical timing.
"""

import json
from pathlib import Path

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]


def measure():
    # Count packaged assets, including font licences and the PCM worklet.
    files = [ROOT / "index.html"]
    for folder in ("js", "css", "assets"):
        files += [
            p
            for p in (ROOT / folder).rglob("*")
            if p.is_file() and "previews" not in p.parts
        ]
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
                     utf8_bytes:new TextEncoder().encode(JSON.stringify(body)).length};
                }""",
                    n,
                )
                if (scenes[n]["inputs"], scenes[n]["outputs"]) != (8 * n, 4 * n):
                    raise ValueError("Review the default 8/4 profile")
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
        "offline_bytes": sum(p.stat().st_size for p in files),
        "example_scenes": scenes,
        "stm32h7s3_slave_clock_screen": rates,
    }


if __name__ == "__main__":
    print(json.dumps(measure(), indent=2))
