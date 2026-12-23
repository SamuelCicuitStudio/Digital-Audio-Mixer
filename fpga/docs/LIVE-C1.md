# BETTY live mixer and FX3 implementation

[System book](../../hardware/system/BETTY-system-C3.pdf) | [Build](../projects/vivado/README.md) | [FX3 pin map](../contracts/fx3.csv) | [Live sound priorities](LIVE-SOUND.md)

## Current combined build

The capture bus carries twelve FLEX samples in bits 31–8 of successive words. The low bytes carry a little-endian sample counter (words 0–3), playback queue status (4), the 0xB3 marker (5) and MAIN L/R (6–8 and 9–11). FX3 strips these bytes before USB transfer. Stereo capture takes MAIN L/R. The [USB regression](../scripts/usb.sh) decodes the same simulated bus capture in C for both profiles.

[Run 02](../reports/audit/usb-only-02-reference.json) routed all 107,828 routable nets with zero route errors. The 22 December 2026 report shows +0.038 ns setup, +0.033 ns hold and +2.870 ns pulse-width slack. All twelve skew groups met their bounds. It used 52,116 LUTs, 57,181 registers, 183.5 block RAM tiles and 312 DSPs. The design rule check issued 455 warnings. Keep this result as a placement reference only. Its 50 MHz GPIF snapshot predates the capture metadata, front NETWORK, revised clock and reset changes.

Vivado flagged CDC-10 from the core grant decoder to the PCLK reset chain. The current [bridge](../rtl/audio_interfaces/fx3_pcm.v) feeds that chain from the core reset register. [Simulation](../tests/fx3_pcm_tb.v) checks asynchronous detach with both clocks stopped, revocation without PCLK, ordered restart and FIFO clearing. Check CDC-10 again after fresh synthesis. Review the remaining combinational assertion path to the first reset chain, the I/O exceptions and all new timing reports before qualification.

C3 separates the computer stream from the STM32 accessory stream. A COMPUTER request owns playback even during underrun. HOST can record the stereo mix independently. The FX3 interface carries 12 signed 24-bit samples per frame in 32-bit slots. Digital tests inject samples at the boundaries. Physical USB streaming, network PHY operation and routed timing are still open.

The first USB-only run routed all 106,444 routable nets without routing errors. Setup failed on the FIFO-to-GPIF path to FX_DQ[8] at −6.090 ns and in the mixer at −0.722 ns. Worst hold slack was +0.053 ns. The routed I/O report matched all 116 fixed assignments. The first run cannot qualify the revised RTL.

The revised design latches the complete frame on FX_PCLK before the first transfer, holds data through stalls and releases the FIFO slot on the last accepted halfword. Expect a refill cycle with READY low. FX3 must wait for READY on every transfer. The local permit register tracks the next counter value, including exact expiry and invalid writes. The engine data fanout target is now 32 after observing 8.240 ns of routing on one 92-load replica. Check both the register bus and external I/O in the new timing report.

The USB-only Vivado snapshot holds all PHYs in reset. Subsequent RTL connects front NETWORK to the MAC and STM32 mailbox. Reset remains the default. Rear LINK PHYs remain in reset. The [RGMII tests](../rtl/ethernet/README.md) cover packet handling and the live SPI loop. Physical timing, the STM32 recovery service and end-to-end DAW operation remain open.

The live timing audit covers six clocks including NETWORK receive and transmit. The 50.4 MHz FX_PCLK originates at FX3 and has a 19.800 ns timing constraint. The peer clock is for the STM32 SAI link. The audit checks fourteen Gray bus skew groups. Rebuild after clock changes. Older reports at 20 ns cannot qualify the current GPIF timing.

## Clock and frame contract

| Connection | Source | Constraint and behavior |
| --- | --- | --- |
| CORE_CLK | U40 | 125 MHz, 8 ns. No derived fabric audio clock. |
| ADC_BCLK, ADC_FS, ADC_SD0/1 | Converter clock domain | 12.288 or 24.576 MHz at 48 or 96 kHz. A one-bit pulse precedes the first MSB. Each lane carries eight 32-bit slots with 24 payload bits. |
| DAC_SD0/1 | U1 | Falling-edge transmit in the converter domain. Lane 0 carries FLEX 01–08. Lane 1 carries FLEX 09–12, Main L/R and cue L/R. |
| USB_BCLK, USB_FS, USB_PLAY0/1, USB_REC0/1 | U40 clock, U43 frame marker, U2 and U1 data | Accessory audio only. HOST uses the first stereo pair. PLAY1 is available for a continuity check. |

### Ethernet receive input delay

The five DP83867 receive signals enter through the bank 15 I/O resources and feed IDDRs clocked by RXC through BUFIO. The routed C3 implementation found five hold failures because the shortest data paths did not match the inserted regional clock delay. C1 now inserts 16 calibrated IDELAY taps on NET_RX_D0 through D3 and NET_RX_CTRL, grouped with one IDELAYCTRL. A 200 MHz reference comes from a dedicated MMCM at 125 MHz × 8 ÷ 5. RX capture stays disabled until the MMCM and IDELAYCTRL report ready. The provisional board input-delay constraints remain unchanged. Recheck hold and setup after routing and retain the pin-level PHY/FPGA measurements as the final timing authority.
| SUP_CS_N, SUP_SCK, SUP_MOSI, SUP_MISO | U2 SPI1 and U1 | Mode 0, MSB first, oversampled in the core domain. Do not clock SCK above 7.8125 MHz. The IOC target is 3.125 MHz. |
| RESET, HW_MUTE, AUDIO_PERMIT and supervisor flags | Independent hardware and supervisor | Synchronize status into the core. Reset, lost permission or loss of frame lock clears the converter bridge. Independent hardware must still inhibit the analog path. |

A 256-bit converter frame produces a toggle eight bit clocks after its boundary. A synchronizer and period check qualify the core tick. Configure the sample rate before starting. Reset to change rates. A malformed interval loses lock. A missing marker longer than 2,610 core clocks also disables playback. The asynchronous FIFOs use Gray pointer synchronizers. The build reuses the 7 ns crossing bounds and 4 ns pointer skew constraints. The serial I/O windows are design assumptions pending confirmation at the pins.

External RESET asserts the bridge resets asynchronously, including when both clocks stop. Release is synchronized separately in each clock domain. A local core register resets arithmetic and RAM controls. The core registers permission changes before flushing each bridge. An independent hardware inhibit remains necessary if the core clock itself fails. Transmit data crosses through an eight-frame FIFO. A two-stage Gray pointer synchronizer qualifies the FIFO head. A falling-edge register captures it after the read address settles and before the next rising-edge serializer load. Empty queues send zero.

At a tick the mixer starts processing the next frame, the output stage consumes the last complete mix, and the serializer queue receives the preceding complete result. Missing completion or a missed output deadline suppresses publication. The separate 471-clock output schedule fits inside one frame. It adds **one sample interval** to the original path, or 10.42 µs at 96 kHz. Processing the current mix and the previous output overlaps. Keep the [analog latency target](../../docs/architecture/LATENCY-BUDGET.md) open until the actual converter modes, framing, analog filters and clock phase are measured. The 192 kHz internal simulation is a stress case. The local C1 wrapper accepts only 48 and 96 kHz.

### HOST capture lane check

U1 sends the accessory stereo pair in slots 0 and 1 of USB_REC0 (D16). USB_REC1 (E16) stays low because the upper eight transmit slots contain zeros. Both pins remain assigned. COMPUTER capture follows the separate FX3 path.

Run [host_lane_review.tcl](../projects/vivado/host_lane_review.tcl) in a scratch directory with Vivado batch mode and `-tclargs <path-to-route.dcp>`. It checks the active output register location, setup and hold paths, and the ground driver on the reserved lane. The check opens the checkpoint read-only. A placement warning on E16 requires checking the driver before changing a packing constraint. Never waive timing on D16.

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
| 0F00 | Bit 0 run, bit 1 COMPUTER audio, bit 2 HOST audio. Set all higher bits to zero. | Bit 8 HOST request. Bits 7-0 are 96 kHz, host pin, FX3 enabled, matrix complete, muted, clock lock, COMPUTER request and run. |
| 0F01 | Read only, C1 wrapper. | Bit 22 reports the spare USB_PLAY1 lane sampled on falling USB_BCLK. Bit 21 samples SYNC_IN. Bits 20–14, 13–7 and 6–0 sample NET, LA and LB respectively. Each group carries INT_N, RX_CLK, RX_CTRL and RX_D3..0. These are independent sampled levels with no packet or clock interpretation. |
| 0F02 | Read only. | Bits 11–9 sample NET_MDIO, LB_MDIO and LA_MDIO. Bit 8 samples RAM_RWDS and bits 7–0 sample RAM_DQ7..0. Only NET_MDIO drives during management transactions. |
| 0F03 | Read only. | Limited power lease readback. |
| 0F04 | Front PHY Clause 22 command. Bit 31 selects write. Bits 30–27 tag the request, 26–25 must be zero, 24–21 address the RGZ PHY and 20–16 select the register. Bits 15–0 carry write data or zero on read. | Bits 31–28 are busy, ready, done and error. Bits 27–24 echo the tag. Bits 17 and 16 show enable and RESET_N. Bits 15–0 contain read data. |
| 0F05 | Write 0x4E455401 to request front PHY release. Any other write returns it to reset. | Same status as 0F04. |
| 0F06 | Renew a 200 ms audio grant with 0x50434D01 after establishing the peer and epoch. Other values revoke it. Mute or link loss clears the grant. Allow 100 µs for queued frames to drain before first use. | Same status as 0F07. |
| 0F07 | Append one management byte in bits 7–0. Set bit 8 on the last byte. Write 0x80000000 to consume one received byte. Reads never consume. | Bits 31–27 show qualified gigabit link, audio grant, TX writable, RX pending and RX last. Bits 7–0 hold the pending byte. |

Each wired mailbox holds one Ethernet body, including the Ethernet header and excluding preamble and FCS. Receive accepts 60–1,514 bytes. Live 48 and 96 kHz transmit accepts 60–640 bytes. The STM32 must segment larger replies before transmission. Pad short frames before sending. Check writable before starting and never interleave senders. On an uncertain SPI write, reset the link before restarting the frame. The mailbox has no transaction replay protection. A management frame does not authorize mixer changes. The STM32 must validate the protocol and permissions separately.
| 2000–26FF | Seven output pairs described below. | Selected side status. |

**Output bank.** For channel i in physical order use base 0x2000 + 128 × i. Channels 0–11 are FLEX, 12 and 13 are Main. Write offsets 0–49 sequentially in groups of b0, b1, b2, f1, f2 with positive feedback signs in the difference equation. Six bands followed by four confirmed cuts are a host convention. Use unity for unused sections. Offset 0x40 accepts value 1 only after a complete stable bank. A missed word or unstable feedback fails admission. The active bank fades down, switches at silence with clean state and ramps back. Offset 0x41 sets a nonnegative absolute ceiling up to 8,388,607. Offset 0x42 sets target gain up to 32,768. Gain moves up to 1,024 units per frame. Configure both sides while muted for coordinated stereo changes.

Status bits 31–16 give the current peak gain. Bits 15–10 give the number of coefficient words accepted. Bits 9 and 8 indicate a missed start and internal saturation. Bits 7–6, 5–4, 3–2 and 1–0 are two-bit masks for configured, pending, bank and failed respectively. The lower bit of each mask selects the even side. Wait for pending to clear before the next upload.

**Feedback aid.** The hardware times sixteen hysteretic cycles, compares consecutive windows and latches sustained growth. Estimate frequency as 16 × sample rate divided by the nonzero duration. Confirm the bus and listen before authorizing a narrow cut. The [host compiler](../reference_models/fixed_point/live.py) suggests −9 dB at Q 18. Re-upload the previous bank to undo. A low tone takes longer to classify. This meter does not separate simultaneous tones or distinguish music from feedback.

**Effects memory.** Two banks of 65,536 signed 24-bit words occupy 384 KiB of payload. Each half has a 32,768-word ring plus four 8,192-word comb rings. Each active frame uses five stereo reads and five stereo writes. The longest delay is about 341 ms at 96 kHz or 683 ms at 48 kHz. Delay input gain is 1/2 with 1/4 feedback. Room injection is 1/4 with 5/8 feedback after damping. Return levels move by one unit per frame. The dry Main pair is used if the wet result is unavailable at clock 78. Invalid history reads as zero. A one-second full-rate delay and the larger external-buffer studies remain future options.

## MAIN schematic handoff

1. Review the [285 SelectIO positions](../contracts/physical-pins.csv). The 95 base ports and 21 GPIF signals use LVCMOS18. Six pads are configuration only and 163 are spare. See the [controller partition](../../hardware/controller/README.md).
2. Sheet 31 keeps U33 OUT5/6 for Main. [U33 OUT7P/N on pads 27/26 and OUT8P/N on pads 25/24](../../hardware/studio/MAIN/handoff/terminals.csv) carry cue L and R to U244/U245. Verify that the programmed DAC maps lane 1 slots 6/7 to those pins at each rate. Check polarity and common mode.
3. [Sheets 32–33](../../hardware/docs/MAIN-POWER-REVIEW.md#house-and-private-listening) separate U242 and U243. U82 P15 and P16 request line and headphone output independently through U246. U43 supplies a common hardware veto. Verify DC isolation, current limiting, thermal protection and a silent start. The level control must affect PHONES alone. Recalling a cue must leave house mute intact.
4. Keep U6 reserved and off. Validate its supply, reset sequence, CK, DQ and RWDS timing before adding an external effect path. Review BCLK and frame fanout, reference jitter, USB drift, startup, clock loss, and any unconnected schedule or diagnostic pin. The build has no qualified PHY adapters.
5. Maintain the physical phantom and FLEX changeover holds. A digital power lease never verifies voltage, discharge, switch isolation, heat, contact type or safe headphone level. The board review must verify those independently on both AC and qualifying USB-PD budgets. No board programming or powered validation is covered here.

## Reproduce offline
### Optional PD guard

The integrated build defines `BETTY_PD_LIMITS` and includes [the guard](../experiments/power/betty_pd_guard.v). Every accepted engine write passes through one register stage with its address and value. The limited status is delayed to match. The supervisor now samples readback after five core cycles. Keep the 16-clock select-high interval. Reset cancels pending writes. The previous local timing figures exclude this logic.

At 0x0c00, 0xb8 or 0xb9 in bits 31 through 24 requests 15 V limited local or local with USB computer audio. Bits 23 through 12 reserve AUX and 11 through 0 reserve P48. Reject overlap, a fifth powered socket, unreserved AUX requests or a live switch of tier or mask. Revoke first. Read 0x0f03 for the exact limited word. The downstream core sees the corresponding local import lease. Neither form permits LINK or export. Old firmware cannot infer limited mode from low service bits. The [STM32](../../firmware/README.md) owns contract evidence and confirmation. The FPGA never drives the power switches.


## Offline checks

After preparing the vectors, run `bash fpga/scripts/usb.sh` to exercise the transport, host concurrency and integrated top in sequence.

Run the [FPGA package audit](../audit/c1.py) on the CORE export. Use its explicit --core-only scope while MAIN is being migrated. The full check must pass before integration. Run the [FX3 transport test](../tests/fx3_pcm_tb.v), [two-port test](../experiments/power/tb_dual_port.v), [lease test](../experiments/power/tb_power.v), [PD guard test](../experiments/power/tb_pd.v) and [live wrapper simulation](../simulation/live/tb_live_c1.v) before implementation. Compare the exact build inputs and all 116 I/O against the new run.
