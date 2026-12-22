# SPDX-License-Identifier: MIT
"""Generate the plan and the clearance table from the CAD board datums."""

from pathlib import Path

from population import (
    ENTRY, TRAY, VENT_Y,
    FAN_BOX,
    FAN_D,
    FAN_Y,
    SUPPLY, PSU_FEET,
    chassis,
)

HERE = (Path(__file__).resolve().parents[2] / "mechanical")
INK, MUTED, BLUE, TEAL, AMBER = "#112e3b", "#446073", "#216291", "#0b756e", "#a04e16"


def draw():
    out = [
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1560 1040" width="1560" height="1040" role="img" aria-labelledby="title desc">',
        '<title id="title">Mixer board clearances and left fan position in millimetres</title>',
        '<desc id="desc">The purple USB zone sits above the main board. The lowest part of the lid is under the pressed mark. The audio rows have separate carriers. Air goes from the right intake towards the left fan.</desc>',
        "<style>text{font-family:Segoe UI,Arial,sans-serif;font-variant-numeric:tabular-nums}</style>",
    ]

    def rect(x, y, w, h, fill, stroke="none", r=0, attr=""):
        out.append(
            f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{r}" fill="{fill}" stroke="{stroke}" stroke-width="2" {attr}/>'
        )

    def label(x, y, s, size=20, color=INK, anchor="start", weight=600):
        out.append(
            f'<text x="{x}" y="{y}" font-size="{size}" fill="{color}" text-anchor="{anchor}" font-weight="{weight}">{s}</text>'
        )

    def line(x, y, a, b, c=INK, width=2):
        out.append(f'<path d="M{x} {y}L{a} {b}" stroke="{c}" stroke-width="{width}"/>')

    def circle(x, y, r, fill, stroke="none"):
        out.append(
            f'<circle cx="{x}" cy="{y}" r="{r}" fill="{fill}" stroke="{stroke}" stroke-width="2"/>'
        )

    rect(0, 0, 1560, 1040, "#f3f7f8")
    label(
        50, 55, "DIGITAL AUDIO MIXER     /     MECHANICAL STUDY     /     16", 18, TEAL
    )
    label(50, 115, "Board space and side cooling", 48)
    label(1505, 106, "238 × 80 × 140 mm   ·   proposal", 24, MUTED, "end")
    line(50, 145, 1510, 145, "#bed1d9")
    label(75, 193, "TOP VIEW    /    Rear at top", 22)
    label(1027, 193, "One division = 10 mm", 17, MUTED, "end")

    # Four pixels per mm. D is positive into the chassis from the front.
    def pt(x, d):
        return (75 + 4 * x, 790 - 4 * d)

    def top(b, fill, stroke, attr=""):
        x0, x1, d0, d1 = b[:4]
        rect(*pt(x0, d1), 4 * (x1 - x0), 4 * (d1 - d0), fill, stroke, 3, attr)

    rect(75, 230, 952, 560, "#fcfeff", INK, 22)
    for d in range(10, 140, 10):
        x, y = pt(0, d)
        line(x, y, 1027, y, "#dce6ea", 1)
        label(x - 11, y + 5, str(d), 15, MUTED, "end")
    for x in range(10, 238, 10):
        a, b = pt(x, 0)
        line(a, b, a, 230, "#dce6ea", 1)
        if x % 20 == 0:
            label(a, b + 23, str(x), 15, MUTED, "middle")
    for d in (4, 136):
        line(*pt(3, d), *pt(235, d), INK, 5)
    geo = chassis()
    height = geo["body"]["height"] - geo["body"]["wall"]
    boards = geo["blanks"]
    main = boards["MAIN"]
    x0,x1,d0,d1,*_ = main
    outline = [(x0,d0),(x1,d0),(x1,d1)]
    for left,right,d in reversed(geo["rearReliefs"]):
        outline.extend([(right,d1),(right,d),(left,d)])
        if left>x0:
            outline.append((left,d1))
    path = " ".join(f"{x},{y}" for x,y in (pt(*p) for p in outline))
    out.append(f'<polygon points="{path}" fill="#d6f0ed" stroke="{TEAL}" stroke-width="3"/>')
    label(*pt(158, 116), "LINK A + B on MAIN", 17, TEAL, "middle")
    top(boards["TOP"], "#cce1ef", BLUE)
    for name,depth in [("TOP",25), ("BOT",15)]:
        x,X,d,D,*_ = boards[name]
        label(*pt(105,depth), f"{name}    {X-x:g} × {D-d:g} mm", 18, BLUE, "middle")
    top(boards["NET"], "#cce1ef", BLUE)
    top(boards["USB"], "none", "#9454a8", 'stroke-dasharray="5 3"')
    top(boards["HP"], "none", "#bd5a37")
    label(*pt(206, 31), "NET", 14, BLUE, "middle")
    label(*pt(221, 19), "USB", 14, "#753680", "middle")
    label(*pt(204, 12), "HP", 14, "#974022", "middle")
    top(TRAY, "#ffeadb", AMBER)
    top(SUPPLY, "#f6ceaf", AMBER)
    for x,d in PSU_FEET:
        circle(*pt(x,d),5,"white",AMBER)
    top(ENTRY, "#fff4ee", AMBER, 'stroke-dasharray="6 4"')
    label(*pt(48, 119), "IEC · I/O", 17, AMBER, "middle")
    label(*pt(48, 110), "one feed only", 16, AMBER, "middle")
    label(*pt(48, 79), "RPS-65-24", 20, AMBER, "middle")
    label(*pt(48, 71), "76.2 × 50.8", 17, AMBER, "middle")
    for x,d in geo["mainPosts"]:
        circle(*pt(x, d), 6, "white", TEAL)
    top(geo["serviceSpace"], "#e8e0f9", "#614190", 'stroke-dasharray="7 4"')
    label(*pt(200, 69), "Service", 18, "#614190", "middle")
    label(*pt(200, 62), "33.5 × 26", 16, "#614190", "middle")
    top(FAN_BOX, "#fae4d1", AMBER)
    label(*pt(12.3, 64), "FAN", 15, AMBER, "middle")
    top(boards["CORE"], "#e0eafa", BLUE)
    for x,d in geo["arrays"]:
        top((x-34.66,x+35.13,d-4.8,d+4.8), "#afcdec", BLUE)
    for x,d in geo["corePosts"]:
        circle(*pt(x,d), 5, "white", BLUE)
    label(*pt(147.5, 88.2), "CORE   72 × 54 mm", 21, BLUE, "middle")
    label(*pt(147.5, 68), "2 × 300   ·   8 mm stack", 16, BLUE, "middle")
    label(*pt(185, 122), "MAIN   142 × 92 mm", 19, TEAL, "middle")
    line(*pt(203, 49), *pt(38, 49), TEAL, 4)
    for d in (46, 52):
        line(*pt(38, 49), *pt(44, d), TEAL, 4)
    label(*pt(155, 52), "Air path above supply", 17, TEAL, "middle")
    label(*pt(39, 57), "Exhaust", 16, AMBER, "middle")
    label(*pt(214, 47), "Intake", 16, TEAL, "middle")
    label(
        75,
        851,
        "Front rim    /    X increases rightward. Depth increases toward the rear.",
        19,
        MUTED,
    )
    label(
        75,
        900,
        "The two audio carriers have 5.70 mm between facing board surfaces.",
        21,
    )
    label(
        75,
        935,
        "The connector tails reduce the smallest nominal gap to 1.80 mm before solder.",
        19,
        MUTED,
    )
    label(
        75,
        987,
        "Sizing study only   ·   Check cables, supports, solder, rack airflow and tolerances.",
        18,
        AMBER,
    )
    label(1090, 193, "LEFT SIDE    /    Front at right", 21)

    # 2.8 pixels per mm. Fan holes belong to the bracket, clear of the case seam.
    def side(d, y):
        return 1096 + 2.8 * (140 - d), 454 - 2.8 * y

    rect(1096, 230, 392, 224, "#fff", INK, 10)
    line(*side(0, 40), *side(140, 40), "#aabbc3")
    for y in VENT_Y:
        rect(*side(FAN_D + 18, y + 1.5), 100.8, 8.4, "#cad8df", "none", 4)
    rect(*side(FAN_D + 20, FAN_Y + 20), 112, 112, "none", AMBER, 8)
    for d in (-16, 16):
        for y in (-16, 16):
            circle(*side(FAN_D + d, FAN_Y + y), 5, "#fff", AMBER)
    x, y = side(FAN_D, FAN_Y)
    line(x, y, 1488, y, AMBER)
    line(x, y, x, 454, AMBER)
    circle(x, y, 4, AMBER)
    label(1433, y - 10, f"{FAN_D} mm", 16, AMBER, "middle")
    label(x + 10, 409, f"{FAN_Y} mm", 16, AMBER)
    label(1090, 486, "40 mm frame   ·   32 mm fixing pitch", 18, MUTED)
    label(1090, 522, "Use an internal bracket across the seam.", 17, MUTED)
    label(1090, 590, "SPACE ABOVE MAIN PCB", 22)
    label(1090, 623, "Before cables, tolerance or service gaps", 17, MUTED)
    for i, (caption, y) in enumerate(
        [
            ("Service zone", geo["serviceSpace"][5]),
            ("Under lid", height),
            ("Under logo", height - geo["lidMark"]["depth"]),
        ]
    ):
        gap = y - main[-1]
        yy = 669 + 51 * i
        label(1090, yy, caption, 18)
        rect(1253, yy - 13, 140, 12, "#dbe5e9", "none", 4)
        rect(1253, yy - 13, 140 * gap / 67, 12, TEAL, "none", 4)
        label(1502, yy, f"{gap:.2f} mm", 17, MUTED, "end")
    label(1090, 875, "POWER BAY   /   OPEN CARRIER", 17, AMBER)
    label(1090, 909, "5 mm to the rear service zone.", 18, INK)
    label(1090, 941, "Electrical and thermal review pending.", 17, MUTED)
    label(1090, 975, "Front I/O groups several stacked boards.", 16, MUTED)
    out.append("</svg>")
    (HERE / "assets/board-plan.svg").write_text(
        "\n".join(out) + "\n", encoding="utf8", newline="\n"
    )


if __name__ == "__main__":
    draw()
