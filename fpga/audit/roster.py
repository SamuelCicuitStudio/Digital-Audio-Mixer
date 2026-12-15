# SPDX-License-Identifier: MIT
"""Exercise every physical timing-leader and PC pair using the integrated mixer."""

import argparse
import hashlib
import itertools
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path("reference_models").resolve()))
from ethernet import ethernet
from pc_peer import Packet


def generate(folder):
    src = Path("audit/full_line.v").read_text()
    edits = [
        (
            "// Six complete boxes.",
            "// Two to six complete boxes. Inactive instances held in reset.",
        ),
        (
            "integer u,k,step,rounds;",
            """integer u,k,step,rounds,units,leader,channel,trace;
    integer first_owner,first_usb,frames_seen;
    reg [5:0] permitted;
    reg [5:0] members;
    reg [71:0] returns;
    // Reverse the patch order on odd (leader + gateway) pairs.
    function integer logical;
        input integer position;
        begin logical=((leader+pc)%2 ? units-1-position : position); end
    endfunction""",
        ),
        ("else assign east=link", "else assign east=g+1>=units ? 0 : link"),
        (".rst(rst),", ".rst(rst || g>=units),"),
        ("unit_box.group.elected!=12", "unit_box.group.elected!=10+logical(leader)"),
        ("73: src=96;", "73: src=36+(units-1)*12;"),
        ("=(12<<16)+10+i;", "=((10+logical(leader))<<16)+10+logical(i);"),
        ("=i+((5-i)<<4)+(i<<8);", "=i+((units-1-i)<<4)+(logical(i)<<8);"),
        ("=10+i-1-k;", "=10+logical(i-1-k);"),
        (
            "k<5-i) ids[16*k+:16]=10+i+1+k;",
            "k<units-1-i) ids[16*k+:16]=10+logical(i+1+k);",
        ),
        (
            "broadcast(536,64);",
            """returns=0;
            for(i=0;i<units-1;i=i+1) returns[12*i+6+:6]=63;
            broadcast(536,returns[31:0]); broadcast(537,returns[63:32]);
            broadcast(538,returns[71:64]);""",
        ),
        ("(i==5 ? 4095 : 63)", "(logical(i)==units-1 ? 4095 : 63)"),
        (
            'if(!$value$plusargs("first=%d",start_at)) start_at=0;',
            """if(!$value$plusargs("units=%d",units) || units<2 || units>6) fail;
        trace=$fopen("capture.hex","w");
        if(!trace) fail;
        members=(1<<units)-1;
        if(!$value$plusargs("first=%d",start_at)) start_at=0;""",
        ),
        ("stop_at=9;", "stop_at=3*units*units;"),
        ("stop_at>9", "stop_at>3*units*units"),
        (
            """rate=scenario/3;
            pc=scenario%3==0 ? 0 : scenario%3==1 ? 2 : 5;""",
            """rate=scenario/(units*units);
            pc=scenario%units;
            leader=(scenario/units)%units;""",
        ),
        (
            """word=(i+1)*65536;
                                mic[2*i+:2]=p%32<24 && word[23-p%32] ? 3 : 0;""",
            """for(channel=0;channel<2;channel=channel+1) begin
                                    word=(logical(i)+1)*65536+(8*channel+p/32)*257;
                                    mic[2*i+channel]=p%32<24 && word[23-p%32];
                                end""",
        ),
        (
            """if(bytes>=74 && bytes<=314 && (bytes-74)%48==0 &&
                            byte_out!==(1+(bytes-74)/48)) fail;""",
            """if(bytes<366) $fwrite(trace,"%02x",byte_out);
                        if(bytes==365) $fwrite(trace,"\\n");""",
        ),
        (
            "residue=0; fraction=0; p=8;",
            """residue=0; fraction=0; p=8;
            permitted=6'b000001<<pc;
            first_owner=-1; first_usb=-1; frames_seen=0;""",
        ),
        (
            "if(n>=24 && tv[pc]) begin",
            """// Observe every cycle from the first configured sample.
                    // No early peer ownership and no USB without a grant.
                    if((grant & members & ~permitted)!==0 ||
                       (enabled & members & ~grant)!==0) fail;
                    if(first_owner<0 && grant[pc]) first_owner=n;
                    if(first_usb<0 && enabled[pc]) first_usb=n;
                    if(first_owner>=0 && grant[pc]!==1) fail;
                    if(first_usb>=0 && enabled[pc]!==1) fail;
                    if(n>=24 && tv[pc]) begin""",
        ),
        (
            "if(n>=24) begin",
            """// Check the USB return row on every output-capable unit.
                // The all-input block has no such physical output.
                for(u=0;u<units;u=u+1)
                    if(logical(u)!=units-1 && dac[u][191:168]!==
                       (u==pc && first_usb>=0 && n>=first_usb+2 ? 24'h300000 : 24'd0)) fail;
                frames_seen=frames_seen+1;
                if(n>=24) begin""",
        ),
        (
            "rounds=rounds+1;",
            """$display("ACQUIRE owner=%0d usb=%0d frames=%0d",first_owner,first_usb,frames_seen);
            rounds=rounds+1;""",
        ),
        ("ready!==63", "(ready & members)!==members"),
        ("(n-5)*41237", "(n-units+1)*41237"),
        ("if(bad!==0", "if((bad & members)!==0"),
        (
            "grant!==(1<<pc) || enabled!==(1<<pc)",
            "(grant & members)!==(1<<pc) || (enabled & members)!==(1<<pc)",
        ),
        ("for(u=0;u<6;u=u+1)", "for(u=0;u<units;u=u+1)"),
        ("!==24'h060000", "!==(units*65536)"),
        ("(u!=5 &&", "(logical(u)!=units-1 &&"),
        ("if(meter_live!==63)", "if((meter_live & members)!==members)"),
        (
            '"LINE rate=%0d pc=%0d frames=76 checked=312 peak=%0d",48000<<rate,pc,maximum[pc]',
            '"ROSTER size=%0d rate=%0d leader=%0d pc=%0d peak=%0d",units,48000<<rate,leader,pc,maximum[pc]',
        ),
        ("if(checks!=rounds*312)", "$fclose(trace); if(checks!=rounds*52*units)"),
        ("PASS full_line", "PASS roster"),
    ]
    for old, new in edits:
        if src.count(old) != (2 if old == "ready!==63" else 1):
            raise ValueError("fixture changed " + old)
        src = src.replace(old, new)
    (folder / "roster.v").write_text(src, encoding="ascii", newline="\n")


def packet(units, rate, n):
    values = []
    for i in range(72):
        block, ch = divmod(i, 12)
        if block >= units:
            values.append(0)
        elif block == units - 1 or ch < 6:
            values.append((block + 1) * 65536 + ch * 257)
        else:
            values.append(((1262674 + 41237 * (n - units) + 3181 * i) % 2**24) - 2**23)
    return ethernet(Packet(1, 7, n, n, rate, 72, tuple(values)))


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def review(folder, units):
    root = folder / str(units)
    log = (root / "run.log").read_text()
    pairs = list(itertools.product([48000, 96000, 192000], range(units), range(units)))
    if (
        "FAIL" in log
        or f"PASS roster rounds={len(pairs)} checks={52 * units * len(pairs)}\n"
        not in log
    ):
        raise ValueError("incomplete roster " + str(units))
    actual = re.findall(
        r"^ROSTER size=(\d+) rate=(\d+) leader=(\d+) pc=(\d+) peak=(\d+)$",
        log,
        re.MULTILINE,
    )
    if [tuple(map(int, r)) for r in actual] != [(units, *p, 616) for p in pairs]:
        raise ValueError("case mismatch")
    starts = re.findall(
        r"^ACQUIRE owner=(\d+) usb=(\d+) frames=(\d+)$", log, re.MULTILINE
    )
    histogram = {}
    if len(starts) != len(pairs):
        raise ValueError("missing startup observations")
    for (fs, leader, pc), observed in zip(pairs, starts, strict=True):
        # The roster starts at sample 5. The first complete election tick
        # follows at sample 6. Branch scans and grants each move one hop.
        depth = max(leader, units - leader - 1)
        expected = 6 if pc == leader else 6 + depth + abs(leader - pc)
        if tuple(map(int, observed)) != (expected, expected, 76):
            raise ValueError(("acquisition", units, fs, leader, pc, observed, expected))
        key = str(expected)
        histogram[key] = histogram.get(key, 0) + 1
    with (root / "capture.hex").open() as f:
        for fs, leader, pc in pairs:
            for n in range(24, 76):
                raw = bytes.fromhex(f.readline())
                want = packet(units, fs, n)
                if raw != want:
                    i = next(
                        (i for i, (a, b) in enumerate(zip(raw, want)) if a != b),
                        min(len(raw), len(want)),
                    )
                    raise ValueError(
                        (
                            units,
                            fs,
                            leader,
                            pc,
                            n,
                            i,
                            raw[i : i + 12].hex(),
                            want[i : i + 12].hex(),
                        )
                    )
        if f.read():
            raise ValueError("extra record")
    return {
        "units": units,
        "pairs_per_rate": units**2,
        "cases": len(pairs),
        "reversed_order": sum((l + p) % 2 for _, l, p in pairs),
        "acquisition_frame_counts": histogram,
        "ownership_frames": 76 * len(pairs),
        "usb_row_checks": 76 * (units - 1) * len(pairs),
        "unit_frames": 52 * units * len(pairs),
        "capture_frames": 52 * len(pairs),
        "peak_cycles": 616,
        "observations": hashlib.sha256(
            "".join(
                line + "\n"
                for line in log.splitlines()
                if line.startswith(("ACQUIRE ", "ROSTER ", "PASS roster "))
            ).encode("ascii")
        ).hexdigest(),
        "capture": digest(root / "capture.hex"),
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    parser.add_argument("output", type=Path, nargs="?")
    args = parser.parse_args()
    folder = args.folder
    if not args.output:
        generate(folder)
        return
    files = {
        p: h
        for h, p in (
            line.split() for line in (folder / "sources").read_text().splitlines()
        )
    }
    expect = {
        "audit/full_line.v",
        "audit/roster.py",
        "audit/roster.sh",
        "audit/line_vectors.py",
        "reference_models/pc_peer.py",
        "reference_models/ethernet.py",
        "simulation/system.f",
        "build/vectors/system.arp",
        "build/vectors/system.cfg",
        *(
            s
            for s in Path("simulation/system.f").read_text().splitlines()
            if s.startswith("rtl/")
        ),
    }
    if set(files) != expect or any(digest(Path(p)) != h for p, h in files.items()):
        raise ValueError("input mismatch")
    rows = [review(folder, u) for u in range(2, 7)]
    report = {
        "engine": (folder / "version").read_text().strip(),
        "rates": [48000, 96000, 192000],
        "scenario": "Full systems. All ordered leader/gateway positions. Reverse logical blocks on odd pair sums. Group members share a tick. Inactive boxes held in reset. Check ownership each core cycle and the FLEX 8 output row at the end of every sample over 76 frames after configuration. Histogram uses zero-based frames. Compare last 52 with Python wire packets including FCS. No physical I/O.",
        "rows": rows,
        "totals": {
            k: sum(r[k] for r in rows)
            for k in (
                "cases",
                "unit_frames",
                "capture_frames",
                "reversed_order",
                "ownership_frames",
                "usb_row_checks",
            )
        },
        "files": files,
        "generated": {
            p: digest(folder / p)
            for p in ("roster.v", "line.hex", "system.cfg", "system.arp")
        },
    }
    args.output.write_text(
        json.dumps(report, indent=2) + "\n", encoding="ascii", newline="\n"
    )
    print(report["totals"])


if __name__ == "__main__":
    main()
