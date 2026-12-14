// SPDX-License-Identifier: MIT
// Interleave two 48 kHz channels in 20 ms blocks. The output stays silent.
class BettyPCM extends AudioWorkletProcessor {
  constructor() {
    super();
    this.pos = 0;
    this.block = new DataView(new ArrayBuffer(3840));
    this.port.onmessage = (e) => {
      this.active = e.data;
      this.pos = 0;
    };
  }
  process(inputs) {
    const channels = inputs[0];
    if (!this.active || !channels.length) return true;
    for (let i = 0; i < channels[0].length; i++) {
      for (let c = 0; c < 2; c++) {
        const sample = (channels[c] || channels[0])[i];
        this.block.setInt16(
          this.pos,
          Math.min(32767, Math.max(-32768, Math.round(sample * 32768))),
          true,
        );
        this.pos += 2;
      }
      if (this.pos === this.block.byteLength) {
        const buffer = this.block.buffer;
        this.port.postMessage(buffer, [buffer]);
        this.block = new DataView(new ArrayBuffer(3840));
        this.pos = 0;
      }
    }
    return true;
  }
}
registerProcessor("betty-pcm", BettyPCM);
