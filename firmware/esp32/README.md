# ESP32 · Wi-Fi radio

**Radio firmware** · MAIN U3, ESP32-C5. Open [CMakeLists.txt](CMakeLists.txt) in `firmware/esp32` with ESP-IDF 5.5.1. The application starts in [main/radio.c](main/radio.c). [sdkconfig.defaults](sdkconfig.defaults) and [partitions.csv](partitions.csv) belong to this build. The radio reads the [STM32 status format](../../protocol/radio_status.h). The STM32 owns the grant.

[All three firmware projects](../README.md) · [STM32 supervisor](../stm32/README.md) · [Desktop software](../../software/README.md)

The [offline update plan](../../docs/architecture/OFFLINE-UPDATES.md) reserves two 1,664 KiB application slots and two 320 KiB SPIFFS partitions on the 4 MiB module. Start a fresh build with the supplied sdkconfig.defaults and check partitions.csv before deployment. Rollback is enabled in the build configuration. A future updater must authenticate the local upload and keep the mixer muted while U3 restarts. Confirm the trial only after the STM32 accepts the radio version and SDIO heartbeat. The development heartbeat has no installer or automatic confirmation.

Use ESP-IDF **5.5.1**, target `esp32c5`. Build from this directory with `idf.py -DIDF_TARGET=esp32c5 reconfigure` and `cmake --build build --parallel 1` in the matching IDF environment. The tested compiler for the main component was Espressif GCC 14.2.0_20241119.

MAIN U3 is ESP32-C5-MINI-1U-N4. The SDIO slave uses GPIO9 clock, GPIO10 CMD and GPIO8, 7, 14, 13 for D0 through D3. The STM32 owns SDMMC1. Require external bus pulls and check strap states. The first firmware publishes BTY, protocol 1, capability bits 0 and 1 for SW1 delivery and completion and a rolling 250 ms heartbeat in shared registers 0 through 5. No Wi-Fi credentials, control bridge or remote write capability are enabled.

Verify the actual silicon revision before selecting a release toolchain. [Espressif’s compatibility table](https://github.com/espressif/esp-idf/blob/master/COMPATIBILITY.md#esp32-c5) lists 5.5.2 for C5 v1.0 and v1.2. Retain the requested 5.5.1 build for development until that check. No module has been flashed.

The build refuses an incompatible flash size, a default partition layout or disabled application rollback. The radio writes the mailbox version, the SW1 delivery and completion bits and initial counter before publishing its signature. The supervisor must still check the version and observe counter progress. A signature alone cannot establish a live link or grant access.

## Console and update slots

Build with the shared [console source](../../control-ui/README.md) present. The [ESP-IDF project](CMakeLists.txt) runs [web_assets.py](../../scripts/firmware/esp32/web_assets.py), generates one flat resource file and compiles its URL index and expected digest into the radio. Each release produces `betty_radio.bin`, `www_0.bin` and `www_1.bin`. The latter two are SPIFFS images of the same build for distinct targets. Stage one companion per OTA update. The application and web files roll back as a pair.

| Active app | App interval in hex, end excluded | Matching SPIFFS | Web interval in hex, end excluded |
| --- | --- | --- | --- |
| ota_0 | 010000–1B0000 | www_0 | 350000–3A0000 |
| ota_1 | 1B0000–350000 | www_1 | 3A0000–3F0000 |

The [partition table](partitions.csv) places key storage at 0x3F0000. Earlier development layouts require a separately planned provisioning step. Never apply a partition change as an ordinary app-only OTA. [ESP-IDF SPIFFS guidance](https://docs.espressif.com/projects/esp-idf/en/v5.5.1/esp32c5/api-reference/storage/spiffs.html) informs the conservative 75% payload ceiling. Check actual capacity and mount behavior on the selected C5.

[web_console.c](main/web_console.c) selects the partition using the running app slot, mounts without formatting, and verifies the packed file against the compiled digest with bounded buffers. The static handler serves only exact paths in that index. It streams compressed resources with MIME and encoding headers. Register it after API routes on a server configured for wildcard URI matching. Today's development image opens no listener and starts no Wi-Fi association. Pairing, the authenticated server, trial confirmation and hardware tests remain open. Scenes stay out of SPIFFS.

After building the apps, run `python -B scripts/firmware/esp32/tests/verify_web.py firmware/esp32/build --flutter software/BETTY-Control/build` from the checkout. The checker reads the file data from both generated SPIFFS images and compares each decoded asset with the Windows and APK payloads. Use the actual ESP-IDF build directory when working out of tree.

## Physical recovery

The [SW1 worker](main/recovery.c) runs outside the heartbeat loop. A queue receipt never grants a session. No remote command invokes it. Development defaults leave encrypted NVS disabled, so recovery cannot start a hotspot on a stock development image. Production requires protected NVS, flash encryption and a provisioned per-unit profile. The worker refuses plain storage and never formats NVS on failure.

| SW1 release | AP profile | Changes to storage |
| --- | --- | --- |
| 5 to under 15 seconds | Saved network profile, or onboarding if absent | None |
| 15 seconds or longer | Unit onboarding profile | Clear only the network namespace after the AP-start event |

The NVS namespaces are **network** and **onboarding**. Each AP profile uses string keys **ssid** (1–31 bytes) and **password** (8–63 bytes). Factory credentials must be unique per unit. The recovery AP uses WPA2-PSK, channel 1 and up to four clients as initial implementation settings. Wi-Fi driver configuration stays in RAM. Pairing and audio data must never reside in the resettable network namespace.

The [native tests](tests/recovery.c) simulate the storage and radio APIs. Compile with GCC C11 and CONFIG_NVS_ENCRYPTION set to 0 and 1. Hardware qualification must confirm the actual AP starts, a client can connect, recovery preserves pairing and scenes, and the unit reports completion to U2. A driver return code alone cannot establish these results. The worker does not yet start the authenticated console, join a venue or restore stored profiles at boot.

## Front lamp status

The [supervisor format](../README.md) reserves shared registers 6–9 on the [ESP-IDF SDIO slave](https://docs.espressif.com/projects/esp-idf/en/v5.5.1/esp32c5/api-reference/peripherals/sdio_slave.html). U3 checks sequence progress and indication integrity for local inspection. Missing or stale information reads as unknown. This direction carries a display value only. The STM32 evaluates COMPUTER audio independently of the HOST accessory budget. FX3 exchanges DAW audio with the FPGA. No STATUS output, gate or USB switch is assigned to U3. Registers 10 and 11 carry the [recovery request and result](../README.md). U3 queues one physical event per asserted request and waits for U2 to clear it before accepting another. U3 waits up to two seconds for the AP-start event. On timeout it requests a stop, preserves settings and blocks further recovery attempts until the radio restarts so a late event cannot authorize a reset. Runtime transmission and app delivery are still pending.

## Wireless service requirements

Use a single [MINI-1U-N4](https://documentation.espressif.com/esp32-c5-mini-1_mini-1u_datasheet_en.pdf) and external dual-band antenna. The development target has no PSRAM. Budget both app slots, internal RAM, encrypted NVS, Wi-Fi buffers, TLS, SDIO, connections and local console assets together. Check signed application size against 0x1A0000. A larger release is blocked.

Implement [REQ-WIFI-001–010](../../docs/REQUIREMENTS.md) using the [mode and recovery contract](../../docs/decisions/ADR-005.md#wireless-operating-contract). Use ESP-IDF 5.5.1 event callbacks to enqueue short state changes. Run Wi-Fi, IP, SDIO, TLS and client service in bounded worker tasks. No blocking join, network scan, download or sleep in an event callback. Initialize AP and STA netifs as needed. Reconcile observed channel, primary band, bandwidth, address and clients after association, channel change and IP events. Report changes and periodic snapshots over the [SDIO protocol](../README.md#sdio-message-contract).

Keep the AP available on station loss when possible. Proposed retry intervals are 1, 2, 4, 8, 16 then 30 seconds with jitter. Reset after stable association. Stop on credential refusal. Reuse a legal last-known channel before any full scan. Avoid automatic channel optimization during a show. Handle overlapping subnets before enabling both paths. Revoke affected sessions on a network change and synchronize with the STM32 before resuming edits. Disable NAT, bridging and IP forwarding.

Use [encrypted NVS](https://docs.espressif.com/projects/esp-idf/en/v5.5.1/esp32c5/api-reference/storage/nvs_encryption.html) with protected device-specific keys and authenticated provisioning. Keep secrets out of SDIO snapshots, logs and scenes. The partition file reserves key space. No keys have been provisioned and encryption is not enabled in this development build.

Serve the [shared web files](../../docs/architecture/BETTY-CONTROL.md) over both paths. Pair each signed application with its verified SPIFFS image. Compare their decoded bytes against the installed Flutter app bundle. Advertise the local control service for the Android, iOS, iPadOS, Windows and macOS apps. Follow [the discovery and authorization contract](../../docs/decisions/ADR-005.md#tablet-and-computer-control). Reject wireless requests for Wired only. U2 owns that transition over an authenticated wired session. On a supervised SW1 event, start the protected hotspot or restore network defaults as requested and report actual state. Never grant control privileges on association. Bound and rate-limit per-client work. Forward requests to U2 for authorization and fan out only permitted state. For [online checks](../../docs/architecture/OFFLINE-UPDATES.md), use the STA route with authenticated HTTPS. Stream the selected signed package to U2 with backpressure. A C5 restart must leave a local or drive-assisted recovery path. Hardware tests remain open.
