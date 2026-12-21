# Schematic notes

## W01 / 40 contacts  /  Sheet 3

**PCB**  J101  /  TOP J8.1 to pin 40. No twist.

## AUX / row L controls  /  Sheet 3

U83  /  Write both latches low first. Ports 06, 07, 16 and 17 are spare outputs. Never recall ARM.  /  see AUX control plan

## Source and preamp  /  Sheet 4

U110  /  Select XLR or TRS. Never both.

**PCB**  C9, C12 at U113 AVN5 pins. Short return to GND.

**PCB**  C8, C11 at U113 AVP5 pins. Short return to GND.

**PCB**  C10 at U113.14. Short return to GND.

U113  /  Serial gain and switch requests.

## Direction and inhibit  /  Sheet 4

U111  /  Receive or drive. Break first.

U112  /  Disable forces switches off.

## FLEX 01 / XLR phantom and DC isolation  /  Sheet 4

U116  /  Y3 sinks only for XLR RX with request, TRS and TX low, veto clear.  /  see P48 review

U117  /  Match both feed legs. Mute and verify discharge before changing direction.  /  see P48 review

## Capture and playback  /  Sheet 5

**PCB**  U114  /  Bypass pins 8 and 4 locally.

U114  /  300R feedback senses past 10R.

**PCB**  U115  /  Bypass pins 8 and 4 locally.

U115  /  1K2 and 620p close each loop.

## AUX / FLEX 01 mono headphones  /  Sheet 5

U310  /  Y3 asserts on TRS transmit only. Veto removes TX and T. Check decoder skew before release.  /  see AUX control plan

U311  /  SEL blocks the line switch. ARM enables the driver only with a valid route.  /  see AUX control plan

U312  /  Thermal pad to AVN5. Keep the two outputs separate. Check DC, load, faults and heat.  /  see AUX control plan

U313  /  Pin 4 and pad 21 to VN. Keep pump loops local. Check off-state transients at TRS.  /  see AUX control plan

## Source and preamp  /  Sheet 6

U120  /  Select XLR or TRS. Never both.

**PCB**  C36, C39 at U123 AVN5 pins. Short return to GND.

**PCB**  C35, C38 at U123 AVP5 pins. Short return to GND.

**PCB**  C37 at U123.14. Short return to GND.

U123  /  Serial gain and switch requests.

## Direction and inhibit  /  Sheet 6

U121  /  Receive or drive. Break first.

U122  /  Disable forces switches off.

## FLEX 02 / XLR phantom and DC isolation  /  Sheet 6

U126  /  Y3 sinks only for XLR RX with request, TRS and TX low, veto clear.  /  see P48 review

U127  /  Match both feed legs. Mute and verify discharge before changing direction.  /  see P48 review

## Capture and playback  /  Sheet 7

**PCB**  U124  /  Bypass pins 8 and 4 locally.

U124  /  300R feedback senses past 10R.

**PCB**  U125  /  Bypass pins 8 and 4 locally.

U125  /  1K2 and 620p close each loop.

## AUX / FLEX 02 mono headphones  /  Sheet 7

U320  /  Y3 asserts on TRS transmit only. Veto removes TX and T. Check decoder skew before release.  /  see AUX control plan

U321  /  SEL blocks the line switch. ARM enables the driver only with a valid route.  /  see AUX control plan

U322  /  Thermal pad to AVN5. Keep the two outputs separate. Check DC, load, faults and heat.  /  see AUX control plan

U323  /  Pin 4 and pad 21 to VN. Keep pump loops local. Check off-state transients at TRS.  /  see AUX control plan

## Source and preamp  /  Sheet 8

U130  /  Select XLR or TRS. Never both.

**PCB**  C63, C66 at U133 AVN5 pins. Short return to GND.

**PCB**  C62, C65 at U133 AVP5 pins. Short return to GND.

**PCB**  C64 at U133.14. Short return to GND.

U133  /  Serial gain and switch requests.

## Direction and inhibit  /  Sheet 8

U131  /  Receive or drive. Break first.

U132  /  Disable forces switches off.

## FLEX 03 / XLR phantom and DC isolation  /  Sheet 8

U136  /  Y3 sinks only for XLR RX with request, TRS and TX low, veto clear.  /  see P48 review

U137  /  Match both feed legs. Mute and verify discharge before changing direction.  /  see P48 review

## Capture and playback  /  Sheet 9

**PCB**  U134  /  Bypass pins 8 and 4 locally.

U134  /  300R feedback senses past 10R.

**PCB**  U135  /  Bypass pins 8 and 4 locally.

U135  /  1K2 and 620p close each loop.

## AUX / FLEX 03 mono headphones  /  Sheet 9

U330  /  Y3 asserts on TRS transmit only. Veto removes TX and T. Check decoder skew before release.  /  see AUX control plan

U331  /  SEL blocks the line switch. ARM enables the driver only with a valid route.  /  see AUX control plan

U332  /  Thermal pad to AVN5. Keep the two outputs separate. Check DC, load, faults and heat.  /  see AUX control plan

U333  /  Pin 4 and pad 21 to VN. Keep pump loops local. Check off-state transients at TRS.  /  see AUX control plan

## Source and preamp  /  Sheet 10

U140  /  Select XLR or TRS. Never both.

**PCB**  C90, C93 at U143 AVN5 pins. Short return to GND.

**PCB**  C89, C92 at U143 AVP5 pins. Short return to GND.

**PCB**  C91 at U143.14. Short return to GND.

U143  /  Serial gain and switch requests.

## Direction and inhibit  /  Sheet 10

U141  /  Receive or drive. Break first.

U142  /  Disable forces switches off.

## FLEX 04 / XLR phantom and DC isolation  /  Sheet 10

U146  /  Y3 sinks only for XLR RX with request, TRS and TX low, veto clear.  /  see P48 review

U147  /  Match both feed legs. Mute and verify discharge before changing direction.  /  see P48 review

## Capture and playback  /  Sheet 11

**PCB**  U144  /  Bypass pins 8 and 4 locally.

U144  /  300R feedback senses past 10R.

**PCB**  U145  /  Bypass pins 8 and 4 locally.

U145  /  1K2 and 620p close each loop.

## AUX / FLEX 04 mono headphones  /  Sheet 11

U340  /  Y3 asserts on TRS transmit only. Veto removes TX and T. Check decoder skew before release.  /  see AUX control plan

U341  /  SEL blocks the line switch. ARM enables the driver only with a valid route.  /  see AUX control plan

U342  /  Thermal pad to AVN5. Keep the two outputs separate. Check DC, load, faults and heat.  /  see AUX control plan

U343  /  Pin 4 and pad 21 to VN. Keep pump loops local. Check off-state transients at TRS.  /  see AUX control plan

## Source and preamp  /  Sheet 12

U150  /  Select XLR or TRS. Never both.

**PCB**  C117, C120 at U153 AVN5 pins. Short return to GND.

**PCB**  C116, C119 at U153 AVP5 pins. Short return to GND.

**PCB**  C118 at U153.14. Short return to GND.

U153  /  Serial gain and switch requests.

## Direction and inhibit  /  Sheet 12

U151  /  Receive or drive. Break first.

U152  /  Disable forces switches off.

## FLEX 05 / XLR phantom and DC isolation  /  Sheet 12

U156  /  Y3 sinks only for XLR RX with request, TRS and TX low, veto clear.  /  see P48 review

U157  /  Match both feed legs. Mute and verify discharge before changing direction.  /  see P48 review

## Capture and playback  /  Sheet 13

**PCB**  U154  /  Bypass pins 8 and 4 locally.

U154  /  300R feedback senses past 10R.

**PCB**  U155  /  Bypass pins 8 and 4 locally.

U155  /  1K2 and 620p close each loop.

## AUX / FLEX 05 mono headphones  /  Sheet 13

U350  /  Y3 asserts on TRS transmit only. Veto removes TX and T. Check decoder skew before release.  /  see AUX control plan

U351  /  SEL blocks the line switch. ARM enables the driver only with a valid route.  /  see AUX control plan

U352  /  Thermal pad to AVN5. Keep the two outputs separate. Check DC, load, faults and heat.  /  see AUX control plan

U353  /  Pin 4 and pad 21 to VN. Keep pump loops local. Check off-state transients at TRS.  /  see AUX control plan

## Source and preamp  /  Sheet 14

U160  /  Select XLR or TRS. Never both.

**PCB**  C144, C147 at U163 AVN5 pins. Short return to GND.

**PCB**  C143, C146 at U163 AVP5 pins. Short return to GND.

**PCB**  C145 at U163.14. Short return to GND.

U163  /  Serial gain and switch requests.

## Direction and inhibit  /  Sheet 14

U161  /  Receive or drive. Break first.

U162  /  Disable forces switches off.

## FLEX 06 / XLR phantom and DC isolation  /  Sheet 14

U166  /  Y3 sinks only for XLR RX with request, TRS and TX low, veto clear.  /  see P48 review

U167  /  Match both feed legs. Mute and verify discharge before changing direction.  /  see P48 review

## Capture and playback  /  Sheet 15

**PCB**  U164  /  Bypass pins 8 and 4 locally.

U164  /  300R feedback senses past 10R.

**PCB**  U165  /  Bypass pins 8 and 4 locally.

U165  /  1K2 and 620p close each loop.

## AUX / FLEX 06 mono headphones  /  Sheet 15

U360  /  Y3 asserts on TRS transmit only. Veto removes TX and T. Check decoder skew before release.  /  see AUX control plan

U361  /  SEL blocks the line switch. ARM enables the driver only with a valid route.  /  see AUX control plan

U362  /  Thermal pad to AVN5. Keep the two outputs separate. Check DC, load, faults and heat.  /  see AUX control plan

U363  /  Pin 4 and pad 21 to VN. Keep pump loops local. Check off-state transients at TRS.  /  see AUX control plan

## ADC0 / capture  /  Sheet 16

**PCB**  C422 at U30.31. Short return to GND.

**PCB**  U30   4 bypass assignments in placement.json. Short return to GND.

U30  /  FLEX 01 to 08 into ADC_SD0.

## DAC0 / playback  /  Sheet 16

**PCB**  C429 at U32.11. Short return to GND.

**PCB**  U32   6 bypass assignments in placement.json. Short return to GND.

U32  /  First eight line drivers.

## W02 / 40 contacts  /  Sheet 18

**PCB**  J102  /  BOT J8.1 to pin 1. Mate below at BOT.

## AUX / row R controls  /  Sheet 18

U84  /  Write both latches low first. Ports 06, 07, 16 and 17 are spare outputs. Never recall ARM.  /  see AUX control plan

## Source and preamp  /  Sheet 19

U170  /  Select XLR or TRS. Never both.

**PCB**  C171, C174 at U173 AVN5 pins. Short return to GND.

**PCB**  C170, C173 at U173 AVP5 pins. Short return to GND.

**PCB**  C172 at U173.14. Short return to GND.

U173  /  Serial gain and switch requests.

## Direction and inhibit  /  Sheet 19

U171  /  Receive or drive. Break first.

U172  /  Disable forces switches off.

## FLEX 07 / XLR phantom and DC isolation  /  Sheet 19

U176  /  Y3 sinks only for XLR RX with request, TRS and TX low, veto clear.  /  see P48 review

U177  /  Match both feed legs. Mute and verify discharge before changing direction.  /  see P48 review

## Capture and playback  /  Sheet 20

**PCB**  U174  /  Bypass pins 8 and 4 locally.

U174  /  300R feedback senses past 10R.

**PCB**  U175  /  Bypass pins 8 and 4 locally.

U175  /  1K2 and 620p close each loop.

## AUX / FLEX 07 mono headphones  /  Sheet 20

U370  /  Y3 asserts on TRS transmit only. Veto removes TX and T. Check decoder skew before release.  /  see AUX control plan

U371  /  SEL blocks the line switch. ARM enables the driver only with a valid route.  /  see AUX control plan

U372  /  Thermal pad to AVN5. Keep the two outputs separate. Check DC, load, faults and heat.  /  see AUX control plan

U373  /  Pin 4 and pad 21 to VN. Keep pump loops local. Check off-state transients at TRS.  /  see AUX control plan

## Source and preamp  /  Sheet 21

U180  /  Select XLR or TRS. Never both.

**PCB**  C198, C201 at U183 AVN5 pins. Short return to GND.

**PCB**  C197, C200 at U183 AVP5 pins. Short return to GND.

**PCB**  C199 at U183.14. Short return to GND.

U183  /  Serial gain and switch requests.

## Direction and inhibit  /  Sheet 21

U181  /  Receive or drive. Break first.

U182  /  Disable forces switches off.

## FLEX 08 / XLR phantom and DC isolation  /  Sheet 21

U186  /  Y3 sinks only for XLR RX with request, TRS and TX low, veto clear.  /  see P48 review

U187  /  Match both feed legs. Mute and verify discharge before changing direction.  /  see P48 review

## Capture and playback  /  Sheet 22

**PCB**  U184  /  Bypass pins 8 and 4 locally.

U184  /  300R feedback senses past 10R.

**PCB**  U185  /  Bypass pins 8 and 4 locally.

U185  /  1K2 and 620p close each loop.

## AUX / FLEX 08 mono headphones  /  Sheet 22

U380  /  Y3 asserts on TRS transmit only. Veto removes TX and T. Check decoder skew before release.  /  see AUX control plan

U381  /  SEL blocks the line switch. ARM enables the driver only with a valid route.  /  see AUX control plan

U382  /  Thermal pad to AVN5. Keep the two outputs separate. Check DC, load, faults and heat.  /  see AUX control plan

U383  /  Pin 4 and pad 21 to VN. Keep pump loops local. Check off-state transients at TRS.  /  see AUX control plan

## Source and preamp  /  Sheet 23

U190  /  Select XLR or TRS. Never both.

**PCB**  C225, C228 at U193 AVN5 pins. Short return to GND.

**PCB**  C224, C227 at U193 AVP5 pins. Short return to GND.

**PCB**  C226 at U193.14. Short return to GND.

U193  /  Serial gain and switch requests.

## Direction and inhibit  /  Sheet 23

U191  /  Receive or drive. Break first.

U192  /  Disable forces switches off.

## FLEX 09 / XLR phantom and DC isolation  /  Sheet 23

U196  /  Y3 sinks only for XLR RX with request, TRS and TX low, veto clear.  /  see P48 review

U197  /  Match both feed legs. Mute and verify discharge before changing direction.  /  see P48 review

## Capture and playback  /  Sheet 24

**PCB**  U194  /  Bypass pins 8 and 4 locally.

U194  /  300R feedback senses past 10R.

**PCB**  U195  /  Bypass pins 8 and 4 locally.

U195  /  1K2 and 620p close each loop.

## AUX / FLEX 09 mono headphones  /  Sheet 24

U390  /  Y3 asserts on TRS transmit only. Veto removes TX and T. Check decoder skew before release.  /  see AUX control plan

U391  /  SEL blocks the line switch. ARM enables the driver only with a valid route.  /  see AUX control plan

U392  /  Thermal pad to AVN5. Keep the two outputs separate. Check DC, load, faults and heat.  /  see AUX control plan

U393  /  Pin 4 and pad 21 to VN. Keep pump loops local. Check off-state transients at TRS.  /  see AUX control plan

## Source and preamp  /  Sheet 25

U200  /  Select XLR or TRS. Never both.

**PCB**  C252, C255 at U203 AVN5 pins. Short return to GND.

**PCB**  C251, C254 at U203 AVP5 pins. Short return to GND.

**PCB**  C253 at U203.14. Short return to GND.

U203  /  Serial gain and switch requests.

## Direction and inhibit  /  Sheet 25

U201  /  Receive or drive. Break first.

U202  /  Disable forces switches off.

## FLEX 10 / XLR phantom and DC isolation  /  Sheet 25

U206  /  Y3 sinks only for XLR RX with request, TRS and TX low, veto clear.  /  see P48 review

U207  /  Match both feed legs. Mute and verify discharge before changing direction.  /  see P48 review

## Capture and playback  /  Sheet 26

**PCB**  U204  /  Bypass pins 8 and 4 locally.

U204  /  300R feedback senses past 10R.

**PCB**  U205  /  Bypass pins 8 and 4 locally.

U205  /  1K2 and 620p close each loop.

## AUX / FLEX 10 mono headphones  /  Sheet 26

U400  /  Y3 asserts on TRS transmit only. Veto removes TX and T. Check decoder skew before release.  /  see AUX control plan

U401  /  SEL blocks the line switch. ARM enables the driver only with a valid route.  /  see AUX control plan

U402  /  Thermal pad to AVN5. Keep the two outputs separate. Check DC, load, faults and heat.  /  see AUX control plan

U403  /  Pin 4 and pad 21 to VN. Keep pump loops local. Check off-state transients at TRS.  /  see AUX control plan

## Source and preamp  /  Sheet 27

U210  /  Select XLR or TRS. Never both.

**PCB**  C279, C282 at U213 AVN5 pins. Short return to GND.

**PCB**  C278, C281 at U213 AVP5 pins. Short return to GND.

**PCB**  C280 at U213.14. Short return to GND.

U213  /  Serial gain and switch requests.

## Direction and inhibit  /  Sheet 27

U211  /  Receive or drive. Break first.

U212  /  Disable forces switches off.

## FLEX 11 / XLR phantom and DC isolation  /  Sheet 27

U216  /  Y3 sinks only for XLR RX with request, TRS and TX low, veto clear.  /  see P48 review

U217  /  Match both feed legs. Mute and verify discharge before changing direction.  /  see P48 review

## Capture and playback  /  Sheet 28

**PCB**  U214  /  Bypass pins 8 and 4 locally.

U214  /  300R feedback senses past 10R.

**PCB**  U215  /  Bypass pins 8 and 4 locally.

U215  /  1K2 and 620p close each loop.

## AUX / FLEX 11 mono headphones  /  Sheet 28

U410  /  Y3 asserts on TRS transmit only. Veto removes TX and T. Check decoder skew before release.  /  see AUX control plan

U411  /  SEL blocks the line switch. ARM enables the driver only with a valid route.  /  see AUX control plan

U412  /  Thermal pad to AVN5. Keep the two outputs separate. Check DC, load, faults and heat.  /  see AUX control plan

U413  /  Pin 4 and pad 21 to VN. Keep pump loops local. Check off-state transients at TRS.  /  see AUX control plan

## Source and preamp  /  Sheet 29

U220  /  Select XLR or TRS. Never both.

**PCB**  C306, C309 at U223 AVN5 pins. Short return to GND.

**PCB**  C305, C308 at U223 AVP5 pins. Short return to GND.

**PCB**  C307 at U223.14. Short return to GND.

U223  /  Serial gain and switch requests.

## Direction and inhibit  /  Sheet 29

U221  /  Receive or drive. Break first.

U222  /  Disable forces switches off.

## FLEX 12 / XLR phantom and DC isolation  /  Sheet 29

U226  /  Y3 sinks only for XLR RX with request, TRS and TX low, veto clear.  /  see P48 review

U227  /  Match both feed legs. Mute and verify discharge before changing direction.  /  see P48 review

## Capture and playback  /  Sheet 30

**PCB**  U224  /  Bypass pins 8 and 4 locally.

U224  /  300R feedback senses past 10R.

**PCB**  U225  /  Bypass pins 8 and 4 locally.

U225  /  1K2 and 620p close each loop.

## AUX / FLEX 12 mono headphones  /  Sheet 30

U420  /  Y3 asserts on TRS transmit only. Veto removes TX and T. Check decoder skew before release.  /  see AUX control plan

U421  /  SEL blocks the line switch. ARM enables the driver only with a valid route.  /  see AUX control plan

U422  /  Thermal pad to AVN5. Keep the two outputs separate. Check DC, load, faults and heat.  /  see AUX control plan

U423  /  Pin 4 and pad 21 to VN. Keep pump loops local. Check off-state transients at TRS.  /  see AUX control plan

## ADC1 / capture  /  Sheet 31

**PCB**  C449 at U31.31. Short return to GND.

**PCB**  U31   4 bypass assignments in placement.json. Short return to GND.

U31  /  FLEX 09 to 12 into ADC_SD1.

## DAC1 / playback  /  Sheet 31

**PCB**  C456 at U33.11. Short return to GND.

**PCB**  U33   6 bypass assignments in placement.json. Short return to GND.

U33  /  OUT5/6 house. OUT7/8 cue.

## House to U242  /  Sheet 32

U240  /  Main L from U33 OUT5.

U241  /  Main R from U33 OUT6.

## Cue to U243  /  Sheet 32

U244  /  U33 slot 14 to PHONES L. Keep clear of the house pair.  /  see CS4308P output circuit

U245  /  U33 slot 15 to PHONES R. Keep clear of the house pair.  /  see CS4308P output circuit

## Output / house mute and private phones  /  Sheet 33

**PCB**  C342, C344 at U243 AVN5 pins. Short return to GND.

**PCB**  C341, C343 at U243.2. Short return to GND.

**PCB**  J103  /  Return to star via 0R.

U242  /  U246 gates house and cue separately under OUT_PERMIT.  /  see Control plan

U243  /  Private cue from U244 and U245. Verify DC, load and heat.  /  see OPA1622 pin functions

U246  /  Both paths require U43. Clear U82 P15 and P16 before setting directions.  /  see SN74LVC2G08 table 1

## STM32 / supervisor, SAI and USB  /  Sheet 35

**PCB**  U2   22 bypass assignments in placement.json. Short return to GND.

**PCB**  U2   4 bypass assignments in placement.json. Short return to GND.

**PCB**  C552 at U2.J6. Short return to GND.

**PCB**  SW1  /  Rear setup access. Check actuator alignment and ESD. No MCU reset.  /  see C1 panel schedule

U2  /  LDO proposal. Check SMPS pins, DVDD and reset. Start with internal flash.  /  see ST AN5935

## USB-C / CC detection and PD  /  Sheet 36

**PCB**  I2C pull-ups   R561 on PD_BOOT_SCL, R560 on PD_BOOT_SDA to PD_LDO33.

**PCB**  J113  /  W13 VBUS and return. Verify latch and current.

U5  /  U85 patch required. Verify SafeMode straps, boot and VBUS protection.  /  see TPS25751D table 8-6

U85  /  Program off board before fitting. WP high. Dedicated I2Cc only.  /  see U5 boot

## W04 / 3 contacts  /  Sheet 37

**PCB**  J104  /  Wiper on contact 2.

## Radio / SDIO and reset  /  Sheet 38

**PCB**  U3  /  W10 to ANT1 via MHF IV. Leave ANT2 open. Check EN and boot pulls.  /  see ESP32-C5-MINI-1U table 3-2

## SAI audio  /  Sheet 39

U10  /  SAI data. Two lanes each way.

## Supervisor SPI  /  Sheet 39

U11  /  SPI commands and readback.

## Supervision  /  Sheet 39

U12  /  IRQ, ready and heartbeat.

## Converter SPI  /  Sheet 40

U13  /  Converter serial interface.

## Converter selects  /  Sheet 40

U14  /  One select per converter.

## SAI clocks  /  Sheet 40

U15  /  Translate audio timing.

## Updates  /  Sheet 41

U88  /  XSPI2. Use four-byte addresses. Protect running slot and recovery metadata.  /  see Offline update contract

U89  /  Never enable with an external J201 probe. Keep the U4 factory image unchanged.  /  see Offline update contract

## STATUS / front lamp  /  Sheet 42

**PCB**  J114  /  W14  J114. Pin 1 5 V, pin 2 pixel data, pin 3 GND. Secure tail.  /  see C1 mechanical schedule

**PCB**  U92  /  PA8 idle low. Bypass pin 5. W14 to insulated 5 mm pixel leads.  /  see W14

## Network / front PHY / J105 to U20  /  Sheet 44

**PCB**  U20   8 bypass assignments in placement.json. Short return to GND.

**PCB**  U20   6 bypass assignments in placement.json. Short return to GND.

**PCB**  U20   4 bypass assignments in placement.json. Short return to GND.

**PCB**  J105  /  Pairs 12, 36, 45, 78. G via 9.

U20  /  Verify integrated magnetics, G and strap levels. XI needs 25 MHz.  /  see TI DP83867IR table 5-1

## Link A / rear PHY / J106 to U21  /  Sheet 45

**PCB**  U21   8 bypass assignments in placement.json. Short return to GND.

**PCB**  U21   6 bypass assignments in placement.json. Short return to GND.

**PCB**  U21   4 bypass assignments in placement.json. Short return to GND.

**PCB**  J106  /  Check G contact and flange. No assumed chassis bond.  /  see C1 mechanical schedule

U21  /  Verify integrated magnetics, G and strap levels. XI needs 25 MHz.  /  see TI DP83867IR table 5-1

## Link B / rear PHY / J107 to U22  /  Sheet 46

**PCB**  U22   8 bypass assignments in placement.json. Short return to GND.

**PCB**  U22   6 bypass assignments in placement.json. Short return to GND.

**PCB**  U22   4 bypass assignments in placement.json. Short return to GND.

**PCB**  J107  /  Check G contact and flange. No assumed chassis bond.  /  see C1 mechanical schedule

U22  /  Verify integrated magnetics, G and strap levels. XI needs 25 MHz.  /  see TI DP83867IR table 5-1

## Audio fabric  /  Sheet 47

**PCB**  U1   17 bypass assignments in placement.json. Short return to GND.

**PCB**  C763 at U1.D6, C764 at U1.D10. Short return to GND.

**PCB**  C765 at U1.B7, C766 at U1.B9. Short return to GND.

U1  /  1V8 banks. PCIe lane 0 uses dedicated GTP and A13 reset. E22 held.  /  see FPGA physical map

U6  /  Unused until PHY qualification. Keep CS# high. CK# tied low.  /  see Infineon S27KS0642, note 2 and Fig. 34

## FPGA configuration  /  Sheet 48

U4  /  Master SPI x1 at start. PUDC_B pulled to VCCO_14 by 1K.  /  see AMD UG475 p22 / UG470

## JTAG  /  Sheet 48

J201  /  Program U1 at 1V8.

## SWD  /  Sheet 48

J202  /  Debug U2 at 3V3.

## W08 / PCIe, USB and reset  /  Sheet 49

**PCB**  J108  /  W08. TX caps near FPGA. Check shield and pair loss.

U93  /  PERST held low. Require clock, rails and approved router reset source.  /  see Host review

## GTP / analog supply and calibration  /  Sheet 50

**PCB**  U94  /  Review noise, ramp, load and heat. Place 100R at U1 F8. Bypass both GTP rails at U1.  /  see AMD UG482

## PCIe / common reference  /  Sheet 51

U95  /  HOLD. Confirm termination, EP, jitter, SSC and router clock input before fit.  /  see Si52112 B3

## PortPower  /  Sheet 53

**PCB**  J109  /  RPS-65-24 CN2 to J109. Isolated 24 V only. Check input protection.  /  see C1 mechanical schedule

**PCB**  J109  /  W09  J109. Isolated DC only. Check harness retention and current.  /  see C1 mechanical schedule

D13  /  W09 supplies the mixer through D13. Test voltage and heat under load.  /  see DC review

D14  /  Do not fit until UVLO, reverse leakage and the W13 harness are qualified.  /  see DC review

U86  /  Do not fit. Check trim, temperature, PP5V limits and available AC power.  /  see DC review

U91  /  Default off. Keep D14 open. Check 2.77 A limit against 2.90 A budget, inrush and exact contract.  /  see PD review

## Common loads / either qualified input  /  Sheet 53

**Calculation**  V(5V) / V(BUCK_FB) = 1 + R265/R266 = 5.02 unloaded

U60  /  5.02 V nominal. Check effective output capacitance and start-up.  /  see TI TPSM63606 table 7-1

**PCB**  U61  /  C700 and C701 at VIN. Check both audio rails under asymmetric loading.  /  see Noise review

U61  /  9-36 V in. Pin 6 open is ON. COM bonded to GND. Derate above 60 C.  /  see THN 15WI pp1,3,4

## FPGA core and I/O  /  Sheet 54

U62  /  VSET 28K7. Verify sequencing, effective capacitance and load.  /  see TI TPSM82866A table 7-2

U63  /  VSET 133K. Verify sequencing, effective capacitance and load.  /  see TI TPSM82866A table 7-2

## 3.3 V digital and analog  /  Sheet 54

U64  /  VSET 205K. Verify sequencing, effective capacitance and load.  /  see TI TPSM82866A table 7-2

U67  /  VSET 205K. Verify sequencing, effective capacitance and load.  /  see TI TPSM82866A table 7-2

## PHY core and 2.5 V  /  Sheet 54

U65  /  VSET 28K7. Verify sequencing, effective capacitance and load.  /  see TI TPSM82866A table 7-2

U66  /  VSET 162K. Verify sequencing, effective capacitance and load.  /  see TI TPSM82866A table 7-2

## Microphone power / supply and channel requests  /  Sheet 55

U80  /  Series output. Leave midpoint and remote open. XLR pin 1 returns via CHASSIS.  /  see P48 review

U81  /  45.88 V target. Verify dropout, faults and peaks below 50 V before release.  /  see P48 review

U82  /  P14 input only. Clear requests before enabling ports. Re-arm only for a confirmed mic.  /  see P48 review

## MicCutoff  /  Sheet 55

U87  /  47.84 V nominal trip. Check worst-case surge at each jack. Keep RTN isolated from CHASSIS.  /  see TPS2660 family

## Power bay / fan and temperature  /  Sheet 56

**PCB**  J110  /  NF-A4x10 5V PWM only. Verify startup, return currents and cable restraint.  /  see C1 mechanical schedule

**PCB**  J111  /  10k NTCLE100E3103JB0 at supply air. Keep within insulated low voltage zone.  /  see C1 mechanical schedule

F1  /  Review 0.20 A hold vs temperature, starting surge and loop protection.  /  see 1206L data

U90  /  PWM low gives full speed. Tach loss or bad probe blocks power grants.  /  see Cooling policy

## Permit / rail checks and mute  /  Sheet 58

U70  /  All local rails must be valid.

U71  /  Combine permits before unmute.

U72  /  Review rail sequencing, watchdog latch and mute timing before release.  /  see Control plan

U73  /  Set active levels at reset.

## Hardware veto  /  Sheet 59

U74  /  Force mute during a fault.

## Host watchdog  /  Sheet 59

U75  /  Check service pulse window.

## PGA readback  /  Sheet 59

U76  /  Enable one PGA return at a time.

## Monitor and thermal input  /  Sheet 59

J203  /  A disconnected thermal contact must hold the front end off.  /  see Control plan

## Audio and system clocks  /  Sheet 60

U40  /  Check loop filters, EEPROM and phase. DIV_CLK must track 256 fs.  /  see LMK03328 section 5

## Frame divider U41  /  Sheet 61

U41  /  Count low four clock bits.

## Frame divider U42  /  Sheet 61

U42  /  Upper four bits. Divide by 256.

## Frame distribution  /  Sheet 61

U43  /  Match clock logic levels.
