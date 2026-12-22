// SPDX-License-Identifier: MIT
#pragma once

// U20 DP83867 RGZ. Clause 22 registers are 16 bits. Extended addresses
// use the REGCR / ADDAR sequence. Access directions describe driver use.

// Read the first PHY identifier word.
#define DP83867_PHYIDR1 0x02u
// Read the model and revision. Bits 3:0 vary by silicon revision.
#define DP83867_PHYIDR2 0x03u
// Expected PHYIDR1 value.
#define DP83867_ID1 0x2000u
// Compare the manufacturer and model while accepting different revisions.
#define DP83867_ID2_MASK 0xfff0u
// Expected PHYIDR2 after masking the revision.
#define DP83867_ID2 0xa230u
// Write the extended access mode and device address.
#define DP83867_REGCR 0x0du
// Write the extended address, then read or write its data.
#define DP83867_ADDAR 0x0eu
// REGCR address phase, vendor device 31.
#define DP83867_MMD_ADDR 0x001fu
// REGCR data phase, device 31 without address auto-increment.
#define DP83867_MMD_DATA 0x401fu
// Read negotiated speed, duplex, resolution and live link.
#define DP83867_PHYSTS 0x11u
// PHYSTS bits 15:13 and 11:10 select speed, duplex, resolved and link.
#define DP83867_LINK_MASK 0xec00u
// PHYSTS expected for resolved full-duplex gigabit link.
#define DP83867_LINK_1G_FULL 0xac00u
// Read latched boot straps before configuring the interface.
#define DP83867_STRAP_STS1 0x006eu
// Compare the address and required mode straps from TI table 8-38.
#define DP83867_STRAP_MASK 0x118fu
// Read, modify and verify transmit and receive delay codes.
#define DP83867_RGMIIDCTL 0x0086u
// RGMIIDCTL low byte holds TX and RX delay nibbles.
#define DP83867_DELAY_MASK 0x00ffu
// Program code 7 on both paths. Board timing still requires validation.
#define DP83867_DELAY_CODES 0x0077u
// Read, modify and verify RGMII interface and delay enables.
#define DP83867_RGMIICTL 0x0032u
// RGMIICTL bit 7 enables RGMII. Bits 1:0 enable TX and RX delays.
#define DP83867_RGMII_ENABLE 0x0083u
