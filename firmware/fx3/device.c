// SPDX-License-Identifier: MIT
// On-target packet self-test. Leave USB disconnected and GPIF disabled.
#include "cyu3system.h"
#include "cyu3os.h"
#include "cyu3error.h"
#include "bridge.h"
#include "attach.h"
#include "worker.h"
#include "gpif.h"
#include "descriptors.h"
#include "endpoints.h"
#include "cyu3usb.h"

/* Debugger readback only. Never interpret a pass as permission to stream. */
volatile uint32_t betty_fx3_check_status;
static struct fx_descriptors descriptors;
static struct fx_audio *active_audio;
static uint8_t ep0[32] __attribute__((aligned(32)));
static CyBool_t clock_request(uint32_t lo,uint32_t hi)
{
    // Fast enumeration handles standard requests. Let the SDK stall unsupported
    // class requests. SendEP0Data completes the status stage itself.
    int length=fx_clock_setup(active_audio,lo,hi,ep0,sizeof ep0);
    if (length<=0) return CyFalse;
    CyU3PReturnStatus_t status=CyU3PUsbSendEP0Data((uint16_t)length,ep0);
    if (status!=CY_U3P_SUCCESS) betty_fx3_check_status=0xe4;
    return CyTrue;
}
static bool register_descriptor(enum fx_descriptor kind,uint8_t *data,void *context)
{
    (void)context;
    static const CyU3PUSBSetDescType_t types[]={
        CY_U3P_USB_SET_SS_DEVICE_DESCR,CY_U3P_USB_SET_HS_DEVICE_DESCR,
        CY_U3P_USB_SET_DEVQUAL_DESCR,CY_U3P_USB_SET_SS_BOS_DESCR,
        CY_U3P_USB_SET_FS_CONFIG_DESCR,CY_U3P_USB_SET_HS_CONFIG_DESCR,
        CY_U3P_USB_SET_SS_CONFIG_DESCR
    };
    if ((unsigned)kind>=FX_DESC_COUNT) return false;
    if (kind>=FX_LANGUAGE)
        return CyU3PUsbSetDesc(CY_U3P_USB_SET_STRING_DESCR,kind-FX_LANGUAGE,data)==CY_U3P_SUCCESS;
    return CyU3PUsbSetDesc(types[kind],0,data)==CY_U3P_SUCCESS;
}

bool fx_sdk_start(void) { return CyU3PUsbStart()==CY_U3P_SUCCESS; }
bool fx_sdk_connect(bool enable)
{
    return CyU3PConnectState(enable ? CyTrue : CyFalse,CyTrue)==CY_U3P_SUCCESS;
}
bool fx_sdk_stop(void)
{
    if (CyU3PUsbStop()!=CY_U3P_SUCCESS) return false;
    active_audio=NULL;
    return true;
}

/* Called once by the attach worker after USB start, before connect.
   Neither provisioning nor a link start is performed by this self-test. */
bool betty_fx3_register(const struct fx_identity *id,struct fx_audio *audio,bool ac,unsigned bus_ma)
{
    if (!audio || !audio->locked || (audio->rate!=48000 && audio->rate!=96000) ||
        !fx_describe(&descriptors,id,audio->channels,ac,bus_ma,register_descriptor,NULL))
        return false;
    active_audio=audio;
    fx_events_register();
    CyU3PUsbRegisterSetupCallback(clock_request,CyTrue);
    return true;
}

static CyU3PThread worker;
static uint8_t stack[4096] __attribute__((aligned(32)));
static uint8_t usb[FX_MAX_PACKET], gpif[FX_MAX_PACKET], returned[FX_MAX_PACKET];
static uint8_t playback[FX_MAX_PACKET];
static struct fx_bridge bridge;
static unsigned read_pos,committed;

// Test the same frame acquisition and commit loop without enabling PIB or USB.
static bool ram_ok(void) { return true; }
static void ram_halt(void) {}
static bool ram_path(enum fx_path p) { return p==FX_RX || p==FX_TX; }
static bool ram_create(enum fx_path p,unsigned size,unsigned count)
{
    return count && size==(p==FX_RX ? FX_FRAME_BYTES : FX_MAX_PACKET);
}
static bool ram_buffer(enum fx_path p,uint8_t **data,unsigned *size)
{
    if (p==FX_RX && read_pos>sizeof gpif-FX_FRAME_BYTES) return false;
    *data=p==FX_RX ? gpif+read_pos : playback;
    *size=p==FX_RX ? FX_FRAME_BYTES : sizeof playback;
    return true;
}
static bool ram_finish(enum fx_path p,unsigned bytes)
{
    if (p==FX_RX) read_pos+=bytes;
    else committed=bytes;
    return true;
}
static const struct fx_dma ram_dma={
    ram_ok,ram_create,ram_path,ram_ok,ram_buffer,ram_finish,ram_halt,ram_path,ram_ok
};

static void check_stream(uint32_t arg)
{
    (void)arg;
    struct fx_audio audio;
    uint8_t config[FX_SS_CONFIG],feedback[4];
    uint8_t get[8]={0xa1,1,0,1,0,FX_CLOCK,4,0};
    betty_fx3_check_status=3;
    if (!fx_gpif_check()) return;
    // Unprovisioned devices must fail before the first SDK registration.
    const struct fx_identity blank={0};
    if (!fx_uac_init(&audio,2,48000,true) || betty_fx3_register(&blank,&audio,true,0)) return;
    for (unsigned n=2;n<=12;n+=10) {
        if (fx_uac_config(config,sizeof config,n,false,true,0)!=FX_HS_CONFIG ||
            fx_uac_config(config,sizeof config,n,true,true,0)!=FX_SS_CONFIG) return;
    }
    for (unsigned k=0;k<sizeof usb;k++) usb[k]=(uint8_t)(k*73u+1u);
    for (unsigned rate=48000;rate<=96000;rate*=2) {
        if (!fx_uac_init(&audio,12,rate,true) ||
            !fx_uac_alt(&audio,FX_PLAY_IF,1) || !fx_uac_alt(&audio,FX_CAPTURE_IF,1) ||
            fx_uac_control(&audio,get,config,sizeof config,NULL,NULL)!=4 ||
            !fx_uac_feedback(&audio,rate,8000,feedback) || feedback[2]!=rate/8000) return;
        for (unsigned f=rate/8000-1;f<=rate/8000+1;f++) {
            unsigned bytes=f*FX_FRAME_BYTES;
            if (fx_play(&audio.pcm,gpif,sizeof gpif,usb,bytes)!=bytes ||
                fx_capture(&audio.pcm,returned,sizeof returned,gpif,bytes)!=bytes) return;
            for (unsigned i=0;i<bytes;i++)
                if (returned[i]!=(i%4 ? usb[i] : 0)) return;
        }
        for (unsigned i=0;i<rate/8000;i++) {
            gpif[i*FX_FRAME_BYTES]=(uint8_t)i;
            gpif[i*FX_FRAME_BYTES+20]=0xb3;
        }
        size_t bytes=(rate/8000)*FX_FRAME_BYTES;
        read_pos=committed=0;
        struct fx_result result;
        if (!fx_bridge_open(&bridge,&audio,&ram_dma) ||
            !fx_bridge_run(&bridge,0,rate/8000,usb,bytes,returned,sizeof returned,&result) ||
            read_pos!=bytes || committed!=bytes ||
            !result.send_feedback || result.feedback[2]!=rate/8000 ||
            result.playback_bytes!=bytes || result.capture_bytes!=bytes ||
            result.inserted_silence) return;
        for (size_t i=0;i<bytes;i++)
            if (playback[i]!=returned[i] || playback[i]!=(i%4 ? usb[i] : 0)) return;
        if (!fx_bridge_close(&bridge) || audio.locked) return;
    }
    betty_fx3_check_status=0x42545901;
    struct fx_board board={.descriptor_ma=0};
    if (fx_board_read(&board) && !fx_workers_start(&board))
        betty_fx3_check_status=0xe5;
}

void CyFxApplicationDefine(void)
{
    betty_fx3_check_status=2;
    if (CyU3PThreadCreate(&worker,"BETTY PCM",check_stream,0,stack,sizeof stack,
                          8,8,CYU3P_NO_TIME_SLICE,CYU3P_AUTO_START)!=CY_U3P_SUCCESS)
        betty_fx3_check_status=0xe2;
}

int main(void)
{
    /* CYUSB3014-BZXI, GPIF DQ0..15 and SPI flash on GPIO53..56.
       Do not start the GPIF state machine or advertise a USB endpoint. */
    CyU3PIoMatrixConfig_t pins = {
        .isDQ32Bit = CyFalse,
        .useSpi = CyTrue,
        .useI2C = CyTrue,
        .lppMode = CY_U3P_IO_MATRIX_LPP_SPI_ONLY
    };
    CyU3PSysClockConfig_t sys={
        .setSysClk400=CyTrue, .cpuClkDiv=2, .dmaClkDiv=2, .mmioClkDiv=2,
        .useStandbyClk=CyFalse, .clkSrc=CY_U3P_SYS_CLK
    };
    if (CyU3PDeviceInit(&sys)==CY_U3P_SUCCESS) {
        if (CyU3PDeviceConfigureIOMatrix(&pins)!=CY_U3P_SUCCESS) {
            betty_fx3_check_status=0xe3;
            for (;;) {}
        }
        betty_fx3_check_status=1;
        CyU3PKernelEntry();
    }
    betty_fx3_check_status=0xe1;
    for (;;) {}
}
