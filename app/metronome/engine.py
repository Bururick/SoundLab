from __future__ import annotations

import numpy as np


def render_click(
    sample_rate: int = 44100,
    freq_hz: float = 660.0,
    duration_sec: float = 0.035,
    gain: float = 0.35,
) -> np.ndarray:
    n = max(1, int(sample_rate * duration_sec))
    t = np.arange(n, dtype=np.float32) / float(sample_rate)

    # Быстрый спад экспонентой + короткий fade-out в хвосте, чтобы не было треска
    decay = np.exp(-t * 140.0)
    tone = np.sin(2.0 * np.pi * freq_hz * t) * decay
    click = 0.75 * tone + 0.25 * np.sin(2.0 * np.pi * (freq_hz * 2.0) * t) * np.exp(-t * 260.0)

    fade_samples = min(n, max(1, int(sample_rate * 0.003)))
    click[-fade_samples:] *= np.linspace(1.0, 0.0, fade_samples, dtype=np.float32)

    peak = float(np.max(np.abs(click))) or 1.0
    return (click / peak * gain).astype(np.float32)


def build_bar_clicks(
    beats_per_bar: int = 4,
    sample_rate: int = 44100,
    accent_freq_hz: float = 1000.0,
    normal_freq_hz: float = 660.0,
    volume: float = 0.5,
) -> list[np.ndarray]:
    beats = max(1, int(beats_per_bar))
    vol = max(0.0, min(1.0, float(volume)))
    accent = render_click(sample_rate=sample_rate, freq_hz=accent_freq_hz, gain=0.6 * vol)
    normal = render_click(sample_rate=sample_rate, freq_hz=normal_freq_hz, gain=0.35 * vol)
    return [accent] + [normal] * (beats - 1)
