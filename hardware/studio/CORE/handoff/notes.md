# Schematic notes

## Audio fabric  /  Sheet 2

**PCB**  U1   17 bypass assignments in placement.json. Short return to GND.

U1  /  1V8 GPIO. Bank 35 carries 16 GPIF data and five interface signals. Keep unused GPIO high impedance.  /  see FX3 pin contract

U1  /  Quad 216 unused. Ground RX, analog supplies and RREF. Float TX and reference clock pairs.  /  see AMD UG482 table 5-4

U6  /  Unused until PHY qualification. Keep CS# high. CK# tied low.  /  see Infineon S27KS0642, note 2 and Fig. 34

## Supervisor and USB HOST  /  Sheet 3

**PCB**  U2   25 bypass assignments in placement.json. Short return to GND.

**PCB**  C551 at U2.J6, C554 at U2.J6. Short return to GND.

**PCB**  C552, C555 at U2.J6. Short return to GND.

**PCB**  C531 at U2.D8. Short return to GND.

**PCB**  C472, C473, C474 at U2.D8. Short return to GND.

U2  /  LDO boot. Tie H1, H2 and G2 to GND. G1 is open. DVDD uses VCAP.  /  see ST AN5935 fig. 2 and table 4

## Host watchdog  /  Sheet 3

**PCB**  C353 at U75.5. Short return to GND.

U75  /  Check service pulse window.

## Front array to MAIN J301  /  Sheet 4

**PCB**  J401  /  Mount below. Mate J301 A1 to A1. D2 to D5 stay open.  /  see Samtec SEAM fig 6

## Rear array to MAIN J302  /  Sheet 5

**PCB**  J402  /  Mount below. Mate J302 A1 to A1. D2 to D5 stay open.  /  see Samtec SEAM fig 6

J402  /  GPIF to MAIN J302. FX_PCLK is the 50.4 MHz input from FX3. Check setup, hold and turnaround.  /  see FX3 pin contract

## SAI audio  /  Sheet 6

U10  /  SAI data. Two lanes each way.

## Supervisor SPI  /  Sheet 6

U11  /  SPI commands and readback.

## Supervision  /  Sheet 6

U12  /  IRQ, ready and heartbeat.

## Converter SPI  /  Sheet 7

U13  /  Converter serial interface.

## Converter selects  /  Sheet 7

U14  /  One select per converter.

## SAI clocks  /  Sheet 7

U15  /  Translate audio timing.

## JTAG  /  Sheet 8

J201  /  Program U1 at 1V8.

## FPGA configuration  /  Sheet 8

U4  /  Master SPI x1. R233 pulls U1.U22 to VCCO_14. Limit 1k including tolerance.  /  see AMD UG475 p22 / UG470

## FPGA load / disabled at reset  /  Sheet 8

U89  /  Never enable with an external J201 probe. Keep the U4 factory image unchanged.  /  see Offline update contract

## SWD  /  Sheet 9

J202  /  Debug U2 at 3V3.

## Local staging / 64 MiB  /  Sheet 9

U88  /  XSPI2. Use four-byte addresses. Protect running slot and recovery metadata.  /  see Offline update contract

## Frame divider U41  /  Sheet 10

U41  /  Count low four clock bits.

## Frame divider U42  /  Sheet 10

U42  /  Upper four bits. Divide by 256.

## Frame distribution  /  Sheet 10

U43  /  Match clock logic levels.

## Audio and system clocks  /  Sheet 10

U40  /  Check loop filters, EEPROM and phase. DIV_CLK must track 256 fs.  /  see LMK03328 section 5

## 1V0 fixed  /  Sheet 11

U62  /  VSET 28K7. Verify sequencing, effective capacitance and load.  /  see TI TPSM82866A table 7-2
