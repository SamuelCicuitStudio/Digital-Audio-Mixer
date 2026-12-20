# SPDX-License-Identifier: MIT
"""Partition only passive supply banks. Maintain the original components and rails."""
from collections import defaultdict
import csv


def organize(tree, path):
    pins = {}
    index = []
    for block in tree["blocks"]:
        model = block["model"]
        for dev in model.get("devices", []):
            # Keep the two differential legs in the same order across the
            # switch chain. Repeated contacts of a section share a wire.
            gate = dev["part"] == "SN74LVC125APWR" and dev["reference"] != "U76"
            if dev["part"] in ("TMUX7412FRRPR", "PGA2500IDBR") or gate:
                if dev["part"] == "TMUX7412FRRPR":
                    first = dev["reference"].endswith("0") or dev["reference"] == "U242"
                    left = [11,1,12,9,4,3,17] if first else [11,1,9,4,12,3,17]
                    right = [2,16,8,13,5,15,14,7,6,10]
                elif gate:
                    left = [14,2,5,9,12,7]
                    right = [1,4,10,13,3,6,8,11]
                else:
                    left = [18,19,27,26,10,11,12,13,24,23,22,21,5,6,7,8,25,28]
                    right = [15,20,14,9,1,2,3,4,17,16]
                for terminal in dev["pins"]:
                    n = int(terminal["number"])
                    terminal["side"] = "Left" if n in left else "Right"
                    terminal["order"] = (left if n in left else right).index(n)+1
            for p in dev["pins"]:
                pins[dev["reference"]+"."+p["number"]] = p.get("net")
        for part in model["components"]:
            fields = part["fields"]
            target = fields.get("Placement pin") or fields.get("Bypass target") or fields.get("Reference target")
            if not target:
                continue
            rail, ground = part["between"]
            assert target.split(".")[0] in {d["reference"] for d in model["devices"]}, target
            assert pins[target]==rail and ground=="GND", target
            index.append((part["ref"], part["value"], rail, target))
    assert len(index)==236
    pages = tree["sheets"]
    for page in pages:
        if page["id"].startswith("Flex"):
            socket, direction, gate, preamp = page["blocks"]
            # Place both selectors on the first row, then the gain control
            # and its four veto lines on the second. Apply to every channel.
            page.update(ordered=True, blocks=[socket, direction, preamp, gate])
    # Three STM32 regulator capacitors belong with the STM32, not a USB filter sheet.
    for block in tree["blocks"]:
        if block["renderer"] != "passive":
            continue
        nets = block["model"]["signal_nets"]
        if nets == ["VCAP"] or (nets and all(n.startswith("PD_") for n in nets)):
            dest = "U2" if nets == ["VCAP"] else "U5"
            block["title"] = dest+" / "+" ".join(nets)
            src, = (p for p in pages if block["id"] in p["blocks"])
            dst, = (p for p in pages if dest in p["blocks"])
            src["blocks"].remove(block["id"])
            dst["blocks"].append(block["id"])
    tree["sheets"] = [p for p in pages if p["blocks"]]
    with (path/"bypass.csv").open("w",encoding="utf8",newline="") as file:
        writer = csv.writer(file)
        writer.writerow(["capacitor","value","supply","proposed_pin"])
        writer.writerows(sorted(index,key=lambda row:int(row[0][1:])))


def bank_at_pin(bank, ref, start, y, rail, caps, side=1, pitch=9, spacing=17):
    """Two caps per branch, with an extra branch at high-count pins.

    Work in Studio's 1.27 mm grid. The first column clears the power symbol
    and the second leaves room for stacked ratings. Keep both ground symbols
    below their capacitor. Each tagged capacitor still wires to its pin.
    """
    from studio import connections
    from studio.folio import mm

    def tap(x, v):
        connections.tap(bank.items, (mm(x), mm(v)), ref)

    assert 1 <= len(caps) <= 4
    spine = start + 4*side
    upper = y-spacing//2 if len(caps)>2 else y
    bank.wire(start,y,spine,y)
    bank.wire(spine,upper,spine,upper-2)
    bank.power(spine,upper-2,rail)
    if upper != y:
        bank.wire(spine,upper,spine,y)
        bank.wire(spine,y,spine,upper+spacing)
        tap(spine,y)
    tap(spine,upper)
    for i,(part,tag) in enumerate(caps):
        row = upper+(i//2)*spacing
        first = start + side*(8 if len(caps)>2 else 10)
        x = first+side*pitch*(i%2)
        bank.wire(first if i%2 else spine,row,x,row)
        if not i%2 and i+1<len(caps):
            tap(x,row)
        if tag:
            bank.note(x-1 if side>0 else x-7,row-1,tag)
        bank.wire(x,row,x,row+4)
        g,a,b = bank.two(part,rail,x,row+4,0,1,text_side=side)
        bank.wire(a,b,a,b+2)
        bank.power(a,b+2,g)


def install():
    from studio import functional, project, connections
    from studio.folio import mm
    original = project.render

    def draw(spec, base, work):
        if not spec.get("id","").startswith("Bypass_"):
            return original(spec,base,work)
        model = spec["model"]
        p, bank, missing = functional.begin(model,work)
        grouped = defaultdict(list)
        for part in model["components"]:
            grouped[part["between"][0]].append(part)
        y = 0
        for rail, group in grouped.items():
            for start in range(0,len(group),6):
                row = group[start:start+6]
                bank.power(0,y,rail)
                bank.power(0,y+13,"GND")
                for i,component in enumerate(row):
                    target = component["fields"]["Bypass target"]
                    ref = component["ref"]
                    x = 6+i*14
                    bank.wire(x-(14 if i else 6),y,x,y)
                    bank.wire(x-(14 if i else 6),y+13,x,y+13)
                    bank.wire(x,y,x,y+4)
                    g, u,v = bank.two(ref,rail,x,y+4,0,1)
                    assert g == "GND"
                    bank.wire(u,v,u,y+13)
                    bank.note(x-2,y-1,target)
                    if i+1 != len(row):
                        for level in [y,y+13]:
                            connections.tap(bank.items,(mm(x),mm(level)),ref)
                y += 26
        return functional.finish(model,work,bank,missing)
    project.render = draw
