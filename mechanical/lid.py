# SPDX-License-Identifier: MIT
"""Nominal press displacement and colour fill from the approved Betty mark."""

import re
from pathlib import Path
from xml.etree import ElementTree

import cadquery as cq
from population import block

ART = Path(__file__).parent / "labels" / "Betty.svg"


def trace_path(commands, scale):
    tokens = iter(re.findall(r"[a-zA-Z]|-?\d+(?:\.\d+)?", commands))

    def point():
        return (float(next(tokens)) - 90) * scale, (90 - float(next(tokens))) * scale

    path = cq.Workplane("XY")
    for op in tokens:
        if op == "M":
            x, y = point()
            path = path.moveTo(x, y)
        elif op in ("H", "V", "L"):
            if op == "H":
                x = (float(next(tokens)) - 90) * scale
            elif op == "V":
                y = (90 - float(next(tokens))) * scale
            else:
                x, y = point()
            path = path.lineTo(x, y)
        elif op == "C":
            a, b, end = point(), point(), point()
            x, y = end
            path = path.bezier([a, b, end], includeCurrent=True)
        elif op == "Z":
            path = path.close()
        else:
            raise ValueError(f"Unsupported Betty path operation {op}")
    return path


def profiles(scale, height):
    """Build the absolute SVG path and rounded rectangles in a face-up frame."""
    svg = ElementTree.parse(ART).getroot()
    assert svg.get("viewBox") == "0 0 180 180"
    group = svg.find("{*}g")
    for element in group:
        color = element.get("fill", group.attrib["fill"])
        if element.tag.endswith("rect"):
            u, v, w, h, r = (
                float(element.attrib[k]) for k in ("x", "y", "width", "height", "rx")
            )
            x, y = (u + w / 2 - 90) * scale, (90 - v - h / 2) * scale
            if w == 2 * r:
                shape = (
                    cq.Workplane("XY")
                    .center(x, y)
                    .slot2D(h * scale, w * scale, 90)
                    .extrude(height)
                    .val()
                )
            else:
                shape = block(w * scale, h * scale, height, x, y, 0, r * scale)
        else:
            assert element.tag.endswith("path")
            path = trace_path(element.attrib["d"], scale)
            shape = path.extrude(height).val()
        yield shape, color


def press(cover, body, mark):
    """Move both surfaces by the same depth. Tool radii await a forming trial."""
    w, h, d, t = (body[k] for k in ("width", "height", "depth", "wall"))
    depth, scale = mark["depth"], mark["size"] / 180
    assert 0 < mark["fill"] < depth < t

    def place(s):
        return s.rotate((0, 0, 0), (1, 0, 0), -90).translate((w / 2, h - depth, -d / 2))

    tools = [place(s) for s, _ in profiles(scale, depth + 0.1)]
    formed = cover.cut(*tools).fuse(*(s.translate((0, -t, 0)) for s in tools))
    assert len(formed.Solids()) == 1 and formed.isValid()
    assert abs(formed.Volume() - cover.Volume()) < 0.01
    colors = [(place(s), c) for s, c in profiles(scale, mark["fill"])]
    return formed.Solids()[0], colors
