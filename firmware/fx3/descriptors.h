// SPDX-License-Identifier: MIT
#ifndef BETTY_FX3_DESCRIPTORS_H
#define BETTY_FX3_DESCRIPTORS_H
#include "uac2.h"

struct fx_identity {
    uint16_t vendor, product, revision_bcd;
    uint64_t serial;
};
bool fx_identity_valid(const struct fx_identity *id);
enum fx_descriptor {
    FX_DEV_SS, FX_DEV_HS, FX_QUALIFIER, FX_BOS, FX_CFG_FS, FX_CFG_HS,
    FX_CFG_SS, FX_LANGUAGE, FX_MAKER, FX_PRODUCT, FX_SERIAL, FX_DESC_COUNT
};
/* Each buffer starts on its own cache line. The SDK retains the addresses. */
struct fx_descriptors {
    uint8_t device_ss[32],device_hs[32],qualifier[32],bos[32],fs[32];
    uint8_t hs[224],ss[256],language[32],maker[64],product[32],serial[64];
} __attribute__((aligned(32)));
typedef bool (*fx_register_fn)(enum fx_descriptor kind,uint8_t *data,void *context);
/* Use only before attachment. On registration failure stop the driver before retry. */
bool fx_describe(struct fx_descriptors *d,const struct fx_identity *id,
                 unsigned channels,bool self_powered,unsigned bus_ma,
                 fx_register_fn bind,void *context);
#endif
