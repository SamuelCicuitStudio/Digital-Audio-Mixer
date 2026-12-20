# SPDX-License-Identifier: MIT
"""BETTY adapters. Studio remains responsible for compilation, placement and export."""
import shutil
import os
import hashlib
import json
from pathlib import Path

from sexpdata import Symbol
from studio import author, connectors, connections, headers, project
from studio.__main__ import main

BASE = Path(__file__).resolve().parent
STOCK = connectors._draw
IDENTITY = connectors.identity
DEFINITION = connectors.definition
SIGNATURE = connectors.signature
FRONT = "Connector:BETTY_NE8FBH"
HANDOFF = author.create_handoff
EXPOSED = connections.exposed
SIDE = headers._side
HEADER_BEGIN = headers.begin
WRITE = project.k.write
GALLERY = project.gallery


def defer_main_plots(html):
    # The 58 SVG files total 97 MB. Keep the physical aspect ratio even
    # before the browser loads a sheet, so off-screen pin jumps stay precise.
    return html.replace('<img src="svg/BETTY-MAIN',
                        '<img loading="lazy" decoding="async" style="aspect-ratio:var(--paper-ratio)" src="svg/BETTY-MAIN'
                        ).replace('naturalWidth||1;', 'naturalWidth||1/parseFloat(getComputedStyle(canvas).getPropertyValue("--paper-ratio"))||1;')


def gallery(result, overlays=None):
    html = GALLERY(result, overlays)
    if result.get("root") == "BETTY-MAIN.kicad_sch":
        return defer_main_plots(html)
    return html


def layout_sheet(path, doc):
    """Apply the reviewed W02 drawing before Studio checks and exports this sheet."""
    if path.name == "Front_R_Cable.kicad_sch":
        k = project.k
        layout = json.loads((BASE/"source/W02-layout.json").read_text(encoding="utf8"))

        def xy(x, y):
            return [round(n * layout["grid_mm"], 4) for n in (x, y)]

        # Capture geometry only. Symbols, terminal assignments, electrical
        # identities and the hierarchy always come from the Studio design.
        ports = {name: xy(x, y) for name, x, y in layout["ports"]}
        labels = k.children(doc, "hierarchical_label")
        if sorted(n[1] for n in labels) != sorted(ports):
            raise ValueError("Review W02 layout against the new cable pinout")
        for label in labels:
            k.get(label, "at")[1:3] = ports[label[1]]
        rail, = [n for n in k.children(doc, "symbol")
                 if k.props(n).get("Value") == "3V3" and k.get(n, "at")[1:3] == xy(201, 78)]
        dst = xy(*layout["rail_3V3"])
        for obj in k.children(rail, "property") + [rail]:
            at = k.get(obj, "at")
            if at:
                at[1:3] = [round(z + d - s, 4) for z, d, s in zip(at[1:3], dst, xy(201, 78))]
        doc[:] = [n for n in doc if k.tag(n) != "wire"]
        for i, (x, y, u, v) in enumerate(layout["wires"]):
            doc.append(k.wire(xy(x,y), xy(u,v), f"W02-{i}"))
        k.split_taps(doc)
    return WRITE(path, doc)


def header_begin(model, work):
    project, bank, missing = HEADER_BEGIN(model, work)
    jumpers = set()
    for item in model.get("components", ()):
        if item["fields"].get("MPN") == "RC0603JR-070RL":
            ref = item["ref"]
            # Keep the catalogue fields and add both actual jumper limits.
            assert item["value"] == "0R" and item["fields"]["Current"]
            project.visible[ref].extend(["Current","Resistance limit"])
            jumpers.add(ref)
    if jumpers:
        # Leave space between the end of a seven-line jumper stack, its
        # return/supply glyph and the next contact's horizontal wire.
        default = bank.depth
        def depth(net,steps):
            high, low = default(net,steps)
            for step in steps:
                for ref in jumpers.intersection(step if isinstance(step,list) else [step]):
                    reach = len(project.visible[ref]) + 11
                    if any(n in project.ground for _,n in project.pins[ref].values()):
                        low = max(low,reach)
                    else:
                        high = max(high,reach)
            return high,low
        bank.depth = depth
    if "J104" in project.pins:
        # Keep the full jumper ratings clear of the W04 reference rail glyph.
        rail, request = bank.power, bank.depth
        def separate(x,y,net):
            d = 4 if net in project.ground else -4
            bank.wire(x,y,x,y+d)
            rail(x,y+d,net)
        def clearance(net,steps):
            high,low = request(net,steps)
            return (high+4,low+4) if steps else (high,low)
        bank.power,bank.depth = separate,clearance
    return project, bank, missing


def row_pitch(bank, ref, contacts, paths, sign, pin_x, opened, pairs, bridges, ports, matched=False):
    # The long FFC has no local support components. Let the separate Studio
    # port pass set the outer label pitch instead of expanding the row twice.
    if len(contacts) >= 40 and ref in ("J8", "J101", "J102") and not any(paths.values()):
        ports = {}
    if len(contacts) == 9 and ref in ("J1","J2") and not any(paths.values()):
        if all((bank.p.pins[ref][n][1] or "").startswith("NET_") for n,y in contacts):
            ports = {}
            matched = True
            if ref == "J2":
                # The shielded jack's pin 1 starts one row below the
                # header's. Reserve that 2.54 mm above the header as well.
                stamp = bank.stamp
                def align(part, *args, **kwargs):
                    if part == ref:
                        kwargs["fy"] -= 2
                    return stamp(part, *args, **kwargs)
                bank.stamp = align
    return SIDE(bank, ref, contacts, paths, sign, pin_x, opened, pairs, bridges, ports, matched)


def endpoints(doc, net, sign, ink):
    offered = EXPOSED(doc, net, sign, ink)
    # The differential microphone pair changes rows between the direction
    # switch and PGA. Keep P and N together instead of sending only N around
    # three frames and leaving P as a label.
    if net.startswith("F") and net.endswith(("_MIC_P","_MIC_N")):
        return []
    return offered


def identity(dev):
    if dev.get("reference") == "J1" and dev.get("part") == "NE8FBH-M-Gb":
        return FRONT
    return IDENTITY(dev)


def signature(dev):
    stamp = SIGNATURE(dev)
    import converter_view
    import fabric_view
    if dev.get("part") == fabric_view.DEVICE:
        stamp = (stamp or "") + hashlib.sha256((BASE/"fabric_view.py").read_bytes() + (BASE/"local_power.py").read_bytes()).hexdigest()
    if dev.get("part") in converter_view.PARTS:
        stamp = (stamp or "") + hashlib.sha256((BASE/"converter_view.py").read_bytes() + (BASE/"local_power.py").read_bytes()).hexdigest()
    if dev.get("part") == "DP83867IRRGZR":
        stamp = (stamp or "") + hashlib.sha256((BASE/"phy_view.py").read_bytes() + (BASE/"local_power.py").read_bytes()).hexdigest()
    if dev.get("reference") in ("J103","J104"):
        stamp = (stamp or "") + hashlib.sha256(Path(__file__).read_bytes()).hexdigest()
    if dev.get("part") in ("NE8FBH-M-Gb","B9B-ZR") and dev["reference"] in ("J1","J2"):
        stamp = (stamp or "") + hashlib.sha256(Path(__file__).read_bytes()).hexdigest()
    if dev.get("part") in ("PGA2500IDBR","SN74LVC125APWR","OPA1652AIDR"):
        stamp = (stamp or "") + hashlib.sha256((BASE/"analog_view.py").read_bytes()).hexdigest()
    return stamp


def definition(name):
    if name != FRONT:
        return DEFINITION(name)
    # Derive a nine-exit variant of the KiCad 8P8C connector for the NET
    # carrier. The shell pin has a dedicated row facing its W05 contact.
    lib = DEFINITION("Connector:RJ45_Shielded")
    art, unit = connectors.k.children(lib, "symbol")
    border, = connectors.k.children(art, "rectangle")
    shield, = (p for p in connectors.k.children(unit, "pin")
               if connectors.k.get(p,"number")[1] == "SH")
    connectors.k.get(border, "start")[2] = 15.24
    connectors.k.get(shield, "at")[1:4] = [10.16,12.7,180]
    return lib


def facing(bank, model, chosen, ident, unit, anchors, dev, paths):
    # Reflect the jack art and terminals together to read 1..8 downwards
    # facing W05. Never remap a numbered contact.
    if chosen != FRONT:
        return STOCK(bank, model, chosen, ident, unit, anchors, dev, paths)
    flipped = {(x, -y, (-angle) % 360): pads for (x,y,angle),pads in anchors.items()}
    result = STOCK(bank, model, chosen, ident, unit, flipped, dev, paths)
    item = bank.items[-1]
    assert str(item[0]) == "symbol" and not result["mirrored"]
    item.insert(3, connectors.k.node("mirror", Symbol("x")))
    return result


def handoff(out, *args, **kwargs):
    # ERC must see the same local footprint library as the board editor.
    names = set()
    for file in out.glob("*.kicad_sch"):
        content = file.read_text(encoding="utf-8")
        for land in (BASE/"source/BETTY.pretty").glob("*.kicad_mod"):
            if '"BETTY:' + land.stem + '"' in content:
                names.add(land)
    if names:
        lib = out/"BETTY.pretty"
        lib.mkdir(exist_ok=True)
        for land in names:
            shutil.copyfile(land, lib/land.name)
        (out/"fp-lib-table").write_text(
            '(fp_lib_table (version 7)\n  (lib (name "BETTY")(type "KiCad")'
            '(uri "$' '{KIPRJMOD}/BETTY.pretty")(options "")(descr "BETTY C1 proposal")))\n', encoding="utf-8")
    return HANDOFF(out, *args, **kwargs)


def install():
    from studio import sections
    native_reflow = sections.reflow

    def keep_design_notes(block, width):
        # Studio's optional frame reflow formats only CALC and PCB lines.
        # Retain the original measured text when a frame includes design notes.
        reading = getattr(block, "report", {}).get("reading", {})
        if any(n["kind"] not in ("calculation", "pcb") for n in reading.get("notes", [])):
            return block
        return native_reflow(block, width)

    sections.reflow = keep_design_notes
    project.k.write = layout_sheet
    project.gallery = gallery
    author.DEFAULT_CACHE = BASE.parent/"fpga/build/c2/cache2"
    import analog_view
    import local_power
    import phy_view
    import overview
    overview.tf.draw = overview.draw
    analog_view.install()
    phy_view.install()
    local_power.install()
    headers._side = row_pitch
    headers.begin = header_begin
    connectors.identity, connectors.definition = identity, definition
    connectors.signature = signature
    import detail_view
    detail_view.install()
    project.exposed = connections.exposed = endpoints
    connectors._draw = facing
    author.create_handoff = handoff
    # The Studio engine workers use their own compiler path.
    os.environ["PYTHONPATH"] = str(Path(connectors.__file__).resolve().parents[2]/".venv"/"Lib"/"site-packages")


if __name__ == "__main__":
    install()
    raise SystemExit(main())
