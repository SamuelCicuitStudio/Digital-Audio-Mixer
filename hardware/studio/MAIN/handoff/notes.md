# Schematic notes

## W01 / 40 contacts  /  Sheet 3

**PCB**  J101  /  TOP J8.1 to pin 40. No twist.

## F01 contacts  /  Sheet 4

U110  /  Select XLR or TRS. Never both.

## F01 direction  /  Sheet 4

U111  /  Receive or drive. Break first.

## F01 gain  /  Sheet 4

**PCB**  C9, C12 at U113 AVN5 pins. Short return to GND.

**PCB**  C8, C11 at U113 AVP5 pins. Short return to GND.

**PCB**  C10 at U113.14. Short return to GND.

U113  /  Serial gain and switch requests.

## F01 veto  /  Sheet 4

U112  /  Disable forces switches off.

## F01 ADC filter  /  Sheet 5

**PCB**  U114  /  Bypass pins 8 and 4 locally.

U114  /  300R feedback senses past 10R.

## F01 DAC driver  /  Sheet 5

**PCB**  U115  /  Bypass pins 8 and 4 locally.

U115  /  1K2 and 620p close each loop.

## F02 contacts  /  Sheet 6

U120  /  Select XLR or TRS. Never both.

## F02 direction  /  Sheet 6

U121  /  Receive or drive. Break first.

## F02 gain  /  Sheet 6

**PCB**  C36, C39 at U123 AVN5 pins. Short return to GND.

**PCB**  C35, C38 at U123 AVP5 pins. Short return to GND.

**PCB**  C37 at U123.14. Short return to GND.

U123  /  Serial gain and switch requests.

## F02 veto  /  Sheet 6

U122  /  Disable forces switches off.

## F02 ADC filter  /  Sheet 7

**PCB**  U124  /  Bypass pins 8 and 4 locally.

U124  /  300R feedback senses past 10R.

## F02 DAC driver  /  Sheet 7

**PCB**  U125  /  Bypass pins 8 and 4 locally.

U125  /  1K2 and 620p close each loop.

## F03 contacts  /  Sheet 8

U130  /  Select XLR or TRS. Never both.

## F03 direction  /  Sheet 8

U131  /  Receive or drive. Break first.

## F03 gain  /  Sheet 8

**PCB**  C63, C66 at U133 AVN5 pins. Short return to GND.

**PCB**  C62, C65 at U133 AVP5 pins. Short return to GND.

**PCB**  C64 at U133.14. Short return to GND.

U133  /  Serial gain and switch requests.

## F03 veto  /  Sheet 8

U132  /  Disable forces switches off.

## F03 ADC filter  /  Sheet 9

**PCB**  U134  /  Bypass pins 8 and 4 locally.

U134  /  300R feedback senses past 10R.

## F03 DAC driver  /  Sheet 9

**PCB**  U135  /  Bypass pins 8 and 4 locally.

U135  /  1K2 and 620p close each loop.

## F04 contacts  /  Sheet 10

U140  /  Select XLR or TRS. Never both.

## F04 direction  /  Sheet 10

U141  /  Receive or drive. Break first.

## F04 gain  /  Sheet 10

**PCB**  C90, C93 at U143 AVN5 pins. Short return to GND.

**PCB**  C89, C92 at U143 AVP5 pins. Short return to GND.

**PCB**  C91 at U143.14. Short return to GND.

U143  /  Serial gain and switch requests.

## F04 veto  /  Sheet 10

U142  /  Disable forces switches off.

## F04 ADC filter  /  Sheet 11

**PCB**  U144  /  Bypass pins 8 and 4 locally.

U144  /  300R feedback senses past 10R.

## F04 DAC driver  /  Sheet 11

**PCB**  U145  /  Bypass pins 8 and 4 locally.

U145  /  1K2 and 620p close each loop.

## F05 contacts  /  Sheet 12

U150  /  Select XLR or TRS. Never both.

## F05 direction  /  Sheet 12

U151  /  Receive or drive. Break first.

## F05 gain  /  Sheet 12

**PCB**  C117, C120 at U153 AVN5 pins. Short return to GND.

**PCB**  C116, C119 at U153 AVP5 pins. Short return to GND.

**PCB**  C118 at U153.14. Short return to GND.

U153  /  Serial gain and switch requests.

## F05 veto  /  Sheet 12

U152  /  Disable forces switches off.

## F05 ADC filter  /  Sheet 13

**PCB**  U154  /  Bypass pins 8 and 4 locally.

U154  /  300R feedback senses past 10R.

## F05 DAC driver  /  Sheet 13

**PCB**  U155  /  Bypass pins 8 and 4 locally.

U155  /  1K2 and 620p close each loop.

## F06 contacts  /  Sheet 14

U160  /  Select XLR or TRS. Never both.

## F06 direction  /  Sheet 14

U161  /  Receive or drive. Break first.

## F06 gain  /  Sheet 14

**PCB**  C144, C147 at U163 AVN5 pins. Short return to GND.

**PCB**  C143, C146 at U163 AVP5 pins. Short return to GND.

**PCB**  C145 at U163.14. Short return to GND.

U163  /  Serial gain and switch requests.

## F06 veto  /  Sheet 14

U162  /  Disable forces switches off.

## F06 ADC filter  /  Sheet 15

**PCB**  U164  /  Bypass pins 8 and 4 locally.

U164  /  300R feedback senses past 10R.

## F06 DAC driver  /  Sheet 15

**PCB**  U165  /  Bypass pins 8 and 4 locally.

U165  /  1K2 and 620p close each loop.

## ADC0 / capture  /  Sheet 16

**PCB**  C422 at U30.31. Short return to GND.

**PCB**  U30   4 bypass assignments in placement.json. Short return to GND.

U30  /  FLEX 01 to 08 into ADC_SD0.

## DAC0 / playback  /  Sheet 17

**PCB**  C429 at U32.11. Short return to GND.

**PCB**  U32   6 bypass assignments in placement.json. Short return to GND.

U32  /  First eight line drivers.

## FLEX 01 / XLR phantom and DC isolation  /  Sheet 18

U116  /  Y3 sinks only for XLR RX with request, TRS and TX low, veto clear.  /  see P48 review

U117  /  Match both feed legs. Mute and verify discharge before changing direction.  /  see P48 review

## FLEX 02 / XLR phantom and DC isolation  /  Sheet 19

U126  /  Y3 sinks only for XLR RX with request, TRS and TX low, veto clear.  /  see P48 review

U127  /  Match both feed legs. Mute and verify discharge before changing direction.  /  see P48 review

## FLEX 03 / XLR phantom and DC isolation  /  Sheet 20

U136  /  Y3 sinks only for XLR RX with request, TRS and TX low, veto clear.  /  see P48 review

U137  /  Match both feed legs. Mute and verify discharge before changing direction.  /  see P48 review

## FLEX 04 / XLR phantom and DC isolation  /  Sheet 21

U146  /  Y3 sinks only for XLR RX with request, TRS and TX low, veto clear.  /  see P48 review

U147  /  Match both feed legs. Mute and verify discharge before changing direction.  /  see P48 review

## FLEX 05 / XLR phantom and DC isolation  /  Sheet 22

U156  /  Y3 sinks only for XLR RX with request, TRS and TX low, veto clear.  /  see P48 review

U157  /  Match both feed legs. Mute and verify discharge before changing direction.  /  see P48 review

## FLEX 06 / XLR phantom and DC isolation  /  Sheet 23

U166  /  Y3 sinks only for XLR RX with request, TRS and TX low, veto clear.  /  see P48 review

U167  /  Match both feed legs. Mute and verify discharge before changing direction.  /  see P48 review

## W02 / 40 contacts  /  Sheet 25

**PCB**  J102  /  BOT J8.1 to pin 1. Mate below at BOT.

## F07 contacts  /  Sheet 26

U170  /  Select XLR or TRS. Never both.

## F07 direction  /  Sheet 26

U171  /  Receive or drive. Break first.

## F07 gain  /  Sheet 26

**PCB**  C171, C174 at U173 AVN5 pins. Short return to GND.

**PCB**  C170, C173 at U173 AVP5 pins. Short return to GND.

**PCB**  C172 at U173.14. Short return to GND.

U173  /  Serial gain and switch requests.

## F07 veto  /  Sheet 26

U172  /  Disable forces switches off.

## F07 ADC filter  /  Sheet 27

**PCB**  U174  /  Bypass pins 8 and 4 locally.

U174  /  300R feedback senses past 10R.

## F07 DAC driver  /  Sheet 27

**PCB**  U175  /  Bypass pins 8 and 4 locally.

U175  /  1K2 and 620p close each loop.

## F08 contacts  /  Sheet 28

U180  /  Select XLR or TRS. Never both.

## F08 direction  /  Sheet 28

U181  /  Receive or drive. Break first.

## F08 gain  /  Sheet 28

**PCB**  C198, C201 at U183 AVN5 pins. Short return to GND.

**PCB**  C197, C200 at U183 AVP5 pins. Short return to GND.

**PCB**  C199 at U183.14. Short return to GND.

U183  /  Serial gain and switch requests.

## F08 veto  /  Sheet 28

U182  /  Disable forces switches off.

## F08 ADC filter  /  Sheet 29

**PCB**  U184  /  Bypass pins 8 and 4 locally.

U184  /  300R feedback senses past 10R.

## F08 DAC driver  /  Sheet 29

**PCB**  U185  /  Bypass pins 8 and 4 locally.

U185  /  1K2 and 620p close each loop.

## F09 contacts  /  Sheet 30

U190  /  Select XLR or TRS. Never both.

## F09 direction  /  Sheet 30

U191  /  Receive or drive. Break first.

## F09 gain  /  Sheet 30

**PCB**  C225, C228 at U193 AVN5 pins. Short return to GND.

**PCB**  C224, C227 at U193 AVP5 pins. Short return to GND.

**PCB**  C226 at U193.14. Short return to GND.

U193  /  Serial gain and switch requests.

## F09 veto  /  Sheet 30

U192  /  Disable forces switches off.

## F09 ADC filter  /  Sheet 31

**PCB**  U194  /  Bypass pins 8 and 4 locally.

U194  /  300R feedback senses past 10R.

## F09 DAC driver  /  Sheet 31

**PCB**  U195  /  Bypass pins 8 and 4 locally.

U195  /  1K2 and 620p close each loop.

## F10 contacts  /  Sheet 32

U200  /  Select XLR or TRS. Never both.

## F10 direction  /  Sheet 32

U201  /  Receive or drive. Break first.

## F10 gain  /  Sheet 32

**PCB**  C252, C255 at U203 AVN5 pins. Short return to GND.

**PCB**  C251, C254 at U203 AVP5 pins. Short return to GND.

**PCB**  C253 at U203.14. Short return to GND.

U203  /  Serial gain and switch requests.

## F10 veto  /  Sheet 32

U202  /  Disable forces switches off.

## F10 ADC filter  /  Sheet 33

**PCB**  U204  /  Bypass pins 8 and 4 locally.

U204  /  300R feedback senses past 10R.

## F10 DAC driver  /  Sheet 33

**PCB**  U205  /  Bypass pins 8 and 4 locally.

U205  /  1K2 and 620p close each loop.

## F11 contacts  /  Sheet 34

U210  /  Select XLR or TRS. Never both.

## F11 direction  /  Sheet 34

U211  /  Receive or drive. Break first.

## F11 gain  /  Sheet 34

**PCB**  C279, C282 at U213 AVN5 pins. Short return to GND.

**PCB**  C278, C281 at U213 AVP5 pins. Short return to GND.

**PCB**  C280 at U213.14. Short return to GND.

U213  /  Serial gain and switch requests.

## F11 veto  /  Sheet 34

U212  /  Disable forces switches off.

## F11 ADC filter  /  Sheet 35

**PCB**  U214  /  Bypass pins 8 and 4 locally.

U214  /  300R feedback senses past 10R.

## F11 DAC driver  /  Sheet 35

**PCB**  U215  /  Bypass pins 8 and 4 locally.

U215  /  1K2 and 620p close each loop.

## F12 contacts  /  Sheet 36

U220  /  Select XLR or TRS. Never both.

## F12 direction  /  Sheet 36

U221  /  Receive or drive. Break first.

## F12 gain  /  Sheet 36

**PCB**  C306, C309 at U223 AVN5 pins. Short return to GND.

**PCB**  C305, C308 at U223 AVP5 pins. Short return to GND.

**PCB**  C307 at U223.14. Short return to GND.

U223  /  Serial gain and switch requests.

## F12 veto  /  Sheet 36

U222  /  Disable forces switches off.

## F12 ADC filter  /  Sheet 37

**PCB**  U224  /  Bypass pins 8 and 4 locally.

U224  /  300R feedback senses past 10R.

## F12 DAC driver  /  Sheet 37

**PCB**  U225  /  Bypass pins 8 and 4 locally.

U225  /  1K2 and 620p close each loop.

## MON_L / line  /  Sheet 38

U240  /  Left monitor before line mute.

## MON_R / line  /  Sheet 38

U241  /  Right monitor before line mute.

## Output / mute and phones  /  Sheet 39

**PCB**  C342, C344 at U243 AVN5 pins. Short return to GND.

**PCB**  C341, C343 at U243.2. Short return to GND.

**PCB**  J103  /  Return to star via 0R.

U242  /  Main and phones share hardware permission. Review independent output mute.  /  see Control plan

U243  /  Unity differential gain. Verify load, DC, mute, level and dissipation.  /  see OPA1622 pin functions

## ADC1 / capture  /  Sheet 40

**PCB**  C449 at U31.31. Short return to GND.

**PCB**  U31   4 bypass assignments in placement.json. Short return to GND.

U31  /  FLEX 09 to 12 into ADC_SD1.

## DAC1 / playback  /  Sheet 41

**PCB**  C456 at U33.11. Short return to GND.

**PCB**  U33   6 bypass assignments in placement.json. Short return to GND.

U33  /  Four lines plus monitor L/R.

## FLEX 07 / XLR phantom and DC isolation  /  Sheet 42

U176  /  Y3 sinks only for XLR RX with request, TRS and TX low, veto clear.  /  see P48 review

U177  /  Match both feed legs. Mute and verify discharge before changing direction.  /  see P48 review

## FLEX 08 / XLR phantom and DC isolation  /  Sheet 43

U186  /  Y3 sinks only for XLR RX with request, TRS and TX low, veto clear.  /  see P48 review

U187  /  Match both feed legs. Mute and verify discharge before changing direction.  /  see P48 review

## FLEX 09 / XLR phantom and DC isolation  /  Sheet 44

U196  /  Y3 sinks only for XLR RX with request, TRS and TX low, veto clear.  /  see P48 review

U197  /  Match both feed legs. Mute and verify discharge before changing direction.  /  see P48 review

## FLEX 10 / XLR phantom and DC isolation  /  Sheet 45

U206  /  Y3 sinks only for XLR RX with request, TRS and TX low, veto clear.  /  see P48 review

U207  /  Match both feed legs. Mute and verify discharge before changing direction.  /  see P48 review

## FLEX 11 / XLR phantom and DC isolation  /  Sheet 46

U216  /  Y3 sinks only for XLR RX with request, TRS and TX low, veto clear.  /  see P48 review

U217  /  Match both feed legs. Mute and verify discharge before changing direction.  /  see P48 review

## FLEX 12 / XLR phantom and DC isolation  /  Sheet 47

U226  /  Y3 sinks only for XLR RX with request, TRS and TX low, veto clear.  /  see P48 review

U227  /  Match both feed legs. Mute and verify discharge before changing direction.  /  see P48 review

## STM32 / supervisor, SAI and USB  /  Sheet 49

**PCB**  U2   22 bypass assignments in placement.json. Short return to GND.

**PCB**  U2   4 bypass assignments in placement.json. Short return to GND.

**PCB**  C552 at U2.J6. Short return to GND.

U2  /  LDO proposal. Check SMPS pins, DVDD and reset. Start with internal flash.  /  see ST AN5935

## USB-C / CC detection and PD  /  Sheet 50

**PCB**  J108  /  W08 from USB. Keep D pair short.

U5  /  No sourcing or system sink path. Review boot straps, CC, ESD and dead battery.  /  see TPS25751D table 5-1

## W04 / 3 contacts  /  Sheet 51

**PCB**  J104  /  Wiper on contact 2.

## Wireless control  /  Sheet 52

**PCB**  U3  /  W10 plugs into ANT1. Keep ANT24 unused. Check EN and boot pulls.  /  see ESP32-C5-WROOM-1U table 3-2

## SAI audio  /  Sheet 53

U10  /  SAI data. Two lanes each way.

## Supervisor SPI  /  Sheet 53

U11  /  SPI commands and readback.

## Supervision  /  Sheet 53

U12  /  IRQ, ready and heartbeat.

## Converter SPI  /  Sheet 54

U13  /  Converter serial interface.

## Converter selects  /  Sheet 54

U14  /  One select per converter.

## SAI clocks  /  Sheet 54

U15  /  Translate audio timing.

## Network / front PHY / J105 to U20  /  Sheet 56

**PCB**  U20   8 bypass assignments in placement.json. Short return to GND.

**PCB**  U20   6 bypass assignments in placement.json. Short return to GND.

**PCB**  U20   4 bypass assignments in placement.json. Short return to GND.

**PCB**  J105  /  Pairs 12, 36, 45, 78. G via 9.

U20  /  Verify integrated magnetics, G and strap levels. XI needs 25 MHz.  /  see TI DP83867IR table 5-1

## Link A / rear PHY / J106 to U21  /  Sheet 57

**PCB**  U21   8 bypass assignments in placement.json. Short return to GND.

**PCB**  U21   6 bypass assignments in placement.json. Short return to GND.

**PCB**  U21   4 bypass assignments in placement.json. Short return to GND.

**PCB**  J106  /  Check G contact and flange. No assumed chassis bond.  /  see C1 mechanical schedule

U21  /  Verify integrated magnetics, G and strap levels. XI needs 25 MHz.  /  see TI DP83867IR table 5-1

## Link B / rear PHY / J107 to U22  /  Sheet 58

**PCB**  U22   8 bypass assignments in placement.json. Short return to GND.

**PCB**  U22   6 bypass assignments in placement.json. Short return to GND.

**PCB**  U22   4 bypass assignments in placement.json. Short return to GND.

**PCB**  J107  /  Check G contact and flange. No assumed chassis bond.  /  see C1 mechanical schedule

U22  /  Verify integrated magnetics, G and strap levels. XI needs 25 MHz.  /  see TI DP83867IR table 5-1

## Audio fabric  /  Sheet 59

**PCB**  U1   17 bypass assignments in placement.json. Short return to GND.

U1  /  1.8 V I/O. E22 held. Check unused transceivers and boot straps.  /  see FPGA physical map

U6  /  Unused until PHY qualification. Keep CS# high. CK# tied low.  /  see Infineon S27KS0642, note 2 and Fig. 34

## FPGA configuration  /  Sheet 60

U4  /  Master SPI x1 at start. Verify density, QE state and pull values.  /  see AMD UG470

## JTAG  /  Sheet 60

J201  /  Program U1 at 1V8.

## SWD  /  Sheet 60

J202  /  Debug U2 at 3V3.

## W09 / 2 contacts  /  Sheet 62

**PCB**  J109  /  DC proposal only. Supplier interface and input protection pending.  /  see C1 mechanical schedule

**PCB**  J109  /  W09  Reserved plug space only. Supply end undefined.  /  see C1 mechanical schedule

## 24 V to digital 5 V  /  Sheet 62

**Calculation**  V(5V) / V(BUCK_FB) = 1 + R265/R266 = 5.02 unloaded

U60  /  5.02 V nominal. Check effective output capacitance and start-up.  /  see TI TPSM63606 table 7-1

## Dual audio supply  /  Sheet 62

U61  /  Common bonded to GND. Check module height, noise, current and heat.  /  see TEN 15 series dual pinout

## 1V0 fixed  /  Sheet 63

U62  /  VSET 28K7. Verify sequencing, effective capacitance and load.  /  see TI TPSM82866A table 7-2

## 1V8 fixed  /  Sheet 63

U63  /  VSET 133K. Verify sequencing, effective capacitance and load.  /  see TI TPSM82866A table 7-2

## 3V3 fixed  /  Sheet 63

U64  /  VSET 205K. Verify sequencing, effective capacitance and load.  /  see TI TPSM82866A table 7-2

## 1V0_PHY fixed  /  Sheet 64

U65  /  VSET 28K7. Verify sequencing, effective capacitance and load.  /  see TI TPSM82866A table 7-2

## 2V5 fixed  /  Sheet 64

U66  /  VSET 162K. Verify sequencing, effective capacitance and load.  /  see TI TPSM82866A table 7-2

## 3V3_A fixed  /  Sheet 64

U67  /  VSET 205K. Verify sequencing, effective capacitance and load.  /  see TI TPSM82866A table 7-2

## Microphone power / supply and channel requests  /  Sheet 65

U80  /  Series output. Leave midpoint and remote open. XLR pin 1 returns via CHASSIS.  /  see P48 review

U81  /  45.88 V target. Verify dropout, faults and peaks below 50 V before release.  /  see P48 review

U82  /  Clear both output latches before enabling ports. Re-arm only for a confirmed mic.  /  see P48 review

## Permit / rail checks and mute  /  Sheet 67

U70  /  All local rails must be valid.

U71  /  Combine permits before unmute.

U72  /  Review rail sequencing, watchdog latch and mute timing before release.  /  see Control plan

U73  /  Set active levels at reset.

## Hardware veto  /  Sheet 68

U74  /  Force mute during a fault.

## Host watchdog  /  Sheet 68

U75  /  Check service pulse window.

## PGA readback  /  Sheet 68

U76  /  Enable one PGA return at a time.

## Monitor and thermal input  /  Sheet 68

J203  /  A disconnected thermal contact must hold the front end off.  /  see Control plan

## Audio and system clocks  /  Sheet 69

U40  /  Check loop filters, EEPROM and phase. DIV_CLK must track 256 fs.  /  see LMK03328 section 5

## Frame divider U41  /  Sheet 70

U41  /  Count low four clock bits.

## Frame divider U42  /  Sheet 70

U42  /  Upper four bits. Divide by 256.

## Frame distribution  /  Sheet 70

U43  /  Match clock logic levels.
