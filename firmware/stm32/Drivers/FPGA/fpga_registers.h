// SPDX-License-Identifier: MIT
#pragma once

// U1 live SPI bridge. Register addresses are 16-bit word indices.
// Keep in sync with fpga/projects/vivado/betty_c1_live.v.

// Read or write the mixer power lease word. A read never renews it.
#define BETTY_POLICY_ADDR 0x0c00u
// Read the limited-power lease acknowledgement.
#define BETTY_LIMITED_ACK 0x0f03u
// Write run requests. Read back live mixer and transport status.
#define BETTY_LIVE_RUN 0x0f00u
// RUN write bit 0 requests the mixer engine.
#define BETTY_RUN_MIXER 1u
// RUN write bit 1 requests COMPUTER streaming with the mixer running.
#define BETTY_RUN_FX3 2u
// RUN write bit 2 requests the STM32 HOST SAI path.
#define BETTY_RUN_HOST_SAI 4u
// RUN read bit 8 reports the HOST request.
#define BETTY_STATUS_HOST_REQUEST 0x100u
// Read synchronized diagnostic input levels. This is not a packet capture.
#define BETTY_LIVE_RX_PINS 0x0f01u
// RX_PINS bit 22 samples the spare SAI playback lane.
#define BETTY_LIVE_RX_PLAY1 (1u << 22)
// Read the sampled bidirectional pin levels.
#define BETTY_LIVE_RELEASED_PINS 0x0f02u
// Write cue selection, source and Q15 level.
#define BETTY_LIVE_CUE 0x0d00u
// Base address for reading feedback analysis results.
#define BETTY_LIVE_ANALYSIS 0x0e00u
// Output processing register bank i. Adjacent banks are 128 words apart.
#define BETTY_LIVE_OUTPUT(i) (0x2000u + 128u * (i))
// Read the USB audio FIFO status word.
#define BETTY_LIVE_USB 0x001au
// Write a tagged Clause 22 request. Read the bridge status and PHY data.
#define BETTY_MDIO 0x0f04u
// Write the front PHY reset command. Read the sequencer state.
#define BETTY_PHY_CONTROL 0x0f05u
// Keyed PHY_CONTROL write to release U20. Zero requests reset.
#define BETTY_PHY_RELEASE 0x4e455401u
// Read the Ethernet management mailbox. Write a reply byte or consume a frame.
#define BETTY_MAILBOX 0x0f07u
// Write the network audio session lease. Reads return the management mailbox.
#define BETTY_NET_SESSION 0x0f06u
// SPI request opcode for a register write.
#define BETTY_SPI_WRITE 0xa2u
// SPI request opcode for a register read.
#define BETTY_SPI_READ 0x51u
// Reply marker for the previous command in the SPI pipeline.
#define BETTY_SPI_REPLY 0xc1u
// Command bit 31 selects an MDIO write.
#define BETTY_MDIO_WRITE 0x80000000u
// Status bit 31 indicates a transfer in progress.
#define BETTY_MDIO_BUSY 0x80000000u
// Status bit 30 indicates the bridge is ready.
#define BETTY_MDIO_READY 0x40000000u
// Status bit 29 confirms transfer completion.
#define BETTY_MDIO_DONE 0x20000000u
// Status bit 28 reports a rejected command or failed transaction.
#define BETTY_MDIO_FAILED 0x10000000u
// Status bit 17 reports sequencer enable.
#define BETTY_MDIO_ENABLED 0x00020000u
// Status bit 16 indicates PHY reset release.
#define BETTY_MDIO_RESET_N 0x00010000u
// Command bits 30:27 carry the four-bit transaction tag.
#define BETTY_MDIO_TAG_SHIFT 27u
// Command bits 25:21 carry the Clause 22 device address.
#define BETTY_MDIO_PHY_SHIFT 21u
// Command bits 20:16 carry the Clause 22 register index.
#define BETTY_MDIO_REG_SHIFT 16u
// Status bits 27:24 echo the transaction tag.
#define BETTY_MDIO_REPLY_SHIFT 24u
// The transaction counter wraps after tag 15.
#define BETTY_MDIO_TAG_MASK 0x0fu
// Mailbox read bit 31 reports a live NETWORK link.
#define BETTY_MAIL_UP 0x80000000u
// Mailbox read bit 29 allows the next reply byte.
#define BETTY_MAIL_WRITABLE 0x20000000u
// Mailbox read bit 28 marks an available receive byte.
#define BETTY_MAIL_PENDING 0x10000000u
// Mailbox read bit 27 marks the last receive byte.
#define BETTY_MAIL_LAST 0x08000000u
// Mailbox write bit 31 consumes the received byte.
#define BETTY_MAIL_CONSUME 0x80000000u
// Mailbox write bit 8 marks the last transmitted byte.
#define BETTY_MAIL_END 0x100u
