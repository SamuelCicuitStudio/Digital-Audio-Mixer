# Schematic notes

## W01 / 40 contacts  /  Sheet 3

**PCB**  J101  /  W01  Flip lock. Pre-fit the row end. Check actuator travel and tail side.  /  see C1 mechanical schedule

## F01 gain  /  Sheet 4

**PCB**  C9, C12 at U113 AVN5 pins. Short return to GND.

**PCB**  C8, C11 at U113 AVP5 pins. Short return to GND.

**PCB**  C10 at U113.14. Short return to GND.

## F02 gain  /  Sheet 5

**PCB**  C36, C39 at U123 AVN5 pins. Short return to GND.

**PCB**  C35, C38 at U123 AVP5 pins. Short return to GND.

**PCB**  C37 at U123.14. Short return to GND.

## F03 gain  /  Sheet 6

**PCB**  C63, C66 at U133 AVN5 pins. Short return to GND.

**PCB**  C62, C65 at U133 AVP5 pins. Short return to GND.

**PCB**  C64 at U133.14. Short return to GND.

## F04 gain  /  Sheet 7

**PCB**  C90, C93 at U143 AVN5 pins. Short return to GND.

**PCB**  C89, C92 at U143 AVP5 pins. Short return to GND.

**PCB**  C91 at U143.14. Short return to GND.

## F05 gain  /  Sheet 8

**PCB**  C117, C120 at U153 AVN5 pins. Short return to GND.

**PCB**  C116, C119 at U153 AVP5 pins. Short return to GND.

**PCB**  C118 at U153.14. Short return to GND.

## F06 gain  /  Sheet 9

**PCB**  C144, C147 at U163 AVN5 pins. Short return to GND.

**PCB**  C143, C146 at U163 AVP5 pins. Short return to GND.

**PCB**  C145 at U163.14. Short return to GND.

## W02 / 40 contacts  /  Sheet 13

**PCB**  J102  /  W02  Flip lock. Pre-fit the row end. Check actuator travel and tail side.  /  see C1 mechanical schedule

## F07 gain  /  Sheet 14

**PCB**  C171, C174 at U173 AVN5 pins. Short return to GND.

**PCB**  C170, C173 at U173 AVP5 pins. Short return to GND.

**PCB**  C172 at U173.14. Short return to GND.

## F08 gain  /  Sheet 15

**PCB**  C198, C201 at U183 AVN5 pins. Short return to GND.

**PCB**  C197, C200 at U183 AVP5 pins. Short return to GND.

**PCB**  C199 at U183.14. Short return to GND.

## F09 gain  /  Sheet 16

**PCB**  C225, C228 at U193 AVN5 pins. Short return to GND.

**PCB**  C224, C227 at U193 AVP5 pins. Short return to GND.

**PCB**  C226 at U193.14. Short return to GND.

## F10 gain  /  Sheet 17

**PCB**  C252, C255 at U203 AVN5 pins. Short return to GND.

**PCB**  C251, C254 at U203 AVP5 pins. Short return to GND.

**PCB**  C253 at U203.14. Short return to GND.

## F11 gain  /  Sheet 18

**PCB**  C279, C282 at U213 AVN5 pins. Short return to GND.

**PCB**  C278, C281 at U213 AVP5 pins. Short return to GND.

**PCB**  C280 at U213.14. Short return to GND.

## F12 gain  /  Sheet 19

**PCB**  C306, C309 at U223 AVN5 pins. Short return to GND.

**PCB**  C305, C308 at U223 AVP5 pins. Short return to GND.

**PCB**  C307 at U223.14. Short return to GND.

## Main output mute  /  Sheet 20

U242  /  Main and phones share hardware permission. Review independent output mute.  /  see Control plan

## Stereo headphones  /  Sheet 20

**PCB**  C344 at U243 AVN5 pins. Short return to GND.

**PCB**  C343 at U243.2. Short return to GND.

U243  /  Unity differential gain. Verify load, DC, mute, level and dissipation.  /  see OPA1622 pin functions

## W03 / 3 contacts  /  Sheet 20

**PCB**  J103  /  W03  Pre-mate underneath before lowering MAIN.  /  see C1 mechanical schedule

## Supervisor and USB  /  Sheet 24

U2  /  LDO proposal. Check SMPS pins, DVDD and reset. Start with internal flash.  /  see ST AN5935

## W08 / 10 contacts  /  Sheet 25

**PCB**  J108  /  W08  Bottom entry with floor access before mounting.  /  see C1 mechanical schedule

## USB-C policy  /  Sheet 25

U5  /  No sourcing or system sink path. Review boot straps, CC, ESD and dead battery.  /  see TPS25751D table 5-1

## W04 / 3 contacts  /  Sheet 26

**PCB**  J104  /  W04  Bottom entry. Pre-mate before MAIN install.  /  see C1 mechanical schedule

## Wireless control  /  Sheet 27

**PCB**  U3  /  W10 plugs into ANT1. Keep ANT24 unused. Check EN and boot pulls.  /  see ESP32-C5-WROOM-1U table 3-2

## I2C pull-ups  /  Sheet 30

**PCB**  I2C pull-ups   R258 on PD_SCL, R257 on PD_SDA to 3V3.

## W05 / 9 contacts  /  Sheet 32

**PCB**  J105  /  W05  Upper face. Rise over the service volume.  /  see C1 mechanical schedule

## NET Gigabit PHY  /  Sheet 32

U20  /  Verify integrated magnetics, G and strap levels. XI needs 25 MHz.  /  see TI DP83867IR table 5-1

## LINK-A  /  Sheet 33

**PCB**  J106  /  Check G contact and flange. No assumed chassis bond.  /  see C1 mechanical schedule

## LA Gigabit PHY  /  Sheet 33

U21  /  Verify integrated magnetics, G and strap levels. XI needs 25 MHz.  /  see TI DP83867IR table 5-1

## LINK-B  /  Sheet 34

**PCB**  J107  /  Check G contact and flange. No assumed chassis bond.  /  see C1 mechanical schedule

## LB Gigabit PHY  /  Sheet 34

U22  /  Verify integrated magnetics, G and strap levels. XI needs 25 MHz.  /  see TI DP83867IR table 5-1

## Audio fabric  /  Sheet 35

U1  /  1.8 V I/O. E22 held. Check unused transceivers and boot straps.  /  see FPGA physical map

## FPGA configuration  /  Sheet 36

U4  /  Master SPI x1 at start. Verify density, QE state and pull values.  /  see AMD UG470

## W09 / 2 contacts  /  Sheet 38

**PCB**  J109  /  DC proposal only. Supplier interface and input protection pending.  /  see C1 mechanical schedule

**PCB**  J109  /  W09  Reserved plug space only. Supply end undefined.  /  see C1 mechanical schedule

## 24 V to digital 5 V  /  Sheet 38

**Calculation**  V(5V) / V(BUCK_FB) = 1 + R265/R266 = 5.02 unloaded

U60  /  5.02 V nominal. Check effective output capacitance and start-up.  /  see TI TPSM63606 table 7-1

## Dual audio supply  /  Sheet 38

U61  /  Common bonded to GND. Check module height, noise, current and heat.  /  see TEN 15 series dual pinout

## 1V0 fixed  /  Sheet 39

U62  /  VSET 28K7. Verify sequencing, effective capacitance and load.  /  see TI TPSM82866A table 7-2

## 1V8 fixed  /  Sheet 39

U63  /  VSET 133K. Verify sequencing, effective capacitance and load.  /  see TI TPSM82866A table 7-2

## 3V3 fixed  /  Sheet 39

U64  /  VSET 205K. Verify sequencing, effective capacitance and load.  /  see TI TPSM82866A table 7-2

## 1V0_PHY fixed  /  Sheet 40

U65  /  VSET 28K7. Verify sequencing, effective capacitance and load.  /  see TI TPSM82866A table 7-2

## 2V5 fixed  /  Sheet 40

U66  /  VSET 162K. Verify sequencing, effective capacitance and load.  /  see TI TPSM82866A table 7-2

## 3V3_A fixed  /  Sheet 40

U67  /  VSET 205K. Verify sequencing, effective capacitance and load.  /  see TI TPSM82866A table 7-2

## Permit and reset  /  Sheet 48

U72  /  No bypass. Check startup, watchdog latch, analog power and mute timing.  /  see Control plan

## Monitor and thermal input  /  Sheet 49

J203  /  A disconnected thermal contact must hold the front end off.  /  see Control plan

## Audio and system clocks  /  Sheet 50

U40  /  Check loop filters, EEPROM and phase. DIV_CLK must track 256 fs.  /  see LMK03328 section 5
