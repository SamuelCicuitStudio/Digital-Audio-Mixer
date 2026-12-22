"""Cross-check the proposed FX3 bus from package through the physical board mates."""
import argparse
import csv
from pathlib import Path
import re

root = Path(__file__).resolve().parents[2]
hw = root / "hardware"


def rows(path):
    with path.open(encoding="utf-8-sig", newline="") as stream:
        return list(csv.DictReader(stream))


def terminals(project):
    data = rows(project / "handoff/terminals.csv")
    indexed = {(p["Reference"], p["Pad"]): p for p in data}
    if len(indexed) != len(data):
        raise ValueError(f"Repeated pad in {project}")
    return indexed


def connected(table, key, signal):
    pad = table[key]
    if (pad["Connection"] != "connected" or pad["Net"].split("/")[-1] != signal
            or pad["DNP"].lower() != "false" or pad["OnBoard"].lower() != "true"):
        raise ValueError((key, signal, pad))
    return pad


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("io", type=Path)
    parser.add_argument("--core", type=Path, default=hw/"studio/CORE")
    parser.add_argument("--main", type=Path, default=hw/"studio/MAIN")
    parser.add_argument("--allow-open", action="store_true", help="Report pending carrier pads during CORE review")
    args = parser.parse_args()
    actual = {}
    for line in args.io.read_text().splitlines():
        cols = [s.strip() for s in line.split("|")]
        if len(cols)>7 and cols[2].startswith("FX_"):
            if cols[2] in actual:
                raise ValueError(("Duplicate Vivado signal", cols[2]))
            actual[cols[2]] = (cols[1], cols[5], cols[6], cols[7])
    xdc = (root/"fpga/constraints/vivado/fx3.xdc").read_text()
    pinmap = re.findall(r"PACKAGE_PIN (\w+) IOSTANDARD LVCMOS18\} \[get_ports \{(FX_[^}]+)", xdc)
    expected = {f"FX_DQ[{i}]" for i in range(16)} | {
        "FX_PCLK", "FX_ONLINE", "FX_READ", "FX_STROBE", "FX_READY"}
    if len(pinmap)!=21 or set(actual)!=expected or {s for _,s in pinmap}!=expected or len({p for p,_ in pinmap})!=21:
        raise ValueError("Incomplete or duplicated bus")
    core, main = terminals(args.core), terminals(args.main)
    contacts = rows(hw/"controller/contacts.csv")
    contract = rows(root/"fpga/contracts/fx3.csv")
    # Infineon CYUSB3014 121-ball table, GPIO0 through GPIO21.
    balls = "F10 F9 F7 G10 G9 F8 H10 H9 J10 J9 K11 L10 K10 K9 J8 G8 J6 K8 K7 J7 H7 G7".split()
    gpios = {f"FX_DQ[{i}]": i for i in range(16)}
    gpios.update(FX_PCLK=16, FX_ONLINE=17, FX_READ=18, FX_STROBE=19, FX_READY=21)
    if len(contract)!=21:
        raise ValueError("FX3 bus size")
    missing = []
    for ball, sig in pinmap:
        direction = "BIDIR" if sig.startswith("FX_DQ") else "OUTPUT" if sig=="FX_READY" else "INPUT"
        if actual[sig] != (ball,direction,"LVCMOS18","35"):
            raise ValueError((sig, actual[sig]))
        mate, = [r for r in contacts if r["core_endpoint"]=="U1."+ball]
        site = mate["site"]
        row, = [r for r in contract if r["signal"]==sig]
        gpio = gpios[sig]
        function = f"DQ[{gpio}]" if gpio<16 else "PCLK" if gpio==16 else f"CTL[{gpio-17}]"
        role = {"BIDIR":"bidirectional","OUTPUT":"to_fx3","INPUT":"to_fpga"}[direction]
        if [row[k] for k in ("fpga_ball","core","main","fx3_ball","fx3_gpio","fx3_function","direction")] != [
                ball, "J402."+site, "J302."+site, balls[gpio], str(gpio), function, role]:
            raise ValueError(("FX3 contract",sig))
        if (mate["CORE"], mate["MAIN"], mate["bank_or_port"], mate["signal"], mate["role"]) != (
                "J402", "J302", "35", sig, "FX3"):
            raise ValueError(("Contact assignment", mate))
        if mate["main_endpoint"].split() != ["U96." + balls[gpio]] + (
                ["R600.1"] if sig=="FX_ONLINE" else []):
            raise ValueError(("Wrong FX3 endpoint",mate))
        pad = connected(core, ("U1", ball), sig)
        if pad["Net"] != connected(core, ("J402",site), sig)["Net"]:
            raise ValueError(("Split CORE net", sig))
        if sig == "FX_PCLK" and "MRCC" not in pad["PinName"]:
            raise ValueError("PCLK requires the proposed MRCC")
        target = main["J302",site]
        if target["Connection"] == "NC":
            missing.append(site)
        else:
            connected(main, ("J302",site), sig)
            device, package_pad = mate["main_endpoint"].split()[0].split(".")
            if sig=="FX_ONLINE":
                bias=connected(main, ("R600","1"), sig)
                connected(main, ("R600","2"), "GND")
                if bias["Net"]!=target["Net"] or bias["Value"].upper()!="10K":
                    raise ValueError(("Incorrect FX_ONLINE bias",bias))
            if package_pad != balls[gpio] or not re.fullmatch(r"U[0-9]+", device):
                raise ValueError(("Review FX3 endpoint",mate))
            endpoint = connected(main, (device, package_pad), sig)
            if endpoint["Net"] != target["Net"] or "CYUSB3014" not in endpoint["Value"]:
                raise ValueError(("Unexpected FX3 termination",sig,endpoint))
        print(sig,ball,"J402."+site,"J302."+site,target["Connection"])
    print("21 Vivado to CORE connections verified.",len(missing),"MAIN contacts open.")
    if missing and not args.allow_open:
        raise SystemExit("MAIN incomplete")
