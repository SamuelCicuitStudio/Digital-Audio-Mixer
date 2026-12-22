# SPDX-License-Identifier: MIT
"""Print the two array ends side by side from the original KiCad vector PDFs."""
import argparse
from pathlib import Path
import re

import fitz
from carrier import carrier, mate, MAIN
from netlist import check_xml, expected, CORE, HERE, require, rows


INK = (.06, .14, .22)
TEAL = (.01, .41, .42)
GREY = (.25, .34, .41)
ORANGE = (.65, .26, .05)
LIGHT = (.94, .965, .97)
PALE = (.85, .95, .94)
TYPE = {"active": "Signal", "rail": "Power", "return": "Return", "reserve": "Hold",
        "GTP_RX_GND": "RX to GND", "GTP_FLOAT": "GTP open",
        "MCU_GPIO_REVIEW": "STM spare", "GPIO_1V8": "1.8 V spare"}


def source_clip(folder, ref, unit):
    """Measure actual symbol origins. Do not assume equal offsets between sheets."""
    sheet = ("Front" if ref.endswith("1") else "Rear") + "_Array"
    sch = (folder / (sheet + ".kicad_sch")).read_text(encoding="utf8")
    units = re.findall(r'\(symbol\s+\(lib_id\s+"Studio_Connector:SEA[MF]_50_06_' + ref +
                       r'"\)\s*\(at\s+([.\d]+)\s+([.\d]+)\s+0\)\s*\(unit\s+(\d+)\)', sch)
    require(len(units) == 6 and '(paper "A2")' in sch, f"Review clips for {ref}")
    x, y = next((float(a), float(b)) for a,b,n in units if int(n) == unit)
    require(all(abs(float(a)-x - (int(n)-unit)*63.5) < .001 for a,_,n in units), ref)
    mm = 72 / 25.4
    return fitz.Rect(*[v*mm for v in (x-6.35, y-1.25, x+54.6, y+308)])


def guide(main, core, source, destination):
    mp, m = carrier(source)
    cp, c = expected(core / "source.json")
    mate(m, c)
    check_xml(main / "netlist.xml", mp, m)
    check_xml(core / "netlist.xml", cp, c)
    table = {(r["MAIN"],r["site"]):r for r in rows("contacts.csv")}
    out = fitz.open()
    mdoc = fitz.open(main / "handoff/BETTY-MAIN.pdf")
    cdoc = fitz.open(core / "handoff/BETTY-CORE.pdf")
    require(len(mdoc)==55 and len(cdoc)==12, "Review source page numbers")
    toc = []
    for pair in (1,2):
        a, b = "J30"+str(pair), "J40"+str(pair)
        side = "Front" if pair==1 else "Rear"
        toc.append([1, f"{side} array   {a} / {b}", len(out)+1])
        for unit,letter in enumerate("ABCDEF",1):
            page = out.new_page(width=1684, height=2384)
            def text(x, y, label, size=19, color=INK, bold=False, limit=0):
                font = "hebo" if bold else "helv"
                if limit:
                    require(fitz.get_text_length(label, fontname=font, fontsize=size)<limit, label)
                page.insert_text((x,y),label,fontsize=size,fontname=font,color=color)
            toc.append([2, f"{letter}01 - {letter}50", len(out)])
            text(42,63,"BETTY    /    C2      +      MAIN AND CORE",22,TEAL,True)
            text(42,131,f"{side} array    /    {a} and {b}    /    Row {letter}",48,INK,True)
            text(42,175,"Match by pad ID. NC marks an open carrier contact. Check the mating face before assembly.",23,GREY)
            text(1501,64,f"{len(out):02}  /  12",23,GREY,True)
            page.draw_line((42,204),(1642,204),color=TEAL,width=3)
            for x,board,folder,doc,ref,n in ((42,"MAIN",main,mdoc,a,pair+53),
                                             (447,"CORE",core,cdoc,b,pair+3)):
                text(x,253,f"{board}   {ref}    /    p. {n}",24,TEAL,True)
                clip=source_clip(folder,ref,unit)
                page.show_pdf_page(fitz.Rect(x,285,x+380,2290),doc,n-1,clip=clip)
            xs = (850,923,1158,1340,1494)
            for x, label in zip(xs,("Pad","Signal","MAIN end","CORE end","Role")):
                text(x,253,label,20,TEAL,True)
            for i in range(50):
                site = letter+str(i+1)
                r = table.pop((a,site))
                require(r["CORE"]==b, site)
                y=285+i*40
                role=r["role"]
                caution=role in ("reserve","GTP_RX_GND")
                fill=(1,.947,.88) if caution else PALE if role=="active" else LIGHT if i%2==0 else None
                if fill:
                    page.draw_rect((839,y,1642,y+40),color=None,fill=fill)
                ends=r["main_endpoint"].split()
                end=ends[0]+" +"+str(len(ends)-1) if role=="active" and len(ends)>1 else r["main_endpoint"]
                for j, (value, limit) in enumerate(zip((site,r["signal"],end,r["core_endpoint"],TYPE[role]),
                                                       (69,232,180,151,147))):
                    text(xs[j],y+27,value,18 if j else 19,ORANGE if caution else INK,j==0,limit)
            page.draw_line((42,2300),(1642,2300),color=TEAL,width=2)
            text(42,2344,"+N indicates additional MAIN pins in contacts.csv. Hold sites D2 to D5 remain open on both boards.",20,GREY)
    require(not table and len(out)==12, "Incomplete contact guide")
    out.set_toc(toc)
    out.set_metadata({"title":"BETTY C2 | CORE and MAIN contact guide"})
    out.save(destination,garbage=4,deflate=True)
    print("Wrote 12 paired views for 600 contacts.")


if __name__ == "__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--main", type=Path, default=MAIN)
    parser.add_argument("--core", type=Path, default=CORE)
    parser.add_argument("--source", type=Path, default=HERE.parent / "source/BETTY-MAIN.json")
    parser.add_argument("--out", type=Path, default=HERE / "contact-guide.pdf")
    options=parser.parse_args()
    guide(options.main, options.core, options.source, options.out)
