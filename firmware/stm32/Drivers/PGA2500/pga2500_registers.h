// SPDX-License-Identifier: MIT
#pragma once

// TI SBOS289A figures 2 and 5. One 16-bit shift register per preamp.
// Send the high byte first. SDO returns the previous word.

// High byte bit 7 disables the DC servo when set.
#define PGA2500_DC_DISABLE_SHIFT 7u
// High byte bit 6 selects the common-mode servo.
#define PGA2500_CM_SERVO_SHIFT 6u
// High byte bit 4 selects the lower overload threshold.
#define PGA2500_OVERLOAD_SHIFT 4u
// High byte bits 3:0 drive GPO4 through GPO1. Leave bit 5 clear.
#define PGA2500_GPO_MASK 0x0fu
// Low byte gain code 0 selects unity. Codes 1 to 56 represent 10 to 65 dB.
#define PGA2500_GAIN_OFFSET 9u
