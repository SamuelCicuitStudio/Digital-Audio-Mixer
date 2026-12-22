// SPDX-License-Identifier: MIT
#include "supervisor.h"
#include "cyu3system.h"
#include "cyu3os.h"
#include "cyu3error.h"
#include "cyu3i2c.h"

// Register-mode I2C blocks. Only the low-priority supervisor worker may call it.
bool fx_bus_start(void)
{
    CyU3PI2cConfig_t cfg={.bitRate=100000,.isDma=CyFalse,
                          .busTimeout=400000,.dmaTimeout=0xffff};
    if (CyU3PI2cInit()!=CY_U3P_SUCCESS) return false;
    if (CyU3PI2cSetConfig(&cfg,NULL)==CY_U3P_SUCCESS) return true;
    CyU3PI2cDeInit();
    return false;
}

bool fx_bus_exchange(struct fx_lease *lease,struct fx_request q,bool provisioned,unsigned ma)
{
    uint8_t tx[FX_QUERY],rx[FX_REPLY];
    CyU3PI2cPreamble_t pre={.buffer={FX_TARGET<<1},.length=1,.ctrlMask=0};
    if (!fx_begin(lease,q,CyU3PGetTime(),tx)) return false;
    if (CyU3PI2cTransmitBytes(&pre,tx,sizeof tx,0)==CY_U3P_SUCCESS) {
        pre.buffer[0]|=1;
        if (CyU3PI2cReceiveBytes(&pre,rx,sizeof rx,0)==CY_U3P_SUCCESS)
            return fx_accept(lease,rx,sizeof rx,CyU3PGetTime(),provisioned,ma);
    }
    *lease=(struct fx_lease){0};
    return false;
}
