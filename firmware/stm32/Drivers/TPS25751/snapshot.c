// SPDX-License-Identifier: MIT
#include "snapshot.h"
#include "tps25751_registers.h"
#include <string.h>

enum tps_read_result tps_read_host(struct tps_host_sample *s, betty_pd_read read, void *bus)
{
    if (!s || !read) return TPS_IO;
#define READ_HOST(reg,field) do { \
    if (read(bus,reg,s->field,sizeof s->field)!=sizeof s->field || \
        s->field[0]!=sizeof s->field-1u) return TPS_IO; \
} while (0)
    READ_HOST(TPS25751_MODE,mode);
    if (memcmp(s->mode+1,"APP ",4)) return TPS_BOOT;
    READ_HOST(TPS25751_PORT_CONFIG,port);
    READ_HOST(TPS25751_PORT_CONTROL,control);
    READ_HOST(TPS25751_TX_SOURCE_CAPS,source);
    READ_HOST(TPS25751_STATUS,status);
    READ_HOST(TPS25751_POWER_PATH_STATUS,path);
    READ_HOST(TPS25751_POWER_STATUS,power);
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
    FETCH(TPS25751_MODE,mode);
    if (memcmp(s->mode+1,"APP ",4)) return TPS_BOOT;
    FETCH(TPS25751_INT_MASK1,mask);
    FETCH(TPS25751_PORT_CONFIG,port);
    FETCH(TPS25751_PORT_CONTROL,control);
    FETCH(TPS25751_GPIO_CONFIG,io);
    FETCH(TPS25751_TX_SINK_CAPS,sink);
    FETCH(TPS25751_AUTO_NEGOTIATE_SINK,select);
    FETCH(TPS25751_STATUS,status);
    FETCH(TPS25751_POWER_PATH_STATUS,path);
    FETCH(TPS25751_POWER_STATUS,power);
    FETCH(TPS25751_RX_SOURCE_CAPS,caps);
    FETCH(TPS25751_ACTIVE_PDO,pdo);
    FETCH(TPS25751_ACTIVE_RDO,rdo);
    FETCH(TPS25751_INT_EVENT1,events);
#undef FETCH
    return TPS_OK;
}
