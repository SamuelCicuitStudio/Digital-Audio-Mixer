// SPDX-License-Identifier: MIT
#include "descriptors.h"
#include <string.h>

static void usb_string(uint8_t *dst,const char *ascii)
{
    dst[0]=2;
    dst[1]=3;
    while (*ascii) {
        dst[dst[0]]=(uint8_t)*ascii++;
        dst[0]+=2;
    }
}

bool fx_identity_valid(const struct fx_identity *id)
{
    if (!id || !id->vendor || id->vendor==0xffff ||
        !id->product || !id->serial || id->serial==UINT64_MAX) return false;
    for (unsigned i=0;i<16;i+=4)
        if (((id->revision_bcd>>i)&15)>9) return false;
    return true;
}

bool fx_describe(struct fx_descriptors *d,const struct fx_identity *id,
                 unsigned channels,bool self_powered,unsigned bus_ma,
                 fx_register_fn bind,void *context)
{
    if (!d || !bind || !fx_identity_valid(id)) return false;
    memset(d,0,sizeof *d);
    if (fx_uac_config(d->hs,sizeof d->hs,channels,false,self_powered,bus_ma)!=FX_HS_CONFIG ||
        fx_uac_config(d->ss,sizeof d->ss,channels,true,self_powered,bus_ma)!=FX_SS_CONFIG)
        return false;
    // IAD composite class. Full Speed offers no streaming alternates.
    const uint8_t hs[]={18,1,0x10,2,0xef,2,1,64,id->vendor,id->vendor>>8,
        id->product,id->product>>8,id->revision_bcd,id->revision_bcd>>8,1,2,3,1};
    const uint8_t qual[]={10,6,0x10,2,0xef,2,1,64,1,0};
    const uint8_t fs[]={9,2,18,0,1,1,0,d->hs[7],d->hs[8],9,4,0,0,0,0xff,0,0,0};
    // FX3 USB 2 extension and SuperSpeed capability. Audio requires HS or SS.
    const uint8_t bos[]={5,15,22,0,2,7,16,2,0x1e,0x64,0,0,10,16,3,0,14,0,2,0,0,0};
    const uint8_t lang[]={4,3,9,4};
    memcpy(d->device_hs,hs,sizeof hs);
    memcpy(d->device_ss,hs,sizeof hs);
    d->device_ss[2]=0;
    d->device_ss[3]=3;
    d->device_ss[7]=9;
    memcpy(d->qualifier,qual,sizeof qual);
    memcpy(d->fs,fs,sizeof fs);
    memcpy(d->bos,bos,sizeof bos);
    memcpy(d->language,lang,sizeof lang);
    usb_string(d->maker,"Samuel Circuit Studio");
    usb_string(d->product,"BETTY Audio");
    char serial[17]={0};
    for (unsigned i=0;i<16;i++)
        serial[i]="0123456789ABCDEF"[(id->serial>>(60-4*i))&15];
    usb_string(d->serial,serial);
    uint8_t *const buffers[]={d->device_ss,d->device_hs,d->qualifier,d->bos,d->fs,
        d->hs,d->ss,d->language,d->maker,d->product,d->serial};
    for (unsigned i=0;i<FX_DESC_COUNT;i++)
        if (!bind((enum fx_descriptor)i,buffers[i],context)) return false;
    return true;
}
