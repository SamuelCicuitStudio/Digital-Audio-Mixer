# SPDX-License-Identifier: MIT
"""Reference filters and first-pass bypass inventory. See the open items."""


def filters(b, s):
    c, r = s.c, s.r
    for k in range(2):
        for stem in (f"ADC{k}", f"DAC{k}"):
            for _ in range(2):
                for val in ("4.7u", "10n"):
                    c(val, "3V3_A")
            c("100n", "1V8")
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
                    Dielectric="Aluminium polymer",
                    Voltage="6.3V",
                    Tolerance="20%",
                    ESR="15mOhm",
                    **{"Ripple Current": "4.21A"},
                ),
            )
        c("10u", f"DAC{k}_MID")
        c("22u", "3V3_A")
        c("22u", "3V3_A")
    for _ in range(3):
        c("2.2u", "VCAP")
    for _ in range(3):
        for rail, count in (("1V0_PHY", 4), ("2V5", 2), ("1V8", 3)):
            for n in range(count):
                c("1u", rail)
                c("100n", rail)
    for rail, count in (("3V3", 19), ("3V3_A", 2), ("1V8", 10), ("1V0", 14)):
        for i in range(count):
            c("100n", rail)
        for val in ("4.7u", "1u", "1u"):
            c(val, rail)
    for n in ("PD_LDO33", "PD_LDO15", "PD_LOCAL"):
        c("1u", n)
    for n in ("PD_OPT1", "PD_OPT2"):
        r("10K", n, "GND")
