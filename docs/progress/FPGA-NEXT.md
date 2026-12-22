# FPGA build status and next steps

**PCIe playback** · The [updated receiver](../../fpga/rtl/audio_interfaces/pcie_audio.v) rejects frames with nonzero PCM padding. Both rates passed fault injection and FIFO rollover tests. The [new combined route](../../fpga/docs/LIVE-C1.md#current-combined-build) matches all 51 saved Vivado inputs. Its 0.021 ns setup and 0.033 ns hold margins cover the modeled constraints.

**21 December 2026** · The [live C1 build](../../fpga/docs/LIVE-C1.md) and [MAIN review brief](../../hardware/MAIN-REVIEW-PROMPT.md) govern the next schematic review. The [21 December combined route](../../fpga/reports/audit/host-c1.json) passed the modeled setup and hold limits. The local checkpoint is `fpga/build/pcm7/route.dcp`. For review, inspect the generated PCIe clock selector, reset trees and missing external delays before hardware work. Use the [96 application pads](../../fpga/contracts/physical-pins.csv), six [dedicated GTP pins](../../fpga/contracts/gtp.csv) and translated SPI/SAI timing. Retain the earlier parallel work below as historical evidence.

The [Windows audio project](../../software/BETTY-Audio/README.md#windows-audio-backends) consumes both the 512-beat simulation trace and five synchronized SPI, token and endpoint status readings. Regenerate the traces with `bash fpga/scripts/pcie.sh` and run `.\software\BETTY-Audio\test.cmd interop` from the repository root. The audit compares both generated traces to the checked-in fixtures. Driver readiness, physical link training and actual DMA still require separate evidence.

## Historical parallel interface

**18 December 2026 · Revision AE** passed routing and timing on the [proposed parallel interface](../../fpga/reports/audit/vivado-AE-peer.json). All 81,270 nets routed. The FPGA still runs at 125/50/50 MHz. The external device on the 125 MHz bus must use a reference delayed by **2.50 ± 0.10 ns** relative to the FPGA clock pin. The selected phase was a parallel prototype requirement. It has not been measured.

**Use the right checkpoint.** In the local workspace open `fpga/build/vivado/aereg4/peer2500/route.dcp`. The parent `aereg4/route.dcp` uses the earlier 3 ns phase and fails hold. The [reproduction guide](../../fpga/projects/vivado/README.md#revision-ae-parallel-prototype) explains both reports.

## Which result can I use?

| Scope | Evidence | Meaning |
| --- | --- | --- |
| AE at 2.50 ns | [Final timing and CDC](../../fpga/reports/audit/vivado-AE-peer.json) | +0.015 ns setup, +0.044 ns hold, +2.870 ns pulse width. The checker verified all 187 pins, 104 input and 80 output delay pairs. The 624 critical FIFO payload flags remain visible. |
| AE at 3 ns | [Original routed timing](../../fpga/reports/audit/vivado-AE-routed.json) | All 76 parallel outputs missed hold. No internal hold violations. The final phase test reused this exact route. |
| AE digital tests | [34 benches](../../fpga/reports/audit/regression-AE.json), [six-unit traces](../../fpga/reports/audit/full-line-AE.json), [clock tests](../../fpga/reports/audit/diagnostic-clocks-AE.json) and [FIFO proof](../../fpga/reports/audit/fifo-proof-AE.json) | AC through AE matched the AB regression. Separate wrapper simulation checked 2,500 cycles. A physical link between boards remains untested. |
| AB mixer core | [Routed checkpoint summary](../../fpga/reports/audit/vivado-AB-routed.json) | 79,434 routed nets, zero errors, +0.087 ns setup and +0.020 ns hold. Only three clocks were constrained. |
| AC control logic | [34 benches](../../fpga/reports/audit/regression-AC.json) and [six-unit traces](../../fpga/reports/audit/full-line-AC.json) | The earlier regression and nine full-line cases still match AB. Separate tests exercised 3,072 eligibility combinations and FLEX 09 through the system register bus. |
| AC parallel prototype | [187 proposed connections](../../fpga/constraints/vivado/prototype.csv) and [98 other user pads](../../fpga/constraints/vivado/reservations.csv) | Vivado accepted the fixed LVCMOS18 locations. No external RAM. The first placement passed delay coverage but missed setup by 5.637 ns. The first routing attempt was stopped during hold repair. It has no final timing result. |

## Work in this order

1. **Understand the control boundaries.** Read [Mixer controls and hardware responsibilities](../architecture/CONTROL-PLAN.md). Start with the FLEX 09 example. The app requests a change, the FPGA holds the digital input and the supervisor checks the physical state. Keep the independent veto. Review the [connector voltage conflict](../research/POWER.md#connector-voltage-review) before any physical P48 experiment.
2. **Check the right interface.** Use the 187-signal CSV for the parallel prototype. Follow each row from port bit to clock, bank, ball, package function and I/O standard. The separate 112-pad estimate in the board explorer assumes future adapters. The spare pin names are reservations. They do not represent working peripheral connections.
3. **Check the timing boundary.** Follow [the registered bus specification](../../fpga/constraints/vivado/README.md#registered-interface-on-ae). Confirm the proposed peer can meet the phase, bus delay and pipeline latency. The existing control bus is a prototype interface. Implement the proposed SPI and three RGMII adapters and repeat timing before releasing a production schematic.
4. **Review the warnings.** Read [the clock crossing assessment](../../fpga/constraints/vivado/README.md#clock-crossing-assessment). Decide how the actual circuit guarantees glitch-free reset assertion and qualifies the edge of each TDM interface. Verify the independent analog inhibit and any new recovered-clock crossings in the design before release.
5. **Keep the passing reference.** Run the [checkpoint audit](../../fpga/projects/vivado/README.md#revision-ae-parallel-prototype) after a design change. Preserve the failed comparisons. Repeat all timing checks after any new phase, peer, pin or RTL selection. A 15 ps setup margin is small.
6. **Leave board work separate.** The electrical design still needs actual peripheral timing, compatible logic levels, clock distribution, board routing, thermal and independent safety review. Hardware validation is deferred.

## How to reproduce the digital checks

Run these commands from `fpga/` in a Bash environment with Python, Icarus and the project simulation tools. Run them one at a time. The first command checks the two pin tables against the contract and constraints. The second checks digital sequencing, including stopped clocks, stale tokens and isolation between channels.

```bash
python3 audit/prototype.py
bash audit/input_guard.sh
```

For an existing routed build, give the I/O checker its generated `io.rpt` as a file argument. Keep the complete build directory for the [Vivado checkpoint checks](../../fpga/projects/vivado/README.md). The large checkpoints are local build products. The handbook contains portable results.
