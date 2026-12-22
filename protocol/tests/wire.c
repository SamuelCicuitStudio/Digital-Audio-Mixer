// SPDX-License-Identifier: MIT
// Test harness only. Text input keeps the host process portable on Windows.
#include "control_wire.h"
#include "control.h"
#include <assert.h>
#include <inttypes.h>
#include <stdio.h>
#include <string.h>

static void print_bytes(const uint8_t *bytes, size_t n) {
    for (size_t i = 0; i < n; ++i) printf("%02x", (unsigned)bytes[i]);
    putchar('\n');
}

static void row(unsigned source, const uint8_t *bytes, size_t n) {
    uint16_t words[72] = {0};
    uint8_t packed[BETTY_SEND_ROW_MAX];
    const size_t count = n * 2 / 3;
    if (!betty_unpack_sends(words, count, source, bytes, n)) {
        assert(!words[0]);
        puts("-");
        return;
    }
    assert(!betty_pack_sends(packed, n - 1, words, count, source));
    assert(betty_pack_sends(packed, n, words, count, source) == n);
    assert(!memcmp(bytes, packed, n));
    for (size_t i = 0; i < count; i++) printf("%03x", (unsigned)words[i]);
    putchar('\n');
}

static void command(const uint8_t *bytes, size_t n) {
    betty_v1_Command c;
    if (!betty_control_decode(bytes, n, &c)) {
        assert(!c.which_operation && !c.request_id);
        puts("-");
        return;
    }
    unsigned arg = c.which_operation == 3 ? c.operation.mute_slot :
                   c.which_operation == 4 ? c.operation.unmute_slot : c.operation.wired_only;
    if (c.which_operation == betty_v1_Command_wired_only_tag) {
        for (enum ingress path = LINK_NONE; path <= LINK_RACK; ++path) {
            struct control_session s = {path, true, true, true, true};
            assert(betty_allow_wired_only(&s) == (path == LINK_ETHERNET || path == LINK_USB_NET));
            s.current = false;
            assert(!betty_allow_wired_only(&s));
        }
    }
    printf("%u %u ", (unsigned)c.which_operation, arg);
    betty_v1_Result result = {c.request_id, c.expected_revision,
                              (betty_v1_Result_Status)(c.request_id % 9)};
    uint8_t out[BETTY_CONTROL_MAX_BYTES];
    assert(!betty_control_reply(out, 5, &result));
    size_t used = betty_control_reply(out, sizeof out, &result);
    assert(used >= 6 && used <= 14);
    print_bytes(out, used);
}

int main(void) {
    char line[300];
    while (fgets(line, sizeof line, stdin)) {
        unsigned source, v;
        uint8_t bytes[128];
        assert(sscanf(line, "%2x", &source) == 1);
        size_t n = strcspn(line, "\r\n") / 2 - 1;
        assert(n <= sizeof bytes);
        for (size_t i = 0; i < n; i++) {
            assert(sscanf(line + 2 + 2 * i, "%2x", &v) == 1);
            bytes[i] = (uint8_t)v;
        }
        if (source == 255) command(bytes, n);
        else row(source, bytes, n);
    }
    return 0;
}
