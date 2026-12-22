// SPDX-License-Identifier: MIT
#include "radio_status_service.h"

enum c5_phase radio_start_step(struct radio_start *start, void *bus, uint32_t now)
{
    if (!start) return C5_FAILED;
    struct c5_function *f = &start->function;
    if (f->phase == C5_READ_ENABLE) start->started_ms = now;
    if (f->phase != C5_READY && now - start->started_ms >= 250u)
        return f->phase = C5_FAILED;
    return c5_enable_step(f, bus);
}

enum radio_result radio_step(struct radio_link *link, c5_transfer transfer, void *bus,
                             uint32_t now, enum betty_lamp lamp)
{
    static const uint8_t identity[] = BTY_RADIO_IDENT;
    uint8_t value;
    if (!link) return RADIO_INACTIVE;
    if (!transfer) goto lost;
    unsigned step = link->step;
    if (!step) link->started_ms = now;
    if (now - link->started_ms >= 250u) goto lost;
    if (step < sizeof identity) {
        if (!transfer(bus, false, step, &value) || value != identity[step]) goto lost;
    } else if (step == BTY_BEAT) {
        if (!transfer(bus, false, BTY_BEAT, &value)) goto lost;
        if (!link->sampled || now - link->changed_ms >= 750u) {
            link->sampled = true;
            link->present = false;
            link->heartbeat = value;
            link->changed_ms = now;
        } else if (link->heartbeat != value) {
            link->heartbeat = value;
            link->changed_ms = now;
            link->present = true;
        }
        if (!link->present) {
            link->step = 0;
            return RADIO_INACTIVE;
        }
        // Consume the sequence even if the final acknowledgement is lost.
        if (++link->sequence == 0) ++link->sequence;
        if (!betty_lamp_packet(link->packet, link->sequence, lamp)) goto lost;
    } else {
        if (step > BTY_COMMIT + 1 || now - link->changed_ms >= 750u ||
            link->packet[1] != (uint8_t)lamp) goto lost;
        bool publish = step == BTY_COMMIT + 1;
        uint8_t reg = publish ? BTY_SEQUENCE : step;
        value = step == BTY_SEQUENCE ? 0 : link->packet[reg - BTY_SEQUENCE];
        if (!transfer(bus, true, reg, &value)) goto lost;
        if (publish) {
            link->step = 0;
            return RADIO_SENT;
        }
    }
    ++link->step;
    return RADIO_PENDING;
lost:
    link->step = 0;
    link->present = link->sampled = false;
    return RADIO_INACTIVE;
}

bool radio_queue_sw1(struct radio_service *s, enum betty_sw1 action, uint32_t now)
{
    if (!s || s->delivery != SW1_NONE ||
        (action != BTY_HOTSPOT && action != BTY_DEFAULTS)) return false;
    s->request = (uint8_t)action;
    s->outcome = BTY_IDLE;
    s->queued_ms = now;
    s->transfer_ms = now - 20u;
    s->delivery = SW1_CLEAR;
    return true;
}

// One transfer between heartbeat polls. Retry the same step on bus failure.
static void deliver(struct radio_service *s, void *bus)
{
    uint8_t data = BTY_IDLE;
    switch (s->delivery) {
    case SW1_CLEAR:
    case SW1_FINISH:
        if (c5_cmd52(bus, true, BTY_SW1_REQUEST, &data))
            s->delivery = s->delivery == SW1_CLEAR ? SW1_READY : SW1_NONE;
        break;
    case SW1_READY:
    case SW1_WAIT:
        if (!c5_cmd52(bus, false, BTY_SW1_RECEIPT, &data)) break;
        if (s->delivery == SW1_READY && data == BTY_IDLE) s->delivery = SW1_SEND;
        else if (s->delivery == SW1_WAIT && betty_sw1_finished(s->request, data)) {
            s->outcome = data;
            s->delivery = SW1_FINISH;
        }
        break;
    case SW1_SEND:
        data = s->request;
        if (c5_cmd52(bus, true, BTY_SW1_REQUEST, &data)) s->delivery = SW1_WAIT;
        break;
    default: break;
    }
}

void radio_service_tick(struct radio_service *s, void *bus, bool enabled,
                        uint32_t now, enum betty_lamp lamp)
{
    if (!enabled) {
        if (s->card.phase != C5_POWER)
            *s = (struct radio_service){0};
        return;
    }
    if (s->card.phase != C5_SELECTED) {
        if (s->card.phase == C5_CARD_FAILED) return;
        if (s->card.phase != C5_POWER) {
            if (now - s->card.powered_ms >= 1000u) {
                s->card.phase = C5_CARD_FAILED;
                return;
            }
            if (now == s->poll_ms) return;
        }
        s->poll_ms = now;
        c5_card_step(&s->card, bus, now);
        return;
    }
    if (s->start.function.phase != C5_READY) {
        radio_start_step(&s->start, bus, now);
        return;
    }
    if (!s->link.step) {
        if (s->polling && now - s->poll_ms < 250u) {
            if (s->delivery != SW1_NONE && now - s->transfer_ms >= 20u) {
                if (now - s->queued_ms >= 5000u) s->delivery = SW1_FINISH;
                if (s->link.present) {
                    s->transfer_ms = now;
                    deliver(s, bus);
                }
            }
            return;
        }
        s->polling = true;
        s->poll_ms = now;
    }
    radio_step(&s->link, c5_cmd52, bus, now, lamp);
}
