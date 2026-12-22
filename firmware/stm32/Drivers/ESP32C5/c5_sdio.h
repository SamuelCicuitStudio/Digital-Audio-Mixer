// SPDX-License-Identifier: MIT
#pragma once
#include <stdbool.h>
#include <stdint.h>

// Fixed 3.3 V bus. Caller supplies the peripheral clock and pin mux before
// starting. Each step sends at most one command and never sleeps or retries.
enum c5_card_phase {
    C5_POWER, C5_IDLE, C5_QUERY, C5_NEGOTIATE, C5_ADDRESS, C5_SELECT,
    C5_SELECTED, C5_CARD_FAILED
};
struct c5_card {
    enum c5_card_phase phase;
    uint16_t rca;
    uint32_t powered_ms;
};
enum c5_card_phase c5_card_step(struct c5_card *card, void *bus, uint32_t now);

// Start after card selection. Zero this state after a bus reset. Each call
// performs at most one CMD52. The caller owns polling deadlines and retries.
enum c5_phase { C5_READ_ENABLE, C5_SET_ENABLE, C5_WAIT_READY, C5_READY, C5_FAILED };
struct c5_function { enum c5_phase phase; uint8_t enable; };
enum c5_phase c5_enable_step(struct c5_function *function, void *bus);

// Adapter for an already enabled SDIO function 1.
typedef bool (*c5_transfer)(void *bus, bool write, uint8_t index, uint8_t *data);
bool c5_cmd52(void *bus, bool write, uint8_t index, uint8_t *data);
