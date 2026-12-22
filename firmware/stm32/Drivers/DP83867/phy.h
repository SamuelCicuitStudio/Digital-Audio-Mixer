// SPDX-License-Identifier: MIT
#ifndef BETTY_PHY_H
#define BETTY_PHY_H
#include "../FPGA/live_spi.h"

#define BETTY_MDIO 0x0f04u
#define BETTY_PHY_CONTROL 0x0f05u
#define BETTY_PHY_RELEASE 0x4e455401u
/* MAIN U20 RX_D0 and RX_D2 both pulled low (R609 and R610). */
#define BETTY_NET_PHY_ADDRESS 0u

enum phy_state { PHY_OFF, PHY_BOOT, PHY_CONFIG, PHY_POLL, PHY_FAULT };
struct betty_phy {
    enum phy_state state;
    uint32_t started, last_poll;
    uint16_t status, original, straps;
    uint8_t address, step, tag;
    bool gigabit, clear_failed;
};
/* Zero-initialize. Call from the sole SPI owner. Address comes from the
   board straps. Release requires an explicit request and stable rails. */
void betty_phy_service(struct betty_phy *phy, bool enable, uint8_t address,
                       uint32_t now_ms, betty_live_exchange io, void *ctx);
#endif
