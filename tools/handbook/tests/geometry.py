# SPDX-License-Identifier: MIT
"""Check the geometry of every embedded Mermaid flowchart, even in folded sections."""

import base64
import itertools
import json
import re
import xml.etree.ElementTree as ET
from pathlib import Path


def center(el):
    x, y = re.fullmatch(
        r"translate\(([-\d.]+),\s*([-\d.]+)\)", el.get("transform")
    ).groups()
    return float(x), float(y)


def box(el):
    cx, cy = center(el)
    rect = el.find("{*}rect")
    x, y = float(rect.get("width")) / 2, float(rect.get("height")) / 2
    return (cx - x, cy - y, cx + x, cy + y)


def hit(a, b, tolerance=0.1):
    return (
        max(a[0], b[0]) <= min(a[2], b[2]) + tolerance
        and max(a[1], b[1]) <= min(a[3], b[3]) + tolerance
    )


def segments(edge):
    # Accept only the absolute, orthogonal commands the offline renderer emits.
    path = edge.get("d")
    assert re.fullmatch(r"M[\d.]+,[\d.]+(?:[VH][\d.]+)+", path), path
    x, y = map(float, re.match(r"M([\d.]+),([\d.]+)", path).groups())
    for op, number in re.findall(r"([VH])([\d.]+)", path):
        a, b = (x, float(number)) if op == "V" else (float(number), y)
        if abs(x - a) + abs(y - b) > 0.01:
            yield (min(x, a), min(y, b), max(x, a), max(y, b))
        x, y = a, b


def diagram(svg):
    root = ET.fromstring(svg)
    w, h = float(root.get("width")), float(root.get("height"))
    nodes = {
        el.get("id").split("-")[1]: box(el)
        for el in root.findall(".//{*}g")
        if el.get("class", "").startswith("node ")
    }
    edges = {
        el.get("id"): list(segments(el))
        for el in root.findall(".//{*}path")
        if el.get("data-edge") == "true"
    }
    assert 2 <= len(nodes) <= 8 and edges, "Use one small path per view"
    assert w <= 425 and h <= 510, ("drawing size", w, h)
    for a, b in itertools.combinations(nodes, 2):
        assert not hit(nodes[a], nodes[b]), ("overlapping nodes", a, b)
    for name, parts in edges.items():
        assert parts and len(parts) <= 3, (name, parts)
        _, start, end, _ = name.split("_")
        for region in parts:
            for ident, bounds in nodes.items():
                assert not hit(region, bounds, -0.01), ("line enters node", name, ident)
        assert hit(parts[0], nodes[start], 5.1) and hit(parts[-1], nodes[end], 5.1), (
            "detached arrow",
            name,
        )
    for a, b in itertools.combinations(edges, 2):
        for one, two in itertools.product(edges[a], edges[b]):
            assert not hit(one, two), ("crossing or shared segment", a, b, one, two)
    captions = []
    for label in root.findall(".//{*}g[@class='edgeLabel']"):
        if not "".join(label.itertext()).strip():
            continue
        block = label.find("{*}g")
        owner = block.get("data-id")
        mask = block.find(".//{*}rect[@class='background']")
        assert mask is not None and "opacity:1" in mask.get("style", ""), (
            "transparent caption",
            owner,
        )
        cx, cy = center(label)
        ww, hh = float(mask.get("width")) / 2, float(mask.get("height")) / 2
        area = (cx - ww, cy - hh, cx + ww, cy + hh)
        assert 0 <= area[0] and area[2] <= w and 0 <= area[1] and area[3] <= h, (
            "caption clipped",
            owner,
            area,
        )
        assert any(hit(area, part) for part in edges[owner]), (
            "detached caption",
            owner,
        )
        assert not any(hit(area, other) for other in captions), (
            "overlapping captions",
            owner,
        )
        captions.append(area)
        assert not any(hit(area, node) for node in nodes.values()), (
            "caption overlaps node",
            owner,
        )
        assert not any(
            hit(area, part) for e in edges if e != owner for part in edges[e]
        ), ("caption over crossing", owner)
    return w, h, len(edges)


def verify(book):
    text = book.read_text(encoding="utf8")

    def data(name):
        return json.loads(
            re.search(f'<script id="{name}" type="application/json">([^<]+)', text)[1]
        )

    diagrams = data("diagrams")
    names = {
        v["key"]: v["name"]
        for p in data("pages").values()
        for v in p.get("figures", [])
    }
    assert names.keys() == diagrams.keys()
    sizes = []
    issues = []
    for key, value in diagrams.items():
        try:
            sizes.append(diagram(base64.b64decode(value["data"])))
        except AssertionError as err:
            issues.append((names[key], str(err)))
    assert not issues, issues
    print(
        "PASS",
        len(sizes),
        "diagrams,",
        sum(v[2] for v in sizes),
        "orthogonal arrows, no crossings. Max width",
        round(max(v[0] for v in sizes)),
    )


if __name__ == "__main__":
    verify(Path(__file__).resolve().parents[3] / "DOCUMENTATION.html")
