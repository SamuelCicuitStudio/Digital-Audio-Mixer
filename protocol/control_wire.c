// SPDX-License-Identifier: MIT
#include "control_wire.h"
#include <pb_decode.h>
#include <pb_encode.h>
#include <string.h>

static uint16_t send_default(size_t source, size_t dest) {
    return source / 12 == dest / 12 ? 1024u : 3072u;
}

size_t betty_pack_sends(uint8_t *dst, size_t capacity, const uint16_t *words,
                        size_t count, size_t source) {
    if (!dst || !words || count > 72 || source >= count || count % 12 ||
        capacity < count * 3 / 2) return 0;
    for (size_t i = 0; i < count; ++i)
        if (words[i] > 4095 || (words[i] & 1023u) > 900) return 0;
    for (size_t i = 0; i < count; i += 2) {
        uint16_t a = words[i] ^ send_default(source, i);
        uint16_t b = words[i + 1] ^ send_default(source, i + 1);
        *dst++ = (uint8_t)a;
        *dst++ = (uint8_t)((a >> 8) | (b << 4));
        *dst++ = (uint8_t)(b >> 4);
    }
    return count * 3 / 2;
}

bool betty_unpack_sends(uint16_t *words, size_t count, size_t source,
                        const uint8_t *src, size_t length) {
    if (!words || !src || count > 72 || source >= count || count % 12 ||
        length != count * 3 / 2) return false;
    // Validate before writing so even a corrupt last slot leaves the old row intact.
    for (size_t i = 0; i < length; i += 3)
        if ((src[i] | ((src[i + 1] & 3u) << 8)) > 900 ||
            ((src[i + 1] >> 4) | ((src[i + 2] & 63u) << 4)) > 900) return false;
    for (size_t i = 0; i < count; i += 2, src += 3) {
        words[i] = (src[0] | ((src[1] & 15u) << 8)) ^ send_default(source, i);
        words[i + 1] = ((src[1] >> 4) | (src[2] << 4)) ^ send_default(source, i + 1);
    }
    return true;
}

bool betty_control_decode(const uint8_t *bytes, size_t length, betty_v1_Command *out) {
    if (!out) return false;
    const betty_v1_Command empty = betty_v1_Command_init_zero;
    *out = empty;
    if (!bytes || length < 6 || length > BETTY_CONTROL_MAX_BYTES) return false;
    betty_v1_Command command = empty;
    pb_istream_t input = pb_istream_from_buffer(bytes, length);
    if (!pb_decode(&input, betty_v1_Command_fields, &command) ||
        input.bytes_left || !command.request_id) return false;
    switch (command.which_operation) {
        case betty_v1_Command_mute_slot_tag:
            if (!command.operation.mute_slot || command.operation.mute_slot > 12) return false;
            break;
        case betty_v1_Command_unmute_slot_tag:
            if (!command.operation.unmute_slot || command.operation.unmute_slot > 12) return false;
            break;
        case betty_v1_Command_wired_only_tag:
            if (!command.operation.wired_only) return false;
            break;
        default: return false;
    }
    // Our v1 profile requires ordered fields and minimal unsigned varints.
    // Reject duplicate fields, unknown tags, aliases and multiple operations.
    uint8_t normalized[BETTY_CONTROL_MAX_BYTES];
    pb_ostream_t output = pb_ostream_from_buffer(normalized, sizeof normalized);
    if (!pb_encode(&output, betty_v1_Command_fields, &command) ||
        output.bytes_written != length || memcmp(bytes, normalized, length)) return false;
    *out = command;
    return true;
}

size_t betty_control_reply(uint8_t *bytes, size_t capacity, const betty_v1_Result *result) {
    if (!bytes || !result || !result->request_id ||
        (unsigned)result->status > betty_v1_Result_Status_UNAVAILABLE) return 0;
    pb_ostream_t output = pb_ostream_from_buffer(bytes, capacity);
    return pb_encode(&output, betty_v1_Result_fields, result) ? output.bytes_written : 0;
}
