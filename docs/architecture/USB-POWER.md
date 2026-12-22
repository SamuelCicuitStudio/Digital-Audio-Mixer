# USB-C power on one BETTY

**C1 remains an unpowered review.** D14 and U86 are do-not-fit. U85 has no approved image. Firmware limits are zero. P48, powered headphone switching, LINK power admission and USB sourcing stay inhibited. The [calculator](power-modes.html) and control surface simulate the targets below.

## Scope of the C1 figures

These limits apply only to **USB / PD**, the STM32 port. The [Thunderbolt device port](HOST-TRANSPORT.md#usb-power-without-ac) requires local AC and has no role in powering BETTY or peripherals. A PD contract on the STM32 port cannot enable Thunderbolt. The C1 figures exclude the bridge and STATUS lamp. Charging while streaming over PCIe remains blocked until the combined AC load is qualified.

## Choosing a source

**Two 45 W offers can behave differently.** The [offline policy test](../../firmware/stm32/tests/power.c) uses the two fixed offers in [TI table 5-4](https://www.ti.com/lit/ug/slvucr8b/slvucr8b.pdf#page=92). With simulated qualified limits, 15 V at 3 A requires operator confirmation, while 20 V at 2.25 A stays blocked. A charger provides no computer audio session. These checks exercise the controller policy after startup. They do not qualify the pre-boot circuit.

Check the **power supplied by this port**, including when other ports are occupied. A laptop's charging input rating tells you very little about its output. For audio the cable also needs USB data. A charger leaves the port occupied. Use Wi-Fi control or the wired NETWORK port in that case.

| Available power | Local mixer after qualification | Powered FLEX allowance |
| --- | --- | --- |
| Healthy local AC | Local, LINK with AC at every member, computer audio or one approved peripheral | 12 |
| Fixed 20 V / 3 A requested and accepted | Full local, including P48, fixed Main L/R, stereo PHONES, Wi-Fi and NETWORK | 12 |
| Fixed 15 V / 3 A requested and accepted | Start muted. Confirm limited mode for this connection. Keep normal inputs, balanced line outputs and fixed PHONES | 4 |
| Other or uncertain contract, including 20 V / 2.25 A | Hold the mixer load off. Request AC or a compatible source | 0 |

In the [control preview](../../control-ui/index.html), open **System → Details**, select **45 W limited** and confirm the muted preview. The powered count changes with the patch. Clear requests before selecting a smaller allowance. The preview has no physical connection to the power controller.

Each enabled XLR phantom feed and each powered mono AUX headphone output uses one position, even while muted. They cannot occupy the same socket. Two microphones and two powered monitors fit limited mode. A fifth request fails intact. Ordinary line outputs need no powered slot. Separate permissions for phantom, jack isolation, listening level and discharge remain mandatory. Never drop a microphone to make a scene fit. Recall starts muted with powered requests cleared and disclosed. Re-arm only after checking the patch. A change in contract invalidates the old grant. No automatic downgrade, LINK on PD, USB export on PD, or battery backup.

AC takes priority. Each linked unit needs its own IEC supply. PC data works on AC without drawing mixer power from the PC. A qualified AC source may support one 5 V / 3 A offer with an **18 W** DC reserve after derating. Loss of AC drops native audio, export and rack permissions and requires detach before a new sink session. Never assume a connected phone can sustain BETTY.

## Load estimate

The [calculation](../../hardware/usb_budget.py) enumerates [91 legal count pairs](../../hardware/usb-budget.csv), including the 15 pairs within the limited envelope. Use `python -B hardware/usb_budget.py` to check the saved table. Use `--write` after reviewing assumptions. These are engineering estimates at the input. The high case plus 20% is a screening target. It cannot replace startup, thermal or sustained measurements.

| P48 | Powered AUX | Nominal W | High W | High + 20% W | Current with allowance |
| ---: | ---: | ---: | ---: | ---: | ---: |
| 0 | 0 | 22.42 | 33.50 | 40.20 | 2.68 A at 15 V |
| 0 | 4 | 24.05 | 35.29 | 42.35 | 2.82 A at 15 V |
| 2 | 2 | 24.62 | 35.78 | 42.94 | 2.86 A at 15 V |
| 4 | 0 | 25.19 | 36.28 | 43.53 | 2.90 A at 15 V |
| 8 | 4 | 29.61 | 40.85 | 49.01 | 2.45 A at 20 V |
| 0 | 12 | 27.33 | 38.88 | 46.65 | 2.33 A at 20 V |
| 12 | 0 | 30.75 | 41.83 | 50.19 | 2.51 A at 20 V |

The planning ceiling at the common bus is 54 W or 40.5 W assuming 90% delivery. The tightest limited case leaves only 1.47 W at the source. Recalculate at the minimum voltage at the receptacle and measured conversion efficiency. Never set the firmware budget from this table. Qualification must also fit the worst protection threshold and hot rail limits.

* Digital planning allocations in watts, nominal / high, are FPGA 2 / 4, clocks 2 / 3.14, converters 1.1 / 1.5, radio 0.4 / 1.5, STM32 0.6 / 1.3, other digital including memory 0.9 / 1.5. Include 1.5 for three PHYs, 0.396 for selectors, 0.023 per phantom control and 0.35 for cooling. Assume 88% point-of-load and 90% 5 V conversion. Check fan startup and RAM bursts separately.
* The earlier local FPGA route gave 1.201 W default and 1.559 W maximum process at 50 °C in vectorless Vivado estimates. Confidence was low, including a reset activity warning. Repeat with representative switching activity, all interfaces and the guarded profile.
* The [analog screen](../../hardware/main_power.py) counts twelve PGAs, 28 dual filters and the fixed headphone pair plus enabled AUX drivers. Model two 32 Ω earpieces per driver at 1 V RMS each and a class AB supply. Include additional analog load of 0.62 / 1.12 W. Qualify simultaneous peaks, line loading, distortion, silence, inserts and shorts.
* Budget the 48 V converter for 10 mA plus a 22 kΩ bleed per active input at 45.88 V and 1.24 mA common load. For each 15 W module interpolate from an assumed 1.08 W no-load input to rated load at 85% for analog or 91% for phantom. Refit these curves from measured loads. Keep the [P48 cutoff and connector holds](../../hardware/MAIN-POWER-REVIEW.md).

## Cable and autonomous startup

1. USB J1 presents VBUS on **J4.1 → W13 → J113.1** and GND on pin 2. W08 carries D−, D+, CC1, CC2, reference grounds, chassis and the proposed PCIe, reference and reset paths. W13 is a proposed captive pair of 20 AWG conductors with a bracket clamp, [436500215 header](https://www.molex.com/en-us/products/part-detail/436500215), [436450200 housing](https://www.molex.com/en-us/products/part-detail/436450200) and [430300007 contacts](https://www.molex.com/en-us/products/part-detail/430300007). Check insulation OD, stripped strand fit, crimp tooling, bend radius and latch access. The [cable schedule](../../mechanical/board-cables.csv) gives the revised centreline. Size the cut length from the terminated assembly. Design for a 5 A harness margin while capping the operating contract at 3 A. Test contact heating, drop, degraded ground and parallel return current through W08. Never use the shell as return.
2. [TPS25751D SafeMode](https://www.ti.com/lit/ds/symlink/tps25751.pdf#page=45) uses ADC1/2 strapped low. U5 boots from VBUS with the load isolated. Its LDO33 powers [U85](https://www.microchip.com/en-us/product/24lc512) on dedicated I2Cc at 0x50. WP is high. Program off board. The [patch requirements](../../hardware/u85-policy.json) are configuration inputs only. Generate with TI's supported configuration tool, archive exact device and tool versions plus image digest, read back, compare and test cold start without U2. No generic binary or guessed GPIO event is permitted.
3. Before enabling PPHV load, prove valid patch, fixed negotiated current and voltage, power ready, no mismatch or fault and no AC conflict. **GPIO0 alone cannot authorize startup.** [The controller manual, tables 5-4 and 5-6](https://www.ti.com/lit/ug/slvucr8b/slvucr8b.pdf#page=92) shows two different 45 W contracts with no capability mismatch. An attachment event gives no current guarantee. Require an independently powered decision before releasing D14. Check the selected fixed voltage and the actual operating current in the matching request. See [the bus and startup review](../../hardware/MAIN-POWER-REVIEW.md#i2c1-addresses-and-usb-startup). A missing, corrupt or outdated patch must leave the mixer disconnected. Provide a qualified bootstrap path for supervisory control before the 45 W operator prompt. Audio and powered outputs stay muted until confirmation.
4. PPHV → PD_SINK → [U91 TPS26630](https://www.ti.com/lit/ds/symlink/tps2663.pdf) → PD_PROTECTED → D14 → shared bus. R597 holds SHDN low. Proposed 100k/10k and 174k/10k dividers target about 13.2 V and 22.1 V. MODE floats for latch-off. C756 sets slew. R596 at 6.49 kΩ targets about 2.77 A nominal. **This is below the 2.90 A limited design allowance.** It may also clip full operation at low input voltage. Qualify min/max trip, ramp into bulk capacitance, tolerance, temperature and source response. Resolve with a more accurate limiter or measured load reduction before release. Do not increase current beyond contract. Test connector-side surge, ESD on VBUS, CC and data, reverse isolation, short, overload, AC insertion and removal and discharge. Additional hardware protection may be needed.
5. U2 must read coherent role, active PDO/RDO, readiness and fault status, [TI register reference](https://www.ti.com/lit/ug/slvucr8/slvucr8.pdf). Validate freshness and cable, AC detection, cooling and rails independently. Neither the radio nor a UI control grants power. [Firmware policy](../../firmware/stm32/Policy/power_policy.c) and the optional [FPGA guard](../../fpga/experiments/power/betty_pd_guard.v) are offline logic. No authorization is installed in hardware.

## Analog supply decision

**Keep U61 under review.** At twelve powered AUX plus PHONES, the partial coherent peak screen already reaches +1.689 A and −1.701 A magnitude against a 1.5 A per-rail module. Average wattage cannot settle this. Investigate at least 2.5 A per rail with transient and thermal margin. The [THM 30-2421WI](https://www.tracopower.com/model/thm-30-2421wi) is a 9–36 V, ±5 V, 3 A per rail comparison candidate. The [MAIN floorplan check](../../hardware/main_space.py) found no front or two-face site for the 50.8 × 25.4 mm body in either orientation. Review the mounting and pin mapping after reallocating space. Confirm cross-regulation, capacitance, ripple, magnetic coupling, transient response, cooling and the revised budget before selecting it. No substitution has been made. Keep the independent U81 high setting versus U87 low trip overlap (47.36 V versus 47.034 V) on hold.

Release requires a reviewed schematic, completed layout, independent safety review and authorized physical qualification under [V09-PD and V22](../validation/TEST-PLAN.md). No powered tests are part of this revision.

## Offline evidence

| Check | Result and scope |
| --- | --- |
| [Power calculation](../../hardware/usb_budget.py) and [planner regression](../validation/check-concept.py) | 91 count pairs matched the browser. 28,680 policy cases covered operating roles, confirmed limits and boundary loads. |
| [STM32 and FPGA tests](../../fpga/experiments/power/check.sh) | Both STM32 images built separately. C policy and FPGA tests exercised 4,096 masks. The guarded SPI simulation admitted the exact word, then revoked an unauthorized AUX and rejected a fifth position. |
| [FPGA evidence](../../fpga/reports/audit/live-c1.json) | The [combined build](HOST-TRANSPORT.md) includes the guard and PCIe. The earlier route figures cover the local mixer only. |
| [Hardware audit](../../hardware/audit.py) | All 129 numbered harness contacts and the W08 shield checked. MAIN has 62 sheets, zero ERC errors and three shield-label warnings. D14 and U86 are excluded. See the [remaining review items](../../hardware/REVIEW.md). |
| [Assembly clearances](../../mechanical/board-gaps.csv) | The W13 connector clears S2 by 3.45 mm. Its cable passes closer, with 1.457 mm to S2 and 1.166 mm to the USB board. Verify tolerances, clamp and mating by physical inspection. Board placement and routing remain incomplete. |
