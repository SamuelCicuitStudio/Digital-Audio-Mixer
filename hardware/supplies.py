# SPDX-License-Identifier: MIT
"""DC boundary and local power proposals. No mains connection."""


def supplies(b, ic, ti, facts, section, s):
    r, c = s.r, s.c
    section("Supplies", "U60", "U61")
    ic(
        "U60",
        "24 V to digital 5 V",
        ti("TPSM63606RDLR", "tpsm63606"),
        "VIN1 SW CBOOT RBOOT VLDOIN AGND VCC OUT1 OUT2 FB AGND RT PG EN NC VIN2 PGND PGND PGND PGND",
        "24V_IN - - - 5V GND - 5V 5V BUCK_FB GND BUCK_RT PG_5V 24V_IN - 24V_IN GND GND GND GND",
    )
    r("40K2", "5V", "BUCK_FB", "U60")
    r("10K", "BUCK_FB", "GND", "U60")
    r("13K", "BUCK_RT", "GND", "U60")
    c("22p", "5V", "BUCK_FB", "U60")
    for _ in range(2):
        c("10u50", "24V_IN", owner="U60")
        c("100n", "24V_IN", owner="U60")
        c("47u", "5V", owner="U60")
    b.note(
        "U60",
        "5.02 V nominal. Check effective output capacitance and start-up.",
        "TI TPSM63606 table 7-1",
        "design",
    )
    ic(
        "U61",
        "Dual audio supply",
        facts("TRACO Power", "TEN 15-2421", "https://www.tracopower.com/int/model/ten-15-2421"),
        "IN+ IN- OUT+ COM OUT-",
        "24V_IN GND AVP5 GND AVN5",
    )
    b.note(
        "U61",
        "Common bonded to GND. Check module height, noise, current and heat.",
        "TEN 15 series dual pinout",
        "design",
    )
    for i, (rail, setpoint) in enumerate(
        (
            ("1V0", "28K7"),
            ("1V8", "133K"),
            ("3V3", "205K"),
            ("1V0_PHY", "28K7"),
            ("2V5", "162K"),
            ("3V3_A", "205K"),
        )
    ):
        ref = "U" + str(62 + i)
        section("PointOfLoad", ref)
        ic(
            ref,
            rail + " fixed",
            ti("TPSM82866AA0HRDMR", "tpsm82866a"),
            "EN PG VSET PGND PGND PGND SW PGND PGND PGND PGND VO1 VO2 VO3 VO4 VOS FB AGND PGND PGND VIN VIN EP",
            ["PG_5V", "OK_" + rail, "SET_" + rail]
            + ["GND"] * 3
            + ["-"]
            + ["GND"] * 4
            + [rail] * 6
            + ["GND"] * 3
            + ["5V", "5V", "GND"],
        )
        r(setpoint, "SET_" + rail, "GND", ref)
        for _ in range(2):
            c("10u", "5V", owner=ref)
            c("22u", rail, owner=ref)
        b.note(
            ref,
            "VSET " + setpoint + ". Verify sequencing, effective capacitance and load.",
            "TI TPSM82866A table 7-2",
            "design",
        )
    r("10K", "PG_5V", "5V", "U60")
    for rail in ("1V0", "1V8", "3V3", "1V0_PHY", "2V5", "3V3_A"):
        r("10K", "OK_" + rail, "1V8", "U70")
