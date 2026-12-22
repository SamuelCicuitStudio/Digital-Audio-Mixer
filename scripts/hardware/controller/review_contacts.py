# SPDX-License-Identifier: MIT
"""Compare the live CORE and MAIN exports without claiming the carrier is complete."""
from collections import Counter
import fitz
from netlist import HERE, CORE, require, expected, rows, check_terminal_export

NAVY = (.045,.148,.219)
TEAL = (.016,.404,.426)
GREY = (.26,.335,.399)
HOLD = (.64,.205,.08)
LIGHT = (.94,.966,.97)
PEACH = (1,.94,.88)
ROLES = {"active":"Signal","FX3":"GPIF II","GPIO_1V8":"FPGA spare","MCU_GPIO_REVIEW":"MCU spare",
         "rail":"Supply","return":"Return","reserve":"Reserved"}


def matrix():
    _, pins = expected(HERE.parent/"source/BETTY-CORE.json")
    module = check_terminal_export(CORE, {"J401", "J402"})
    require(len(module) == 600, "Unexpected CORE array size")
    carrier = check_terminal_export(CORE.parent/"MAIN", {"J301", "J302"})
    require(len(carrier) == 600, "Unexpected MAIN array size")
    result = {}
    bus = {"J402_STM71": ("F10","U2.P15","PB10","U404.7","SCL"),
           "J402_STM70": ("F9","U2.N14","PB11","U404.6","SDA")}
    for row in rows("contacts.csv"):
        site, role, signal = row["site"],row["role"],row["signal"]
        a, b = row["MAIN"],row["CORE"]
        require((a,b) in (("J301","J401"),("J302","J402")), row)
        require(module[b,site]==pins[b,site]==(None if role=="reserve" else signal), row)
        if signal in bus:
            pad,ball,gpio,translator,line=bus[signal]
            require((a,site,row["core_endpoint"],row["function_or_net"],role)==
                    ("J302",pad,ball,gpio,"active") and translator in row["main_endpoint"].split(),row)
            row=dict(row,display_role="I2C2 "+line,display_end=ball+" / "+gpio)
        actual=carrier[a,site] or "NC"
        target=signal if role in ("active","FX3","rail","return") else "NC"
        require((a,site) not in result,row)
        result[a,site]=(row,actual,target,actual==target)
    require(len(result)==600,"Incomplete contact list")
    return result


def render(out):
    table=matrix()
    errors=Counter(row["role"] for row,_,_,ok in table.values() if not ok)
    count=sum(errors.values())
    with fitz.open() as doc:
        fonts={name:fitz.Font(name) for name in ("hebo","helv")}
        toc=[]
        for pair in (1,2):
            a,b=f"J30{pair}",f"J40{pair}"
            title=("Front" if pair==1 else "Rear")+f" array    /    MAIN {a} + CORE {b}"
            toc.append([1,title,len(doc)+1])
            for letter in "ABCDEF":
                page=doc.new_page(width=900,height=1230)
                toc.append([2,f"{letter}1 - {letter}50",len(doc)])
                ink={}
                def text(x,y,label,size=11,color=NAVY,bold=False,span=820):
                    font="hebo" if bold else "helv"
                    width=fitz.get_text_length(label,fontname=font,fontsize=1)
                    size=min(size,span/max(width,1))
                    require(size>=9,(label,size))
                    if color not in ink:
                        ink[color]=fitz.TextWriter(page.rect)
                    ink[color].append((x,y),label,font=fonts[font],fontsize=size)
                text(30,32,"BETTY    /    C3 CONTACT REVIEW",12,TEAL,True)
                text(793,32,f"{len(doc):02}    /    12",12,GREY,True)
                text(30,70,title+"    /    Row "+letter,24,NAVY,True)
                text(30,98,"Comparison of CORE and MAIN KiCad exports against the C3 contact map. Check the connector face before assembly.",12,GREY)
                text(30,119,f"{count} of 600 MAIN targets differ. Orange rows require review. Spare GPIOs must be open on MAIN.",12,HOLD if count else TEAL,True)
                xs=(30,82,215,344,464,602,732,878)
                for x,label in zip(xs,["Pad","CORE saved","CORE end","Role","MAIN target","MAIN saved","Review"]):
                    text(x,151,label,12,TEAL,True)
                for n in range(50):
                    site=letter+str(n+1)
                    row,actual,target,ok=table.pop((a,site))
                    y=163+n*20
                    page.draw_rect((25,y,875,y+20),color=None,fill=(LIGHT if n%2==0 else (1,1,1)) if ok else PEACH)
                    labels=[site,row["signal"],row.get("display_end",row["core_endpoint"]),row.get("display_role",ROLES[row["role"]]),target,actual,"Match" if ok else "CHANGE"]
                    for j,label in enumerate(labels):
                        text(xs[j],y+14,label,11,HOLD if not ok else NAVY if j!=6 else TEAL,j in (0,6),xs[j+1]-xs[j]-6)
                text(30,1190,"Named contacts are compared by site and net. This does not establish current capacity, timing, routing or physical fit.",12,GREY)
                if pair==2 and letter=="F":
                    text(30,1210,"I2C2    F10 SCL to U404.7   /   F9 SDA to U404.6    |    U404 translates 3.3 V to 1.8 V for U96.D9 and D10.",11,TEAL,True)
                else:
                    text(30,1210,"See contacts.csv for the complete endpoint list. FX3 positions are proposals until MAIN is connected and verified.",11,GREY)
                for color,writer in ink.items():
                    writer.write_text(page,color=color)
        require(not table,"Unreported sites")
        doc.set_toc(toc)
        doc.set_metadata({"title":"BETTY C3 | MAIN and CORE contact review"})
        raw=doc.tobytes(garbage=4,deflate=True)
    with fitz.open(stream=raw,filetype="pdf") as verify:
        require(len(verify)==12 and sum(p.get_text().count("CHANGE") for p in verify)==count,"PDF review count")
        rear=verify[11].get_text()
        require(all(label in rear for label in ("I2C2 SCL","I2C2 SDA","U2.P15 / PB10","U2.N14 / PB11")),
                "Missing supervisor pin functions")
    out.write_bytes(raw)
    print("MAIN target differences",count,dict(errors))


if __name__=="__main__":
    render(HERE/"contact-guide.pdf")
