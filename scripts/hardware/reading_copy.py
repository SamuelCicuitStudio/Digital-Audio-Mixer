# SPDX-License-Identifier: MIT
"""Build an indexed reading copy from TraceForge's complete KiCad exports.

Never edit any source PDF. Compare the manufacturer's order codes, values and
the partition of physical pads on the two sheets before eliding a channel.
External routing and the per-instance BOM remain in the native handoff.
"""
import argparse
import json
import re
import xml.etree.ElementTree as ET
from collections import defaultdict
from pathlib import Path


def compare_channels(folder, report):
    root = ET.parse(folder / "netlist.xml")
    parts = {p.get("ref"): p for p in root.findall("./components/comp")}
    wires = {}
    for net in root.findall("./nets/net"):
        for node in net.findall("node"):
            key = node.get("ref"), node.get("pin")
            if key in wires:
                raise ValueError(f"Repeated terminal {key}")
            wires[key] = net.get("code")
    blocks = {b["id"]: b["references"] for b in report["blocks"]}
    sheets = {p["id"]: p for p in report["sheets"]}

    def key(ref):
        m = re.fullmatch(r"([A-Z]+)([0-9]+)", ref)
        return m[1], int(m[2])

    def signature(channel):
        sequence = {}
        inventory = []
        base = 100 + channel * 10
        for label, offsets in [("Flex", (0, 1, 2, 3, 6)), ("Aux", (4, 5, 200))]:
            page = label + f"{channel:02}"
            owners = [f"U{base+i}" for i in offsets]
            assert set(owners) == set(sheets[page]["positions"])
            members = {r for r, p in parts.items()
                       if p.find("sheetpath").get("names").endswith("/"+page+"/")}
            listed = [r for owner in owners for r in sorted(blocks[owner], key=key)]
            assert set(listed) == members and len(listed) == len(members), page
            for ref in listed:
                assert ref not in sequence
                sequence[ref] = len(sequence)
                part = parts[ref]
                fields = tuple(part.findtext(f"fields/field[@name='{f}']") for f in
                               ("Manufacturer", "MPN", "Voltage", "Tolerance", "Power"))
                inventory.append((label, key(ref)[0], fields, part.findtext("value"),
                                  part.findtext("footprint")))
        groups = defaultdict(set)
        for (ref, pin), code in wires.items():
            if ref in sequence:
                groups[code].add((sequence[ref], pin))
        assert {i for pts in groups.values() for i, _ in pts} == set(sequence.values())
        return inventory, {frozenset(pts) for pts in groups.values()}

    reference = signature(1)
    for n in range(2, 13):
        candidate = signature(n)
        for i, label in enumerate(("inventory", "pad groups")):
            if candidate[i] != reference[i]:
                raise ValueError(f"FLEX {n:02} differs in {label}. Keep all native pages.")
    return len(reference[0]), sum(map(len, reference[1]))


def build(studio):
    import fitz
    folder = studio / "MAIN"
    report = json.loads((folder / "report.json").read_text(encoding="utf8"))
    count, pins = compare_channels(folder, report)
    print(f"12 equivalent channel pairs, {count} parts and {pins} pad assignments per pair")
    pages = report["sheets"]
    native = {p["id"]: i+1 for i,p in enumerate(pages)}
    keep = [i for i,p in enumerate(pages)
            if not re.fullmatch(r"(Flex|Aux)(0[2-9]|1[0-2])", p["id"])]
    assert len(pages) - len(keep) == 22
    book = fitz.open()
    front = book.new_page(width=842, height=595)
    ink, pale, teal = (.08,.19,.25), (.92,.96,.96), (.04,.39,.36)
    def text(x, y, line, size=11, color=ink, bold=False):
        front.insert_text((x, y), line, fontname="hebo" if bold else "helv",
                          fontsize=size, color=color)
    text(36, 39, "BETTY    /    C1     +     ENGINEERING READING COPY", 11, teal, True)
    text(36, 78, "One channel to review, twelve to trace", 27, ink, True)
    text(36, 106, f"Each pair has {count} matching parts and {pins} matching local pad assignments. Read FLEX 01 and AUX 01 once.")
    text(36, 124, "Use the printed MAIN sheet numbers below in the full KiCad PDF. Use the bookmarks here for the common circuits.")
    text(36, 142, "Only the local circuits are compared. Check each external net, converter slot and cable in the complete handoff.")
    headings = ("FLEX", "Main sheets", "XLR + / -", "P48", "PGA", "ADC / DAC", "Channel", "TRS mux", "Phones")
    xs = (43,106,212,318,395,466,575,658,728)
    for i in range(13):
        y = 181 + i*24
        if not i or i%2:
            front.draw_rect(fitz.Rect(36,y-16,805,y+7), color=None, fill=teal if not i else pale)
        if i:
            a = 40 - (i-1)*6 if i<=6 else 1+(i-7)*6
            b = a-1 if i<=6 else a+1
            row, bank = 101+int(i>6), int(i>8)
            values = (f"{i:02}", f"{native[f'Flex{i:02}']}  /  {native[f'Aux{i:02}']}",
                      f"J{row}   {a} / {b}", f"U{107+i*10}", f"U{103+i*10}",
                      f"U{30+bank} / U{32+bank}", str(i-8*bank), f"U{303+10*i}", f"U{302+i*10}")
        else:
            values = headings
        for x, field in zip(xs, values, strict=True):
            text(x,y,field,10,(1,1,1) if not i else ink,not i)
    text(36, 511, "Power review", 13, teal, True)
    text(36, 531, "Single switched IEC inlet to the purchased RPS. Follow W09 to J109. Pages 31-33 separate Main from the engineer cue.")
    text(36, 551, "Unpowered review only. Keep USB power links D14 and U86 on hold. Use the complete project for wiring and parts.", 11, (.51,.26,.03), True)
    toc = [[1, "Channel reference", 1], [1, "RPS / purchased module and W09", 2]]
    with fitz.open(studio / "RPS/handoff/BETTY-RPS.pdf") as module:
        assert len(module) == 1
        book.insert_pdf(module, links=False)
    with fitz.open(folder / "handoff/BETTY-MAIN.pdf") as src:
        assert len(src)==len(pages)
        for i in keep:
            p = pages[i]
            book.insert_pdf(src, from_page=i, to_page=i, links=False, final=int(i == keep[-1]))
            level = 1 if p["id"] == "BETTY-MAIN" else 2 if p.get("overview") else 3
            toc.append([level, f'{i+1:02}   {p["title"]}', len(book)])
    book.set_toc(toc)
    book.set_metadata({"title":"BETTY C1 | Channel reference and power review"})
    dest = studio / "MAIN/review/channel-reference.pdf"
    dest.parent.mkdir(parents=True,exist_ok=True)
    book.save(dest, garbage=1, deflate=True)
    book.close()
    with fitz.open(dest) as saved:
        assert len(saved) == len(keep)+2 == len(saved.get_toc())
        print(dest, len(saved), "pages with bookmarks")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("studio", nargs="?", type=Path, default=(Path(__file__).resolve().parents[2] / "hardware") / "studio")
    build(parser.parse_args().studio)

