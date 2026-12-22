// SPDX-License-Identifier: MIT
#include "snapshot.h"
#include <string.h>

enum tps_read_result tps_read_host(struct tps_host_sample *s, betty_pd_read read, void *bus)
{
    if (!s || !read) return TPS_IO;
#define READ_HOST(reg,field) do { \
    if (read(bus,reg,s->field,sizeof s->field)!=sizeof s->field || \
        s->field[0]!=sizeof s->field-1u) return TPS_IO; \
} while (0)
    READ_HOST(0x03,mode);
    if (memcmp(s->mode+1,"APP ",4)) return TPS_BOOT;
    READ_HOST(0x28,port);
    READ_HOST(0x29,control);
    READ_HOST(0x32,source);
    READ_HOST(0x1a,status);
    READ_HOST(0x26,path);
    READ_HOST(0x3f,power);
#undef READ_HOST
    return TPS_OK;
}

enum tps_read_result tps_read_sink(struct tps_sink_sample *s, betty_pd_read read, void *bus)
{
    if (!s || !read) return TPS_IO;
#define FETCH(reg,field) do { \
    if (read(bus,reg,s->field,sizeof s->field) != sizeof s->field || \
        s->field[0] != sizeof s->field-1u) return TPS_IO; \
} while (0)
    FETCH(0x03,mode);
    if (memcmp(s->mode+1,"APP ",4)) return TPS_BOOT;
    FETCH(0x16,mask);
    FETCH(0x28,port);
    FETCH(0x29,control);
    FETCH(0x5c,io);
    FETCH(0x33,sink);
    FETCH(0x37,select);
    FETCH(0x1a,status);
    FETCH(0x26,path);
    FETCH(0x3f,power);
    FETCH(0x30,caps);
    FETCH(0x34,pdo);
    FETCH(0x35,rdo);
    FETCH(0x14,events);
#undef FETCH
    return TPS_OK;
}
