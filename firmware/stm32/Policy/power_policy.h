// SPDX-License-Identifier: MIT
#ifndef BETTY_POWER_POLICY_H
#define BETTY_POWER_POLICY_H
#include <stdbool.h>
#include <stdint.h>

enum partner { EMPTY, COMPUTER, CHARGER, HANDSET, DRIVE, MIDI, AUDIO_BOX };
enum data_role { NO_DATA, UFP, DFP };
enum power_role { DETACHED, SINK, SOURCE };
enum outcome { HOLD, LOCAL, COMPUTER_AUDIO, CHARGE, PHONE_AUDIO, STORAGE,
               MIDI_INPUT, HOST_AUDIO, NO_BUDGET, TRIP, NEED_AC, NEGOTIATE };
enum {
    MIX=1u, LOCAL_AC=2u, IMPORT=4u, EXPORT=8u, RACK=16u, UAC_DEVICE=32u,
    UAC_HOST=64u, POWER_ONLY=128u, MSC_HOST=256u, MIDI_HOST=512u
};
#define BETTY_POLICY_ADDR 0x0c00u
#define BETTY_POLICY_KEY 0xb7d00000u

// Values come from the PD controller and board monitors, never the UI.
// The capabilities are signed-off board limits. Leave zero until qualified.
struct limits {
    uint32_t ac_mw, mixer_mw, reserve_mw;
    uint16_t sink_ma, source_ma;
    bool input_ok, output_ok, device_ok, msc_ok, midi_ok, audio_host_ok;
    // Total DC-bus load at each input count 0..12, excluding reserve.
    // Each entry covers the worst valid patch, including eligible P48,
    // loaded AUX, fixed outputs, cooling, startup and conversion losses.
    uint32_t patch_mw[13];
};
struct snapshot {
    enum partner partner;
    enum power_role power;
    enum data_role data;
    bool fresh, fault, ac_good, rails_good, rack, rack_owner, charge_only;
    bool contract, sink_path, source_path, enumerated, high_speed;
    uint16_t mv, ma;
};
struct plan {
    enum outcome mode;
    enum data_role want_data;
    enum power_role want_power;
    uint16_t offer_ma;
    uint32_t fpga;
    bool permit_in, permit_out;
};
// U82.17 is upstream of D13. A logic observation of AC-derived 24 V
// can veto a role. It cannot qualify the supply, or prove safe isolation.
enum dc_state { DC_UNKNOWN, DC_SETTLING, DC_ABSENT, DC_PRESENT };
struct dc_monitor {
    enum dc_state state;
    uint32_t started_ms, sampled_ms;
    bool high;
};
void betty_dc_sample(struct dc_monitor *d, uint32_t now, bool read_ok,
                     uint8_t direction, uint8_t polarity, uint8_t input);
bool betty_dc_matches(const struct dc_monitor *d, uint32_t now, bool ac_good);
struct supervisor {
    bool had_ac, require_detach, fault_latched;
};
struct plan betty_step(struct supervisor *state, const struct limits *limits,
                       const struct snapshot *in);
#endif
