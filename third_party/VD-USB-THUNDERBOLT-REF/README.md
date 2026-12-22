# Infineon Thunderbolt reference designs

Start with the [Infineon design collection](https://www.infineon.com/evaluation-board/VD-USB-THUNDERBOLT-REF). Five board packages contain 97 schematic pages in total. The PDFs carry confidentiality markings. Keep the original downloads and extracted drawings private.

**USB-powered operation** · In [Infineon’s reply about Titan Ridge and CCG5C](https://community.infineon.com/t5/EZ-PD-USB-Type-C/PD-firmware-for-Thunderbolt-NVM-and-bus-powered-device/td-p/342165), the configuration utility could not turn the self-powered firmware into a bus-powered image. That case concerns JHL7440. It gives no evidence for the proposed ASM2464PDX pairing or the JHL8440 revision in production. The original discussion is linked here because the supplier portal declined the offline download.

## Restore the encrypted backup

[BETTY-Infineon.7z](BETTY-Infineon.7z) contains 28 files including ten original ZIPs, sixteen PDFs, the supplier page and a file inventory. It uses [7-Zip AES-256](https://www.7-zip.org/7z.html) with encrypted filenames. The recovery key is held separately by the project owner. Keep a second copy of the key in a password manager or offline storage.

1. Compare the result of `Get-FileHash .\BETTY-Infineon.7z -Algorithm SHA256` with `d3b56bd87a840ee988b6cc6dccae501b1a94235179845973b6c67830435a1fa9`.
2. Open the archive in 7-Zip. Enter the key at the password prompt. Extract into an empty directory first. Preserve any newer local downloads.
3. Open `schematics/Gatkex-Creek.pdf`. The original ZIPs, local index and extracted drawings share the same directory structure as this folder. Keep all unencrypted files and the recovery key outside Git.

## Which drawing to open

| Local PDF under `schematics/` | Useful pages | Relevance to BETTY |
| --- | --- | --- |
| **Gatkex-Creek.pdf** · rev 4.45 | 4–6 for the router, 7 for Type-C, 8 for the slot, 9–11 for USB 2.0 and PD | Best match. A single PCIe lane reaches a slot with a common reference clock and a dedicated reset. The drawing shows a powered four-port evaluation board using early Goshen Ridge silicon. |
| **Gargoyle-Creek.pdf** · rev 2.1 | 5–7, 10–11 and 14–15 | Direct connection to an onboard Foxville Ethernet endpoint. Check the drawing by archive name and revision because some title blocks say Godzilla. |
| Giant-Creek.pdf · rev 1.1 | 4–6, 9–11 | Useful module partition and hub example. The edge connector uses a custom pinout. Check page 11 before interpreting the M.2 shape. |
| Godzilla-Creek.pdf · rev 1.2 | 5–8, 10–13 | Earlier router revision, port switching, hub and power paths. |
| Gorilla-Creek.pdf · rev 1.1 | 4–11 | Separate hub, PD, router supplies and source switches. |

The additional Apex, Tahini, Tapex and Tortilla Build 259 ZIPs describe self-powered docks. Their PDFs are firmware release notes under `release-notes/`. The Billboard Build 246 archive contains device firmware only. The local `related/` directory holds the [PMG1-S3 dock SDK guide](https://www.infineon.com/assets/row/public/documents/30/44/infineon-ez-pd-tm-pmg1s3-dock-sdk-user-guide-usermanual-en.pdf) and [VCONN application note](https://www.infineon.com/assets/row/public/documents/24/42/infineon-hardware-design-guidelines-for-ez-pd-pmg1-s3-ez-pd-ccg8-in-tbt-certifications-for-vconn-source-applicationnotes-en.pdf). These cover other controller families.

The original archive names end in `-referencedesign-en.zip`. The local `schematics/archive-members.csv` records the name, size and SHA-256 digest of every file inside them. Each extracted PDF matches its original archive member. The [Griffin Creek schematic](https://www.infineon.com/assets/row/public/documents/30/60/infineon-griffin-creek-schematics-pcbdesigndata-en.pdf) and [release notes](https://www.infineon.com/assets/row/public/documents/24/48/infineon-ez-pd-tm-pmg1-s3-griffin-creek-dock-release-notes-referencedesign-en.pdf) are already in the local host transport cache.

## What the parts and firmware cover

* Gatkex uses a CYPD5235-96BZXI. The local CCG5 datasheet covers this part. CCG4, CCG5C and CMG1 address different parts or cable functions.
* Gatkex includes CCG5 and CY7C65219 dock management images. The reviewed packages include no separately identified BETTY-compatible Intel router NVM image. Do not load the dock images onto BETTY. The port count, board wiring, PD role, startup sequence and power limits differ.
* For an Intel implementation, obtain a production stepping schematic and land pattern, router image or supported configuration process, and matching PD firmware release notes. [Infineon describes the Thunderbolt Device Configuration Utility](https://community.infineon.com/t5/EZ-PD-USB-Type-C/What-is-the-quot-Thunderbolt-device-configuration-utility-quot/td-p/119318) for CCG5 customization. Confirm availability and version with the supplier.
* For a USB-powered example, [Infineon points to Intel for Toffee Creek](https://community.infineon.com/t5/EZ-PD-USB-Type-C/PD-firmware-for-Thunderbolt-NVM-and-bus-powered-device/td-p/342165). That design concerns Titan Ridge. Its firmware cannot qualify Goshen Ridge or ASMedia.

For BETTY, review the reference clock direction, USB 2.0 ownership and firmware version together before changing the board.
