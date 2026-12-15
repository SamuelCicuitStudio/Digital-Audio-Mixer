# ASIC portability and IP review

[Measured modules](../reports/audit/portability.json) · [Source checks](../reports/audit/quality.json) · [T hierarchy](../reports/audit/structure-T.json) · [Audit](FPGA-ENGINEERING-AUDIT.md)

**Keep the FPGA implementation as the reference.** The six experiments below demonstrate generic elaboration and simple logic mapping. There is no process, die area, cell timing, power, yield or manufacturing estimate. An ASIC would need a separately qualified technology library and memory architecture.

## Revision U

The [U module check](../reports/audit/portability-U.json) reproduces the six isolated mapping results below after the USB startup change. The gateway is outside those six modules. Use the [U hierarchy](../reports/audit/structure-U.json) and [U source inventory](../reports/audit/quality-U.json) to review its logic. The original reports above remain tied to revision T.

## Experiment

[The script](../audit/portable.sh) specializes each default top from the same 40 RTL files, flattens it, retains abstract memories, performs technology-independent optimization, maps logic through ABC and runs structural checks. [The reader](../audit/portable.py) verifies the complete source hashes, compares cell counts between netlist and statistics, and measures combinational logic depth between ports, registers or memory boundaries. Two executions of the fast mapping flow reproduced the same report.

| Isolated default module | Simple gates | Register bits | Memory bits | Maximum logic levels | Largest non-clock input load count |
| --- | ---: | ---: | ---: | ---: | ---: |
| stream_biquad | 10,459 | 851 | 0 | 34 | 453 |
| sample_gain | 3,962 | 94 | 0 | 36 | 67 |
| linked_dynamics | 18,201 | 1,131 | 16,384 | 38 | 221 |
| bus_mac | 6,078 | 277 | 0 | 34 | 62 |
| route_table | 832 | 119 | 55,296 | 29 | 66 |
| link_rx | 14,406 | 2,753 | 0 | 19 | 2,615 |

The mapping counts AND, OR, XOR, NOT and multiplexer cells with unit weight. A level has no time unit. The largest load is a count of non-clock cell input connections to one net. A physical flow must buffer and time those nets. Examine the LINK load and arithmetic cones first. The abstract arrays are synchronous one-read/one-write 1,024 × 16 and 2,048 × 27. No memory access delay enters that depth count. The probe includes the historical dynamics module at its default parameters. The live top instantiates independent mono strips. Do not multiply isolated cell counts by twelve or add them to the Artix utilization.

Run from `fpga/` with Yosys 0.33 and ABC available. Use fresh output paths. The structural step also requires Verilator and the Python inventory uses Python 3.10+ and a Git checkout.

```bash
bash audit/portable.sh build/portable
python3 audit/portable.py build/portable build/portability.json
cmp build/portability.json reports/audit/portability-U.json
bash audit/structure.sh build/structU build/structure-U.json
cmp build/structure-U.json reports/audit/structure-U.json
python3 audit/quality.py build/structU build/quality.json
cmp build/quality.json reports/audit/quality-U.json
python3 audit/prove_round.py build/proof build/round.json
```

The review environment had no `openroad`, `openlane`, `sta` or `opensta` executable on the Linux path. No project Liberty, LEF, RC corners, SRAM compiler views, pad library or process design kit were supplied. OpenSTA path analysis and OpenROAD/OpenLane placement, routing and extraction remain untested. Install tools and agree on a legally usable target and corners before comparing architectures by area or frequency. Require equivalence, constraints, test structures, power intent and post-layout timing through every generated block.

## Separation by function

The [source inventory](../reports/audit/quality.json) found no explicit vendor primitive references in its scan, no HDL initial block or memory file preload, and four synchronization attributes in two source files. The [mapped FPGA](../reports/audit/baseline-map.json) uses inferred DSP, BRAM, distributed RAM and global buffers. Inference is already a technology dependency.

| Boundary | Preserve | Require in another technology |
| --- | --- | --- |
| Arithmetic | [Signed rounding](FIXED-POINT-STRATEGY.md), gain, accumulator width, saturation flag, result cycle and valid | Pipelined multiplier and MAC wrappers with bit equivalence across parameter sets. Replace inferred DSP48 placement and retest fused operations. |
| RAM and ROM | [State and history](MEMORY-ARCHITECTURE.md), port order, width, masks, old-data reads and latency | Synchronous one- and two-port SRAM or verified banks. Specify simultaneous accesses and collisions. Keep writable coefficient tables separate from constants. Use a ROM macro or explicit constant decoder only for immutable tables. Add memory test and optional repair. |
| FIFO and CDC | [Gray pointers](../rtl/synchronization/frame_fifo.v), full and empty rules, flush on loss | Qualified dual-clock memory, characterized synchronizers, placement constraints, Gray maximum delay and skew. Replace ASYNC_REG and SHREG_EXTRACT with the library flow. Verify reset crossings and metastability targets. |
| Clocks and reset | [Clock contract](CLOCK-ARCHITECTURE.md) and synchronous enables | Technology PLL, clock trees, isolation, power-on reset and synchronized release in each domain. Use characterized integrated clock gates with scan enable only after enable equivalence. No logic-derived clock gating. Invalid RAM contents must remain masked through startup and after a partial reset. |
| Physical I/O | [TDM marker and sample roles](FPGA-INTERFACES.md), packet and timestamp boundaries | Replace any future SelectIO, DDR capture, delay elements and clock forwarding with qualified pad cells and timing wrappers. Include voltage domains, ESD, test mode and board timing. Isolate PHY macros from packet logic. |
| Memory controller | Deadline-bounded, tagged request and return with dry fallback | A separately licensed controller and PHY, or external memory service. ISE MIG data was examined for compatibility only. No generated solution enters portable logic. |
| Debug and boot | Versioned counters, readback, controlled mute, recovery | Separate manufacturing scan, boundary scan, memory BIST, secure service permissions and boot integrity. FPGA configuration recovery does not define ASIC boot. |

## Programmable processing

Keep the sample clock, framing, fault response and admission limits in bounded hardware. The current schedule already separates a programmable route table, parameter banks and fixed arithmetic. First prototype a shared MAC path with state addresses, explicit scale, rounding and saturation. Change the processing graph and coefficient memory independently from executable instructions.

| Option | Fits | Cost and failure test |
| --- | --- | --- |
| Parameterized pipelines | Fixed EQ topology, gains and dynamics, deterministic latency | Verify each parameterization. A changed primitive or wider word can require new silicon. |
| Scheduled graph of fixed kernels | Reroute, bypass, share an effect, move an analysis tap | A graph compiler must allocate ports, reject cycles including transitions and prove all per-rate deadlines. |
| Bounded microprogram | Delay taps, FIR, biquad chains, short modulation or gain algorithms using existing operations | Add program store, state and parameter banks, instruction checks, context tags, bus arbitration and a watchdog. Test interrupted update and illegal addresses. |
| General CPU | Management, noncritical optimization, user interface | Operating system and cache delays are unsuitable for the mandatory sample schedule. Keep this work on the external controller. |

A useful first instruction can name one operation, two operands, a destination, state index and shift. Hardware bounds every address, limits instruction count per block, validates the program version and switches banks only at a dated boundary. Allocate the full worst-case path including both sides of a fade, memory misses, state hazards and writeback. Reject unbounded loops. Expired optional work returns to aligned dry audio. Reserve reset, link, safety and routing authority outside this engine. A verified instruction update could add algorithms using existing operations within the same precision, state, I/O and time limits. A new transform, long adaptive tail or extra interface can still need new hardware. The [isolated experiments](PHASE-8-RESULTS.md) cannot authorize a program in the integrated design.

## Source and licensing boundary

[Repository terms](../../LICENSE) distinguish hardware, scripts and documentation. The [scan](../audit/quality.py) checks tracked FPGA file types and Python imports and inspects the actual RTL headers. No downloaded Ethernet core, third-party DSP implementation, generated controller or encrypted netlist was identified in the reviewed hierarchy. [MAC](../rtl/ethernet/mac_rx.v), [filters](../rtl/dsp/filters/strip_eq.v) and [LINK](../rtl/betty_link/forwarding/link_path.v) are source in the repository. The algorithms in the Python models are test references. No Python package is linked into the described hardware. A header check cannot establish authorship or patent clearance.

| Material | Terms checked | Commercial and silicon decision |
| --- | --- | --- |
| Original HDL, constraints and HDL tests | [CERN-OHL-P-2.0](../../LICENSES/CERN-OHL-P-2.0.txt), [published terms](https://spdx.org/licenses/CERN-OHL-P-2.0.html) sections 3 and 4 | The license permits making and selling products including implementations of covered designs. Preserve notices and dated modification records. Provide recipients the applicable notices. This applies to the original covered work only. |
| Original software and handbook | [MIT](https://opensource.org/license/mit), [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) | Retain software copyright and permission notices. Attribute reused handbook material, link the license and identify changes. |
| Test scripts and numerical references | [Python PSF](https://docs.python.org/3/license.html), [NumPy BSD](https://numpy.org/doc/stable/license.html), [SciPy modified BSD](https://scipy.org/about/), [Matplotlib license](https://matplotlib.org/stable/project/license.html) | Development dependencies. Check notices for the exact distributions, linked numerical libraries, fonts and data before redistributing packages. |
| Open simulators | [Icarus GPL-2.0-or-later](https://github.com/steveicarus/iverilog/blob/master/COPYING), [Verilator Artistic-2.0 or LGPL-3.0](https://verilator.org/guide/latest/copyright.html) | Test locally. No simulator executable or generated C++ runtime is part of BETTY. Review tool and runtime obligations if distributing a simulator. |
| Generic synthesis | [Yosys ISC](https://github.com/YosysHQ/yosys/blob/main/COPYING), [Berkeley ABC notice](https://github.com/berkeley-abc/abc/blob/master/copyright.txt) | Local analysis with published aggregate results. Check all bundled component licenses for redistribution. |
| ISE 14.7, ISim, XST, MAP, PAR, TRCE and device catalog | [Vendor installation and IP agreements](https://www.amd.com/content/dam/xilinx/support/documents/sw_manuals/xilinx14_7/irn.pdf#page=42) | Proprietary toolchain. Keep tools, licenses, models and library files outside the release. ASIC reuse of vendor IP is **unapproved**. Obtain specific written rights or replace it. |
| Future PHY, memory, ROM, DSP library, process or test IP | No package selected or rights established | Require per-block source, modification, redistribution, foundry transfer, mask production, royalties and product sale rights before release. Review standards, patents and provenance separately. |

The table covers direct engineering dependencies. Shell, Git, OS, compilers and the VM are host infrastructure. A commercial release needs a versioned materials list including transitive components, an attribution bundle, supplier terms, modifications and a review of the applicable agreements. No third-party technology is cleared for tape-out by this inventory.
