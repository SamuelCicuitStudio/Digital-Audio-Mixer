// SPDX-License-Identifier: MIT
#ifndef BETTY_FX3_ENDPOINTS_H
#define BETTY_FX3_ENDPOINTS_H
#include "link.h"
extern const struct fx_usb_io fx_usb_io;
void fx_events_register(void);
bool fx_device_quiesce(void);
uint32_t fx_device_configuration(void);
bool fx_device_reconcile(struct fx_audio *audio,uint32_t configuration);
/* Service from a single worker. False requires a stop or a new grant. */
bool fx_device_poll(void);
#endif
