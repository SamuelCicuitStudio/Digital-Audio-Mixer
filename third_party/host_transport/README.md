# BETTY host interface references

Start with [the host transport decision and contact table](../../docs/architecture/HOST-TRANSPORT.md). All of these files are for review. None is compiled into the mixer or imported into BETTY’s production libraries.

## Controller selection

The [Openchips v2 source](../ASM2464PDX_v2/main.stanza) and [a-little-wifi KiCad study](https://github.com/a-little-wifi/ASM2464PD-test/tree/35a5ef7008b2bfee73c337c96b3437d4665330be) are both pinned in [projects.json](projects.json). The former adds 29 files to the inventory. The latter has no license file at the reviewed revision. Its 16 files restore locally to `third_party/ASM2464PD-test` with `fetch.ps1 -ProjectsOnly` and are checked by `fetch.ps1 -Offline`. Read [the comparison](../../hardware/ASMEDIA-COMPARISON.md) before using either design.

The [ASM2464PDX manufacturer page](https://www.asmedia.com.tw/product/bDFzXa0ip1YI7Wj1/C64ZX59yu4sY1GW5.html) and [family comparison](https://www.asmedia.com.tw/products-list/d8cyq6FXzaUH8XJa/C64ZX59yu4sY1GW5.html) describe the selected bridge for the next front board. See [the interface decision](../../hardware/USB-REVIEW.md) for the unverified signals. The [ADT-Link UT4G](https://www.adt.link/product/UT4G.html) is a peripheral example. The [Amphenol drawing](https://www.codico.com/de/mpattachment/file/download/id/1134/#page=2) and [2014 TI connector](https://www.ti.com/lit/ug/tidu360/tidu360.pdf?ts=1797827009407#page=11) illustrate two different limits on reuse. The former calls for a thinner board and the latter uses the earlier Thunderbolt connector. All five references are in the local document cache. The [Intel developer portal](https://www.thunderbolttechnology.net/developer-application), JHL9440 ordering information and TI port policy features are also indexed.

## MAIN shared I²C bus

See the [address and startup review](../../hardware/MAIN-POWER-REVIEW.md#i2c1-addresses-and-usb-startup). Use the [TPS25751 pin tables](https://www.ti.com/lit/ds/symlink/tps25751.pdf#page=43) together with the [TPS25751 controller manual](https://www.ti.com/lit/ug/slvucr8b/slvucr8b.pdf#page=92) for U5. Compare the [TCA9535 address table](https://www.ti.com/lit/ds/symlink/tca9535.pdf#page=23) against U82, U83 and U84. For U40 compare [LMK03328 table 8-8](https://www.ti.com/lit/ds/symlink/lmk03328.pdf#page=53) and [the evaluation guide](https://www.ti.com/lit/ug/snau184/snau184.pdf#page=12). The four additional local PDFs are `TI-TPS25751-TRM.pdf`, `TI-TCA9535.pdf`, `TI-LMK03328.pdf` and `TI-LMK03328-EVM.pdf`. These documents establish C1 addresses and negotiation limits. Matching ASMedia firmware remains an independent requirement.

## Ethernet clock and reset

For MAIN pages 44–46 use [TI SNLS484J](https://www.ti.com/lit/ds/symlink/dp83867ir.pdf#page=42), [AMD DS181 table 3](https://docs.amd.com/api/khub/documents/iAkxxTOk96ANLJqYf2hgrQ/content#page=3) and the [ECS oscillator drawing](https://ecsxtal.com/store/pdf/ECS-2520MV.pdf). The local copies are `TI-DP83867IR.pdf`, `AMD-DS181.pdf` and `ECS-2520MV.pdf`. The Yageo resistor sheets cover the selected RX and interrupt parts and TI's nominal divider for comparison. Check the [calculated bias limits](../../hardware/REVIEW.md#ethernet-startup) before substituting parts.

## Schematic and driver studies

| Folder | What to open | What it can establish |
| --- | --- | --- |
| [Microsoft low latency USB](sources/windows-usb/README.md) | UAC2, ASIO, controls and shared headers | Study USB transport boundaries and the ASIO control panel. Review each upstream licence and SDK dependency separately. |
| [Microsoft driver samples](sources/windows-audio/README.md) | ACX and selected SysVAD sources | Study device lifetime, endpoints and streaming. The selections are partial. Use [the Windows plan](../../docs/architecture/WINDOWS-AUDIO.md) to track BETTY implementation. |
| [Antmicro](../thunderbolt-pcie-adapter/README.md) | [Schematic PDF](../thunderbolt-pcie-adapter/doc/thunderbolt-pcie-adapter.pdf) or [KiCad project](../thunderbolt-pcie-adapter/thunderbolt-pcie-adapter.kicad_pro) | Follow a complete JHL6340 Thunderbolt 3 design through its connector, controller and power sheets. The full 135-file snapshot includes the PCB with embedded footprints. The separate library referenced by fp-lib-table is absent. [Intel has discontinued the JHL6340](https://www.intel.com/content/www/us/en/products/sku/94032/intel-jhl6340-thunderbolt-3-controller/specifications.html). No flash images are included. [Apache 2.0](../thunderbolt-pcie-adapter/LICENSE) |
| [Openchips](../JITx-ASM2464PDX_design/main.stanza) | [ASM2464PDX interface](../JITx-ASM2464PDX_design/components/Asmedia/ASM2464PDX.stanza) and [power](../JITx-ASM2464PDX_design/power.stanza) | The full local snapshot has 74 files. Open the [editable startup study](../ASM2464PDX-KiCad/README.md) beside main.stanza. The JITX design is in progress. The JLCPCB spreadsheet describes the PD variant. Do not apply its VBUS or power assumptions to a 20 V sink. [BSD 3-Clause](../JITx-ASM2464PDX_design/LICENSE) |
| [ReThunder](../ReThunder/readme.md) | [PDX document list](../ReThunder/device/asmedia/asm2464pdx/Docs/ASM2464PDX_Docs.json) and Intel catalog | The 21-file snapshot includes EAGLE libraries and an unverified JHL9480 pin table. The PDX schematic and datasheet entries point to an external server that did not resolve during review. [GPL v3](../ReThunder/LICENSE) |
| [AMD](sources/amd-xdma/XDMA/linux-kernel) | Linux XDMA example, user interfaces and tests | Review stream packet completion, interruption and cleanup. This cannot stand in for an audio driver or a production PCI ID. Check the [license](sources/amd-xdma/XDMA/linux-kernel/LICENSE) and individual file headers before reuse. |

[Infineon design index](../VD-USB-THUNDERBOLT-REF/README.md) covers the local PCIe and power schematics, firmware families and configuration gaps. Start with Gatkex and Gargoyle.

[Project list](projects.json) pins the repository, exact revision and included paths. The extracts preserve upstream bytes. Separate upstream CAD libraries, tools and firmware can be required to rebuild examples. Store modifications in BETTY’s own design source.

## Manufacturer and review documents

[Reference index](documents.json) lists the exact URLs. Local copies are in `third_party/host_transport/local/documents` where the server permits download. The cache is excluded from Git. Files are checked for a PDF header and trailer or a matching title or product identifier, and the inventory records the local hashes. The [source on TI’s forum](https://e2e.ti.com/cfs-file/__key/communityserver-discussions-components-files/138/TPS65988DK.pdf#page=1) is a partial customer schematic. Use U17D to cross-check the signal subset only. Intel’s approved design package, firmware, power sequence and full ball table remain outstanding.

[Griffin Creek](https://www.infineon.com/assets/row/public/documents/30/60/infineon-griffin-creek-schematics-pcbdesigndata-en.pdf#page=5) provides a second check of the sixteen interface balls. Sheets 5 through 10 show the port conditioning, router, supplies and switched sidebands. The [release notes](https://www.infineon.com/assets/row/public/documents/24/48/infineon-ez-pd-tm-pmg1-s3-griffin-creek-dock-release-notes-referencedesign-en.pdf#page=3) describe a self-powered dock. This example uses Goshen Ridge B0, which [Intel discontinued](https://cdrdv2-public.intel.com/804501/PCN118263-00.pdf). [Intel lists B1](https://www.intel.com/content/www/us/en/products/sku/189982/intel-jhl8440-thunderbolt-4-controller/ordering.html) for the current order codes. See the [front-end review](../../hardware/USB-REVIEW.md) before interpreting the example. Leave the PDFs in the local cache and retain the supplier markings.

Read the clock diagram, AP2112 pin table, TI buffers, JST and Hirose drawings beside the specific connector or power page. The common clock and GTP supplies are studies. Do not infer qualification for BETTY from an unrelated dock or from a package model.

## What is available offline

The [inventory](inventory.csv) covers 471 upstream files, 57 PDFs, 30 saved pages and two Apple developer reference files. The AMD PG195 PDF is version 4.1. Use the [4.2 guide](https://docs.amd.com/r/en-US/pg195-pcie-dma/Introduction) when checking the generated 4.2 IP. For U5 and U86 see `TI-TPS25751.pdf` §6.4, `Panasonic-FR.pdf`, `Yageo-CC0603JRNPO9BN331.pdf` and `TRACO-TSR3.pdf` alongside the [MAIN capacitor review](../../hardware/MAIN-POWER-REVIEW.md#usb-controller-capacitance). For U91 input limits consult `TI-TPS2663.pdf`, sections 6.5 and 8.3.7.1. See [AMD UG472, pages 39 and 45](https://docs.amd.com/api/khub/documents/1kFbRqzm2fhwGy~cLQG2yA/content#page=39) for the 7-series BUFGCTRL switching behavior in the generated PCIe clock tree. The AMD packaging file is UG475. Also see `AMD-UG470.pdf` for FPGA configuration and `ST-AN5935.pdf` alongside `ST-H7S3.pdf` for the STM32 LDO supply and decoupling. For USB J1 see `local/documents/Amphenol-12401610.pdf`, the [Amphenol revision C drawing](https://cdn.amphenol-cs.com/media/wysiwyg/files/drawing/c12401610_c.pdf) obtained from the [distributor copy](https://4donline.ihs.com/images/VipMasterIC/IC/AFCI/AFCI-S-A0003980287/AFCI-S-A0006617530-1.pdf?hkey=6D3A4C79FDBF58556ACFDE234799DDF0). Page 2 gives the pad pattern and component side keepout. The drawing and catalogs cannot qualify the launch for native operation.

`Intel-Certification.html` explains the certification indicated by the port icon. The ESP-IDF 5.5.1 radio register API is in `Espressif-SDIO.html`. For PC driver development see `Linux-ALSA.html`, `Microsoft-ACX.html`, `Microsoft-DMA.html` and both `Apple-*.json` files. The USB4 compatibility specification describes which features need testing on older hosts.

**Source coverage.** `local/documents/EIO303-JHL8440.pdf` contains three pages from the [EIO303 review](https://e2e.ti.com/cfs-file/__key/communityserver-discussions-components-files/138/TPS65988DK.pdf). See sheet 5, U17D for the [16 interface balls](../../hardware/pin_contract.py). This excerpt cannot establish the remaining connections or qualify the router. The local set includes two older TI community schematics for comparison, the Hirose product page and both connector drawings. The Amphenol product page and the Satechi hub example remain unavailable. Their URLs are in [the document index](documents.json).

## Restore or check the reference set

Run from the repository root with PowerShell. Download requests are sequential. Existing upstream files with unexpected contents stop the check. No downloaded program is run.

```powershell
& ./third_party/host_transport/fetch.ps1
& ./third_party/host_transport/fetch.ps1 -Offline
& ./third_party/host_transport/verify.ps1
```

The offline blob check uses the local cached Git trees and also verifies 31 upstream Openchips parts-cache entries. Restore these local-only entries with `-ProjectsOnly` after cloning. For a fresh clone use the tracked inventory for offline file verification. Large supplier files remain separate from source distributions. Read each upstream license before redistribution.
