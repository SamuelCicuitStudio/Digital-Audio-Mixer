// SPDX-License-Identifier: MIT
#include "wav.h"
#include <string.h>

void wav_init(struct wav_queue *q)
{
    atomic_init(&q->producer,0);
    atomic_init(&q->consumer,0);
}

// Wrap at twice the capacity so both the slot and distance remain exact.
// Unsigned overflow modulo 2^32 would break a 48-block queue.
static unsigned advance(unsigned i) { return (i+1u)%(2u*QUEUE_BLOCKS); }

uint8_t *wav_reserve(struct wav_queue *q)
{
    unsigned p=atomic_load_explicit(&q->producer,memory_order_relaxed);
    unsigned c=atomic_load_explicit(&q->consumer,memory_order_acquire);
    if (p==(c+QUEUE_BLOCKS)%(2u*QUEUE_BLOCKS)) return NULL;
    return q->blocks[p%QUEUE_BLOCKS];
}

void wav_publish(struct wav_queue *q)
{
    unsigned p=atomic_load_explicit(&q->producer,memory_order_relaxed);
    atomic_store_explicit(&q->producer,advance(p),memory_order_release);
}

const uint8_t *wav_peek(struct wav_queue *q)
{
    unsigned c=atomic_load_explicit(&q->consumer,memory_order_relaxed);
    unsigned p=atomic_load_explicit(&q->producer,memory_order_acquire);
    return c==p ? NULL : q->blocks[c%QUEUE_BLOCKS];
}

void wav_release(struct wav_queue *q)
{
    unsigned c=atomic_load_explicit(&q->consumer,memory_order_relaxed);
    atomic_store_explicit(&q->consumer,advance(c),memory_order_release);
}

void wav_pack(uint8_t f[FRAME_BYTES], uint32_t l, uint32_t r)
{
    for (unsigned i=0;i<3;i++) {
        f[i]=(uint8_t)(l>>(8+8*i));
        f[i+3]=(uint8_t)(r>>(8+8*i));
    }
}

void wav_unpack(const uint8_t f[FRAME_BYTES], uint32_t *l, uint32_t *r)
{
    *l=*r=0;
    for (unsigned i=0;i<3;i++) {
        *l|=(uint32_t)f[i]<<(8+8*i);
        *r|=(uint32_t)f[i+3]<<(8+8*i);
    }
}

static void put32(uint8_t *p, uint32_t x)
{
    for (unsigned i=0;i<4;i++) p[i]=(uint8_t)(x>>(8*i));
}

bool wav_header(uint8_t out[WAV_HEADER], uint32_t frames)
{
    if (frames>(UINT32_MAX-WAV_HEADER)/FRAME_BYTES) return false;
    uint32_t bytes=frames*FRAME_BYTES;
    memset(out,0,WAV_HEADER);
    memcpy(out,"RIFF",4);
    put32(out+4,bytes+36);
    memcpy(out+8,"WAVEfmt ",8);
    put32(out+16,16);
    out[20]=1; out[22]=2;
    put32(out+24,SAMPLE_RATE);
    put32(out+28,SAMPLE_RATE*FRAME_BYTES);
    out[32]=FRAME_BYTES; out[34]=24;
    memcpy(out+36,"data",4);
    put32(out+40,bytes);
    return true;
}

// First profile accepts only the exact PCM layout we produce.
// Fail closed on extra chunks, truncation, unsupported rates or channels.
bool wav_parse(const uint8_t in[WAV_HEADER], uint32_t file_bytes, uint32_t *frames)
{
    uint8_t expected[WAV_HEADER];
    if (file_bytes<=WAV_HEADER || (file_bytes-WAV_HEADER)%FRAME_BYTES) return false;
    uint32_t n=(file_bytes-WAV_HEADER)/FRAME_BYTES;
    if (!wav_header(expected,n) || memcmp(in,expected,WAV_HEADER)!=0) return false;
    *frames=n;
    return true;
}
