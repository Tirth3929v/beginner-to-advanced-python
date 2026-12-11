"""
Day 95: Retro 2D Racing Audio Synthesizer
Pure Python standard-library WAV generator and async sound effects player.
"""

import math
import os
import random
import struct
import tempfile
import wave
from typing import Dict

try:
    import winsound
    HAS_WINSOUND = True
except ImportError:
    HAS_WINSOUND = False


SAMPLE_RATE = 22050


def _write_wav(path: str, samples: list[float]) -> None:
    with wave.open(path, "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(SAMPLE_RATE)
        frames = bytearray()
        for s in samples:
            clamped = max(-1.0, min(1.0, s))
            frames.extend(struct.pack("<h", int(clamped * 32767)))
        wf.writeframes(bytes(frames))


def _sweep(f0: float, f1: float, duration: float, volume: float = 0.22) -> list[float]:
    n = int(SAMPLE_RATE * duration)
    out = []
    phase = 0.0
    for i in range(n):
        t = i / max(1, n - 1)
        freq = f0 + (f1 - f0) * t
        phase += 2.0 * math.pi * freq / SAMPLE_RATE
        env = math.sin(math.pi * min(1.0, t * 5.0)) * (1.0 - t * 0.6)
        out.append(math.sin(phase) * volume * env)
    return out


def _arpeggio(notes: list[float], note_dur: float, volume: float = 0.22) -> list[float]:
    out = []
    for freq in notes:
        n = int(SAMPLE_RATE * note_dur)
        for i in range(n):
            t = i / max(1, n - 1)
            env = math.sin(math.pi * min(1.0, t * 4.0)) * (1.0 - t * 0.5)
            val = 1.0 if math.sin(2.0 * math.pi * freq * (i / SAMPLE_RATE)) >= 0 else -1.0
            out.append(val * volume * env)
    return out


def _crash_noise(duration: float = 0.36, volume: float = 0.34) -> list[float]:
    n = int(SAMPLE_RATE * duration)
    out = []
    rng = random.Random(95)
    last_n = 0.0
    phase = 0.0
    for i in range(n):
        t = i / max(1, n - 1)
        if i % 5 == 0:
            last_n = rng.uniform(-1.0, 1.0)
        phase += 2.0 * math.pi * (95.0 * (1.0 - 0.6 * t)) / SAMPLE_RATE
        env = (1.0 - t) ** 1.2
        out.append((0.7 * last_n + 0.3 * math.sin(phase)) * volume * env)
    return out


class RacingSoundFX:
    """Manages cached retro racing WAV assets and async playback."""

    def __init__(self, enabled: bool = True):
        self.enabled = enabled and HAS_WINSOUND
        self.muted = False
        self._files: Dict[str, str] = {}
        self._cache_dir = os.path.join(tempfile.gettempdir(), "day95_turbo_racer_sfx")
        if self.enabled:
            self._prepare_sounds()

    def _prepare_sounds(self) -> None:
        try:
            os.makedirs(self._cache_dir, exist_ok=True)
            specs = {
                "start": lambda: _arpeggio([440.0, 554.37, 659.25, 880.0], 0.07, 0.22),
                "nitro": lambda: _sweep(240.0, 760.0, 0.22, 0.20),
                "coin": lambda: _arpeggio([987.77, 1318.51], 0.055, 0.20),
                "powerup": lambda: _arpeggio([523.25, 659.25, 783.99, 1046.50], 0.05, 0.22),
                "near_miss": lambda: _sweep(620.0, 1180.0, 0.11, 0.18),
                "shield_hit": lambda: _sweep(520.0, 180.0, 0.18, 0.24),
                "crash": lambda: _crash_noise(0.38, 0.34),
            }
            for name, builder in specs.items():
                wav_path = os.path.join(self._cache_dir, f"{name}.wav")
                if not os.path.exists(wav_path):
                    _write_wav(wav_path, builder())
                self._files[name] = wav_path
        except Exception:
            self.enabled = False

    def toggle_mute(self) -> bool:
        self.muted = not self.muted
        if self.muted and HAS_WINSOUND:
            try:
                winsound.PlaySound(None, 0)
            except Exception:
                pass
        return self.muted

    def play(self, name: str) -> None:
        if not self.enabled or self.muted:
            return
        wav_path = self._files.get(name)
        if not wav_path or not os.path.exists(wav_path):
            return
        try:
            winsound.PlaySound(wav_path, winsound.SND_FILENAME | winsound.SND_ASYNC)
        except Exception:
            pass
