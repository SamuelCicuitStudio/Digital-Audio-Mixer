# BETTY host interface references

Start with [the host transport decision and contact table](../../docs/architecture/HOST-TRANSPORT.md). All of these files are for review. None is compiled into the mixer or imported into BETTY’s production libraries.

## Schematic and driver studies

| Folder | What to open | What it can establish |
| --- | --- | --- |
| [Microsoft low latency USB](sources/windows-usb/README.md) | UAC2, ASIO, controls and shared headers | Study USB transport boundaries and the ASIO control panel. Review each upstream licence and SDK dependency separately. |
| [Microsoft driver samples](sources/windows-audio/README.md) | ACX and selected SysVAD sources | Study device lifetime, endpoints and streaming. The selections are partial. Use [the Windows plan](../../docs/architecture/WINDOWS-AUDIO.md) to track BETTY implementation. |
| [Antmicro](sources/antmicro/README.md) | [Schematic PDF](sources/antmicro/doc/thunderbolt-pcie-adapter.pdf) or [KiCad project](sources/antmicro/thunderbolt-pcie-adapter.kicad_pro) | Follow a complete JHL6340 Thunderbolt 3 design through its connector, controller and power sheets. The older controller and TPS65983B pairing cannot qualify the JHL8440. [Apache 2.0](sources/antmicro/LICENSE) |
| [Openchips](sources/openchips/main.stanza) | [ASM2464PDX interface](sources/openchips/components/Asmedia/ASM2464PDX.stanza) and [power](sources/openchips/power.stanza) | An alternative USB4-to-M.2 design in progress. Do not apply its VBUS or power assumptions to a 20 V sink. [BSD 3-Clause](sources/openchips/LICENSE) |
| [ReThunder](sources/rethunder/device/intel/JHL8440/readme.md) | Intel device catalog and available design resources | Cross-reference controller families. Data for a different package is unusable for the proposed footprint. [GPL v3](sources/rethunder/LICENSE) |
| [AMD](sources/amd-xdma/XDMA/linux-kernel) | Linux XDMA example, user interfaces and tests | Review stream packet completion, interruption and cleanup. This cannot stand in for an audio driver or a production PCI ID. Check the [license](sources/amd-xdma/XDMA/linux-kernel/LICENSE) and individual file headers before reuse. |

[Project list](projects.json) pins the repository, exact revision and included paths. The extracts preserve upstream bytes. Separate upstream CAD libraries, tools and firmware can be required to rebuild examples. Store modifications in BETTY’s own design source.

## Manufacturer and review documents

[Reference index](documents.json) lists the exact URLs. Local copies are in `third_party/host_transport/local/documents` where the server permits download. The cache is excluded from Git. Files are checked for a PDF header and trailer or a matching title or product identifier, and the inventory records the local hashes. The [source on TI’s forum](https://e2e.ti.com/cfs-file/__key/communityserver-discussions-components-files/138/TPS65988DK.pdf#page=1) is a partial customer schematic. Use U17D to cross-check the signal subset only. Intel’s approved design package, firmware, power sequence and full ball table remain outstanding.

[Griffin Creek](https://www.infineon.com/assets/row/public/documents/30/60/infineon-griffin-creek-schematics-pcbdesigndata-en.pdf#page=5) provides a second check of the sixteen interface balls. Sheets 5 through 10 show the port conditioning, router, supplies and switched sidebands. The [release notes](https://www.infineon.com/assets/row/public/documents/24/48/infineon-ez-pd-tm-pmg1-s3-griffin-creek-dock-release-notes-referencedesign-en.pdf#page=3) describe a self-powered dock. This example uses Goshen Ridge B0, which [Intel discontinued](https://cdrdv2-public.intel.com/804501/PCN118263-00.pdf). [Intel lists B1](https://www.intel.com/content/www/us/en/products/sku/189982/intel-jhl8440-thunderbolt-4-controller/ordering.html) for the current order codes. See the [front-end review](../../hardware/USB-REVIEW.md) before interpreting the example. Leave the PDFs in the local cache and retain the supplier markings.

Read the clock diagram, AP2112 pin table, TI buffers, JST and Hirose drawings beside the specific connector or power page. The common clock and GTP supplies are studies. Do not infer qualification for BETTY from an unrelated dock or from a package model.

## What is available offline

The [inventory](inventory.csv) contains 294 upstream files, 26 PDFs, twenty-four saved pages and two Apple developer reference files. The AMD PG195 PDF is version 4.1. Use the [4.2 guide](https://docs.amd.com/r/en-US/pg195-pcie-dma/Introduction) when checking the generated 4.2 IP. The AMD packaging file is UG475. For USB J1 see `local/documents/Amphenol-12401610.pdf`, the [Amphenol revision C drawing](https://cdn.amphenol-cs.com/media/wysiwyg/files/drawing/c12401610_c.pdf) obtained from the [distributor copy](https://4donline.ihs.com/images/VipMasterIC/IC/AFCI/AFCI-S-A0003980287/AFCI-S-A0006617530-1.pdf?hkey=6D3A4C79FDBF58556ACFDE234799DDF0). Page 2 gives the pad pattern and component side keepout. The drawing and catalogs cannot qualify the launch for native operation.

`Intel-Certification.html` explains the certification indicated by the port icon. The ESP-IDF 5.5.1 radio register API is in `Espressif-SDIO.html`. For PC driver development see `Linux-ALSA.html`, `Microsoft-ACX.html`, `Microsoft-DMA.html` and both `Apple-*.json` files. The USB4 compatibility specification describes which features need testing on older hosts.

**Source coverage.** `local/documents/EIO303-JHL8440.pdf` contains three pages from the [EIO303 review](https://e2e.ti.com/cfs-file/__key/communityserver-discussions-components-files/138/TPS65988DK.pdf). See sheet 5, U17D for the [16 interface balls](../../hardware/pin_contract.py). This excerpt cannot establish the remaining connections or qualify the router. The local set includes two older TI community schematics for comparison, the Hirose product page and both connector drawings. The Amphenol product page and the Satechi hub example remain unavailable. Their URLs are in [the document index](documents.json).

## Restore or check the reference set

Run from the repository root with PowerShell. Download requests are sequential. Existing upstream files with unexpected contents stop the check. No downloaded program is run.

```powershell
& ./third_party/host_transport/fetch.ps1
& ./third_party/host_transport/fetch.ps1 -Offline
& ./third_party/host_transport/verify.ps1
```

The offline blob check uses the local cached Git trees. For a fresh clone use the tracked inventory for offline file verification. Large supplier files remain separate from source distributions. Read each upstream license before redistribution.
