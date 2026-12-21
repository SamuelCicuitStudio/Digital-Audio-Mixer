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

// Call on every edge and periodically with a fresh, coherent snapshot.
// A plan requests a role. Read it back before enabling the associated data class.
// Board protection must operate even when this task or its bus is stalled.
static struct plan decide(struct supervisor *s, const struct limits *l,
                       const struct snapshot *x)
{
    if (!x->fresh || x->fault || x->partner > AUDIO_BOX ||
        x->power > SOURCE || x->data > DFP ||
        (x->sink_path && x->source_path) ||
        (x->source_path && x->power != SOURCE) ||
        (x->sink_path && x->power != SINK))
        s->fault_latched=true;
    if (s->fault_latched) return hold(TRIP);

    // Do not assume the former load will start feeding us on loss of AC.
    if ((s->had_ac && !x->ac_good) || (!x->ac_good && x->source_path))
        s->require_detach=true;
    s->had_ac=x->ac_good;
    if (s->require_detach) {
        if (x->partner==EMPTY && x->power==DETACHED && !x->source_path && !x->sink_path)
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
            if (x->power==SINK && x->data==UFP && x->enumerated && x->high_speed) {
                flags|=UAC_DEVICE;
                p.mode=COMPUTER_AUDIO;
            }
        }
    } else if (x->partner>=HANDSET) {
        // This revision offers only the complete 5 V / 3 A profile.
        // Reserve the entire offer, including a conservative conversion allowance.
        if (l->output_ok && l->source_ma>=3000 && l->ac_mw>=demand+18000u) {
            p.want_power=SOURCE;
            p.offer_ma=3000;
            p.permit_out=true;
            if (x->power==SOURCE && x->source_path) {
                if (x->mv!=5000 || x->ma>3000) return hold(TRIP);
                flags|=EXPORT|POWER_ONLY;
                p.mode=CHARGE;
                if (!x->charge_only && (!x->rack || x->rack_owner)) {
                    bool phone=x->partner==HANDSET && l->device_ok;
                    bool host=(x->partner==DRIVE && l->msc_ok) ||
                        (x->partner==MIDI && l->midi_ok) ||
                        (x->partner==AUDIO_BOX && l->audio_host_ok);
                    p.want_data=phone ? UFP : host ? DFP : NO_DATA;
                    if (p.want_data!=NO_DATA && x->data==p.want_data && x->enumerated &&
                        ((x->partner!=HANDSET && x->partner!=AUDIO_BOX) || x->high_speed)) {
                        flags &= ~POWER_ONLY;
                        switch (x->partner) {
                        case HANDSET: flags|=UAC_DEVICE; p.mode=PHONE_AUDIO; break;
                        case DRIVE: flags|=MSC_HOST; p.mode=STORAGE; break;
                        case MIDI: flags|=MIDI_HOST; p.mode=MIDI_INPUT; break;
                        case AUDIO_BOX: flags|=UAC_HOST; p.mode=HOST_AUDIO; break;
                        default: return hold(TRIP);
                        }
                    }
                }
            } else p.mode=NEGOTIATE;
        } else if (x->source_path) return hold(TRIP);
    } else if (x->source_path) return hold(TRIP);
    p.fpga=p.limited ? BETTY_LIMITED_KEY | ((flags&UAC_DEVICE) ? BETTY_LIMITED_AUDIO : 0u)
                      | ((uint32_t)x->aux<<12) | x->p48 : BETTY_POLICY_KEY|flags;
    return p;
}

struct plan betty_step(struct supervisor *s, const struct limits *l, const struct snapshot *x)
{
    struct plan p=decide(s,l,x);
    // Losing an established sink or rail invalidates consent even while
    // a button is held. Initial rail rise may take multiple samples.
    if (s->active_mv && !x->ac_good && (!x->sink_path || !x->rails_good))
        p=hold(HOLD);
    s->active_mv=(p.permit_in && p.fpga) ? x->mv : 0;
    s->limited_armed=p.permit_in && p.limited;
    s->confirm_down=x->confirm_limited;
    return p;
}
