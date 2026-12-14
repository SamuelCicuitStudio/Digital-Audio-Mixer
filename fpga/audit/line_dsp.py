# SPDX-License-Identifier: MIT
"""Extend full_line with actual preset loads and per-strip PCM and gain checks."""

import hashlib
import json
import sys
from pathlib import Path

from lanes import RATES, Strip, configuration


def prepare(folder):
    folder.mkdir(parents=True, exist_ok=True)
    source = Path("audit/full_line.v").read_text()
    edits = [
        (
            "reg [31:0] cfg[0:758];",
            """reg [31:0] cfg[0:21059];
    integer traces, channel, audio;
    wire [287:0] wet_samples[0:5];
    wire [203:0] gain_samples[0:5];
    reg [287:0] launch_samples[0:5];""",
        ),
        (
            "assign grant[g]=",
            """always @(posedge clk) if(unit_box.mixer.launch)
            launch_samples[g]<=unit_box.mixer.adc;
        assign wet_samples[g]=unit_box.mixer.wet;
        assign gain_samples[g]=unit_box.mixer.gain;
        assign grant[g]=""",
        ),
        (
            '$readmemh("system.cfg",cfg);',
            """$readmemh("profiles.hex",cfg);
        traces=$fopen("strip.log","w");
        if(!traces) fail;""",
        ),
        (
            "for(j=0;j<585;j=j+1) broadcast(1024+j,cfg[j]);\n            broadcast(2048,0);",
            """for(channel=0;channel<12;channel=channel+1) begin
                broadcast(1,1<<channel);
                for(j=0;j<585;j=j+1)
                    broadcast(1024+j,cfg[(12*rate+channel)*585+j]);
                broadcast(2048,0);
            end""",
        ),
        ("d[32*i+:32]=cfg[t];", "d[32*i+:32]=cfg[(12*rate+11)*585+(t%585)];"),
        (
            "word=(i+1)*65536;\n                                mic[2*i+:2]=p%32<24 && word[23-p%32] ? 3 : 0;",
            """for(audio=0;audio<2;audio=audio+1) begin
                                    channel=p/32+8*audio;
                                    word=channel==0 ? (i+1)*65536 :
                                        ((channel%8==0 ? 0 : n)*137191+channel*3101147+i*1717141);
                                    mic[2*i+audio]=p%32<24 && word[23-p%32];
                                end""",
        ),
        (
            "default: src=12+(id/2)%6;",
            "default: src=id<72 ? 12+(id/2)%6 : 12+(id-74)%6;",
        ),
        (
            "                if(n==1 &&",
            """                for(u=0;u<6;u=u+1) begin
                    $fdisplay(traces,"%d %d %d %h %h %h %h",scenario,n,u,
                        launch_samples[u],wet_samples[u],gain_samples[u],dac[u]);
                end
                if(n==1 &&""",
        ),
        (
            '$display("PASS full_line',
            '$fclose(traces);\n        $display("PASS full_line',
        ),
    ]
    for old, new in edits:
        if source.count(old) != 1:
            raise ValueError(old)
        source = source.replace(old, new)
    (folder / "tb_line_dsp.v").write_text(source, encoding="ascii", newline="\n")
    words = [word for fs in RATES for i in range(12) for word in configuration(fs, i)]
    if len(words) != 21060:
        raise ValueError("incomplete banks")
    (folder / "profiles.hex").write_text(
        "".join(f"{w & 0xFFFFFFFF:08x}\n" for w in words),
        encoding="ascii",
        newline="\n",
    )


def signed_word(data, i):
    return (((data >> (i * 24)) & 0xFFFFFF) ^ 0x800000) - 0x800000


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def evaluate(folder):
    hashes = {}
    for record in (folder / "sources").read_text().splitlines():
        sha, path = record.split()
        if digest(Path(path)) != sha:
            raise ValueError(path)
        hashes[path] = sha
    reports = (folder / "run.log").read_text().splitlines()
    if not reports or any("FAIL" in s or "ERROR" in s for s in reports):
        raise ValueError("line fixture failed")
    rows = iter((folder / "strip.log").read_text().splitlines())
    count = wet_count = gain_changes = dac_count = driven = silent = 0
    for scenario in range(9):
        fs = RATES[scenario // 3]
        pc = (0, 2, 5)[scenario % 3]
        expected = f"LINE rate={fs} pc={pc} frames=76 checked=312 peak=616"
        if reports[scenario] != expected:
            raise ValueError(reports[scenario])
        strips = [
            [Strip(configuration(fs, lane)) for lane in range(12)] for _ in range(6)
        ]
        exercised = set()
        for n in range(76):
            for u in range(6):
                fields = next(rows).split()
                if tuple(map(int, fields[:3])) != (scenario, n, u):
                    raise ValueError("order")
                raw, wet, gains, dac = (int(v, 16) for v in fields[3:])
                for i, model in enumerate(strips[u]):
                    x = signed_word(raw, i)
                    actual = signed_word(wet, i)
                    measured = (gains >> (17 * i)) & 0x1FFFF
                    if x:
                        exercised.add((u, i))
                        driven += 1
                    if u < 5 and i >= 6:
                        if x or actual:
                            raise ValueError("inactive input")
                        silent += 1
                    y, _, gain, *_ = model.apply(x, 0, mix=32)
                    if (actual, measured) != (y, gain):
                        raise ValueError(
                            (scenario, n, u, i, x, actual, y, measured, gain)
                        )
                    if n >= 24 and u < 5 and 2 <= i < 6:
                        if signed_word(dac, i + 6) != y:
                            raise ValueError(
                                ("send", scenario, n, u, i, y, signed_word(dac, i + 6))
                            )
                        dac_count += 1
                    count += 1
                    wet_count += int(x != y)
                    gain_changes += int(gain != 32768)
        if exercised != {(u, i) for u in range(6) for i in range(12 if u == 5 else 6)}:
            raise ValueError(("missing stimulus", scenario))
    if (
        next(rows, None) is not None
        or reports[9] != "PASS full_line rounds=9 checks=2808"
        or not (wet_count and gain_changes)
    ):
        raise ValueError("trace coverage")
    return {
        "scope": "Verilator. Six units, 42 driven inputs plus 30 output positions, 72 concurrent strips, 12 different presets per rate. Integer oracle takes actual launch samples. Only selected capture bytes, routes and sends are verified. Ideal link timing. No analog or host hardware.",
        "simulator": (folder / "version").read_text().strip(),
        "sha256": hashes,
        "files": {
            f: digest(folder / f)
            for f in [
                "profiles.hex",
                "tb_line_dsp.v",
                "line.hex",
                "strip.log",
                "system.arp",
            ]
        },
        "traces": reports[:10],
        "wet_and_gain_checks": count,
        "samples_with_nonzero_input": driven,
        "samples_differing_from_input": wet_count,
        "gains_differing_from_unity": gain_changes,
        "inactive_lane_checks": silent,
        "processed_flex_checks": dac_count,
    }


if __name__ == "__main__":
    path = Path(sys.argv[1])
    if len(sys.argv) == 2:
        prepare(path)
    else:
        result = evaluate(path)
        Path(sys.argv[2]).write_text(
            json.dumps(result, indent=2) + "\n", encoding="ascii", newline="\n"
        )
        print(result["wet_and_gain_checks"], result["processed_flex_checks"])
