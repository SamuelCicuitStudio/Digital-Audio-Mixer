// SPDX-License-Identifier: MIT
#pragma once
#include <stdint.h>

/* Read a counted I2Ct register, returning the actual transfer length
   including its byte count. No commands or event acknowledgements. */
typedef unsigned (*betty_pd_read)(void *bus, uint8_t reg, uint8_t *data, unsigned size);
/* TPS25751 SLVUCR8B, tables 3-3, 3-8, 3-9, 3-11, 3-17, 3-21, 3-22,
   3-24. Byte zero of each read is the controller's declared data length.
   Read all 53 bytes of RX_SOURCE_CAPS even though SPR uses only 29. */
struct tps_sink_sample {
    uint8_t mode[5], mask[12], events[12], status[6], power[3], path[6];
    uint8_t caps[54], pdo[7], rdo[17], port[18], control[5], io[50], sink[54], select[25];
};

// U103 only. SLVUCR8B tables 3-11, 3-12, 3-14, 3-15, 3-19 and 3-24.
// All slots are byte arrays, including the leading I2Ct count.
struct tps_host_sample {
    uint8_t mode[5], port[18], control[5], source[64], status[6], path[6], power[3];
};

enum tps_read_result { TPS_OK, TPS_IO, TPS_BOOT };
enum tps_read_result tps_read_sink(struct tps_sink_sample *s, betty_pd_read read, void *bus);
enum tps_read_result tps_read_host(struct tps_host_sample *s, betty_pd_read read, void *bus);
