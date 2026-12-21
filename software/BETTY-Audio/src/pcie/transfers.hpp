// SPDX-License-Identifier: MIT
#pragma once
#include "periods.hpp"
#include <cstddef>

namespace betty::pcie {
// One serialized audio worker owns this object. Record this ticket in the
// OS request context. The endpoint never supplies a host ticket or pointer.
enum class Direction { playback, capture };
struct Ticket {
    uint64_t attempt{}, number{};
    Direction direction{};
};

// Track submitted audio periods separately from the driver's descriptor
// queues. The caller owns the actual transfers and must report every terminal
// completion, including failed submissions and cancellations during drain.
class Transfers {
    static constexpr unsigned depth=8;
    struct Slot {
        uint64_t number{}, deadline{};
        bool posted{};
    };
    struct Queue {
        std::array<Slot,depth> slots{};
        uint64_t next=1;
        Slot& at(uint64_t n) { return slots[(n-1)%depth]; }
    };
    Periods periods_;
    Queue tx_,rx_;
    std::array<Packet,depth> captured_{};
    uint64_t read_=1;

    bool timed_out(uint64_t now) const {
        for(const auto* queue:{&tx_,&rx_})
            for(const auto& slot:queue->slots)
                if(slot.number && now>=slot.deadline) return true;
        return false;
    }
    Result prepare(Queue& q,uint64_t deadline,uint64_t now) {
        const auto result=poll(now);
        if(result!=Result::ok) return result;
        if(deadline<=now || q.next==UINT64_MAX) return Result::invalid;
        return q.at(q.next).number ? Result::busy : Result::ok;
    }
    Ticket post(Queue& q,Direction direction,uint64_t deadline) {
        const auto number=q.next++;
        q.at(number)={number,deadline,true};
        return {attempt(),number,direction};
    }
    Result finish(Queue& q,Direction dir,const Ticket& ticket,const Packet* data,
                  std::size_t bytes,bool success,uint64_t now) {
        if(!ticket.number || ticket.direction!=dir || ticket.attempt!=attempt())
            return Result::stale;
        auto& slot=q.at(ticket.number);
        if(!slot.posted || ticket.number!=slot.number) return Result::stale;
        // Retire even the request which caused the fault. Other requests
        // retain their identity until the OS has returned each of them.
        slot.posted=false;
        if(phase()==Phase::draining) {
            slot={};
            return Result::inactive;
        }
        const auto state=poll(now);
        if(state!=Result::ok) return state;
        if(!success || bytes!=BETTY_PERIOD_BYTES ||
           (dir==Direction::capture && !data)) {
            stop();
            return Result::corrupt;
        }
        if(dir==Direction::capture)
            captured_[(ticket.number-1)%depth]=*data;
        else slot={};
        return Result::ok;
    }
public:
    Transfers()=default;
    Transfers(const Transfers&)=delete;
    Transfers& operator=(const Transfers&)=delete;
    Phase phase() const { return periods_.phase(); }
    uint64_t attempt() const { return periods_.attempt(); }
    unsigned pending() const {
        unsigned n=0;
        for(const auto* q:{&tx_,&rx_})
            for(const auto& slot:q->slots) n+=slot.posted;
        return n;
    }
    Reason begin(const Selection& s,uint64_t now,uint64_t deadline) {
        return periods_.begin(s,now,deadline);
    }
    Decision observe(const Report& r,uint64_t now) {
        if((phase()==Phase::preparing || phase()==Phase::running) && timed_out(now)) {
            stop();
            return {Reason::expired,0,false,true};
        }
        return periods_.observe(r,now);
    }
    // Call from the monotonic timer even if both queues have stalled.
    Result poll(uint64_t now) {
        if(phase()==Phase::draining || phase()==Phase::stopped) return Result::inactive;
        if(timed_out(now)) {
            stop();
            return Result::expired;
        }
        return periods_.poll(now);
    }
    Result submit(const Planes<const int32_t>& samples,uint64_t now) {
        if(samples.attempt!=attempt()) return Result::stale;
        const auto state=poll(now);
        return state==Result::ok ? periods_.submit_planar(samples,now) : state;
    }
    // A full ring must not advance the playback cursor. The first transfer
    // during the offer is the single silent period permitted by the FPGA.
    Result playback(Ticket& ticket,Packet& data,uint64_t deadline,uint64_t now) {
        ticket={};
        data={};
        auto state=prepare(tx_,deadline,now);
        if(state!=Result::ok) return state;
        state=phase()==Phase::preparing ? periods_.prime(data,now) : periods_.next(data,now);
        if(state==Result::ok) ticket=post(tx_,Direction::playback,deadline);
        return state;
    }
    Result capture(Ticket& ticket,uint64_t deadline,uint64_t now) {
        ticket={};
        const auto state=prepare(rx_,deadline,now);
        if(state==Result::ok) ticket=post(rx_,Direction::capture,deadline);
        return state;
    }
    Result played(const Ticket& ticket,std::size_t bytes,bool success,uint64_t now) {
        return finish(tx_,Direction::playback,ticket,nullptr,bytes,success,now);
    }
    Result recorded(const Ticket& ticket,const Packet* data,std::size_t bytes,bool success,uint64_t now) {
        return finish(rx_,Direction::capture,ticket,data,bytes,success,now);
    }
    // The driver returns requests in completion order. Deliver packets in
    // submission order. Only 'ready' publishes a new block and timestamp.
    Result read(const Planes<int32_t>& output,uint64_t& frame,uint64_t now) {
        if(output.attempt!=attempt()) return Result::stale;
        auto state=poll(now);
        if(state!=Result::ok) return state;
        if(phase()!=Phase::running) return Result::inactive;
        for(unsigned i=0;i<depth;++i) {
            auto& slot=rx_.at(read_);
            if(slot.number!=read_ || slot.posted) return Result::more;
            const auto& packet=captured_[(read_-1)%depth];
            state=periods_.accept_planar(packet,output,frame,now);
            slot={};
            ++read_;
            if(state!=Result::more) return state;
        }
        return Result::more;
    }
    void stop() { periods_.stop(); }
    bool drained(uint64_t generation,bool hardware_idle) {
        if(!periods_.drained(generation,hardware_idle,pending()==0)) return false;
        tx_=Queue{};
        rx_=Queue{};
        read_=1;
        // Captured bytes cannot be read again until a new completion
        // replaces the corresponding packet in full.
        return true;
    }
};
} // namespace betty::pcie
