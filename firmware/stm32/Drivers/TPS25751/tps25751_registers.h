// SPDX-License-Identifier: MIT
#pragma once

// TI SLVUCR8B. U5 and U103 share this counted I2Ct register layout.
// Driver access is read-only. snapshot.h includes the count byte in each buffer.

// Read the four-byte boot mode. APP indicates application firmware.
#define TPS25751_MODE 0x03u
// Read pending events without acknowledging them.
#define TPS25751_INT_EVENT1 0x14u
// Read the interrupt mask used to validate the COMPUTER configuration.
#define TPS25751_INT_MASK1 0x16u
// Read attachment and port role status.
#define TPS25751_STATUS 0x1au
// Read the controller power path switch states.
#define TPS25751_POWER_PATH_STATUS 0x26u
// Read configured port capabilities and role settings.
#define TPS25751_PORT_CONFIG 0x28u
// Read active port control options.
#define TPS25751_PORT_CONTROL 0x29u
// Read all 53 bytes of partner source capabilities on COMPUTER.
#define TPS25751_RX_SOURCE_CAPS 0x30u
// Read the locally advertised source capabilities on HOST.
#define TPS25751_TX_SOURCE_CAPS 0x32u
// Read the locally advertised sink capabilities on COMPUTER.
#define TPS25751_TX_SINK_CAPS 0x33u
// Read the selected power data object for the active contract.
#define TPS25751_ACTIVE_PDO 0x34u
// Read the request data object for the active contract.
#define TPS25751_ACTIVE_RDO 0x35u
// Read automatic sink selection settings on COMPUTER.
#define TPS25751_AUTO_NEGOTIATE_SINK 0x37u
// Read power role and connection information for the sampled port.
#define TPS25751_POWER_STATUS 0x3fu
// Read the COMPUTER controller GPIO configuration for comparison to the boot image.
#define TPS25751_GPIO_CONFIG 0x5cu
