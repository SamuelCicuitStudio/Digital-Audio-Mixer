# SPDX-License-Identifier: MIT
"""Reference filters and first-pass bypass inventory. See the open items."""


def filters(b, s):
    c, r = s.c, s.r

    def rail_cap(owner, pin, val, rail):
        # Owner and pad are proposal anchors. Exact current loops need PCB review.
        device = next(d for d in b.parts if d["reference"]==owner)
        p, = (p for p in device["pins"] if str(p[0])==str(pin))
        assert p[2]==rail
        c(val, rail, owner=owner)
        if p[1]=="VREFP":
            # The MCU reference is an input, with its own local filter.
            b.passives[-1]["fields"]["Reference target"] = f"{owner}.{pin}"
            return
        if p[3]=="passive" and p[1] in ("VIO","AV1","AV2","VDD1","VDDIO"):
            p[3]="power_in"
        assert p[3]=="power_in",(owner,pin,p[1])
        b.passives[-1]["fields"]["Bypass target"] = f"{owner}.{pin}"

    for k in range(2):
        for stem in (f"ADC{k}", f"DAC{k}"):
            adc = stem.startswith("ADC")
            owner = "U" + str((30 if adc else 32) + k)
            for pad in ((5,9) if adc else (2,38)):
                for val in ("4.7u", "10n"):
                    rail_cap(owner, pad, val, "3V3_A")
            rail_cap(owner, 31 if adc else 11, "100n", "1V8")
            for n in ("LDOA", "LDOD"):
                c("1u", stem + "_" + n)
        for group in ("1", "2"):
            mid = f"ADC{k}_MID" + group
            fp = f"ADC{k}_FP" + group
            for val in ("220n", "2.2u"):
                c(val, mid)
            r("1R", "3V3_A", fp)
            for val in ("470n", "4.7u"):
                c(val, fp)
            s.count["C"] += 1
            s.line(
                "C" + str(s.count["C"]),
                "CP",
                "470u",
                fp,
                "GND",
                None,
                s.facts(
                    "Panasonic",
                    "6SVP470M",
                    "https://util01.industrial.panasonic.com/ww/utilities/ds/chr-vw/6SVP470M",
                    "Capacitor_SMD:CP_Elec_8x11.9",
                    Dielectric="Aluminium polymer",
                    Voltage="6.3V",
                    Tolerance="20%",
                    ESR="15mOhm",
                    **{"Ripple Current": "4.21A"},
                ),
            )
        c("10u", f"DAC{k}_MID")
        for pin in (2,38):
            rail_cap("U"+str(32+k), pin, "22u", "3V3_A")
    for _ in range(3):
        c("2.2u", "VCAP")
    for phy in ("U20", "U21", "U22"):
        for rail, pins in (("1V0_PHY", (6,24,31,42)), ("2V5", (3,9)), ("1V8", (19,30,41))):
            for pad in pins:
                rail_cap(phy, pad, "1u", rail)
                rail_cap(phy, pad, "100n", rail)

    def pads(owner, *prefix):
        dev = next(d for d in b.parts if d["reference"] == owner)
        return [p[0] for p in dev["pins"] if p[1].startswith(prefix)]

    vdd = [p for p in pads("U2","VDD") if p != "J6"][:19]
    aux = pads("U1","VCCAUX","VCCADC")
    ios = pads("U1","VCCO")
    targets = [
        ("U2","3V3",vdd), ("U2","3V3_A",["J6","K5"]),
        ("U1","1V8",(aux + ios[::8])[:10]), ("U1","1V0",pads("U1","VCCINT")),
    ]
    for owner, rail, pins in targets:
        for pin in pins:
            rail_cap(owner, pin, "100n", rail)
        for val in ("4.7u", "1u", "1u"):
            rail_cap(owner, pins[0], val, rail)
    for n in ("PD_LDO33", "PD_LDO15", "VBUS"):
        c("4.7u" if n=="VBUS" else "10u", n, owner="U5")
    for n in ("PD_OPT1", "PD_OPT2"):
        r("10K", n, "GND")
