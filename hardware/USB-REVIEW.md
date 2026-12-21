# BETTY C1 · Front USB and native audio review

Open the [one-page front drawing](studio/USB/handoff/BETTY-USB.pdf) beside [MAIN page 49](studio/MAIN/handoff/BETTY-MAIN.pdf#page=49). The blue crosses facing each other in the front drawing identify **ten deliberate breaks**. USB U1 is excluded from assembly and the PCB. The rectangle in the [placement study](studio/USB/BETTY-USB.kicad_pcb) reserves body space only. **Do not order or route a native interface from this revision.**

## What reaches MAIN today

| Function | Path in the schematics | Limitation |
| --- | --- | --- |
| USB 2.0 | J1 A7/B7 and A6/B6 → W08 pins 2 and 3 → MAIN U2 B9 and A9 | Keep the STM32 accessible. Confirm simultaneous control on each host. Never parallel router E19/E20 with U2. |
| Configuration channels | J1 A5/B5 → W08 pins 5 and 6 → MAIN U5 | One port owner. No second controller on CC. U5 has no validated native entry sequence. |
| Connector power | J1 VBUS and return → front J4 → W13 → MAIN J113 | W13 carries port voltage. The router lacks a regulated feed and sequencing. |
| FPGA transmit | MAIN U1 D7/C7 → C759/C760 → W08 pins 10/11 → USB U1 H23/H22 | Check the complete channel at 5 GT/s. |
| FPGA receive | USB U1 K23/K22 → C1/C2 → W08 pins 13/14 → MAIN U1 D9/C9 | Confirm the coupling values at the transmitter. |
| Common clock | MAIN U95 → W08 pins 16/17 → USB U1 F22/F23. The second branch feeds MAIN U1 F6/E6. | U95 remains unpopulated pending clock and package review. |
| Reset | W08 pin 19 → MAIN U93 → MAIN U1 A13 | Held low. No approved release driver. Keep the router's own reset separate. |

W08 contacts 20 through 30 are returns. Reassigning one would change the cable and its return paths. Keep W13 independent. See [all contacts](studio/harness.csv) and the [system power and mode criteria](../docs/architecture/HOST-TRANSPORT.md#usb-power-without-ac).

## How to read the gap on the front sheet

The table gives logical roles for design review. Every listed connector contact and router ball has its own no-connect marker in the [exported terminals](studio/USB/handoff/terminals.csv). A flipped plug changes sideband routing.

| Port A role | USB J1 | USB U1 candidate | Circuit to resolve |
| --- | --- | --- | --- |
| TX1 + / − | A2 / A3 | A11 / B11 | Outgoing pair conditioning and protection |
| TX2 + / − | B2 / B3 | B9 / A9 | Outgoing pair conditioning and protection |
| RX1 + / − | B11 / B10 | A13 / B13 | Incoming pair conditioning and protection |
| RX2 + / − | A11 / A10 | B7 / A7 | Incoming pair conditioning and protection |
| SBU1 / SBU2 | A8 / B8 | G1 / G2 | Managed sideband switch, protection and plug orientation |

[EIO303 U17D](https://e2e.ti.com/cfs-file/__key/communityserver-discussions-components-files/138/TPS65988DK.pdf#page=1) and [Griffin Creek sheet 5](https://www.infineon.com/assets/row/public/documents/30/60/infineon-griffin-creek-schematics-pcbdesigndata-en.pdf#page=5) agree on the sixteen interface positions. Sheets 5, 8 and 10 show series components on the fast pairs and a switched sideband path. Sheets 6 and 7 show additional clock, configuration, management and supply circuitry. These omissions affect both wiring and available area. The [Intel discontinuance notice](https://cdrdv2-public.intel.com/804501/PCN118263-00.pdf) identifies B0 as retired and gives B1 replacements. Confirm the B1 ball table, land pattern and assembly rules before adding copper.

## Decisions required before completing the board

1. **Port ownership.** Evaluate the PMG1-S3 approach against a single USB-C port that must start without AC, accept an adequate contract, support data in both roles and supply accessories on AC. The [reference release notes](https://www.infineon.com/assets/row/public/documents/24/48/infineon-ez-pd-tm-pmg1-s3-griffin-creek-dock-release-notes-referencedesign-en.pdf#page=3) describe a self-powered dock with two Type-C ports. Obtain a supported single-port configuration and matching router image. Resolve the USB 2.0 upstream topology before changing U2 or U5.
2. **Local power and management.** Define how the port starts with the router off. Confirm a protected supply path, rail sequence, reference oscillator, NVM, management bus, interrupt and reset ownership. Budget the router, losses and mixer loads together. W08 currently carries neither a regulated supply nor a management bus. Recheck the 28.85 × 32 mm front board, cable pinout and routing space with the complete BOM.
3. **Electrical approval.** Qualify the receptacle, AC coupling, damping, ESD, insertion loss and sideband switching in both orientations. Check the exact clock part, terminations and common-clock requirements on [MAIN page 51](studio/MAIN/handoff/BETTY-MAIN.pdf#page=51). Keep reset asserted through rail faults or clock loss.
4. **End-to-end acceptance.** Verify cold start on AC and on a qualified USB-PD source, inadequate power, unplug, role swaps, USB-only fallback, link loss and driver restart. Select native audio only after negotiation, a working endpoint and driver readiness. Check control continuity and block chain operation on USB-only power. No hardware results are claimed.

The [pin contract](pin_contract.py) and [audit](audit.py) check the drawing against exported KiCad connectivity. A clean audit can verify the intended gaps and W08 continuity. It cannot establish signal integrity, available power or Thunderbolt compliance.
