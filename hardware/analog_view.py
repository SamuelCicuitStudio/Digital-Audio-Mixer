# SPDX-License-Identifier: MIT
"""TraceForge paired renderer for the two repeated differential OPA1652 circuits."""
from collections import defaultdict
from sexpdata import Symbol
from studio import paired, functional, connectors, connections
from studio.folio import mm
from studio.native import node, children, get
import converter_view

recognize_default = paired.recognize
render_default = paired.render
begin_default = paired.begin


def begin(model, work):
    project, bank, missing = begin_default(model, work)
    project.sources.update(model.get("flags", []))
    if model["devices"][0]["part"] == "PGA2500IDBR":
        # Draw the 10R feed in series with the negative rail. Keep the local
        # capacitor on the filtered side, beside pin 14 and its power flag.
        through = bank.through
        def supply(x,y,sign,net,steps):
            if net.endswith("_VDN"):
                cap, feed = steps[0]
                assert cap.startswith("C") and feed.startswith("R")
                bank.wire(x,y,x+4,y)
                bank.wire(x+8,y,x+8,y-2)
                bank.power(x+8,y-2,net)
                bank.wire(x+4,y,x+4,y+4)
                other,u,v = bank.two(cap,net,x+4,y+4,0,1)
                bank.wire(u,v,u,v+2)
                bank.power(u,v+2,other)
                bank.wire(x+4,y,x+8,y)
                bank.wire(x+8,y,x+16,y)
                bank.flag(x+16,y,net)
                bank.wire(x+16,y,x+22,y)
                bank.wire(x+22,y,x+22,y-2)
                rail,u,v = bank.two(feed,net,x+22,y-2,0,-1)
                bank.wire(u,v,u,v-2)
                bank.power(u,v-2,rail)
                return
            return through(x,y,sign,net,steps)
        bank.through = supply
    return project, bank, missing


def recognize(model):
    devs = model.get("devices", [])
    if len(devs) == 1 and devs[0]["part"] in converter_view.PARTS:
        return "betty-converter"
    if len(devs) == 1 and devs[0]["part"] == "OPA1652AIDR":
        return "betty-dual"
    if len(devs)==1 and (devs[0]["part"] in ("PGA2500IDBR", "TMUX7412FRRPR") or
            (devs[0]["part"]=="SN74LVC125APWR" and devs[0]["reference"]!="U76")):
        # The contact pairs in a switch are deliberately tied. Tell Studio's
        # paired renderer which pins form a group and which capacitors bridge
        # the two compensation terminals of each PGA input.
        groups = defaultdict(list)
        loads = defaultdict(list)
        pairs = []
        for p in devs[0]["pins"]:
            if p.get("net"):
                groups[p["net"]].append(p)
        for item in model["components"]:
            a,b = item["between"]
            if b == "GND":
                loads[a].append((item["ref"],b))
            elif a == "LINE_FAULT_N" and b == "3V3":
                loads[a].append((item["ref"],b))
            elif item["kind"]=="R" and b.endswith("_VDN"):
                loads[b].append((item["ref"],a))
            else:
                assert item["kind"]=="C" and "_CS" in a and "_CS" in b
                pairs.append((a,b,item["ref"]))
        return pairs, loads, groups
    return recognize_default(model)


def render(model, work, found):
    if found == "betty-converter":
        return converter_view.render(model, work)
    if found != "betty-dual":
        return render_default(model, work, found)
    dev, = model["devices"]
    ref = dev["reference"]
    project, bank, missing = functional.begin(model, work)
    # The stock LM2904 library body has the same dual op-amp unit and pin
    # convention. Check all eight pads before using its two triangles and supply.
    lib = connectors.definition("Amplifier_Operational:LM2904")
    anchors = connectors.contacts(lib, dev)
    assert [[next(iter(p)) for p in a.values()] for a in anchors.values()] == [
        ["1", "2", "3"], ["5", "6", "7"], ["4", "8"]]
    ident = "Studio_Analog:OPA1652"
    project.rename(lib, ident)
    project.lib[ident] = lib
    project.recipe["polarized"] = [x["ref"] for x in model["components"] if x["kind"] == "CP"]
    # Reserve the full Studio field stack at each leg, including both rails.
    nets = {int(p["number"]):p["net"] for p in dev["pins"]}
    assert nets[3] == nets[5] and nets[8] == "AVP5" and nets[4] == "AVN5"
    adc = "_BUF_" in nets[1]
    parts = model["components"]

    def find(value, net):
        part, = [q for q in parts if q["value"] == value and net in q["between"]]
        return part["ref"]

    def pair(value, net, x, y, vertical=False, side=1):
        return bank.two(find(value, net), net, x, y, int(not vertical), int(vertical), text_side=side)

    def dot(x, y):
        connections.tap(bank.items, (mm(x),mm(y)), ref)

    def run(points):
        for u, v in zip(points,points[1:]):
            bank.wire(*u,*v)

    def across(value, net, x, y, stop):
        end, u, v = pair(value,net,x,y)
        bank.wire(u,v,stop,y)
        return end

    def tag(x, y, net, side):
        bank.wire(x,y,x+side*14,y)
        bank.label(x+side*14,y,net,-side)

    span = 72
    for unit, pad, y, d in ((1,1,0,1),(2,7,span,-1)):
        # Outputs at +/-6 grids and inputs at +/-2 pitch are checked against
        # contacts above. Mirror B to keep feedback inside the differential pair.
        ids = ("1","2","3") if unit==1 else ("5","6","7")
        bank.stamp(ref,ident,0,y,ids,unit=unit,fy=-10 if unit==1 else 8)
        if unit == 2:
            bank.items[-1].insert(3,node("mirror",Symbol("x")))
        bank.limit(-6,y-6,12,12)
        out, fb = nets[pad], nets[pad+d]
        neg, pos = y+2*d, y-2*d
        run([(-6,pos),(-9,pos),(-9,y-12*d)])
        tag(-9,y-12*d,nets[3],-1)
        run([(-16,neg),(-11,neg),(-6,neg)])
        bank.wire(6,y,11,y)
        dot(11,y)
        close, far = y+17*d, y+29*d
        # Both paths return to the minus input. The ADC resistor senses the
        # far side of the isolating 10R, while its capacitor senses the IC pin.
        if adc:
            ac, x, _ = bank.two(find("1K2",fb),fb,-19,neg,-1,0)
            bank.wire(x,neg,-44,neg)
            bank.label(-35,neg,ac,1)
            bank.label(-11,close,fb,1)
            before, u, _ = bank.two(find("68u",ac),ac,-44,neg,-1,0)
            bank.wire(u,neg,u-6,neg)
            tag(u-6,neg,before,-1)
            bank.wire(-19,neg,-16,neg)
            result = outport = across("10R",out,16,y,28)
            bank.wire(11,y,16,y)
            bank.wire(28,y,38,y)
            dot(28,y)
            tag(38,y,outport,1)
            dot(38,y)
            run([(-11,neg),(-11,close),(-2,close)])
            assert across("680p",fb,-2,close,11) == out
            bank.wire(11,close,11,y)
            run([(-16,neg),(-16,far),(-2,far)])
            assert across("300R",fb,-2,far,28) == result
            bank.wire(28,far,28,y)
            dot(-16,neg)
        else:
            tag(-32,neg,fb,-1)
            bank.wire(-32,neg,-16,neg)
            dot(-32,neg)
            run([(-11,neg),(-11,close),(-11,far),(-2,far)])
            run([(11,y),(11,close),(11,far)])
            bank.wire(-11,close,-2,close)
            assert across("620p",fb,-2,close,11) == out
            assert across("1K2",fb,-2,far,11) == out
            dot(-11,close)
            dot(11,close)
            bank.wire(11,y,16,y)
            lp = across("100R",out,16,y,26)
            bank.label(26,y+14*d,lp,1)
            dot(26,y)
            bank.wire(26,y,37,y)
            line = across("68u",lp,37,y,52)
            dot(52,y)
            tag(52,y,line,1)
            bank.wire(52,y,52,y+5)
            ground,x,t = pair("100K",line,52,y+5,True)
            bank.wire(x,t,x,t+2)
            bank.power(x,t+2,ground)
        bank.label(11,y+13*d,out,1)
        dot(-11,neg)
        if unit == 1:
            bridges = [(38, "15n", outport, 0)] if adc else [(-32,"47p",fb,2),(26,"1n",lp,0)]
    for x, value, net, dy in bridges:
        bank.wire(x,dy,x,span//2-2)
        _,u,t = pair(value,net,x,span//2-2,True,1 if x>30 else -1)
        bank.wire(u,t,x,span-dy)
    # The third unit is deliberately adjacent to both amplifiers. Each
    # bypass is a real branch on the dedicated power pin of this exact part.
    cx, cy = 57, span//2
    bank.stamp(ref,ident,cx,cy,["4","8"],unit=3,fx=2,fy=-2)
    for rail,d in [(nets[8],-1),(nets[4],1)]:
        x, y = cx-2, cy+d*10
        bank.wire(x,cy+d*6,x,y)
        bank.wire(x,y,x+12,y)
        if d > 0:
            bank.wire(x-9,y,x,y)
            dot(x,y)
            bank.power(x-9,y,rail)
        else:
            bank.power(x,y,rail)
        bank.wire(x+12,y,x+12,y+3)
        if ref in ("U240","U241","U244","U245"):
            bank.note(x+9,y-2,ref+(".8" if d<0 else ".4"))
        g,u,v = pair("100n",rail,x+12,y+3,True)
        bank.wire(u,v,u,v+2)
        bank.power(u,v+2,g)
    return functional.finish(model,work,bank,missing,decisions={"family":"dual op-amp",
                              "units":[dict(groups=[label],left=left,right=right,power=power,ground=[])
                                       for label,left,right,power in [
                                          ("Positive", ["2","3"],["1"],[]),
                                          ("Negative", ["5","6"],["7"],[]),
                                          ("Supply", [],[],["4","8"]) ]],
                              "mode":"ADC filter" if adc else "DAC feedback"})


def install():
    paired.begin = begin
    paired.recognize = recognize
    paired.render = render
