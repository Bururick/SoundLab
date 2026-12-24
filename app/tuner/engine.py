from __future__ import annotations

import math
from dataclasses import dataclass
import numpy as np

NOTE_NAMES = ["C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "A#", "B"]


@dataclass(slots=True)
class TunerReading:
    frequency_hz: float | None
    note: str
    octave: int | None
    cents: float
    rms: float


def estimate_pitch_autocorr(samples: np.ndarray, sample_rate: int, min_hz: float = 55.0, max_hz: float = 1200.0) -> float | None:
    x = np.asarray(samples, dtype=np.float64)
    if x.size < 512:
        return None

    x = x - np.mean(x)
    window = np.hanning(x.size)
    xw = x * window

    n = 1 << (2 * x.size - 1).bit_length()
    spec = np.fft.rfft(xw, n=n)
    acf = np.fft.irfft(spec * np.conj(spec), n=n)[: x.size]
    if acf[0] <= 1e-12:
        return None
    acf /= acf[0]

    min_lag = max(1, int(sample_rate / max_hz))
    max_lag = min(x.size - 2, int(sample_rate / min_hz))
    if max_lag <= min_lag:
        return None

    segment = acf[min_lag:max_lag]
    peak_idx = int(np.argmax(segment)) + min_lag
    if acf[peak_idx] < 0.35:
        return None

    # Параболическая интерполяция пика для точности по центам
    y0, y1, y2 = acf[peak_idx - 1], acf[peak_idx], acf[peak_idx + 1]
    denom = y0 - 2.0 * y1 + y2
    delta = 0.5 * (y0 - y2) / denom if abs(denom) > 1e-12 else 0.0
    lag = peak_idx + delta
    return float(sample_rate / lag) if lag > 0 else None


def freq_to_tuner_reading(freq_hz: float | None, rms: float, a4_hz: float = 440.0) -> TunerReading:
    if freq_hz is None or freq_hz <= 0:
        return TunerReading(frequency_hz=None, note="--", octave=None, cents=0.0, rms=rms)

    midi_float = 69.0 + 12.0 * math.log2(freq_hz / a4_hz)
    midi_nearest = int(round(midi_float))
    cents = (midi_float - midi_nearest) * 100.0

    note_idx = midi_nearest % 12
    octave = (midi_nearest // 12) - 1
    return TunerReading(
        frequency_hz=round(freq_hz, 2),
        note=NOTE_NAMES[note_idx],
        octave=octave,
        cents=round(cents, 1),
        rms=rms,
    )
