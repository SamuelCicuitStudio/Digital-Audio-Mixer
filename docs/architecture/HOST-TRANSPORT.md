# COMPUTER, HOST and NETWORK

**Design target** · Record with one computer cable and connect an accessory independently. Control the mixer through Wi-Fi or NETWORK. Keep recording when the app closes or the radio fails.

![Front panel with STATUS beside WI-FI](../../mechanical/assets/front-view.png)

## What compiles today

The [live FPGA build](../../fpga/projects/vivado/c1_live.tcl) targets 95 existing application signals and 21 proposed GPIF II signals. Its top-level simulation exercises 48 and 96 kHz and reset with stopped clocks. The [two-port simulation](../../fpga/experiments/power/tb_dual_port.v) injects samples at the digital boundaries. It checks independent stereo and multichannel capture, removal, underrun and mute. These results do not establish timing closure, USB enumeration or physical streaming.

The [FX3 engineering image](../../firmware/fx3/README.md) exercises packets, UAC2 configuration descriptors and clock handling offline. STM32 initializes a host controller. Production power limits remain zero. The simulated front Ethernet management path works while muted. Physical Ethernet, LINK and computer streaming remain unqualified. No board is released for fabrication.

## What the musician connects

| Front panel | Data role | Power role |
| --- | --- | --- |
| COMPUTER on the left | USB 3.0 device. Fall back to USB 2.0 High Speed. Target 12 inputs and 12 outputs at 48 or 96 kHz. | PD input for one mixer with an adequate source. Also accepts a charger without a DAW. |
| HOST on the right | STM32 USB 2.0 High Speed host for storage, MIDI and supported audio accessories. | Protected 5 V up to 3 A with AC and verified reserve. |
| NETWORK | Direct FPGA audio and wired control or recovery. Use NETWORK for rack audio. | No power input or output. |
| Wi-Fi | Mixer control on a phone, tablet or computer. | No audio transport. |

Use BETTY Control over Wi-Fi or NETWORK. The DAW and accessory operate independently of the control window. USB carries audio, class commands and essential transport status only. Import a session through the app or browser. Read approved firmware bundles from HOST storage.

## Two connectors and three data paths

**Proposed audio paths** · COMPUTER uses FX3. HOST uses STM32. Ethernet audio goes directly to the FPGA.

```mermaid
flowchart TB
    COMPUTER <-->|USB 3 or USB 2| FX3
    FX3 <-->|GPIF II| FPGA
    HOST <-->|USB 2| STM32
    STM32 <-->|SAI| FPGA
    NETWORK <-->|Ethernet PHY| FPGA
```

### Local and network audio

**Proposed routing** · The DAW keeps twelve capture slots while HOST records the stereo mix. Ethernet has independent audio buffers.

```mermaid
flowchart TB
    ADC --> Mixer
    ADC -->|12 local inputs| DAW[FX3 capture]
    Mixer -->|Stereo profile| DAW
    Mixer <--> Buffers <--> NETWORK
```

### Computer and HOST playback

**Proposed operation** · HOST file playback uses the return when COMPUTER is idle. Recording takes its stereo feed from MAIN.

```mermaid
flowchart TB
    Play[FX3 playback] --> Return
    Files[HOST playback] --> Return
    Return --> Mixer
    Mixer -->|Stereo MAIN| Record[HOST recording]
```

## USB power without AC

Apply the [input budget](USB-POWER.md) only on COMPUTER. A confirmed 20 V / 3 A contract targets full local operation. A 15 V / 3 A contract needs explicit limited-mode approval and a maximum of four powered FLEX positions across phantom and AUX. Other contracts hold the mixer off. HOST output and rack LINK require local AC. Revoke both on AC loss and require fresh qualification. Continuity is unproven.

## Who selects the stream

The DAW selects the local USB device or Ethernet audio. FX3 carries the 12 local channels in each direction. The STM32 may record MAIN L/R to HOST alongside the DAW. The mixer gives the computer priority over file playback on the shared return. An underrun leaves silence. Releasing COMPUTER permits the stereo HOST return. Ethernet uses separate buffers.

## Driver and supervisor contract

| Register | Meaning |
| --- | --- |
| 0x0C00 | Renew the mixer power lease. Bit 5 grants FX3 audio. AC export bit 3 requires exactly one HOST service bit 6–9 for audio, charging, storage or MIDI respectively. |
| 0x0F03 | Limited-mode acknowledgement. Verify the active masks and contract before enabling outputs. |
| 0x0F00 write | Bit 0 starts the mixer. Bit 1 requests COMPUTER audio. Bit 2 requests HOST SAI. Keep other bits clear. |
| 0x0F00 read | Bit 5 reports FX3 enabled. Bit 8 mirrors the HOST request. |
| 0x001A read | Bit 9 indicates HOST return selection, bit 8 SAI enabled, bit 7 FX3 loss, bit 6 FX3 enabled and bits 5–0 playback FIFO occupancy. |

### FPGA and clock work

Use the mixer clock as audio reference and return asynchronous feedback to the computer. Confirm GPIF timing against the selected FX3 configuration. Check the [pin contract](../../fpga/contracts/fx3.csv) through J402 and J302. The C3 MAIN drawing connects the bus to U96 on [sheet 44](../../hardware/studio/MAIN/handoff/BETTY-MAIN.pdf#page=44).

### Computer driver plan

Start with UAC2 and WASAPI. Build ASIO and Ethernet support in [BETTY Audio](../../software/BETTY-Audio/README.md). Measure real channel counts, round trip latency and clock drift with both port orientations and both USB speeds.

## Front port marking

Use COMPUTER on the left and HOST on the right. Keep both cables clear of PHONES and the level dial.

## Front STATUS lamp

Choose **Front** in the [3D viewer](../../mechanical/board-fit.html) to compare static colour samples. The [mechanical study](../../mechanical/docs/BOARD-FIT.md#status-and-w14) places one diffused 5 mm addressable RGB package beside the antenna. W14 carries 5 V, data and return directly from MAIN. There is no LED PCB. MAIN U2 PA8 at F12 drives U92 through a line with a pull-down. U92 translates to 5 V and feeds R599. J114 contacts 1, 2 and 3 carry 5 V, data and ground. Keep the GPIO low until timer/DMA, pulse widths, load and reset have been verified for the chosen LED. Place a bypass at the LED leads, insulate the unused output and secure the tail. Measure reset behaviour, RF coupling, audible interference and maximum current. A latched pixel can keep a stale colour if firmware stops. It cannot indicate electrical safety or prove phantom is off.

Proposed priority runs from top to bottom. Show the exact text in the tablet, browser and wired control views. Dim steady colours for stage use. Use a timed identification pulse only below faults, update and power warnings.

| Indication | Meaning |
| --- | --- |
| Red repeated double flash | Fault or unexpected loss of the active stream. Read the reason before re-arming. |
| Violet slow pulse | Update in progress. Keep power connected. |
| Amber pulse | Power insufficient, restricted mode or session waiting. |
| White short identifying pulses | Find this unit in a rack. End automatically. |
| Blue steady | USB audio selected. |
| Green steady | Ethernet audio active without a local computer stream. |
| Soft white steady | Local mixer ready. |

When both local and Ethernet audio are running, show the local owner on STATUS and list both in the app. A dark lamp is inconclusive. The CAD colour is illustrative. W14 uses JST B3B-ZR on MAIN. The pixel order code and active timer output remain open. The console previews the states. The [shared indicator values](../../protocol/radio_status.h) are display information only. The radio discards torn reads and stalled sequences.

## Decision gates

Verify separate CC and VBUS protection, both USB cable orientations, the FX3 boot source and DMA, continuity between CORE and MAIN, physical Ethernet, simultaneous stereo recording and DAW streaming, startup and AC loss. Verify the thermal and phantom budgets before enabling any power grant.
