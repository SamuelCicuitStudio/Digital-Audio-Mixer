# BETTY live mixer · C1 implementation and MAIN handoff

[Live sound priorities](LIVE-SOUND.md) · [Combined PCIe route](../reports/audit/host-c1.json) · [Earlier 95-pin route](../reports/audit/live-c1.json) · [Live source list](../projects/vivado/live.f) · [Supervisor code](../../firmware/stm32/Policy/live_spi.c) · [Schematic checklist](../../hardware/REVIEW.md)

![Signal flow from eight FLEX inputs and stereo USB to four independent monitors, the house and private cue](../reports/audit/live-c1.svg)

## Current combined build

The implementation target now includes the [physical PCIe endpoint, power guard and host selector](../../docs/architecture/HOST-TRANSPORT.md#what-compiles-today). The seven additional pins are in [pcie.xdc](../constraints/vivado/pcie.xdc). The 95-pin numbers below describe the previous measurement only. Never treat these timing or resource values as results for the combined build.

**PCIe playback update** · The [receiver](../rtl/audio_interfaces/pcie_audio.v) now rejects nonzero padding before a malformed PCM frame reaches the playback queue. The [simulation](../simulation/live/tb_pcie.v) rejected 192 single-bit padding faults over two rates and four additional bad transfers. A new session restored playback. A further 384 frames per rate exercised both queues through three address wraps each with independent capture stalls. The test checks every slot, the initial 16 muted capture frames, packet boundaries, timestamp continuity, backpressure at capacity and silence on underrun. The test accelerates frame requests and does not measure host latency. The Windows fixture and SPI grant sequence were unchanged. The route below includes this receiver revision.

**Combined route passed · 21 December 2026.** Vivado 2025.2 routed all 131,803 routable nets with zero routing errors on XC7A200T-2FBG484I. The mixer and PCIe user clock constraints remain at 8 ns. The reference clock constraint is 10 ns. All 102 routed package contacts matched the [MAIN netlist](../../hardware/studio/MAIN/netlist.xml), including the [six GTP balls](../contracts/gtp.csv) and A13 reset.

| Final check | Measured result |
| --- | --- |
| Setup | +0.021 ns worst, 0 failures across 234,504 endpoints |
| Hold | +0.033 ns worst, 0 failures across 234,334 endpoints |
| Pulse width | 0.000 ns worst, 0 failures across 81,517 checked endpoints |
| FIFO bus skew | All 12 passed, minimum slack 2.385 ns |
| Logic | 66,469 LUTs (49.68%) and 70,512 registers (26.35%) |
| Memory and arithmetic | 205 of 365 RAM tiles and 312 of 740 DSPs |
| Serial hardware | One of four GTP channels and one of one PCIe hard blocks |

An earlier build missed setup on eleven EQ endpoints. The revised EQ calculates the correction on history write and registers each complete coefficient write locally. A same-row read can take the previous clock’s write directly. [Cycle comparison](../simulation/live/tb_eq_compare.v) against the frozen implementation matched all 6,144 mono and 7,168 stereo section evaluations, including clipping and bank changes. The first attempt to reuse physical placement failed during detailed placement. Vivado then restored the new synthesis checkpoint, checked all 51 inputs and completed fresh placement and routing. Post-route optimization recovered 0.013 ns of negative slack. No clock constraint was relaxed.

**Physical release remains on hold.** The earlier five CDC-10 findings cleared. Two critical CDC-13 paths reach the generated PCIe clock selector. Review those paths, the two LUT-driven asynchronous resets, 18 multi-bit synchronizer and 1,592 enable-controlled crossing warnings. Timing coverage still flags 48 partially constrained inputs, PERST# without a board delay and two GTP clock pulse-width checks. Review the eight TIMING-18 converter and SAI input/output edge warnings against the actual clocking and board delays. Keep the 478 design-rule warnings and 116 methodology warnings visible. The [audit record](../reports/audit/host-c1.json) preserves the breakdown. No controller qualification, loaded bitstream or physical link is implied.

The live system simulation after the register change checked 60 frames. Matrix publication takes 433 clocks normally and 617 during the tested transition. That leaves 34 clocks in the 651-clock stress case. This simulation does not add a USB sample rate or prove routed timing.

### PCIe clock and reset review

The current route reports the same S1 input twice. Its two launch clocks are the 125 and 250 MHz versions of the selected PIPE clock. The destination is the 250 MHz input to the clock selector. The [checkpoint inspection](../projects/vivado/inspect_pcie.tcl) traced the lane rate request through two ASYNC_REG stages to the selector register. The routed BUFGCTRL takes both selects from that register, with S0 inverted inside the primitive, both enables high and both IGNORE inputs low. [AMD UG472, page 39](https://docs.amd.com/api/khub/documents/1kFbRqzm2fhwGy~cLQG2yA/content#page=39) describes that switching mode. Changing select near a clock edge can allow another pulse from the previous clock. Clock transitions, startup and reset sequencing still need verification. Leave both critical entries visible.

The routed PCIe user reset combines the active-low external reset and the registered hot-reset request in a two-input LUT. A separate three-input LUT drives the receive FIFO preset. The [audit record](../reports/audit/host-c1.json) lists both sets of inputs and destinations under `routed_pcie`. A stopped-clock simulation on BETTY's side checks the audio queues. It cannot demonstrate pulse width or reset recovery inside the endpoint. Keep both findings open for IP review.

The [audit](../audit/live_c1.py) compares multi-bit clock crossings by source, destination, clock direction and synchronizer depth. Twelve Gray pointer groups must correspond to the twelve 4 ns FIFO skew constraints. The remaining groups carry two independent sets of sticky flags, two event-toggle sets, the held PCIe session and a PCIe status report. Review the offer and acknowledge sequence for the held session separately from the per-bit event synchronizers.

## Local mixer measurement

**20 December 2026 · XC7A200T-2FBG484I** · The local C1 design met its modeled clock targets after routing and physical optimization in Vivado 2025.2. Review the [machine-readable evidence](../reports/audit/live-c1.json) before changing source, pin or clock assumptions.

| Measure | Result | Interpretation |
| --- | ---: | --- |
| Core frequency | 125 MHz | 8 ns constraint |
| Converter and SAI bit clocks | 24.576 MHz | 96 kHz, two lanes of eight 32-bit slots |
| Worst setup slack | +0.004 ns | Only 4 ps. Recheck after every implementation change. |
| Worst hold slack | +0.029 ns | Only 29 ps. Physical skew still needs verification. |
| DSP slices | 312 / 740 | 42.16% |
| Block RAM | 213.5 / 365 tiles | 58.49%, including 96 tiles for local history |
| LUTs | 49,166 | 36.75% of the 133,800 available in the route report |
| Registers | 52,692 | 19.69% of the available 267,600 |
| Application pads | 95 / 95 planned | 1.8 V, three clock inputs |

## Routing and clock review

Vivado routed **103,052 of 103,052 nets** with zero routing errors. The routed pin list matches the MAIN netlist, package balls, directions, banks and voltage standards. The worst core setup paths include the strip EQ residue and the matrix result. A 4 ps margin is small enough to lose on the next change. Rerun the complete implementation for any RTL, package, placement or constraint change.

The first synthesis missed setup by 0.506 ns between power qualification and the strip multiplier. Registering the sample at core clock 2 lets the strip accept it at 3. The first passing route then exposed asynchronous RAM controls and a reset driven by combinational permission logic. The revised design registers those controls, stages filter state reads and captures the transmit FIFO head in the serial clock domain. The final routing pass initially missed setup by 0.423 ns. Physical optimization recovered the deficit without relaxing a clock or external data window.

| Review | Result and remaining checks |
| --- | --- |
| Clock crossings | Zero critical findings. All eight Gray pointer skew tests passed, with at least 3.167 ns slack on the 4 ns limits. CDC-6 flags eight Gray buses and four independent event vectors. CDC-15 flags 1,248 FIFO payload bits, 672 transmitted and 576 received. Review the enable and pointer relationship again if any queue changes. |
| Design rules | Zero errors. Of 438 warnings, 435 concern DSP pipelining and three concern clock buffer connections. The build passed timing in this implementation. Check the clock distribution again when adding PHY logic. |
| Methodology | 130 warnings concern RAM timing and three concern placement of the USB diagnostic toggle synchronizers. Eight TIMING-18 warnings concern alternate edges of ADC_FS, ADC_SD0/1, USB_FS, DAC_SD0/1 and USB_REC0/1. Verify the single-edge protocol and the external clock relationships before layout. |
| Timing coverage | Zero unclocked registers or unconstrained internal endpoints. The 48 asynchronous status, SPI, reset and observation inputs have a maximum path bound only. Their external arrival phase is unknown. The constraints do not establish synchronous timing for the parked network or memory ports. |

### Regression coverage

The [test record](../reports/audit/live-c1.json) lists the 96 software tests, 34 baseline simulations and ten live simulations. The stage patch isolates one monitor send and preserves the cue with the house muted. The serial loopback compares 48 frames across all 16 slots, fills both queues and checks six permission losses with BCLK stopped while both data pins are high. The C1 wrapper test also stops **both** clocks during external reset. Separate tests cover grant expiry, independent headphone trims, room history, feedback detection, a confirmed 1 kHz cut and late STM32 data. No test measures audible distortion or enclosure fit.

## The soundcheck

Assign FLEX 01–08 to lead vocal, backing vocal, guitar, bass, stereo keys, kick and snare. Use FLEX 09–12 as mono monitors. The USB return supplies two more sources. Turn up the bass for the drummer on FLEX 12. Then mute both house rows. The other monitor sends keep their levels and the engineer can still listen to the bass in both ears.

The [example patch](../reference_models/fixed_point/live.py) uses 68 of 86 matrix terms. Each of six audible destinations uses ten gains. Eight inactive rows each need one zero term. The pre-fader source comes after input processing and before the individual matrix send gains. A channel trim, input gate or missing sample still affects that source. An independent house gain is a change to the two Main rows. Use the matrix scene crossfade for send changes. Host software must refuse an over-budget scene before recall.

### What runs where

| Path | Implemented in this profile | Boundary |
| --- | --- | --- |
| Twelve local strips | The existing strip DSP and 14-row sparse mixer run in parallel with the new output stage. | A FLEX socket in input mode cannot simultaneously drive a monitor. |
| Fourteen output channels | Seven arithmetic lanes, each with independent left and right filter state. Ten programmable sections, a ramped level and peak control on each bus. | Main L/R use the same attenuation for image stability. All twelve mono outputs are independent. |
| Engineer cue | One post-strip pre-fader listen (PFL), one post-output after-fader listen (AFL) duplicated to both ears, or stereo Main, with a separate gain. | Starts silent. Changing the source ramps through silence. AUX headphone trim and hardware switching are downstream of this tap. |
| Soundcheck | Two independent rising-tone meters select any two of the fourteen outputs. | A suggestion never changes a coefficient. A musical crescendo can trigger the same test. |
| Shared effects | Stereo feedback delay and four parallel damped combs per side. Feed from stereo Main or a mono sum with twelve send gains. The stereo return joins Main before EQ and peak control. | No effect return to a monitor or recirculation through the send. The compact room tail needs listening tests. |
| U6 | The [burst controller](../experiments/hyperram/betty_hyperram.v) has a separate word-interface test. | No live path waits for U6. CK stays low, CS_N high, RESET_N low and data pads released. DDR capture and latency training remain open. |
| LINK and NETWORK | The internal integration bench exercises the packet and mixer interfaces. | The C1 **local** implementation holds all three PHYs in reset. No claim of RGMII, multiunit sync, networking or wireless audio on this build. |

The output filters use signed Q3.29 coefficients and Q5.27 state. Pair processing preserves the discarded fraction through second-order error feedback. Output trim ranges from silence to unity. A fixed-point division sets a gain from the absolute peak and configured ceiling. Attack is immediate, recovery is eight Q15 units per sample. Stereo uses the larger peak and lower ceiling. Rounding toward zero after attenuation avoids an extra negative count. The digital ceiling cannot recover an already clipped sum or guarantee an analog or acoustic limit. Preserve headroom through matrix gains, returns and boosts. The input limiter, bus ceiling, headphone guard and analog protection have separate roles.

## Clock and frame contract

| Connection | Source | Constraint and behavior |
| --- | --- | --- |
| CORE_CLK | U40 | 125 MHz, 8 ns. No derived fabric audio clock. |
| ADC_BCLK, ADC_FS, ADC_SD0/1 | Converter clock domain | 12.288 or 24.576 MHz at 48 or 96 kHz. A one-bit pulse precedes the first MSB. Each lane carries eight 32-bit slots with 24 payload bits. |
| DAC_SD0/1 | U1 | Falling-edge transmit in the converter domain. Lane 0 carries FLEX 01–08. Lane 1 carries FLEX 09–12, Main L/R and cue L/R. |
| USB_BCLK, USB_FS, USB_PLAY0/1, USB_REC0/1 | U40 clock, U43 frame marker, U2 and U1 data | Separate serial clock domain with the same framing. Host stream permission gates the bridge. USB enumeration and long-term rate matching are external. |
| SUP_CS_N, SUP_SCK, SUP_MOSI, SUP_MISO | U2 SPI1 and U1 | Mode 0, MSB first, oversampled in the core domain. Do not clock SCK above 7.8125 MHz. The IOC target is 3.125 MHz. |
| RESET, HW_MUTE, AUDIO_PERMIT and supervisor flags | Independent hardware and supervisor | Synchronize status into the core. Reset, lost permission or loss of frame lock clears the converter bridge. Independent hardware must still inhibit the analog path. |

A 256-bit converter frame produces a toggle eight bit clocks after its boundary. A synchronizer and period check qualify the core tick. Configure the sample rate before starting. Reset to change rates. A malformed interval loses lock. A missing marker longer than 2,610 core clocks also disables playback. The asynchronous FIFOs use Gray pointer synchronizers. The build reuses the 7 ns crossing bounds and 4 ns pointer skew constraints. The serial I/O windows are design assumptions pending confirmation at the pins.

External RESET asserts the bridge resets asynchronously, including when both clocks stop. Release is synchronized separately in each clock domain. A local core register resets arithmetic and RAM controls. The core registers permission changes before flushing each bridge. An independent hardware inhibit remains necessary if the core clock itself fails. Transmit data crosses through an eight-frame FIFO. A two-stage Gray pointer synchronizer qualifies the FIFO head. A falling-edge register captures it after the read address settles and before the next rising-edge serializer load. Empty queues send zero.

At a tick the mixer starts processing the next frame, the output stage consumes the last complete mix, and the serializer queue receives the preceding complete result. Missing completion or a missed output deadline suppresses publication. The separate 471-clock output schedule fits inside one frame. It adds **one sample interval** to the original path, or 10.42 µs at 96 kHz. Processing the current mix and the previous output overlaps. Keep the [analog latency target](../../docs/architecture/LATENCY-BUDGET.md) open until the actual converter modes, framing, analog filters and clock phase are measured. The 192 kHz internal simulation is a stress case. The local C1 wrapper accepts only 48 and 96 kHz.

### Why USB playback samples a full cycle later

The proposed external clock drives U1 directly and U2 through U15. Both STM32 SAI A blocks are slaves. Returning playback then crosses U10. At 96 kHz, half a bit period is just 20.345 ns. Under the conditions in [ST DS14359, table 132](https://www.st.com/resource/en/datasheet/stm32h7s3l8.pdf#page=281) and [TI SN74AXC4T774, section 5.13](https://www.ti.com/lit/ds/symlink/sn74axc4t774.pdf#page=14), the clock, transmitter and return path can consume 7 + 14 + 6 = 27 ns before PCB skew. The [C1 constraints](../constraints/vivado/c1-live.xdc) use 7.5–28 ns, including an assumed 1 ns allowance each way. Capture on the next falling edge, then account for one extra bit in the unused low byte of each 32-bit word. FS and the transmit edge stay unchanged. No multicycle exception is needed.

For recording, allow U2 setup/hold of 1.5/1 ns, a worst U10 versus U15 difference of 6.5 ns and 1 ns board skew. The resulting output constraints are +9 and −8.5 ns. The generated SAI2 transmit pins use high speed. Check compensation, VOS, load, clock duty cycle and actual translator delays against the cited test conditions. Recompute these numbers for any new part or rail. Keep 192 kHz off the physical interface.

For 1.8 V secondary mode, allow [15 ns ADC launch delay](https://statics.cirrus.com/pubs/proDatasheet/CS5308P_Datasheet.pdf#page=13) and [10 ns DAC setup, 5 ns hold](https://statics.cirrus.com/pubs/proDatasheet/CS4308P_DS1317A3.pdf#page=13) plus the 1 ns scenario allowance. Confirm U41/U42 divider synchronization and the U43 output marker on **both** clock domains. The proposed −1 to +12 ns marker window is an input requirement. Verify a clean one-bit pulse under startup, reset and rate changes. Retiming or registering the marker may be necessary before layout.

## Supervisor packets

Use one continuous low select per eight bytes. Leave SCK low at each select edge, allow at least eight core clocks for select setup and hold, and leave at least sixteen core clocks high between packets. The supervisor sends the entire buffer in one transaction. Bytes are transmitted in the order shown.

| Byte | Request | Response during the following request |
| --- | --- | --- |
| 0 | 0x51 read or 0xA2 write | 0xC1 framed response, 0xE1 malformed request |
| 1–2 | Register address, high byte first | Echoed address |
| 3–6 | Unsigned 32-bit data, high byte first. Read requests send zeros. | Registered status. It may represent a page status rather than the word written. |
| 7 | CRC-8 over bytes 0–6, initial 0, polynomial 0x07, unreflected | Same CRC rule |

Ignore the first reply. Match both the address and CRC of each later reply. To inspect a status word twice send two identical read requests and use the second reply. A valid frame confirms transport only. Check page status for admission before relying on a configuration. The old one-byte package diagnostic is a different FPGA target.

The [STM32 application](../../firmware/stm32/BETTY/Appli/Src/main.c) has a normally inactive, read-only live probe. The supplied firmware does not start a real mixer, send a power grant, enable phantom or initiate writes. Keep all test vectors offline.

### Register extension

The [existing register map](INTEGRATION-INTERFACE.md) owns the strip, route, meter, direction and input guard pages. Hexadecimal addresses below are word addresses. The local image defines BETTY_LIVE, BETTY_POWER_PREVIEW and BETTY_AUX_PREVIEW together.

| Address | Write | Read |
| --- | --- | --- |
| 0000 | Before run, bits 11–0 select inputs and bit 18 selects 96 kHz. For 48 kHz clear bit 18. Local C1 rejects rack and unsupported rates. | Existing control page, inspect profile at 000D. |
| 0B00–0B0B, 0B10 | [AUX headphone mode, trim and renewable grant](../experiments/aux_phones/README.md). | Individual mode and lease state. |
| 0C00 | [Power policy word](../../firmware/stm32/Policy/power_policy.h), subject to the independent supervisor. A grant expires after 1,250,000 clocks, 10 ms. | Current valid grant or zero. |
| 0D00 | Bits 31–16 are gain 0–32768. Bits 5–4 select off, PFL, AFL or Main stereo, in order. Low nibble selects zero-based source. | Actual gain in upper half, late bit 7, complete bit 6, active selection in 5–0. |
| 0D01 | Delay in samples, 2–32,767. Time or source changes invalidate the prior tail. | History age in upper half, sticky miss bit 3, active bit 2, valid bit 1, busy bit 0. |
| 0D02 | Bit 16 selects stereo Main. Clear for input sends. Room level in 15–8 and delay level in 7–0, both divided by 256. | Same status as 0D01. |
| 0D10–0D1B | Twelve individual send gains, 0–32768. | No gain echo. Maintain the requested scene on the host. |
| 0E00–0E01 | Select bus 0–13. Other values disable. Rewrite to acknowledge and clear. | Bus in 31–28, growth count in 17–16 and latched duration of 16 periods in 15–0. |
| 0F00 | C1 wrapper only. Bit 0 run, bit 1 MCU stream ready. | Bits 7–0 are 96 kHz, host pin, USB enabled, matrix complete, muted, clock lock, stream request, run request. |
| 0F01 | Read only, C1 wrapper. | Bit 21 samples SYNC_IN. Bits 20–14, 13–7 and 6–0 sample NET, LA and LB respectively. Each group carries INT_N, RX_CLK, RX_CTRL and RX_D3..0. These are independent sampled levels with no packet or clock interpretation. |
| 0F02 | Read only, C1 wrapper. | Bits 11–9 sample NET_MDIO, LB_MDIO and LA_MDIO. Bit 8 samples RAM_RWDS and bits 7–0 sample RAM_DQ7..0. Pins stay high impedance. Floating inputs have no defined value. |
| 2000–26FF | Seven output pairs described below. | Selected side status. |

**Output bank.** For channel i in physical order use base 0x2000 + 128 × i. Channels 0–11 are FLEX, 12 and 13 are Main. Write offsets 0–49 sequentially in groups of b0, b1, b2, f1, f2 with positive feedback signs in the difference equation. Six bands followed by four confirmed cuts are a host convention. Use unity for unused sections. Offset 0x40 accepts value 1 only after a complete stable bank. A missed word or unstable feedback fails admission. The active bank fades down, switches at silence with clean state and ramps back. Offset 0x41 sets a nonnegative absolute ceiling up to 8,388,607. Offset 0x42 sets target gain up to 32,768. Gain moves up to 1,024 units per frame. Configure both sides while muted for coordinated stereo changes.

Status bits 31–16 give the current peak gain. Bits 15–10 give the number of coefficient words accepted. Bits 9 and 8 indicate a missed start and internal saturation. Bits 7–6, 5–4, 3–2 and 1–0 are two-bit masks for configured, pending, bank and failed respectively. The lower bit of each mask selects the even side. Wait for pending to clear before the next upload.

**Feedback aid.** The hardware times sixteen hysteretic cycles, compares consecutive windows and latches sustained growth. Estimate frequency as 16 × sample rate divided by the nonzero duration. Confirm the bus and listen before authorizing a narrow cut. The [host compiler](../reference_models/fixed_point/live.py) suggests −9 dB at Q 18. Re-upload the previous bank to undo. A low tone takes longer to classify. This meter does not separate simultaneous tones or distinguish music from feedback.

**Effects memory.** Two banks of 65,536 signed 24-bit words occupy 384 KiB of payload. Each half has a 32,768-word ring plus four 8,192-word comb rings. Each active frame uses five stereo reads and five stereo writes. The longest delay is about 341 ms at 96 kHz or 683 ms at 48 kHz. Delay input gain is 1/2 with 1/4 feedback. Room injection is 1/4 with 5/8 feedback after damping. Return levels move by one unit per frame. The dry Main pair is used if the wet result is unavailable at clock 78. Invalid history reads as zero. A one-second full-rate delay and the larger external-buffer studies remain future options.

## MAIN schematic handoff

1. Keep the 96 application signals, six configuration pads, 183 holds and 1.8 V I/O plan. The [six dedicated GTP balls](../contracts/gtp.csv) are additional. Review the [pin register](../contracts/physical-pins.csv), U10–U12 direction and separate SPI chip-select timing. Do not allocate another serial lane for cue.
2. Sheet 31 keeps U33 OUT5/6 for Main. [U33 OUT7P/N on pads 27/26 and OUT8P/N on pads 25/24](../../hardware/studio/MAIN/handoff/terminals.csv) carry cue L and R to U244/U245. Verify that the programmed DAC maps lane 1 slots 6/7 to those pins at each rate. Check polarity and common mode.
3. [Sheets 32–33](../../hardware/MAIN-POWER-REVIEW.md#house-and-private-listening) separate U242 and U243. U82 P15 and P16 request line and headphone output independently through U246. U43 supplies a common hardware veto. Verify DC isolation, current limiting, thermal protection and a silent start. The level control must affect PHONES alone. Recalling a cue must leave house mute intact.
4. Keep U6 reserved and off. Validate its supply, reset sequence, CK, DQ and RWDS timing before adding an external effect path. Review BCLK and frame fanout, reference jitter, USB drift, startup, clock loss, and any unconnected schedule or diagnostic pin. The build has no qualified PHY adapters.
5. Maintain the physical phantom and FLEX changeover holds. A digital power lease never verifies voltage, discharge, switch isolation, heat, contact type or safe headphone level. The board review must verify those independently on both AC and qualifying USB-PD budgets. No board programming or powered validation is covered here.

## Reproduce offline
### Optional PD guard

The integrated build defines `BETTY_PD_LIMITS` and includes [the guard](../experiments/power/betty_pd_guard.v). Every accepted engine write passes through one register stage with its address and value. The limited status is delayed to match. The supervisor now samples readback after five core cycles. Keep the 16-clock select-high interval. Reset cancels pending writes. The previous local timing figures exclude this logic.

At 0x0c00, 0xb8 or 0xb9 in bits 31 through 24 requests 15 V limited local or local with USB computer audio. Bits 23 through 12 reserve AUX and 11 through 0 reserve P48. Reject overlap, a fifth powered socket, unreserved AUX requests or a live switch of tier or mask. Revoke first. Read 0x0f03 for the exact limited word. The downstream core sees the corresponding local import lease. Neither form permits LINK or export. Old firmware cannot infer limited mode from low service bits. The [STM32](../../firmware/README.md) owns contract evidence and confirmation. The FPGA never drives the power switches.


Run the following jobs sequentially. Use Python 3, a C compiler, Icarus Verilog, Yosys, Vivado 2025.2 and the [STM32 build prerequisites](../../firmware/README.md). Treat each build as an offline check.

```powershell
New-Item -ItemType Directory -Force fpga/build/live
python -B fpga/scripts/prepare.py
Push-Location fpga
python -B -m unittest discover -s tests/regression -v *> build/live/unit2.log
Pop-Location
python -B firmware/stm32/pins/check_pins.py
cmake -P firmware/stm32/verify-arm.cmake *> fpga/build/live/arm.log
gcc -std=c11 -Wall -Wextra -Werror firmware/stm32/tests/live_spi.c firmware/stm32/Policy/live_spi.c -o fpga/build/live_spi.exe
& ./fpga/build/live_spi.exe *> fpga/build/live/spi.log
gcc -std=c11 -Wall -Wextra -Werror software/BETTY-Audio/tests/test_frames.c -o fpga/build/test_frames.exe
& ./fpga/build/test_frames.exe *> fpga/build/live/host_frames.log
& ./software/BETTY-Audio/test.cmd interop *> fpga/build/live/windows-audio.log
if ($LASTEXITCODE) { throw "Audio interoperability tests failed" }
& ./fpga/experiments/hyperram/check.ps1
```

```bash
bash fpga/scripts/verify_all.sh iverilog > fpga/build/live/base.log
bash fpga/scripts/live.sh
bash fpga/scripts/eq_compare.sh > fpga/build/live/eq_compare.log
bash fpga/experiments/power/check.sh > fpga/build/live/power.log
bash fpga/experiments/aux_phones/check.sh > fpga/build/live/phones.log
```

Use Vivado 2025.2 from an empty scratch directory. The [build script](../projects/vivado/c1_live.tcl) writes reports and checkpoints only. The HyperRAM check above prints a path to its own test logs. Supply that path as `$memory` when capturing evidence. Run each command only after the preceding job succeeds.

```powershell
$endpoint = (Resolve-Path fpga/projects/vivado/endpoint.tcl).Path
$ip = (New-Item -ItemType Directory -Force fpga/build/pc).FullName
Push-Location $ip
& D:/AMD/2025.2/Vivado/bin/vivado.bat -mode batch -nojournal -log ip.log -source $endpoint
Pop-Location
if ($LASTEXITCODE) { throw "Endpoint build failed" }
# Run bash fpga/scripts/pcie.sh under the configured simulation environment.
$probe = (Resolve-Path fpga/projects/vivado/inspect_pcie.tcl).Path
$source = (Resolve-Path fpga/projects/vivado/c1_live.tcl).Path
$run = (New-Item -ItemType Directory -Path "fpga/build/live/route-$([guid]::NewGuid())").FullName
Push-Location $run
& D:/AMD/2025.2/Vivado/bin/vivado.bat -mode batch -nojournal -log run.log -source $source
Pop-Location
if ($LASTEXITCODE) { throw "Check implementation reports before continuing" }
Push-Location $run
& D:/AMD/2025.2/Vivado/bin/vivado.bat -mode batch -nojournal -log probe.log -source $probe
Pop-Location
if ($LASTEXITCODE) { throw "PCIe inspection failed" }
python -B fpga/audit/c1.py --io "$run/live_io.rpt"
if ($LASTEXITCODE) { throw "C1 pin check failed" }
python -B fpga/audit/live_c1.py --capture $run --memory $memory
if ($LASTEXITCODE) { throw "Evidence capture failed" }
python -B fpga/audit/live_c1.py
```

To retry placement with identical RTL, IP and constraints, append `-tclargs $reference` to the Vivado implementation command that writes `run.log`. Use the absolute path of the same run’s pre-optimization `synth.dcp`. The retry starts placement from scratch and records the synthesis checkpoint hash. The incremental attempt using the previous route failed placement (Place 46-13). Always run full synthesis after a source or constraint change. For a staged MAIN design pass the same `--xml path/to/MAIN/netlist.xml` to all three audit commands.

For a fully routed run that fails the final setup or hold test, add `--record-hold` to the capture command. It records the failure and exits unsuccessfully. Review any unexpected clock, reset or pin findings before recording evidence. The final command checks source hashes and the C1 pad map without rebuilding. It does not recreate physical test evidence.
