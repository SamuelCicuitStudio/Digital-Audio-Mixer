# SPDX-License-Identifier: MIT
"""Render the current C1 assembly and encode the same exterior as a PRC model."""

import base64
import json
import re
import struct
import subprocess
import zlib
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
ASSEMBLY = ROOT / "mechanical/board-fit.html"


def png(url):
    assert url.startswith("data:image/png;base64,")
    return base64.b64decode(url.split(",", 1)[1])


def views(browser, cache):
    viewer = ASSEMBLY.read_text(encoding="utf8")
    # Render directly from the CAD viewer. Increase only the raster resolution.
    page = browser.new_page(offline=True, viewport={"width": 1500, "height": 980})
    page.set_content(viewer.replace("1700/sw", "2560/sw"))
    page.wait_for_function("parts.length === model.meshes.length && !!project")
    page.add_style_tag(
        content="""
        #scene{position:fixed!important;inset:0!important;width:100vw!important;
        height:100vh!important;min-height:0!important;border:none!important}"""
    )
    # The same SVG printing used on the physical front and rear plates.
    for i, side in enumerate(("front", "rear")):
        url = page.evaluate(
            """async i=>{
            const im=new Image();
            im.src='data:image/svg+xml;charset=utf-8,'+encodeURIComponent(art[i]);
            await im.decode();
            const canvas=document.createElement('canvas');
            canvas.width=im.naturalWidth;canvas.height=im.naturalHeight;
            const c=canvas.getContext('2d');
            c.fillStyle=model.meshes.find(d=>d[3]==='panel')[2];
            c.fillRect(0,0,canvas.width,canvas.height);
            c.drawImage(im,0,0);return canvas.toDataURL();
        }""",
            i,
        )
        (cache / (side + "-print.png")).write_bytes(png(url))
    shots = [
        ("hero", "angle", 1500, 890, 0.46, 0.37),
        ("front", "front", 1500, 576, 0, 0),
        ("rear", "rear", 1500, 576, 3.14159265, 0),
        ("desk", "angle", 1500, 950, -0.57, 0.27),
        ("stage", "angle", 1500, 950, 0.57, 0.27),
    ]
    markers = {}
    for name, camera, w, h, yaw, pitch in shots:
        page.set_viewport_size({"width": w, "height": h})
        data = page.evaluate(
            """([view, yaw, pitch, rack])=>{
            camera(view);$('dock').checked=rack;heading=yaw;tilt=pitch;
            $('dims').checked=false;paint();
            const coords=Object.fromEntries(ports.map(p=> {
                const [u,v] = project([p.X,p.D,p.Y],'CASE');
                return [p.key,[u/sw,v/sh]];
            }));
            return {image:can.toDataURL(), coords};
        }""",
            [camera, yaw, pitch, name not in ("hero","desk")],
        )
        (cache / (name + ".png")).write_bytes(png(data["image"]))
        markers[name] = data["coords"]
    (cache / "ports.json").write_text(json.dumps(markers), encoding="utf8")
    page.close()
    console = browser.new_page(
        offline=True, viewport={"width": 1100, "height": 624}, device_scale_factor=1.6
    )
    console.goto((ROOT / "control-ui/index.html").as_uri())
    console.evaluate("document.fonts.ready")
    console.click('[data-op="goto"][data-val="Patch"]')
    console.click('[data-op="socket"][data-val="11"]')
    console.wait_for_timeout(320)
    assert console.evaluate("ins().length===8 && outs().length===4")
    assert "FLEX 12" in console.inner_text(".patchEdit")
    console.screenshot(path=str(cache / "patch.png"))
    console.close()


def encode(cache, encoder):
    txt = ASSEMBLY.read_text(encoding="utf8")
    model = json.JSONDecoder().raw_decode(txt.split("const model=")[1])[0]
    data = zlib.decompress(base64.b64decode(re.search(r'atob\("([^"]+)"\)', txt)[1]))
    out = []
    offset = 0
    counts = Counter()
    total = 0
    for board, key, color, kind, n, m in model["meshes"]:
        vertices = struct.unpack_from(f"<{3 * n}h", data, offset)
        offset += 6 * n
        tris = struct.unpack_from(f"<{3 * m}H", data, offset)
        offset += 6 * m
        # Only the chassis and the operator's connectors belong in the review.
        if (
            kind not in {"cover", "handle", "panel", "shell", "foot", "part"}
            and key not in ("AC-IO", "IEC-IN", "rack dock")
        ):
            continue
        if key.startswith("W") and key[1:].isdigit():
            continue
        assert max(tris) < n
        counts[key] += 1
        tag = (key if counts[key] == 1 else f"{key}-{counts[key]}").replace(" ", "-")
        rgb = " ".join(f"{v / 255:.6f}" for v in bytes.fromhex(color[1:]))
        out.append(f"{tag} {rgb} {n} {m}")
        out.append(
            " ".join(
                str((v - (11900, 4000, -7000)[j % 3]) / 100)
                for j, v in enumerate(vertices)
            )
        )
        out.append(" ".join(map(str, tris)))
        total += m
    assert offset == len(data)
    assert all(
        counts[k]
        for k in ("F01", "F12", "MAIN-R", "MAIN-L", "AC-IO", "IEC-IN", "rack dock", "front", "rear", "USB-C", "WIFI-SETUP")
    )
    result = cache / "betty.prc"
    subprocess.run(
        [
            str(encoder),
            str(result),
            str(cache / "front-print.png"),
            str(cache / "rear-print.png"),
        ],
        input="\n".join(out),
        text=True,
        check=True,
    )
    raw = result.read_bytes()
    assert raw.startswith(b"PRC") and len(raw) > 100000
    print(
        f"PRC exterior, {sum(counts.values())} parts, {total} triangles, {len(raw):,} bytes"
    )
