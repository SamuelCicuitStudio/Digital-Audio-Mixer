# Live sound · what should fit in one BETTY?

**Keep the XC7A200T and U6 for the next MAIN review.** Start with a band, eight inputs and four mono monitor mixes at 48 or 96 kHz. Give the engineer a separate stereo headphone feed. Keep the live audio path running if the tablet, network, optional effects or external RAM disappear. Read the [live C1 implementation, results and MAIN changes](LIVE-C1.md) first. The earlier estimates below remain planning scenarios for a larger external-memory design.

[Live mixer references](../../third_party/live_audio/README.md) · [Calculated budgets](../reports/audit/advanced-audio.json) · [Listening results](../reports/audio_quality/conference.json) · [Current input features](FEATURES.md)

![Live mixer at 96 kHz with two selected buses under feedback analysis](../reports/audit/advanced-audio.svg)

## One show as the acceptance test

Patch lead vocal, backing vocal, guitar, bass, keys L/R, kick and snare to FLEX 01–08. Send four different mono mixes to FLEX 09–12. Keep house L/R on the two fixed XLRs. Add two USB playback channels. The drummer asks for more bass while the engineer listens to the backing vocal.

| Priority | What has to work | Acceptance test |
| --- | --- | --- |
| First | Preamp control, input metering, polarity, cuts, EQ, gate, compressor and bypass | Check gain from the stage, then move the house fader. Pre-fader monitor levels stay put. Start with automatic gain off. Distinguish analog overload from digital clipping. |
| First | Mix on faders, independent AUX level and mute, stereo Main and private cue | Select the drummer's mix, raise bass and compare every other destination sample for sample. Pre-fader listen (PFL) and after-fader listen (AFL) change only the engineer’s headphones. |
| First | Output EQ, manual notch filters and final peak protection | Test coherent sums, pan extremes, channel loss and unequal stereo peaks. Keep final headroom through master gain and rounding. The per-input ceiling alone cannot protect a bus sum. |
| First | Mute groups, smooth scene changes, protected recall and offline operation | Disconnect the tablet, change control owner and recall a scene. Preserve the running mix. Prevent unexpected phantom power, output direction changes or monitor volume jumps. |
| Next | Two assignable feedback analyzers and shared reverb and delay | Select two wedges or Main L/R at soundcheck. Show a suggested frequency and let the engineer confirm or undo the cut. Keep the dry signal independent of a late effects return. |
| Later | Speech automixing, denoising, echo removal and room cleanup | Evaluate speech or remote-call sends separately. Keep long analysis windows out of musicians’ ears. |

The [Allen & Heath CQ guide](https://www.allen-heath.com/content/uploads/2024/06/CQ_User_Guide_V1_2_0_iss2.pdf#page=44) illustrates output ring-out at soundcheck. The [Yamaha DM3 cue workflow](https://manual.yamaha.com/pa/mixers/dm3/rm/en-US/6296246283.html) is a useful check for private monitoring. These inform the workflow. The [live testbenches](../simulation/live/) exercise digital acceptance cases. Level, loading and venue performance require physical checks.

## Before freezing MAIN

1. **Stereo cue is the hardware decision.** PHONES currently follows Main. [MAIN terminals](../../hardware/studio/MAIN/handoff/terminals.csv) show U33 OUT5/6 feeding Main, OUT7P/N on pads 27/26 and OUT8P/N on 25/24 marked NC. [The live serializer input](../rtl/top/betty_system.v) carries private cue on DAC slots 14/15. Review those two channels with their own reconstruction, volume, mute and fault response. Verify the TDM slot map at each rate and separate U242/U243 enable behavior on sheets 31–33 before routing. No added FPGA audio pins are assumed. This remains a proposal.
2. **Keep the dry path independent.** Use a dedicated cue selector outside the 14 destination rows, initially one selected source or stereo bus. Preserve input validity, hard mute and output ramps. Do not use solo-in-place to audition a channel. The [existing Main experiment](../experiments/main_pair/README.md) shows why adding a serial stage to the end of the mixer is risky. Require aligned parallel processing and measure total latency against the [250 µs target at 96 kHz](../../docs/architecture/LATENCY-BUDGET.md). A full 16-sample buffer alone costs 167 µs at 96 kHz. Bypass it for direct monitors.
3. **Keep the current 8 MiB HyperRAM footprint and twelve signals.** Verify CK, RWDS, DQ, reset, power-up ownership, bank voltage and source-synchronous timing before layout release. Keep processing state and tap coefficients on chip. The [RAM contract](MEMORY-ARCHITECTURE.md#c1-external-memory-on-main) lists the actual nets. No second memory bus or separate speech processor is justified for this first live profile by these tests.

## Which mixes fit today?

The [route compiler](../reference_models/fixed_point/fabric.py) uses seven clocks per destination plus one per gain. Each inactive row consumes one zero term. The [integrated fabric](../rtl/mixer/system_mixer.v) admits 184 clocks, 14 rows and therefore 86 terms. This test gives every source a nonzero gain to every active destination. It is deliberately denser than panned stereo playback. It excludes extra effects sends and returns.

| Local inputs | Additional sources | Active destinations | Terms | Result |
| ---: | --- | --- | ---: | --- |
| 8 | None | Main L/R and 4 AUX | 56 | Fits |
| 8 | 2 USB | Main L/R and 4 AUX | 68 | Fits with 18 terms left |
| 8 | 4 linked | Main L/R and 4 AUX | 80 | Fits with 6 left |
| 8 | 12 linked | Main L/R and 4 AUX | 128 | Refused |
| 0 | 12 linked | Main L/R and 12 AUX | 168 | Refused |

All 13 local direction splits fit for this local-only mix. Twelve independently configurable outputs do not establish unlimited fan-in. Show the budget before scene recall and retain the previous scene on refusal. A 12-by-14 remote mix needs another 82 terms, or a different schedule. Consider a second sum engine or precomputed stems before committing to dense rack mixes. The code tests admission and nominal samples with the Python reference. It does not test physical LINK.

## FPGA resources

These estimates describe an earlier, larger architecture. Live C1 uses seven paired arithmetic lanes, a separate cue gain, two period-based meters and internal effects RAM. See [implementation evidence](LIVE-C1.md).

The [AE route](../reports/audit/vivado-AE-routed.json) uses 38,671 LUTs, 44,062 registers, 251 DSP slices and 131.5 RAM tiles. The [2.50 ns peer evaluation](../reports/audit/vivado-AE-peer.json) passed at 125 MHz with only 0.015 ns setup and 0.044 ns hold margin. The script verifies the checkpoint identity and 31 RTL hashes. The four changed audio, mixer and system files have matching [archived inputs](../audit/ae/) for the historical comparison. The C1 pin check alone cannot confirm this mixer. Capacity comes from [AMD DS180](https://docs.amd.com/api/khub/documents/2LByHkO~nSZXcei2D55fTg/content#page=3).

| Configuration | DSP slices out of 740 | RAM tiles out of 365 | Meaning |
| --- | ---: | ---: | --- |
| Routed AE mixer | 251 | 131.5 | Measured prototype |
| Live study, 2 analyzers | 291 | 215.5 | Modeled parallel work |
| Same plus PA and AUX allowances | 335 | 216 | 45.3% DSP, 59.2% RAM |
| Same allowances, 4 analyzers | 335 | 260 | 71.2% RAM, above the early review line |

- Reserve eight arithmetic lanes for the fourteen outputs plus a proposed cue pair. Each handles two outputs. Allow ten biquads at 16 clocks each plus 64 clocks of peak control per output. This gives 448 clocks per lane. Set aside an additional 400-clock effects lane. These are design allocations. The actual filters, limiter, routing and feedback coefficients need a measured schedule.
- Analyze copies of two selected buses at 48 kHz. At 96 kHz allow a 63-tap decimator on each copy, at 192 kHz 127 taps. The 48 kHz analyzer model needs 225 slots per detector plus two slots per tap and 32 control slots. At 96 kHz the pair uses 766 of 2,083 available slots per analysis sample. Use the native rate for the audible notch. Test antialiasing and stability when enabling or releasing filters.
- Each assumed 32-bit product lane uses four DSP slices, based on the [isolated dot engine](../reports/implementation/S029-dot.json). The DSP count covers arithmetic only. Reserve 16 RAM tiles for C1 interfaces, 16 for output lanes, four for buffering, four for shared effects and 22 per detector. The last line of each calculation adds the [earlier PA delta](../experiments/main_pair/README.md#combined-results-and-limits) of 32 DSPs and half a tile plus one multiplier for each of twelve AUX trims. This sensitivity check may double-count shared work. Control logic, clock crossings, power, final LUT use, memory port conflicts and placement remain unmeasured.
- Review at 70% device use. Reserve 20% of each short processing interval, leaving 2,083 / 1,041 / 520 clocks at 48 / 96 / 192 kHz. Passing these estimates does not qualify a sample rate. Treat 192 kHz as a stress test. Prioritize 48 and 96 kHz.

## External memory under load

The [experimental controller](../experiments/hyperram/betty_hyperram.v) now accepts aligned linear bursts with all write data buffered before selection. The [testbench](../experiments/hyperram/tb_burst.v) acts at the PHY word boundary. It checks address extremes, byte order, the last legal initial read strobe, a missing beat, invalid alignment, timeout, ID reads and abort. Each original latency mode also passed 52 transfers in Vivado Simulator 2025.2.

| Bytes per request | Write clocks | Read clocks | Longest CS low in clocks | Planning throughput at 100 MHz |
| ---: | ---: | ---: | ---: | ---: |
| 2 | 28 | 35 | 26 | 4.32 MB/s |
| 64 | 59 | 66 | 57 | 75.29 MB/s |
| 128 | 91 | 98 | 89 | 102.40 MB/s |

Charge 36 overhead clocks per request plus one clock per two bytes, then set 20% of the bus time aside. The 89-clock longest selection would last 1.78 µs at 50 MHz. Check the [Infineon timing table](https://www.infineon.com/assets/row/public/documents/10/49/infineon-s27kl0642-s27ks0642-3.0-v-1.8-v-64-mb-8-mb-hyperram-self-refresh-dram-datasheet-en.pdf) against the actual temperature grade. The [400 MB/s device peak](https://www.infineon.com/part/S27KS0642GABHI020) assumes a 200 MHz DDR interface. No board frequency has been verified.

Test twelve 100 ms alignment buffers, two one-second delay lines and eight 150 ms reverb lines with 32-bit samples. Each 16-sample interval charges two reads for an unaligned window and one aligned write per line, plus one already-started 128-byte transfer. All 66 requests become due together. The bound is 4,588 RAM clocks. Extra taps, long crossfades, a looper and simultaneous sample capture would require fresh estimates.

| Sample rate | U6 bytes | Payload read and write | Time left after the reserve at 100 MHz |
| --- | ---: | ---: | ---: |
| 48 kHz | 844,800 | 12.672 MB/s | 220.78 µs |
| 96 kHz | 1,689,600 | 25.344 MB/s | 87.44 µs |
| 192 kHz | 3,379,200 | 50.688 MB/s | 20.78 µs |

At 50 MHz the 192 kHz workload misses its budget. A simulated 200 µs blackout at 96 kHz and 100 MHz makes all 22 lines late. Require a timeout, a validity tag per line and a smooth wet fade. Verify that the dry path stays sample-identical while RAM is absent or late. The budget detects the miss. External DDR capture, refresh behavior, CDC FIFOs and real board timing remain open. The current local return instead uses bounded internal RAM.

## Feedback and speech results

The [listening probe](../experiments/advanced_audio/speech.py) uses two [LibriSpeech recordings](https://librosa.org/doc/latest/recordings.html), simulated rooms and floating-point arithmetic. It is a regression fixture for comparing designs. No venue or microphone was measured.

**Ring-out.** A 10 ms return loop with a narrow resonance and gain 1.35 triggered at 330 ms for 1 kHz and 260 ms for 3.2 kHz. An interpolated notch reduced the final half-second level by about 43.6 dB in both examples. The stable 0.85 loop did not trigger. A rising musical note triggered at 90 ms. A sustained note and ordinary narration did not. Improve the decision before enabling automatic live cuts. The internal test compares a closed loop with and without one notch. It does not measure extra gain before feedback on a stage.

**Conference alternative.** A mono loudspeaker reference feeds a block adaptive filter with twenty 256-sample partitions at 48 kHz, covering 106.7 ms. Two filters run together. One keeps learning while the current estimate stays active. A better estimate fades in over one block. The test includes two simultaneous voices from 6–9 s and a room change at 10 s.

| Test | Echo reduction at 11–14 s | Interpretation |
| --- | ---: | --- |
| Short simulated decay | 23.35 dB | Useful starting point |
| Long simulated decay | 8.57 dB | Tail and room model need more work |
| 100 ppm reference drift | 17.19 dB | Require synchronized playback reference |
| Changed path | 13.67 dB | Earlier single filter increased residual by 6.83 dB. The replacement recovered only 3.75 dB during the first second. |

Two such microphone paths with one shared uplink denoiser would use about 250.5 tiles. Four would use 306.5, before live effects. Storing the foreground filters externally for four mics reduces this to 270.5 but worst-case serial work takes 658,184 clocks against 533,332 available. The separate [budget model](../experiments/advanced_audio/budget.py) charges a shared FFT, parallel microphone engines, filter updates and a possible model swap every block. Memory sharing, fanout and numeric precision need RTL validation. The room and drift results make a conference feature premature.

**Noise and room processing.** Noise reduction improved signal-to-noise ratio from 10.87 to 14.38 dB with a quiet training interval. The existing algorithm reserves about 32 ms. The experimental room mask improved the direct-to-error ratio by only 0.56 dB. Keep both out of direct monitoring.

## Repeat the checks

Run these commands sequentially from the project root. The budget check is offline. The first voice run retrieves two pinned recordings from librosa and uses FFmpeg, NumPy and SciPy. Subsequent runs work from the cache without the fetch option. The listening page and audio stay in the ignored build folder.

```powershell
python -B fpga/experiments/advanced_audio/budget.py
python -B fpga/experiments/advanced_audio/speech.py --fetch --listen
& ./fpga/experiments/hyperram/check.ps1
```

Open `fpga/build/advanced-audio/listen.html` for level-matched A/B playback. The narration by Garth Comira and Anders Lankford comes from [LibriSpeech](https://www.openslr.org/12/) under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). The fixtures resample, mix and filter the recordings. Compare echo at 6–9 s, then the microphone move after 10 s. A zero error in the script means the reference measurements reproduced. It does not qualify the algorithms for a show.
