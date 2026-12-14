# Betty gateway trial

This is a browser-to-controller experiment. It leaves [computer audio](../../fpga/docs/FPGA-INTERFACES.md#computer-audio-contract), local USB ownership, LINK framing and the choice of controller hardware unchanged. No FPGA parses WebSockets. Opening a local HTML file, viewing a profile or recalling a scene cannot start transmission.

## Roster

[Scan boards](../js/boards.js) fetches `GET /api/betty/boards` from the origin serving the console. The controller is responsible for discovery of its own devices. The browser never probes a subnet. The response must use version 1 and at most 64 unique IDs. IDs are stable gateway tokens of one to 64 ASCII letters, digits, underscores or hyphens. They are independent of the positions shown on the mock mixer.

```json
{
  "version": 1,
  "boards": [{
    "id": "lab-a", "name": "Stage left", "model": "BTY-12",
    "firmware": "Test A", "simulated": true,
    "flex": 12, "eqBands": 8, "phantom": true,
    "network": true, "usb": true, "rates": [48, 96, 192],
    "playback": "pcm16-stereo-48000-v1"
  }]
}
```

Identity, model, name and firmware are required. Missing capability fields appear as unknown or unavailable. A board must advertise NETWORK, 48 kHz and the exact player contract to appear as a target. Two versions of a model can have different features. The operator can inspect them independently. This trial gates the stream action only. Live controls still need a per-unit capability binding and a controller that rejects unsupported commands. Do not infer phantom availability from a model name or restore it from a profile.

## Stream

1. After user confirmation the browser connects on the same origin at `/api/betty/stream/{id}`. Use a secure browser context for AudioWorklet. The simulator uses loopback HTTP. A deployed receiver would need HTTPS, WSS, authenticated access and explicit control ownership.
2. Wait up to four seconds for `READY pcm16-stereo-48000-v1`. The browser decodes the selected file and requests a 48 kHz audio context. A [worklet](../js/pcm-worklet.js) interleaves left and right signed little-endian PCM16. Send one binary message of 960 stereo frames every 20 ms of playback. That is 3,840 bytes per block or 1.536 Mbit/s before protocol overhead. The player neither uploads the original file nor includes the microphone.
3. The receiver sends `ACK N` after consuming block N, starting at one. These cumulative counts indicate receipt only. The client stops on transport loss, a send backlog over ten blocks or fifty unacknowledged blocks. Pause and stop close the socket. Resuming requires another confirmation. Whole blocks only, so a partial final block can be lost.
4. The [loopback simulator](receiver.py) serves two synthetic profiles and accepts one connection for `lab-a`. Its `GET /test/stats` exposes activity, block count and aggregate left/right peaks from the current or most recent session. Only the simulator has this diagnostics endpoint. The browser tests use generated stereo tones and compare peak values, Main mute, a 1 kHz spectral peak, receiver loss and roster rejection. They do not verify a DAC.

For a controller implementation, isolate the browser session from the sample clock. Bound jitter and playout queues, handle underrun, drift, duplication and clock changes, enforce one receiver per stream, qualify fade and silence behavior on disconnect, and reserve a stereo return before admitting the player. Decide whether the gateway resamples or rejects a session when the actual mixer runs at 96 or 192 kHz. Test with real mobile browsers and a physical audio path. Never inject the file automatically into an existing PC or PA route.
