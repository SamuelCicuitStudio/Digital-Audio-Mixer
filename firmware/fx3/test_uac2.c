// SPDX-License-Identifier: MIT
#include "period.h"
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#define CHECK(x) do { if (!(x)) { fprintf(stderr,"%d: %s\n",__LINE__,#x); exit(1); } } while(0)
static unsigned word(const uint8_t *p) { return p[0]+256u*p[1]; }
static uint32_t dword(const uint8_t *p) { return word(p)+(uint32_t)word(p+2)*65536u; }

static void parse(unsigned channels,bool ss)
{
    uint8_t data[256];
    memset(data,0xa5,sizeof data);
    size_t n=fx_uac_config(data,sizeof data,channels,ss,true,0);
    CHECK(n && n<sizeof data && data[n]==0xa5);
    CHECK(word(data+2)==n && data[4]==3 && data[7]==0xc0 && data[8]==0);
    unsigned iface=255,alt=0,interfaces=0,endpoints=0,expected=0;
    unsigned seen=0,companions=0,clock=0,terms=0,formats=0,generals=0,cs=0;
    size_t ac_end=0;
    for (size_t i=0;i<n;i+=data[i]) {
        const uint8_t *p=data+i;
        CHECK(n-i>=2 && p[0]>=2 && p[0]<=n-i);
        switch (p[1]) {
        case 2: CHECK(i==0 && p[0]==9); break;
        case 11: CHECK(i==9 && p[0]==8 && p[2]==0 && p[3]==3 && p[6]==32); break;
        case 4:
            CHECK(p[0]==9 && expected==endpoints);
            iface=p[2]; alt=p[3]; endpoints=0; expected=p[4];
            CHECK(iface==(interfaces+1)/2 && alt==(interfaces && !(interfaces%2)));
            CHECK(p[5]==1 && p[6]==(iface?2:1) && p[7]==32);
            CHECK(expected==(alt ? (iface==1?2u:1u) : 0u));
            if (interfaces==1) CHECK(i==ac_end);
            interfaces++;
            break;
        case 0x24:
            CHECK(p[0]>=3);
            if (iface==0) {
                if (p[2]==1) {
                    CHECK(p[0]==9 && word(p+3)==0x200);
                    ac_end=i+word(p+6);
                } else if (p[2]==10) {
                    CHECK(p[0]==8 && p[3]==16 && p[4]==1 && p[5]==5); clock++;
                } else if (p[2]==2) {
                    CHECK(p[0]==17 && p[7]==16 && p[8]==channels);
                    CHECK((p[3]==1 && word(p+4)==0x101) || (p[3]==3 && word(p+4)==0x603));
                    terms|=1u<<p[3];
                } else {
                    CHECK(p[0]==12 && p[2]==3 && p[8]==16 && p[7]+1==p[3]);
                    CHECK((p[3]==4 && word(p+4)==0x101) || (p[3]==2 && word(p+4)==0x603));
                    terms|=1u<<p[3];
                }
            } else if (p[2]==1) {
                CHECK(alt && p[0]==16 && p[3]==(iface==1?1:4) && p[5]==1);
                CHECK(dword(p+6)==1 && p[10]==channels && dword(p+11)==(channels==2?3u:0u));
                generals++;
            } else {
                CHECK(alt && p[0]==6 && p[2]==2 && p[3]==1 && p[4]==4 && p[5]==24);
                formats++;
            }
            break;
        case 5: {
            CHECK(alt && p[0]==7);
            unsigned ep=iface==2 ? 0x81 : endpoints ? 0x82 : 1;
            unsigned bytes=ep==0x82 ? 4 : channels*13*4;
            CHECK(p[2]==ep && p[3]==(ep==0x82?0x11:5) && word(p+4)==bytes);
            CHECK(p[6]==(ep==0x82?4:1));
            if (ss) CHECK(n-i>=13 && p[7]==6 && p[8]==0x30 && word(p+9)==0 && word(p+11)==bytes);
            seen|=ep==1?1:ep==0x81?2:4; endpoints++;
            break;
        }
        case 0x30: CHECK(ss && p[0]==6); companions++; break;
        case 0x25: CHECK(alt && p[0]==8 && p[2]==1); cs++; break;
        default: CHECK(0);
        }
    }
    CHECK(interfaces==5 && endpoints==expected && seen==7 && companions==(ss?3u:0u));
    CHECK(clock==1 && terms==30 && formats==2 && generals==2 && cs==2);
    CHECK(!fx_uac_config(data,n-1,channels,ss,true,0));
    CHECK(!fx_uac_config(data,n,channels,ss,false,0));
    CHECK(!fx_uac_config(data,n,channels,ss,false,1000));
    CHECK(fx_uac_config(data,n,channels,ss,false,100)==n);
    CHECK(data[7]==0x80 && data[8]==(ss?13:50));
}
static bool apply(void *ctx,unsigned rate) { return *(unsigned *)ctx==rate; }

static void check_trace(const char *path)
{
    FILE *f=fopen(path,"rb");
    CHECK(f);
    uint8_t input[FX_MAX_PACKET],out[FX_MAX_PACKET];
    struct fx_audio a,stereo;
    struct fx_period multi_state={0},stereo_state={0};
    struct fx_result result;
    CHECK(fx_uac_init(&a,12,96000,true) && fx_uac_alt(&a,2,1));
    CHECK(fx_uac_init(&stereo,2,96000,true) && fx_uac_alt(&stereo,2,1));
    for (unsigned t=0;t<8;t++) {
        size_t n=12*FX_FRAME_BYTES;
        CHECK(fread(input,1,n,f)==n);
        struct fx_buffers io={input,NULL,n,0,NULL,out,0,sizeof out};
        CHECK(fx_period_service(&multi_state,&a,t,&io,&result));
        CHECK(result.capture_bytes==n && !result.playback_bytes && !result.send_feedback);
        CHECK(a.next_frame==12*(t+1) && a.playback_level==1);
        for (unsigned i=0;i<n;i++) CHECK(out[i]==(i%4?input[i]:0));
        CHECK(fx_period_service(&stereo_state,&stereo,t,&io,&result));
        CHECK(result.capture_bytes==96 && !result.playback_bytes && !result.send_feedback);
        CHECK(stereo.next_frame==a.next_frame && stereo.playback_level==a.playback_level);
        for (unsigned j=0;j<12;j++) {
            CHECK(dword(out+j*8)==0x12340000u+((12*t+j)<<8));
            CHECK(dword(out+j*8+4)==0xabcdef00u);
        }
    }
    CHECK(fgetc(f)==EOF && !ferror(f));
    fclose(f);
    puts("PASS exact FPGA trace to FX3, counter, occupancy and clean USB samples");
}

static void check_clock(unsigned rate)
{
    uint8_t in[FX_MAX_PACKET]={0},feedback[4]={0};
    struct fx_audio a;
    CHECK(fx_uac_init(&a,2,rate,true) && fx_uac_alt(&a,1,1));
    uint32_t id=UINT32_MAX-20;
    for (unsigned t=0;t<256;t++) {
        unsigned count=rate/8000+(t==65)-(t==180);
        for (unsigned i=0;i<count;i++,id++) {
            uint8_t *p=in+i*FX_FRAME_BYTES;
            for (unsigned j=0;j<4;j++) p[j*4]=(uint8_t)(id>>(8*j));
            p[16]=16; p[20]=0xb3;
        }
        enum fx_observation result=fx_uac_observe(&a,UINT32_MAX-80+t,in,count*FX_FRAME_BYTES,feedback);
        if (t%128==127) {
            CHECK(result==FX_FEEDBACK_READY);
            CHECK(dword(feedback)==rate/8000*65536u+(t<128?512:-512));
        } else CHECK(result==FX_ACCUMULATING);
    }
    for (unsigned mode=0;mode<5;mode++) {
        CHECK(fx_uac_init(&a,2,rate,true) && fx_uac_alt(&a,1,1));
        unsigned bytes=rate/8000*FX_FRAME_BYTES;
        CHECK(fx_uac_observe(&a,0,in,bytes,feedback)==FX_ACCUMULATING);
        uint8_t bad[FX_MAX_PACKET];
        memcpy(bad,in,bytes);
        if (mode==0) bad[16]=0x80;
        if (mode==1) bad[20]=0;
        if (mode==2) bytes--;
        a.next_frame-=rate/8000;
        if (mode==3) a.next_frame++;
        CHECK(fx_uac_observe(&a,mode==4?2:1,bad,bytes,feedback)==FX_DISCONTINUITY);
        CHECK(!a.locked && !a.pcm.rate && !a.tracking);
    }
}

int main(int argc,char **argv)
{
    if (argc==2) check_trace(argv[1]);
    check_clock(48000);
    check_clock(96000);
    for (unsigned n=2;n<=12;n+=10) {
        parse(n,false); parse(n,true);
        struct fx_audio a;
        CHECK(fx_uac_init(&a,n,48000,false));
        CHECK(!fx_uac_alt(&a,1,1) && !fx_uac_alt(&a,3,0));
        uint8_t d[26],range[]={0xa1,2,0,1,0,16,26,0},cur[]={0xa1,1,0,1,0,16,4,0};
        uint8_t set[]={0x21,1,0,1,0,16,4,0},lock[]={0xa1,1,0,2,0,16,1,0};
        unsigned target=96000;
        for (unsigned hz=48000;hz<=96000;hz*=2) {
            struct fx_audio live;
            CHECK(fx_uac_init(&live,n,hz,true));
            CHECK(fx_clock_setup(&live,0x010002a1,0x001a1000,d,sizeof d)==14);
            CHECK(word(d)==1 && dword(d+2)==hz && dword(d+6)==hz && !dword(d+10));
            CHECK(fx_clock_setup(&live,0x010002a1,0x00021000,d,2)==2 && word(d)==1);
            CHECK(fx_clock_setup(&live,0x010001a1,0x00041000,d,4)==4 && dword(d)==hz);
            CHECK(fx_clock_setup(&live,0x01000121,0x00041000,d,4)==-1);
            CHECK(fx_clock_setup(&live,0x010001a1,0x00041001,d,4)==-1);
            CHECK(fx_clock_setup(&live,0x020001a1,0x00011000,d,1)==1 && d[0]);
            fx_uac_lost_clock(&live);
            CHECK(fx_clock_setup(&live,0x020001a1,0x00011000,d,1)==1 && !d[0]);
        }
        CHECK(fx_uac_control(&a,range,d,sizeof d,apply,&target)==26);
        CHECK(word(d)==2 && dword(d+2)==48000 && dword(d+6)==48000 && !dword(d+10));
        CHECK(dword(d+14)==96000 && dword(d+18)==96000 && !dword(d+22));
        CHECK(fx_uac_control(&a,range,d,25,apply,&target)==-1);
        range[6]=2;
        CHECK(fx_uac_control(&a,range,d,2,apply,&target)==2 && word(d)==2);
        CHECK(fx_uac_control(&a,cur,d,4,NULL,NULL)==4 && dword(d)==48000);
        CHECK(fx_uac_control(&a,set,d,4,apply,&target)==-1 && !a.locked);
        memcpy(d,"\x00\x77\x01\x00",4);
        CHECK(fx_uac_control(&a,set,d,3,apply,&target)==-1);
        CHECK(fx_uac_control(&a,set,d,4,apply,&target)==0 && a.rate==96000);
        CHECK(fx_uac_control(&a,lock,d,1,NULL,NULL)==1 && d[0]==1);
        CHECK(fx_uac_alt(&a,2,1) && !fx_uac_feedback(&a,96,8,d));
        CHECK(fx_uac_alt(&a,1,1) && a.pcm.playback_mask==((1u<<n)-1));
        CHECK(fx_uac_feedback(&a,96,8,d) && dword(d)==12u*65536u);
        CHECK(fx_uac_feedback(&a,12001,1000,d) && dword(d)==12u*65536u+66);
        CHECK(!fx_uac_feedback(&a,0,0,d) && !fx_uac_feedback(&a,200,8,d));
        target=48000; memcpy(d,"\x80\xbb\x00\x00",4);
        CHECK(fx_uac_control(&a,set,d,4,apply,&target)==-1 && a.rate==96000);
        CHECK(fx_uac_alt(&a,1,0) && a.pcm.capture_mask && !a.pcm.playback_mask);
        CHECK(fx_uac_alt(&a,2,0) && !a.pcm.rate);
        CHECK(fx_uac_control(&a,set,d,4,apply,&target)==0 && a.rate==48000);
        set[5]=1;
        CHECK(fx_uac_control(&a,set,d,4,apply,&target)==-1);
        CHECK(fx_uac_alt(&a,1,1));
        fx_uac_lost_clock(&a);
        CHECK(!a.locked && !a.pcm.rate && !fx_uac_alt(&a,1,1));
    }
    puts("PASS UAC2 stereo/12ch HS/SS topology, requests, clock loss, feedback and duplex");
    return 0;
}
