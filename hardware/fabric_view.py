# SPDX-License-Identifier: MIT
"""TraceForge units for the FBG484. External pins face out, ball groups stay local."""
from collections import defaultdict

DEVICE = "XC7A200T-2FBG484I"


def organize(tree):
    from converter_view import absorb
    blocks = {b["id"]:b["model"] for b in tree["blocks"]}
    ram = blocks["U6"]
    assert len(ram["signal_nets"])==12 and all(n.startswith("RAM_") for n in ram["signal_nets"])
    blocks["U1"]["devices"].extend(ram.pop("devices"))
    for n in ram["signal_nets"]:
        assert set(tree["links"][n])=={"U1","U6"}
        del tree["links"][n]
    blocks["U1"].setdefault("_supplyTargets",{}).update(ram.get("_supplyTargets",{}))
    absorb(tree,"U1",["U6"])


def render(model, work):
    from studio import functional, connections
    from studio.folio import mm, pt
    from studio.reading import natural

    dev, ram = model["devices"]
    assert ram["reference"]=="U6"
    ref = dev["reference"]
    assert ref == "U1" and dev["part"] == DEVICE
    project, bank, missing = functional.begin(model,work)
    nets = project.pins[ref]
    supply, groups, targets = defaultdict(list), defaultdict(list), defaultdict(list)
    unused, ground = [], []
    for p in dev["pins"]:
        number = p["number"]
        if p.get("group"):
            groups[p["group"]].append(number)
        elif not p.get("net"):
            unused.append(number)
        elif p["net"] == "GND":
            ground.append(number)
        else:
            assert p["net"] in ("1V0","1V8")
            supply[p["name"]].append(number)
    for cap in model["components"]:
        if not cap["fields"].get("Bypass target","").startswith("U1."):
            continue
        ball = cap["fields"]["Bypass target"].split(".")[1]
        assert nets[ball][1] == cap["between"][0]
        targets[ball].append(cap["ref"])

    ident = "Studio_FPGA:XC7A200T_FBG484"
    units = []
    def section(title, x, y, half, height, rows, local_bus=False):
        shapes, used = [], []
        for side, offset, numbers in rows:
            net, = {nets[n][1] for n in numbers}
            used.extend(numbers)
            u = x + side*(half+4)
            v = y+offset
            start = bank.edge(ref,(numbers,net,None,None,None),side,u,v,shapes,center=x,mid=y,length=4)
            if not net or local_bus:
                continue
            if len(numbers)>1:
                for i in range(1,len(numbers)-1):
                    connections.tap(bank.items,(mm(start),mm(v+i*3)),ref)
            if net not in project.rails:
                bank.wire(start,v,start+side*12,v)
                bank.label(start+side*12,v,net,-side)
                continue
            tap = start + side*5
            bank.wire(start,v,tap,v)
            level = v+(2 if net=="GND" else -2)
            bank.wire(tap,v,tap,level)
            bank.power(tap,level,net)
            local = [(n,c) for n in numbers for c in targets[n]]
            for i,(number,c) in enumerate(local):
                connections.tap(bank.items,(mm(tap),mm(v)),ref)
                bank.wire(tap,v,tap+11,v)
                tap += 11
                bank.note(tap-1,v-1,ref+"."+number)
                bank.wire(tap,v,tap,v+4)
                g,a,b = bank.two(c,net,tap,v+4,0,1)
                bank.wire(a,b,a,b+2)
                bank.power(a,b+2,g)
        shapes.append(f"(rectangle(start {pt(-half,0)})(end {pt(half,-height)})(stroke(width 0.254)(type default))(fill(type background)))")
        units.append((x,y,half,height,used))
        project.unit(ident,ref,len(units),"".join(shapes))
        bank.note(x-half,y-8,title,1.6)

    # Put all functional ports on the two outside edges. Within each MAC,
    # keep each four-bit data bus with its own clock and direction control.
    for i,(key,title) in enumerate([("NET","Front network / U20"),("LA","Link A / U21"),("LB","Link B / U22")]):
        order = ["MDC","MDIO","INT_N","RESET_N","GTX_CLK","TX_CTRL",*[f"TX_D{j}" for j in range(4)],
                 "RX_CLK","RX_CTRL",*[f"RX_D{j}" for j in range(4)]]
        seq = sorted(groups[key],key=lambda n:order.index(nets[n][1][len(key)+1:]))
        section(title,16,10+81*i,16,70,[(-1,4+4*j+(j>=4)+(j>=10),[n]) for j,n in enumerate(seq)])
    for title,keys,y in [
        ("Audio clocks and streams",["ADC","DAC","USB"],10),
        ("Controller and diagnostics",["SUP","DIAG"],71),
        ("Boot and JTAG",["CFG"],120),
        ("Permission and monitoring",["Monitoring"],185)]:
        seq = [n for k in keys for n in sorted(groups[k], key=lambda a:natural(nets[a][1]))]
        pitch = 3 if keys == ["Monitoring"] else 4
        section(title,348,y,16,pitch*len(seq)+2,[(1,3+i*pitch,[n]) for i,n in enumerate(seq)])

    # Grounded straps retain their actual pin names, distinct from NC balls.
    ground.sort(key=lambda n:(nets[n][0]!="GND",natural(n)))
    assert len(ground)==96
    section("Ground returns and straps",76,10,13,147,
            [(-1,3,ground[:48]),(1,3,ground[48:])])
    core = supply["VCCINT"]
    sections = [core[:3],core[3:9],core[9:],supply["VCCBRAM"],supply["VCCAUX"][:3],
                supply["VCCAUX"][3:],supply["VCCADC_0"]]
    section("Core, RAM, auxiliary and ADC",129,10,10,137,
            [(1,5+19*i,row) for i,row in enumerate(sections)])
    banks = ["VCCO_0","VCCO_13","VCCO_14","VCCO_15","VCCO_16","VCCO_34","VCCO_35"]
    section("1V8 / I/O banks",252,10,10,137,
            [(1,5+19*i,supply[key]) for i,key in enumerate(banks)] + [(1,16,supply["M0_0"])])
    bank.note(117,151,"Ball tags identify the proposed local capacitor positions.")
    bank.note(117,155,"Check BGA escape and return paths before layout.")
    bank.note(240,151,"All seven VCCO banks use 1V8.")
    bank.note(240,155,"Review the remaining bypass requirements.")
    unused.sort(key=natural)
    assert len(unused)==218
    for i in range(3):
        group = unused[i*74:(i+1)*74]
        title = f"Unused / {group[0]} to {group[-1]}"
        section(title,73+i*61,168,21,76,
                [(-1 if j<37 else 1,2+2*(j%37),[n]) for j,n in enumerate(group)])

    # Align both devices on the same rows. Every memory signal is local.
    left = {nets[n][1]:n for n in groups["RAM"]}
    right = {p["net"]:p["number"] for p in ram["pins"] if p.get("net","").startswith("RAM_")}
    assert set(left)==set(right) and len(left)==12
    rows = [("CS_N",179),("RESET_N",196),*[(f"DQ{i}",200+i*3) for i in range(8)],
            ("RWDS",225),("CK",229)]
    section("Bank 34 / 1V8",238,175,12,58,
            [(1,y-175,[left["RAM_"+name]]) for name,y in rows],local_bus=True)
    shapes, pads = [], []
    def edge(num,side,y):
        net = project.pins["U6"][num][1]
        pads.append(num)
        return bank.edge("U6",([num],net,None,None,None),side,288+side*12,y,
                         shapes,center=288,mid=175,length=4)

    def vertical(ref,net,x,y,d):
        bank.wire(x,y,x,y+4*d)
        rail,u,v=bank.two(ref,net,x,y+4*d,0,d)
        bank.wire(u,v,u,v+2*d)
        bank.power(u,v+2*d,rail)

    for name,y in rows:
        net="RAM_"+name
        end=edge(right[net],-1,y)
        if name in ("CS_N","RESET_N","CK"):
            bank.wire(254,y,267,y)
            bank.wire(267,y,end,y)
            connections.tap(bank.items,(mm(267),mm(y)),"U6")
            vertical({"CS_N":"R287","RESET_N":"R288","CK":"R289"}[name],
                     net,267,y,1 if name=="CK" else -1)
        else:
            bank.wire(254,y,end,y)
        bank.label(256,y,net,1)
    for i,(n,local) in enumerate([("B4",["C589","C592"]),("D1",["C590"]),("E4",["C591"])]):
        y=179+16*i
        a=edge(n,1,y)
        bank.wire(a,y,304,y)
        bank.wire(304,y,304,y-2)
        bank.power(304,y-2,"1V8")
        a=304
        for c in local:
            connections.tap(bank.items,(mm(a),mm(y)),"U6")
            bank.wire(a,y,a+10,y)
            a+=10
            vertical(c,"1V8",a,y,1)
    for i,n in enumerate(("B1","B3","C1","E5")):
        y=227+3*i
        bank.wire(edge(n,1,y),y,305,y)
        bank.wire(305,y,305,y+3)
        if i:
            connections.tap(bank.items,(mm(305),mm(y)),"U6")
    bank.power(305,239,"GND")
    for i,n in enumerate(("A2","A5","B5","C2","C5")):
        edge(n,-1,232+2*i)
    shapes.append(f"(rectangle(start {pt(-8,0)})(end {pt(8,-68)})(stroke(width 0.254)(type default))(fill(type background)))")
    lib=project.symbol_name("U6")
    project.unit(lib,"U6",1,"".join(shapes))
    bank.stamp("U6",lib,288,175,pads,unit=1,fy=-5)
    bank.limit(280,175,16,68)
    bank.note(280,167,"8 MiB HyperRAM",1.6)
    bank.note(309,233,"CK# low")
    bank.note(309,237,"Single-ended CK")
    bank.note(309,241,"Leave RFU open.")
    bank.note(222,238,"Keep CS# high during configuration.")
    bank.note(222,242,"Check RWDS and DQ skew before use.")

    for index,(x,y,half,height,pads) in enumerate(units,1):
        bank.stamp(ref,ident,x,y,pads,unit=index,fy=-5)
        bank.limit(x-half,y,half*2,height)
    return functional.finish(model,work,bank,missing)
