# SPDX-License-Identifier: MIT
"""Generate a disposable six-unit candidate from the audited full-line fixture."""

import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT / "audit"))
import line_dsp


def require(condition, reason):
    if not condition:
        raise ValueError(reason)


def replace(text, edits):
    for old, new in edits:
        require(text.count(old) == 1, old)
        text = text.replace(old, new)
    return text


def prepare(folder):
    line_dsp.prepare(folder)
    # Feed only the final Main pair into the original DAC queue. Leave the
    # original rows visible to all of the earlier line assertions.
    top = replace(
        (ROOT / "rtl/top/betty_system.v").read_text(),
        [
            (
                "module betty_system(",
                "module betty_system(\n    input wire [47:0] trial_main,",
            ),
            ("{48'b0,outputs[335:288],drive}", "{48'b0,trial_main,drive}"),
        ],
    )
    (folder / "trial_top.v").write_text(top, encoding="ascii", newline="\n")
    edits = [
        (
            "    genvar g;",
            """    genvar g,h;
    integer events,port,pa_cycles;
    reg [2:0] pa_owner;
    reg dense;
    reg [3503:0] network_bytes;
    wire [9:0] flags[0:5];
    wire [319:0] stats[0:5];
    wire [5:0] sum_event,pair_event,stage_fault,acquired,writing,active_path;
    wire [48:0] accepted_sum[0:5];
    wire [65:0] pair_result[0:5];
    wire [47:0] panel[0:5];
    wire [1:0] physical[0:5];
    reg [255:0] lane0[0:5],lane1[0:5];
    reg [48:0] sums;
    reg [65:0] results;
    reg [5:0] summed,finished;""",
        ),
        (
            "        betty_system unit_box(",
            (HERE / "stage_probe.vh").read_text()
            + "        betty_system unit_box(.trial_main(selected),",
        ),
        (
            ".link_in({east,west}),.link_out(link[g])",
            ".link_in(to_group),.link_out(from_group)",
        ),
        (
            'traces=$fopen("strip.log","w");',
            """traces=$fopen("strip.log","w");
        dense=$test$plusargs("dense");
        events=$fopen("pa.log","w");
        if(events==0) fail;""",
        ),
        (
            "            rate=scenario/3;",
            """            rate=scenario/3;
            case(scenario%6)
                0: pa_owner=3;
                1: pa_owner=5;
                2: pa_owner=1;
                3: pa_owner=4;
                4: pa_owner=0;
                default: pa_owner=2;
            endcase""",
        ),
        (
            "                bytes=0;",
            """                bytes=0;
                summed=0; finished=0; sums=0; results=0; network_bytes=0;
                pa_cycles=0;""",
        ),
        (
            "                            fs=p==255;",
            """                            fs=p==255;
                            for(port=0;port<6;port=port+1)begin
                                lane0[port]={lane0[port][254:0],physical[port][0]};
                                lane1[port]={lane1[port][254:0],physical[port][1]};
                                if(p==255 && n>0)
                                    $fdisplay(events,"WIRE %0d %0d %0d %h %h",
                                        scenario,n,port,lane0[port],lane1[port]);
                            end""",
        ),
        (
            "                    if(n>=24 && tv[pc])",
            """                    if(stage_fault!==0)begin
                        $display("ERROR stage fault %b %b %b",stage_fault,acquired,writing);
                        fail;
                    end
                    if(sum_event!==0)begin
                        if(t!=10 || sum_event!==(1<<pa_owner) || summed!=0)fail;
                        summed=sum_event; sums=accepted_sum[pa_owner];
                    end
                    if(pair_event!==0)begin
                        if(t!=210 || pair_event!==summed || finished!=0)fail;
                        finished=pair_event; results=pair_result[pa_owner];
                        pa_cycles=t;
                    end
                    if(n>=24 && tv[pc])""",
        ),
        (
            "                for(u=0;u<6;u=u+1) begin\n                    $fdisplay(traces,",
            """                if(summed!==finished || writing!==finished ||
                    (n>=24 && finished!==(1<<pa_owner)))fail;
                $fdisplay(events,"PA %0d %0d %0d %0d %h %h %h %h %h %h %0d",
                    scenario,n,pc,pa_owner,active_path,summed,sums,results,
                    panel[pa_owner],acquired,pa_cycles);
                if(n>=24)$fdisplay(events,"NET %0d %0d %h",scenario,n,network_bytes);
                for(u=0;u<6;u=u+1) begin
                    $fdisplay(events,"Q %0d %0d %0d %h %h",scenario,n,u,flags[u],stats[u]);
                    if(u!=pa_owner && panel[u]!==0)fail;
                    $fdisplay(traces,""",
        ),
        ("broadcast(536,64);", "broadcast(536,dense ? 0 : 64);"),
        ("(i==5 ? 4095 : 63)", "((dense || i==5) ? 4095 : 63)"),
        ("(u!=5 && (dac[u]", "(!dense && u!=5 && (dac[u]"),
        (
            "                        byte_out=tx[pc];",
            """                        byte_out=tx[pc];
                        network_bytes={network_bytes[3495:0],byte_out};""",
        ),
        ("        $fclose(traces);", "        $fclose(events); $fclose(traces);"),
    ]
    bench = replace((folder / "tb_line_dsp.v").read_text(), edits)
    (folder / "tb_line_dsp.v").write_text(bench, encoding="ascii", newline="\n")


if __name__ == "__main__":
    path = Path(sys.argv[1])
    if len(sys.argv) == 2:
        prepare(path)
    else:
        from stage_check import evaluate

        report = evaluate(path)
        Path(sys.argv[2]).write_text(
            json.dumps(report, indent=2) + "\n", encoding="ascii", newline="\n"
        )
