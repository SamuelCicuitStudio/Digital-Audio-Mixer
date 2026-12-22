// SPDX-License-Identifier: MIT
#include "radio_status_service.h"

bool radio_poll(struct radio_link *link, c5_transfer transfer, void *bus,
                uint32_t now, enum betty_lamp lamp)
{
    static const uint8_t identity[] = BTY_RADIO_IDENT;
    uint8_t value, packet[4];
    if (!link) return false;
    if (!transfer) goto lost;
    for (unsigned i = 0; i < sizeof identity; ++i)
        if (!transfer(bus, false, i, &value) || value != identity[i]) goto lost;
    if (!transfer(bus, false, BTY_BEAT, &value)) goto lost;
    if (!link->sampled || now - link->changed_ms >= 750u) {
        link->sampled = true;
        link->present = false;
        link->heartbeat = value;
        link->changed_ms = now;
        return false;
    }
    if (link->heartbeat != value) {
        link->heartbeat = value;
        link->changed_ms = now;
        link->present = true;
    }
    if (!link->present) return false;

    // Consume a sequence even if the final write acknowledgement is lost.
    if (++link->sequence == 0) ++link->sequence;
    if (!betty_lamp_packet(packet, link->sequence, lamp)) goto lost;
    value = 0;
    if (!transfer(bus, true, BTY_SEQUENCE, &value)) goto lost;
    for (unsigned i = 1; i < sizeof packet; ++i)
        if (!transfer(bus, true, BTY_SEQUENCE + i, &packet[i])) goto lost;
    if (transfer(bus, true, BTY_SEQUENCE, packet)) return true;
lost:
    link->present = link->sampled = false;
    return false;
}
