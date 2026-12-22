# SPDX-License-Identifier: MIT
"""Optional offline check against the repository's FPGA peer. No sockets."""
import subprocess
import sys
import tempfile
from pathlib import Path

root = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(root / 'fpga/reference_models'))
from pc_peer import pattern

with tempfile.TemporaryDirectory() as tmp:
    records = Path(tmp) / 'packets.bin'
    with records.open('wb') as out:
        for rate in (48_000, 96_000):
            for count in range(1, 73):
                for stream in (1, 2):
                    for sample in (0, 1, 2**32 - 1, 2**32, 2**64 - 1):
                        out.write(pattern(stream, sample, rate, count).pack())
    subprocess.run([sys.argv[1], str(records)], check=True)
