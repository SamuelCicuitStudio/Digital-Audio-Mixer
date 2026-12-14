# Hear the routing engine

[Play or download the stereo WAV](../reports/audio_quality/BETTY-routing.wav) · [Mixer circuit](../rtl/top/betty_fabric.v) · [All FLEX combinations](PHASE-3-RESULTS.md)

Two synthetic instruments play the same four beats four times. Listen in stereo. The mixer changes its routing while both inputs keep playing.

| Time | Main L | Main R |
| --- | --- | --- |
| 0.0–0.8 s | Low notes | High notes |
| 0.8–1.6 s | High notes | Low notes |
| 1.6–2.4 s | Low notes at centre gain | Low notes at centre gain |
| 2.4–3.2 s | Both instruments | Both instruments |

The third scene mutes the higher instrument in Main. The last scene sums the two inputs into both outputs. Center gain is 23,170 / 32,768 per side. The scene switch blends the old and new routes over sixteen frames. No plug, converter or physical mixer was used to make this demo.

## What generated the sound

1. [Python](../scripts/listen.py) synthesizes the two input waveforms and compiles the route settings.
2. [The Verilog bench](../simulation/examples/tb_listen.v) writes those settings and the samples to the same scheduling, memory and arithmetic modules used by BETTY. Icarus Verilog records the Main L/R results. The offline run skips idle time between frames.
3. A separate matrix calculation checks all 153,600 stereo frames before export. Every value matched. Python rounds the recorded Verilog output to 16-bit stereo PCM at 48 kHz for playback. SHA-256 of the checked WAV is `9a2a4d8152340b281ec9e14bf7140043f0acaefb6700276baa532ef7214e4b89`.

## Reproduce from the repository root

Use [the FPGA Python dependencies](../requirements.txt), Icarus Verilog and vvp. The middle command runs in Bash.

```bash
python fpga/scripts/listen.py
bash fpga/scripts/listen.sh
python fpga/scripts/listen.py --export fpga/build/listen/verified.wav
```

This test exercises stereo routing, summing, mute and scene changes. [Channel processing](PHASE-2-RESULTS.md), [serial audio](PHASE-4-RESULTS.md), [BETTY-Link](PHASE-5-RESULTS.md) and [Ethernet](PHASE-6-RESULTS.md) have separate tests. Physical noise, analog quality, clock stability and real-world latency remain unmeasured.
