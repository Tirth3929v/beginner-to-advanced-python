"""
Day 94: Retro 8-Bit Chiptune Audio Synthesizer
Pure Python standard-library WAV generator and async sound effects player.
Zero external dependencies required.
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
    """Encodes normalized [-1.0, 1.0] float samples into a 16-bit mono WAV file."""
    with wave.open(path, "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(SAMPLE_RATE)
        frames = bytearray()
        for s in samples:
            clamped = max(-1.0, min(1.0, s))
            frames.extend(struct.pack("<h", int(clamped * 32767)))
        wf.writeframes(bytes(frames))


def _square_sweep(freq_start: float, freq_end: float, duration: float, volume: float = 0.22) -> list[float]:
    n = int(SAMPLE_RATE * duration)
    out = []
    phase = 0.0
    for i in range(n):
        t = i / max(1, n - 1)
        freq = freq_start + (freq_end - freq_start) * t
        phase += 2.0 * math.pi * freq / SAMPLE_RATE
        env = (1.0 - t) ** 0.7
        val = 1.0 if math.sin(phase) >= 0 else -1.0
        out.append(val * volume * env)
    return out


def _noise_explosion(duration: float, base_freq: float = 110.0, volume: float = 0.32) -> list[float]:
    n = int(SAMPLE_RATE * duration)
    out = []
    rng = random.Random(42)
    phase = 0.0
    last_noise = 0.0
    for i in range(n):
        t = i / max(1, n - 1)
        # Stepped low-fi sample-and-hold noise for authentic 8-bit crunch
        if i % 6 == 0:
            last_noise = rng.uniform(-1.0, 1.0)
        freq = base_freq * (1.0 - 0.65 * t)
        phase += 2.0 * math.pi * freq / SAMPLE_RATE
        rumble = math.sin(phase)
        env = (1.0 - t) ** 1.3
        out.append((0.65 * last_noise + 0.35 * rumble) * volume * env)
    return out


def _arpeggio(notes: list[float], note_dur: float, volume: float = 0.24) -> list[float]:
    out = []
    for freq in notes:
        n = int(SAMPLE_RATE * note_dur)
        for i in range(n):
            t = i / max(1, n - 1)
            env = math.sin(math.pi * min(1.0, t * 4.0)) * (1.0 - t * 0.5)
            wave_val = 1.0 if math.sin(2.0 * math.pi * freq * (i / SAMPLE_RATE)) >= 0 else -1.0
            out.append(wave_val * volume * env)
    return out


def _ufo_warble(duration: float = 0.38, volume: float = 0.20) -> list[float]:
    n = int(SAMPLE_RATE * duration)
    out = []
    phase = 0.0
    for i in range(n):
        t = i / max(1, n - 1)
        lfo = math.sin(2.0 * math.pi * 8.0 * (i / SAMPLE_RATE))
        freq = 540.0 + 160.0 * lfo
        phase += 2.0 * math.pi * freq / SAMPLE_RATE
        env = math.sin(math.pi * t)
        out.append(math.sin(phase) * volume * env)
    return out


class SoundFXManager:
    """Manages cached retro WAV assets and non-blocking arcade audio playback."""

    def __init__(self, enabled: bool = True):
        self.enabled = enabled and HAS_WINSOUND
        self.muted = False
        self._files: Dict[str, str] = {}
        self._cache_dir = os.path.join(tempfile.gettempdir(), "day94_space_invaders_sfx")
        if self.enabled:
            self._prepare_sounds()

    def _prepare_sounds(self) -> None:
        try:
            os.makedirs(self._cache_dir, exist_ok=True)
            specs = {
                "laser": lambda: _square_sweep(980.0, 220.0, 0.09, 0.20),
                "spread": lambda: _arpeggio([780.0, 1040.0, 620.0], 0.035, 0.20),
                "explosion": lambda: _noise_explosion(0.18, 150.0, 0.28),
                "player_hit": lambda: _noise_explosion(0.42, 85.0, 0.36),
                "ufo": lambda: _ufo_warble(0.36, 0.18),
                "powerup": lambda: _arpeggio([523.25, 659.25, 783.99, 1046.50], 0.055, 0.22),
                "wave_clear": lambda: _arpeggio([440.0, 554.37, 659.25, 880.0], 0.09, 0.24),
                "game_over": lambda: _arpeggio([392.0, 349.23, 311.13, 261.63], 0.14, 0.25),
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
