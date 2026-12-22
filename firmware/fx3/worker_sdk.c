// SPDX-License-Identifier: MIT
#include "worker.h"
#include "endpoints.h"
#include "cyu3system.h"
#include "cyu3os.h"
#include "cyu3error.h"
#include "cyu3usb.h"

static CyU3PThread audio_thread,bus_thread;
static uint32_t audio_stack[1024] __attribute__((aligned(32)));
static uint32_t bus_stack[768] __attribute__((aligned(32)));
static CyU3PEvent wake;
static CyU3PQueue requests,replies;
struct queued_request { struct fx_request request; uint32_t queued_ms; };
static struct queued_request request_slot;
static struct fx_lease reply_slot;
static struct fx_board board;
static struct fx_runtime runtime;
_Static_assert(sizeof request_slot%4==0 && sizeof reply_slot%4==0 &&
               sizeof reply_slot<=64,"ThreadX queue word alignment");

// No fallback VID/PID or synthetic VBUS observation in an engineering image.
__attribute__((weak)) bool fx_board_read(struct fx_board *out)
{
    (void)out;
    return false;
}

void fx_worker_notify(void)
{
    CyU3PEventSet(&wake,1,CYU3P_EVENT_OR);
}

static void bus_loop(uint32_t unused)
{
    (void)unused;
    if (!fx_bus_start()) return;
    for (;;) {
        struct queued_request q;
        if (CyU3PQueueReceive(&requests,&q,CYU3P_WAIT_FOREVER)!=CY_U3P_SUCCESS) return;
        if (CyU3PGetTime()-q.queued_ms>=FX_LEASE_MS) continue;
        struct fx_lease result={.lifetime=0};
        if (!fx_bus_exchange(&result,q.request,true,board.descriptor_ma))
            result=(struct fx_lease){.pending=q.request};
        if (CyU3PQueueSend(&replies,&result,CYU3P_WAIT_FOREVER)!=CY_U3P_SUCCESS) return;
        fx_worker_notify();
    }
}

static void audio_loop(uint32_t unused)
{
    (void)unused;
    for (;;) {
        uint32_t events;
        CyU3PEventGet(&wake,1,CYU3P_EVENT_OR_CLEAR,&events,1);
        struct fx_lease result;
        bool got=CyU3PQueueReceive(&replies,&result,CYU3P_NO_WAIT)==CY_U3P_SUCCESS;
        uint32_t now=CyU3PGetTime();
        uint32_t token=runtime.port.state==FX_CONNECTED ? fx_device_configuration() : 0;
        fx_worker_step(&runtime,&board,now,token,got ? &result : NULL);
        if (!board.vbus_present()) continue;
        if (runtime.port.state!=FX_CONNECTED) token=0;
        struct queued_request q={.queued_ms=now};
        unsigned speed=token ? (CyU3PUsbGetSpeed()==CY_U3P_SUPER_SPEED ? FX_SUPER : FX_HIGH) : FX_NONE;
        if (fx_worker_request(&runtime,now,token,speed,&q.request) &&
            CyU3PQueueSend(&requests,&q,CYU3P_NO_WAIT)!=CY_U3P_SUCCESS) {
            runtime.pending=false;
            runtime.current=(struct fx_lease){.lifetime=0};
            fx_detach(&runtime.port);
        }
    }
}

bool fx_workers_start(const struct fx_board *config)
{
    if (!config || !config->vbus_present || config->descriptor_ma>500 ||
        !fx_identity_valid(&config->id)) return false;
    board=*config;
    if (CyU3PEventCreate(&wake)!=CY_U3P_SUCCESS ||
        CyU3PQueueCreate(&requests,sizeof request_slot/4,&request_slot,sizeof request_slot)!=CY_U3P_SUCCESS ||
        CyU3PQueueCreate(&replies,sizeof reply_slot/4,&reply_slot,sizeof reply_slot)!=CY_U3P_SUCCESS)
        return false;
    if (CyU3PThreadCreate(&bus_thread,"BETTY I2C",bus_loop,0,bus_stack,sizeof bus_stack,
                           12,12,CYU3P_NO_TIME_SLICE,CYU3P_AUTO_START)!=CY_U3P_SUCCESS) return false;
    return CyU3PThreadCreate(&audio_thread,"BETTY audio",audio_loop,0,audio_stack,sizeof audio_stack,
                             8,8,CYU3P_NO_TIME_SLICE,CYU3P_AUTO_START)==CY_U3P_SUCCESS;
}
