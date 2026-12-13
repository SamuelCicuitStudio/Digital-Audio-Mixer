# Digital Audio Mixer

Digital Audio Mixer is an open-source project to build a lightweight mixer for sound engineers running live events. The design calls for one box that works freestanding or in a rack. The engineer controls the audience and stage mixes from a phone or computer and records separate tracks over USB.

**Current stage — concept and requirements.** The handbook and design proposals are available now. There are no buildable hardware files, firmware releases or measured results yet.

[Engineering handbook](docs/README.md) · [Current progress](docs/progress/STATUS.md) · [Roadmap](docs/ROADMAP.md) · [Development log](docs/progress/SESSION-LOG.md)

## The mixer at an event

[![Example mixer front and rear panels in rack and freestanding configurations](docs/architecture/mixer-panels.svg)](docs/architecture/PRODUCT-CONCEPT.md)

The [product concept](docs/architecture/PRODUCT-CONCEPT.md) follows one show from microphone to loudspeaker. The socket counts, layout and 24 V supply in the drawing are examples for review.

## Follow the signal

In the proposed design, each microphone feeds a preamplifier and an audio converter. A local processing engine mixes those signals for the main speakers and the musicians’ in-ear monitors. An engineer can listen to a single microphone on a phone while everyone else keeps hearing their own mix. Separate paths handle USB recording and playback and remote control over Ethernet or Wi-Fi.

| What would you like to know? | Start here |
| --- | --- |
| How do the enclosure, boards, firmware and applications fit together? | [From design to a finished unit](PROJECT.md#from-design-to-a-finished-unit) |
| How do the microphones, mixer, computer and phone connect? | [Connection drawing and example patch list](docs/architecture/PRODUCT-CONCEPT.md#at-the-event) |
| Can two boxes appear as one mixer on the PC? | [Proposed Ethernet chain and combined audio interface](docs/architecture/LINKED-MIXERS.md) |
| Where does the hotspot antenna go in a rack? | [Antenna placement and coverage checks](docs/architecture/PRODUCT-CONCEPT.md#hotspot-antenna) |
| How would the box get power? | [Power distribution](docs/architecture/PRODUCT-CONCEPT.md#where-the-power-goes) and [load estimate](docs/research/POWER.md) |
| What happens inside the mixer? | [System diagram](PROJECT.md#3-architectural-concept) |
| What happens to live audio if USB or Wi-Fi stalls? | [Audio engine and interface design](docs/architecture/SYSTEM.md) |
| How much delay might a musician hear? | [Local latency estimate and measurement plan](docs/architecture/LATENCY-BUDGET.md) |
| Which features are confirmed and which are proposals? | [Product requirements](docs/REQUIREMENTS.md) |
| What will count as evidence that the design works? | [Verification plan](docs/validation/TEST-PLAN.md) |

## Follow development

The [status page](docs/progress/STATUS.md) summarizes the latest work and the next design question. The [development log](docs/progress/SESSION-LOG.md) records how the project has changed over time. The project is sharing progress publicly and is not seeking outside contributions at this stage.

## License

© 2026 Samuel Tshibangu. You may study, modify, share and use the project's original work, including commercially. You may build and sell boards, kits and finished mixers. The project licenses let you keep your modifications private.

| Material | License | When distributing |
| --- | --- | --- |
| Industrial design, enclosure CAD, mechanical drawings, schematics, PCB layouts, manufacturing files and FPGA designs | [CERN-OHL-P 2.0](LICENSES/CERN-OHL-P-2.0.txt) | Keep applicable notices. Date and describe changes to shared design files. Give product recipients access to applicable notices. |
| Firmware, drivers, applications, services and build tools | [MIT](LICENSES/MIT.txt) | Include the copyright and permission notices with copies or substantial portions. |
| Handbook, research, manuals and explanatory diagrams | [CC BY 4.0](LICENSES/CC-BY-4.0.txt) | Credit the author, link to the source and license, and indicate changes. |

See the [license guide](LICENSE) for scope. A finished unit can include parts under several licenses. Third-party components and materials keep their own terms.

Example credit for a translated chapter

> Translated from [Digital Audio Mixer](https://github.com/SamuelCicuitStudio/Digital-Audio-Mixer) © 2026 Samuel Tshibangu, licensed under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/).
