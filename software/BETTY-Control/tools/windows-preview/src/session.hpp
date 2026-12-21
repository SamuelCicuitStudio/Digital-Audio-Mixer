// SPDX-License-Identifier: MIT
#pragma once
#include <cstdint>
#include <map>
#include <set>
#include <string>

namespace betty::control {
enum class Interface { wifi, network, usb_management };
enum class Access { none, musician, engineer, administrator };

// Discovery results describe reachability only. Discard the scan after its TTL.
// A selected serial still requires device authentication and a fresh snapshot.
class Discovery {
    std::map<std::string,std::set<Interface>> devices;
public:
    void observe(const std::string& serial,Interface path) {
        if(!serial.empty()) devices[serial].insert(path);
    }
    std::size_t units() const { return devices.size(); }
    bool reachable(const std::string& serial,Interface path) const {
        const auto it=devices.find(serial);
        return it!=devices.end() && it->second.count(path)!=0;
    }
};

// UI policy for an offline session. All commands must also be authorised by
// STM32. In particular, the authenticated interface must be observed there.
class Session {
    std::string selected;
    Interface path=Interface::wifi;
    Access access=Access::none;
    std::uint64_t generation=0, revision=0;
    bool synced=false;
public:
    void disconnect() {
        ++generation;
        selected.clear();
        access=Access::none;
        synced=false;
    }
    std::uint64_t select(const std::string& serial,Interface route) {
        disconnect();
        selected=serial;
        path=route;
        return generation;
    }
    bool authenticated(std::uint64_t attempt,const std::string& serial,Access role) {
        if(attempt!=generation || serial.empty() || selected!=serial) return false;
        access=role;
        synced=false;
        return role!=Access::none;
    }
    bool snapshot(std::uint64_t attempt,std::uint64_t version) {
        if(attempt!=generation || access==Access::none || (synced && version<revision))
            return false;
        revision=version;
        synced=true;
        return true;
    }
    bool editMix(std::uint64_t attempt,std::uint64_t version) const {
        return synced && attempt==generation && version==revision &&
            (access==Access::administrator || access==Access::engineer);
    }
    bool disableWifi(std::uint64_t attempt,std::uint64_t version) const {
        return editMix(attempt,version) && access==Access::administrator &&
            (path==Interface::network || path==Interface::usb_management);
    }
};
}
