// SPDX-License-Identifier: MIT
#ifndef BETTY_WAV_H
#define BETTY_WAV_H
#include <stdbool.h>
#include <stdint.h>
#include <stdatomic.h>

enum { SAMPLE_RATE=48000, FRAME_BYTES=6, BLOCK_FRAMES=256, BLOCK_BYTES=1536,
       QUEUE_BLOCKS=48, WAV_HEADER=44 };

// One writer and one reader only. Producer owns a block until publish,
// consumer owns it until release. DMA must use separate coherent storage.
struct wav_queue {
    uint8_t blocks[QUEUE_BLOCKS][BLOCK_BYTES];
    atomic_uint producer, consumer;
};
void wav_init(struct wav_queue *q);
uint8_t *wav_reserve(struct wav_queue *q);
void wav_publish(struct wav_queue *q);
const uint8_t *wav_peek(struct wav_queue *q);
void wav_release(struct wav_queue *q);

// Samples in SAI slots occupy bits 31..8. Use slots 0 and 1 on lane A.
void wav_pack(uint8_t frame[FRAME_BYTES], uint32_t left, uint32_t right);
void wav_unpack(const uint8_t frame[FRAME_BYTES], uint32_t *left, uint32_t *right);
bool wav_header(uint8_t out[WAV_HEADER], uint32_t frames);
bool wav_parse(const uint8_t in[WAV_HEADER], uint32_t file_bytes, uint32_t *frames);
#endif
