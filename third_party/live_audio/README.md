# BETTY live mixer reference shelf

**Start with an eight-input band using four monitor sends.** The engineer needs to hear one channel privately, change a musician’s mix without moving the house fader, tame a ringing stage monitor and recover a scene without a jump in level. Those are more useful comparison tests than counting effects.

The GitHub copy includes 217 unchanged files from ten projects, with their license files and original headers. These are selected references. None enters BETTY's synthesis inputs, board constraints, firmware, package dependencies or bitstream. We inspected source and documentation without building the upstream designs. No measurements from other boards count as BETTY results.

## What to compare first

| Musical task | Start in the published source | What to check on BETTY |
| --- | --- | --- |
| Put the vocal at different levels in four wedges | [XFBAPE mixer](sources/XFBAPE/FPGA/audiomixer_36ch.vhd) and [main fader](sources/XFBAPE/FPGA/mainfadersection.vhd) | Count independent source-to-destination gains. Verify pre-fader sends stay constant when the house fader moves. A high input count alone says little about monitor mixes. |
| Listen to one muted input in the engineer’s headphones | [FPGA mixer and solo mask](sources/fpga-audio-mixer/fpga/rtl/mixer_16x2_q14_pipelined_patched.v) and [button logic](sources/fpga-audio-mixer/fpga/rtl/mcp_buttons_toggle_plus_solo.v) | Keep private PFL/AFL separate from any mute mask applied to the house sum. Test with other musicians playing. |
| Change routing while audio is running | [OpenX32 sample store](sources/OpenX32/fpga/audiomatrix.vhd) and [routing RAM](sources/OpenX32/fpga/audiomatrix_routing_ram.vhd) | Check which frame owns each sample, how an edit takes effect and when old data disappears. Routing a selected stream differs from summing a mix. |
| Adjust EQ and recall a scene | [ZedEQ coefficient bank](sources/ZedEQ/rtl/control/eq_register_bank.v) and [biquad test](sources/ZedEQ/tb/tb_biquad_iir.v) | Keep BETTY’s eight bands. Change all coefficients atomically and listen for transients with an active signal. |
| Protect the summed outputs | [Tang Nano limiter](sources/tang_nano_9k_dsp/src/limiter_core.v) and [stereo compression](sources/XFBAPE/FPGA/compressor_stereo.vhd) | Evaluate stereo tracking and gain recovery. A 32-sample lookahead allocation would cost 333 µs at 96 kHz, already above BETTY's whole local monitoring target. |
| Ring out a monitor during soundcheck | [FAUST notch detector](sources/In-CarCommunication/lib/icc.lib) and [loop experiment](sources/In-CarCommunication/dsp/icc_loop_demo.dsp) | Test persistence and a fixed notch after detection. A rising musical note is a false-alarm test. Start with an engineer-confirmed cut on the selected output. |
| Add a little space to a vocal | [KFX delay](sources/KFX_Engine/src/fx/fx_delay.sv), [reverb](sources/KFX_Engine/src/fx/fx_reverb.sv) and [control fades](sources/KFX_Engine/src/control/fade_fsm.sv) | Budget a shared return. Mute, overload or disconnect the effects engine without interrupting direct sound. |
| Level a spoken announcement | [Binary-search gain](sources/agc/src/gain_binary_search.v) and [PYNQ control wrapper](sources/pynq_agc/ip/agc_digital/hdl/digital_agc_wrapper.vhd) | Compare gain bounds, silence behavior and control updates. Keep automatic gain off on stage by default. The PYNQ snapshot contains interface wrappers. |
| Clean up a remote caller’s feed | [SpeexDSP echo cancellation](sources/speexdsp/libspeexdsp/mdf.c) and [preprocessing](sources/speexdsp/libspeexdsp/preprocess.c) | Inspect partitioned adaptation, double talk and handling of changed acoustics. These are software references for a separate uplink experiment. |

## Provenance and reuse

[references.json](references.json) identifies exact commits, download sources, file-selection rules, sizes and SHA-256 fingerprints. Each digest covers a sorted list of paths and content digests. Keep the source notices, even when individual files have terms that differ from a repository root. The BETTY project license does not replace upstream terms. Evaluate any later integration separately.

| Upstream | Published notices |
| --- | --- |
| [XFBAPE](https://github.com/xn--nding-jua/XFBAPE) | [GPL v3](sources/XFBAPE/LICENSE). Only selected VHDL modules. |
| [OpenX32](https://github.com/OpenMixerProject/OpenX32) | [GPL v3](sources/OpenX32/LICENSE). FPGA routing excerpts only. |
| [FPGA audio mixer](https://github.com/brockbyte/fpga-audio-mixer) | [CERN-OHL-P-2.0](sources/fpga-audio-mixer/LICENSE) at the root. Observe individual MIT headers. |
| [KFX Engine](https://github.com/Karsten-Uy/KFX_Engine) | [MIT](sources/KFX_Engine/LICENSE). Vendor ADC IP excluded. |
| [Tang Nano 9K DSP](https://github.com/klumw/tang_nano_9k_dsp) | [Apache 2.0](sources/tang_nano_9k_dsp/LICENSE) |
| [ZedEQ](https://github.com/ayu-sshhh/ZedEQ) | [MIT](sources/ZedEQ/LICENSE) |
| [Digital AGC](https://github.com/bzisjo/agc) | [MIT](sources/agc/LICENSE.md) |
| [PYNQ AGC](https://github.com/strath-sdr/pynq_agc) | [BSD 3-Clause](sources/pynq_agc/LICENSE) |
| [In-Car Communication](https://github.com/Dhwaani/In-CarCommunication) | [MIT](sources/In-CarCommunication/LICENSE). FAUST and C++ examples. |
| [SpeexDSP](https://github.com/xiph/speexdsp) | [COPYING](sources/speexdsp/COPYING), [authors](sources/speexdsp/AUTHORS) and file-specific notices. |

## Local reading set

The complete local selection has 510 files. Four more projects lack a clear repository-wide reuse notice in the reviewed tree. Their source or illustrations remain local. See [GitHub's licensing guidance](https://docs.github.com/en/repositories/managing-your-repositorys-settings-and-features/customizing-your-repository/licensing-a-repository).

- [gwbres/audio-dsp](https://github.com/gwbres/audio-dsp) covers rate conversion and spectral processing. Its impulse-data license is specific to those assets.
- [Adaptive Noise Cancellation](https://github.com/richagnetto/Adaptive-Noise-Cancellation) uses a separate noise reference. [ANC_nlms](https://github.com/Harikeshavan/ANC_nlms) contains a fixed-step update and testbench. Neither supplies a complete stage feedback solution.
- [Automatic Feedback Suppression](https://github.com/cirilln/Automatic_Feedback_Suppression) publishes a description and detector screenshot at the pinned revision. No executable Pure Data patch was present. Use the FAUST example for algorithm study.

The reading folder includes [Khalil’s FPGA paper](https://www.iro.umontreal.ca/~mignotte/IFT3205/Documents/Applications/220.pdf), the [OpenCPI real AGC documentation](https://opencpi.gitlab.io/projects/assets/components/util_comps/agc_real.comp/agc_real-comp.html), the feedback screenshot and the [Niras and Kong citation](https://doi.org/10.1049/cp.2012.2525). Only the citation was available for the latter. OpenCPI counts valid clock cycles within one worker. Measure complete audio latency separately.

## Verify or extend a checkout

Run from the BETTY repository root with Python 3.11. The first command checks just the GitHub snapshot offline. The second optionally retrieves missing source and reading files sequentially. The last checks the complete local selection offline.

```powershell
python -B third_party/live_audio/collect.py --published
python -B third_party/live_audio/collect.py --fetch
python -B third_party/live_audio/collect.py
```

Use `--fetch --only XFBAPE` for one entry. Existing files must agree with the manifest. Extra files stay ignored. Downloads exclude large media, compiled products and most generated files. Selected sources alone may lack IP, submodules, test data and board-specific files. Use the original pinned project for replication on its intended hardware.
