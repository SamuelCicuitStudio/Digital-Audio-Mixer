# Save a BETTY session

A **session** is a named snapshot of the mixer setup. The current console calls it a **scene**. Keep the Scenes page and add the storage choices below. A session can travel with a band without the installed app. It contains settings only. Audio recordings and DAW project files stay separate.

![Current scene browser with the master and local libraries](../../control-ui/assets/previews/master-scenes.png)

## A soundcheck in a browser

1. Join BETTY’s hotspot and open the console. After soundcheck, choose **Scenes → Save on BETTY** and name the session “Friday soundcheck”. Check the displayed unit name and ID. For a linked rack, the group master stores one snapshot of the group.
2. Choose **Export file** for the same saved revision. Save `Friday soundcheck.betty.json` to Files or Downloads on the phone, tablet or computer. A browser download is enough. No app, internet or account with an online service is required.
3. At the next show open the console on any device. Choose the saved session on BETTY, or select **Import file** and pick the backup. Review the patch, member IDs, rate, gains and changes. On a different rig, resolve missing and replaced units explicitly.
4. Select **Recall muted**. Confirm the updated patch and meters before unmuting. Import, saving a copy and connecting to a mixer must leave the live mix untouched.

These are production requirements. The [current preview](../../control-ui/js/scenes.js) supports master and local snapshots. Master storage uses a [test database](../../control-ui/tools/receiver.py). Local snapshots use browser storage. The [shared file module](../../control-ui/js/session-files.js) implements file export, local import preview and muted recall in the simulator. The current import limit is 512 KiB. Hardware flash persistence, full remapping and live recall remain open.

## Make the destination clear

| Action | Where the copy goes | What the operator should see |
| --- | --- | --- |
| **Save on BETTY** | Nonvolatile storage owned by the STM32 on the selected mixer or group master | Name, ID, time, revision and available space. Confirm only after durable write and readback. Another authorized client can refresh and load it. |
| **Save on this device** | Browser storage scoped to this origin and profile, or the installed app’s private library | Name the browser or app explicitly. Clearing site data, changing address, private mode or uninstalling the app can hide or remove it. Warn on quota failure. Offer export. |
| **Export file** | A portable file selected by the user | Browser download or system Save/Share dialog in Flutter. Works from a saved session or a reviewed snapshot. Explain when the user cancels. |
| **Import file** | Temporary preview on the phone, tablet or computer | Browser file picker or system Open dialog. Show incompatibilities before offering Save a copy, Save on BETTY or Recall muted. Never overwrite automatically. |

Use the same format in the browser and [Flutter app](BETTY-CONTROL.md). One local backup should be readable by either. Treat an unavailable mixer, full storage or failed write as a failed save. Do not silently switch storage locations. Offer **Save as** for conflicts. A client must supply the revision it edited before replacing or deleting a saved session.

## What travels in the file

- Use a versioned UTF-8 JSON document with a format identifier, schema version, name, notes, timestamp, source master, ordered stable member IDs, sample rate, required capabilities and mixer settings. Preserve control values at their supported resolution. Use slot numbers within stable device IDs.
- Save the patch, input and output names, roles, preamp settings, EQ and dynamics, fader and pan values, groups, sends, taps, Main and monitor routes. Include intended computer routing as settings only. Ask for confirmation before applying gain, role or routing changes.
- Exclude login sessions, Wi-Fi settings, keys, update data, leases, power permissions, phantom enable, headphone activation and trim, solos, meters, undo history, media, local paths and live transport ownership. Imported text is plain text. Give exports a clear privacy warning about channel names, notes and unit IDs.
- Browser and app validate format, byte limit, array sizes, field types, ranges and finite values before preview. Reject malformed or unsupported versions and ambiguous duplicate identifiers. Require an explicit mapping on a different rack. Block routes without compatible destinations. Preserve the original file.
- The STM32 independently validates permissions, rate, channel capabilities, topology and current revision before committing. Recheck membership immediately before recall. An engineer may save the whole rig. A musician’s assigned monitor access alone does not confer full-session read, export or recall permission.
- Apply a complete validated generation while muted. Keep phantom and headphone power off. Stop playback, clear solo and require a separate action to resume. On failure retain the last valid generation or stay muted. Never partially apply a failed import.

## Store settings economically

The [sizing tool](../../control-ui/tools/controller_budget.py) captured the current simulator’s full master requests, compressed each independently at gzip level 6 and verified exact byte recovery. The varied test changes every input-to-AUX gain and tap using a fixed seed.

| Default 8 in / 4 out per unit | Raw JSON bytes | gzip bytes | Varied sends raw | Varied sends gzip |
| --- | ---: | ---: | ---: | ---: |
| One mixer | 16,617 | 1,419 | 16,690 | 1,567 |
| Two mixers | 42,633 | 1,919 | 42,915 | 2,482 |
| Six mixers | 250,392 | 5,570 | 252,876 | 10,292 |

These mock examples illustrate compression. Actual capacity depends on the saved settings. Save only meaningful routes and deviations from versioned defaults in the production format. Keep complete snapshots independently readable. Compare compact records and compression on the STM32 for peak RAM, latency and flash wear. Read only names and metadata for the list. Stream validation and encoding in bounded chunks. Avoid two copies of the full JSON in RAM.

### Proposed storage on MAIN

Use **U88**, the STM32’s 64 MiB serial NOR. Keep the [update image allowances](OFFLINE-UPDATES.md#memory-and-service-ownership) and the recovery area. Reserve two independent 4 MiB areas for user settings, one for the active journal and one for verified compaction. This is a partition proposal. No new part is assumed.

| Flash interval, MiB from start, end excluded | Use |
| --- | --- |
| 0–27 and 31–58 | Release A and B. Each holds 8 MiB controller, 12 MiB FPGA, 4 MiB radio staging and 3 MiB metadata and assets including the wired recovery console. |
| 27–31 and 58–62 | User journal A and B. Both remain outside update erase ranges, regardless of which release boots. |
| 62–64 | Redundant update and recovery records only. |

Reserve room for previous revisions, indexes, erase alignment and failed writes. **Count one 4 MiB journal as usable** before overhead. Report real free space. Set final file, record and count limits from worst-case tests, including multilingual names, dense routing and maximum EQ. Protect stored sessions during firmware replacement, rollback and network reset.

Append only on explicit saves. Each record needs a length, version, monotonically increasing revision, integrity check and final commit marker. Verify before acknowledging and retain the previous valid revision on interrupted writes. Compact into the other area only when safe. Verify the new index before retiring the old copy. Serialize with firmware updates and block unintended erase ranges. If the processor is executing from the same flash, prove safe operation from internal memory with audio continuing, or refuse the write and offer a file export. The existing storage plan needs that proof before enabling on-device writes.

### Release tests

Save on a single mixer and six-unit master. Reopen from another authorized client. Export in a browser, import in the app and reverse the direction. Compare every allowed value. Try a full drive, corrupt file, conflicting edit, lost connection, wrong member, permission denial and interrupted save or compaction. Test the browser on an offline hotspot without secure-context-only file APIs. Check that updating and rolling back firmware preserves the library. Verify that neither import nor failed recall enables a powered output.

[Control plan](CONTROL-PLAN.md) · [Firmware responsibilities](../../firmware/README.md) · [Verification](../validation/TEST-PLAN.md)
