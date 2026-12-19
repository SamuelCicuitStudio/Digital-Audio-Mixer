# BETTY C1 schematic review

Open the **[TraceForge gallery](studio/index.html)** and choose MAIN. Search for `U110` and select **F01 contacts** to zoom into the first channel on sheet 4. Follow the route below from TOP J1 through W01. Compare the [board seats in 3D](../mechanical/board-fit.html) with the [connector schedule](../mechanical/board-connectors.csv).

For a direct view of the cable, open [TOP J8 pin 1](studio/TOP/index.html#trace=J8.1) and [MAIN J101 pin 1](studio/MAIN/index.html#trace=J101.1). They carry the same XLR signal. The [harness table](studio/harness.csv) gives the other 104 connections.

**Design proposal, 19 December 2026.** This is a schematic study. Keep fabrication, assembly, powered tests and purchase release on hold. The [review register](REVIEW.md) gives the assumptions and outstanding decisions. The [system manifest](source/BETTY.json) is the connection authority for this iteration.

| Open in KiCad 10 | Function | Follow in the gallery |
| --- | --- | --- |
| [MAIN](studio/MAIN/BETTY-MAIN.kicad_pro) | Processing, conversion, analog paths, control, inhibit, DC supplies and both rear LINK sockets | [MAIN sheets](studio/MAIN/index.html) |
| [TOP](studio/TOP/BETTY-TOP.kicad_pro) | Front upper row, FLEX 01 to 06 and MAIN L | [TOP](studio/TOP/index.html) |
| [BOT](studio/BOT/BETTY-BOT.kicad_pro) | Inverted lower row, FLEX 07 to 12 and MAIN R | [BOT](studio/BOT/index.html) |
| [HP](studio/HP/BETTY-HP.kicad_pro) | Headphone jack, unswitched stereo contacts | [HP](studio/HP/index.html) |
| [USB](studio/USB/BETTY-USB.kicad_pro) | USB-C above, level potentiometer below, separate leads | [USB](studio/USB/index.html) |
| [NET](studio/NET/BETTY-NET.kicad_pro) | Front etherCON jack | [NET](studio/NET/index.html) |

## Between boards

The [Studio harness](studio/harness.csv) lists both physical contacts on every conductor. The indices below are pad numbers. All six cables are proposed straight through. Check contact faces and numbering on both ends before ordering a cable. TOP and BOT carry raw XLR and TRS contacts. All gain and switching devices sit on MAIN. The earlier JL, JR, JCL and JCR electrical partition is retired for C1.

| Cable | From | To | Contacts |
| --- | --- | --- | --- |
| W01 | TOP J8 | MAIN J101 | 40. Six groups of six followed by MAIN L |
| W02 | BOT J8 | MAIN J102 | 40. Six groups of six followed by MAIN R |
| W03 | HP J2 | MAIN J103 | 1 left, 2 dedicated return, 3 right |
| W04 | USB J3 | MAIN J104 | 1 low, 2 wiper, 3 reference |
| W05 | NET J2 | MAIN J105 | 1–8 follow jack contact order. 9 carries the unresolved G contact |
| W08 | USB J2 | MAIN J108 | 1 return, 2 D−, 3 D+, 4 return, 5 CC1, 6 CC2, 7 return, 8–9 VBUS, 10 chassis |

For local row index **k = 0…5**, add **6 × k** to the numbers 1…6. These carry XLR 2, XLR 3, chassis, tip, ring and sleeve respectively. XLR 1 and G are on chassis. Sleeve is signal return. Pads 37…40 carry MAIN 2, MAIN 3, chassis and signal return. Example W02.28 is the tip of FLEX 11. Reversing the board during assembly does not reverse the electrical numbering.

W06 and W07 disappear with the separate LINK board. MAIN J106 and J107 face the rear. W09 terminates at J109 as a proposed low-voltage boundary. The power bay has no defined PCB in C1. W10 plugs directly into the radio module and ends at the case bulkhead. Neither path is included in the 105 inter-board contacts. See [assembly directions and path lengths](../mechanical/BOARD-FIT.md).

## Trace one channel

1. On TOP, J1 pins 2 and 3 reach J8 pins 1 and 2. Follow W01 to J101.1 and J101.2.
2. U110 selects the XLR or TRS pair. U111 selects input or output. U112 gates the four requests under hardware inhibit. U113 controls gain and supplies those requests.
3. U114 filters the two input legs for U30 pins 40 and 39. Follow ADC_SD0 to U1. The return path crosses DAC_SD0 into U32. U115 drives the balanced return through U111 and U110.
4. Each subsequent channel adds 10 to U110 through U115. FLEX 07 and 08 still use converter pair 0. FLEX 09 starts converter pair 1. Slots 5 and 6 of U33 feed the stereo monitor and MAIN outputs.
5. Follow U240 and U241 into U242 for MAIN and U243 for phones. The knob goes through J104 to the STM32 ADC. Its effect on listening level depends on firmware.

## Review the source files

Start with [the proposed project map](plan.svg). For the measured organization open the board links above. [MAIN intent](source/BETTY-MAIN.json) gives every physical pin and passive. [MAIN Studio input](source/MAIN.studio.json) is the same graph converted by Studio's intent planner into explicit circuit blocks. These blocks carry the power flags for each filtered PGA supply. The five carrier projects accept the intent form directly.

The multi-block form leaves MAIN's automatic `sourcePinsChecked` counter empty. The [audit](audit.py) calls Studio's `pin_check` with the original MAIN intent and the final KiCad XML. It also compares pad groups, order identities and the cable table across all six projects. The [review register](REVIEW.md) explains the remaining engineering work.

## Rebuild and inspect

The electrical inputs are plain JSON. The installed pin profiles in [source/profiles](source/profiles/) came from TraceForge `studio profile` against KiCad 10. Library hashes remain in the profiles. [design.py](design.py) reads the mechanical schedule. [engine.py](engine.py) consumes both pin contracts and uses Studio to identify its blocks. Adjacent modules describe circuit intent and part fields. TraceForge chooses symbol geometry, sheet layout, buses, wire routes and ports. No script in this folder draws or patches KiCad files.

Use the sibling TraceForgerouter checkout with its configured Python environment and KiCad 10. From the mixer repository run

```powershell
.\hardware\rebuild.ps1 -Destination D:\Freelancer\PersonalProject\Digital-Audio-Mixer\fpga\build\c1-review-01
```

Use a fresh path for each review. Add `-Draft` for a drawing trial. A draft omits ERC, publication and handoff. The script uses a single low-priority Studio job. Studio invokes its own compiler and KiCad processes sequentially. Run `python -B hardware/audit.py` to compare the saved parts and complete pin groups against Studio's exported XML independently.

Each project has its own source, summary, native sheets, library and review artifacts. Open its `handoff/bom.csv` for parts, `handoff/terminals.csv` for physical pads and `handoff/review.json` for incomplete facts. The schematic and mechanical studies retain the repository's [CERN OHL P 2.0 notice](../LICENSES/CERN-OHL-P-2.0.txt). Retain upstream part and library notices.
