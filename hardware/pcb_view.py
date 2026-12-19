# SPDX-License-Identifier: MIT
"""Build an offline placement index from saved KiCad geometry and pad nets."""
import json
from pathlib import Path
import sys

import pcbnew as k
from pcb import STACK, Study


def data(directory, name):
    board = Study(directory / name, name)
    native = k.LoadBoard(str(board.output))
    code, gaps, roles = STACK[board.layers]
    report = json.loads((directory / name / "report.json").read_text(encoding="utf-8"))
    traces = {pin for path in report["signalPaths"] for pin in path["pins"]}

    def xy(point):
        return [round(k.ToMM(point.x) - board.x, 4), round(k.ToMM(point.y) - board.y, 4)]

    items = []
    for part in native.GetFootprints():
        ref = part.GetReference()
        box = part.GetBoundingBox(False, False)
        outline = [*xy(box.GetPosition()), k.ToMM(box.GetWidth()), k.ToMM(box.GetHeight())]
        pads = []
        for pad in part.Pads():
            size = pad.GetSize()
            drill = pad.GetDrillSize()
            pads.append([pad.GetNumber(), *xy(pad.GetPosition()), k.ToMM(size.x), k.ToMM(size.y),
                         pad.GetOrientationDegrees(), k.ToMM(drill.x), k.ToMM(drill.y),
                         pad.GetNetname(), pad.GetShape() in (k.PAD_SHAPE_CIRCLE, k.PAD_SHAPE_OVAL),
                         ref+"."+pad.GetNumber() in traces])
        items.append(dict(ref=ref, part=part.GetFieldText("MPN") if ref in board.parts else part.GetValue(),
                          origin=xy(part.GetPosition()), angle=part.GetOrientationDegrees(),
                          face="B" if part.GetLayer()==k.B_Cu else "F", fixed=part.IsLocked(),
                          box=outline, pads=pads))
    items.sort(key=lambda f: (f["ref"][0], len(f["ref"]), f["ref"]))
    # KiCad sorts the drawing records on save. Walk the closed contour.
    remaining = []
    for d in native.GetDrawings():
        if d.GetLayer() != k.Edge_Cuts:
            continue
        a,b = xy(d.GetStart()), xy(d.GetEnd())
        if d.GetShape()==k.SHAPE_T_RECT:
            c, e = [b[0],a[1]], [a[0],b[1]]
            remaining.extend([[a,c],[c,b],[b,e],[e,a]])
        else:
            assert d.GetShape()==k.SHAPE_T_SEGMENT
            remaining.append([a,b])
    edges = [remaining.pop()]
    while remaining:
        last = edges[-1][1]
        segment, = [pair for pair in remaining if last in pair]
        remaining.remove(segment)
        edges.append(segment if segment[0] == last else segment[::-1])
    assert edges[-1][1] == edges[0][0]
    area = abs(sum(x*v-y*u for (x,y),(u,v) in edges))/2
    assert abs(area - board.w*board.h + (16*5.6 if name == "MAIN" else 0)) < .001
    return dict(w=board.w,h=board.h,code=code,gaps=gaps,layers=board.layers,roles=roles,
                edges=edges,items=items, total=len(board.parts))


def export(directory):
    boards = {n: data(directory, n) for n in ("MAIN","TOP","BOT","NET","USB","HP")}
    template = Path(__file__).with_name("placement.template").read_text(encoding="utf8")
    payload = json.dumps(boards, separators=(",", ":")).replace("<", r"\u003c")
    (directory/"placement.html").write_text(template.replace("@@DATA@@",payload),
                                            encoding="utf8", newline="\n")


if __name__ == "__main__":
    export(Path(sys.argv[1]))
