// SPDX-License-Identifier: MIT
#ifndef BETTY_PD_MONITOR_H
#define BETTY_PD_MONITOR_H
#include <stdint.h>

/* Read a counted I2Ct register, returning the actual transfer length
   including its byte count. No commands or event acknowledgements. */
typedef unsigned (*betty_pd_read)(void *bus, uint8_t reg, uint8_t *data, unsigned size);
#define BETTY_U5_ADDR 0x21u
#define BETTY_U103_ADDR 0x20u
#define BETTY_U82_ADDR 0x24u
enum betty_host_pd_result {
    HOST_PD_UNREAD, HOST_PD_IO, HOST_PD_BOOT, HOST_PD_CHANGED, HOST_PD_CONFIG,
    HOST_PD_FAULT, HOST_PD_IDLE, HOST_PD_TRANSITION, HOST_PD_SOURCING
};
// SOURCE status observes the switch only. It cannot prove a PD contract.
enum betty_host_pd_result betty_host_pd_observe(betty_pd_read read, void *bus);
enum betty_pd_result {
    PD_UNREAD, PD_IO_ERROR, PD_NOT_APP, PD_UNSTABLE, PD_EVENT_MASK,
    PD_INTERRUPTED, PD_WAIT_CONTRACT, PD_STALE_EVENT, PD_WRONG_ROLE,
    PD_WRONG_OFFER, PD_UNSUPPORTED, PD_OBSERVED_15V, PD_OBSERVED_20V,
    PD_PORT_CONFIG, PD_SINK_CONFIG, PD_SELECTION_CONFIG,
    PD_SINK_PATH_FAULT, PD_MUX_CONFIG
};
struct betty_pd_observation {
    enum betty_pd_result result;
    uint32_t pdo, rdo;
    uint16_t mv, ma;
    uint8_t position;
};
/* Passive diagnostic only. A new-contract event must rise after a clean
   baseline in the same monitoring session. Never use as a power permit. */
struct betty_pd_monitor { uint8_t armed; };
struct betty_pd_observation betty_pd_observe(struct betty_pd_monitor *monitor,
                                             betty_pd_read read, void *bus);
#endif
