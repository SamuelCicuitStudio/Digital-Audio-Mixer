# SPDX-License-Identifier: MIT
"""Validate inductive base, step and negative control and the separate fault test."""

import hashlib
import json
import re
import sys
from copy import copy
from dataclasses import replace
from pathlib import Path

sys.path.insert(0, str(Path("reference_models").resolve()))
sys.path.insert(0, str(Path("tests/regression").resolve()))
from flex_policy import Approval, Interlock
from test_flex_policy import challenge


def replay(folder):
    pairs = [
        tuple(int(v, 16) for v in line.split())
        for line in (folder / "readback.txt").read_text().splitlines()
    ]
    if len(pairs) != 4097 * 3 + 1:
        raise ValueError("status length")
    fault_txn, fault_status = pairs.pop()
    gate = Interlock(1, 1, 63, 0)
    rejected = 0
    for i in range(4097):
        target = 62 + i % 2
        identity = gate.begin(target, 8 * i, 8 * i + 7)
        for j, stage in enumerate((3, 4, 6)):
            txn, status = pairs[i * 3 + j]
            now = 8 * i + j + 1
            receipt = Approval(
                *identity, target, stage, True, True, stage != 6, True, stage != 3
            )
            if not gate.inhibit:
                raise ValueError("early release")

            def refusal(
                r=receipt,
                a=txn,
                b=status,
                c=txn,
                when=now,
                current=gate,
                retry=(receipt, txn, status, txn, now),
            ):
                test = copy(current)
                try:
                    test.approve(r, a, b, c, when)
                except ValueError:
                    if test.inhibit and test.fault:
                        try:
                            test.approve(*retry)
                        except ValueError:
                            return 1
                raise ValueError("unsafe approval")

            if i in (0, 4096):
                if i == 4096:
                    if pairs[j] != (txn, status):
                        raise ValueError("expected wrap")
                    rejected += refusal(replace(receipt, generation=1))
                rejected += refusal(replace(receipt, boot=2))
                rejected += refusal(replace(receipt, target=63))
                rejected += refusal(replace(receipt, stage=7))
                rejected += refusal(when=8 * i + 7)
                rejected += refusal(when=8 * i - 1)
                rejected += refusal(c=txn ^ 1)
                rejected += refusal(a=txn | (7 << 24), c=txn | (7 << 24))
                for bit in range(24):
                    rejected += refusal(b=status ^ (1 << bit))
                for field in (
                    "inhibited",
                    "isolated",
                    "physical_readback_ok",
                    "mapping_ready",
                    "old_path_drained",
                ):
                    if getattr(receipt, field):
                        rejected += refusal(replace(receipt, **{field: False}))
            ack = gate.approve(receipt, txn, status, txn, now)
            expected = (
                None
                if stage == 6
                else ((0x51 if stage == 3 else 0xA2) << 24) | (txn & 0xFFFFFF)
            )
            if ack != expected or gate.inhibit != (stage != 6):
                raise ValueError("wrong outcome")
            rejected += refusal()
    gate.idle_readback(txn, status, txn, now + 1)
    try:
        gate.idle_readback(fault_txn, fault_status, fault_txn, now + 2)
    except ValueError:
        if not gate.inhibit or not gate.fault or fault_txn >> 24 != 7:
            raise
    else:
        raise ValueError("invalid idle state not caught")
    return {
        "illegal_idle_detected": True,
        "transactions": gate.generation,
        "malformed_inputs_rejected": challenge(pairs[:3]),
        "rtl_readbacks": len(pairs),
        "latched_faults_in_independent_trials": rejected,
        "expected_token_collision_rejections": 3,
        "model_only": True,
    }


def collect(folder):
    files = [
        "rtl/top/betty_system.v",
        "audit/flex_proof.v",
        "audit/flex_proof.sh",
        "audit/flex_limits.v",
    ]
    hashes = {f: hashlib.sha256(Path(f).read_bytes()).hexdigest() for f in files}
    for filename in ("inputs", "limits.sources"):
        rows = [s.split() for s in (folder / filename).read_text().splitlines()]
        expected = [files[0], files[1] if filename == "inputs" else files[3]]
        if rows != [[hashes[f], f] for f in expected]:
            raise ValueError("source mismatch")
    proof = {}
    for task, initial, prop, witness in (
        ("base", "rst", "step", False),
        ("inductive", "invariant", "step", False),
        ("witness", "invariant", "negative", True),
        ("containment", "fault", "contained", False),
        ("stuck", "fault", "escaped", True),
    ):
        text = (folder / (task + ".log")).read_text()
        result = "model found: FAIL!" if witness else "no model found: SUCCESS!"
        if (
            text.count("SAT proof finished") != 1
            or "SAT proof finished - " + result not in text
            or "Import proof-constraint: " + chr(92) + prop + " = 1'1" not in text
            or "Import set-constraint for this timestep: "
            + chr(92)
            + initial
            + " = 1'1"
            not in text
        ):
            raise ValueError(task)
        m = re.search(r"Solving problem with (\d+) variables and (\d+) clauses", text)
        proof[task] = {
            "assume_first": initial,
            "check_second": prop,
            "verdict": "expected counterexample" if witness else "proved",
            "variables": int(m[1]),
            "clauses": int(m[2]),
        }
    trace = (folder / "limits.log").read_text().splitlines()
    expected = "PASS flex_limits transactions=4097 first_reused=4097 fault_muted_ticks=65 reset_recovered=1"
    if (
        not trace
        or trace[0] != expected
        or any("FAIL" in r or "ERROR" in r for r in trace)
    ):
        raise ValueError(trace)
    return {
        "scope": "Legal binary transitions from reset and separate containment from arbitrary state 7 with reset low. Token wrap and illegal state injection in simulation. No implemented supervisor, analog or physical test.",
        "sources": hashes,
        "formal": (folder / "version").read_text().strip(),
        "proof": proof,
        "offline_supervisor": replay(folder),
        "policy_sha256": hashlib.sha256(
            Path("reference_models/flex_policy.py").read_bytes()
        ).hexdigest(),
        "checkers": {
            f: hashlib.sha256(Path(f).read_bytes()).hexdigest()
            for f in ("audit/flex_limits.py", "tests/regression/test_flex_policy.py")
        },
        "readback_sha256": hashlib.sha256(
            (folder / "readback.txt").read_bytes()
        ).hexdigest(),
        "simulation": (folder / "iv.version").read_text().splitlines()[0],
        "observed": expected,
        "limitations": [
            "Low 24 bits repeat at transaction 4097 for an alternating mask.",
            "Tested only the invalid state 7. A different legal encoding can evade this check.",
        ],
    }


if __name__ == "__main__":
    data = collect(Path(sys.argv[1]))
    Path(sys.argv[2]).write_text(
        json.dumps(data, indent=2) + "\n", encoding="utf8", newline="\n"
    )
    print(data["observed"])
