// SPDX-License-Identifier: MIT
#pragma once
#include "pcm.hpp"
#include <winsock2.h>
#include <ws2tcpip.h>

namespace betty::ethernet {
constexpr unsigned port=40112;
enum class Io { success, would_block, oversized, fault };

// One explicitly selected local address and remote peer. Never bind ANY or
// discover a gateway from the first packet. Both directions use BP1 port 40112.
class Udp {
    SOCKET socket_=INVALID_SOCKET;
    int error_=0;
    bool initialized_=false;
    bool fail(int code) {
        error_=code;
        close();
        return false;
    }
    Io io_error();
public:
    Udp()=default;
    Udp(const Udp&)=delete;
    Udp& operator=(const Udp&)=delete;
    ~Udp() { close(); }
    bool open(const char* local,const char* remote);
    int error() const { return error_; }
    void close();
    Io send(const Datagram& packet);
    Io receive(Datagram& packet);
};
} // namespace betty::ethernet
