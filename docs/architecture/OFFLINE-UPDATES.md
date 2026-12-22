# Update BETTY online or offline

**Product requirement.** A musician can update the mixer from an iPad, Android tablet, phone, computer or USB flash drive. A reachable station connection also lets BETTY check for releases. Both file methods remain available without internet. This is the intended workflow. Installation remains disabled during development.

## Check directly from BETTY

In Join or Hybrid mode, join an internet-connected network and choose **System → Update → Check for updates**. Show current and offered STM32, FPGA, FX3 and radio versions, compatibility, last successful check time and any error. Distinguish **offline**, **check failed**, **up to date** and **update available**. A Wi-Fi association alone proves no internet access. Optional automatic checks are metadata-only, opt-in and restricted to idle periods. Do not join an unknown network, share the upstream connection with clients or change an audio setting to check.

**Implementation proposal.** Fetch a bounded signed catalog via authenticated HTTPS with certificate and time validation. Use an approved release endpoint and reject untrusted redirects. Verify the signature, freshness, device family and compatible version set in the supervisor. The endpoint, trust provisioning and time bootstrap require approval. Keep the previous successful result marked with its timestamp when offline. No optimistic success or silent downgrade. After the operator selects a release, stage the same signed package under the same maintenance conditions as both offline methods. Cancel a partial fetch on link loss and retry with a fresh authenticated manifest. Require a separate confirmation before installation.

## What the operator does offline

1. Download one signed BETTY release file on the phone or computer while it has internet access. Save it locally. A cloud placeholder will not work offline.
2. Power the target mixer from AC. Finish any recording, stop playback and take the mixer out of the active chain. Connect only to the unit you intend to update.
3. Choose one transfer method.

| Local Wi-Fi | USB flash drive |
| --- | --- |
| Join the target BETTY access point. Stay connected if the phone says there is no internet. On the tablet, phone or computer, open the local console in a browser or select the mixer in the installed app. Select **System → Update** and choose the saved file. | Copy the same file to the drive. Insert the drive in the front HOST port with AC connected. Use the app or browser over Wi-Fi or Ethernet and choose **System → Update → USB drive**. |

4. Review the unit name, serial number, current and offered versions, affected components and any compatibility warning. Explicitly confirm installation. Attaching a drive never starts an automatic installation.
5. Wait for verification, installation, restart and self-test. A radio restart can disconnect the phone. Rejoin the same access point and check the final versions. A failed trial should report the restored version and failure reason. Never report success solely because the file arrived.

The same file can update the STM32 application, FPGA image, FX3 firmware, radio firmware or a compatible combination. A single-target update is acceptable only if it remains compatible with the other three installed versions. The update screen must distinguish receiving a file, verifying it, installing, waiting for self-test, completed and restored.

## Design contract

| Function | Owner and required boundary |
| --- | --- |
| Transport | U3 serves or relays a local upload to U2 over SDIO. U2 reads an attached drive through its USB host stack. The online download and both offline sources feed the same bounded staging writer. The console and installer resources must work with internet access disabled. |
| Approval | Require a locally authenticated administrator, the selected device identity and consent for this specific release. No update during a recording, active rack session, unreliable power or live output. No file path, filename, HTTP header or radio message grants installation permission. |
| Verification | U2 verifies a signed manifest, product, hardware revision, monotonic version policy, target identities, sizes, digests and dependencies. Use a maintained verification library and a protected trust anchor. Verify the staged bytes again before activation. No signing key belongs on the mixer. |
| Staging | Reserve 64 MiB of **nonvolatile** serial NOR on the controller. It must remain accessible without running FPGA logic. Reserve two 27 MiB release regions, two separate 4 MiB [session journals](SESSIONS.md#proposed-storage-on-main) and 2 MiB for redundant state, version and recovery records. Keep the release bases 31 MiB apart and exclude user storage from all update operations. Keep the last confirmed bank intact until the trial passes. |
| Installation | Inhibit outputs independently, cancel headphone ARM and P48, and verify safe state. Keep the previous set available while trying the new one. Update the radio last, after the complete release has been copied locally. An interrupted upload must never invalidate the confirmed set. |
| Recovery | A protected loader chooses the last confirmed set on bad metadata, failed validation, timeout or repeated resets. A recovery operator can still reach SWD at J202 and JTAG at J201. Field packages exclude the protected loader, U5 PD boot EEPROM, keys, factory FPGA flash and mains controls. |

These requirements follow the protection, detection and recovery principles in [NIST SP 800-193](https://csrc.nist.gov/pubs/sp/800/193/final). A release still needs an independent security review, provisioned trust anchors, tested boot code and power-interruption evidence.

## Memory and service ownership

- **STM32 U2** starts from internal boot flash. The application and update staging use a separate [W25Q512JVEIQ](https://www.mouser.com/datasheet/2/949/Winbond_W25Q512JV_Datasheet-3240039.pdf) on XSPI2. Each bank reserves 8 MiB for the controller, 12 MiB for the FPGA, 4 MiB for radio and FX3 staging and 3 MiB for metadata and other assets including the wired recovery console. The 4 MiB following each release region is reserved for user settings. Never erase a whole 31 MiB span. Each radio update stages one signed application of up to 1,664 KiB and its 320 KiB SPIFFS companion as two extents under the same version. These are proposed capacity limits. Use four-byte addresses. Run erase and write routines from internal memory and block competing flash reads. The generated linker script and loader still need an approved execution and rollback design.
- **FPGA U1** retains its factory configuration on U4. The XC7A200T configuration length is 77,845,216 bits, or 9,730,652 bytes, per [AMD UG470 table 1-1](https://www.bdtic.com/download/XILINX/UG470.pdf#page=13). U4 has 16 MiB. Two full images would not fit. The proposed U89 interface lets U2 load a verified image through the FPGA TAP after startup. U2 must repeat the volatile load on every boot. Keep the configuration path disabled during external JTAG service. Prove bus ownership, default mute, startup timing, device identity, completion and fallback before enabling it. U6 HyperRAM cannot retain updates.
- **FX3 U96** uses a 512 KiB staging limit. The [dedicated U97 SPI flash](../../hardware/docs/USB-REVIEW.md#u97-boot-flash-and-recovery) holds one ROM boot image. USB fallback does not recover every failed application or perform automatic rollback. Reserve the first 2 MiB for radio code and SPIFFS, then 512 KiB for FX3. The supervisor policy tests all 15 target combinations over three transports. It requires a verified staging allocation, boot path and rollback procedure before field updates can be enabled. Reject a package requiring FX3 installation until these checks pass. Keep the previous release active.
- **Radio U3** uses two 0x1A0000-byte application slots, two 0x50000-byte [SPIFFS console partitions](../../firmware/esp32/README.md#console-and-update-slots) and OTA state in 4 MiB flash on ESP32-C5-MINI-1U-N4. No PSRAM is available. Ensure the SDK matches the purchased chip. Write the inactive application and matching web partition. Verify both against the authorized manifest before changing the boot slot. Require a matching console digest, self-test and SDIO heartbeat before confirmation. Rollback selects the previous application and SPIFFS pair. See [Espressif OTA and rollback](https://docs.espressif.com/projects/esp-idf/en/v5.5/esp32c5/api-reference/system/ota.html). A working AP must not be required to restore an interrupted trial.

## Release tests still required

Test both transports without internet. Remove a drive mid-copy and disconnect the phone mid-transfer. Reject wrong-board, truncated, modified, oversized, stale or incompatible packages before changing active images. Exercise each single target, all four together, a failed radio reconnect, invalid FPGA configuration, reset at every journal boundary and loss of power during each target write. Confirm that the last working versions return, the console explains the result and all hazardous output enables stay cleared. Hardware and destructive fault testing are deferred.
