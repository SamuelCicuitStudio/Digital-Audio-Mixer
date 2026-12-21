// SPDX-License-Identifier: MIT
#pragma once
#include "session.hpp"
#include <memory>
#include <vector>

namespace betty::usb {
struct Device {
    std::wstring id, name;
    GUID container{};
    Direction direction{};
};
struct Probe {
    Support shared=Support::unavailable, exclusive=Support::unavailable;
    REFERENCE_TIME normal{}, minimum{};
};
// Initialize COM on the calling thread before using these interfaces.
// Discovery does not open streams or assign a device to a serial.
HRESULT enumerate(std::vector<Device>& devices);
HRESULT probe(const Device& device,const Plan& request,Probe& result);
std::unique_ptr<Driver> make_wasapi();
} // namespace betty::usb
