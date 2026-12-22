# BETTY system diagrams

[Open the 23-page book](BETTY-system-C3.pdf) | [Editable manifest](BETTY-system.json) | [Evidence report](BETTY-system-C3.audit.json) | [Rating sources](current-sources.md)

The book spans seven custom boards and the purchased supply. Follow one subject per sheet. A dot joins branches. Dashed paths are on hold. The timing charts show required event order with unequal intervals. They do not establish measured startup times or a working board.

| Page | Engineering question |
| --- | --- |
| [1](BETTY-system-C3.pdf#page=1) | Which connectors and boards make up one BETTY? |
| [2](BETTY-system-C3.pdf#page=2) | Which rail reaches each load? |
| [3](BETTY-system-C3.pdf#page=3) | Can either input reach the shared DC bus? |
| [4](BETTY-system-C3.pdf#page=4) | Which current ceilings constrain simultaneous use? |
| [5](BETTY-system-C3.pdf#page=5) | Which hardware conditions veto audio? |
| [6](BETTY-system-C3.pdf#page=6) | When may audio be released? |
| [7](BETTY-system-C3.pdf#page=7) | When may HOST power be removed? |
| [8](BETTY-system-C3.pdf#page=8) | Which functions survive a fault? |
| [9](BETTY-system-C3.pdf#page=9) | Which source drives each clock domain? |
| [10](BETTY-system-C3.pdf#page=10) | What biases each I2C bus and who owns startup? |
| [11](BETTY-system-C3.pdf#page=11) | How does STM32 SPI2 control the twelve PGA2500 microphone preamps and select a return? |
| [12](BETTY-system-C3.pdf#page=12) | Where does every FLEX input reach the FPGA? |
| [13](BETTY-system-C3.pdf#page=13) | How are samples processed and routed? |
| [14](BETTY-system-C3.pdf#page=14) | How does each jack choose line or mono headphones? |
| [15](BETTY-system-C3.pdf#page=15) | Which DAC pairs feed house and headphones? |
| [16](BETTY-system-C3.pdf#page=16) | Where do COMPUTER, HOST, Ethernet and radio terminate? |
| [17](BETTY-system-C3.pdf#page=17) | How do the house mix, raw inputs and DAW returns use the same COMPUTER interface? |
| [18](BETTY-system-C3.pdf#page=18) | Which rails, filters and clock must settle before U96 reset releases? |
| [19](BETTY-system-C3.pdf#page=19) | How does COMPUTER unplug disconnect E11 even while AC keeps the mixer running? |
| [20](BETTY-system-C3.pdf#page=20) | How does an AC grant power the independent HOST controller and boot EEPROM? |
| [21](BETTY-system-C3.pdf#page=21) | Why does a retained HOST request stay off after AC or watchdog loss? |
| [22](BETTY-system-C3.pdf#page=22) | How does FX3 request permission to enumerate and stream through I2C2? |
| [23](BETTY-system-C3.pdf#page=23) | Which saved harness contacts match the board exports? |

## How to revise this book

Use TraceForge's local design brief to identify new devices, domains and possible missing views. Review the board netlists, contracts and operating modes. The manifest review array records the question, reason and distinct device keys for every authored view. Keep those decisions in sync when splitting or removing a page. TraceForge adds the cable comparison automatically.

The nine schematic details in this edition use explicit symbol pin mappings. TraceForge reads the values and assembly exclusions from KiCad, checks the declared nets and records them in the audit. Other functional lines and annotations are engineering interpretations. Recheck them whenever the source fingerprints change.

## Integration hold

Do not mate USB C3 to the existing MAIN. The [saved harness](../studio/harness.csv) has 130 contact pairs across eight cables. At publication 14 W08 contacts disagree with USB C3, including five former ground returns. The [target map](../studio/USB/W08.csv) assigns J2.11 to SS_RX2_N, J2.9 and J2.8 to COMPUTER data, and J2.6 and J2.5 to HOST CC. Reconcile the opposite contacts on J108 before updating the harness. Review the physical cable, shielding, pin orientation and signal integrity separately.

W13 passes the pad-name check but its function changed to COMPUTER input. W15 is a proposed independent HOST supply. It has no saved harness row. The [600 array sites](../controller/contacts.csv) are separate from this cable check. The [contact guide](../controller/contact-guide.pdf) checks both saved KiCad exports against the C3 targets. The 38 differences include 21 [FX3 signals](../../fpga/contracts/fx3.csv), 12 reserved positions, one spare GPIO, two I2C2 contacts and two HOST names. The revised MAIN authoring input passes the contact checks. The drawing still needs regeneration after the support circuits are complete.

## Regenerate

Use [TraceForge Studio](https://github.com/SamuelCicuitStudio/TraceForgerouter/tree/3aa5d7e/schematic-authoring/studio/diagrams) with PyMuPDF. From the mixer repository in PowerShell with the two repositories side by side, run

```powershell
$hardware = (Resolve-Path hardware).Path
Push-Location ../TraceForgerouter/schematic-authoring
try {
    & ../.venv/Scripts/python.exe -B -m studio diagrams "$hardware/system/BETTY-system.json" -o "$hardware/system/BETTY-system-C3.pdf"
} finally {
    Pop-Location
}
```

Refresh the board netlists first if the electrical designs changed. Review the page notes and the USB and control paths on page 16 whenever the audit changes. The report fingerprints the source files and lists mismatches. It cannot confirm that the prose still describes new circuitry.
