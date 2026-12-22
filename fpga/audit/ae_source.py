# SPDX-License-Identifier: MIT
"""Resolve inputs of the historical AE implementation, never a new build."""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
FROZEN = (
    "rtl/audio_interfaces/audio_bridge.v",
    "rtl/audio_interfaces/serial_audio.v",
    "rtl/dsp/dynamics/strip_bank.v",
    "rtl/dsp/filters/strip_eq.v",
    "rtl/ethernet/pcm_packet.v",
    "rtl/ethernet/mac_tx.v",
    "rtl/ethernet/mac_rx.v",
    "rtl/top/betty_network.v",
    "rtl/mixer/system_mixer.v",
    "rtl/top/betty_system.v",
)


def source(path):
    if path.relative_to(ROOT).as_posix() in FROZEN:
        return ROOT / "audit/ae" / (path.name + ".ae")
    return path
