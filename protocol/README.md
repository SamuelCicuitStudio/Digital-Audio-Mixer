# BETTY Control protocol v1

**21 December 2026** · [Browser and app](../docs/architecture/BETTY-CONTROL.md) · [Firmware](../firmware/README.md) · [Session storage](../docs/architecture/SESSIONS.md)

A phone on the BETTY hotspot, a tablet on venue Wi-Fi and a computer using NETWORK send **the same application bytes**. Only the connection changes. Firmware obtains the actual ingress from the trusted connection. A cable, an advertised path, an audio endpoint or a saved file cannot grant access.

## What works today

| Layer | Status |
| --- | --- |
| Commands | The [shared console](../control-ui/js/control-wire.js) encodes commands and checks replies. Both firmware builds compile the same [C codec](control_wire.c). Host tests exercise the STM32 wired-only policy. |
| Session records | Local browser storage, the shared Flutter console and the loopback gateway use the [same codec](../control-ui/js/compact.js). The test database stores each accepted record unchanged. |
| Device services | Pairing, authenticated device endpoints, hardware writes, live control and the U88 journal are pending. The radio advertises local SW1 delivery and completion. See the [SDIO mailbox](radio_status.h). Passing a codec test grants no control of hardware. |

The [machine-readable contract](control-v1.json) fixes paths, roles and limits. The [Protobuf schema](control_v1.proto) fixes command and result fields. Change the contract before either endpoint. Incompatible changes require a newly negotiated version. The client rejects unsupported versions.

## Connection lifecycle

1. Installed clients call `find` for `{version:1,mixers:[{id,name,path}]}` and `connect({id})` for a verified roster. Merge by stable ID, expire individual routes independently and require explicit selection. A browser uses only the serving origin.
2. Authenticate and bind the selected mixer, boot ID, user role and observed ingress to one connection. Establish a fresh snapshot and its revision before accepting edits. ESP32 forwards authenticated requests with observed AP or station ingress. STM32 owns permissions, state and interlocks.
3. On disconnect, reboot, role loss, path change or timeout discard pending requests and refresh the snapshot. Keep the mix running. Never silently retry an edit. A timed-out request may already have taken effect.

## Short control messages

Use a persistent authenticated WebSocket on `/api/betty/commands` with subprotocol `betty.control.v1`. Carry one binary Protobuf message per direction per edit. Do not send JSON, base64, compressed blocks or another length prefix on this channel. Do not transmit device names, credentials, transport choices or roles on each edit. Only Wi-Fi and NETWORK carry this service. COMPUTER accepts transport setup and stream health only. Neither USB-C port can authenticate a mixer session. On AC loss revoke HOST power and LINK. Require a new qualified supply and fresh grants before resuming COMPUTER audio.

| Message | Fields in ascending order | Payload bytes |
| --- | --- | ---: |
| Command | 1 request ID, 2 expected revision, one of 3 mute slot, 4 unmute slot, 5 wired-only true | 6–14 |
| Result | 1 matching ID, 2 authoritative revision, 3 status | 6–14 |

Use minimal unsigned varints, including explicit required zeros. Reject duplicates, unknown fields, non-minimal integers, several operations, missing fields or trailing data. This strict profile allows bytewise comparison of repeated requests. Request IDs start at 1 and increase on one connection. Revisions start at zero. Both fit uint32. Reconnect before ID reuse and establish a new boot epoch and snapshot before revision rollover.

**Example** · Mute FLEX 3 with request 1 at revision 14. The first line is the command. The second line confirms application at revision 15.

```text
08 01 10 0e 18 03
08 01 10 0f 18 00
```

Application bytes exclude the WebSocket header and mask, encryption and link overhead. A six-byte payload gives no latency guarantee. Use a separate future contract for continuous fader moves, meters and automation. The one-outstanding-edit rule applies to these discrete operations.

| Operation | Who may request it | Checks at the STM32 |
| --- | --- | --- |
| `mix.mute` | Engineer or administrator | One-based local slot 1–12. Validate the actual FLEX path and interlocks before unmuting. |
| `network.wiredOnly` | Paired administrator | Require current, working local Ethernet and available recovery. Reject AP, station, rack, power-only and host connections. |

Serialize changes. Deduplicate the latest ID within its connected session before checking revision. Return the recorded result for an exact duplicate. Reject a changed payload with the same ID or any older ID. Confirm a committed operation exactly once and increment the revision once. Status 0 means applied. Status 1–8 follow the schema in order. An error, out-of-sequence reply or lost confirmation ends the write session. Queue acceptance alone never means applied.

## Discovery and bulk transfer

Keep management requests same-origin, uncached and free of redirects. The timeout is 5,000 ms. Discovery, list and save confirmation use binary metadata with type `application/vnd.betty.metadata.v1`. The version byte 1 precedes one zlib stream containing the compact UTF-8 metadata object. Bound both sizes to 512 KiB. No plain JSON gateway or file format is accepted. IDs consist of 1–64 ASCII letters, digits, underscore or hyphen. Scene IDs use lowercase letters, digits and hyphen only. Encode a validated ID as one URL segment.

| Method | Path | Body or reply |
| --- | --- | --- |
| discover | GET `/api/betty/boards` | Version 1, up to 64 unique boards, optional group |
| snapshot | GET `/api/betty/state/{id}` | Version, target, bootId, revision, capabilities and state. Planned. |
| list | GET `/api/betty/scenes` | Group and metadata only, newest first |
| save | POST `/api/betty/scenes` | One binary record. Return the new metadata row after durable creation. Refresh after timeout. |
| load | GET `/api/betty/scenes/{id}` | Request a binary record with Accept. Validate it before preview. |

The [installed adapter](../control-ui/tools/README.md) receives the same bytes as a Uint8Array for save and returns them for load. A group contains the master ID, ordered members and scenes capability. Require one to six distinct 12-FLEX members including the master. Check the order on save, load and recall. Store rates in kHz and timestamps in Unix milliseconds. Keep recall separate and start muted. Import and load cannot apply power or routing changes.

## Binary session record

Media type `application/vnd.betty.scene.v1`. The first byte is 1. The remaining bytes are exactly one zlib stream. Limit both the record and its inflated body to 524,288 bytes. Reject truncated data and excess bytes. A decompressed body contains one single-line UTF-8 JSON object `{version:1,group?,scene}`, LF and the packed rows in source order. Group is present for a bound session. No executable content, permissions, credentials, live meters or audio travel in a scene.

For each of 12–72 channels, the `sends` field determines how to read the row.

| Marker | Representation |
| --- | --- |
| 0 | Entirely default. Consume zero row bytes. |
| null | Consume 18 bytes per mixer in the group. |
| Array | Literal row. Preserve extended fields such as previous gain or a value between 0.1 dB steps. |

Bits 0–9 hold gain in tenths of a dB plus 800, from 0 to 900. Bit 10 is pre-fader. Bit 11 is raw. XOR each word with the default 0x400 on the same unit and 0xC00 across units. Pack adjacent words A and B as the low three bytes of `A | (B << 12)`, least significant byte first. The maximum raw row is 108 bytes. Verify every value before publishing the row. Decode into staging memory outside the real-time audio path.

IndexedDB stores binary records directly. Each save adds a record without rewriting existing sessions. Portable [.betty files](../docs/architecture/SESSIONS.md) use the same binary format after filtering out nonportable settings. The local WebView text bridge alone requires temporary base64. Files, database records and network payloads stay binary. U88 needs its own length, revision, commit marker and verified recovery before enabling hardware persistence.

## Verification and dependencies

Run these commands at the repository root with Node.js 22 or newer, GCC and the browser [test dependencies](../control-ui/requirements-dev.txt).

```powershell
node protocol/tests/wire.mjs
python -B scripts/control-ui/tools/controller_budget.py
python -B scripts/control-ui/tests/session_files.py
python -B scripts/control-ui/tests/playback.py
```

The host test links the same generated code, [nanopb 0.4.9.1](https://github.com/nanopb/nanopb/releases/tag/0.4.9.1) and STM32 permission function. The [runtime license](../third_party/nanopb/LICENSE.txt) is retained. Regenerate the C bindings using protoc 29.3 and the nanopb 0.4.9.1 generator. The console implements the bounded [Protobuf wire format](https://protobuf.dev/programming-guides/encoding/) directly.

```powershell
protoc -Iprotocol --nanopb_out=protocol/generated protocol/control_v1.proto
```

## Internal FX3 supervisor exchange

The [fixed binary format](fx_supervisor.h) is private to U96 and U2 on dedicated I2C2. USB hosts never send these frames. FX3 initiates an eight-byte write followed by a ten-byte read at seven-bit address 0x32. Allow the STM32 time to prepare the reply. All integers are little-endian.

| Bytes | Request | Response |
| --- | --- | --- |
| 0 | 0xA0 before configuration, 0xA1 High Speed, 0xA2 SuperSpeed | Echo |
| 1?2 | Nonzero sequence, increment for each exchange | Echo |
| 3?6 | Configuration token, zero only before configuration | Echo |
| 7 | CRC-8 of bytes 0?6 | Flags from low to high for enumeration, stream, AC, 96 kHz and twelve channels. Bits 5?7 must be zero. |
| 8 | | Remaining validity in milliseconds, zero on denial |
| 9 | | CRC-8 of bytes 0?8 |

Use polynomial 0x07, initial zero, no reflection and no final XOR. CRC detects transfer errors. A grant expires within 30 ms of the supervisor sample. FX3 subtracts the entire round trip by counting remaining time from the start of its request. A missing or invalid reply must revoke the grant. Recheck configuration at each service interval. An enumeration-only grant cannot start GPIF. Identity provisioning and descriptor current come from local configuration.

[STM32 response](../firmware/stm32/Services/fx_supervisor_service.c) and [FX3 validation](../firmware/fx3/supervisor.c) share a [host test](../firmware/stm32/tests/supervisor.c). The 30 ms limit is provisional. STM32 targets a 4 ms decision interval independently of cooling. The FX3 worker normally requests a refresh every eight ticks. A stalled exchange is retired after 30 ticks. Confirm a 1 ms tick on the device. A late reply for a retired sequence cannot consume the new request. The [STM32 target](../firmware/stm32/Drivers/FX3/fx_target.c) consumes each complete request once and computes the reply at read time. Run the [FX3 controller](../firmware/fx3/supervisor_bus.c) in a separate thread because register-mode calls block. Physical transfer, restart invalidation and scheduling under sustained 125 microsecond USB service still require verification.
