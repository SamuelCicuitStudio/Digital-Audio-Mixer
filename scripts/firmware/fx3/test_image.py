"""Exercise the ROM format independently of the SDK image build."""
from pathlib import Path
import re
import struct
import unittest

from check_image import STAGING_BYTES, check


def image(control=0x1c, second=0x40003004):
    return b"CY" + bytes((control, 0xb0)) + struct.pack(
        "<9I", 1, 0x40003000, 1, 1, second, 2, 0, 0x40003000, 3)


class Boot(unittest.TestCase):
    def test_staging(self):
        policy = (Path(__file__).resolve().parents[3] / "firmware") / "stm32/Policy/update.h"
        match = re.search(r"#define\s+BETTY_FX3_SLOT\s+(0x[0-9a-fA-F]+)u", policy.read_text())
        self.assertEqual(int(match[1], 16), STAGING_BYTES)
        with self.assertRaisesRegex(ValueError, "staging"):
            check(bytes(STAGING_BYTES + 1))

    def test_spi_control(self):
        for value in range(256):
            with self.subTest(control=value):
                if value in range(0, 0x30, 2):
                    self.assertEqual(check(image(value)), (2, 0x40003000))
                else:
                    with self.assertRaises(ValueError):
                        check(image(value))

    def test_invalid_sections(self):
        for blob in (image(second=0x40003000), image(second=0x40003005),
                     image()[:-1], image() + image(), image()[:-4] + bytes(4)):
            with self.assertRaises(ValueError):
                check(blob)


if __name__ == "__main__":
    unittest.main()
