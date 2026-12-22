// SPDX-License-Identifier: MIT
#pragma once

// U82 port 1. The supervisor samples all three registers without writes.

// Read port 1 logic levels after polarity inversion.
#define TCA9535_INPUT_1 0x01u
// Read the polarity mask. A set bit inverts the corresponding input.
#define TCA9535_POLARITY_1 0x05u
// Read direction. A set bit means input, a clear bit means output.
#define TCA9535_CONFIG_1 0x07u
