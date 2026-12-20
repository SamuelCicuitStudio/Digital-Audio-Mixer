# SPDX-License-Identifier: MIT
"""Make a standalone KiCad 3D review from the board checks, one render at a time."""
import argparse
import base64
import csv
import json
from pathlib import Path
import subprocess
import tempfile
from xml.etree import ElementTree as ET

VIEWS=[
    ("MAIN","top","-24,0,15",.97),("MAIN","bottom","-15,0,0",1.08),
    ("TOP","top","-30,0,12",.90),("BOT","bottom","-30,0,12",.90),
    ("NET","top","-24,0,23",.74),("HP","bottom","-24,0,25",.83),
    ("USB","top","-27,0,24",.76),("USB","bottom","-21,0,-25",.68),
]


def supply_pages(root):
    """Resolve PDF page numbers from the actual hierarchy after each export."""
    xml = ET.parse(root/"MAIN/netlist.xml")
    pages = {s.get("tstamps"): int(s.get("number")) for s in xml.findall("design/sheet")}
    refs = {c.get("ref"): pages[c.find("sheetpath").get("tstamps")] for c in xml.findall("components/comp")}
    return refs


def build(root,images,render):
    data=root/"3dmodels"
    def csv_data(filename):
        with (data/filename).open(encoding="utf8") as f:
            return list(csv.DictReader(f))
    views=[]
    for board,side,angles,zoom in VIEWS:
        img=images/(board+"-"+side+".png")
        if render:
            pcb=root/board/("BETTY-"+board+".kicad_pcb")
            subprocess.run([render,"pcb","render","--quality","basic","--background","transparent",
                            "--width","1152","--height","824","--side",side,"--zoom",str(zoom),
                            "--rotate",angles,"-o",str(img),str(pcb)],check=True)
        views.append([board,side,base64.b64encode(img.read_bytes()).decode()])
    pages = supply_pages(root)
    payload=dict(images=views,parts=csv_data("placements.csv"),balls=csv_data("stm32.csv"),
                 memory=csv_data("hyperram.csv"),unplaced=len(csv_data("unplaced.csv")))
    for device, rows in [("U2",payload["balls"]), ("U6",payload["memory"])]:
        for row in rows:
            row["page"] = pages[row["capacitor"]]
            if row["page"] != pages[device]:
                raise ValueError(f"{row['capacitor']} is separated from {device} on the schematic")
    template=Path(__file__).with_name("models.template").read_text(encoding="utf8")
    value=json.dumps(payload,separators=(",",":")).replace("<",r"\u003c")
    (root/"models.html").write_text(template.replace("@@PAYLOAD@@",value),encoding="utf8",newline="\n")


if __name__=="__main__":
    args=argparse.ArgumentParser(description=__doc__)
    args.add_argument("directory",type=Path)
    args.add_argument("--images",type=Path,help="Reuse the KiCad renders of these exact six boards")
    args.add_argument("--cli",default="C:/Program Files/KiCad/10.0/bin/kicad-cli.exe")
    a=args.parse_args()
    with tempfile.TemporaryDirectory() as scratch:
        build(a.directory,a.images or Path(scratch),None if a.images else a.cli)
