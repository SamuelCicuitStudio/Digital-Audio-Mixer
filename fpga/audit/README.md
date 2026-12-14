# Engineering audit checks

Run from `fpga` on the revision under test. The baseline is `a8a760f`. To reproduce the baseline, use an isolated checkout of that revision with this `audit` directory and `simulation/system/tb_interrupted.v` copied in. Keep distinct build directories for old and new designs. The system UCF covers internal periods only.

```sh
python3 scripts/prepare.py
bash scripts/verify_all.sh iverilog >build/auditBaseline.log
python3 audit/recheck.py reports/implementation/S028-regression.json build/auditBaseline.log build/rechecked.json
bash audit/structure.sh build/structure
```

The last command uses Verilator and Yosys. It compares the ISE and HDL manifests, counts the specialized hierarchy, runs structural checks and performs an independent hierarchical xc7 mapping. Older Verilator recognizes `mailbox` as a reserved name. Only the temporary lint copies rename that identifier. The Yosys passes use the actual project sources. Neither the cell counts nor lint warnings represent a routed implementation.

## Network and host timing

Run `python3 audit/network_study.py build/host-model.json` with Python 3.11 or newer, then `bash scripts/verify.sh iverilog jitter priority network duplex system linked`. Use the run directory printed by the script with `python3 audit/subset.py build/network.json build/iverilog.XXXXXX`. The host test binds to localhost and generates deterministic packet and clock scenarios. The same subset command can export `meters guard mono strip_live strip roles system linked` from one or more disjoint passing runs.

## Interrupted frame

```sh
grep '^rtl/' simulation/system.f >build/dut.f
iverilog -g2001 -Wall -s tb_interrupted -o build/race -f build/dut.f simulation/system/tb_interrupted.v
vvp build/race >build/race.log
cat build/race.log
grep -q '^PASS interrupted ' build/race.log && ! grep -q FAIL build/race.log
```

Expect the final check to fail on `a8a760f`. Verilog `$finish` alone does not set a nonzero process status. Inspect the test sentinel. See the [issue register](../docs/FPGA-ENGINEERING-AUDIT.md) for the observed failures.
