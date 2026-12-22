// SPDX-License-Identifier: MIT
#include <assert.h>
#include "i2c.h"
#include "../Drivers/TCA9535/tca9535.h"
#include "../Drivers/TPS25751/tps25751.h"
#include "../Drivers/PGA2500/pga2500_hal.h"
#include "../Drivers/Cirrus/cirrus.h"
#include "../Drivers/FPGA/fpga_hal.h"

unsigned hi2c1, hspi1, hspi2, hspi4, selects=63;
static unsigned expected, calls, fail_at, addr, busy;
unsigned HAL_SPI_GetState(unsigned *bus) { (void)bus; return busy ? 0 : HAL_SPI_STATE_READY; }
unsigned HAL_GPIO_ReadPin(unsigned *port, uint16_t mask) { return !!(*port & mask); }
void HAL_GPIO_WritePin(unsigned *port, uint16_t mask, unsigned level)
{
    assert(mask==expected && port==&selects);
    if (level) *port |= mask;
    else *port &= ~mask;
}
HAL_StatusTypeDef HAL_SPI_TransmitReceive(unsigned *bus, uint8_t *tx, uint8_t *rx,
                                         uint16_t size, uint32_t timeout)
{
    assert(tx && rx && timeout==3 && selects==(63u ^ expected));
    if (!expected) assert(bus==&hspi1 && size==8);
    else if (expected<4) assert(bus==&hspi2 && size==12);
    else assert(bus==&hspi4 && size==6);
    return ++calls==fail_at ? HAL_TIMEOUT : HAL_OK;
}
HAL_StatusTypeDef HAL_I2C_Mem_Read(void *bus, uint16_t address, uint16_t reg,
    uint16_t width, uint8_t *data, uint16_t size, uint32_t timeout)
{
    assert(bus==&hi2c1 && address==addr && width==1);
    if (addr==0x48) {
        const unsigned sequence[]={7,5,1};
        assert(calls<3 && reg==sequence[calls] && size==1 && timeout==3);
    } else assert(reg==3 && size==5 && timeout==10);
    *data=(uint8_t)reg;
    return ++calls==fail_at ? HAL_TIMEOUT : HAL_OK;
}
int main(void)
{
    uint8_t tx[12]={0}, rx[12]={0};
    for (unsigned i=0;i<7;i++) {
        expected=i==6 ? 0 : 1u<<i;
        for (unsigned j=0;j<2;j++) {
            fail_at=calls+j;
            bool ok=i<2 ? pga2500_spi2(&hspi2,(enum pga2500_bank)i,tx,rx) :
                i<6 ? cirrus_spi4(&hspi4,(enum cirrus_device)(i-2),tx,rx) :
                live_exchange(&hspi1,tx,rx);
            assert(ok==(j==0) && selects==63);
        }
    }
    assert(calls==14);
    selects=0;
    assert(!pga2500_spi2(&hspi2,PGA_FLEX_01_06,tx,rx));
    assert(!cirrus_spi4(&hspi4,CS5308_ADC0,tx,rx));
    selects=63;
    busy=1;
    assert(!live_exchange(&hspi1,tx,rx));
    assert(!cirrus_spi4(&hspi4,CS4308_DAC1,tx,rx));
    assert(!pga2500_spi2(&hspi2,PGA_FLEX_07_12,tx,rx));
    assert(calls==14);
    calls=fail_at=0;
    assert(!u5_read(0,3,rx,5) && !u103_read(&hi2c1,3,rx,65537));
    assert(!u5_read(&hi2c1,3,0,5) && !calls);
    addr=0x42;
    assert(u5_read(&hi2c1,3,rx,5)==5);
    addr=0x40;
    assert(u103_read(&hi2c1,3,rx,5)==5);
    fail_at=3;
    assert(!u103_read(&hi2c1,3,rx,5));
    addr=0x48;
    for (fail_at=0;fail_at<=3;fail_at++) {
        calls=0;
        struct u82_port1 sample={9,9,9};
        assert(u82_read_port1(&sample)==!fail_at);
        if (fail_at) assert(calls==fail_at && sample.direction==9 && sample.polarity==9 && sample.input==9);
        else assert(sample.direction==7 && sample.polarity==5 && sample.input==1);
    }
    return 0;
}
