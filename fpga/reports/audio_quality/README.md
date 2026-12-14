# Audio measurements

[Routing demonstration](../../docs/HEAR-THE-MIXER.md) · [Stereo WAV](BETTY-routing.wav) from the Verilog simulation.

Store spectral residuals, noise, clipping and filter stability per precision and stimulus. [S022](S022.json) covers digital response, precision and impulse tails. See the [study conditions](../../docs/PHASE-1-RESULTS.md).

[Design and verification](../../docs/FIXED-POINT-STRATEGY.md)

## Digital input strip

[Measurements](numeric.json) · [Regenerate](../../audit/README.md#six-mixers-and-the-audio-comparison) · [Download the comparison WAV](digital-ab.wav)

Each of the 405,441 stimulus samples passed the fixed-point oracle. The following independent measurements use the Verilator output of one mono strip. The reference uses double-precision sections with ideal coefficients. This tests one specific eight-bell chain with cuts. For the more demanding narrow-filter grid see [S027C](S027C-eq.json).

| Rate | Peak magnitude error 20 Hz to 20 kHz | Noise stimulus error, RMS in 24-bit codes | EQ tone THD+N | Two-tone third order | Attenuation at 6.5 kHz with de-esser |
| --- | ---: | ---: | ---: | ---: | ---: |
| 48 kHz | 0.006603 dB | 2.98 | −128.02 dBc | −151.80 dBc | 13.35 dB |
| 96 kHz | 0.012102 dB | 3.65 | −131.04 dBc | −153.20 dBc | 13.35 dB |
| 192 kHz | 0.041881 dB | 15.98 | −116.17 dBc | −151.74 dBc | 13.33 dB |

![Response, phase and group delay from a quarter-scale impulse](response.svg)

The tone occupies bin 83 of a coherent 4,096-sample FFT. Its frequency changes with sample rate. Distortion and noise include digital quantization and residual filter transients. RMS dBFS uses the full-scale **peak** as reference. The WAV contains short synthetic noise, voiced harmonics, sweep and combined-processing examples at 48 kHz. Left carries the stimulus and right carries the measured output, each with 24 significant bits stored in signed 32-bit PCM. Compare channels separately. These are digital test signals without converter, cable or acoustic noise.

## Timing revision replay

The [revised RTL run](numeric-T.json) repeated the same 78 profiles and 405,441 input samples as [the earlier run](numeric.json). The source digests changed for `strip_bank.v` and `linked_dynamics.v`. Input hashes, output hashes, reported numeric metrics, the rendered response plot and the listening file all matched. This comparison covers the exercised sample values. No analog measurement or unrestricted equivalence follows.
