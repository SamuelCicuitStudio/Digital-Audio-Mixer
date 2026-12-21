// SPDX-License-Identifier: MIT
#include "udp.hpp"

namespace betty::ethernet {
namespace {
bool address(const char* text,sockaddr_in& out) {
    out.sin_family=AF_INET;
    out.sin_port=htons(port);
    if(!text || InetPtonA(AF_INET,text,&out.sin_addr)!=1) return false;
    const auto ip=ntohl(out.sin_addr.s_addr);
    return ip>=0x01000000u && ip<0xe0000000u;
}
}
bool Udp::open(const char* local,const char* remote) {
    if(initialized_) { error_=WSAEALREADY; return false; }
    WSADATA data{};
    error_=WSAStartup(MAKEWORD(2,2),&data);
    if(error_) return false;
    initialized_=true;
    sockaddr_in here{},peer{};
    if(!address(local,here) || !address(remote,peer) ||
       here.sin_addr.s_addr==peer.sin_addr.s_addr) return fail(WSAEINVAL);
    socket_=socket(AF_INET,SOCK_DGRAM,IPPROTO_UDP);
    if(socket_==INVALID_SOCKET) return fail(WSAGetLastError());
    DWORD enabled=1;
    const auto option=reinterpret_cast<const char*>(&enabled);
    if(setsockopt(socket_,SOL_SOCKET,SO_EXCLUSIVEADDRUSE,option,sizeof(enabled)) ||
       setsockopt(socket_,IPPROTO_IP,IP_DONTFRAGMENT,option,sizeof(enabled)) ||
       bind(socket_,reinterpret_cast<const sockaddr*>(&here),sizeof(here)) ||
       connect(socket_,reinterpret_cast<const sockaddr*>(&peer),sizeof(peer)))
        return fail(WSAGetLastError());
    u_long nonblocking=1;
    if(ioctlsocket(socket_,FIONBIO,&nonblocking)) return fail(WSAGetLastError());
    return true;
}
void Udp::close() {
    if(socket_!=INVALID_SOCKET) closesocket(socket_);
    socket_=INVALID_SOCKET;
    if(initialized_) WSACleanup();
    initialized_=false;
}
Io Udp::io_error() {
    error_=WSAGetLastError();
    if(error_==WSAEWOULDBLOCK) return Io::would_block;
    if(error_==WSAEMSGSIZE) return Io::oversized;
    return Io::fault;
}
Io Udp::send(const Datagram& packet) {
    if(!packet.size || packet.size>packet.bytes.size()) {
        error_=WSAEINVAL;
        return Io::fault;
    }
    const auto n=::send(socket_,reinterpret_cast<const char*>(packet.bytes.data()),
                        static_cast<int>(packet.size),0);
    if(n==SOCKET_ERROR) return io_error();
    if(static_cast<size_t>(n)!=packet.size) { error_=WSAEMSGSIZE; return Io::fault; }
    return Io::success;
}
Io Udp::receive(Datagram& packet) {
    packet.size=0;
    const auto n=::recv(socket_,reinterpret_cast<char*>(packet.bytes.data()),
                        static_cast<int>(packet.bytes.size()),0);
    if(n==SOCKET_ERROR) return io_error();
    packet.size=static_cast<size_t>(n);
    return Io::success;
}
} // namespace betty::ethernet
