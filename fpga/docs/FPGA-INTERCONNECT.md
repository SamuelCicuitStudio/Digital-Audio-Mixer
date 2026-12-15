# BETTY connections in the current FPGA

[Verilog top level](../rtl/top/betty_system.v) · [Port list](../contracts/betty-system-v0.1.json) · [Simulation results](PHASE-7-RESULTS.md) · [Board study](PHASE-9-RESULTS.md)

**The front NETWORK port has an Ethernet MAC in the FPGA. The two rear LINK ports have their own BETTY protocol.** All three use RJ45 sockets in the enclosure design. Only NETWORK is for a computer or LAN switch.

The MAC builds and checks Ethernet frames. A PHY is the chip that sends and receives the electrical signals on the cable. The current FPGA stops at a byte interface. Connecting an Ethernet PHY still requires an FPGA adapter for the PHY signals and clocks.

## Where each cable goes

In these diagrams, solid green boxes show logic in [revision T](../reports/implementation/S028T-regression.json). Dashed amber boxes mark missing interfaces. Grey boxes show equipment or connections outside the FPGA. Arrows show data flow, independent of physical pin count.

```mermaid
flowchart LR
    pc["Front NETWORK<br/>PC or switch"] <--> phy["Ethernet PHY<br/>and magnetics"]
    phy <--> na["PHY interface<br/>and clock crossing"]
    na <-->|Ethernet bytes| net["betty_network<br/>MAC and UDP audio"]
    prev["Rear LINK A<br/>Previous box B"] <--> la["LINK A<br/>physical adapter"]
    next["Rear LINK B<br/>Next box A"] <--> lb["LINK B<br/>physical adapter"]
    la <-->|A records| grp["system_group<br/>BETTY-Link and grant"]
    lb <-->|B records| grp
    usb["Front USB-C<br/>PC"] <--> dev["External USB<br/>device controller"]
    dev <-->|Local TDM| u["audio_bridge<br/>controller"]
    sup["External<br/>supervisor"] <--> bridge["Controller<br/>bus adapter"]
    bridge <-->|Management| net
    bridge <-->|Settings| reg["Registers<br/>and status"]
    classDef core fill:#d6f7ec,stroke:#08765c,color:#073e32,stroke-width:2px
    classDef gap fill:#fff1cf,stroke:#ad6604,color:#633807,stroke-dasharray:5 3,stroke-width:2px
    classDef ext fill:#e8eef5,stroke:#68798e,color:#182636
    class net,grp,u,reg core
    class na,la,lb,bridge gap
    class pc,phy,prev,next,usb,dev,sup ext
```

The USB controller and supervisor are roles. One MCU could perform both. The FPGA only sees local audio, management bytes and register transactions. NETWORK audio goes straight to the FPGA without passing through the MCU. No Wi-Fi or web server is implemented here.

**Can we wire a Gigabit PHY to this build today?** No. The [MAC receiver](../rtl/ethernet/mac_rx.v) and [transmitter](../rtl/ethernet/mac_tx.v) each move one byte per core clock. At the 125 MHz target that represents 1 Gbit/s in each direction. Both use the same internal clock in simulation. The top has no PHY receive clock, forwarded transmit clock, RGMII data pins, MDC or MDIO. The [16 positions per port](PHASE-9-RESULTS.md#bank-capacity) are a space reservation. No physical pins are assigned.

**Do we need three Ethernet PHYs?** Only if the rear links also use Ethernet physical interfaces. The [LINK protocol](BETTY-LINK-PROTOCOL.md) leaves that choice open. The front MAC never forwards ordinary LAN frames to the rear sockets.

See the [twelve-channel simulation](FPGA-INTERFACES.md#local-usb-admission) for the local recording and playback checks. The [gateway example](#example-with-the-pc-on-the-middle-box) shows both PC connections in a chain.

## How audio moves inside one BETTY

```mermaid
flowchart TB
    adc["ADC data<br/>adc_in"] --> raw["FLEX inputs<br/>and mask"]
    raw -->|Local inputs| mix["system_mixer<br/>Mono strips and routing"]
    raw -->|Local capture| usb["USB audio bridge"]
    usb -->|Local playback| mix
    raw -->|Local contribution| grp["system_group<br/>LINK A and B"]
    raw -->|Standalone| sel["Capture mux"]
    grp -->|Aligned group| sel
    sel --> net["betty_network<br/>NETWORK audio"]
    net -->|Playback| mix
    net -->|Reserved return slots| grp
    grp -->|Aligned slots| mix
    mix --> out["dac_out<br/>FLEX and Main L/R"]
    classDef core fill:#d6f7ec,stroke:#08765c,color:#073e32,stroke-width:2px
    classDef ext fill:#e8eef5,stroke:#68798e,color:#182636
    class raw,mix,usb,grp,sel,net core
    class adc,out ext
```

One converter bridge handles both ADC and DAC data. Capture branches off before channel processing. Changing a fader or EQ does not change those recorded samples. Each box currently computes its own Main L/R. A single processed Main bus for the whole chain remains [open](PHASE-7-RESULTS.md).

| Interface at [`betty_system`](../rtl/top/betty_system.v) | What the present logic exchanges |
| --- | --- |
| Front NETWORK | `rx_data[7:0]` with `rx_valid` and `tx_data[7:0]` with `tx_valid`. Includes preamble and frame checksum. The [test profile](PHASE-6-RESULTS.md) carries audio over IPv4/UDP port 40112. |
| Rear LINK A and B | Each of `link_in` and `link_out` contains A in bits 10–0 and B in bits 21–11. Each 11-bit group carries valid, first, last and eight data bits. [Forwarding](../rtl/betty_link/management/system_group.v) runs A to B and B to A. [Gateway grants](../rtl/betty_link/management/gateway.v) share those lanes. |
| Local USB audio | `usb_in[1:0]` takes playback from the controller. `usb_out[1:0]` sends capture to it. `usb_clk` and `usb_fs` are inputs. Two TDM8 lanes each way carry 12 local positions. Capture pads four spare slots with zero. No USB packets or D+/D− signals reach this [bridge](../rtl/audio_interfaces/audio_bridge.v). |
| Converters | `adc_in[1:0]` and `dac_out[1:0]` share `adc_clk` and `adc_fs`. FLEX slots 1–12 are direction gated. DAC slots 13 and 14 carry fixed Main L/R. |
| Controller | `wr`, `addr`, `data` and `status` access the [registers](INTEGRATION-INTERFACE.md). The separate management byte streams carry one short frame per direction. The [mailbox](PHASE-6-RESULTS.md#scheduling-and-management) accepts 60–256 byte bodies with an 80-byte transmit ceiling in the 72-slot, 192 kHz test. A physical MCU bus, web server and update service are outside this build. |

## Example with the PC on the middle box

```mermaid
flowchart TB
    pc["Computer"]
    pc <-->|NETWORK · group audio| b["BETTY 02<br/>Granted gateway"]
    pc <-->|USB · local audio only| b
    a["BETTY 01"] <-->|LINK B to A| b
    b <-->|LINK B to A| c["BETTY 03"]
    classDef ext fill:#e8eef5,stroke:#68798e,color:#182636
    class pc,a,b,c ext
```

With the group running, a valid PC session and the grant active, BETTY 02 collects aligned slots from both neighbours and itself. The integrated NETWORK frame has **72 positions** for up to six units of twelve. With all three boxes set to eight inputs and four outputs, the PC can receive **24 physical inputs over NETWORK**. Over USB it gets **only the eight local inputs on BETTY 02** within a fixed 12-position capture. The other four USB capture slots are silent. USB audio stays disabled on 01 and 03.

The [gateway test bench](../simulation/system/tb_gateway.v) models link and session state. The integrated FPGA takes both as inputs, `network_up` and `host_session`. The FPGA arbitrates who serves the computer. Detecting the cable and establishing the host session still require external logic. The simulation does not test physical cables, USB enumeration or a network driver.
