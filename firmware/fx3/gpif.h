// SPDX-License-Identifier: MIT
#ifndef BETTY_GPIF_H
#define BETTY_GPIF_H
#include <stdbool.h>
bool fx_gpif_check(void);
/* Open once with PIB deinitialized and the previous state machine stopped.
   Keep outputs inhibited until both DMA channels and the FPGA are ready. */
extern const struct fx_dma fx_gpif_dma;
#endif
