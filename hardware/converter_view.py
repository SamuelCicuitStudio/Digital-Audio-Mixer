# SPDX-License-Identifier: MIT
"""Place each converter with all of its local circuitry in one Studio block."""
from collections import defaultdict

PARTS = ("CS5308P-DN", "CS4308P-DN")


def absorb(tree, owner, members):
    by_id = {block["id"]: block for block in tree["blocks"]}
    target = by_id[owner]
    model = target["model"]
    target["renderer"] = "circuit"
    # A local net retains its name and all terminals inside the new block.
    # Only the explicit interfaces between blocks change.
    for member in members:
        sub = by_id[member]["model"]
        assert not sub.get("devices")
        model["components"].extend(sub["components"])
        for k in ("power_nets", "ground_nets", "signal_nets"):
            assert set(sub[k]) <= set(model[k]), (member, k)
    for net, endpoints in list(tree["links"].items()):
        for member in members:
            if member in endpoints:
                assert owner in endpoints and endpoints[member] == "passive"
                del endpoints[member]
        if len(endpoints) == 1 and owner in endpoints:
            del tree["links"][net]
    tree["blocks"] = [b for b in tree["blocks"] if b["id"] not in members]
    for group in list(tree["policy"]["domains"].values()) + [p["blocks"] for p in tree["sheets"]]:
        group[:] = [u for u in group if u not in members]


def organize(tree):
    for page in tree["sheets"]:
        if page["id"] in ("Capture0", "Capture1", "Playback0", "Playback1"):
            owner, *support = page["blocks"]
            assert owner in ("U30", "U31", "U32", "U33")
            absorb(tree, owner, support)


def render(model, work):
    from studio import functional, connections
    from studio.folio import mm, pt

    dev, = model["devices"]
    ref = dev["reference"]
    adc = dev["part"] == PARTS[0]
    project, bank, missing = functional.begin(model, work)
    by_name = defaultdict(list)
    caps = defaultdict(list)
    feeds = {}
    used, art = [], []
    for pin in dev["pins"]:
        by_name[pin["name"]].append(pin["number"])
    project.recipe["polarized"] = []
    for c in model["components"]:
        a, b = c["between"]
        if c["kind"] == "R":
            assert a == "3V3_A"
            feeds[b] = c["ref"]
        else:
            assert b == "GND"
            caps[a].append(c)
            if c["kind"] == "CP":
                project.recipe["polarized"].append(c["ref"])

    def edge(names, side, y):
        numbers = [n for name in names.split() for n in by_name[name]]
        net, = {project.pins[ref][n][1] for n in numbers}
        used.extend(numbers)
        x = bank.edge(ref, (numbers, net, None, None, None), side, 13*side, y, art)
        if side < 0 and net and net != "GND":
            bank.wire(x,y,x-12,y)
            bank.label(x-12,y,net,1)
        if net and len(numbers)>1:
            for i in range(1, len(numbers)-1):
                tee(x, y+3*i)
        return x, net

    def tee(x, y):
        connections.tap(bank.items, (mm(x),mm(y)), ref)

    # One edge reads from the balanced pairs down to timing and SPI.
    direction = "IN" if adc else "OUT"
    for i in range(8):
        for j, leg in enumerate("PN"):
            edge(f"{direction}{i+1}{leg}", -1, 3 + i*8 + j*4 + (i//4))
    for i, name in enumerate(["MCLK","BCLK","FS","DOUT1" if adc else "DIN1",
                              "SCK","SDI","SDO","CS_N","RST_N"]):
        edge(name, -1, 69 + i*4 + (i//4))
    ground = "AGND DGND CFG5 FN1 FN2 EP" if adc else "AGND DGND CFG5 FN EP"
    gx, net = edge(ground, -1, 107)
    bank.wire(gx,107,gx-5,107)
    bank.wire(gx-5,107,gx-5,110)
    bank.power(gx-5,110,net)

    def row(names, y, first, *, supply=False, spacing=12):
        start, net = edge(names, 1, y)
        if supply:
            bank.wire(start,y,22,y)
            bank.wire(22,y,22,y-2)
            bank.power(22,y-2,net)
            tee(22,y)
            start = 22
        else:
            if "_MID" not in net:
                bank.label(start+2,y,net,1)
        parts = sorted(caps[net], key=lambda p:p["fields"].get("Bypass target",""))
        assert parts
        for i, c in enumerate(parts):
            x = first + spacing*i
            bank.wire(start,y,x,y)
            bank.wire(x,y,x,y+4)
            other, u, v = bank.two(c["ref"], net, x,y+4,0,1)
            bank.wire(u,v,u,v+2)
            bank.power(u,v+2,other)
            if i+1 < len(parts) or net in feeds:
                tee(x,y)
            if target := c["fields"].get("Bypass target"):
                bank.note(x-1,y-1,target)
            start = x
        if "_MID" in net:
            bank.wire(start,y,start+14,y)
            bank.label(start+14,y,net,-1)
            tee(start,y)
        if net in feeds:
            # Feed the filtered pin through its own 1R, with the polarized
            # reservoir last so the full ESR and ripple fields fit.
            bank.wire(start,y,start+19,y)
            rail, u, v = bank.two(feeds[net],net,start+19,y,1,0)
            bank.wire(u,v,u+3,v)
            bank.wire(u+3,v,u+3,v-2)
            bank.power(u+3,v-2,rail)

    row("LDOD VDD", 4, 48)
    row("LDOA", 10, 30)
    bank.note(57,9,"Local LDO bypass")
    bank.note(57,13,"LDOD feeds VDD.")
    for i, name in enumerate(["CFG2","CFG3","CFG4"]):
        edge(name,1,16+i*3)
    for i in range(3):
        edge(("DOUT" if adc else "DIN")+str(i+2),1,34+3*i)
    if adc:
        row("FP1",29,26,spacing=9)
        row("FP2",50,26,spacing=9)
        row("MID1",68,30)
        row("MID2",85,30)
    else:
        edge("NC",1,46)
        row("MID",30,30)
        bank.note(42,38,"MID biases the drivers.")
        row("VIO",61,32,supply=True)
        bank.note(43,64,"Digital I/O at 1V8.")
    if adc:
        # Reserve separate rows for the digital and analog pin groups.
        row("VIO",102,32,supply=True)
        row("AV1 AV2 CFG1",120,30,supply=True,spacing=10)
    else:
        row("AV1 AV2 CFG1 FP",86,30,supply=True,spacing=9)
        bank.note(23,106,"Group bypass parts by AV pad.")
        bank.note(23,110,"Keep returns local.")
    depth = 130 if adc else 129
    lib = "Studio_Analog:"+dev["part"]
    art.append(f"(rectangle(start {pt(-10,0)})(end {pt(10,-depth)})(stroke(width 0.254)(type default))(fill(type background)))")
    project.unit(lib,ref,1,"".join(art))
    bank.stamp(ref,lib,0,0,used,fy=-5)
    bank.limit(-10,0,20,depth)
    return functional.finish(model,work,bank,missing)
