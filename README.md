# Digital Audio Mixer

This project explores a digital mixer for live sound and multitrack recording. One goal is to let an engineer listen to a single microphone on a phone while the audience and musicians keep hearing their own mixes.

**Current stage — concept and requirements.** The proposed design is public. Component selection, hardware prototypes and measured performance are still ahead.

[Engineering handbook](docs/README.md) · [Current progress](docs/progress/STATUS.md) · [Roadmap](docs/ROADMAP.md) · [Development log](docs/progress/SESSION-LOG.md)

## Follow the signal

In the proposed design, each microphone feeds a preamplifier and an audio converter. A local processing engine mixes those signals for the main speakers and the musicians’ in-ear monitors. Separate paths handle USB recording and playback, remote listening, and control over Ethernet or Wi-Fi.

| What would you like to know? | Start here |
| --- | --- |
| How do the microphones, mixer, computer and phone connect? | [System diagram](PROJECT.md#3-architectural-concept) |
| What happens to live audio if USB or Wi-Fi stalls? | [Audio engine and interface design](docs/architecture/SYSTEM.md) |
| How much delay might a musician hear? | [Local latency estimate and measurement plan](docs/architecture/LATENCY-BUDGET.md) |
| Which features are confirmed and which are proposals? | [Product requirements](docs/REQUIREMENTS.md) |
| What will count as evidence that the design works? | [Verification plan](docs/validation/TEST-PLAN.md) |

## Follow development

The [status page](docs/progress/STATUS.md) summarizes the latest work and the next design question. The [development log](docs/progress/SESSION-LOG.md) records how the project has changed over time. The project is sharing progress publicly and is not seeking outside contributions at this stage.

## License

© 2026 Samuel Tshibangu. The project's original documentation and diagrams are licensed under [Creative Commons Attribution-NonCommercial-ShareAlike 4.0 International (CC BY-NC-SA 4.0)](https://creativecommons.org/licenses/by-nc-sa/4.0/).

You may copy, share and adapt this material for noncommercial purposes. When sharing it, credit the author, link to the source and license, and indicate any changes. Share adaptations under the same terms as described in the [full license](LICENSE).

For example, a translated chapter could carry this credit.

> Translated from [Digital Audio Mixer](https://github.com/SamuelCicuitStudio/Digital-Audio-Mixer) © 2026 Samuel Tshibangu. Original and translation licensed under [CC BY-NC-SA 4.0](https://creativecommons.org/licenses/by-nc-sa/4.0/).

Third-party materials retain their own terms. This license excludes hardware design files, FPGA source, firmware and software. Any permissions for those files will be specified separately when they are published.
