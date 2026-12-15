# SPDX-License-Identifier: MIT
"""Assemble a disposable Main candidate using only the issued external ports."""

import sys
from pathlib import Path

from stage import HERE, ROOT, replace, require
from stage import prepare as fixture

PATH = "rtl/betty_link/forwarding/link_path.v"
GROUP = "rtl/betty_link/management/system_group.v"
MIX = "rtl/mixer/system_mixer.v"
TOP = "rtl/top/betty_system.v"


def assemble():
    def patch(filename, *edits):
        return replace((ROOT / filename).read_text(), edits)

    path = patch(
        PATH,
        ("host_pcm\n);", "host_pcm,\n    output wire accepted\n);"),
        ("wire accepted, rejected", "wire rejected"),
    )
    group = patch(
        GROUP,
        (
            "network_up,host_session\n);",
            """network_up,host_session,
    output wire [31:0] pa_epoch,
    output wire [15:0] pa_generation,
    output wire [2:0] pa_units,pa_position,
    output wire pa_clear,pa_grant,accept_a,accept_b
);""",
        ),
        ("err_a,insert_mask,network_pcm);", "err_a,insert_mask,network_pcm,accept_a);"),
        (
            "err_b,insert_mask,network_pcm);",
            """err_b,insert_mask,network_pcm,accept_b);
    assign pa_epoch=epoch;
    assign pa_generation=active;
    assign pa_units=units;
    assign pa_position=position;
    assign pa_clear=clear;
    assign pa_grant=gateway_window;""",
        ),
    )
    mixer = patch(
        MIX,
        (
            "[31:0] status\n);",
            """[31:0] status,
    output wire pa_start,
    output wire [11:0] wet_valid,
    output wire [287:0] wet
);""",
        ),
        ("wire [287:0] wet;", "assign pa_start=phase==230;"),
        ("wire [11:0] wet_valid=", "assign wet_valid="),
    )
    stage = replace(
        (HERE / "stage.v").read_text(),
        [
            (
                "output reg fault\n);",
                """output reg fault,
    input wire [15:0] scene,
    output wire configured
);""",
            ),
            ("generation,16'd1,", "generation,scene,"),
            ("wire ready,configured,pending", "wire ready,pending"),
        ],
    )
    top = patch(
        TOP,
        (
            "    // Previous completed",
            (HERE / "pa_wires.vh").read_text() + "    // Previous completed",
        ),
        ("{48'b0,outputs[335:288],drive}", "{48'b0,physical_pair,drive}"),
        (
            "link_in,link_out,owner,active,aligned,network_up,host_session);",
            """to_group,from_group,owner,active,aligned,network_up,host_session,
        pa_epoch,pa_generation,pa_units,pa_position,pa_clear,pa_grant,accept_a,accept_b);""",
        ),
        (
            "outputs,audio_ready,mix_status);",
            "outputs,audio_ready,mix_status,pa_start,pa_valid,pa_wet);",
        ),
        (
            "            default: local_status<=0;",
            """            26: local_status<=pa_status;
            default: local_status<=0;""",
        ),
    )
    require(
        top.split(");", 1)[0] == (ROOT / TOP).read_text().split(");", 1)[0],
        "external ports",
    )
    return f"{path}\n{group}\n{mixer}\n{stage}\n{top}"


def prepare(folder):
    fixture(folder)
    (folder / "trial_top.v").write_text(assemble(), encoding="ascii", newline="\n")
    tb = folder / "tb_line_dsp.v"
    old = (HERE / "stage_probe.vh").read_text()
    observe = old[old.index("        assign panel") :]
    observe = observe.replace("=selected;", "=unit_box.selected;").replace(
        "stage.", "unit_box.stage."
    )
    observe += "        assign stage_fault[g]=unit_box.stage_fault;\n"
    new = replace(
        tb.read_text(),
        [
            (old, observe),
            ("genvar g,h;", "genvar g;\n    wire [31:0] pa_status[0:5];"),
            (".trial_main(selected),", ".status(pa_status[g]),"),
            (
                ".link_in(to_group),.link_out(from_group)",
                ".link_in({east,west}),.link_out(link[g])",
            ),
            (
                "    task configure;",
                (HERE / "pa_upload.vh").read_text() + "    task configure;",
            ),
            (
                "            broadcast(534,4);",
                "            upload_main;\n            broadcast(534,4);",
            ),
        ],
    )
    tb.write_text(new, encoding="ascii", newline="\n")
    files = [
        p
        for p in (ROOT / "simulation/system.f").read_text().splitlines()
        if p.startswith("rtl/")
    ]
    for name in (PATH, GROUP, MIX, TOP):
        require(files.count(name) == 1, name)
        files.remove(name)
    files += [
        "experiments/main_pair/" + n + ".v"
        for n in ("group_sum", "main_stream", "main_node", "main_pair", "pa_profile")
    ]
    (folder / "keep.f").write_text(
        "".join(x + "\n" for x in files), encoding="ascii", newline="\n"
    )


if __name__ == "__main__":
    prepare(Path(sys.argv[1]))
