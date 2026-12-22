// SPDX-License-Identifier: MIT
#pragma once
#include "../Drivers/ESP32C5/c5_sdio.h"
#include "../../../protocol/radio_status.h"

struct radio_link {
    uint32_t changed_ms;
    uint32_t started_ms;
    uint8_t step, packet[4];
    uint8_t heartbeat, sequence;
    bool sampled, present;
};
struct radio_start {
    struct c5_function function;
    uint32_t started_ms;
};
// Begin after selection with a fresh state. Failure requires a new selection.
enum c5_phase radio_start_step(struct radio_start *start, void *bus, uint32_t now);
// Start every 250 ms. While pending, call once per supervisor iteration.
enum radio_result { RADIO_PENDING, RADIO_INACTIVE, RADIO_SENT };
enum radio_result radio_step(struct radio_link *link, c5_transfer transfer, void *bus,
                             uint32_t now, enum betty_lamp lamp);

struct radio_service {
    struct c5_card card;
    struct radio_start start;
    struct radio_link link;
    uint32_t poll_ms;
    bool polling;
    uint8_t request;
    // Idle means no confirmed outcome, including a timed-out request.
    uint8_t outcome;
    uint32_t queued_ms, transfer_ms;
    enum { SW1_NONE, SW1_CLEAR, SW1_READY, SW1_SEND, SW1_WAIT, SW1_FINISH } delivery;
};
bool radio_queue_sw1(struct radio_service *s, enum betty_sw1 action, uint32_t now);
void radio_service_tick(struct radio_service *s, void *bus, bool enabled,
                        uint32_t now, enum betty_lamp lamp);
