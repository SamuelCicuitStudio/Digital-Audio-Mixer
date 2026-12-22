// SPDX-License-Identifier: MIT
#include "gpif.h"
#include "bridge.h"
#include "cyu3os.h"
#include "cyu3error.h"
#include "cyu3pib.h"
#include "betty_gpif.h"

bool fx_gpif_check(void)
{
    const CyU3PGpifConfig_t *c=&CyFxGpifConfig;
    if (c->stateCount!=19 || c->regCount<13 || START!=0 ||
        CAP_WORD!=CAP_TEST+1 || PLAY_WORD!=PLAY_TEST+1) return false;
    // GPIF register indices 9..12 are direction, default, polarity and toggle.
    // CTL0..2 output, CTL4 input. Default deasserted and active high.
    // Internal positive-edge clock output, synchronous >=50 MHz, LE, 16 bits.
    return (c->regData[0]&0x738)==0x330 && (c->regData[1]&12)==4 &&
           (c->regData[9]&0x33f)==0x15 && (c->regData[10]&7)==7 &&
           !(c->regData[11]&0x17) && !(c->regData[12]&7);
}

// A failed deinitialization keeps the single PIB owner reserved. Never
// reinitialize a live peripheral from a second session.
static bool pib_owned;
static bool unload(void)
{
    if (!pib_owned || CyU3PPibDeInit()!=CY_U3P_SUCCESS) return false;
    pib_owned=false;
    return true;
}

static bool fx_gpif_load(void)
{
    CyU3PPibClock_t clock={
        .clkDiv=8, .isHalfDiv=CyFalse, .isDllEnable=CyTrue, .clkSrc=CY_U3P_SYS_CLK
    };
    if (pib_owned || !fx_gpif_check() || CyU3PPibInit(CyTrue,&clock)!=CY_U3P_SUCCESS)
        return false;
    pib_owned=true;
    if (CyU3PGpifLoad(&CyFxGpifConfig)==CY_U3P_SUCCESS &&
        CyU3PGpifSocketConfigure(0,CY_U3P_PIB_SOCKET_0,1,CyFalse,0)==CY_U3P_SUCCESS &&
        CyU3PGpifSocketConfigure(1,CY_U3P_PIB_SOCKET_1,1,CyFalse,0)==CY_U3P_SUCCESS)
        return true;
    unload();
    return false;
}

static CyU3PDmaChannel channels[2];
static bool create(enum fx_path p,unsigned size,unsigned count)
{
    CyU3PDmaChannelConfig_t cfg={
        .size=size,.count=count,.dmaMode=CY_U3P_DMA_MODE_BYTE,
        .prodSckId=p==FX_RX ? CY_U3P_PIB_SOCKET_0 : CY_U3P_CPU_SOCKET_PROD,
        .consSckId=p==FX_RX ? CY_U3P_CPU_SOCKET_CONS : CY_U3P_PIB_SOCKET_1
    };
    return CyU3PDmaChannelCreate(&channels[p],p==FX_RX ? CY_U3P_DMA_TYPE_MANUAL_IN :
                                CY_U3P_DMA_TYPE_MANUAL_OUT,&cfg)==CY_U3P_SUCCESS;
}
static bool arm(enum fx_path p)
{
    return CyU3PDmaChannelSetXfer(&channels[p],0)==CY_U3P_SUCCESS;
}
static bool start(void)
{
    return CyU3PGpifSMStart(START,ALPHA_START)==CY_U3P_SUCCESS;
}
static bool buffer(enum fx_path p,uint8_t **data,unsigned *bytes)
{
    CyU3PDmaBuffer_t buf;
    if (CyU3PDmaChannelGetBuffer(&channels[p],&buf,CYU3P_NO_WAIT)!=CY_U3P_SUCCESS)
        return false;
    *data=buf.buffer;
    *bytes=p==FX_RX ? buf.count : buf.size;
    return true;
}
static bool finish(enum fx_path p,unsigned bytes)
{
    if (p==FX_RX) return CyU3PDmaChannelDiscardBuffer(&channels[p])==CY_U3P_SUCCESS;
    return CyU3PDmaChannelCommitBuffer(&channels[p],bytes,0)==CY_U3P_SUCCESS;
}
static void halt(void) { CyU3PGpifDisable(CyTrue); }
static bool release_channel(enum fx_path p)
{
    return CyU3PDmaChannelReset(&channels[p])==CY_U3P_SUCCESS &&
           CyU3PDmaChannelDestroy(&channels[p])==CY_U3P_SUCCESS;
}
const struct fx_dma fx_gpif_dma={
    fx_gpif_load,create,arm,start,buffer,finish,halt,release_channel,unload
};
