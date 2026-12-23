# Schematic notes

## W01 / 40 contacts  /  Sheet 3

**PCB**  J101  /  TOP J8.1-40 to J101.40-1.

## AUX / row L controls  /  Sheet 3

U83  /  I2C 0x23. Clear both latches before output. Leave spare ports as inputs. Never recall ARM.  /  see AUX control plan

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

**PCB**  J102  /  BOT J8.1-40 to J102.1-40. Mate below.

## AUX / row R controls  /  Sheet 18

U84  /  I2C 0x22. Clear both latches before output. Leave spare ports as inputs. Never recall ARM.  /  see AUX control plan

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

**PCB**  J103  /  HP J2.2 return via R226.

U242  /  U246 gates house and cue separately under OUT_PERMIT.  /  see Control plan

U243  /  Private cue from U244 and U245. Verify DC, load and heat.  /  see OPA1622 pin functions

U246  /  Both paths require U43. Clear U82 P15 and P16 before setting directions.  /  see SN74LVC2G08 table 1

## COMPUTER / power input and CC  /  Sheet 35

**PCB**  I2C pull-ups   R561 on PD_BOOT_SCL, R560 on PD_BOOT_SDA to PD_LDO33.

**PCB**  J113  /  W13 VBUS and return. Verify latch and current.

U5  /  CC total 200-480 pF per leg including W08, protection and both boards. Check boot and VBUS.  /  see TPS25751D 6.4 and table 8-6

U5  /  COMPUTER sink only. Verify termination of isolated PP5V pins with TI.  /  see TPS25751 table 5-1

U85  /  Program off board before fitting. WP high. Dedicated I2Cc only.  /  see U5 boot

## W04 / HP level control  /  Sheet 36

**PCB**  J104  /  HP J3.2 via W04. R704 pulls LEVEL_ADC low if unplugged.

## Rear Wi-Fi setup  /  Sheet 36

**PCB**  SW1  /  Rear setup access. Check actuator alignment and ESD. No MCU reset.  /  see C2 panel schedule

## Radio / SDIO and reset  /  Sheet 37

**PCB**  U3  /  W10 to ANT1 via MHF IV. Leave ANT2 open. Check EN and boot pulls.  /  see ESP32-C5-MINI-1U table 3-2

## STATUS / front lamp  /  Sheet 38

**PCB**  J114  /  W14  J114. Pin 1 5 V, pin 2 pixel data, pin 3 GND. Secure tail.  /  see C1 mechanical schedule

**PCB**  U92  /  PA8 idle low. Bypass pin 5. W14 to insulated 5 mm pixel leads.  /  see W14

## Network / front PHY / J105 to U20  /  Sheet 40

**PCB**  U20   8 bypass assignments in placement.json. Short return to GND.

**PCB**  U20   4 bypass assignments in placement.json. Short return to GND.

**PCB**  J105  /  NET J2.9 is G. Bond open.

U20  /  Keep RX high-Z at reset. Verify XI swing, magnetics and G bond.  /  see TI DP83867IR tables 7-5, 7-6 and 9-2

## Link A / rear PHY / J106 to U21  /  Sheet 41

**PCB**  U21   8 bypass assignments in placement.json. Short return to GND.

**PCB**  U21   4 bypass assignments in placement.json. Short return to GND.

**PCB**  J106  /  Check G contact and flange. No assumed chassis bond.  /  see C1 mechanical schedule

U21  /  Keep RX high-Z at reset. Verify XI swing, magnetics and G bond.  /  see TI DP83867IR tables 7-5, 7-6 and 9-2

## Link B / rear PHY / J107 to U22  /  Sheet 42

**PCB**  U22   8 bypass assignments in placement.json. Short return to GND.

**PCB**  U22   4 bypass assignments in placement.json. Short return to GND.

**PCB**  J107  /  Check G contact and flange. No assumed chassis bond.  /  see C1 mechanical schedule

U22  /  Keep RX high-Z at reset. Verify XI swing, magnetics and G bond.  /  see TI DP83867IR tables 7-5, 7-6 and 9-2

## W08 / COMPUTER and HOST  /  Sheet 43

**PCB**  J108  /  W08. Shield and pin 8 are separate. Match each pair across both boards and the FFC.

## COMPUTER / SuperSpeed orientation  /  Sheet 43

**PCB**  C834, C835, C836 at U98.6. Short return to GND.

**PCB**  U98  /  C834-C836 at pin 6. EP to GND. Verify full W08 loss and both orientations.

U98  /  CC1 selects B. CC2 selects C. U5 GPIO1 and GPIO2 open drain. Verify U85 patch and attach timing.  /  see SLASE74F figure 11 and SLVUCR8B table 5-6

## COMPUTER / FX3  /  Sheet 44

**PCB**  C800 + 10 caps at U96 1V2_FX pins. Short return to GND.

**PCB**  C819 + 10 caps at U96 1V8 pins. Short return to GND.

**PCB**  C811, C812 at U96.A7. Short return to GND.

**PCB**  C813, C814 at U96.A2. Short return to GND.

**PCB**  C815, C816 at U96.B5. Short return to GND.

**PCB**  C817, C818 at U96.B6. Short return to GND.

**PCB**  U96  /  A2 / U3RXVDDQ / FX_1V2_RX / C813 C814.

**PCB**  U96  /  A7 / AVDD / FX_1V2_PLL / C811 C812.

**PCB**  U96  /  B1 / VIO4 / 1V8 / C826 C827.

**PCB**  U96  /  B5 / U3TXVDDQ / FX_1V2_TX / C815 C816.

**PCB**  U96  /  B6 / CVDDQ / FX_1V8_CLK / C817 C818.

**PCB**  U96  /  B10 / VDD / 1V2_FX / C800 C801 C802.

**PCB**  U96  /  C3 / VDD / 1V2_FX / C809.

**PCB**  U96  /  C11 / VIO5 / 1V8 / C828 C829.

**PCB**  U96  /  C832 and C833 in series by A5 and A6. Match geometry and check reference planes.

**PCB**  U96  /  E3 / VIO3 / 1V8 / C824 C825.

**PCB**  U96  /  E9 / VDD / 1V2_FX / C810.

**PCB**  U96  /  E11 / VBUS / FX_VBUS_SENSE / C830.

**PCB**  U96  /  F1 / VIO2 / 1V8 / C822 C823.

**PCB**  U96  /  F11 / VDD / 1V2_FX / C807.

**PCB**  U96  /  H1 / VDD / 1V2_FX / C805.

**PCB**  U96  /  H11 / VIO1 / 1V8 / C819 C820.

**PCB**  U96  /  J11 / VDD / 1V2_FX / C803 C804.

**PCB**  U96  /  L5 / VDD / 1V2_FX / C808.

**PCB**  U96  /  L7 / VDD / 1V2_FX / C806.

**PCB**  U96  /  L9 / VIO1 / 1V8 / C821.

**PCB**  U96  /  R622 at B3 and R623 at C8. Short local ground returns.

U96  /  HOLD / Verify 1V2, clock, reset, VBUS sensing, switch timing and boot before use.  /  see USB-REVIEW.md

## FX3 / SPI boot  /  Sheet 44

**PCB**  C831 at U97.8. Short return to GND.

**PCB**  U97  /  C831 at pin 8. Keep SPI short. No pull-up on MISO or MOSI.

U97  /  Single ROM image at 0. Boot 0Z1. Verify USB recovery before field writes.  /  see AN76405 section 7

## FX3 / I2C2 supervisor  /  Sheet 44

U404  /  FX3 master. PB10 SCL on F10, PB11 SDA on F9. Check 100 kHz rise times and power-off isolation.  /  see TCA9517A

## W15 / HOST supply  /  Sheet 45

J115  /  HOLD / No power until CC control, AC grant and protected 5 V source are verified.  /  see USB-REVIEW.md

## HOST / PD source 0x20  /  Sheet 46

U103  /  SafeMode 7/0. Fixed source only. No sink or swap. Check unused PPHV island and CC loading before release.  /  see TPS25751 tables 8-5 and 8-6

## I2C1 / switched branch  /  Sheet 46

U106  /  A is always on. B follows HOST. Verify isolation during power transitions and I2C low margins.  /  see TCA9517A

## HOST patch / 0x50  /  Sheet 46

**PCB**  I2C pull-ups   R643 on HPD_BOOT_SCL, R642 on HPD_BOOT_SDA to HPD_LDO33.

U104  /  Dedicated HOST image required. Program off board. Never reuse U85 image.  /  see TPS25751 section 8.4.1

## DC bus / AC and COMPUTER admission  /  Sheet 48

**PCB**  J109  /  RPS-65-24 CN2 to J109. Isolated 24 V only. Check input protection.  /  see C1 mechanical schedule

**PCB**  J109  /  W09  J109. Isolated DC only. Check harness retention and current.  /  see C1 mechanical schedule

D13  /  W09 supplies the mixer through D13. Test voltage and heat under load.  /  see DC review

D14  /  Do not fit until UVLO, reverse leakage and the W13 harness are qualified.  /  see DC review

U91  /  Keep D14 open. GPIO0 cannot prove the sink contract alone. Check 2.77 A limit vs 2.90 A.  /  see TI SLVUCR8B tables 5-4, 5-6

## Common loads / either qualified input  /  Sheet 48

**Calculation**  V(5V) / V(BUCK_FB) = 1 + R265/R266 = 5.02 unloaded

U60  /  5.02 V nominal. Check effective output capacitance and start-up.  /  see TI TPSM63606 table 7-1

**PCB**  U61  /  C700 and C701 at VIN. Check both audio rails under asymmetric loading.  /  see Noise review

U61  /  9-36 V in. Pin 6 open is ON. COM bonded to GND. Derate above 60 C.  /  see THN 15WI pp1,3,4

## 1V8 fixed  /  Sheet 49

U63  /  VSET 133K. Verify sequencing, effective capacitance and load.  /  see TI TPSM82866A table 7-2

## 3.3 V digital and analog  /  Sheet 49

U64  /  VSET 205K. Verify sequencing, effective capacitance and load.  /  see TI TPSM82866A table 7-2

U67  /  VSET 205K. Verify sequencing, effective capacitance and load.  /  see TI TPSM82866A table 7-2

## PHY core and 2.5 V  /  Sheet 49

U65  /  VSET 28K7. Verify sequencing, effective capacitance and load.  /  see TI TPSM82866A table 7-2

U66  /  VSET 162K. Verify sequencing, effective capacitance and load.  /  see TI TPSM82866A table 7-2

## Microphone power / supply and channel requests  /  Sheet 50

U80  /  Series output. Leave midpoint and remote open. XLR pin 1 returns via CHASSIS.  /  see P48 review

U81  /  45.88 V target. Verify dropout, faults and peaks below 50 V before release.  /  see P48 review

U82  /  P14 input only. Clear requests before enabling ports. Re-arm only for a confirmed mic.  /  see P48 review

U82  /  P17 requests AC accessory power. Default input. Clear latch before enabling. Drop before shutdown.  /  see HOST budget

## MicCutoff  /  Sheet 50

U87  /  47.84 V nominal trip. Check worst-case surge at each jack. Keep RTN isolated from CHASSIS.  /  see TPS2660 family

## Power bay / fan and temperature  /  Sheet 51

**PCB**  J110  /  NF-A4x10 5V PWM only. Verify startup, return currents and cable restraint.  /  see C1 mechanical schedule

**PCB**  J111  /  10k NTCLE100E3103JB0 at supply air. Keep within insulated low voltage zone.  /  see C1 mechanical schedule

F1  /  Review 0.20 A hold vs temperature, starting surge and loop protection.  /  see 1206L data

U90  /  PWM low gives full speed. Tach loss or bad probe blocks power grants.  /  see Cooling policy

## FX3 / 1.2 V  /  Sheet 52

**PCB**  U99  /  VOS and FB at output. Short VIN loops. No series bead on VDD. Verify effective output capacitance and transient droop.

## FX3 / release after rails  /  Sheet 52

**PCB**  C844 at U100.6. Short return to GND.

**PCB**  U100  /  CT open for 12 to 28 ms. MR follows U99 PG. Verify both filtered PHY supplies before C5 rises.

## FX3 / 19.2 MHz  /  Sheet 52

**PCB**  C845 at Y5.4. Short return to GND.

**PCB**  Y5  /  C845 at pin 4. Short direct trace to U96.D7. FSLC = 100. Confirm jitter before release.

## COMPUTER / VBUS present  /  Sheet 53

**PCB**  C846 at U101.6. Short return to GND.

U101  /  VBUS presence only. CT open. Check divider at cold start and detach. No PD load grant.  /  see TPS3808 tables 6.5 and 6.6

## E11 / local 5 V  /  Sheet 53

**PCB**  C847 at U102.1. Short return to GND.

**PCB**  U102  /  QOD to VOUT. C830 stays at U96.E11. Never join raw VBUS or HOST_5V to this branch.

## AC only / HOST regulator  /  Sheet 54

**Calculation**  V(HOST_PP5) / V(HOST_FB) = 1 + R635/R636 = 5.12 unloaded

U86  /  HOLD. 5.12 V nominal. P17 enables only after AC budget approval. Check dropout, bulk startup and turn-off.  /  see TPSM63606 table 6-1

## HOST / local logic  /  Sheet 54

U105  /  PG gates HOST logic. Measure discharge and reverse current after AC loss.  /  see TLV755P

## AC and watchdog veto  /  Sheet 55

**PCB**  C864 at U107.6. Short return to GND.

U107  /  AC_SENSE below 2.79 V or U75 reset clears the grant. CT open. Measure delay and loss of AC.  /  see TPS3808G30

## Fresh P17 edge  /  Sheet 55

**PCB**  C865 at U108.14. Short return to GND.

U108  /  P17 rising edge sets Q only after reset release. Retained high cannot restart. Check recovery time.  /  see SN74HCS74

## Enable while requested  /  Sheet 55

**PCB**  C866 at U109.5. Short return to GND.

U109  /  P17 low stops U86 even if Q stays high. R645 defaults off. Check rail collapse.  /  see SN74LVC1G08

## Permit / rail checks and mute  /  Sheet 57

U70  /  All local rails must be valid.

U71  /  Combine permits before unmute.

U72  /  Check the hardware veto and mute timing with CORE watchdog U75.  /  see Control plan

U73  /  Set active levels at reset.

## Hardware veto  /  Sheet 58

U74  /  Force mute during a fault.

## PGA readback  /  Sheet 58

U76  /  Enable one PGA return at a time.

## Monitor and thermal input  /  Sheet 58

J203  /  A disconnected thermal contact must hold the front end off.  /  see Control plan

## Front array / CORE J401  /  Sheet 61

**PCB**  J301  /  Front array / CORE J401. A1 at lower right. Use both locators. Check 8 mm separation.

J301  /  Keep D2-D5 open. Do not drive spare GPIO.  /  see CORE contact schedule

## Rear array / CORE J402  /  Sheet 62

**PCB**  J302  /  Rear array / CORE J402. A1 at lower right. Use both locators. Check 8 mm separation.

J302  /  GPIF II at 1.8 V. Leave spare and reserved contacts open on MAIN.  /  see CORE contact schedule
