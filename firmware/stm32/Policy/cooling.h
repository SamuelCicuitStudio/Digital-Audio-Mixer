// SPDX-License-Identifier: MIT
#ifndef BETTY_COOLING_H
#define BETTY_COOLING_H
#include "power_policy.h"

// No permission to control mains. These are observations for the DC load gate.
enum cooling_status { SPINUP, PROBE_FAULT, FAN_FAULT, OVER_TEMP, COOLING_READY };
struct cooling {
    uint32_t window_ms, edges, sampled_ms, rpm;
    int16_t inlet_dc;
    uint8_t duty_pct;
    enum cooling_status status;
    bool started, tach_good;
};
void betty_cooling_sample(struct cooling *c, uint32_t now, uint32_t edges,
                          uint16_t adc, bool valid, bool variable_speed);
uint32_t betty_thermal_limit(const struct cooling *c, uint32_t now);
struct plan betty_supervise(struct supervisor *state, const struct limits *limits,
                            const struct snapshot *in, const struct cooling *c,
                            const struct dc_monitor *dc, uint32_t now, bool cooling_qualified);
#endif
