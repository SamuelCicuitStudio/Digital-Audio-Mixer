# External references

## Host interface and board references

[USB, Thunderbolt and PCIe](host_transport/README.md) covers the working references, local document cache and reuse conditions for MAIN and USB. Upstream designs remain outside the build.

The [Windows development cache](windows_development/README.md) holds the WDK, C++ SDK and their checksums. [Windows host tests](../software/BETTY-Audio/README.md) use the shared frame contract.

## Live sound and DSP

Start with the [live mixer reference guide](live_audio/README.md). It maps the published source extracts to the practical questions for BETTY, records the license boundaries and explains how to restore the wider study set. All references remain outside the production build.

## USB3-PIPE

[Browse the local copy](usb3_pipe/README.md) · [Upstream revision](https://github.com/enjoy-digital/usb3_pipe/tree/37b8a891809b4fc8619ed3d7469d7c3a659fee92) · [BSD 2-Clause license](usb3_pipe/LICENSE)

This directory contains an unchanged source snapshot of EnjoyDigital's USB3-PIPE at commit `37b8a891809b4fc8619ed3d7469d7c3a659fee92`. BETTY uses SHA-256 Git objects and the upstream repository uses SHA-1. The snapshot keeps the files available in an ordinary clone without a submodule.

The snapshot is for evaluating a possible FPGA USB device. It is outside the BETTY build and test manifests. No upstream board example or constraint file applies to BETTY. The current [USB design](../docs/decisions/ADR-004.md) continues to use a local USB controller.

## LiteEth

[Browse the local copy](liteeth/README.md) · [Upstream revision](https://github.com/enjoy-digital/liteeth/tree/2530a2e31fcf79269d2abed1b3888d3ab5413b3a) · [License](liteeth/LICENSE)

The snapshot preserves all 437 upstream files at `2530a2e31fcf79269d2abed1b3888d3ab5413b3a`, including their Git executable modes. It stays outside BETTY's build and test manifests. The following notes describe possible uses. No interface has been switched to LiteEth.

| BETTY interface | Relevant LiteEth source | What stays on the board |
| --- | --- | --- |
| Front NETWORK over Gigabit copper | [7-series RGMII](liteeth/liteeth/phy/parallel/rgmii/s7.py) and [MDIO](liteeth/liteeth/phy/common.py) | One 1000BASE-T PHY between the FPGA and the jack with magnetics |
| Rear LINK A and LINK B over Gigabit copper | Same digital interfaces, plus separate BETTY framing, validity and clock handling | Two additional copper PHY channels for simultaneous links |
| Alternative optical LINK study | [Artix-7 1000BASE-X](liteeth/liteeth/phy/serial/basex/wrappers/a7_gtp.py) at 1.25 Gbit/s per lane | Two available GTP lanes, suitable reference clocks and optical SFP modules. This changes the rear connectors and cabling. |

The [LiteEth manual](liteeth/doc/manual/03_phy_interfaces.md) separates RGMII logic from the analog signal processing for twisted pair. The [direct 10BASE-T example](liteeth/liteeth/phy/serial/baset.py) is experimental, half duplex and lacks IEEE 802.3 compliance. A single 325-byte BETTY audio record per sample at 48 kHz already needs 124.8 Mbit/s in one direction before outer framing. A [copper SFP](liteeth/doc/manual/02_ethernet_primer.md) moves the PHY into the module.

**Timing check before reuse.** LiteEth's 7-series wrapper defaults to a 2 ns TX clock shift and a 2 ns RX data delay. The [BETTY prototype](../fpga/docs/FPGA-INTERCONNECT.md#the-16-fpga-connections-to-the-front-phy) proposes internal delays in the TI PHY. Budget skew once per direction and verify clock, data and control timing together. Also recheck loss of the receive clock, clock-domain crossings and the [LINK latency budget](../fpga/docs/FPGA-INTERCONNECT.md#can-the-rear-phys-meet-the-link-deadline). The wrapper derives its transmit clocks from the received clock.
