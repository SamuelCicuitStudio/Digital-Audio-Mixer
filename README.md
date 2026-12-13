# Digital Audio Mixer

An open-source live mixer and a pocket wireless receiver for sound engineers. Patch the stage at the rack, walk the room with a phone and listen to a chosen microphone through the receiver. The audience keeps hearing the main mix.

[![Concept image of the mixer, screen-free receiver and receiver with a small display](docs/architecture/visuals/14-family.png)](docs/architecture/PRODUCT-CONCEPT.md)

**Product concept** · The images show design proposals. The project has no buildable hardware, released firmware or measured performance yet.

[Product guide](docs/architecture/PRODUCT-CONCEPT.md) · [All images](docs/architecture/visuals/README.md) · [Engineering handbook](docs/README.md) · [Roadmap](docs/ROADMAP.md) · [Status](docs/progress/STATUS.md) · [Development log](docs/progress/SESSION-LOG.md)

## Patch the stage from the front

[![Front with twelve combo inputs, twelve AUX outputs, two Main outputs, status display and headphone jack](docs/architecture/visuals/01-hero.png)](docs/architecture/visuals/02-front.svg)

All 26 analog connections face the engineer. Plug microphones or 6.35 mm line leads into the twelve combo sockets on the left. The twelve male AUX outputs and Main L/R pair sit on the right, beside the status display and Main headphone jack. Channel meters live in software.

[![Rear with USB, control LAN, expansion links, antennas and power](docs/architecture/visuals/03-equipment.png)](docs/architecture/visuals/03-rear.svg)

Leave the computer, fader controller, network, expansion and power cables connected at the rear while changing stage cables at the front. Both sides are clear for ventilation.

[![Full-width mixer bolted into a touring rack](docs/architecture/visuals/23-installed.png)](docs/architecture/PRODUCT-CONCEPT.md#freestanding-and-rack-use)

The proposed 19-inch 2U enclosure has removable ears for table use. Link up to **six identical mixers** for 72 physical inputs, 72 AUX outputs and 12 Main outputs. One USB-C cable connects the group to a computer. Simultaneous capacity and the proposed 96 × 96 recording interface still need testing.

## What the engineer hears

| Listening point | Audio |
| --- | --- |
| Mixer MAIN headphone jack | Main L/R only |
| Phone or computer monitor playback | Main L/R only |
| Wired headphones on the dedicated wireless receiver | The app selects an input, AUX, Main L/R or personal mix for that receiver. |

[![An engineer adjusts the phone app with headphones plugged into the belt receiver](docs/architecture/visuals/15-engineer.png)](docs/architecture/PRODUCT-CONCEPT.md#monitoring)

The receiver has local volume, mute and radio range controls. The phone chooses the source. Headphone audio travels directly from the mixer to the receiver.

| What would you like to know? | Start here |
| --- | --- |
| How do the enclosure, boards, firmware and applications fit together? | [From design to a finished unit](PROJECT.md#from-design-to-a-finished-unit) |
| How do the microphones, mixer, computer and phone connect? | [Connection drawing and example patch list](docs/architecture/PRODUCT-CONCEPT.md#at-the-event) |
| How does the PC see a group of mixers? | [Expansion links and combined audio interface](docs/architecture/LINKED-MIXERS.md) |
| How do I check the fit before building anything? | [Printable A4 panels](docs/architecture/visuals/mockup-a4.pdf) and [fit checks](docs/architecture/PRODUCT-CONCEPT.md#fit-check) |
| How would the box get power? | [Power connection](docs/architecture/PRODUCT-CONCEPT.md#where-the-power-goes) and [load estimate](docs/research/POWER.md) |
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
