# CORE and MAIN drawing references

The local copies in `local/` are for checking connector footprints, mechanical clearance and preliminary layer assignments. Keep supplier drawings outside the public repository. An order needs a fresh check of the selected part suffix, current supplier drawing, stencil process and fabrication stack.

| Local reference | Published source | Check |
| --- | --- | --- |
| SEAM-land.pdf | [Samtec header land and stencil drawings](https://suddendocs.samtec.com/prints/seam-xx-xx.x-xx-xx-x-xx-footprint.pdf) | Six rows, alignment pins and key |
| SEAM.pdf | [Samtec header assembly](https://suddendocs.samtec.com/prints/seam-xx-xx.x-xxx-xx-x-a-xx-k-tr-mkt.pdf) | Figure 6, A1 at upper right as printed |
| SEAF-land.pdf | [Samtec socket land and stencil drawings](https://suddendocs.samtec.com/prints/seaf-xx-xx.x-xx-xx-x-xx-footprint.pdf) | Independent socket alignment pins |
| SEAF.pdf | [Samtec socket assembly](https://suddendocs.samtec.com/prints/seaf-xx-xx.x-xx-xx-x-a-xx-k-tr-mkt.pdf) | Figure 4, A1 at lower right as printed |
| SEAM-SEAF.pdf | [Samtec mating guidance](https://suddendocs.samtec.com/notesandwhitepapers/seam-seaf.pdf) | Stack height and tolerances |
| winbond-CORE.pdf | [Winbond W25Q512JV Rev G, PDF page 89](https://atta.szlcsc.com/upload/public/pdf/source/20220120/47E6721C383E27B87B7B8E57C5CB9673.pdf#page=89) | U88 package E, pin 1 and centre metal dimensions. Check the land and paste proposal separately. |
| TI-CORE.pdf | [TI TPSM82866A, PDF page 37](https://www.ti.com/lit/ds/symlink/tpsm82866a.pdf#page=37) | U62 RDM0023A package drawing 4226712/E, example board and stencil on the next two pages. |
| JLC10161H-2116.jpg | [NASR-M archived stack drawing](https://github.com/electrodyssey/NASR-M/blob/main/stackup/JLC10161H-2116/stack-JLC10161H-2116.jpg) | Secondary evidence for CORE planning. Reconfirm in the [JLCPCB calculator](https://jlcpcb.com/pcb-impedance-calculator) before routing. |

See the [contact comparison](../../hardware/controller/README.md#contact-orientation) and the supplier's [six-layer stack tables](https://jlcpcb.com/impedance) for the proposed MAIN carrier.
