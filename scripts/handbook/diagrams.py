# SPDX-License-Identifier: MIT
"""Only new or edited Mermaid blocks require a browser and the local renderer."""

import base64
import hashlib
import json
import re
from pathlib import Path

HERE = Path(__file__).resolve().parent
VERSION = "mermaid@11.12.0"
ROUTER = (HERE / "js/orthogonal.js").read_text(encoding="utf8")
SETTINGS = {
    "startOnLoad": False,
    "theme": "base",
    "securityLevel": "strict",
    "deterministicIds": True,
    "deterministicIDSeed": "betty",
    "htmlLabels": False,
    "fontFamily": "Arial, sans-serif",
    "flowchart": {
        "htmlLabels": False,
        "curve": "step",
        "useMaxWidth": False,
        "padding": 7,
        "rankSpacing": 28,
        "nodeSpacing": 24,
    },
    "themeVariables": {
        "background": "#ffffff",
        "primaryColor": "#e4f5f2",
        "primaryTextColor": "#112a33",
        "primaryBorderColor": "#39897e",
        "lineColor": "#50687c",
        "secondaryColor": "#eef4fd",
        "tertiaryColor": "#f7f9fc",
        "fontSize": "16px",
    },
}


def key(code):
    return hashlib.sha256(
        (VERSION + ROUTER + json.dumps(SETTINGS, sort_keys=True) + code).encode()
    ).hexdigest()


def cache(book):
    if not book.exists():
        return {}
    block = re.search(
        r'<script id="diagrams" type="application/json">([^<]+)</script>',
        book.read_text(encoding="utf8"),
    )
    values = json.loads(block[1]) if block else {}
    return {
        k: v
        for k, v in values.items()
        if hashlib.sha256(v["data"].encode()).hexdigest() == v["digest"]
    }


def render(blocks, previous):
    results = {k: previous[k] for k in blocks if k in previous}
    missing = [k for k in blocks if k not in results]
    if missing:
        bundle = HERE / ".cache/package/dist/mermaid.min.js"
        if not bundle.is_file():
            raise SystemExit(
                f"Install {VERSION} as described in scripts/handbook/README.md for {len(missing)} diagrams"
            )
        from playwright.sync_api import sync_playwright

        with sync_playwright() as pw:
            browser = pw.chromium.launch()
            page = browser.new_page(
                offline=True, viewport={"width": 1800, "height": 1200}
            )
            page.add_script_tag(path=str(bundle))
            page.evaluate("(options) => mermaid.initialize(options)", SETTINGS)
            for k in missing:
                code = blocks[k]
                svg = page.evaluate(
                    """async ([key,text]) => {
                      const {svg} = await mermaid.render('m'+key.slice(0,16), text);
                      return svg;
                    }""",
                    [k, code],
                )
                if "<svg" not in svg or "Syntax error in text" in svg:
                    raise ValueError(code)
                svg = page.evaluate(ROUTER, svg)
                data = base64.b64encode(svg.encode()).decode()
                results[k] = {
                    "data": data,
                    "digest": hashlib.sha256(data.encode()).hexdigest(),
                }
            browser.close()
    return {k: results[k] for k in blocks}
