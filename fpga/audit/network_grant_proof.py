# SPDX-License-Identifier: MIT
"""Induction over the complete PCM72 receiver with an extra observation port."""

import hashlib
import json
import subprocess
import sys
from pathlib import Path

SOURCE = Path("rtl/ethernet/mac_rx.v")
CRC = Path("rtl/core/crc32_byte.v")

MONITOR = """
    // Consecutive authorized bytes form a prefix. The end-of-frame edge
    // and the two checksum stages must also have continuous permission.
    reg seen,prefix_ok;
    reg [2:0] ended_ok;
    always @(posedge clk) begin
        if (rst) begin
            seen<=0;
            prefix_ok<=0;
            ended_ok<=0;
        end else begin
            seen<=valid;
            prefix_ok<=valid && permit_audio && (!seen || prefix_ok);
            ended_ok<=permit_audio ? {ended_ok[1:0],prefix_ok && !valid} : 0;
        end
    end
    assign invariant = seen==running && prefix_ok==(running && frame_allowed) &&
        (check!=1 || (!running && check_allowed==ended_ok[0])) &&
        (check!=2 || check_allowed==ended_ok[1]) &&
        (!audio || ended_ok[2]);
endmodule

module check_network_grant(
    input wire clk,rst,valid,permit_audio,
    input wire [7:0] data,rate,
    input wire [47:0] dst,src,
    input wire [31:0] local_ip,peer_ip,epoch,
    input wire consume,
    output wire invariant
);
    mac_rx #(72) dut(.clk(clk),.rst(rst),.valid(valid),.data(data),
        .device_mac(dst),.peer_mac(src),.device_ip(local_ip),.peer_ip(peer_ip),
        .generation(epoch),.rate(rate),.consume(consume),
        .permit_audio(permit_audio),.invariant(invariant));
endmodule
"""


def instrument(text):
    port = "    input wire permit_audio"
    if text.count(port) != 1 or text.count("endmodule") != 1:
        raise ValueError("receiver declaration changed")
    return text.replace(port, port + ",\n    output wire invariant").replace(
        "endmodule", MONITOR
    )


def proof(out):
    out.mkdir()
    code = instrument(SOURCE.read_text())
    neg = "audio<=check_allowed && permit_audio;"
    if code.count(neg) != 1:
        raise ValueError("unexpected qualifier")
    (out / "dut.v").write_text(code, encoding="ascii", newline="\n")
    (out / "mutant.v").write_text(
        code.replace(neg, "audio<=1;"), encoding="ascii", newline="\n"
    )
    (out / "crc.v").write_bytes(CRC.read_bytes())
    results = {}
    for test in ("reset", "step", "without_gate"):
        negative = test == "without_gate"
        file = "mutant.v" if negative else "dut.v"
        assumption = "rst" if test == "reset" else "invariant"
        command = (
            f"read_verilog crc.v {file}; prep -top check_network_grant -flatten; "
            f"sat -seq 2 -prove-skip 1 -set-at 1 {assumption} 1 -prove invariant 1 "
            + ("-falsify" if negative else "-verify")
        )
        run = subprocess.run(
            ["yosys", "-p", command],
            cwd=out,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
        )
        (out / (test + ".log")).write_bytes(run.stdout)
        status = [
            line
            for line in run.stdout.decode().splitlines()
            if line.startswith("SAT proof finished")
        ]
        word = "FAIL" if negative else "SUCCESS"
        if run.returncode or len(status) != 1 or word not in status[0]:
            raise ValueError((test, status, run.stdout[-450:]))
        results[test] = {"command": command, "solver": status[0]}
    return {
        "scope": "Induction on PCM72 mac_rx. A valid audio event requires uninterrupted permission from first byte through parser acceptance. Assumes synchronous inputs and an initial reset. Queue handoff, physical clocks and packets transmitted entirely under a new permission are outside this proof.",
        "tool": subprocess.check_output(["yosys", "-V"], text=True).strip(),
        "sources": {
            str(p.as_posix()): hashlib.sha256(p.read_bytes()).hexdigest()
            for p in (SOURCE, CRC, Path("audit/network_grant_proof.py"))
        },
        "instrumented": hashlib.sha256(code.encode()).hexdigest(),
        "checks": results,
    }


if __name__ == "__main__":
    report = proof(Path(sys.argv[1]))
    Path(sys.argv[2]).write_bytes((json.dumps(report, indent=2) + "\n").encode())
    print("PASS permission proof", list(report["checks"]))
