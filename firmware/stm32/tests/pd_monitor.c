// SPDX-License-Identifier: MIT
#include "../Services/pd_monitor.h"
#include "../Drivers/TPS25751/tps25751.h"
#include "../Drivers/TCA9535/tca9535.h"
#include <assert.h>
#include <stdio.h>
#include <string.h>

static uint8_t regfile[0x60][64];
static unsigned transfers, fail_at, corrupt_count, torn_at;
static unsigned read_u5(void *bus, uint8_t reg, uint8_t *dest, unsigned bytes)
{
    assert(bus==regfile && reg<0x60 && bytes==regfile[reg][0]+1u);
    memcpy(dest,regfile[reg],bytes);
    ++transfers;
    if (transfers==corrupt_count) dest[0]--;
    if (transfers==torn_at) dest[1]^=1;
    return transfers==fail_at ? bytes-1 : bytes;
}

static void put32(uint8_t *p, uint32_t word)
{
    for (unsigned i=0;i<4;i++) p[i]=(uint8_t)(word>>(i*8));
}

static void offer(unsigned mv, unsigned ma, unsigned pos)
{
    memset(regfile,0,sizeof regfile);
    transfers=fail_at=corrupt_count=torn_at=0;
    regfile[3][0]=4;
    memcpy(regfile[3]+1,"APP ",4);
    regfile[0x14][0]=regfile[0x16][0]=11;
    memset(regfile[0x16]+1,255,11);
    regfile[0x28][0]=17; regfile[0x28][2]=0x28;
    regfile[0x29][0]=4;
    uint8_t *io=regfile[0x5c];
    io[0]=49; io[1]=io[9]=io[13]=6; io[33]=4; io[38]=3; io[39]=1;
    regfile[0x33][0]=53; regfile[0x33][1]=3;
    put32(regfile[0x33]+2,100u<<10|100u);
    put32(regfile[0x33]+6,300u<<10|300u);
    put32(regfile[0x33]+10,400u<<10|300u);
    regfile[0x37][0]=24;
    put32(regfile[0x37]+1,300u<<12|0x75u);
    put32(regfile[0x37]+5,180u<<20);
    regfile[0x1a][0]=5;
    regfile[0x26][0]=5; regfile[0x26][2]=0x30;
    put32(regfile[0x1a]+1,0x20000d);
    regfile[0x3f][0]=2; regfile[0x3f][1]=15;
    regfile[0x30][0]=53; regfile[0x30][1]=(uint8_t)pos;
    const uint32_t pdo=((mv/50)<<10)|(ma/10);
    put32(regfile[0x30]+2+4*(pos-1),pdo);
    regfile[0x34][0]=6; put32(regfile[0x34]+1,pdo);
    regfile[0x35][0]=16; put32(regfile[0x35]+1,(pos<<28)|((ma/10)<<10)|(ma/10));
}

static struct betty_pd_monitor monitor;
static void expect(enum betty_pd_result result)
{
    transfers=0;
    struct betty_pd_observation o=betty_pd_observe(&monitor,read_u5,regfile);
    assert(o.result==result);
    if (result==PD_OBSERVED_15V || result==PD_OBSERVED_20V) {
        assert(o.ma==3000 && o.mv==(result==PD_OBSERVED_15V?15000:20000));
        assert(o.position==regfile[0x30][1]);
    } else assert(!o.mv && !o.ma);
}
static void baseline(void)
{
    expect(PD_WAIT_CONTRACT);
    regfile[0x14][2]=0x10;
}
static void source(void)
{
    offer(5000,3000,1);
    memset(regfile[0x30]+1,0,53);
    put32(regfile[0x1a]+1,0x10002du);
    regfile[0x3f][1]=1;
    regfile[0x26][1]=0x80;
    regfile[0x26][5]=0x40;
    put32(regfile[0x35]+1,1u<<28|150u<<10|200u);
    expect(PD_WAIT_CONTRACT);
    regfile[0x14][2]=0x20;
}
static void host_check(enum betty_host_pd_result expected)
{
    transfers=0;
    assert(betty_host_pd_observe(read_u5,regfile)==expected);
}

static void host_cases(void)
{
    assert(BETTY_U82_ADDR==0x24 && BETTY_U103_ADDR==0x20 && BETTY_U5_ADDR==0x21);
    offer(20000,3000,4);
    put32(regfile[0x28]+1,0x801);
    put32(regfile[0x29]+1,2);
    regfile[0x32][0]=63;
    regfile[0x32][1]=1;
    put32(regfile[0x32]+4,0x0401912c);
    memset(regfile[0x1a]+1,0,5);
    memset(regfile[0x26]+1,0,5);
    regfile[0x26][5]=0x40;
    regfile[0x3f][1]=0;
    host_check(HOST_PD_IDLE);
    for (unsigned i=1;i<=14;i++) {
        fail_at=i; host_check(HOST_PD_IO); fail_at=0;
        corrupt_count=i; host_check(HOST_PD_IO); corrupt_count=0;
    }
    torn_at=13; host_check(HOST_PD_CHANGED); torn_at=0;
    regfile[0x1a][1]=0x6d;
    host_check(HOST_PD_TRANSITION);
    regfile[0x1a][3]=0x10;
    regfile[0x26][1]=0x80;
    regfile[0x3f][1]=9;
    host_check(HOST_PD_SOURCING);
    const unsigned bad[][2]={{0x28,1},{0x29,5},{0x29,12},{0x32,1},{0x32,9},
                              {0x32,24},{0x32,34},{0x32,49},{0x32,53}};
    for (unsigned i=0;i<sizeof bad/sizeof bad[0];i++) {
        uint8_t *v=&regfile[bad[i][0]][1+bad[i][1]/8];
        *v^=1u<<(bad[i][1]%8);
        host_check(HOST_PD_CONFIG);
        *v^=1u<<(bad[i][1]%8);
    }
    regfile[0x26][4]=0x10;
    host_check(HOST_PD_FAULT);
    regfile[0x26][4]=0;
    regfile[0x26][5]=0x80;
    host_check(HOST_PD_FAULT);
    memcpy(regfile[3]+1,"PTCH",4);
    host_check(HOST_PD_BOOT);
    puts("PASS U103 source profile, PP5V, roles, counted reads and torn snapshots");
}

int main(void)
{
    host_cases();
    offer(20000,3000,4);
    memcpy(regfile[3]+1,"PTCH",4);
    expect(PD_NOT_APP); assert(transfers==1);
    for (unsigned i=1;i<=28;i++) {
        offer(20000,3000,4); baseline(); fail_at=i;
        expect(PD_IO_ERROR); fail_at=0; expect(PD_STALE_EVENT);
        offer(20000,3000,4); baseline(); corrupt_count=i; expect(PD_IO_ERROR);
    }
    for (unsigned i=16;i<=28;i++) {
        offer(20000,3000,4); baseline(); torn_at=i; expect(PD_UNSTABLE);
    }
    offer(20000,3000,7); baseline(); expect(PD_OBSERVED_20V); expect(PD_STALE_EVENT);
    offer(15000,3000,3); baseline(); regfile[0x1a][1]=0x1f; expect(PD_OBSERVED_15V);
    offer(20000,2250,4); baseline(); expect(PD_UNSUPPORTED);
    offer(9000,3000,2); baseline(); expect(PD_UNSUPPORTED);
    offer(20000,3000,4); baseline(); regfile[0x35][4]|=4; expect(PD_UNSUPPORTED);
    offer(20000,3000,4); baseline(); regfile[0x30][1]=3; expect(PD_WRONG_OFFER);
    offer(20000,3000,4); baseline(); regfile[0x30][14]^=1; expect(PD_WRONG_OFFER);
    offer(20000,3000,4); baseline(); regfile[0x16][2]&=0xef; expect(PD_EVENT_MASK);
    for (unsigned bit=0; bit<16; ++bit) {
        if (0x7f03u & (1u<<bit)) {
            offer(20000,3000,4); baseline(); regfile[0x28][1+bit/8]^=1u<<(bit%8);
            expect(PD_PORT_CONFIG);
        }
        if (0xc0c0u & (1u<<bit)) {
            offer(20000,3000,4); baseline(); regfile[0x29][1+bit/8]^=1u<<(bit%8);
            expect(PD_PORT_CONFIG);
        }
    }
    const unsigned mux[]={1,2,65,66,97,98,161,162,193,194,225,257,258,296,304};
    for (unsigned i=0;i<sizeof mux/sizeof mux[0];++i) {
        offer(20000,3000,4); baseline(); regfile[0x5c][1+mux[i]/8]^=1u<<(mux[i]%8);
        expect(PD_MUX_CONFIG);
    }
    offer(20000,3000,4); baseline(); regfile[0x33][10]--; expect(PD_SINK_CONFIG);
    offer(20000,3000,4); baseline(); regfile[0x33][9]|=0xc0; expect(PD_SINK_CONFIG);
    for (unsigned i=0;i<5;i++) {
        const unsigned bits[]={0,3,6,12,52};
        offer(15000,3000,3); baseline();
        regfile[0x37][1+bits[i]/8]^=1u<<(bits[i]%8);
        expect(PD_SELECTION_CONFIG);
    }
    offer(15000,3000,3); baseline(); regfile[0x37][9]=1; expect(PD_SELECTION_CONFIG);
    offer(20000,3000,4); baseline(); regfile[0x1a][1]|=32; expect(PD_WRONG_ROLE);
    offer(20000,3000,4); baseline(); regfile[0x3f][1]=11; expect(PD_WRONG_ROLE);
    offer(20000,3000,4); baseline(); regfile[0x1a][3]=16; expect(PD_WRONG_ROLE);
    for (unsigned bit=0;bit<40;bit++) {
        if (!((UINT64_C(0x080002221a)>>bit)&1)) continue;
        offer(20000,3000,4); baseline(); regfile[0x14][1+bit/8]|=1u<<(bit%8);
        expect(PD_INTERRUPTED);
    }
    source(); expect(PD_WRONG_ROLE); expect(PD_STALE_EVENT);
    offer(20000,3000,4); baseline(); regfile[0x1a][1]|=64; expect(PD_WRONG_ROLE);
    const unsigned pathbits[]={6,7,8,12,13,14,28,34};
    for (unsigned i=0;i<sizeof pathbits/sizeof pathbits[0];i++) {
        offer(20000,3000,4); baseline();
        regfile[0x26][1+pathbits[i]/8]^=1u<<(pathbits[i]%8);
        expect(PD_SINK_PATH_FAULT);
    }
    puts("PASS U5 sink-only UFP, Gen1 mux, PP3 input, PDO/RDO, faults and torn snapshots");
}
