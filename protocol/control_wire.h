// SPDX-License-Identifier: MIT
#ifndef BETTY_CONTROL_WIRE_H
#define BETTY_CONTROL_WIRE_H

#include "control_v1.pb.h"

#define BETTY_CONTROL_PROTOCOL "betty.control.v1"
#define BETTY_CONTROL_MAX_BYTES 14u
#define BETTY_SEND_ROW_MAX 108u

// Slot and destination indexes are zero-based across the rack.
// Each word contains level in tenths + 800, pre at bit 10 and raw at bit 11.
// The source slot selects the exact cross-unit default, shared with the UI.
size_t betty_pack_sends(uint8_t *dst, size_t capacity, const uint16_t *words,
                        size_t count, size_t source);
bool betty_unpack_sends(uint16_t *words, size_t count, size_t source,
                        const uint8_t *src, size_t length);

// Decode only a complete, bounded frame. This never grants authorization.
bool betty_control_decode(const uint8_t *bytes, size_t length, betty_v1_Command *out);
size_t betty_control_reply(uint8_t *bytes, size_t capacity, const betty_v1_Result *result);

#endif
