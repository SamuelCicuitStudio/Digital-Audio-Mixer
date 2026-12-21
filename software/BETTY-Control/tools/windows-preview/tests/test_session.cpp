// SPDX-License-Identifier: MIT
#include "session.hpp"
#include <cstdio>
#include <cstdlib>
using namespace betty::control;
#define CHECK(c) do { if(!(c)) {std::fprintf(stderr,"Failure at %d\n",__LINE__); return EXIT_FAILURE;} } while(false)
int main() {
    Discovery scan;
    scan.observe("A",Interface::network);
    scan.observe("A",Interface::wifi);
    scan.observe("B",Interface::usb_management);
    scan.observe("",Interface::network);
    CHECK(scan.units()==2 && scan.reachable("A",Interface::wifi));
    CHECK(!scan.reachable("B",Interface::wifi));
    Session session;
    for(auto path : {Interface::wifi, Interface::network, Interface::usb_management}) {
        for(auto role : {Access::musician,Access::engineer,Access::administrator}) {
            auto a=session.select("A",path);
            CHECK(!session.editMix(a,1) && !session.snapshot(a,1));
            CHECK(!session.authenticated(a,"B",role));
            CHECK(session.authenticated(a,"A",role));
            CHECK(!session.editMix(a,1) && session.snapshot(a,2));
            CHECK(!session.snapshot(a,1) && !session.editMix(a,1));
            CHECK(session.editMix(a,2)==(role!=Access::musician));
            CHECK(session.disableWifi(a,2)==(path!=Interface::wifi && role==Access::administrator));
            auto b=session.select("B",path);
            CHECK(!session.snapshot(a,3) && !session.authenticated(a,"A",role));
            CHECK(!session.editMix(a,2) && !session.editMix(b,2));
            session.disconnect();
            CHECK(!session.authenticated(b,"B",role));
        }
    }
    std::puts("PASS discovery, 9 path/role combinations, stale replies and reconnect");
}
