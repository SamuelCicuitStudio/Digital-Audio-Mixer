// SPDX-License-Identifier: MIT
#ifndef BETTY_POWER_POLICY_H
#define BETTY_POWER_POLICY_H
#include <stdbool.h>
#include <stdint.h>

enum partner { EMPTY, COMPUTER, CHARGER, HANDSET, DRIVE, MIDI, AUDIO_BOX };
enum data_role { NO_DATA, UFP, DFP };
enum power_role { DETACHED, SINK, SOURCE };
enum outcome { HOLD, LOCAL, COMPUTER_AUDIO, CHARGE, STORAGE,
               MIDI_INPUT, HOST_AUDIO, NO_BUDGET, TRIP, NEED_AC, NEGOTIATE };
enum {
    MIX=1u, LOCAL_AC=2u, IMPORT=4u, EXPORT=8u, RACK=16u, UAC_DEVICE=32u,
    UAC_HOST=64u, POWER_ONLY=128u, MSC_HOST=256u, MIDI_HOST=512u
};
#define BETTY_HOST_RESERVE_MW 18000u
// Provisional software timeout. Verify against the U104 boot image.
#define BETTY_HOST_BOOT_MS 1000u
#define BETTY_POLICY_KEY 0xb7d00000u
#define BETTY_LIMITED_KEY 0xb8000000u
#define BETTY_LIMITED_AUDIO 0x01000000u
// Supply the active fixed PDO and corresponding fixed-current RDO from
// the same fresh attachment, never advertised capabilities or UI values.
bool betty_fixed_contract(uint32_t pdo, uint32_t rdo, unsigned position, unsigned mv);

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
    // Separate worst bus loads for 0..4 powered sockets (every allowed split).
    uint32_t limited_mw[5];
    bool limited_ok;
    uint32_t sink_bus_mw; // validated lower bound after losses and protection
    uint32_t host_bus_mw; // qualified upper bound including startup, VCONN and local logic
};
// Independent HOST port. HANDSET is charge-only unless it enumerates
// as a supported peripheral and is classified by that class.
struct host_snapshot {
    enum partner partner;
    enum power_role power;
    enum data_role data;
    bool fresh, fault, source_path, enumerated, high_speed, charge_only;
    uint16_t mv, ma;
    bool probe_requested; // rising edge requests a single detector startup
};
struct snapshot {
    struct host_snapshot host;
    // Remaining port observations belong to COMPUTER.
    enum partner partner;
    enum power_role power;
    enum data_role data;
    bool fresh, fault, ac_good, rails_good, rack, rack_owner, charge_only;
    bool contract, sink_path, source_path, enumerated, high_speed;
    uint16_t mv, ma;
    bool fixed_verified; // includes matching current PDO/RDO and successful PS_RDY
    bool confirm_limited; // momentary operator action for this attachment, never saved
    uint16_t p48, aux;    // physically requested powered positions, low 12 bits
};
struct plan {
    enum outcome host_mode;
    enum data_role host_data;
    enum power_role host_power;
    enum outcome mode;
    enum data_role want_data;
    enum power_role want_power;
    uint16_t offer_ma;
    uint32_t fpga;
    bool permit_in, permit_out, limited;
    bool computer_attach; // USB enumeration only. Streaming requires COMPUTER_AUDIO and FPGA acknowledgement.
    bool host_supply; // U82 P17, separate from attached accessory and FPGA export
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
// A matching readback is necessary before other, independent safety checks.
bool betty_grant_matches(const struct plan *plan, uint32_t core, uint32_t limited);
struct betty_watchdog { uint32_t last_ms; bool active, high, tripped; };
bool betty_watchdog_level(struct betty_watchdog *wd, const struct plan *plan,
    uint32_t core, uint32_t limited, uint32_t started_ms, uint32_t now_ms, bool read_ok);
struct supervisor {
    bool had_ac, require_detach, fault_latched;
    bool limited_armed, confirm_down;
    uint16_t active_mv;
    bool probe_down, probing;
    uint32_t probe_started_ms;
};
struct plan betty_step(struct supervisor *state, const struct limits *limits,
                       const struct snapshot *in, uint32_t now_ms);
#endif
