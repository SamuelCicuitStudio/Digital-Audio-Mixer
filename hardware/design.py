# SPDX-License-Identifier: MIT
"""Define board intent from the C1 mechanical schedule and the FPGA contracts.
Run with the Python environment documented in README. No drawing or routing code.
"""

import json
import csv
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
SOURCE = HERE / "source"


def rows(path):
    with (ROOT / path).open(encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def write(name, data):
    (SOURCE / name).write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def profile(key):
    return json.loads((SOURCE / "profiles" / (key + ".json")).read_text(encoding="utf-8"))


def facts(maker, code, url, land="", **extra):
    fields = dict(Manufacturer=maker, MPN=code, Datasheet=url, **extra)
    if land:
        fields["Footprint"] = land
    return fields


class Board:
    def __init__(self, code, title):
        self.code = code
        self.parts = []
        self.passives = []
        self.notes = []
        self.policy = {}
        self.data = dict(
            name="BETTY-" + code,
            revision="C1",
            title=title,
            annotations=self.notes,
            intent=dict(devices=self.parts, components=self.passives),
        )

    def note(self, ref, msg, source="C1 mechanical schedule", kind="pcb"):
        self.notes.append(dict(kind=kind, ref=ref, text=msg, source=source))

    def part(self, ref, label, fields, pins, **options):
        assert not any(d["reference"] == ref for d in self.parts), ref
        self.parts.append(
            dict(reference=ref, title=label, part=fields["MPN"], fields=fields, pins=pins, **options)
        )
        return self.parts[-1]

    def stock(self, ref, title, key, nets, fields, **opts):
        p = profile(key)
        if isinstance(nets, list):
            nets = {str(i): v for i, v in enumerate(nets, 1)}
        assert set(nets) == {pin["number"] for pin in p["pins"]}, (ref, key, nets)
        pins = [[a["number"], a["name"], nets[a["number"]], a["type"]] for a in p["pins"]]
        if "symbol" in p:
            opts["symbol"] = p["symbol"]
        return self.part(ref, title, {**p["ic_fields"], **fields}, pins, **opts)

    def set_domain_nets(self):
        nets = {p[2] if isinstance(p, list) else p.get("net") for d in self.parts for p in d["pins"]}
        nets.update(n for c in self.passives for n in c["between"])
        self.data["intent"].update(power_nets=sorted(nets & RAILS), ground_nets=sorted(nets & RETURNS))

    def save(self):
        from drawings import prepare

        prepare(self)
        self.set_domain_nets()
        if self.policy:
            self.data["policy"] = self.policy
        write(self.data["name"] + ".json", self.data)


RAILS = set("P48 PH_REG PD_LDO33 PD_SINK PD_5V AC_24V VBUS 24V_IN 5V 3V3 1V8 1V0 2V5 1V0_PHY 3V3_A AVP5 AVN5".split())
RETURNS = {"GND", "CHASSIS", "PH_RTN"}
seats = {(r["board"], r["key"]): r for r in rows("mechanical/board-connectors.csv")}
boards = {
    k: Board(k, t)
    for k, t in [
        ("TOP", "FLEX 01-06 and MAIN L"),
        ("BOT", "FLEX 07-12 and MAIN R"),
        ("HP", "Headphone outlet"),
        ("USB", "USB-C and LEVEL"),
        ("NET", "NETWORK outlet"),
        ("MAIN", "Mixer, control and rear LINK"),
    ]
}
main = boards["MAIN"]
cables = []


def seat(b, k):
    return seats[b.code, k]["part"].removeprefix("JST ")


def jack(b, ref, key, nets, symbol=None, **extra):
    pn = seat(b, key)
    f = facts("Neutrik", pn, "https://www.neutrik.com/en/product/" + pn.lower(), **extra)
    dev = b.stock(ref, key, symbol or pn, nets, f)
    if pn in ("NCJ6FA-H", "NC3MAH"):
        # Preserve the signal exits opposite the shell contact on mirrored sockets.
        dev["pins"] = [
            dict(number=i, name=n, net=v, type=t, side="right" if i in ("2", "R", "S", "T") else "auto")
            for i, n, v, t in dev["pins"]
        ]
    return dev


def header(b, ref, key, nets):
    pn = seat(b, key)
    count = len(nets)
    pads = {str(i): n for i, n in enumerate(nets, 1)}
    if pn.startswith("FH12"):
        fields = facts(
            "Hirose",
            pn,
            "https://www.hirose.com/en/product/p/CL0586-0527-7-55",
            "Connector_FFC-FPC:Hirose_FH12-40S-0.5SH_1x40-1MP_P0.50mm_Horizontal",
        )
        pads["MP"] = None
    else:
        family, pitch = ("ZH", "1.50") if "ZR" in pn else ("PH", "2.00") if "PH" in pn else ("VH", "3.96")
        code = pn.removesuffix("-S") if family == "PH" else pn
        orientation = "Horizontal" if code.startswith("S") else "Vertical"
        mp = "-1MP" if "SM4" in pn else ""
        if mp:
            pads["MP"] = None
        land = f"Connector_JST:JST_{family}_{code}_1x{count:02}{mp}_P{pitch}mm_{orientation}"
        fields = facts("JST", pn, "https://www.jst-mfg.com/product/pdf/eng/e" + family + ".pdf", land)
    suffix = "_MountingPin" if "MP" in pads else ""
    b.stock(ref, key + " / " + str(count) + " contacts", f"Conn_01x{count:02}" + suffix, pads, fields)
    b.note(ref, key + "  " + seats[b.code, key]["retention"])


def cable(key, b, ref, dest, nets):
    header(b, ref, key, nets)
    # TOP and MAIN both use the upper face. Opposing mouths reverse the
    # numbering along X. BOT faces down so its pin 1 stays on the left.
    reverse = key == "W01"
    header(main, dest, key, nets[::-1] if reverse else nets)
    cables.append(
        {
            "id": key,
            "from": b.code + "." + ref,
            "to": "MAIN." + dest,
            "pins": [[i, len(nets)+1-i if reverse else i, net] for i, net in enumerate(nets, 1)],
        }
    )


def row(code, first, channel, wire, dest):
    b = boards[code]
    b.policy.update(together=[["J1", "J2", "J3"], ["J4", "J5", "J6", "J7"]])
    flex = []
    for j in range(6):
        name = f"F{first + j:02}"
        x, t = name + "_XLR", name + "_TRS"
        jack(
            b,
            "J" + str(1 + j),
            name,
            {
                "1": "CHASSIS",
                "2": x + "_P",
                "3": x + "_N",
                "G": "CHASSIS",
                "T": t + "_P",
                "R": t + "_N",
                "S": "GND",
            },
        )
        flex.extend([x + "_P", x + "_N", "CHASSIS", t + "_P", t + "_N", "GND"])
    out = "MAIN_" + channel
    jack(b, "J7", "MAIN-" + channel, {"1": "CHASSIS", "2": out + "_P", "3": out + "_N", "G": "CHASSIS"})
    flex.extend([out + "_P", out + "_N", "CHASSIS", "GND"])
    cable(wire, b, "J8", dest, flex)


def network(b, ref, key, stem):
    # Pair C uses 4/5 while pair B crosses these pins. Never swap 6 with 4.
    nets = [stem + "_LINE_" + i for i in ("AP", "AN", "BP", "CP", "CN", "BN", "DP", "DN")]
    contact = stem + "_G"
    jack(
        b,
        ref,
        key,
        {**{str(i): n for i, n in enumerate(nets, 1)}, "SH": contact},
        "RJ45_Shielded",
        **{"Pad review": "Library SH represents contact G. Confirm drawing before footprint."},
    )
    b.note(ref, "Check G contact and flange. No assumed chassis bond.")
    return nets + [contact]


def supply_entry(board, ref, number, net):
    """Describe the physical supply or reference entering this board.
    Represent parallel terminals of one source at a single pad in ERC.
    """
    device = next(d for d in board.parts if d["reference"] == ref)
    pin = next(p for p in device["pins"] if (p["number"] if isinstance(p, dict) else p[0]) == str(number))
    if isinstance(pin, dict):
        assert pin["net"] == net
        pin["type"] = "power_out"
    else:
        assert pin[2] == net, (ref, number, pin, net)
        pin[3] = "power_out"


def entries():
    # U81.3 and .4 are the same regulated output. Mark one for ERC.
    supply_entry(boards["MAIN"], "U81", 3, "PH_REG")
    supply_entry(boards["MAIN"], "U87", 15, "P48")
    supply_entry(boards["MAIN"], "U87", 8, "PH_RTN")
    supply_entry(boards["MAIN"], "U5", 1, "PD_LDO33")
    supply_entry(boards["MAIN"], "U5", 20, "PD_SINK")
    supply_entry(boards["MAIN"], "U86", 4, "PD_5V")
    supply_entry(boards["MAIN"], "D13", 1, "24V_IN")
    for b in ("TOP", "BOT"):
        supply_entry(boards[b], "J8", 6, "GND")
    # Proposed shell bond at TOP J1 and return distributed through W01.
    supply_entry(boards["TOP"], "J1", "G", "CHASSIS")
    supply_entry(boards["BOT"], "J8", 3, "CHASSIS")
    supply_entry(boards["USB"], "J2", 1, "GND")
    supply_entry(boards["USB"], "J2", 10, "CHASSIS")
    supply_entry(boards["USB"], "J1", "A4", "VBUS")
    supply_entry(main, "J101", 38, "CHASSIS")
    supply_entry(main, "J108", 8, "VBUS")
    supply_entry(main, "J109", 1, "AC_24V")
    supply_entry(main, "J109", 2, "GND")
    supply_entry(main, "U60", 8, "5V")
    supply_entry(main, "U61", 3, "AVP5")
    supply_entry(main, "U61", 5, "AVN5")
    for i, v in enumerate(("1V0", "1V8", "3V3", "1V0_PHY", "2V5", "3V3_A")):
        supply_entry(main, "U" + str(62 + i), 12, v)


def carriers():
    row("TOP", 1, "L", "W01", "J101")
    row("BOT", 7, "R", "W02", "J102")
    b = boards["HP"]
    jack(b, "J1", "PHONES", {"T": "HP_L", "R": "HP_R", "S": "HP_RETURN", "TN": None, "RN": None, "SN": None})
    b.note("J1", "Fit NRJ-NUT-MK. Rotate 90 degrees toward the right wall.")
    cable("W03", b, "J2", "J103", ["HP_L", "HP_RETURN", "HP_R"])
    b = boards["USB"]
    val = seat(b, "LEVEL")
    level = ["LEVEL_LOW", "LEVEL_WIPER", "LEVEL_REF"]
    control = b.stock(
        "RV1",
        "10k linear / LEVEL",
        "R_Potentiometer",
        level,
        facts(
            "Bourns",
            val,
            "https://www.bourns.com/docs/product-datasheets/ptv09.pdf",
            "BETTY:PTV09A-7",
            Resistance="10k",
        ),
    )
    # Both retaining tabs have the same MP number in this KiCad footprint.
    # Keep the mechanical contact separate from all three electrical terminals.
    control["pins"].append(["MP", "Mount", None, "passive"])
    b.note("RV1", "Underside. Confirm shaft, clockwise travel and supporting bracket.")
    cable("W04", b, "J3", "J104", level)
    net = boards["NET"]
    cable("W05", net, "J2", "J105", network(net, "J1", "NETWORK", "NET"))
    # Face the stock jack toward the header. The shield contact exits
    # vertically and needs its free wire end on the port side of the jack.
    jack_body = net.parts[0]
    jack_body["pins"] = [
        dict(number=i, name=n, net=v, type=t, side="left") for i, n, v, t in jack_body["pins"]
    ]
    net.parts.reverse()
    network(main, "J106", "LINK-A", "LA")
    network(main, "J107", "LINK-B", "LB")
    usb = {
        k + str(i): v
        for k, cc in (("A", "CC1"), ("B", "CC2"))
        for i, v in enumerate(
            ["GND", None, None, "VBUS", cc, "USB_DP", "USB_DM", None, "VBUS", None, None, "GND"], 1
        )
    }
    b.stock(
        "J1",
        "USB 2.0 device",
        "USB_C_Receptacle",
        {**usb, "SH": "CHASSIS"},
        facts(
            "Amphenol",
            seat(b, "USB-C"),
            "https://www.amphenol-cs.com/product/12401610e42a.html",
            "Connector_USB:USB_C_Receptacle_Amphenol_12401610E4-2A",
        ),
    )
    b.note("J1", "Socket axis Y 25.18 mm. Confirm panel cut and shell anchors.")
    cable(
        "W08",
        b,
        "J2",
        "J108",
        ["GND", "USB_DM", "USB_DP", "GND", "CC1", "CC2", "GND", "VBUS", "VBUS", "CHASSIS"],
    )
    header(main, "J109", "W09", ["AC_24V", "GND"])
    main.note("J109", "RPS-65-24 CN2 to J109. Isolated 24 V only. Check input protection.")


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument("--main-only", action="store_true",
                        help="Refresh MAIN from the existing library, leaving the other projects untouched.")
    main_only = parser.parse_args().main_only
    if not main_only:
        import patterns
        patterns.build()
    carriers()
    from engine import populate

    populate(main, rows, profile, facts)
    entries()
    import rps
    boards["RPS"] = Board("RPS", "RPS-65-24 / isolated 24 V supply and W09")
    cables.append(rps.populate(boards["RPS"], facts))
    for b in ([main] if main_only else boards.values()):
        b.save()
    # Studio's explicit circuit model supports a power flag after each
    # verified series feed. Keep the physical intent for pin_check as well.
    from studio.intent import lower

    local = {f"F{i:02}_VDN": f"U{103 + i * 10}" for i in range(1, 13)}
    main.data["intent"]["power_nets"].extend(local)
    write("BETTY-MAIN.json", main.data)
    tree = lower(main.data, SOURCE)
    from local_power import organize
    organize(tree, SOURCE)
    import converter_view
    converter_view.organize(tree)
    import phy_view
    phy_view.organize(tree)
    import fabric_view
    fabric_view.organize(tree)
    import detail_view
    detail_view.organize(tree)
    for block in tree["blocks"]:
        model = block["model"]
        for rail, owner in local.items():
            if block["id"] != owner:
                continue
            feeds = [
                p for p in model["components"] if p["kind"] == "R" and set(p["between"]) == {rail, "AVN5"}
            ]
            assert len(feeds) == 1 and feeds[0]["value"] == "10R"
            assert rail in model["power_nets"]
            model["flags"] = [rail]
    import channels
    channels.organize(tree)
    write("MAIN.studio.json", tree)
    if main_only:
        raise SystemExit(0)
    write(
        "BETTY.json",
        dict(
            name="BETTY",
            title="BETTY BTY-12",
            revision="C1",
            boards={
                code: "MAIN.studio.json" if code == "MAIN" else b.data["name"] + ".json"
                for code, b in boards.items()
            },
            cables=cables,
        ),
    )
