# Programmable audio fabric and mixer

[Architecture](FPGA-ARCHITECTURE.md) · [DSP](DSP-ENGINE.md) · [Group profiles](../../docs/architecture/LINKED-MIXERS.md)

A **port** is a physical connector, a **stream** is a time-indexed source or intermediate value, a **bus** is an accumulation destination and a **host channel** is one entry in a published computer profile. Six units provide 72 selectable FLEX positions and twelve fixed Main outputs. The proposed 192 internal stream IDs are a sizing exercise. The selected design keeps Main L and Main R dedicated on every box.

## Admitting a routing job

**Design target** · A schedule selects the source and gain. A valid sample provides the audio value.

```mermaid
---
config:
  flowchart:
    curve: step
---
flowchart TB
    A["ADC, LINK, USB,<br/>NETWORK or tone"] --> B["Sample bank<br/>and validity"]
    C["Inactive route bank"] --> D["Commit at epoch<br/>and sample"]
    B --> E["Scheduled read and gain"]
    D --> E
    E --> F["Wide bus accumulator"]
```

## From sums to destinations

**Design target** · These destinations describe the fabric design target. The integrated mixer has a smaller set of routes.

```mermaid
---
config:
  flowchart:
    curve: step
---
flowchart TB
    A["Wide bus sums"] --> B["Insert, bypass and return"]
    B --> C["Taps and buses"]
    C --> D["Local DAC, monitor<br/>and effects"]
    C --> E["LINK, USB<br/>and NETWORK"]
```

The [Phase 3 implementation](PHASE-3-RESULTS.md) uses a single frame store with explicit presence bits, sorted jobs, 64 working buses and double-buffered schedules. The following requirements also cover later system integration.

## Proposed data layout

Store a frame bank indexed by stream ID with sample, validity, epoch and frame generation. A compiled job contains source, destination, coefficient index, stage, first/last flags and optional tap or processor reference. Use contiguous jobs per destination and alternate frame banks. A repeated read duplicates a source. Several terms accumulate a mix. A single unity term copies a source. Allocate bandwidth for fan-out, dual reads and producer-to-consumer dependencies. Compare sparse lists with dense tables and port replication before considering a physical 192-way crossbar.

Validate stream bounds, socket direction, insert availability, deadlines and memory capacity. Topologically sort same-frame jobs. Reject a cycle unless an explicitly bounded delay element breaks it and the return has approved gain limits. Reject invalid configurations without changing the live bank. Check version, checksum and generation on a complete shadow update. Publish a new bank at a specified epoch/sample across participating devices or retain the old graph on timeout. Ramp parameters and crossfade aligned routes within a reserved transition budget. Return the applied generation and counters.

An invalid or late source contributes zero, never stale RAM. Keep the other contributors audible. Propagate partial-loss metadata and ramp returning streams after alignment. An invalid destination stays muted. No backpressure from recording, effects or a missing device reaches the local sample clock.

## Mixer behaviours to verify

- Support input and output faders, software grouping of controls, independent mono pan and stereo balance laws. Test constant-power pan and centre gain. Apply DCA coefficients without adding a bus. Combine mute groups explicitly.
- Provide Main L/R, mono and stereo AUX, subgroups and matrices. Compile mix-minus by excluding selected returns. Preserve immutable unit and source IDs when order changes.
- Allow raw and processed recording, pre/post-EQ, pre/post-fader and independent sidechain sends. Assign effects engines and returns by explicit budget.
- Provide internal PFL, AFL, solo-in-place and configurable monitor buses. Audition these on an assigned wired output or recording tap. The physical PHONES jack follows Main L/R. Guard destructive solo-in-place separately from listen-only modes.
- Prove 6/6, arbitrary mixed directions, 12/0 and 0/12 with fixed Main present. Stress 192 IDs with dense and sparse graphs, unavailable sources, maximum fan-out, feedback attempts and mid-stream commits. Freeze only profiles that meet their resource and timing limits.

## Admission for the integrated mixer

Call [compile_line](../reference_models/control.py) on the whole proposed graph before writing any table. Give it a stable logical block per member, exactly one gateway, the twelve-bit direction masks, every bus in Main L, Main R, FLEX 1–12 order and all host or outboard connections. Use numeric IDs from [the system map](INTEGRATION-INTERFACE.md#sample-map). An admitted upstream source does not reserve a physical output. Each member has 184 cycles per pass, leaving 86 terms after row overhead.

The compiler checks direct and indirect cycles through declared monitoring paths, including returns inside NETWORK capture. It propagates endpoint provenance through referenced rows so a destination cannot combine local USB with NETWORK playback. A dedicated delay tank may have one internal return with positive delay and absolute gain below unity. Its worst-case peak scales by 1/(1−|g|). No other feedback exemption exists. The bound sums absolute gains for unit-peak PCM sources. At 16 times full scale internal Q5.27 may saturate, so admission fails. Peaks over unity at the output are reported for gain staging. A bound overestimates cancellation. Review and attenuate before enabling a physical output.

The [tests](../tests/regression/test_control.py) cover loop rejection, mix-minus, overload, single-destination ownership and per-link bandwidth. The controller must make admission mandatory for every scene, including both sides of a fade, and verify all members agree before arming. The FPGA only knows its own rows. An undocumented DAW or analog patch is outside the graph.

## What is connected in the system profile

| Signal | Address or destination | Limitation |
| --- | --- | --- |
| Twelve FLEX inputs | IDs 0–11 raw, 12–23 after the whole strip | An output disables both input taps for that socket |
| USB | IDs 24–35 local playback, twelve raw capture positions | One serving unit in a group. No processed capture selector |
| LINK | IDs 36–107 | A common 72-position image includes a delayed copy of local slots. Output returns consume positions |
| NETWORK | IDs 108–179 | Up to 72 playback words on the serving unit. Capture carries raw or aligned slots, potentially including returns |
| 180–191 | Reserved | The integrated scene validator rejects these IDs |
| Row references | 192 plus an earlier row index | No self-reference, future bus or combinational feedback |
| Outputs | Rows 0 and 1 Main L/R, 2–13 FLEX 1–12 | Every row needs a term even for silence. No extra dedicated subgroup, PFL, AFL or effect bus |

A row may distribute a source to several destinations or mix many sources. Gain and polarity are signed coefficients. To create a post-fader send, the controller can use a legal prior row or compute the combined gain. A mix-minus row omits the excluded terms. Each choice consumes jobs. The measured configuration leaves 86 jobs across all fourteen rows. A row with 73 terms needs the other thirteen rows to use exactly one each. The generic 192-ID/64-row test belongs to the standalone fabric. Additional subgroup outputs, separate output processing, arbitrary effect insertion, PFL/AFL switching, post-EQ-only routing and processed host recording need further integration. PHONES stays on Main L/R. The post-EQ meter taps are observers.

The [sustained workload](../reports/audit/soak.json) changed the active graph every 32 sample frames using seeded, opposite-signed weight pairs and alternating Main polarity. It exercised eight-bit route generation wrap, 256 route uploads after startup, 255 repeated unity-strip uploads, stereo Main and local USB alongside remote playback. During the 8,192-frame run, 49,008 unit-frame comparisons passed after warm-up. The [independent strip test](../reports/audit/latency.json) uses different settings on every input.

## Add a DAW return to a live monitor

A DAW output is another source in the selected AUX row. Keep the existing physical output, input sends and master. For example, on the serving unit with the first eight sockets set to input, FLEX 9 can carry a processed vocal from input 1 plus a click from USB 05. Main L/R can omit the click. The [UI walkthrough](../../control-ui/README.md#add-daw-playback-to-a-wired-monitor) shows the controls. Its signal indicator is simulated.

| Contribution to the FLEX 9 row | Mixer source ID | Example linear gain |
| --- | --- | --- |
| Existing processed vocal | 12 | 0.50 |
| Extra USB 05 send | 28 | 0.25 |

The [session test](../tests/regression/test_scene_session.py) checks both coefficients in the staged register writes. It first tries USB 04 with the output cabled back to input 2 and a DAW echo from USB capture 02 to playback 04. That route is rejected before any writes. USB 05 breaks the loop. The first accepted transaction still has ticket 1. The test supplies both connections explicitly. It cannot tell whether the host has monitored a recording track or a person has moved a cable.

### Declaring external connections

In `compile_line`, add one `Wire(source, destination)` to `extra` per external signal path. Hardware addresses use exact spelling. Numeric IDs start at zero, without padding. Printed FLEX labels start at one. For example, the loop above uses `Wire("out/0/FLEX 9", "adc/1")` and `Wire("capture/1", "usb/3")`. Rebuild admission after any change to the physical setup or DAW monitoring.

| External connection | Allowed source | Allowed destination |
| --- | --- | --- |
| Analog | `out/<block>/Main L`, `out/<block>/Main R` or `out/<block>/FLEX 1` through `FLEX 12` on an output | `adc/<0…71>` on an active input |
| PC | `capture/<0…11>` for local USB or `record/<0…71>` for NETWORK | `usb/<0…11>` or `net/<0…71>` |
| External processing | A plain external name, `fx/<name>` or `delay/<name>` | The same naming rules |

A fixed capture lane can be silent. Its address stays valid. The `returns` list contains integer NETWORK positions broadcast into available output slots in a chain. These can come back in the recording image, so a DAW echo from the same slot can close a loop without an analog cable. Internal processing and blend nodes are private. Use canonical device identities in the controller and keep editable display names separate. The checker cannot infer connections between two different external names.

The [before and after sweep](../reports/audit/route-endpoints.json) varies the destination across all six logical blocks and twelve positions. Each trial uses two linked units. Static and live admissions produced identical words for all 144 valid mixes across both compiler versions. The revised compiler rejected 288 declared loops and all 724 malformed declarations. The latter include floats, booleans, case changes and padded numbers. [Repeat the experiment](../audit/README.md#external-route-admission).

## Check the fade as a separate graph

Use `compile_line(..., previous=active_scene)` before a **live** commit. Supply the same roster, directions, gateway, return mask and external wiring for the whole transition. Stop and re-admit the system for topology or direction changes. With no previous scene, the compiler checks a static load only.

The [regression](../tests/regression/test_control.py) starts with two valid scenes. A cable returns Main R to input 2. Another returns Main L to input 1. The old scene routes input 1 to Main R and the new scene routes input 2 to Main L. Each has only one half of the loop. During a blend both paths conduct. With the fixture's gain of 1.5 per send and 2 per return the half-fade loop product is `(0.5 × 1.5 × 2)² = 2.25` before clipping or external dynamics. Reject the transition regardless of its duration.

The [validator](../reference_models/control.py) models the two passes independently up to their physical outputs. Each pass reads its own earlier rows. The final blend is a convex combination, so use the larger peak bound and follow **both** upstream graphs for cycles. A USB to NETWORK crossfade is permissible when each bank separately obeys the ownership rule. A single bank summing them to the same sink remains invalid under the current policy. Removing one return breaks the test loop. A prior-row dependency inside only one bank cannot feed from the other bank. All three cases are tested. This policy cannot observe undeclared cables or acoustic feedback and is not an onboard interlock.

### Checking a live preset change

**Controller model** · A return path can close during a fade even when each preset works on its own. Include the wiring in both checks.

```mermaid
---
config:
  flowchart:
    curve: step
---
flowchart TB
    A["Active preset"] --> C["Check both routes<br/>with the returns"]
    B["New preset"] --> C
    C --> D["Feedback risk<br/>Keep current mix"]
    C --> E["Checks pass<br/>Stage new mix"]
```

The [ring test](../reports/audit/scene-rings.json) connects two to six virtual mixers in a circle. Each Main L can pass its return or leave a break in the circle. The reference controller accepted 119 static presets and rejected all five closed rings, even at half gain. It then checked every ordered pair of accepted presets.

| Controller check | Result |
| --- | ---: |
| Live changes examined | 5,213 |
| Admitted | 4,367 |
| Blocked before any write | 846 |

A separate calculation tried all 288,796 ways of delivering those changes, including delivery to everyone and to nobody. In 3,402 cases a partial delivery would leave the circle closed. Every one of those cases belonged to a blocked change. These counts cover a single binary send per mixer with known wiring. They do not estimate how frequently a real show will encounter feedback.

### Two mixers feeding each other

**Simulation** · Follow one sample through both returns. Each hop adds one frame. The last node is the same output as the first, two frames later.

```mermaid
---
config:
  flowchart:
    curve: step
---
flowchart TB
    A["A · Main L now"] --> B["B · Input 1"]
    B --> C["B · Main L one frame later"]
    C --> D["A · Input 1"]
    D --> E["A · Main L two frames later"]
```

A and B are separate instances of the mixer in the [digital test](../audit/scene_loop.v). Each has a constant source on input 2. In the active preset, only A mixes in its return from input 1 at three times the sample value. In the requested preset, only B does. The drawing follows the return during the overlap. The test bypasses the reference controller's rejection for this case so we can measure the consequence.

| Units receiving the final command with both returns connected | What happened over 36 frames |
| --- | --- |
| Neither | Both kept the old scene. No clipping. |
| A only | Both return sends ended off. No clipping. The scenes still disagreed. |
| B only | Both return sends remained on. A first clipped at frame 12. The two outputs clipped for 24 and 23 frames respectively. |
| A and B | Both switched at frame 5. B still clipped on frames 15–19. The fade ended at frame 20 and the output pair settled at frame 21. |

With either return removed, none of the twelve remaining cases clipped. [Icarus and Verilator](../reports/audit/scene-loop-W.json) each matched 576 pairs of samples and clip counters against an independent calculation. This models one digital sample of delay per return. It does not measure cable, converter or acoustic behaviour.

**Check the transition before sending it.** Even perfect delivery can cause clipping before the controller gets its first settled snapshot. If the change is blocked, remove a return and verify that the path has actually opened before trying the next scene.

## Check the transport with each scene

Run [admission](../reference_models/control.py) with the capacity **per direction**, coding multiplier, framing bytes per audio and grant record and worst adapter delay. It checks both [receive windows](BETTY-LINK-PROTOCOL.md#record-deadlines-and-cable-direction) even for a sparse mix because changing validity leaves the physical record length unchanged. Use the worst segment for a uniform worst-case profile or check each direction independently. Include the previous scene on a live fade. Standalone operation needs no LINK budget.

## Capture paths after leaving a chain

The [offline graph](../reference_models/control.py) uses zero-based IDs. Keep the local socket identity when changing topology. Rebuild the host connections and check the whole graph before enabling monitoring.

| Node for the first input of a unit assigned block 5 | Alone | In a line, serving the PC |
| --- | --- | --- |
| Physical input | `adc/60` | `adc/60` |
| NETWORK capture | `record/0` | `record/60` |
| Local USB capture | `capture/0` | `capture/0` |

The stored block is independent of cable order. In a line only the serving unit supplies local USB capture. For a standalone mixer the NETWORK packet reserves its first twelve words for local input slots. Inactive inputs send zeros. The remaining 60 words stay zero. A LINK return in a grouped capture image remains a separate possibility.

For example, place NETWORK playback 0 on Main L. Declare host monitoring from capture 0 to playback 0 and a cable from Main L to the first input. The loop closes when block 5 is used alone. The [earlier checker](FPGA-ENGINEERING-AUDIT.md#b29) missed that loop. Use `previous=active_scene` for a live change with stable topology. A topology change requires stopping the old session and admitting the new graph.

[Regression evidence](../reports/audit/standalone.json) separates the six-input wire fixture from the twelve individual input checks in the software policy. No physical feedback was generated.

## Coordinated scene changes

**A complete local scene can still be the wrong scene for the group.** A mixer that misses the last command has no reason to leave its current bank. The other boxes can finish their fades, report no missed samples, and disagree with it indefinitely.

Use the [reference sequencer](../reference_models/scene_session.py) for changes on a stable line. It models the controller decision point and produces actual register addresses and values. It assumes an exclusive writer, trusted ordered transport acknowledgements, a verified settled scene on each unit, a common generation, zero deadline misses and a monotonic 64-bit sample count for the session. Preserve the exact active scene separately. The eight-bit generation alone cannot reconstruct its contents. Renew the epoch after controller or FPGA reset, loss of authority, or changes to wiring, membership, direction, rate, gateway or return mapping.

| Controller action | Required observations | Outcome |
| --- | --- | --- |
| Stage | Copy the requested rows. Check all boxes with the saved active scene and the same external connections. Verify target lead and a distance below 2³¹ ticks. | Provide peak warnings, target low word at 0002, generation at 0003, begin at 0900 and all jobs at 0901. A rejected graph produces no writes. |
| Release | Match epoch, ticket, member and every ordered write from each adapter. Check remaining time again. | If any receipt is missing, duplicated, changed, stale or late, discard staging and restart from 0900. Only an approved full set permits 0902. |
| Check | Wait through the target sample and the following 15 samples. Get a common post-mix snapshot for every unit. | At 0100 require the new generation, complete and configured, with no error, busy or pending flag. Require zero misses at 0101. Only then update the controller’s saved scene. |
| Recover | Missing status, an inconsistent generation, restart, timeout or lost clock leaves the actual scene uncertain. | Inhibit affected paths independently, invalidate the session and re-establish a known scene. A previous scene can be restored as a new checked transaction after verified success. Blindly writing the old bank after a split can make the problem worse. |

The epoch and ticket exist at the controller and adapters. No register in this experiment authenticates a receipt. The adapter must report delivery from its own observation and maintain order through cancellation. The controller must supply a measured lead time, stable snapshots and a separate watchdog. A stalled audio clock cannot advance its own timeout. Call `invalidate()` on timeout or loss of authority. Returning the offered writes to the model without independent confirmation is suitable only for a simulator assuming reliable staging.

### Confirming a group change

**Controller model** · Request a snapshot from each mixer after the fade. An uncertain result calls for an independent mute, which still needs hardware validation.

```mermaid
---
config:
  flowchart:
    curve: step
---
flowchart TB
    A["Release at a shared target"] --> B["Wait for the fade"]
    B --> C["Check every mixer"]
    C --> D["All verified<br/>Save the scene"]
    C --> E["Missing or wrong<br/>Request mute"]
```

### Verifying a processed route

The adapter must stage complete presets for the strips used by the new scene and verify them before allowing audible output. A correct routing generation at `0100` only identifies the active bank. Check bits 23–12 against the nonzero processed inputs in each unit's compiled graph. Source 12 uses bit 12, through source 23 at bit 23. Raw sources do not require these bits. Additional loaded strips are allowed. Bits 11–5 are reserved and must read zero. The low five bits must read `00011`.

In the [Icarus and Verilator experiment](../reports/audit/scene-ready-B37.json), Main L moved from a raw sample of 65,536 to an input processed at unity. The new route applied at frame 5. After the fade at frame 20 all cases had generation 2 and zero missed deadlines.

| Upload | Cases | Main L at frame 20 | Controller decision |
| --- | ---: | ---: | --- |
| Only the required input strip | 12 | 65,536 | Accept |
| All strips except the required one | 12 | 0 | Inhibit |
| No strips, raw route only | 1 | 65,536 | Accept |

The previous controller accepted all 25 cases. Loaded status cannot identify the preset contents, prove signal presence or certify the physical output. This test isolates the missing-upload failure.

**Loss of authority** · The controller snapshots membership once. It requires an exact integer receipt for every member. An incomplete batch before release can be discarded. A transport exception, a watchdog trip or an uncertain post-release outcome invalidates the session. Each adapter must use a bounded wait, recheck the grant before transmitting and stop on cancellation. A transport iterator can still stall without a driver timeout. A watchdog can invalidate the model during that wait, but it cannot retract a physical write.

### Missing commit experiment

[Actual register traffic](../audit/scene_commit.v) · [Verilator result](../reports/audit/scene-commit.json) · [Icarus result](../reports/audit/scene-commit-iverilog.json) · [Controller tests](../tests/regression/test_scene_session.py)

Each of six `system_mixer` instances loads one preset into its twelve independent strips and receives the same maximum 86-term scene. The local ADC stimulus on each first input identifies the mixer. They begin at generation 1, sample 0xfffffffc. The controller requests opposite Main L polarity five samples later, across the 32-bit sample wrap. Each receives all 89 shadow writes. The test selectively drops the final commit and checks both Main values, the pending flag, generation and fault status over 22 frames at 651 clocks per frame. It checks the full sixteen-step fade on each recipient. This fixture excludes LINK/NETWORK traffic and physical I/O. The [separate complete-system test](FPGA-VALIDATION-REPORT.md#every-leader-and-pc-position) covers stable connected systems.

| Delivery | Cases | Observed after the scheduled fade | Controller result |
| --- | ---: | --- | --- |
| None | 1 | All six remain at generation 1 | Inhibit |
| Some | 62 | Generation 2 only at recipients | Inhibit |
| All | 1 | All six at generation 2 | Settled |

Both engines passed 8,448 mixer frame checks each. All 384 snapshots agreed byte for byte. The [negative control](../audit/scene_negative.py) rejected seven separate corruptions of each report, including missing and duplicate acknowledgements. The sequencer accepted only the complete release using 384 post-fade register snapshots. This provides **detection after the fact**. For changes that must never expose a partial split, require an independent means of keeping the affected paths muted until all units agree. No physical inhibition was tested.
