// SPDX-License-Identifier: MIT
#ifndef BETTY_LIVE_SPI_H
#define BETTY_LIVE_SPI_H
#include <stdbool.h>
#include "front_status.h"
#include <stdint.h>

#define BETTY_LIVE_BYTES 8u
#define BETTY_LIVE_RUN 0x0f00u
#define BETTY_RUN_MIXER 1u
#define BETTY_RUN_FX3 2u
#define BETTY_RUN_HOST_SAI 4u
#define BETTY_STATUS_HOST_REQUEST 0x100u
#define BETTY_LIVE_RX_PINS 0x0f01u
#define BETTY_LIVE_RX_PLAY1 (1u << 22) /* sampled spare SAI lane */
#define BETTY_LIVE_RELEASED_PINS 0x0f02u
#define BETTY_LIVE_CUE 0x0d00u
#define BETTY_LIVE_ANALYSIS 0x0e00u
#define BETTY_LIVE_OUTPUT(i) (0x2000u + 128u * (i))

enum betty_listen { BETTY_OFF, BETTY_PFL, BETTY_AFL, BETTY_STEREO };
/* SPI1, MSB first, mode 0. One 8-byte transfer per continuous select.
   Decode the preceding command while sending the next one. No I/O here. */
void betty_live_frame(uint8_t out[BETTY_LIVE_BYTES], bool write,
                      uint16_t address, uint32_t value);
bool betty_live_reply(const uint8_t in[BETTY_LIVE_BYTES], uint16_t previous,
                      uint32_t *value);
bool betty_live_cue(enum betty_listen mode, uint8_t source, uint16_t q15,
                    uint32_t *word);
bool betty_live_suggestion(uint32_t rate, uint8_t bus, uint32_t status,
                           uint32_t *hz);
#define BETTY_LIVE_USB 0x001au
struct betty_live_snapshot {
    uint32_t run, usb, power_lease, limited_lease;
};
typedef bool (*betty_live_exchange)(void *context, uint8_t tx[8], uint8_t rx[8]);
/* Read-only. Check both lease words before and after the USB FIFO sample.
   The caller bounds total elapsed time. */
bool betty_live_read_snapshot(struct betty_live_snapshot *out,
                             betty_live_exchange exchange, void *context);
enum betty_lamp betty_front_status(const struct betty_indications *in);
#endif
