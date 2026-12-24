from __future__ import annotations

import threading
import numpy as np
import sounddevice as sd

from app.metronome.engine import build_bar_clicks


class MetronomeService:
    def __init__(
        self,
        sample_rate: int = 44100,
        bpm: int = 120,
        beats_per_bar: int = 4,
        volume: float = 0.5,
    ) -> None:
        self.sample_rate = sample_rate
        self.bpm = max(30, min(300, int(bpm)))
        self.beats_per_bar = max(1, min(12, int(beats_per_bar)))
        self.volume = max(0.0, min(1.0, float(volume)))

        self._stream: sd.OutputStream | None = None
        self._lock = threading.Lock()
        self._clicks = build_bar_clicks(
            beats_per_bar=self.beats_per_bar,
            sample_rate=self.sample_rate,
            volume=self.volume,
        )
        self._beat_index = 0
        self._samples_until_next_beat = 0
        self._active_click: np.ndarray | None = None
        self._active_pos = 0
        self._displayed_beat = -1

    @staticmethod
    def output_devices() -> list[tuple[int, str]]:
        devices = sd.query_devices()
        result: list[tuple[int, str]] = []
        for idx, dev in enumerate(devices):
            if dev.get("max_output_channels", 0) > 0:
                result.append((idx, str(dev["name"])))
        return result

    def _rebuild_clicks_locked(self) -> None:
        self._clicks = build_bar_clicks(
            beats_per_bar=self.beats_per_bar,
            sample_rate=self.sample_rate,
            volume=self.volume,
        )
        self._beat_index %= len(self._clicks)

    def configure(self, bpm: int | None = None, beats_per_bar: int | None = None, volume: float | None = None) -> None:
        with self._lock:
            changed_clicks = False
            if bpm is not None:
                self.bpm = max(30, min(300, int(bpm)))
            if beats_per_bar is not None:
                new_beats = max(1, min(12, int(beats_per_bar)))
                if new_beats != self.beats_per_bar:
                    self.beats_per_bar = new_beats
                    changed_clicks = True
            if volume is not None:
                new_vol = max(0.0, min(1.0, float(volume)))
                if abs(new_vol - self.volume) > 1e-4:
                    self.volume = new_vol
                    changed_clicks = True
            if changed_clicks:
                self._rebuild_clicks_locked()

    def start(self, device: int | None = None) -> None:
        if self._stream is not None:
            return
        with self._lock:
            self._rebuild_clicks_locked()
            self._beat_index = 0
            self._samples_until_next_beat = 0
            self._active_click = None
            self._active_pos = 0
            self._displayed_beat = -1

        def _callback(outdata: np.ndarray, frames: int, time_info, status) -> None:
            out = outdata[:, 0] if outdata.ndim > 1 else outdata
            out.fill(0.0)
            pos = 0

            with self._lock:
                samples_per_beat = int(round((60.0 / self.bpm) * self.sample_rate))
                while pos < frames:
                    if self._samples_until_next_beat == 0:
                        click = self._clicks[self._beat_index % len(self._clicks)]
                        self._active_click = click
                        self._active_pos = 0
                        self._displayed_beat = self._beat_index % len(self._clicks)
                        self._beat_index = (self._beat_index + 1) % len(self._clicks)
                        self._samples_until_next_beat = samples_per_beat

                    step = min(frames - pos, self._samples_until_next_beat)
                    if self._active_click is not None and self._active_pos < len(self._active_click):
                        take = min(step, len(self._active_click) - self._active_pos)
                        out[pos : pos + take] += self._active_click[self._active_pos : self._active_pos + take]
                        self._active_pos += take

                    pos += step
                    self._samples_until_next_beat -= step

            if outdata.ndim > 1 and outdata.shape[1] > 1:
                outdata[:, 1:] = outdata[:, :1]

        self._stream = sd.OutputStream(
            device=device,
            channels=2,
            samplerate=self.sample_rate,
            blocksize=256,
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
        with self._lock:
            self._displayed_beat = -1

    def current_beat(self) -> int:
        with self._lock:
            return self._displayed_beat
