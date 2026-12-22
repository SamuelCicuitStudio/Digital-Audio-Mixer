// SPDX-License-Identifier: MIT
#ifndef BETTY_UPDATE_H
#define BETTY_UPDATE_H
#include <stdint.h>
#include <stdbool.h>

enum target { SUPERVISOR=1, FABRIC=2, RADIO=4, FX3_BRIDGE=8, ALL_TARGETS=15 };
enum transport { LOCAL_UPLOAD=1, USB_DRIVE=2, STATION_FETCH=3 };
enum update_phase { IDLE_UPDATE, STAGING, VERIFY, REVIEW, TRIAL, RESTORE, COMMIT };
// RADIO is one versioned target with two required extents, code and SPIFFS.
enum update_extent { MCU_IMAGE, FPGA_IMAGE, RADIO_IMAGE, FX3_IMAGE, RADIO_WEB, EXTENT_COUNT };
// The first four extents correspond to target bits. SPIFFS follows the images.
#define BETTY_TARGET_COUNT 4u
#define BETTY_FX3_SLOT 0x80000u
#define BETTY_RADIO_SLOT 0x1a0000u
#define BETTY_WEB_SLOT 0x50000u
struct release {
    uint32_t version[BETTY_TARGET_COUNT], size[EXTENT_COUNT], board_id;
    unsigned targets;
};
// Trusted installer observations, not fields supplied by a client.
struct evidence {
    bool admin, stable_ac, stopped, isolated, local_unit;
    bool trusted_manifest, image_hashes, compatible_set, confirmed_by_operator;
    bool fx3_recovery_ready; // local boot, staging and rollback proof only
    bool rollback_ready, persisted_trial, trial_timed_out;
    unsigned healthy;
};
struct update {
    enum update_phase phase;
    enum transport source;
    struct release candidate;
    uint32_t received[EXTENT_COUNT];
};
bool begin_update(struct update *u, enum transport source, const struct release *r,
                  const struct release *current, const struct evidence *e);
bool accept_extent(struct update *u, unsigned index, uint32_t offset, uint32_t bytes);
void advance_update(struct update *u, const struct evidence *e);
#endif
