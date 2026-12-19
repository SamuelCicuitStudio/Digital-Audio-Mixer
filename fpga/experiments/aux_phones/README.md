# FLEX mono listening study

The local [console](../../../control-ui/README.md#preview-a-headphone-mix) and this simulation both use twelve independent output trims. One existing mono word feeds each FLEX. The proposed analog stage must deliver that signal to both ears in the same polarity. Main L/R still uses slots 12 and 13. Capture is unchanged. No headphone hardware or new FPGA pin is enabled by this test.

## Simulation contract

Build with BETTY_AUX_PREVIEW and include [aux_listen.v](aux_listen.v). The normal build has the original line path and no page 0B. This study uses the synchronous internal control port, with one clock per write. Hold a read address for two rising edges. It has no gateway connection.

| Address | Write | Read |
| --- | --- | --- |
| 0B00–0B0B | One per FLEX. Bits 16–0 are unsigned gain, 65536 for unity. Bit 17 selects phones. Bit 18 mutes. Upper bits must be zero. | Current gain in 16–0, phones in 17, mute in 18, fresh permission in 19 and pending in 20. |
| 0B10 | Simulated supervisor mask in 11–0. Set a bit only after independently proving a compatible output path. Upper bits must be zero. | Remaining frame count in 19–12 and valid mask in 11–0. |

The console rounds 65536 × 10^(dB/20) after limiting the trim to the selected ceiling. At −80 dB it uses zero. −18 dB gives 8250. The separate AUX master sets the mix level upstream. Changing mode forces mute. A second write under fresh permission can unmute. Requests take effect at frame boundaries. The gain moves by at most 1024 units per frame. Mute and faults cut the signal directly. The peak stop is ±4194304 PCM counts and cannot establish headphone safety.

A permission lasts 128 frame ticks, with a separate 4095-clock timeout for absent ticks. Expiry, input hold, a direction change or global mute blocks an active headphone path until explicitly rearmed. The normal power-up path is line mode. Hardware must independently prevent a physical output until the correct analog path, voltage, load and reset conditions are proven.

## Reproduce

From the FPGA directory with the existing system vectors, run `bash experiments/aux_phones/check.sh`. The test exercises all twelve gains, opposite signs, the peak stop, mute, role changes, stale commands and permission expiry. It also runs the system bench with and without the preview, plus the FLEX and guard benches. Results are behavioral simulations. The earlier Vivado timing reports do not cover the extra logic.
