# SPDX-License-Identifier: MIT
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "reference_models"))
from ethernet import ethernet, management
from pc_peer import RATES, pattern

if __name__ == "__main__":
    folder = ROOT / "build" / "vectors"
    folder.mkdir(exist_ok=True, parents=True)
    with (folder / "duplex.hex").open("wb") as file:
        for rate in RATES:
            for seq in range(8):
                for stream in (1, 2):
                    frame = ethernet(pattern(stream, seq, rate, 72))
                    file.write("".join(f"{x:02x}\n" for x in frame).encode("ascii"))
        file.write("".join(f"{x:02x}\n" for x in management()).encode("ascii"))
