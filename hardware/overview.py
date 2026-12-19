# SPDX-License-Identifier: MIT
"""A compact two-column-group bus plan for BETTY, using Studio hierarchy primitives."""
from studio import backbone as tf
from studio.layout import G, PAPERS, TOP, LEFT, BOTTOM, pt
from studio import native as k
from studio.folio import width

original = tf.draw
NAMES = {
    "Map_Audio_L": "Upper row / FLEX 01-06 and converter bank 0",
    "Map_Audio_R": "Lower row / FLEX 07-12, bank 1 and monitor",
    "Map_Supervisor": "Supervisor / STM32, USB, level, radio and translators",
    "Map_Fabric_IO": "Audio fabric / Artix-7, PHYs and programming",
    "Map_DC_Rails": "DC conversion / supplies and power-good signals",
    "Map_Clock_Inhibit": "Clock distribution / reset, watchdog and mute",
}
GUIDES = {
    "Map_Audio_L": ["W01 / converters 01-08"],
    "Map_Audio_R": ["W02 / 09-12 and monitor"],
    "Map_Supervisor": ["W04 and W08 to STM32"],
    "Map_Fabric_IO": ["Artix-7 and three PHYs"],
    "Map_DC_Rails": ["W09 and local regulation"],
    "Map_Clock_Inhibit": ["Clock and mute permits"],
}


def choose(rows, arm, card, limit, margin, gap):
    trials = []
    for count in (1, 2):
        banks = [[] for _ in range(2 * count)]
        levels = [0] * len(banks)
        for row in sorted(rows, key=lambda p:-len(p["nets"])):
            col = min(range(len(banks)),key=lambda col:levels[col])
            banks[col].append(row)
            levels[col] += len(row["nets"])+margin+gap+2*len(row["guide"])
        if not all(banks):
            continue
        for step in (3, 2):
            pitch = step * G
            needed = count * (2*(arm+card)+6*G)
            # Only inter-card gaps consume height. Reserve the bus header.
            height = (max(levels)-gap)*pitch + (4 if margin==5 else 8)*G
            for size, (paper_w, paper_h) in PAPERS.items():
                for portrait,w,h in [(False,paper_w,paper_h),(True,paper_h,paper_w)]:
                    if needed <= w - 2*LEFT and height <= h - TOP - BOTTOM:
                        ratio = abs(needed/(w-2*LEFT) - height/(h-TOP-BOTTOM))
                        trials.append((w*h*(1+.1*ratio), -step, size, portrait, banks, w, h))
                if size == limit:
                    break
    return min(trials, key=lambda t:t[:2]) if trials else None


def page(tree, group, ports, revision, limit, root=False):
    name = group["id"]
    title = NAMES.get(name, group["title"])
    numbers = tree.page_numbers()
    outside = tree.interfaces.get(name, {})
    rows = tf._rows(group,ports,outside,{},GUIDES if root else None)
    nets = sorted({n for row in rows for n in row["nets"]}, key=tf.natural)
    if not nets or not all(map(tf.member_safe,nets)):
        raise ValueError("Expected named interface signals")
    for row in rows:
        row.setdefault("guide", [])
        if row["kind"] == "page":
            row["nets"] = sorted(row["nets"],key=tf.natural)
    longest = max(1.55*width(n) for n in nets)
    arm = tf.ceil(max(14*G,longest+5*G))
    card = tf.ceil(max(41*G, longest+6*G,
                     *(width("File: "+p["id"]+".kicad_sch")*1.55+3*G for p in group["children"])))
    # Use the short domain heading and page number on the root. Leave four
    # pitches between cards for KiCad's native file name and sheet name.
    if root:
        for row in rows:
            row["guide"] = []
    margin, gap = (5,4) if root else (6,4)
    candidate = choose(rows,arm,card,limit,margin,gap)
    if not candidate:
        raise ValueError("No compact overview fits "+name)
    _, step, paper, portrait, columns, w, h = candidate
    pitch = -step*G
    doc = tf.new_sheet(tree.project,"root" if root else name,title,paper,root,revision,portrait)
    alias = "LINKS_"+name.replace("-","_")
    doc.append(k.node("bus_alias",alias,k.node("members",*nets)))
    caption = "{"+alias+"}"
    base = round((TOP+(0 if root else 4*G))/G)*G
    if root and len(columns)==4:
        # Put each double-height stack on the left of a bus so that the
        # lower right corner remains clear of the title block.
        columns = [columns[3],columns[1],columns[2],columns[0]]
    key = (tree.project,name)
    entries = 0
    mids = [round(w*(2*i+1)/len(columns)/G)*G for i in range(len(columns)//2)]
    doc.append(tf._label(caption,pt(mids[0],base),1,key))
    if len(mids)==2:
        tf._segment(doc,pt(mids[0],base),pt(mids[1],base),(*key,"link"))
    for col, middle in enumerate(mids):
        bottom = base
        for side, stack in zip((-1,1),columns[col*2:col*2+2]):
            y = base + 4*G
            edge = middle+side*arm
            x = edge-card if side < 0 else edge
            for i,row in enumerate(stack):
                child = row.get("page")
                signals = row["nets"]
                rh = (len(signals)+margin+2*len(row["guide"]))*pitch
                if child:
                    sid = child["id"]
                    body = tf.sheet_card(tree.project,sid,*pt(x,y,card,rh))
                    tf.add_card(doc,body,tree.project,numbers[sid],None if root else name)
                    heading = child.get("title",sid)
                    if width(heading)*1.6 > card-5*G:
                        heading = heading.split(" / ")[0]
                    tf.text(doc,heading,x+2*G,y+2*G,1.4,True)
                    for j,g in enumerate(reversed(row["guide"])):
                        tf.text(doc,g,x+2*G,y+rh-5*G-2*j*pitch,1.27)
                    tf.text(doc,f"Sheet {numbers[sid]}",x+2*G,y+rh-2*G,1.27)
                else:
                    tf.text(doc,"To parent sheet",x+2*G,y+2*G,1.48,True)
                for j,net in enumerate(signals):
                    tag = (*key,col,side,i,j)
                    level = y+(j+3)*pitch+int(side > 0)*G
                    if child:
                        tf.sheet_pin(body,tree.project,sid,net,ports[sid][net],pt(edge,level),-side)
                    else:
                        tf.interface_port(doc,net,edge,level,outside[net],tag,side)
                    near = middle+side*G
                    doc.append(k.wire(pt(near,level),pt(edge,level),tag))
                    doc.append(tf._label(net,pt(near+side*G,level),side,tag))
                    tf._entry(doc,(near,level),-side*G,-G,tag)
                    bottom = max(bottom,level-G)
                    entries += 1
                y += rh+gap*pitch
        tf._segment(doc,pt(middle,base),pt(middle,bottom),(*key,col,"bus"))
    return doc, dict(id=name,title=title,paper=paper,portrait=portrait,overview=True,alternatives=1,
                     directLinks=[],labelLinks=[],buses=[dict(name=caption,label=caption,members=nets,
                     entries=entries,blocks=[p["id"] for p in group["children"]])])


def draw(tree,spec,ports,out,limit):
    if tree.project != "BETTY-MAIN":
        return original(tree,spec,ports,out,limit)
    tree.aliases.clear()
    root = dict(id=tree.project,title="BETTY / system interfaces and page index",children=tree.groups)
    results = []
    for group in [root,*tree.groups]:
        parent = group is root
        doc, report = page(tree,group,tree.interfaces if parent else ports,spec["revision"],limit,parent)
        k.write(out/(group["id"]+".kicad_sch"),doc)
        results.append(report)
    return results
