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

static struct plan hold(enum outcome reason)
{
    return (struct plan){.mode=reason};
}

// Call on every edge and periodically with a fresh, coherent snapshot.
// A plan requests a role. Read it back before enabling the associated data class.
// Board protection must operate even when this task or its bus is stalled.
struct plan betty_step(struct supervisor *s, const struct limits *l,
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
    // The advertised single-mixer capability covers all patches. Switching
    // to a demanding scene must never silently shed microphones or AUX.
    uint32_t peak=l->mixer_mw;
    for (unsigned i=0; i<sizeof l->patch_mw/sizeof l->patch_mw[0]; ++i) {
        if (!l->patch_mw[i]) return hold(NO_BUDGET);
        if (peak<l->patch_mw[i]) peak=l->patch_mw[i];
    }
    uint64_t demand=(uint64_t)peak+l->reserve_mw;
    struct plan p=hold(LOCAL);
    uint32_t flags=MIX;
    if (!x->ac_good) {
        if (x->partner!=COMPUTER && x->partner!=CHARGER) return hold(NEED_AC);
        p.want_power=SINK;
        p.mode=NEGOTIATE;
        if (!l->input_ok || !x->contract || x->power!=SINK || x->mv!=20000 ||
            x->ma!=3000 || x->ma>l->sink_ma ||
            demand>54000u /* 20 V, 3 A, at most 90% after conversion */) return p;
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
    p.fpga=BETTY_POLICY_KEY|flags;
    return p;
}
