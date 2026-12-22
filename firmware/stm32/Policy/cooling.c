// SPDX-License-Identifier: MIT
#include "cooling.h"

// Nominal NTCLE100E3103JB0. 10k pull-up to the 12-bit ADC reference.
// -20 through 100 C every 5 C. Round interpolation towards hotter air.
// The final guard band must include probe tolerance and location error.
static int16_t inlet(uint16_t adc)
{
    static const uint16_t codes[]={
        3745,3635,3501,3343,3162,2960,2742,2513,2279,2048,1823,1611,1415,
        1236,1076,934,809,701,607,526,456,396,345,300,263
    };
    for (int i=1; i<25; i++) {
        if (adc>=codes[i]) {
            int width=codes[i-1]-codes[i];
            return (int16_t)(-200+50*i-50*(adc-codes[i])/width);
        }
    }
    return 1000;
}

void betty_cooling_sample(struct cooling *c, uint32_t now, uint32_t edges,
                          uint16_t adc, bool valid, bool variable_speed)
{
    // A gap discards the entire tach window. A single fresh sample cannot
    // revive an old RPM. Counter and millisecond arithmetic wrap together.
    if (!c->started || now-c->sampled_ms>250u) {
        *c=(struct cooling){.started=true,.window_ms=now,.edges=edges};
    }
    c->sampled_ms=now;
    c->duty_pct=100;
    uint32_t dt=now-c->window_ms;
    if (dt>=1000u) {
        uint64_t rpm=(uint64_t)(edges-c->edges)*30000u/dt; // 2 pulses/rev
        c->rpm=rpm>UINT32_MAX ? UINT32_MAX : (uint32_t)rpm;
        c->tach_good=rpm>=1000 && rpm<=6000;
        c->edges=edges;
        c->window_ms=now;
        c->status=c->tach_good ? COOLING_READY : FAN_FAULT;
    }
    if (!valid || adc>3745 || adc<263) {
        c->status=PROBE_FAULT;
        c->tach_good=false;
        c->window_ms=now;
        c->edges=edges;
        return;
    }
    c->inlet_dc=inlet(adc);
    if (c->inlet_dc>700) {
        c->status=OVER_TEMP;
        c->tach_good=false;
        c->window_ms=now;
        c->edges=edges;
    } else if (c->tach_good) {
        c->status=COOLING_READY;
        // Disabled pending acoustic, start and stall tests in the lid-on unit.
        if (variable_speed && c->inlet_dc<500)
            c->duty_pct=c->inlet_dc<=300 ? 60 : (uint8_t)(60+(c->inlet_dc-300)/5);
    }
}

uint32_t betty_thermal_limit(const struct cooling *c, uint32_t now)
{
    if (!c->started || !c->tach_good || c->status!=COOLING_READY ||
        now-c->sampled_ms>250u || c->inlet_dc>700) return 0;
    if (c->inlet_dc<=500) return 65000u;
    return 65000u*(900u-(uint32_t)c->inlet_dc)/400u;
}

struct plan betty_supervise(struct supervisor *s, const struct limits *limits,
                            const struct snapshot *x, const struct cooling *c,
                            const struct dc_monitor *dc, uint32_t now, bool qualified)
{
    struct limits l=*limits;
    uint32_t cap=qualified && betty_dc_matches(dc,now,x->ac_good)
        ? betty_thermal_limit(c,now) : 0;
    if (l.ac_mw>cap) l.ac_mw=cap;
    if (l.sink_bus_mw>cap) l.sink_bus_mw=cap;
    if (!cap) l.mixer_mw=0; // block USB-only operation on cooling failure too
    // Keep processing faults and AC loss during holds.
    return betty_step(s,&l,x,now);
}
