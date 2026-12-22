# Interfaces and ownership

[Architecture](FPGA-ARCHITECTURE.md) · [Clock domains](CLOCK-ARCHITECTURE.md) · [USB decision](../../docs/decisions/ADR-004.md) · [NETWORK decision](../../docs/decisions/ADR-010.md)

## Wireless isolation

[REQ-WIFI-008](../../docs/REQUIREMENTS.md) applies in Standalone, Join network, Hybrid and Wired only. The tablet app, browser and wired control share the U2 command path. SW1 is local to U2, with no new FPGA ports or clocks. U2 validates both interfaces against the same applied revision before using the existing control adapter. Keep radio health independent of the FPGA watchdog. Continue servicing real safety interlocks when wireless is absent. Radio reset, scanning, traffic and channel migration must leave clocks, audio latency and the applied mix unchanged. [V26](../../docs/validation/TEST-PLAN.md#v26-wireless-control-and-recovery) requires hardware evidence. No Wi-Fi processing or new pins are assigned to the FPGA.

## Where each interface ends

| Path | FPGA work in this programme | Outside the FPGA |
| --- | --- | --- |
| Converters | I²S or TDM sample alignment, clocks, channel routing and errors | ADC and DAC silicon and analog electronics |
| USB-C | Send and receive **local** PCM over a board-level serial bus and report clock counts | USB PHY, USB 2.0 HS protocol, UAC2 endpoints, asynchronous feedback transmission and service run on an external controller. The separate proposed PD controller handles charging. |
| NETWORK | Ethernet MAC, audio packet scheduling, classification, buffering, timestamps and delivery to the audio fabric | An external Ethernet PHY drives the cable. The controller handles ordinary management. The PC runs the test peer and eventually the BETTY Virtual Soundcard and ASIO software. |
| LINK A/B | BETTY-Link framing, sample alignment, topology and forwarding between boxes | Cable transceivers and protection await electrical qualification. |

TDM means time-division multiplexing. It places several audio channels in successive slots on a short internal serial connection. The engineer plugs a computer into USB-C or NETWORK. There is no external TDM connector. Only NETWORK offers computer access to the full group.

## Local audio and USB

See [Phase 4](PHASE-4-RESULTS.md) for the implemented digital interfaces, test fixtures and CDC limits.

Use generic I²S and TDM RX/TX with separate bit clock, frame marker and data lanes. Test framing offset, polarity, channel ordering, signed alignment, silence padding, short frames and clock loss with behavioral endpoints. Evaluate 24-bit samples in 32-bit slots. For twelve slots per direction, TDM4 requires three data lines and TDM8 requires two with four spare positions. Include the two Main DAC channels separately in physical converter sizing. Fourteen analog outputs would need four TDM4 lanes or two TDM8 lanes if carried on one synchronous interface.

| Fs | TDM4 clock | TDM8 clock |
| ---: | ---: | ---: |
| 48 kHz | 6.144 MHz | 12.288 MHz |
| 96 kHz | 12.288 MHz | 24.576 MHz |
| 192 kHz | 24.576 MHz | 49.152 MHz |

An external controller owns USB 2.0 High-Speed device operation, UAC2 descriptors, endpoint scheduling, isochronous transfers, clock feedback and service isolation. The FPGA exchanges synchronous PCM and exposes timestamped frame counts and FIFO levels. Compare separate playback/capture buffers with per-direction high and low watermarks. Test lost feedback and missed USB service intervals. Silence starved playback and report lost capture samples without interrupting the analog path.

A standalone unit or the [current computer gateway](INTEGRATION-INTERFACE.md#pc-connection-handoff) exposes **only its local channels**. Disable USB audio on secondaries. U2 owns USB host and device protocols. In the [storage preview](../../firmware/README.md#fpga-contract) the FPGA sends Main L/R to the STM32 and accepts two file returns. USB power export requires AC and separate hardware qualification.

### Recording dry tracks during a live mix

For an eight-input show, arm eight mono tracks in the DAW. Listen through BETTY's outputs. Changes to the live mix leave the recorded inputs available for a different mix after the show.

#### Recording before EQ

**Current RTL** · The recording tap takes the pre-strip signal. Adjusting the preamp still changes the sample being recorded.

```mermaid
---
config:
  flowchart:
    curve: step
---
flowchart TB
    A["Microphone"] --> B["Analog preamp and ADC"]
    B --> C["Valid input sample"]
    C --> D["USB capture<br/>Local inputs"]
    C --> E["NETWORK capture<br/>Group inputs"]
```

#### Live processing and AUX taps

**Current RTL** · Choose the raw or processed tap for the wired mix. The house mix can use the processed channel independently. The two branches show alternatives.

```mermaid
---
config:
  flowchart:
    curve: step
---
flowchart TB
    A["Valid input sample"] --> B["Raw AUX tap"]
    A --> C["EQ and dynamics"]
    B --> D["Raw send level"]
    C --> E["Processed send"]
    D --> F["Wired AUX mix"]
    E --> F
```

#### Where the recorded and live signals go

| Destination | Signal in a typical patch | What the engineer can change during the show |
| --- | --- | --- |
| DAW input tracks | Separate pre-strip samples | Choose and arm tracks. Output positions in the recording map carry silence. |
| Main L/R | Processed channels summed for the audience | EQ, compression, pan, level and mix mute |
| AUX 1 | Dry vocal for the singer | Send level independent of the Main fader |
| AUX 2 | Processed vocal for another performer | Separate send level with the same local channel EQ and dynamics as Main |

**Where dry starts.** The split occurs after analog gain, conversion and FLEX direction handling. An overloaded preamp or converter clips the recording too. A change of socket direction can fade and remove a source. A mix mute leaves the recorder running. Stop or disarm recording explicitly to omit a channel. Avoid routing a delayed DAW return of a live input back into its direct monitor mix.

[The system top](../rtl/top/betty_system.v) feeds the controller and NETWORK from input samples. The [local routing matrix](../rtl/mixer/system_mixer.v) offers raw sources 0–11 and processed sources 12–23. Each output can use its own coefficient for either version. The processed source shares one strip per local input. Using a different AUX send level does not create a second EQ. Linked sources carry aligned input audio. There is no automatic extra recording of the stereo Main mix. In a chain, select NETWORK for all boxes or USB for the box serving the computer.

[Two-simulator check](../reports/audit/live-recording-U.json) · [Reproduction](../audit/README.md#recording-during-monitor-mixing) · [DAW effects and round-trip delay](../../docs/architecture/LATENCY-BUDGET.md#playing-live-through-daw-effects)

In revision U the test applies a 6 dB cut at 3.2 kHz and 4-to-1 compression at −28 dBFS. It routes the processed vocal at two levels to Main and at a third level to AUX 2. AUX 1 carries the dry vocal. AUX 3 and 4 add a dry vocal/guitar mix and isolated guitar. At 48 and 96 kHz each, the EQ changed the signal and the compressor reduced the gain on all 20 checked live frames. Four additional frames carried silent physical outputs at each rate. Both digital recording feeds matched all 384 expected input samples per path across the two rates, including during output mute. These checks stop at the USB controller's serial input and the Ethernet MAC output. They do not measure the trip through a computer.

#### One DAW return in two monitor mixes

A computer playback slot can feed several existing outputs. The [singer and drummer example](../../control-ui/README.md#add-daw-playback-to-a-wired-monitor) uses USB 03 as a mono backing track. [The controller](../audit/daw_sends.py) compiles the following 8-in, 4-out scene. The labels start at 1. The USB slot is zero-based index 2 and mixer source ID 26.

| Destination | Local contribution | USB 03 |
| --- | --- | --- |
| FLEX 9 · singer | Half the processed vocal plus one eighth of input 2 | −12 dB |
| FLEX 10 · drummer | One quarter each of dry inputs 1 and 2 | −24 dB, then off |
| FLEX 11 and 12 | One dry input each | None |
| Main L and R | Half the processed vocal on L and half of input 2 on R | None |

While all eight inputs record dry, the test pauses only the backing track for two sample frames. Other USB slots carry distinct nonzero data. A separate scene change removes just the drummer's send. The tester writes the new bank at tick 6 and commits at tick 7 for activation at tick 12. The sixteen fade steps appear on the DAC at frames 14 through 29 for this clock alignment. The singer retains the backing track and the drummer retains both local inputs. The other two AUXes and Main remain independent of USB playback.

The [two simulator traces](../reports/audit/daw-sends-U.json) agree at 48 and 96 kHz. The comparison checks every bit of USB capture and DAC data for 24 frames per rate, including unused slots and padding. It exercises the integrated RTL and the reference scene compiler. The web preview is separate. The test injects ideal TDM at the USB controller boundary. It cannot measure a computer round trip or validate a physical USB connection. [Replication instructions](../audit/README.md#one-daw-return-in-two-auxes).

#### Local monitors with no recording computer

One common source is the line output of a musician's external processor or audio interface. Treat that signal as an ordinary local input. A mono signal uses one FLEX input. A stereo pair uses two. The recorded samples already include any upstream processing. Monitor through local AUX sends and avoid routing a duplicate copy from the recording PC. An upstream computer still contributes its own processing latency. If it stops producing the line signal, that source disappears.

The [same fixture](../audit/live_recording.v) plays identical signed input sequences in three runs. In the second run both host interfaces are absent from reset. In the third, tick 12 drops USB attachment and the USB clock, network carrier and session, and heartbeat. Converter data and clock continue. The control port stays idle after setup. The four AUX outputs and Main L/R still match the continuously connected run, including the scheduled four-frame output mute and recovery. The check covers 24 complete DAC frames per case and rate, or 49,152 bits across both comparisons and both rates. This tests local assignments with no return in the mix. [Playback interruption](#losing-usb-during-a-live-mix) separately measures a mix that uses computer audio.

See [DAW return controls](../../control-ui/README.md#add-daw-playback-to-a-wired-monitor) for adding a digital source to an existing monitor without changing its physical patch.

### Local USB admission

Keep twelve stable capture and playback positions per direction, slot 1 through 12 in physical order. Capture uses the local pre-strip FLEX samples and zeroes output positions. USB playback lanes are available as local sources for explicit routes. The fixed Main outputs do not create extra USB channels. The [top](../rtl/top/betty_system.v) pads the last four TDM slots. Keep the asynchronous USB peripheral outside the FPGA. An external audio clock defines TDM BCLK and frame sync, with two data lanes in and two out. The controller uses counts, timestamps and queue levels to produce explicit feedback for asynchronous playback. Resolve the clock source and verify CDC on both devices.

The [integrated duplex test](../audit/local_duplex.v) drives a different signed sample on every slot and frame in both directions. It runs the actual `betty_system` hierarchy, including the twelve USB playback routes, output gating and serial transmitters. The first three patches route USB 1 and 2 to Main. The [two stage scenes](#six-inputs-and-six-aux-outputs) use local sources for Main.

| FLEX configuration | Local recording slots 1–12 | USB playback checked inside the mixer | FLEX DAC data on simulated TDM lanes |
| --- | --- | --- | --- |
| 12 inputs | All 12 live | All 12 rows | All 12 silent |
| 8 inputs, 4 outputs | 1–8 live, 9–12 silent | All 12 rows | 1–8 silent, 9–12 live |
| 12 outputs | All 12 silent | All 12 rows | All 12 live |

#### Six inputs and six AUX outputs

The [live setup](FPGA-INTERCONNECT.md#six-musicians-and-a-recording-computer) keeps Main L/R, AUX 1–6 and multitrack recording separate. Two additional scenes exercise FLEX 01–06 as sources and 07–12 as destinations, with the same fixed twelve-slot USB interface.

| Signal | Test patch | Independent check |
| --- | --- | --- |
| USB capture | Raw FLEX 01–06, then zeros | Compare both outgoing TDM lanes bit by bit while mixes run. |
| Main L/R | Each side uses all six inputs. Weight odd channels 3/16 and even channels 1/16 on L. Reverse the weights on R. | Compare the two fixed DAC words with signed sums rounded to nearest even. |
| Six AUX mixes | Each row weights its own input 8/16 and the other five inputs 1/16 each. | Compare each FLEX output separately. Check the input-assigned DAC positions stay zero. |
| Scene A · six returns | Add USB playback n at 2/16 to AUX n for n = 1…6. | Each returned sample must reach only its assigned bus. |
| Scene B · host loss | Leave all eight live outputs local. Drop the USB attachment signal at tick 26 while TDM clocks continue. | Require capture to go silent, the controller port to disable and every local DAC bit to continue matching the expected mix. |

Scene A uses 60 route terms and scene B uses 54, including six silent rows. Both fit the [86-term admission limit](INTEGRATION-INTERFACE.md). The sends use raw inputs at fixed gains. No physical USB packets, live plug-ins, audio drivers, processed send presets or analog loads are simulated. Host loss does not model a power failure.

#### Losing USB during a live mix

The following measurements describe revision U. See [the updated capture behavior](#recording-after-a-new-grant) for revision V.

[One-box fixture](../audit/usb_resume.v) · [Independent PCM decoder](../audit/usb_resume.py) · [Measured results](../reports/audit/usb-resume-U.json) · [Reproduce](../audit/README.md#interrupting-live-usb-audio)

One complete `betty_system` runs without LINK or NETWORK. The test drives microphones and controller playback with distinct signed samples. It reads the two recording lanes and both DAC lanes directly. Each converter word has 24 payload bits and eight padding bits. The low byte on each incoming data word deliberately contains a nonzero pattern. Every comparison covers the padding too.

| FLEX patch | Recording | Main L/R | AUX mixes |
| --- | --- | --- | --- |
| 6 in, 6 out | Inputs 1–6, then silence | Local microphones only | Six local mixes, each with its own USB return 1–6 |
| 8 in, 4 out | Inputs 1–8, then silence | Local microphones plus USB returns 11 and 12 | Four local mixes with USB returns 1–4 |

Both patches run at 48 and 96 kHz. All active local inputs contribute to every mix. Main weights the matching odd or even group at 2/16 and the other group at 1/16. Each AUX weights its featured microphone at 6/16, the others at 1/16 and its USB return at 2/16. The two Main returns in the 8/4 patch also use 2/16. The check uses raw, pre-strip sources with fixed gains. EQ response and processing under a maximum workload have separate tests.

| Interruption in each run | First DAC frame without the USB contribution | First DAC frame with a fresh return | Recording and recovery |
| --- | ---: | ---: | --- |
| Disconnect at tick 14, reattach at 20, clock continues | 16 | 24 | Recording data falls to zero at detach, even partway through a word. |
| Detach and stop the serial clock at 32, restore at 38 | 34 | 42 | Both lanes restart. No data transfers while the clock is stopped. |
| Lose only the controller clock at 50, restore it at 56 | 53 | 60 | The last complete playback frame still plays. The bridge flushes on ticks 53 and 56. |

Numbers start at zero. On each of the 12 interruptions the local contribution remained present on every expected DAC word. The USB component dropped out and resumed. This sequence can cause a level step. The tests do not establish click-free transitions. At each restoration there was one empty serial transmit request while priming. Each announced detach led to one empty core read on return. Unannounced clock loss caused seven consecutive empty core reads on ticks 51–57. No ADC fault count increased in the checked intervals.

**On U, the first nonzero recording sample could predate reconnection.** For example, at tick 20 the converter is already eight serial edges into frame 20. The first complete recording frame after reconnect, frame 21, is silent. Frame 22 carries ADC frame 19. Frame 23 carries frame 20, which straddled the event. Frame 24 carries frame 21, the first ADC frame acquired wholly after the reconnect. The same offsets were observed after the other two interruptions.

The offline controller model discards the incomplete fragment and withholds the next three complete frames. It then checks three consecutive fresh frames per interruption against the original tagged ADC inputs. This policy is **specific to the tested clock phase**. Before exposing real capture to a new host session, clear the controller queues, check stream authorization and require a full acquisition interval after the new boundary. Verify the actual clock phase, FIFO latency and driver behavior. [B34](FPGA-ENGINEERING-AUDIT.md#b34) remains open.

The comparison covers 236 sample intervals, 120,832 DAC bits and 96,256 recording bits with active clocks per engine. Twelve altered traces had to fail the checker. USB data packets, MCU firmware, feedback, bus enumeration, physical clock skew, analog switching and audible artifacts remain outside the test.


#### Recording after a new grant

On a clean power-up the converter and controller FIFOs start empty together. When permission is continuous, the first valid frame is usable. A new recording session during an active mix is different. The converter may have finished several microphone frames while the controller was disconnected or a different BETTY held permission.

**What changed in V.** The [FPGA](../rtl/top/betty_system.v#L80-L112) sends zero-valued recording slots while it checks for fresh audio. It leaves local mixing, playback, the converter clock and both bridges' write schedules running. The release decision uses completed converter reads. Elapsed time by itself cannot establish that recording is fresh.

1. A loss of controller permission or an internal bridge flush disarms capture. A fresh grant starts a four-core-clock wait for the converter write pointer to synchronize.
2. Read the converter FIFO occupancy in the core domain. For a depth of D, suppress the next D successful reads and the one converter frame that may have started before the grant. A failed read makes no progress.
3. The next successful read, number D + 2, can supply the next recording enqueue. Another permission loss restarts qualification. This rule adds no delay to the steady stream.

[The formal check](../reports/audit/capture-proof-V.json) extracts the qualifier from the top and compares it with a counter of successful reads. Reset and an inductive step cover all legal FIFO occupancies from zero through eight. With a full queue, the ninth read remains blocked and the tenth passes. A deliberate claim that the tenth cannot pass has a counterexample. This proof assumes old writes are visible at the occupancy observation and at most one serial frame straddles permission. Physical CDC timing, converter group delay and unreported host changes are outside the proof.

**Which frames changed?** At the tested eight-bit phase, the old FPGA put ADC frame 19 on the pins in recording frame 22, even though permission returned at tick 20. Frame 23 came from ADC frame 20, which straddled the event. The updated FPGA sends silence in both frames. Frame 24 carries ADC frame 21 in both revisions. [The two-engine comparison](../reports/audit/capture-delta-V.json) isolates 168 suppressed channel samples across 12 interruptions. All other recording bits, all 120,832 DAC bits and the monitored status fields at all 236 intervals agree. See the [unfiltered V observations](../reports/audit/usb-resume-V.json).

The [occupancy and phase test](../reports/audit/usb-fresh-V.json) attaches during every serial bit position at each depth. At offset 128 it also combines five tick offsets with pauses of zero to four ADC frames. Verilator ran 2,529 trials, of which 2,520 were distinct. The duplicate in each depth is the uninterrupted offset-128 case. Each trial required at least four consecutive fresh recordings. The first valid tag was one frame past the partial frame in 2,487 trials, two in 37 and three in five. Treat the difference as observed startup behavior across the FIFO, framing and guard together. A fixed host delay cannot cover arbitrary clock loss. The fixture uses a synthetic bit clock at one fifth the core frequency for this phase sweep.

**Controller boundary.** The FPGA can only see the supplied attachment and ownership signals and its own local clock-loss indication. The controller must signal a session boundary, flush its endpoints and remove any incomplete fragment. It must also qualify fresh capture at the actual host. The [open controller check](FPGA-ENGINEERING-AUDIT.md#b34) includes real clock skew, rate changes, queued USB transfers and host driver buffers.

**Moving the PC within a group.** In the [six-box handoff test](../reports/audit/usb-handoff-V.json) all six controllers stayed attached. The simulated Ethernet session moved twelve times across the two rates of 48 and 96 kHz. With a fixed timing leader, the first complete fresh serial frame arrived four sample periods after each observed grant in this fixture. The checker compared 1,548,288 recording bits over 504 sample periods and checked 2,520 local return selections. It rejected six damaged traces, including one with a previous owner still transmitting. No USB packets or host buffers were part of this run.

#### Reproduction and limits

Each case runs at 48 and 96 kHz with a common simulated bit clock and frame marker for both bridges. After startup, the test checks 32 consecutive frames per case, including both lanes, idle slots, padding and the three-frame offset for this clock phase. It checks for new queue and framing errors. The [U log](../reports/audit/local-duplex-U.txt) and [V replay](../reports/audit/local-duplex-V.txt) record tool versions and source hashes. Both passed all ten cases. This covers local PCM through the FPGA. USB enumeration, host transfers, clock drift between components and sustained MCU throughput need separate tests.

Two negative checks in disposable copies of the top confirmed sensitivity to channel order. With capture channel 12 forced to zero, Icarus failed at serial frame 10, zero-based slot 11. With playback channels 11 and 12 swapped at the mixer input, the first mismatch was mixer slot 10 at tick 10. See the [exact substitutions](../audit/README.md#checking-local-channel-order).

Choose a constant logical layout across FLEX edits. Avoid interrupting a DAW by changing channel counts. Use alternate settings for idle versus streaming and for deliberately enabled transport formats. Stop, mute and drain before rate or gateway changes. Re-prime and check the new feedback before releasing playback. Expect host-side disruption during a handover. Ownership loss clears both FIFOs in the digital bridge. Device detachment, USB descriptors, recovery from suspended ports and actual re-enumeration belong to controller firmware and host testing.

[Endpoint budget](../reports/audit/usb.json) uses 80,000 intervals at each of nine offsets from −200 to +200 ppm per rate. The [integer model](../audit/usb.py) counts complete sample frames with ideal rate tracking. All figures below apply to **one direction** and one service opportunity per 125 µs. The duplex payload for 32-bit containers reaches 147.456 Mbit/s before protocol costs.

| Rate | Sample frames nominal / peak | 32-bit bytes nominal / peak | Packed 24-bit bytes nominal / peak | HS transactions at peak, 32 / 24 |
| --- | ---: | ---: | ---: | ---: |
| 48 kHz | 6 / 7 | 288 / 336 | 216 / 252 | 1 / 1 |
| 96 kHz | 12 / 13 | 576 / 624 | 432 / 468 | 1 / 1 |
| 192 kHz | 24 / 25 | 1,152 / 1,200 | 864 / 900 | 2 / 1 |

The [High-Speed endpoint rules](https://learn.microsoft.com/en-us/windows-hardware/drivers/usbcon/transfer-data-to-isochronous-endpoints) permit additional transactions when configured. At the highest peak, ten 32-bit channels fit a single 1,024-byte transaction. Require high-bandwidth endpoint capability in both directions for twelve at this width. A packed transfer could preserve all twelve with a single transaction if both ends handle conversion correctly. Keep 192 kHz optional until controller DMA, duplex reservation, [explicit feedback on Windows](https://learn.microsoft.com/en-us/windows-hardware/drivers/audio/usb-2-0-audio-drivers), lost service, format alignment and hub contention pass. Refer to the [interrupted service experiment](../reports/implementation/S025-usb.json) for buffer loss. It assumes a separate controller reservoir. The FPGA queues alone cannot cover missed USB service intervals.

## Computer-facing NETWORK

See the [Phase 6 results](PHASE-6-RESULTS.md) for the tested byte interface and closed laboratory profile.

One external Gigabit Ethernet PHY serves computer audio and controller traffic. Prototype the following FPGA path. Compare a hardware switch against integrated classification for management forwarding. Both options retain real-time audio and timing in FPGA logic.

### Receiving NETWORK traffic

**Digital interface** · The planned PHY adapter hands Ethernet bytes to the MAC. Audio and management have different queues.

```mermaid
---
config:
  flowchart:
    curve: step
---
flowchart TB
    A["Gigabit PHY<br/>and adapter"] --> B["MAC and timestamps"]
    B --> C["Classify and validate"]
    C --> D["UDP PCM sequence<br/>and playout queues"]
    C --> E["Bounded queue<br/>to controller"]
    D --> F["Audio fabric"]
```

### Transmitting NETWORK traffic

**Digital interface** · The transmit scheduler must preserve the audio deadline when the controller has work pending.

```mermaid
---
config:
  flowchart:
    curve: step
---
flowchart TB
    A["Capture samples"] --> B["PCM packets<br/>with timestamps"]
    B --> C["Scheduled transmit queues"]
    D["Controller replies"] --> C
    C --> E["MAC and PHY adapter"]
```

### Address ownership and timing

Define a single address owner for ARP and IPv4 configuration. For the first model the controller supplies addresses and neighbour state. The FPGA validates Ethernet, IP and UDP type, lengths, checksums and configured stream identity. Reject unexpected fragmentation, stale epochs, out-of-window counters and bad channel counts. Deliver management to the controller through bounded queues. Reserve capacity for discovery, ARP and control under peak audio load. Quantify blocking by an already transmitting management frame.

## Computer audio contract

The implemented BP1 test profile exchanges **one 72-slot PCM frame per UDP packet** on the serving member, even for a smaller line. Keep the profile stable across a FLEX change and send zero in unavailable capture slots. Neither the 72-slot format nor 180 addressable mixer sources means 72 independent inputs and 72 outputs. One physical FLEX connector can contribute one direction. The [peer](../reference_models/pc_peer.py) can construct other packet sizes for laboratory work. The top admits only the profile below.

| Layer | Required behavior |
| --- | --- |
| Wire boundary | 125 MHz synchronous bytes, seven 55 bytes then D5, untagged Ethernet, FCS low byte first, at least 12 byte times of gap. RGMII, independent RX clock, MDIO and PHY initialization remain external. |
| IP | IPv4 IHL 5, service byte zero, DF only, nonzero TTL, protocol 17, exact length, bound source and destination pair. |
| UDP | Source and destination port 40112, 320 bytes including header, nonzero valid checksum. No fragmentation. |
| Payload bytes 0–3 | ASCII BP, version 1, direction 1 capture or 2 playback. All multibyte fields big endian. |
| Bytes 4–11 | Unsigned 32-bit session generation and low 32 bits of sample number. |
| Bytes 12–23 | Unsigned 64-bit transport tick, rate code 0/1/2 for 48/96/192 kHz, channel count 72, two-byte frame count 1. |
| Bytes 24–311 | Signed PCM24 left justified in 32 bits with a zero low byte. Index = 12 × stable block + socket − 1. Standalone capture uses block 0. In a line an output slot can contain the return image. Filter recordings using the agreed masks. |

### Host lifecycle

The following control exchange is a **required host and supervisor contract**. Ethernet audio data alone cannot grant a session or write FPGA control registers. Discovery and authentication are pending software.

1. Discover a service or enter a manual address. Obtain a versioned description containing stable unit IDs, group epoch, logical blocks, masks, clock leader, active gateway, rate, layout, cursor and generation. The controller owns addresses, neighbor resolution, session authorization, expiry and the hardware register adapter. A MAC or IP match alone is insufficient authorization.
2. Negotiate a single owner. Refuse incompatible rates, duplicate slots, graph conflicts and a second live lease. Load the fixed profile before the first tick and confirm stable group timing. Supply the synchronized session and carrier indications. Wait for gateway grant. Keep USB local to that box. The two endpoints may coexist. Select one playback path per destination.
3. Discard startup captures until the generation, clock and aligned map agree. Capture tag T refers to the previous snapshot in standalone operation or T−U in a U-unit line. Schedule playback in **device ticks**. Establish a lead while the PC return routes remain muted. Arm them at a common future frame after the queue contains contiguous data. Initial empty ticks contribute to the loss counter. Send no more than 255 ticks ahead of the current cursor. Never retransmit expired samples.
4. Track capture sequence gaps modulo 2³², compare full transport timestamps modulo 2⁶⁴ and pace playback using successive device counts. Record and play on a common device timeline. A callback driven by a separate hardware clock needs clock recovery or a qualified asynchronous resampler. Use a host capture ring independently of playback. The FPGA packetizer has one in-progress capture, an output frame register and no long recording FIFO.
5. Missing playback renders zero for that tick. Count discontinuities and rebuild the lead under mute after sustained loss. A supervisor fade on recovery is still required. A profile change drains the stream, revokes the generation, mutes the return, re-locks and starts a fresh session. Loss of service clears the playback window. Local mixing must not wait for host buffers.

| Proposed host indication | Source and action |
| --- | --- |
| BUSY / PROFILE | Session already held or mismatched rate/layout. Refuse start. |
| STALE / LINK | Generation changed, clock or lease lost. Withdraw the stream and rediscover. |
| XRUN | Missing tick or capture overrun. Insert silence, signal discontinuity and re-prime if persistent. |
| INVALID / LATE / DUPLICATE | Bad frame or rejected tag. Discard, count, retain valid queued samples. |
| CONTROL_FULL | Management traffic exceeded the safe service window. Back off, fragment at the application layer or stop streaming for maintenance. |

Read local addresses 0005–000A for missing ticks, all rejections, malformed frames, dropped control, capture overruns and arrival time in core clocks. At 000B bits 8–0 hold peak occupancy and bits 17–9 current occupancy. 000E and 000F count late and duplicate ticks. Queue-specific counters reset on loss of service. Read and aggregate them before planned release. These are internal diagnostics. No ASIO, DAW, Windows service, rate converter or actual LAN deployment has been tested.

### NETWORK playback during a handoff

**Current RTL** · The serving mixer needs continuous permission while it receives an audio packet. Management has its own queue.

```mermaid
---
config:
  flowchart:
    curve: step
---
flowchart TB
    A["First byte"] --> B["Track permission<br/>through validation"]
    B --> C["Interrupted<br/>Discard packet"]
    B --> D["Still allowed<br/>Check tag and space"]
    D --> E["Accepted sample<br/>Wait for its tick"]
```

The playback path requires a gateway grant, carrier and host session. The [receiver](../rtl/ethernet/mac_rx.v) remembers any loss of permission from the preamble through the checksum decision. The [network top](../rtl/top/betty_network.v) clears the playback queue while permission is absent, including on the write edge. An interrupted packet cannot advance the arrival timestamp. Revoking permission after a successful write clears pending playback and preserves the historical arrival timestamp.

The [Icarus and Verilator comparison](../reports/audit/network-grant-X.json) uses 72 distinct sample values per packet. Each trial starts with an unread discovery message and ends with another audio packet received under a continuous grant. At each rate code the test drops permission for a single edge or starts with permission off through that edge. It tries each of the 366 byte positions and five edges through validation, the queue write and the first edge after it.

| Per revision, three rate codes combined | W | X |
| --- | ---: | ---: |
| Interrupted first packets reaching playback | 2,214 / 2,226 | 0 / 2,226 |
| Uninterrupted first packets reaching playback | 3 / 3 | 3 / 3 |
| Clean follow-up packets reaching playback | 2,229 / 2,229 | 2,229 / 2,229 |
| Discovery messages read back intact | 2,229 / 2,229 | 2,229 / 2,229 |

The [formal check](../reports/audit/network-grant-proof-X.json) covers the receiver through its acceptance pulse after reset. The queue and PCM values are checked in simulation. The test uses 651 core clocks between ticks for all three rate codes. It does not establish rate-specific physical timing.

**A new owner still needs a fresh session generation.** The circuit sees sampled permission. It cannot recognize an owner change that leaves permission continuously high, or identify a delayed packet arriving entirely after a new grant with the same generation. The supervisor must withdraw permission, drain old traffic and change generation under the [startup rules](INTEGRATION-INTERFACE.md). The rule covers playback. It does not flush a PC recording buffer or recall samples already mixed into an output.

### Queue sizing and pacing

[Reorder and MAC results](../reports/audit/network.json) · [Host study](../reports/audit/host-model.json) · [Reproduce](../audit/network_study.py)

The original four samples held 41.67 µs at 96 kHz. The standalone MAC fixture retains that depth. The integrated FPGA now holds 256 tags, 55,296 bytes of packed PCM plus 2,048 bytes of timestamps and 32 validity bytes, before memory granularity and control. A deeper window permits a later playback deadline without delaying the local path. The 65,536-tick HDL test compared all 4,718,592 channel words, reversed arrival order and exercised rollover, replacement, duplicates and expired data. This tests the queue directly.

| Host frames | Ring per direction in KiB | Ring ms at 48 / 96 / 192 kHz | Late packets at 48 / 96 / 192 kHz |
| ---: | ---: | --- | --- |
| 32 | 9 | 0.667 / 0.333 / 0.167 | 220 / 688 / 2,650 |
| 64 | 18 | 1.333 / 0.667 / 0.333 | 69 / 510 / 2,343 |
| 128 | 36 | 2.667 / 1.333 / 0.667 | 0 / 162 / 1,742 |
| 256 | 72 | 5.333 / 2.667 / 1.333 | 0 / 0 / 494 |
| 512 | 144 | 10.667 / 5.333 / 2.667 | 0 / 0 / 0 |
| 1,024 | 288 | 21.333 / 10.667 / 5.333 | 0 / 0 / 0 |

A deterministic model launches half a ring ahead, capped at 192 samples. Each 32,768-packet trial injects ±40 µs scheduling variation and a 0.8 ms pause every 4,096 samples. It accounts for serialized transmission and assumes no further network jitter. Start host evaluation at 256 frames for 96 kHz. Size capture separately and monitor actual scheduling tails. Zero misses in this model cannot bound a PC. Six positive and negative clock errors per rate were accelerated over 86,400 one-second intervals using ideal counter feedback. At 96 kHz, +100 ppm would consume half a 512-frame buffer in 26.67 s. Pacing based on the prior second keeps the modeled count error within one second of drift. This tests an estimator with exact time references. Packet timestamps, host timer noise and interpolation quality need separate measurements. Localhost exchanged 4,096 datagrams per rate.

### Shared management

A frame at 72 slots costs 378 wire byte times including preamble, FCS and IFG. Each direction consumes 145.152, 290.304 or 580.608 Mbit/s. The controller exchanges one bounded frame through each internal byte mailbox. Allow time to finish an entire management transmission before launching it. The old 192 kHz path accepted 256-byte bodies that never fit after packet construction. A targeted test observed 12 audio packets, no control progress and a permanently occupied mailbox over twelve periods. The revised transmitter refuses bodies above 80 bytes at 192 kHz on the 72-slot profile, consumes through last and counts the event once. At 48 and 96 kHz the transmit cap is 640 bytes. A complete 80-byte body plus overhead occupies 104 byte times, 832 ns. The transmit arbiter waits for idle, gives ready audio precedence and guards the remaining slot. [The priority test](../simulation/unit/tb_priority.v) delivered 36 audio and 26 management frames with one deliberate refusal. Receive capacity is one 1,514-byte body. Excess traffic is dropped, never interpreted as register writes.

For one body per sample the controller-side copy rate would reach 12.288 / 24.576 / 15.360 MB/s per direction. Treat those as interface planning loads. Ordinary web and update traffic includes much larger frames. A real adapter needs separate queues, a negotiated bound or dedicated scheduling windows and an actual transport. Restrict bulk update sessions to stopped streams until that path is verified. This mailbox cannot promise general HTTP, discovery storms or full-size firmware transfer during a show.

## Management and supervision

Propose versioned control mailboxes with command ID, generation, application sample, payload length, checksum and completion status. Stage, validate, commit or reject. Expose read-only active configuration, fault counters, last applied generation and meter snapshots. The controller cannot write active coefficients asynchronously. Bound all accesses and keep a supervisor mute independent of management responsiveness. Validate gain and phantom state, safe analog switch sequencing, rail faults and temperature before unmuting. Transport and processor choices remain open.

### Control isolation and receive limits

[The integrated top](../rtl/top/betty_system.v) takes configuration writes on its local synchronous bus. [The packet receiver](../rtl/ethernet/mac_rx.v) has no register-write port. PCM, a completed management message and the write bus have distinct consumers. An external adapter that turned a received packet directly into register writes would invalidate this boundary.

The [receive test](../audit/receiver.v) sent 277 frames into the 72-channel module. [Icarus](../reports/audit/receiver.txt) accepted 129 audio frames and signalled 18 malformed and 129 refused records. One management frame remained available for readout. The first accepted packet is a reference, then 128 good audio frames alternate with 128 management frames while the consumer stalls. A separate oversized control record accounts for the other refusal. Tests include wrong version, kind, sequence, epoch, source, channel count, rate, frame count, first and last channel padding, fragmentation, truncation, FCS and length bounds. Several malformed BP headers carry recalculated checksums. Channel identity is positional and there is no network-supplied memory address. The earlier [network fixture](../simulation/system/tb_network.v) checks actual audio data, queue losses and recovery. This test checks classification and continued service.

The receive queue holds one management body of at most 1,514 bytes. Read access uses an 11-bit RAM index, a separate length and an explicit consume signal. The receive counter saturates on excessive length and flags an invalid frame. BP playback is restricted to a configured peer, session, epoch and delivery window. Address checks and checksums detect mismatches and corruption. Authentication, replay-resistant control and session authorization remain missing. Keep this profile on a trusted test link.

For deployment, terminate authenticated sessions in the management service. Permit monitor-only access by default. Enforce one authorized playback lease and reject stale generations. Define a typed command allowlist with exact payload size, rate limit, logical target, legal state, coefficient ranges and read/write permission. Reject unknown commands, aliases, out-of-range lengths, stale tokens and unsupported versions before issuing any bus transaction. Keep reset, clocks, firmware, FLEX acknowledgments, phantom power and physical mute under independent local authority. Queue bounded control work away from the audio deadline and count denials and overload. Verify permission revocation, interrupted updates, full queues, transport loss and restart with the actual service. An unavailable service must never imply permission to change a physical path.
