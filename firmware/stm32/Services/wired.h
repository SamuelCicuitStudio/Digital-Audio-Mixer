// SPDX-License-Identifier: MIT
#ifndef BETTY_WIRED_H
#define BETTY_WIRED_H
#include "../Drivers/FPGA/live_spi.h"

#define BETTY_MAILBOX 0x0f07u
#define BETTY_RX_MAX 1514u
#define BETTY_TX_MAX 640u
struct wired_port {
    uint8_t rx[BETTY_RX_MAX], tx[BETTY_TX_MAX];
    uint16_t received, sent, length;
    uint32_t last_ms, frames, replies;
    bool active;
};
struct wired_address { uint8_t mac[6], ip[4]; };
/* Called on a complete FCS-checked body. Return zero or the response
   length excluding padding, preamble and FCS. Never infer a user role. */
typedef unsigned (*wired_handler)(const uint8_t *frame,unsigned length,
                                  uint8_t *reply,void *ctx);
unsigned betty_wired_ipv4(const uint8_t *,unsigned,uint8_t *,void *);
/* Single SPI owner. A false result requires a PHY reset before retry. */
bool betty_wired_service(struct wired_port *,bool gigabit,uint32_t now_ms,
                         betty_live_exchange,void *,wired_handler,void *);
#endif
