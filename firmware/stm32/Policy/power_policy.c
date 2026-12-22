// SPDX-License-Identifier: MIT
#include "power_policy.h"

void betty_dc_sample(struct dc_monitor *d, uint32_t now, bool read_ok,
                     uint8_t direction, uint8_t polarity, uint8_t input)
{
    const unsigned p14=1u<<4;
    bool high=(input&p14)!=0;
    if (!read_ok || !(direction&p14) || (polarity&p14)) {
        *d=(struct dc_monitor){.state=DC_UNKNOWN};
        return;
    }
    // A transition revokes the previous observation immediately. Never
    // assign an active role from a bouncing input or delayed transaction.
    if (d->state==DC_UNKNOWN || d->high!=high || now-d->sampled_ms>250u) {
        d->started_ms=now;
        d->state=DC_SETTLING;
    } else if (now-d->started_ms>=300u) {
        d->state=high ? DC_PRESENT : DC_ABSENT;
    }
    d->sampled_ms=now;
    d->high=high;
}

bool betty_dc_matches(const struct dc_monitor *d, uint32_t now, bool ac_good)
{
    return now-d->sampled_ms<=250u && d->state==(ac_good ? DC_PRESENT : DC_ABSENT);
}

bool betty_fixed_contract(uint32_t pdo, uint32_t rdo, unsigned position, unsigned mv)
{
    // USB PD fixed SPR supply in 50 mV and 10 mA units. A larger source
    // rating is fine. Both requested currents must be exactly 3 A.
    return (mv==15000 || mv==20000) && position>=1 && position<=7 &&
        (pdo>>30)==0 && ((pdo>>10)&1023u)*50u==mv && (pdo&1023u)>=300 &&
        (rdo>>28)==position && !(rdo&((1u<<27)|(1u<<26))) &&
        ((rdo>>10)&1023u)==300 && (rdo&1023u)==300;
}

static struct plan hold(enum outcome reason)
{
    return (struct plan){.mode=reason};
}

bool betty_grant_matches(const struct plan *plan, uint32_t core, uint32_t limited)
{
    if (!plan || !plan->fpga) return false;
    if (!plan->limited) return !limited && core==plan->fpga;
    uint32_t service=(plan->fpga & BETTY_LIMITED_AUDIO) ? UAC_DEVICE : 0u;
    return plan->permit_in && !plan->permit_out && limited==plan->fpga &&
           core==(BETTY_POLICY_KEY | MIX | IMPORT | service);
}

// Both transitions feed U75. Freeze on a fault until supervisor restart.
bool betty_watchdog_level(struct betty_watchdog *wd, const struct plan *plan,
    uint32_t core, uint32_t limited, uint32_t started_ms, uint32_t now_ms, bool read_ok)
{
    if (wd->tripped) return wd->high;
    uint32_t age = now_ms - wd->last_ms;
    if (!read_ok || now_ms - started_ms > 2u ||
        !betty_grant_matches(plan, core, limited) || (wd->active && age > 250u)) {
        wd->tripped = wd->active;
        return wd->high;
    }
    if (!wd->active || age >= 100u) {
        wd->high = !wd->high;
        wd->last_ms = now_ms;
        wd->active = true;
    }
    return wd->high;
}

// Call on every edge and periodically with a fresh, coherent snapshot.
// A plan requests a role. Read it back before enabling the associated data class.
// Board protection must operate even when this task or its bus is stalled.
static struct plan decide(struct supervisor *s, const struct limits *l,
                       const struct snapshot *x)
{
    if (!x->fresh || x->fault || x->partner > CHARGER ||
        x->power > SINK || x->data > UFP || x->source_path ||
        (x->sink_path && x->power != SINK))
        s->fault_latched=true;
    if (s->fault_latched) return hold(TRIP);

    // Do not assume the former load will start feeding us on loss of AC.
    if ((s->had_ac && !x->ac_good) || (!x->ac_good && x->host.source_path))
        s->require_detach=true;
    s->had_ac=x->ac_good;
    if (s->require_detach) {
        if (x->partner==EMPTY && x->power==DETACHED && !x->host.source_path && !x->sink_path)
            s->require_detach=false;
        return hold(HOLD);
    }
    if (x->rack && !x->ac_good) return hold(NEED_AC);
    if (!l->mixer_mw || !l->reserve_mw) return hold(NO_BUDGET);
    const bool limited=!x->ac_good && x->mv==15000;
    const uint32_t *loads=limited ? l->limited_mw : l->patch_mw;
    // mixer_mw is the measured common floor. Never extrapolate one
    // qualification table from the other or silently shed a load.
    uint32_t peak=l->mixer_mw;
    for (unsigned i=0; i<(limited ? 5u : 13u); ++i) {
        if (!loads[i]) return hold(NO_BUDGET);
        if (peak<loads[i]) peak=loads[i];
    }
    uint64_t demand=(uint64_t)peak+l->reserve_mw;
    struct plan p=hold(LOCAL);
    uint32_t flags=MIX;
    unsigned mask=x->p48 | x->aux, count=0;
    if (mask>4095 || (x->p48 & x->aux)) return hold(HOLD);
    for (;mask;mask&=mask-1) ++count;
    if (!x->ac_good) {
        if (x->partner!=COMPUTER && x->partner!=CHARGER) return hold(NEED_AC);
        p.want_power=SINK;
        p.mode=NEGOTIATE;
        if (!l->input_ok || !x->contract || !x->fixed_verified || x->power!=SINK ||
            (!limited && x->mv!=20000) || x->ma!=3000 || x->ma>l->sink_ma ||
            demand>l->sink_bus_mw || demand>(limited ? 40500u : 54000u)) return p;
        if (s->active_mv && s->active_mv!=x->mv) return hold(HOLD);
        if (limited) {
            if (!l->limited_ok || count>4) return hold(HOLD);
            if (!s->limited_armed && (!x->confirm_limited || s->confirm_down)) return p;
            p.limited=true;
        }
        p.permit_in=true;
        if (!x->sink_path || !x->rails_good) return p;
        flags|=IMPORT;
        p.mode=LOCAL;
    } else {
        // External supply is authoritative even on an audio-only sink attachment.
        if (l->ac_mw<demand) return hold(NO_BUDGET);
        if (!x->rails_good || x->sink_path) return hold(HOLD);
        flags|=LOCAL_AC;
        if (x->rack) flags|=RACK;
    }
    if (x->partner==COMPUTER) {
        if (x->source_path) return hold(TRIP);
        p.want_power=SINK;
        if (l->device_ok && !x->charge_only && (!x->rack || x->rack_owner)) {
            p.want_data=UFP;
            p.computer_attach=x->power==SINK && x->data==UFP;
            if (p.computer_attach && x->enumerated && x->high_speed) {
                flags|=UAC_DEVICE;
                p.mode=COMPUTER_AUDIO;
            }
        }
    }

    // Removing a peripheral must never revoke a valid COMPUTER stream.
    // A live, unqualified VBUS path is a system fault. Do not keep driving it.
    const struct host_snapshot *h=&x->host;
    bool budget=x->ac_good && !h->fault && l->output_ok && l->source_ma>=3000 &&
        l->host_bus_mw>=BETTY_HOST_RESERVE_MW && l->ac_mw>=demand+l->host_bus_mw;
    // U103 and its CC detector are off until U86 starts. Reserve the full
    // source cost before powering them, even with no accessory identified.
    p.host_supply=budget && (s->probing || h->fresh) && h->partner==EMPTY &&
        h->power==DETACHED && h->data==NO_DATA && !h->source_path && !h->enumerated;
    bool qualified=budget && h->fresh &&
        h->partner>=HANDSET && h->partner<=AUDIO_BOX &&
        (h->power==DETACHED || h->power==SOURCE) &&
        (h->data==NO_DATA || h->data==DFP);
    if (h->source_path && (!qualified || h->power!=SOURCE ||
                           h->mv!=5000 || h->ma>3000)) {
        s->fault_latched=true;
        return hold(TRIP);
    }
    if (qualified) {
        p.host_supply=true;
        p.host_power=SOURCE;
        p.offer_ma=3000;
        p.permit_out=true;
        p.host_mode=NEGOTIATE;
        if (h->source_path) {
            flags|=EXPORT|POWER_ONLY;
            p.host_mode=CHARGE;
            bool media=(h->partner==DRIVE && l->msc_ok) ||
                       (h->partner==MIDI && l->midi_ok) ||
                       (h->partner==AUDIO_BOX && l->audio_host_ok);
            if (!h->charge_only && media && (!x->rack || x->rack_owner)) {
                p.host_data=DFP;
                if (h->data==DFP && h->enumerated &&
                    (h->partner!=AUDIO_BOX || h->high_speed)) {
                    flags &= ~POWER_ONLY;
                    if (h->partner==DRIVE) { flags|=MSC_HOST; p.host_mode=STORAGE; }
                    if (h->partner==MIDI) { flags|=MIDI_HOST; p.host_mode=MIDI_INPUT; }
                    if (h->partner==AUDIO_BOX) { flags|=UAC_HOST; p.host_mode=HOST_AUDIO; }
                }
            }
        }
    }
    p.fpga=p.limited ? BETTY_LIMITED_KEY | ((flags&UAC_DEVICE) ? BETTY_LIMITED_AUDIO : 0u)
                      | ((uint32_t)x->aux<<12) | x->p48 : BETTY_POLICY_KEY|flags;
    return p;
}

struct plan betty_step(struct supervisor *s, const struct limits *l, const struct snapshot *x,
                       uint32_t now_ms)
{
    const struct host_snapshot *h=&x->host;
    if (h->probe_requested && !s->probe_down) {
        s->probe_started_ms=now_ms;
        s->probing=true;
    }
    s->probe_down=h->probe_requested;
    if (!h->probe_requested || h->fresh || now_ms-s->probe_started_ms>=BETTY_HOST_BOOT_MS)
        s->probing=false;
    struct plan p=decide(s,l,x);
    // Losing an established sink or rail invalidates consent even while
    // a button is held. Initial rail rise may take multiple samples.
    if (s->active_mv && !x->ac_good && (!x->sink_path || !x->rails_good))
        p=hold(HOLD);
    // A denied start consumes the edge. A held request must never restart
    // the port after a fault or extend the grace period on stale telemetry.
    if (!p.host_supply) s->probing=false;
    s->active_mv=(p.permit_in && p.fpga) ? x->mv : 0;
    s->limited_armed=p.permit_in && p.limited;
    s->confirm_down=x->confirm_limited;
    return p;
}
