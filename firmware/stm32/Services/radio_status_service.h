// SPDX-License-Identifier: MIT
#pragma once
#include "../Drivers/ESP32C5/c5_sdio.h"
#include "../../../protocol/radio_status.h"

struct radio_link {
    uint32_t changed_ms;
    uint8_t heartbeat, sequence;
    bool sampled, present;
};
// Poll every 250 ms from the radio task. Presence is diagnostic only.
bool radio_poll(struct radio_link *link, c5_transfer transfer, void *bus,
                uint32_t now, enum betty_lamp lamp);
