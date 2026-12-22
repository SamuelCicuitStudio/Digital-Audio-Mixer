# BETTY MAIN schematic and placement review

Use the [C3 system book](../system/BETTY-system-C3.pdf), [board handoff](../../docs/architecture/BOARD-HANDOFF.md) and [computer transport requirements](../../docs/architecture/HOST-TRANSPORT.md). Check the designators against the current netlist before relying on printed sheet numbers.

* On sheets 31–33 check U33 OUT5/6 through U240/U241 and U242 to Main. Verify OUT7P/N and OUT8P/N on pads 27/26 and 25/24 through U244/U245 to U243 and J103. Confirm the DAC mode and load protection. Test the independent U82 requests at U246 and the common veto from U43. A private listen must leave house audio unchanged.
* Keep mechanical signal relays out of MAIN. On [Aux01](../studio/MAIN/handoff/BETTY-MAIN.pdf#page=5) and Aux12 follow the MAX14778 TRS selector, both independent amplifier outputs and the local pump capacitors. Check [off-state voltage, load and mute requirements](MAIN-POWER-REVIEW.md#solid-state-flex-switching) separately from the XLR PhotoMOS feed.
* Check U15 clock translation to both STM32 SAI blocks and U10 data translation in both directions. Account for both translator delays at 96 kHz. Review divider phase, duty cycle and reset at U40 through U43. Compare all 116 application signals, including the 21 FX3 signals, with the [FPGA pin contract](../../fpga/contracts/physical-pins.csv).
* Keep U6 available for expansion. No live monitor requires its DDR interface. Do not treat internal packet simulations as physical LINK or NETWORK validation. Record which signal, component and test close each remaining issue.

## Power and connectivity

Review [USB and PD](USB-REVIEW.md) alongside the [DC path and load study](MAIN-POWER-REVIEW.md). W08 carries data and CC. W13 imports J5 COMPUTER power through U5. W09 supplies local DC. W15 exports AC-budgeted power to J1 HOST through U103. Check both EEPROM images, startup before supervision, AC loss and reverse-current protection. Keep D14 and U86 absent.

For [REQ-USB-007](../../docs/FEATURES.md#full-single-mixer-operation-on-usb-c-pd), test 20 V / 3 A for full local operation and 15 V / 3 A for up to four powered FLEX positions shared between P48 and headphone AUX. Hold other contracts, including 20 V / 2.25 A. Check both extremes of the twelve-position split and mixed use while MAIN L/R and PHONES remain available. LINK and accessory power require local AC. These targets await load and hardware qualification.

## Review evidence

Compare the native netlist, connector mapping and ERC report against the reviewed baseline. Inspect the rendered hierarchy, power paths and first and last FLEX channels for readability, adjacent bypass capacitors and unintended cross-channel connections. Keep assembly and powered testing on hold.
