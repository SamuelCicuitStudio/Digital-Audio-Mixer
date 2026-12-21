# SPDX-License-Identifier: MIT
"""Make Betty's two paper overlays from the exterior views in panel-study.dxf."""

import csv
import math
import re
from html import escape
from pathlib import Path

import ezdxf
import qrcode

OUT = Path(__file__).resolve().parent
MECH = OUT.parent
VIEWS = MECH.parent / "docs" / "architecture" / "visuals"
HANDBOOK = "https://github.com/SamuelCicuitStudio/Digital-Audio-Mixer/tree/main/docs"
MODEL = "BTY-12"
STUDIO = "Samuel Circuit Studio"
BG, ZONE, INK = "#151b22", "#202933", "#f7fafb"
ICE, AQUA, BLUE, AMBER = "#b9c7d1", "#55eed6", "#82caff", "#ffbf75"
LINE, DARK = "#627786", "#13232f"


def text(x, y, value, size, color=INK, align="middle", track=0, weight=700):
    # y is the optical centre of the capitals. Keep type live for editing.
    return (
        f'<text x="{x:g}" y="{y + size * 0.35:g}" font-family="Arial,Helvetica,sans-serif" '
        f'font-size="{size:g}" font-weight="{weight}" text-anchor="{align}" '
        f'letter-spacing="{track:g}" fill="{color}">{escape(value)}</text>'
    )


def rect(x, y, w, h, color, radius=0):
    return (
        f'<rect x="{x:g}" y="{y:g}" width="{w:g}" height="{h:g}" '
        f'rx="{radius:g}" fill="{color}"/>'
    )


def line(x1, y1, x2, y2, color=LINE, width=0.25):
    return f'<path d="M{x1:g} {y1:g}L{x2:g} {y2:g}" stroke="{color}" stroke-width="{width:g}"/>'


def brand(x, y, size):
    # Leave clear space around the three-fader emblem. The central strip
    # between the socket rows permits 10 mm at the first socket axis.
    mark = (
        (OUT / "Betty.svg")
        .read_text(encoding="utf8")
        .split("</title>")[1]
        .split("</svg>")[0]
    )
    result = [
        f'<g transform="translate({x} {y}) scale({size})" aria-label="Betty">',
        f'<g transform="translate(0 -6.25) scale({12.5 / 180:g})">{mark}</g>',
        '<g transform="translate(3.8 0)">',
    ]
    result.append(f'<g fill="{INK}" fill-rule="evenodd">')
    result.append(
        '<path d="M12 -4H16.4Q19 -4 19 -1.9Q19 -.6 17.8 -.2Q19.4 .2 19.4 1.7Q19.4 4 16.5 4H12Z '
        "M14.2 -2.3V-.8H16Q16.8 -.8 16.8 -1.55Q16.8 -2.3 16 -2.3Z "
        'M14.2 .75V2.3H16.2Q17.15 2.3 17.15 1.52Q17.15 .75 16.2 .75Z"/>'
    )
    result.append('<path d="M20.5 -4H27V-2.2H22.7V-0.9H26.55V.8H22.7V2.2H27V4H20.5Z"/>')
    for t in [28, 36]:
        result.append(
            f'<path transform="translate({t} 0)" d="M0 -4H7.2V-2.1H4.75V4H2.45V-2.1H0Z"/>'
        )
    result.append(
        '<path d="M43.8 -4H46.4L48.15 -.95L49.95 -4H52.45L49.25 .9V4H46.95V.9Z"/></g></g></g>'
    )
    return "".join(result)


def qr(x, y, size):
    code = qrcode.QRCode(error_correction=qrcode.constants.ERROR_CORRECT_M, border=4)
    code.add_data(HANDBOOK)
    code.make(fit=True)
    grid = code.get_matrix()
    paths = []
    for j, row in enumerate(grid):
        for run in re.finditer("1+", "".join("1" if bit else "0" for bit in row)):
            w = run.end() - run.start()
            paths.append(f"M{run.start()} {j}h{w}v1h-{w}Z")
    return rect(x, y, size, size, "#ffffff") + (
        f'<path transform="translate({x} {y}) scale({size / len(grid):.8f})" '
        f'fill="#000000" d="{"".join(paths)}"/>'
    )


def front(axes):
    # The two latch tabs point outwards. Keep all brand details in the centre.
    out = [
        rect(3, 3, 232, 74, BG, 2.5),
        rect(175.5, 3, 27.4, 74, ZONE),
        line(175.5, 3, 175.5, 77, AQUA, 0.38),
        line(202.9, 3, 202.9, 77, LINE, 0.3),
    ]
    for name, (x, y) in axes.items():
        if name.startswith("I/O"):
            out.append(text(x, 4.95 if y < 40 else 75.05, name, 2.98, INK, track=0.16))
        if name.startswith("MAIN ") and name != "MAIN PHONES":
            out.append(text(x, 6.8 if y < 40 else 73.2, name, 3.05, AQUA, track=0.12))
    out.extend(
        [
            brand(14.25, 40, 0.82),
            line(64, 37, 64, 43),
            text(68, 40, "MODULAR DIGITAL AUDIO SYSTEM", 2.85, INK, "start", 0.16),
            line(127, 40, 139, 40, LINE, 0.32),
            text(171, 40, "12 FLEX I/O", 2.85, ICE, "end", 0.19),
            text(189.2, 40, "MAIN OUT", 2.55, AQUA, track=0.17),
            text(210.5, 4.35, "WI-FI", 1.98, INK, track=0.06),
            text(axes["STATUS"][0], 4.35, "STATUS", 1.98, INK, track=0.06),
            text(217.5, 48, "NETWORK", 2.52, AQUA, track=0.13),
            text(209.75, 60.15, "PHONES", 2.36, INK, track=0.07),
            text(225.5, 54.1, "LEVEL", 2.42, AQUA, track=0.07),
        ]
    )
    # Uncalibrated index marks only. No claimed attenuation law.
    for i in range(11):
        a = math.radians(-135 + i * 27)
        x, y = axes["PHONES LEVEL"]
        r = 7.85 if i % 5 == 0 else 7.45
        out.append(
            line(
                x + 6.5 * math.sin(a),
                y - 6.5 * math.cos(a),
                x + r * math.sin(a),
                y - r * math.cos(a),
                AQUA if i == 5 else ICE,
                0.42,
            )
        )
    out += [text(220, 72.4, "−", 3.5, ICE), text(231, 72.4, "+", 3.35, ICE)]
    return out


def rear(axes):
    out = [
        rect(3, 3, 232, 74, BG, 2.5),
        rect(88, 3, 68, 74, ZONE),
        line(88, 3, 88, 77),
        line(156, 3, 156, 63),
        brand(10, 14.6, 1.245),
        text(10, 26, "MODULAR DIGITAL AUDIO SYSTEM", 3.4, INK, "start", 0.28),
        text(10, 33, STUDIO, 3.55, ICE, "start", 0.1, 500),
        line(10, 39, 81, 39),
        text(10, 46, "MODEL", 2.7, ICE, "start", 0.25),
        text(27, 46, MODEL, 3.8, INK, "start"),
        text(53, 46, "HW REV", 2.6, ICE, "start", 0.15),
        rect(68, 42.7, 13, 6.6, INK, 0.6),
        text(10, 55.2, "SERIAL", 2.7, ICE, "start", 0.18),
        text(33, 52.9, "WIFI SETUP", 2.65, BLUE, "start", 0.12),
        rect(10, 58, 46, 10, INK, 0.8),
        qr(61, 53, 20),
        text(10, 73, "UNPOWERED PROTOTYPE", 2.55, AMBER, "start", .05),
        text(122, 10.5, "MIXER CHAIN", 3.1, INK, track=0.53),
    ]
    for name in ["LINK A", "LINK B"]:
        x, y = axes[name]
        out += [text(x, y - 21.5, name, 4.05, BLUE, track=0.13)]
    out.extend(
        [
            text(122, 62.5, "LINK B  →  LINK A", 3.2, INK, track=0.15),
            text(122, 69, "MIXERS ONLY   /   NO LAN OR PoE", 2.32, BLUE, track=0.1),
            text(190, 10.5, "AC POWER", 3.1, INK, track=0.53),
            text(181.4, 18.5, "LOCAL", 2.7, ICE, track=0.1),
            text(201.5, 18.5, "IEC IN", 2.7, INK, track=0.1),
            text(190, 63, "ONE AC CORD PER MIXER", 2.6, INK, track=0.13),
            text(190, 69, "UNPOWERED STUDY", 2.4, AMBER, track=0.14),
        ]
    )
    return out


def openings(dxf, face, axes):
    """Read the paper cut lines from CAD. The rear DXF view already looks inward."""
    offset = 0 if face == "front" else 273
    cuts = []
    centres = set()
    for e in dxf.modelspace():
        if e.dxf.layer not in ("BORES_REF", "FIXINGS_REF", "TRIAL_CUT"):
            continue
        if e.dxftype() == "CIRCLE":
            x, y, _ = e.dxf.center
            x, y = x - offset, 80 - y
            shape = f'<circle cx="{x:g}" cy="{y:g}" r="{e.dxf.radius:g}"/>'
        else:
            points = e.get_points()
            assert len(points) == 8 and e.closed
            xx, yy = zip(*[(v[0] - offset, 80 - v[1]) for v in points])
            x, y = (min(xx) + max(xx)) / 2, (min(yy) + max(yy)) / 2
            radius = xx[0] - min(xx)
            shape = rect(
                min(xx), min(yy), max(xx) - min(xx), max(yy) - min(yy), "#fff", radius
            )
        if 0 < x < 238:
            cuts.append(shape)
            centres.add((round(x, 3), round(y, 3)))
    assert set(axes.values()) <= centres
    assert len(cuts) == (50 if face == "front" else 8)
    return cuts


def make_face(face, axes, cuts):
    ink = (front if face == "front" else rear)(axes)
    art = "\n".join(ink)
    stock = f'<g data-layer="art">{art}</g>'
    holes = (
        '<g data-layer="cuts" fill="#fff" stroke="#80919b" stroke-width=".12">\n'
        + "\n".join(cuts)
        + "</g>"
    )
    label = stock + "\n" + holes
    outer = (
        '<svg xmlns="http://www.w3.org/2000/svg" width="232mm" height="74mm" viewBox="3 3 232 74">\n'
        f"<title>Betty {MODEL} · {face} · 232 × 74 mm · paper fit only</title>\n"
    )
    (OUT / f"{face}.svg").write_text(
        outer + label + "\n</svg>\n", encoding="utf8", newline="\n"
    )
    return label


def port_review(axes, front_svg):
    """A review overlay only. Manufacture from the artwork, never this detail."""
    x,y = axes["USB-C"]
    assert (x,y)==(210.5,54.82)
    # Validate the actual trial opening, independent of the insertion envelope.
    assert '<rect x="205.4" y="52.47" width="10.2" height="4.7"' in front_svg
    left,top,width,height = x+6, y-2, 3, 4
    assert left-(x+5.1) >= .89 and left+width <= axes["PHONES LEVEL"][0]-6
    # Clip to the same live drawing, including holes and labels. Y is down.
    detail = [
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1200 366" width="1200" height="366">',
        '<title>BETTY front panel, proposed Thunderbolt mark location</title>',
        rect(0,0,1200,366,BG,16),
        '<svg x="24" y="43" width="592" height="279" viewBox="201 45.8 33.5 15.8" preserveAspectRatio="xMidYMid slice" overflow="hidden">',
        front_svg,
        f'<rect x="{left:g}" y="{top:g}" width="{width:g}" height="{height:g}" fill="{AMBER}" fill-opacity=".12" stroke="{AMBER}" stroke-dasharray=".4 .24" stroke-width=".13"/>',
        '</svg>',
        line(639,35,639,331,LINE,1),
        text(688,65,"FRONT    /    PORT MARKING",16,AQUA,"start",2),
        text(688,118,"Thunderbolt mark location",31,INK,"start"),
        text(688,169,"3 × 4 mm beside USB-C",24,AMBER,"start"),
        text(688,210,"Centre X 218.00    Y 54.82 mm from top left",19,ICE,"start",weight=400),
        text(688,266,"Leave this area blank on the prototype.",20,INK,"start",weight=400),
        text(688,297,"Confirm the approved icon and clear space",20,INK,"start",weight=400),
        text(688,324,"before releasing the panel.",20,INK,"start",weight=400),
        '</svg>'
    ]
    (OUT / "port-marking.svg").write_text("\n".join(detail)+"\n",encoding="utf8",newline="\n")


def sheet(panels):
    parts = [
        rect(0, 0, 297, 210, "white"),
        text(32.5, 11.5, "BETTY", 5.6, DARK, "start", 0.25),
        text(55, 11.5, MODEL + "    /    PANEL LABELS", 3.1, DARK, "start", 0.18),
        text(
            264.5, 11.5, "PAPER FIT     /     232 × 74 mm EACH", 2.85, DARK, "end", 0.16
        ),
    ]
    for face, y in (("front", 20), ("rear", 105)):
        parts.append(f'<g transform="translate(29.5 {y - 3})">{panels[face]}</g>')
        for x, sx in [(32.5, -1), (264.5, 1)]:
            for edge, sy in [(y, -1), (y + 74, 1)]:
                parts.append(line(x + sx, edge, x + 4 * sx, edge, DARK, 0.2))
                parts.append(line(x, edge + sy, x, edge + 4 * sy, DARK, 0.2))
        parts.append(
            f'<g transform="translate(24 {y + 37}) rotate(-90)">'
            + text(0, 0, face.upper(), 3, DARK, track=0.55)
            + "</g>"
        )
    parts.extend(
        [
            text(
                32.5,
                188.5,
                "A4 LANDSCAPE    /    PRINT AT 100%",
                3.1,
                DARK,
                "start",
                0.1,
            ),
            text(
                32.5,
                195.2,
                "Measure both bars. Trim the outer edges and remove the white openings. Keep the serial and revision fields.",
                2.8,
                DARK,
                "start",
                0,
                400,
            ),
            text(
                32.5,
                200.2,
                "Centre each label inside the rim. Check fit on paper before using adhesive. For an unpowered mock-up only.",
                2.8,
                DARK,
                "start",
                0,
                400,
            ),
            text(239.5, 188.5, "50 mm", 3, DARK),
            rect(214.5, 193, 50, 0.5, DARK),
            rect(214.5, 191.5, 0.25, 3.5, DARK),
            rect(264.25, 191.5, 0.25, 3.5, DARK),
            rect(275, 32, 0.5, 50, DARK),
            rect(273.5, 32, 3.5, 0.25, DARK),
            rect(273.5, 81.75, 3.5, 0.25, DARK),
            '<g transform="translate(280 57) rotate(-90)">'
            + text(0, 0, "50 mm", 3, DARK)
            + "</g>",
        ]
    )
    return (
        '<svg xmlns="http://www.w3.org/2000/svg" width="297mm" height="210mm" viewBox="0 0 297 210">\n'
        + "\n".join(parts)
        + "</svg>"
    )


def write_banner(page):
    """Use the faceplate artwork on a dark background in both GitHub themes."""
    width, height = 1440, 384
    scale = 21
    page.set_viewport_size({"width": width, "height": height})
    page.set_content(
        f"<style>body{{margin:0;background:{BG}}}svg{{display:block}}</style>"
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}">'
        + brand((width - 56.25 * scale) / 2, height / 2, scale)
        + "</svg>"
    )
    page.screenshot(path=str(OUT / "Betty-banner.png"))


def print_and_check(svg):
    import fitz
    import zxingcpp
    from PIL import Image
    from playwright.sync_api import sync_playwright

    target = OUT / "Betty-labels-A4.pdf"
    with sync_playwright() as p:
        browser = p.chromium.launch(channel="msedge", headless=True)
        page = browser.new_page()
        page.set_content(
            '<meta charset="utf-8"><style>@page{size:A4 landscape;margin:0}body{margin:0}svg{display:block}</style>'
            + svg
        )
        page.pdf(path=str(target), prefer_css_page_size=True, print_background=True)
        page.set_viewport_size({"width": 360, "height": 360})
        page.set_content(
            "<style>body{margin:0;display:grid;place-items:center;height:100vh;background:"
            + BG
            + "}svg{width:264px;height:264px}</style>"
            + (OUT / "Betty.svg").read_text(encoding="utf8")
        )
        page.screenshot(path=str(OUT / "Betty.png"))
        write_banner(page)
        browser.close()
    with fitz.open(target) as doc:
        assert len(doc) == 1
        page = doc[0]
        mm = 25.4 / 72
        sizes = [
            (d["rect"].width * mm, d["rect"].height * mm) for d in page.get_drawings()
        ]
        assert sum(abs(w - 232) < 0.15 and abs(h - 74) < 0.1 for w, h in sizes) == 2
        assert any(abs(w - 50) < 0.05 for w, h in sizes) and any(
            abs(h - 50) < 0.05 for w, h in sizes
        )
        assert all(
            word in page.get_text()
            for word in [
                STUDIO,
                MODEL,
                "MAIN L",
                "MAIN R",
                "PHONES",
                "NETWORK",
                "WI-FI", "STATUS",
                "LINK B", "WIFI SETUP",
                "ONE AC CORD PER MIXER", "IEC IN",
            ]
        )
        assert "USB-C" not in page.get_text()
        pix = page.get_pixmap(dpi=300)
        img = Image.frombytes("RGB", (pix.width, pix.height), pix.samples)
        assert HANDBOOK in {r.text for r in zxingcpp.read_barcodes(img)}
        print(
            "A4 verified. Two 232 x 74 overlays, two 50 mm scales, handbook QR decoded."
        )


def main():
    dxf = ezdxf.readfile(MECH / "panel-study.dxf")
    assert dxf.units == ezdxf.units.MM
    with (VIEWS / "panel-centres.csv").open(encoding="utf8") as src:
        rows = list(csv.DictReader(src))
    panels = {}
    for face in ("front", "rear"):
        axes = {
            r["feature"]: (float(r["axis_x_mm"]), float(r["axis_y_mm"]))
            for r in rows
            if r["face"] == face
        }
        assert len(axes) == (20 if face == "front" else 4)
        cuts = openings(dxf, face, axes)
        panels[face] = make_face(face, axes, cuts)
        if face=="front":
            port_review(axes,panels[face])
    print_and_check(sheet(panels))


if __name__ == "__main__":
    main()
