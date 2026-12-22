// SPDX-License-Identifier: MIT
#include "pcie/transfers.hpp"
#include <cstdio>
#include <cstdlib>
#include <fstream>
extern "C" {
#include "live_spi.h"
}

using namespace betty;
using namespace betty::pcie;
#define CHECK(x) do { if(!(x)) {std::fprintf(stderr,"Supervisor failure at line %d\n",__LINE__); std::exit(EXIT_FAILURE);} } while(false)
struct Observation { uint32_t spi,token,state; };

void exercise(const std::array<Observation,5>& trace,bool ac,bool veto) {
    // Synthetic test budgets, not hardware release values.
    betty_transport stm{};
    betty_transport_sample sample{};
    sample.attachment=31;
    sample.tunnel=sample.power_ok=sample.sai_stopped=sample.operator_request=sample.crc_valid=true;
    sample.required_mw=60000;
    sample.available_mw=80000;
    sample.ac=ac;
    sample.computer_full=sample.cable_data_ok=true;
    const Selection s{{Path::native,Layout::universal,96000,1,{0xff}},128,42,7,{42}};
    Transfers engine;
    Ticket capture{},playback{};
    CHECK(engine.begin(s,0,50)==Reason::none);
    Report report{};
    report.actual=s;
    report.attempt=engine.attempt();
    report.attached=report.clock_locked=report.exact_format=true;
    report.expires_ms=30;
    Packet packet{};
    for(unsigned i=0;i<trace.size();++i) {
        const auto& obs=trace[i];
        sample.now_ms=sample.observed_ms=i+1;
        sample.fpga=obs.spi;
        // A second supply still reports enough power when local AC drops.
        if(veto && i==3) sample.ac=false;
        const auto command=betty_transport_step(&stm,&sample,i==0 ? 2 : 0);
        if(!ac) {
            CHECK(!command && stm.phase==BETTY_IDLE);
            continue;
        }
        if(i==0) {
            CHECK(command==0xb7010002 && stm.phase==BETTY_OFFER);
            continue;
        }
        report.sequence=i;
        report.sai_stopped=sample.sai_stopped;
        report.tunnel_authorized=sample.tunnel;
        report.power_admitted=report.native_budget_verified=sample.power_ok;
        report.local_ac=sample.ac;
        report.native_session=static_cast<uint16_t>(command);
        report.owner_granted=command!=0;
        report.active=stm.phase==BETTY_PCIE;
        report.endpoint={BETTY_ABI_V1,obs.token,obs.state,obs.token,true,true};
        const auto decision=engine.observe(report,i+1);
        if(i==4 || (veto && i==3)) {
            // Simulated BAR still reads active while SPI already reports
            // loss. A stale BAR alone must never keep PCM delivery alive.
            CHECK(obs.state==23 && !command && stm.phase==BETTY_IDLE);
            CHECK(decision.teardown && !decision.deliver && !decision.heartbeat);
            Ticket canceled{};
            CHECK(engine.playback(canceled,packet,12,i+1)==Result::inactive && packet==Packet{});
            CHECK(!engine.drained(report.attempt,true));
            CHECK(engine.recorded(capture,nullptr,0,false,i+1)==Result::inactive);
            if(!veto) {
                CHECK(!engine.drained(report.attempt,true));
                CHECK(engine.played(playback,packet.size(),true,i+1)==Result::inactive);
            }
            CHECK(engine.drained(report.attempt,true));
            return;
        }
        CHECK(!decision.teardown && decision.heartbeat==obs.token);
        if(i==1) {
            CHECK(!decision.deliver && command==0xb7010002 && stm.phase==BETTY_PREFILL);
            CHECK(engine.capture(capture,12,i+1)==Result::ok);
            CHECK(engine.playback(playback,packet,12,i+1)==Result::ok);
            CHECK(engine.played(playback,packet.size(),true,i+1)==Result::ok);
        }
        if(i==2) CHECK(!decision.deliver && command==0xb7030002 && stm.phase==BETTY_COMMIT);
        if(i==3) {
            CHECK(decision.deliver && command==0xb7030002 && stm.phase==BETTY_PCIE);
            Planes<const int32_t> silence{};
            silence.attempt=report.attempt;
            CHECK(engine.submit(silence,i+1)==Result::ok);
            CHECK(engine.playback(playback,packet,12,i+1)==Result::ok);
            CHECK(engine.pending()==2);
        }
    }
    CHECK(!ac);
}
int main(int argc,char** argv) {
    CHECK(argc==2);
    std::ifstream in(argv[1]);
    std::array<Observation,5> trace{};
    for(auto& s:trace) CHECK(in>>std::hex>>s.spi>>s.token>>s.state);
    in>>std::ws;
    CHECK(in.eof());
    for(bool ac:{false,true}) for(bool veto:{false,true}) exercise(trace,ac,veto);
    std::puts("PASS STM32 and PCIe RTL grant trace, AC only, USB denial, AC loss, withdrawal and stale BAR");
}
