# SPDX-License-Identifier: MIT
"""Candidate values for the design review. R and C references are per board."""

from collections import Counter

caps = {
    "22p": "CC0603JRNPO9BN220",
    "10u50": "CC1210KKX7R9BB106",
    "47p": "CC0603JRNPO9BN470",
    "620p": "CC0603JRNPO9BN621",
    "680p": "CC0603JRNPO9BN681",
    "33n": "CC0603KRX7R9BB333",
    "3.3n": "CC0603KRX7R9BB332",
    "1n": "CC0603JRNPO9BN102",
    "10n": "CC0603KRX7R9BB103",
    "15n": "CC0603KRX7R9BB153",
    "100n": "CC0603KRX7R9BB104",
    "220n": "CC0603KRX7R9BB224",
    "470n": "CC0603KRX7R9BB474",
    "1u": "CC0603KRX7R8BB105",
    "2.2u": "CC0805KKX7R8BB225",
    "4.7u": "CC0805KKX7R8BB475",
    "10u": "CC0805KRX5R8BB106",
    "22u": "CC1210KKX7R8BB226",
    "47u": "CC1210KKX5R7BB476",
}
sizes = {"0603": "1608", "0805": "2012", "1210": "3225"}


class Support:
    def __init__(self, b, facts):
        self.count = Counter()
        self.b = b
        self.facts = facts

    def put(self, kind, val, a, z, owner):
        self.count[kind] += 1
        ref = kind + str(self.count[kind])
        if kind == "R":
            pn = ("RC0603JR" if val == "0R" else "RC0603FR") + "-07" + val + "L"
            # Yageo RC_L, characteristics table, RC0603 column. The 75 V
            # ceiling also depends on power and resistance. Preserve the
            # RC0603JR-070RL data sheet fields and the separate link limits.
            extra = {"Tolerance": "5%" if val=="0R" else "1%", "Power": "0.1W", "Voltage": "75V"}
            if val == "0R":
                extra.update({"Current":"1A","Resistance limit":"<50mOhm"})
            pkg = "Resistor"
        else:
            pn = caps[val]
            extra = {
                "Tolerance": "5%" if pn[6] == "J" else "10%",
                "Dielectric": "C0G" if "NPO" in pn else ("X5R" if "X5R" in pn else "X7R"),
                "Voltage": {"9": "50V", "8": "25V", "7": "16V"}[pn[11]],
            }
            pkg = "Capacitor"
        size = pn[2:6]
        land = f"{pkg}_SMD:{kind}_{size}_{sizes[size]}Metric"
        fields = self.facts(
            "Yageo", pn, "https://yageogroup.com/download/specsheet/" + pn, land, Package=size, **extra
        )
        self.line(ref, kind, val, a, z, owner, fields)

    def line(self, ref, kind, val, a, z, owner, fields):
        el = dict(ref=ref, kind=kind, value="10u" if val == "10u50" else val, between=[a, z], fields=fields)
        if owner:
            el["support"] = owner
        self.b.passives.append(el)

    def r(self, val, a, z, owner=None):
        self.put("R", val, a, z, owner)

    def c(self, val, a, z="GND", owner=None):
        self.put("C", val, a, z, owner)

    def coupling(self, a, z, owner):
        # Positive side toward the converter bias. Recheck height and DC polarity.
        self.count["C"] += 1
        fields = self.facts(
            "Panasonic",
            "EEU-FR1C680",
            "https://industrial.panasonic.com/ww/products/pt/aluminum-cap-lead/series/132806",
            "Capacitor_THT:CP_Radial_D5.0mm_P2.00mm",
            Tolerance="20%",
            Voltage="16V",
            Dielectric="Aluminium electrolytic",
        )
        self.line("C" + str(self.count["C"]), "CP", "68u", a, z, owner, fields)
