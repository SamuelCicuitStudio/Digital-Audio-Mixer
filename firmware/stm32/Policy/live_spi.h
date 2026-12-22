// SPDX-License-Identifier: MIT
#ifndef BETTY_LIVE_SPI_H
#define BETTY_LIVE_SPI_H
#include <stdbool.h>
#include "front_status.h"
#include <stdint.h>

#define BETTY_LIVE_BYTES 8u
#define BETTY_LIVE_RUN 0x0f00u
#define BETTY_LIVE_RX_PINS 0x0f01u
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
#define BETTY_LIVE_NATIVE 0x0f04u
enum betty_transport_phase {
    BETTY_IDLE, BETTY_OFFER, BETTY_PREFILL, BETTY_COMMIT, BETTY_PCIE
};

struct betty_transport {
    uint32_t attachment, started_ms, previous_ms;
    uint16_t session;
    enum betty_transport_phase phase;
};

/* Values sampled by the supervisor. Never populate these from UI claims.
   power_ok requires a separate qualified router budget and full computer
   power lease. A C1 PD grant by itself cannot supply that evidence. */
struct betty_transport_sample {
    uint32_t attachment, now_ms, observed_ms, fpga;
    bool tunnel, power_ok, sai_stopped, operator_request, crc_valid;
    /* All limits include mixer, native path, STATUS, losses and reserve.
       Use measured, released totals only. Zero means unqualified. */
    uint32_t required_mw, available_mw;
    /* ac is qualified local AC-derived DC. cable_data_ok belongs to the
       native port. exporting reports an active source on the STM32 port.
       Sink contracts on that port never participate in native admission. */
    bool ac, computer_full, cable_data_ok, exporting;
};

/* The return value is the complete supervisor write at BETTY_LIVE_NATIVE.
   Start once with a new session number, then pass 0 for new_session.
   Service at 1 ms. A return value of zero revokes, never resumes SAI. */
uint32_t betty_transport_step(struct betty_transport *ctx,
    const struct betty_transport_sample *sample, uint16_t new_session);
/* Feed only current supervisor reports. No grant can be obtained here. */
enum betty_lamp betty_front_status(const struct betty_transport *ctx,
    const struct betty_indications *in);
#endif
