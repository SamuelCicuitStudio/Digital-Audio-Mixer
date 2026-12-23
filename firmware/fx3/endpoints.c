// SPDX-License-Identifier: MIT
#include "endpoints.h"
#include "worker.h"
#include "gpif.h"
#include "cyu3os.h"
#include "cyu3error.h"
#include "cyu3usb.h"
#include "cyu3dma.h"
#include "cyu3socket.h"
#include "sock_regs.h"
#include <string.h>

static const uint8_t address[]={FX_PLAY_EP,FX_CAPTURE_EP,FX_FEEDBACK_EP};
static CyU3PDmaChannel channels[FX_ENDPOINT_COUNT];
static bool enabled[FX_ENDPOINT_COUNT],created[FX_ENDPOINT_COUNT];
static unsigned limit[FX_ENDPOINT_COUNT];

static bool enable(enum fx_endpoint ep,unsigned max_packet)
{
    CyU3PUSBSpeed_t speed=CyU3PUsbGetSpeed();
    if ((speed!=CY_U3P_HIGH_SPEED && speed!=CY_U3P_SUPER_SPEED) ||
        enabled[ep] || created[ep]) return false;
    CyU3PEpConfig_t cfg={.enable=CyTrue,.epType=CY_U3P_USB_EP_ISO,
                         .pcktSize=max_packet,.burstLen=1,.isoPkts=1};
    if (CyU3PSetEpConfig(address[ep],&cfg)!=CY_U3P_SUCCESS) return false;
    enabled[ep]=true;
    limit[ep]=max_packet;
    if (CyU3PUsbFlushEp(address[ep])!=CY_U3P_SUCCESS) return false;
    if (ep==FX_OUT && CyU3PUsbSetEpPktMode(address[ep],CyTrue)!=CY_U3P_SUCCESS)
        return false;
    // Pad allocated buffers to complete cache lines. USB lengths are unpadded.
    CyU3PDmaChannelConfig_t dma={
        .size=(max_packet+31u)&~31u,.count=4,.dmaMode=CY_U3P_DMA_MODE_BYTE,
        .prodSckId=ep==FX_OUT ? CY_U3P_UIB_SOCKET_PROD_1 : CY_U3P_CPU_SOCKET_PROD,
        .consSckId=ep==FX_OUT ? CY_U3P_CPU_SOCKET_CONS :
                   ep==FX_IN ? CY_U3P_UIB_SOCKET_CONS_1 : CY_U3P_UIB_SOCKET_CONS_2
    };
    if (CyU3PDmaChannelCreate(&channels[ep],ep==FX_OUT ? CY_U3P_DMA_TYPE_MANUAL_IN :
                              CY_U3P_DMA_TYPE_MANUAL_OUT,&dma)!=CY_U3P_SUCCESS)
        return false;
    created[ep]=true;
    return CyU3PDmaChannelSetXfer(&channels[ep],0)==CY_U3P_SUCCESS;
}

static bool disable(enum fx_endpoint ep)
{
    if (created[ep]) {
        if (CyU3PDmaChannelReset(&channels[ep])!=CY_U3P_SUCCESS ||
            CyU3PDmaChannelDestroy(&channels[ep])!=CY_U3P_SUCCESS) return false;
        created[ep]=false;
    }
    if (enabled[ep]) {
        CyU3PEpConfig_t cfg={.enable=CyFalse};
        CyU3PUsbFlushEp(address[ep]);
        if (CyU3PSetEpConfig(address[ep],&cfg)!=CY_U3P_SUCCESS) return false;
        enabled[ep]=false;
    }
    return true;
}

static bool receive(uint8_t *data,unsigned room,unsigned *bytes)
{
    CyU3PDmaBuffer_t b;
    *bytes=0;
    CyU3PReturnStatus_t status=CyU3PDmaChannelGetBuffer(&channels[FX_OUT],&b,CYU3P_NO_WAIT);
    if (status==CY_U3P_ERROR_TIMEOUT) return true;
    if (status!=CY_U3P_SUCCESS || !b.buffer || b.count>b.size ||
        b.count>room || b.count>limit[FX_OUT]) return false;
    memcpy(data,b.buffer,b.count);
    *bytes=b.count;
    return CyU3PDmaChannelDiscardBuffer(&channels[FX_OUT])==CY_U3P_SUCCESS;
}

static bool send_packet(enum fx_endpoint ep,const uint8_t *data,unsigned bytes)
{
    CyU3PDmaBuffer_t b;
    if (!bytes || bytes>limit[ep] ||
        CyU3PDmaChannelGetBuffer(&channels[ep],&b,CYU3P_NO_WAIT)!=CY_U3P_SUCCESS ||
        !b.buffer || b.size<bytes) return false;
    memcpy(b.buffer,data,bytes);
    return CyU3PDmaChannelCommitBuffer(&channels[ep],bytes,0)==CY_U3P_SUCCESS;
}

const struct fx_usb_io fx_usb_io={enable,disable,receive,send_packet};

static volatile uint32_t selection,configuration;
static uint32_t epoch;

// Configuration changes invalidate the previous grant even when the host
// selects identical alternates after a bus reset. Zero means no HS/SS link.
uint32_t fx_device_configuration(unsigned *negotiated)
{
    if (negotiated) *negotiated=FX_NONE;
    uint32_t token=configuration;
    if (!token) return 0;
    CyU3PUSBSpeed_t speed=CyU3PUsbGetSpeed();
    if (token!=configuration ||
        (speed!=CY_U3P_HIGH_SPEED && speed!=CY_U3P_SUPER_SPEED)) return 0;
    if (negotiated) *negotiated=speed==CY_U3P_SUPER_SPEED ? FX_SUPER : FX_HIGH;
    return token;
}
static struct fx_session session;
static struct fx_boundary boundary;
static volatile bool observing,bad_sample;
static volatile uint32_t tick,completed;
static uint32_t last_progress;
static void usb_event(CyU3PUsbEventType_t event,uint16_t data)
{
    enum fx_event op;
    switch (event) {
    case CY_U3P_USB_EVENT_SOF_ITP:
        if (observing) {
            CyU3PDmaSocketConfig_t s;
            if (CyU3PDmaSocketGetConfig(CY_U3P_PIB_SOCKET_0,&s)!=CY_U3P_SUCCESS ||
                (s.status&(CY_U3P_UNIT|CY_U3P_SUSPENDED)) || !(s.status&CY_U3P_ENABLED) ||
                (s.intr&CY_U3P_PARTIAL_BUF)) bad_sample=true;
            else completed=s.xferCount;
            // Single-core interrupt publishes the count before the tick.
            ++tick;
            fx_worker_notify();
        }
        return;
    case CY_U3P_USB_EVENT_SETCONF: op=FX_CONFIGURE; break;
    case CY_U3P_USB_EVENT_SETINTF: op=FX_INTERFACE; break;
    case CY_U3P_USB_EVENT_SUSPEND: op=FX_SUSPEND; break;
    case CY_U3P_USB_EVENT_RESUME: op=FX_RESUME; break;
    case CY_U3P_USB_EVENT_CONNECT:
    case CY_U3P_USB_EVENT_DISCONNECT:
    case CY_U3P_USB_EVENT_RESET: op=FX_RESET; break;
    default: return;
    }
    if (op==FX_RESET || op==FX_CONFIGURE) configuration=0;
    uint32_t next=fx_select(selection,op,data);
    if (next!=selection) observing=false;
    selection=next;
    if (op==FX_CONFIGURE && data==1) {
        if (++epoch==0) ++epoch;
        configuration=epoch;
    }
    fx_worker_notify();
}

bool fx_device_quiesce(void)
{
    observing=false;
    CyU3PUsbEnableITPEvent(CyFalse);
    return fx_link_stop(&session.link);
}

void fx_events_register(void)
{
    configuration=0;
    selection=fx_select(selection,FX_RESET,0);
    CyU3PUsbRegisterEventCallback(usb_event);
}

// Call in worker context even when USB service interrupts have stopped.
bool fx_device_reconcile(struct fx_audio *audio,uint32_t token)
{
    uint32_t request=selection;
    bool granted=token && token==configuration;
    if (!granted || request!=session.applied || !audio || !audio->locked) {
        observing=false;
        CyU3PUsbEnableITPEvent(CyFalse);
    }
    if (!fx_reconcile(&session,audio,request,granted,&fx_gpif_dma,&fx_usb_io)) {
        if (observing) {
            observing=false;
            CyU3PUsbEnableITPEvent(CyFalse);
        }
        return false;
    }
    if (!observing) {
        boundary=(struct fx_boundary){0};
        last_progress=CyU3PGetTime();
        tick=completed=0;
        bad_sample=false;
        observing=true;
        if (CyU3PUsbEnableITPEvent(CyTrue)!=CY_U3P_SUCCESS) {
            observing=false;
            session.fault=true;
            fx_link_stop(&session.link);
            return false;
        }
    }
    if (selection==request) return true;
    observing=false;
    CyU3PUsbEnableITPEvent(CyFalse);
    fx_link_stop(&session.link);
    return false;
}

bool fx_device_poll(void)
{
    if (!observing || session.applied!=selection || !session.link.bridge.active)
        goto stop;
    uint32_t interval=tick;
    uint32_t bytes=completed;
    if (interval!=tick) return true; // interrupt between reads, retry immediately
    if (bad_sample) goto failed;
    if (interval==boundary.interval) {
        // A halted USB clock produces no new interrupt to report its loss.
        // A coarse OS tick watchdog supplements the per-interval checks.
        if (CyU3PGetTime()-last_progress>=2) goto failed;
        return true;
    }
    last_progress=CyU3PGetTime();
    if (interval-boundary.interval!=1 ||
        !fx_link_boundary(&session.link,&boundary,interval,bytes)) goto failed;
    if (session.applied==selection && observing) return true;
    goto stop;
failed:
    session.fault=true;
stop:
    observing=false;
    CyU3PUsbEnableITPEvent(CyFalse);
    fx_link_stop(&session.link);
    return false;
}
