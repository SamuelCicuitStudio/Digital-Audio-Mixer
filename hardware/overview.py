# SPDX-License-Identifier: MIT
"""A compact two-column-group bus plan for BETTY, using Studio hierarchy primitives."""
from studio import backbone as tf
from studio.layout import G, PAPERS, TOP, LEFT, BOTTOM, pt
from studio import native as k
from studio.folio import width

original = tf.draw
NAMES = {
    "Map_Audio_L": "Upper row / FLEX 01-06 and converter bank 0",
    "Map_Audio_R": "Lower row / FLEX 07-12, bank 1, Main and cue",
    "Map_Supervisor": "Supervisor / STM32, updates, USB, level and radio",
    "Map_Fabric_IO": "Audio fabric / Artix-7, PHYs and programming",
    "Map_DC_Rails": "Power / USB PD or W09 to local rails and P48",
    "Map_Clock_Inhibit": "Clock distribution / reset, watchdog and mute",
}
GUIDES = {
    "Map_Audio_L": ["W01 / converters 01-08"],
    "Map_Audio_R": ["W02 / 09-12, Main and cue"],
    "Map_Supervisor": ["W04 and W08 to STM32"],
    "Map_Fabric_IO": ["Artix-7 and three PHYs"],
    "Map_DC_Rails": ["W09 and local regulation"],
    "Map_Clock_Inhibit": ["Clock and mute permits"],
}


def power_index(doc, numbers, bottom, w, h, root):
    """Explain the power symbols outside the bus. Do not invent signal pins for rails."""
    x = round(.095*w/G)*G
    y = bottom + (8 if root else 3)*G
    entry, usb, mic = (numbers[k] for k in ("PortPower_Detail", "Control_2", "Phantom"))
    if not root:
        # Keep the source and load references above the title block.
        lines = [
            f"USB   /   W08 to U5 on {usb}   /   PD_SINK to D14 on {entry}   /   D14 held open",
            f"AC    /   W09 to D13 on {entry}   /   U86 supplies PP5V on AC only   /   U86 held open",
            f"Both   /   24V_IN to U60 and U61 on {entry}, U80 on {mic}   /   P48 held off",
        ]
        assert y + 10*G < h-44, (y, h)
        for i,line in enumerate(lines):
            tf.text(doc,line,x,y+i*5*G,1.48,i==0)
        return
    guides = [
        ("Follow a channel   /   paired circuit sheets", [
            ("Map_Audio_L", "FLEX 01-06 and W01. Converter bank 0 serves 01-08."),
            ("Map_Audio_R", "FLEX 07-12 and W02. U33 feeds Main and private PHONES."),
            ("Flex01", "XLR selection, isolation, microphone gain and U117 phantom relay."),
            ("Aux01", "ADC / DAC filtering, line drive and dual mono headphones."),
            ("Fabric_Detail", "U1 digital fabric, local bypass and U6 memory."),
        ]),
        ("Follow power   /   USB-C or W09", [
            ("Control_2", "USB-C via W08. U5 negotiates PD before the D14 branch."),
            ("PortPower_Detail", "D13 or D14 to the shared bus. D14 and U86 on hold."),
            ("Rails", "U60 supplies the six point-of-load regulators."),
            ("Phantom", "Shared bus to U80, U81 and U87. P48 disabled pending review."),
            ("Cooling_Detail", "Check fan, tachometer and supply air before loading."),
        ]),
    ]
    assert y + 47*G <= h-BOTTOM
    for column,(title,rows) in enumerate(guides):
        left = x + round(column*.43*w/G)*G
        tf.text(doc,title,left,y,2.9,True)
        for i,(key,line) in enumerate(rows):
            row_y = y + (10+8*i)*G
            tf.text(doc,f"{numbers[key]:02}",left,row_y,2.35,True)
            tf.text(doc,line,left+10*G,row_y,2.1)


def channel_index(doc, name, numbers, bottom, w, h):
    """Read actual page numbers and the W01 / W02 connector orientations."""
    first = 1 if name.endswith("_L") else 7
    header = "J101" if first == 1 else "J102"
    y = bottom + 10*G
    if y + 58*G > h - BOTTOM:
        raise ValueError("No space below the audio cards for the channel key")
    x = round(.09*w/G)*G
    tf.text(doc, "Channel index   /   match the two sheets across each bus", x, y, 2.5, True)
    cols = (0, .085, .19, .30, .39, .48, .57, .66, .75)
    labels = ("FLEX", "Pages", header+" XLR", "P48", "Gain", "ADC / DAC", "Slot", "TRS mux", "Phones")
    for j in range(7):
        n = first+j-1
        if j:
            a = 40-6*(j-1) if first==1 else 1+6*(j-1)
            b = a-1 if first==1 else a+1
            p = numbers[f"Flex{n:02}"]
            q = numbers[f"Aux{n:02}"]
            k = int(n>8)
            cells = (f"{n:02}", f"{p} / {q}", f"{a}, {b}", f"U{107+10*n}", f"U{103+10*n}",
                     f"U{30+k} / U{32+k}", str(n-8*k), f"U{303+10*n}", f"U{302+10*n}")
        else:
            cells = labels
        for off, text in zip(cols, cells, strict=True):
            tf.text(doc, text, x+round(off*w/G)*G, y+(7+6*j)*G, 1.85, not j)
    guide = "XLR + then -. Slot counts from 1."
    if first == 7:
        guide += (f"   Pages {numbers['Headphones_1']} / {numbers['Headphones_2']}   "
                  "U33 OUT5/6 to U240/241 and U242 Main. OUT7/8 to U244/245 and U243 PHONES.")
    tf.text(doc, guide, x, y+51*G, 1.7)


def channel_columns(rows):
    """Keep the two halves of each channel opposite one another across a bus."""
    by_name = {r["page"]["id"]:r for r in rows if r.get("page")}
    numbers = sorted(key[4:] for key in by_name if key.startswith("Flex"))
    if len(numbers) != 6:
        raise ValueError("Audio map needs one complete six-channel row")
    columns = [[], [], [], []]
    for index, suffix in enumerate(numbers):
        a, b = by_name.pop("Flex"+suffix), by_name.pop("Aux"+suffix)
        shared = set(a["nets"]) & set(b["nets"])
        for offset, row in enumerate((a, b)):
            row["nets"].sort(key=lambda n: (n not in shared, tf.natural(n)))
            row["lines"] = max(len(a["nets"]), len(b["nets"]))
            columns[2*(index//3)+offset].append(row)
    for name, row in by_name.items():
        col = 0 if name.startswith("Front_") else 1 if name.startswith("Codec") else 3
        columns[col].append(row)
    columns[2].extend(r for r in rows if not r.get("page"))
    assert sum(map(len,columns)) == len(rows)
    return columns


def choose(rows, arm, card, limit, margin, gap, audio=False):
    trials = []
    for count in ((2,) if audio else (1, 2)):
        if audio:
            banks = channel_columns(rows)
            levels = [sum(row.get("lines",len(row["nets"]))+margin+gap for row in col)
                      for col in banks]
        else:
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
    candidate = choose(rows,arm,card,limit,margin,gap,name.startswith("Map_Audio_"))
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
    low = 0
    for col, middle in enumerate(mids):
        bottom = base
        for side, stack in zip((-1,1),columns[col*2:col*2+2]):
            y = base + 4*G
            edge = middle+side*arm
            x = edge-card if side < 0 else edge
            for i,row in enumerate(stack):
                child = row.get("page")
                signals = row["nets"]
                rh = (row.get("lines", len(signals))+margin+2*len(row["guide"]))*pitch
                if child:
                    sid = child["id"]
                    body = tf.sheet_card(tree.project,sid,*pt(x,y,card,rh))
                    tf.add_card(doc,body,tree.project,numbers[sid],None if root else name)
                    heading = child.get("title",sid)
                    if sid == "PortPower_Detail":
                        heading = "USB PD / W09 and DC"
                    elif sid == "Rails":
                        heading = "Six local regulators"
                    elif sid == "Phantom":
                        heading = "P48 and cutoff"
                    elif sid.startswith("Flex"):
                        heading = "P48 / select / gain"
                    elif sid.startswith("Aux"):
                        heading = "ADC / DAC / phones"
                    elif sid.startswith("Front_"):
                        heading = "Jacks and AUX modes"
                    elif sid.startswith("Codec"):
                        heading = "Capture / playback"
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
                low = max(low, y+rh)
                y += rh+gap*pitch
        tf._segment(doc,pt(middle,base),pt(middle,bottom),(*key,col,"bus"))
    if name.startswith("Map_Audio_"):
        channel_index(doc, name, numbers, low, w, h)
    if root or name=="Map_DC_Rails":
        power_index(doc,numbers,low,w,h,root)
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
