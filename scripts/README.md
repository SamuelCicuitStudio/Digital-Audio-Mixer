# BETTY project scripts

Run commands from the repository root. Use the subsystem folder below to find a tool. Keep product code and design inputs with their project. A helper that reads those inputs should resolve them relative to the checkout, regardless of the working directory.

| Folder | Responsibility | Example |
| --- | --- | --- |
| handbook | Offline handbook, illustrations and PDF review | `python -B scripts/build_handbook.py --check` |
| hardware | Board checks, power budgets, model review and controller contacts | `python -B scripts/hardware/controller/test_contacts.py` |
| mechanical | Enclosure, panel labels and board fit | `python -B scripts/mechanical/check-fit.py` |
| firmware | STM32 pin checks, ESP32 web packaging and FX3 image checks | `python -B scripts/firmware/fx3/test_image.py` |
| software | BETTY Control assets and BETTY Audio test tools | `python -B scripts/software/BETTY-Control/prepare.py` |
| control-ui | Shared console packer, storage tools and browser tests | `python -B scripts/control-ui/tools/console_bundle.py --help` |
| docs | Concept checks | `python -B scripts/docs/validation/check-concept.py` |
| electronics | Earlier interface studies | Keep these separate from Studio releases. |

Rebuild with `python -B scripts/build_handbook.py`. See the [handbook instructions](handbook/README.md) and the [publication plan](../docs/architecture/PROJECT-FILES.md).

The [FPGA](../fpga/README.md) has its own scripts, audit, tests, experiments and reference_models directories. These are coupled to simulation and synthesis. Keep vendor source trees intact. Local TraceForge authoring helpers under scripts/hardware are ignored separately from published checks. Never put temporary diagnostic scripts or their outputs in a board folder.
