# Shared console packaging and gateway trial

Run [the packer](../../scripts/control-ui/tools/console_bundle.py) as shown in the [build plan](../../docs/architecture/BETTY-CONTROL.md#build-once-from-control-ui). Keep one editable runtime under `control-ui/`. The offline check compares each installed file with its decoded firmware bytes and digest. It rejects a stale manifest, changed resource blob, modified asset or extra file. Use a fresh output directory per build.

Run `python -B scripts/control-ui/tools/controller_budget.py` with the [browser test dependencies](../requirements-dev.txt) to measure the default and varied [saved sessions](../../docs/architecture/SESSIONS.md), asset sizes and serial clock budgets. Measurements use simulated mixers. The test gateway below stores snapshots on the computer running the trial.

## Gateway trial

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
    "playback": "pcm16-stereo-48000-v1",
    "destinations": ["main", "left", "right", "lab-a.09"]
  }],
  "group": {"master": "lab-a", "members": ["lab-a"], "scenes": true}
}
```

Identity, model, name and firmware are required. Missing capability fields appear as unknown or unavailable. For playback a receiver must declare NETWORK, 48 kHz, the exact stream format and a list of destinations. Main uses `main`, `left` or `right`. A FLEX output uses the stable member ID and a two-digit physical socket number. For example, `lab-b.09` means FLEX 09 on lab-b. An open chain filters out FLEX positions configured as inputs. The side tests zero the other channel. An AUX test sends (L + R) / 2 in both transport words for one mono destination.

The optional group names the settings master and an ordered list of one to six distinct 12-FLEX members in the roster. **Open chain** checks the shared sample rates and starts the session muted. Sample rate, EQ band count, phantom availability, USB and network availability are profile dependent. A real controller must independently enforce the active patch and every command.

## Phone and tablet bridge

The Android tablet and phone, iPad, iPhone, Windows and macOS clients bundle the interface, fonts, artwork and protocol adapter. They open without a browser or asset server. The [Flutter shell design](../../docs/architecture/BETTY-CONTROL.md) can inject `window.BettyApp` into the trusted local console before loading [index.html](../index.html). The UI opens Boards and requests discovery at startup. The app owns local network permission, device discovery, controller selection, authentication and connection loss. The planned device bridge implements `request(method, body)` and returns a promise. Save accepts and load returns a Uint8Array containing a [v1 session record](../../protocol/README.md#binary-session-record). Other methods return decoded metadata. The UI waits up to five seconds per request.

| Method | Body | Equivalent gateway request |
| --- | --- | --- |
| `find` | None | App discovery only. Return `{version:1,mixers:[{id,name,path}]}`. Collapse paths by unit ID. A candidate cannot control the mixer. |
| `connect` | `{id}` | App verifies the selected identity and opens an authorized session. Return a version 1 roster containing that ID. |
| `discover` | None | `GET /api/betty/boards` |
| `list` | `{group}` | `GET /api/betty/scenes` |
| `save` | Binary v1 record | `POST /api/betty/scenes` |
| `load` | `{group, id}` | `GET /api/betty/scenes/{id}` |

Optional `openStream(boardId, outputId)` returns a WebSocket-compatible object with `send`, `close`, `readyState`, `bufferedAmount` and message, error and close event handlers. It must deliver the handshake asynchronously and accept the binary blocks described below. Streaming still requires an AudioWorklet-capable WebView. A discovery-only shell can omit this method. The tests inject an app provider in Chromium. No native application or device discovery daemon ships with this trial.

## Master scenes

Use `application/vnd.betty.scene.v1` for POST Content-Type and GET Accept. The simulator validates the record and stores the accepted bytes unchanged in SQLite. Metadata replies use `application/vnd.betty.metadata.v1` with a version byte and compressed fields. There is no text fallback. [The size checks](../../scripts/control-ui/tools/controller_budget.py) require agreement between separate JavaScript and Python decoders.

Only a group advertising `scenes: true` can store scenes. Each explicit save creates a new ID. List returns `{group, scenes}`, newest first, with `id`, `scene` (name), `notes`, `count` (units), `inputs`, `rate` (kHz) and `savedAt` (Unix milliseconds) per row. Save returns the new row. Load returns the stored version, group and complete [scene](../js/scenes.js). Require the same master and ordered member IDs. Recheck the current capabilities before accepting a recall. Solos and phantom are cleared. Playback is independent and must stop. Recall always starts muted.

The simulator binds to loopback only. It uses SQLite at `~~/.betty-v1.sqlite3` by default. Select a test file with `--storage PATH`. [Playback tests](../../scripts/control-ui/tests/playback.py) use a temporary database, an independent client and a restarted server. The simulator only exercises the controller interface. Firmware needs durable writes, limits, ownership, failover behavior and a synchronized, verified activation protocol before recalling scenes on real hardware.

## Stream

1. After user confirmation the browser connects on the same origin at `/api/betty/stream/{id}?output={outputId}`. The receiver must reject an unknown or unavailable output. Use a secure browser context for AudioWorklet. The simulator uses loopback HTTP. A deployed receiver would need HTTPS, WSS, authenticated access and explicit control ownership.
2. Wait up to four seconds for `READY pcm16-stereo-48000-v1 {outputId}`. The receiver must echo the exact selection. The browser decodes the selected file and requests a 48 kHz audio context. A [worklet](../js/pcm-worklet.js) interleaves left and right signed little-endian PCM16. Send one binary message of 960 stereo frames every 20 ms of playback. That is 3,840 bytes per block or 1.536 Mbit/s before protocol overhead. The player neither uploads the original file nor includes the microphone.
3. The receiver sends `ACK N` after consuming block N, starting at one. These cumulative counts indicate receipt only. The client stops on transport loss, a send backlog over ten blocks or fifty unacknowledged blocks. Pause and stop close the socket. Resuming requires another confirmation. Whole blocks only, so a partial final block can be lost.
4. The [loopback simulator](../../scripts/control-ui/tools/receiver.py) serves two synthetic profiles and accepts one connection for `lab-a`. Its `GET /test/stats` exposes the test output, activity, block count and aggregate left/right peaks from the current or most recent session. Only the simulator has this diagnostics endpoint. The browser tests use generated stereo tones and compare stereo peaks, silence on the unused side, mono fold-down, Main mute, a 1 kHz spectral peak, receiver loss and roster rejection. They do not verify a DAC.

For a controller implementation, isolate the browser session from the sample clock. Bound jitter and playout queues, handle underrun, drift, duplication and clock changes, enforce one receiver per stream, qualify fade and silence behavior on disconnect, and reserve a stereo return before admitting the player. Decide whether the gateway resamples or rejects a session when the actual mixer runs at 96 or 192 kHz. Test with real mobile browsers and a physical audio path. Never inject the file automatically into an existing PC or PA route.
