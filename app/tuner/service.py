from __future__ import annotations

from collections import deque
import numpy as np
import sounddevice as sd

from app.tuner.engine import TunerReading, estimate_pitch_autocorr, freq_to_tuner_reading


class TunerService:
    def __init__(
        self,
        sample_rate: int = 44100,
        window_size: int = 4096,
        a4_hz: float = 440.0,
        rms_threshold: float = 0.015,
    ) -> None:
        self.sample_rate = sample_rate
        self.window_size = window_size
        self.a4_hz = a4_hz
        self.rms_threshold = rms_threshold

        self._stream: sd.InputStream | None = None
        self._buffer = np.zeros(window_size, dtype=np.float32)
        self._freq_history: deque[float] = deque(maxlen=5)
        self._cents_history: deque[float] = deque(maxlen=5)

    @staticmethod
    def input_devices() -> list[tuple[int, str]]:
        devices = sd.query_devices()
        result: list[tuple[int, str]] = []
        for idx, dev in enumerate(devices):
            if dev.get("max_input_channels", 0) > 0:
                result.append((idx, str(dev["name"])))
        return result

    def start(self, device: int | None = None) -> None:
        if self._stream is not None:
            return
        self._buffer.fill(0.0)
        self._freq_history.clear()
        self._cents_history.clear()

        def _callback(indata: np.ndarray, frames: int, time_info, status) -> None:
            mono = indata[:, 0] if indata.ndim > 1 else indata
            n = min(frames, self.window_size)
            if n < self.window_size:
                self._buffer[:-n] = self._buffer[n:]
                self._buffer[-n:] = mono[-n:]
            else:
                self._buffer[:] = mono[-self.window_size :]

        self._stream = sd.InputStream(
            device=device,
            channels=1,
            samplerate=self.sample_rate,
            blocksize=1024,
            dtype="float32",
            callback=_callback,
        )
        self._stream.start()

    def stop(self) -> None:
        if self._stream is None:
            return
        self._stream.stop()
        self._stream.close()
        self._stream = None

    def read(self) -> TunerReading:
        buf = self._buffer.copy()
        rms = float(np.sqrt(np.mean(np.square(buf, dtype=np.float64))))
        if rms < self.rms_threshold:
            self._freq_history.clear()
            self._cents_history.clear()
            return TunerReading(frequency_hz=None, note="--", octave=None, cents=0.0, rms=round(rms, 4))

        raw_freq = estimate_pitch_autocorr(buf, self.sample_rate)
        if raw_freq is None:
            return TunerReading(frequency_hz=None, note="--", octave=None, cents=0.0, rms=round(rms, 4))

        self._freq_history.append(raw_freq)
        smooth_freq = float(np.median(self._freq_history))
        reading = freq_to_tuner_reading(smooth_freq, rms=round(rms, 4), a4_hz=self.a4_hz)

        self._cents_history.append(reading.cents)
        reading.cents = round(float(np.median(self._cents_history)), 1)
        return reading
