# SPDX-License-Identifier: MIT
"""One-step proof of the USB capture qualifier extracted from the integrated top."""

import hashlib
import json
import subprocess
import sys
from pathlib import Path

TOP = Path("rtl/top/betty_system.v")
PREFIX = """module check_capture(
    input wire clk,rst,attached,join_group,owner,synced,adc_valid,
    input wire [3:0] depth,
    output wire invariant,negative,full_wait,full_release
);
    wire permission=attached && (!join_group || owner);
    wire usb_enabled=permission && synced;
    // Model the legal FIFO read-domain occupancy and drive a visible word.
    wire [3:0] adc_depth=depth<=8 ? depth : 8;
    wire [287:0] raw={288{1'b1}};
"""
REFERENCE = """
    // Independent model. Count completed reads up to ten after the
    // occupancy observation. The first usable one has index depth+2.
    reg recheck,seen;
    reg [3:0] history;
    reg [4:0] need,taken;
    always @(posedge clk) begin
        if(rst)begin
            recheck<=0;seen<=0;history<=0;taken<=0;need<=0;
        end else if(!usb_enabled)begin
            recheck<=recheck || seen || !permission;
            history<=0;taken<=0;
        end else begin
            seen<=1;
            history<={history[2:0],1'b1};
            if(history==7)need<={1'b0,adc_depth}+5'd2;
            if(history==15 && adc_valid && taken<10)taken<=taken+1'b1;
        end
    end
    wire collecting=(history==0 && settle==4) || (history==1 && settle==3)
                 || (history==3 && settle==2) || (history==7 && settle==1);
    wire tracking=history==15 && settle==0 && need>=2 && need<=10 && taken<=10
                 && (taken>=need ? skip_adc==0 : skip_adc+taken+1==need);
    wire publish=!recheck || (history==15 && taken>=need);
    assign invariant=cold==!seen && (history==0 || seen) && capture_ready==publish &&
        recording=={288{publish}} &&
        (!recheck || (collecting && taken==0 && skip_adc==0) || tracking);
    assign full_wait=recheck && history==15 && need==10 && taken==9 && !capture_ready;
    assign full_release=recheck && history==15 && need==10 && taken==10 && capture_ready;
    assign negative=!full_release;
endmodule
"""


def proof(folder):
    folder.mkdir(parents=True)
    source = TOP.read_text()
    start = "    reg [2:0] settle;"
    end = "    audio_bridge #(8,2,0,0,1,1) controller"
    if source.count(start) != 1 or source.count(end) != 1:
        raise ValueError("capture qualifier moved")
    fragment = source[source.index(start) : source.index(end)]
    if not fragment.endswith("wire [287:0] recording=capture_ready ? raw : 288'd0;\n"):
        raise ValueError("unexpected output logic")
    if ".tx({96'd0,recording})" not in source:
        raise ValueError("capture data connection changed")
    code = (PREFIX + fragment + REFERENCE).encode("ascii")
    (folder / "proof.v").write_bytes(code)
    profile = (
        "-set rst 0 -set-at 1 rst 1 -set attached 1 -set-at 2 attached 0 "
        "-set join_group 0 -set synced 1 -set depth 8 -set adc_valid 1"
    )
    runs = {
        "reset": "-seq 2 -prove-skip 1 -set-at 1 rst 1 -prove invariant 1",
        "step": "-seq 2 -prove-skip 1 -set-at 1 invariant 1 -prove invariant 1",
        "ninth_read_blocked": f"-seq 16 -prove-skip 15 {profile} -prove full_wait 1",
        "tenth_read_passes": f"-seq 17 -prove-skip 16 {profile} -prove full_release 1",
        "negative": f"-seq 17 -prove-skip 16 {profile} -prove negative 1",
    }
    checks = {}
    for name, args in runs.items():
        expected = "FAIL" if name == "negative" else "SUCCESS"
        flag = "-falsify" if name == "negative" else "-verify"
        command = (
            "read_verilog proof.v; prep -top check_capture; sat " + args + " " + flag
        )
        log = subprocess.run(
            ["yosys", "-p", command],
            check=False,
            cwd=folder,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
        )
        (folder / (name + ".log")).write_bytes(log.stdout)
        status = [
            s
            for s in log.stdout.decode().splitlines()
            if s.startswith("SAT proof finished")
        ]
        if log.returncode or len(status) != 1 or expected not in status[0]:
            raise ValueError((name, status, log.stdout[-360:]))
        checks[name] = {"command": command, "status": status[0]}
    return {
        "scope": "Controller grant qualifier only. Legal ADC FIFO occupancy 0..8. Arbitrary read strobes and permissions. The proof assumes the four-cycle observation bounds old writes and at most one serial frame straddles a grant. Excludes the FIFO, clock crossings, endpoint queues and physical timing.",
        "tool": subprocess.check_output(["yosys", "-V"], text=True).strip(),
        "source": hashlib.sha256(TOP.read_bytes()).hexdigest(),
        "proof": hashlib.sha256(code).hexdigest(),
        "runner": hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
        "checks": checks,
    }


if __name__ == "__main__":
    data = proof(Path(sys.argv[1]))
    Path(sys.argv[2]).write_text(
        json.dumps(data, indent=2) + "\n", encoding="ascii", newline="\n"
    )
    print("PASS capture qualifier", list(data["checks"]))
