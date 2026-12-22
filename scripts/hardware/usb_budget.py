# SPDX-License-Identifier: MIT
"""Review envelope only. No qualification values are exported to firmware."""
import argparse
import csv
import io
from math import pi, sqrt
from pathlib import Path

OUTPUT = Path(__file__).resolve().parents[2] / "hardware/power/usb-budget.csv"


def module_input(load, full_eff):
    # Interpolation between assumed no-load and rated input at 15 W.
    return 1.08 + load * (1 / full_eff - 1.08 / 15)


def estimate(mics, aux, stress):
    if min(mics, aux) < 0 or mics + aux > 12:
        raise ValueError("FLEX roles must be disjoint")
    pga = 12 * 5 * (.082 if stress else .061)
    filters = 28 * 2 * 10 * (.0028 if stress else .002)
    drivers = (aux + 1) * 2 * 10 * (.0042 if stress else .0026)
    # Each enabled output has two earpieces. Include the fixed PHONES.
    class_ab = (aux + 1) * 10 * 2 * sqrt(2) / (32 * pi)
    analog = pga + filters + drivers + class_ab + (1 if stress else .5) + .12
    phantom = 48 * (.00124 + mics * (.010 + 45.88 / 22000))
    fpga, clocks, codecs, radio, mcu, misc = (
        (4, 3.14, 1.5, 1.5, 1.3, 1.5) if stress else (2, 2, 1.1, .4, .6, .9))
    logic = fpga + clocks + codecs + radio + mcu + misc + 1.5 + .396 + .023 * mics
    digital = (logic / .88 + .35) / .90
    bus = module_input(analog, .85) + module_input(phantom, .91) + digital
    return bus / .90, bus, analog, phantom


def generate():
    stream = io.StringIO()
    w = csv.writer(stream, lineterminator="\n")
    w.writerow(("p48", "powered_aux", "limited_eligible_counts_only", "typ_port_W",
                "high_port_W", "high_bus_W", "high_U61_W", "high_U80_W",
                "port_plus_20pct_W", "at_20V_A", "at_15V_A_if_limited"))
    for m in range(13):
        for a in range(13-m):
            typ = estimate(m,a,False)[0]
            high,bus,u61,u80 = estimate(m,a,True)
            target = 1.2 * high
            limited = m+a<=4
            w.writerow((m,a,int(limited),*(f"{v:.3f}" for v in
                       (typ,high,bus,u61,u80,target,target/20)),
                       f"{target/15:.3f}" if limited else ""))
    return stream.getvalue()


def added_load_sweep():
    """Power at the receptacle, before reserve. No assumed router consumption."""
    stream=io.StringIO()
    w=csv.writer(stream,lineterminator="\n")
    w.writerow(("positions","base_high_W","additional_port_W","with_reserve_W",
                "at_20V_A","at_15V_A","nominal_headroom_W","native_grant"))
    for cap,volts in ((4,15),(12,20)):
        peak=max(estimate(n,a,True)[0] for n in range(cap+1) for a in range(cap+1-n))
        ceiling=volts*3/1.2-peak
        for added in (0,.5,2,4,6,8,10,12,15,20,ceiling):
            target=(peak+added)*1.2
            w.writerow((cap,f"{peak:.3f}",f"{added:.3f}",f"{target:.3f}",
                        f"{target/20:.3f}" if volts==20 else "",
                        f"{target/15:.3f}" if volts==15 else "",
                        f"{volts*3-target:.3f}","HOLD"))
        print(f"{volts} V / 3 A additional input ceiling before reserve {ceiling:.3f} W")
    return stream.getvalue()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--write", action="store_true")
    args = parser.parse_args()
    sweep=added_load_sweep()
    sweep_file=OUTPUT.with_name("native-power-sweep.csv")
    if args.write:
        sweep_file.write_bytes(sweep.encode("ascii"))
    if sweep_file.read_text(encoding="ascii")!=sweep:
        raise SystemExit("Review native-power-sweep.csv and regenerate with --write.")
    data = generate()
    if args.write:
        OUTPUT.write_bytes(data.encode("ascii"))
    if OUTPUT.read_text(encoding="ascii") != data:
        raise SystemExit("Stale usb-budget.csv. Review and regenerate with --write.")
    for cap,volts,rows in [(4,15,15),(12,20,91)]:
        cases = [(estimate(n,a,True)[0]*1.2,n,a)
                 for n in range(cap+1) for a in range(cap+1-n)]
        peak,n,a = max(cases)
        assert len(cases)==rows and peak<=3*volts and (n,a)==(cap,0)
        print(f"{rows} splits, {volts} V: {peak:.2f} W / {peak/volts:.3f} A. Planning only.")
