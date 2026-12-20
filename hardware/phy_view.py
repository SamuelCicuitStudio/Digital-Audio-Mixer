# SPDX-License-Identifier: MIT
"""A single Studio circuit for each PHY, connector, oscillator and support."""
from collections import defaultdict


def organize(tree):
    by_id = {block["id"]:block for block in tree["blocks"]}
    for page in tree["sheets"]:
        if page["id"] not in ("Network_Detail","Link_A_Detail","Link_B_Detail"):
            continue
        port, owner, clock, *banks = page["blocks"]
        assert owner in ("U20","U21","U22") and port.startswith("J") and clock.startswith("Y")
        block = by_id[owner]
        block.update(renderer="circuit",title=page["title"]+" / "+port+" to "+owner)
        members = [port,clock,*banks]
        model = block["model"]
        for item in members:
            other = by_id[item]["model"]
            model["devices"].extend(other.get("devices",[]))
            model["components"].extend(other["components"])
            for key in ("signal_nets","power_nets","ground_nets"):
                model[key] = sorted(set(model[key]) | set(other[key]))
        for net, ends in list(tree["links"].items()):
            if set(ends).intersection(members):
                assert owner in ends
                for member in members:
                    ends.pop(member,None)
                if len(ends) == 1:
                    del tree["links"][net]
        tree["blocks"] = [b for b in tree["blocks"] if b["id"] not in members]
        for group in tree["policy"]["domains"].values():
            group[:] = [b for b in group if b not in members]
        page["blocks"] = [owner]


def render(model, work):
    from sexpdata import Symbol
    from studio import functional, connections, connectors
    from studio.folio import mm, pt
    from studio.native import node

    phy, jack, osc = model["devices"]
    u,j,yref = (d["reference"] for d in (phy,jack,osc))
    project, bank, missing = functional.begin(model, work)
    pins = project.pins
    by_net = defaultdict(list)
    for part in model["components"]:
        by_net[part["between"][0]].append(part)
    used, art = [], []

    def tap(x,y):
        connections.tap(bank.items,(mm(x),mm(y)),u)

    def edge(pads, side, y):
        numbers = [str(i) for i in pads]
        used.extend(numbers)
        net, = {pins[u][n][1] for n in numbers}
        x = bank.edge(u,(numbers,net,None,None,None),side,14*side,y,art)
        if net and len(numbers)>1:
            for i in range(1,len(numbers)-1):
                tap(x,y+3*i)
        return x,net

    def outline(name,ref,half,h,shapes):
        shapes.append(f"(rectangle(start {pt(-half,0)})(end {pt(half,-h)})(stroke(width 0.254)(type default))(fill(type background)))")
        project.unit(name,ref,1,"".join(shapes))

    # Preserve the installed KiCad library and read its terminal positions.
    # Only the generic header faces left in the library, so mirror its body
    # and terminals together. A rear jack has a distinct bottom SH contact.
    header = j == "J105"
    library = connectors.definition(jack["symbol"])
    geometry, = connectors.contacts(library,jack).values()
    ident = "Studio_Connector:"+jack["symbol"].split(":")[1]
    project.rename(library,ident)
    project.lib[ident] = library
    cx,cy = (-54,18) if header else (-58,19)
    bank.stamp(j,ident,cx,cy,list(pins[j]),fy=-15)
    if header:
        bank.items[-1].insert(3,node("mirror",Symbol("y")))
    contacts = {}
    for (a,b,angle),(number,) in geometry.items():
        contacts[number] = (cx-a if header else cx+a,cy+b)
    for i,(pad,(left,t)) in enumerate(sorted(((n,contacts[n]) for n in "12345678"),key=lambda e:e[1][1])):
        net = pins[j][pad][1]
        n, = [n for n,(_,v) in pins[u].items() if v==net]
        y = 6+3*i
        x,_ = edge([n],-1,y)
        bend = -36 - 2*abs(4-i)
        bank.wire(left,t,bend,t)
        if y != t:
            bank.wire(bend,t,bend,y)
        bank.wire(bend,y,x,y)
        bank.label(-32,y,net,1)
    shield = "9" if header else "SH"
    x,t = contacts[shield]
    if header:
        # Drop below the last differential pair before naming the isolated
        # contact. A horizontal stub on the ninth row crosses the DN bend.
        bank.wire(x,t,x+3,t)
        x += 3
        bank.wire(x,t,x,t+4)
        t += 4
    else:
        bank.wire(x,t,x,t+2)
        t += 2
    bank.wire(x,t,x+12,t)
    bank.label(x+12,t,pins[j][shield][1],-1)
    bank.note(-82,12,"W05 to NET J2" if header else "Rear panel / "+j)
    bank.note(-82,17,"Pairs 12, 36, 45, 78")
    bank.note(-82,22,"G bond under review")
    bank.note(-82,27,"Bypass at pin.")
    bank.note(-82,31,"Short GND loop.")

    # The 25 MHz oscillator sits directly on XI. Its bypass branches off VDD.
    x,net = edge([15],-1,43)
    ox,oy = -48,38
    clock = []
    for nums,sign,offset in [(["4","1"],-1,5),(["3"],1,5),(["2"],1,12)]:
        rail, = {pins[yref][n][1] for n in nums}
        anchor = bank.edge(yref,(nums,rail,None,None,None),sign,ox+10*sign,oy+offset,clock,
                           center=ox,mid=oy)
        if nums == ["3"]:
            assert rail == net
            bank.wire(anchor,43,x,43)
            bank.label(anchor+2,43,net,1)
        elif nums == ["2"]:
            bank.wire(anchor,50,anchor+4,50)
            bank.wire(anchor+4,50,anchor+4,52)
            bank.power(anchor+4,52,rail)
        else:
            bank.wire(anchor,43,-68,43)
            bank.wire(-68,43,-68,41)
            bank.power(-68,41,rail)
            bank.wire(-68,43,-68,47)
            tap(-68,43)
            bypass, = by_net[rail]
            g,a,b = bank.two(bypass["ref"],rail,-68,47,0,1,text_side=-1)
            bank.wire(a,b,a,b+2)
            bank.power(a,b+2,g)
    outline("Studio_Clock:ASV25",yref,7,16,clock)
    bank.stamp(yref,"Studio_Clock:ASV25",ox,oy,list(pins[yref]),fy=-5)
    bank.note(-33,39,"25 MHz to XI")

    # Local termination at RBIAS, pull-ups on the two exported control signals.
    for number,y in [(12,52),(17,15),(44,35)]:
        side = -1 if number == 12 else 1
        x,net = edge([number],side,y)
        r, = by_net[net]
        if side<0:
            bank.wire(x,y,-28,y)
            bank.label(-27,y,net,1)
            bank.wire(-28,y,-28,y+4)
            rail,a,b = bank.two(r["ref"],net,-28,y+4,0,1)
            bank.wire(a,b,a,b+2)
            bank.power(a,b+2,rail)
        else:
            bank.wire(x,y,21,y)
            bank.wire(21,y,21,y-4)
            rail,a,b = bank.two(r["ref"],net,21,y-4,0,-1)
            bank.wire(a,b,a,b-2)
            bank.power(a,b-2,rail)
            tap(21,y)
            bank.wire(21,y,28,y)
            bank.label(28,y,net,-1)
    for pin,y in [(16,19),(43,39),*[(n,46+i*4) for i,n in enumerate([32,38,33,34,35,36])],
                  *[(n,74+i*4) for i,n in enumerate([29,37,28,27,26,25])]]:
        x,net = edge([pin],1,y)
        bank.wire(x,y,28,y)
        bank.label(28,y,net,-1)
    bank.note(16,45,"Receive to U1")
    bank.note(16,73,"Transmit from U1")
    for i,pad in enumerate([13,48,14,18,20,21,22,23,39,40,45,46,47]):
        edge([pad],1,98+3*i)
    x,net = edge([49],1,138)
    bank.wire(x,138,x+4,138)
    bank.wire(x+4,138,x+4,140)
    bank.power(x+4,140,net)

    # One pin per row. The second power unit fits below the jack so each
    # capacitor pair has a short, visible path and its own supply symbol.
    from local_power import bank_at_pin
    ident = "Studio_PHY:DP83867_"+u
    for unit,(x,top,half,height,pads) in enumerate((
        (0,0,11,141,[6,24,31,42]),(-48,63,7,73,[19,30,41,3,9])
    ),1):
        if unit==2:
            art,used=[],[]
        for i,pad in enumerate(pads):
            y=(70+19*i) if unit==1 else (67+15*i)
            net = pins[u][str(pad)][1]
            target = u+"."+str(pad)
            group = [(p["ref"],"") for p in by_net[net] if p["fields"]["Bypass target"]==target]
            assert len(group)==2
            used.append(str(pad))
            start=bank.edge(u,([str(pad)],net,None,None,None),-1,x-half-3,y,art,center=x,mid=top)
            bank_at_pin(bank,u,start,y,net,group,-1)
            # Each row has one visible numbered supply pin and one pair.
        art.append(f"(rectangle(start {pt(-half,0)})(end {pt(half,-height)})(stroke(width 0.254)(type default))(fill(type background)))")
        project.unit(ident,u,unit,"".join(art))
        bank.stamp(u,ident,x,top,used,unit=unit,fy=-5)
        bank.limit(x-half,top,2*half,height)
    return functional.finish(model,work,bank,missing)


def install():
    from studio import annotations, paired
    import fabric_view
    default_recognize, default_render = paired.recognize, paired.render
    default_notes = annotations.generated

    def notes(items,limit):
        # The drawing identifies every pair at its own rail. Three duplicate
        # captions below the frame would force the circuit onto A3. Retain
        # the complete targets in Studio's placement and handoff evidence.
        def tagged_pair(item):
            evidence = item.get("evidence") or {}
            targets = evidence.get("targets",{})
            return (item.get("kind")=="pcb" and evidence.get("return")=="GND"
                    and len(targets) in (4,6,8)
                    and all(pin.startswith(("U20.","U21.","U22.")) for pin in targets.values()))
        return default_notes([item for item in items if not tagged_pair(item)],limit)

    annotations.generated = notes

    def recognize(model):
        devs = model.get("devices",[])
        if len(devs)==2 and devs[0]["part"]==fabric_view.DEVICE and devs[1]["reference"]=="U6":
            return "betty-fabric"
        if len(devs)==3 and devs[0]["part"]=="DP83867IRRGZR":
            return "betty-phy"
        return default_recognize(model)

    def draw(model,work,found):
        if found=="betty-fabric":
            return fabric_view.render(model,work)
        if found=="betty-phy":
            return render(model,work)
        return default_render(model,work,found)

    paired.recognize, paired.render = recognize, draw
