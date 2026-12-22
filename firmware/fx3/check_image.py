"""Check FX3 executable sections, entry point and additive checksum."""
from pathlib import Path
import struct
import sys

STAGING_BYTES = 512 * 1024  # STM32 BETTY_FX3_SLOT, independent of U97 density


def check(blob):
    if len(blob) > STAGING_BYTES:
        raise ValueError("Image exceeds STM32 FX3 staging allocation")
    if blob[:2] != b"CY" or len(blob) < 16 or blob[3] != 0xB0:
        raise ValueError("Expected a Cypress executable image")
    # AN76405 section 7. Bits 3:1 are ignored for SPI boot.
    control = blob[2]
    if control & 0xC1 or (control & 0x30) == 0x30:
        raise ValueError("Invalid SPI boot control or reserved SPI rate")
    offset, total, regions = 4, 0, []
    while offset + 8 <= len(blob):
        count, address = struct.unpack_from("<II", blob, offset)
        offset += 8
        if not count:
            if offset + 4 != len(blob) or not any(a <= address < b for a, b in regions):
                raise ValueError("Invalid trailer or entry point")
            if struct.unpack_from("<I", blob, offset)[0] != total & 0xffffffff:
                raise ValueError("Bad payload checksum")
            return len(regions), address
        size = 4 * count
        if size > len(blob)-offset or address + size > 2**32:
            raise ValueError("Truncated section or address wrap")
        if address % 4 or any(address < b and a < address + size for a, b in regions):
            raise ValueError("Unaligned or overlapping image section")
        regions.append((address, address+size))
        total += sum(struct.unpack_from(f"<{count}I", blob, offset))
        offset += size
    raise ValueError("Missing trailer")


if __name__ == "__main__":
    data = Path(sys.argv[1]).read_bytes()
    sections, start = check(data)
    print(f"FX3 image verified, {len(data)} bytes, {sections} sections, entry {start:#x}")
