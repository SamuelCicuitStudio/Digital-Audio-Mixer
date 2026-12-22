// SPDX-License-Identifier: MIT
#pragma once
#include <stdint.h>
#include <stdbool.h>
#include <stddef.h>

enum { FX_TARGET=0x32, FX_QUERY=8, FX_REPLY=10, FX_LEASE_MS=30,
       FX_ENUM=1, FX_STREAM=2, FX_AC=4, FX_96=8, FX_TWELVE=16 };
enum fx_speed { FX_NONE, FX_HIGH, FX_SUPER };
struct fx_request { uint32_t configuration; uint16_t sequence; uint8_t speed; };

static inline uint8_t fx_crc(const uint8_t *p,unsigned n)
{
    uint8_t crc=0;
    while (n--) {
        crc^=*p++;
        for (unsigned b=0;b<8;b++)
            crc=(uint8_t)((crc<<1)^((crc&128)?7:0));
    }
    return crc;
}
static inline bool fx_request_valid(struct fx_request q)
{
    return q.sequence && q.speed<=FX_SUPER && !!q.configuration==!!q.speed;
}
static inline bool fx_query(uint8_t *p,struct fx_request q)
{
    if (!p || !fx_request_valid(q)) return false;
    p[0]=0xa0u|q.speed;
    p[1]=(uint8_t)q.sequence;
    p[2]=(uint8_t)(q.sequence>>8);
    for (unsigned i=0;i<4;i++) p[3+i]=(uint8_t)(q.configuration>>(8*i));
    p[7]=fx_crc(p,7);
    return true;
}
static inline bool fx_parse_query(const uint8_t *p,size_t n,struct fx_request *out)
{
    if (!p || !out || n!=FX_QUERY || (p[0]&0xfcu)!=0xa0u || p[7]!=fx_crc(p,7)) return false;
    struct fx_request q={0,(uint16_t)(p[1]|p[2]<<8),p[0]&3u};
    for (unsigned i=0;i<4;i++) q.configuration|=(uint32_t)p[3+i]<<(8*i);
    if (!fx_request_valid(q)) return false;
    *out=q;
    return true;
}
