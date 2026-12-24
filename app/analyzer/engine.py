from dataclasses import dataclass
from pathlib import Path
import numpy as np

PITCH_CLASSES = ["C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "A#", "B"]

MAJOR_PROFILE = np.array([6.35, 2.23, 3.48, 2.33, 4.38, 4.09, 2.52, 5.19, 2.39, 3.66, 2.29, 2.88])
MINOR_PROFILE = np.array([6.33, 2.68, 3.52, 5.38, 2.60, 3.53, 2.54, 4.75, 3.98, 2.69, 3.34, 3.17])


@dataclass
class AudioAnalysisData:
    bpm: float
    musical_key: str
    duration: float
    rms_db: float
    peak_db: float


def _select_best_bpm(candidates: list[float], center_bpm: float = 120.0) -> float:
    valid = [float(b) for b in candidates if b and np.isfinite(b) and b > 0]
    if not valid:
        return 0.0

    base = valid[0]
    pool: list[tuple[float, float]] = []
    for b in valid:
        for factor, penalty in ((0.5, 0.12), (1.0, 0.0), (2.0, 0.12)):
            val = b * factor
            if 65.0 <= val <= 185.0:
                score = abs(np.log2(val / center_bpm)) + penalty
                pool.append((score, val))

    if not pool:
        val = base
        while val < 80.0:
            val *= 2.0
        while val > 180.0:
            val /= 2.0
        return val

    pool.sort(key=lambda item: item[0])
    return pool[0][1]


def _estimate_key(y: np.ndarray, sr: int) -> str:
    import librosa

    chroma = librosa.feature.chroma_cqt(y=y, sr=sr)
    chroma_mean = chroma.mean(axis=1)
    if np.allclose(chroma_mean, 0):
        return "Unknown"

    chroma_norm = chroma_mean / (np.linalg.norm(chroma_mean) + 1e-9)
    best_score = -1e9
    best_label = "Unknown"

    for shift in range(12):
        maj = np.roll(MAJOR_PROFILE, shift)
        min_ = np.roll(MINOR_PROFILE, shift)
        maj_score = float(np.dot(chroma_norm, maj / np.linalg.norm(maj)))
        min_score = float(np.dot(chroma_norm, min_ / np.linalg.norm(min_)))
        tonic = PITCH_CLASSES[shift]

        if maj_score > best_score:
            best_score = maj_score
            best_label = f"{tonic} major"
        if min_score > best_score:
            best_score = min_score
            best_label = f"{tonic} minor"

    return best_label


def analyze_audio_file(file_path: str | Path, max_duration: float = 120.0) -> AudioAnalysisData:
    import librosa

    path = Path(file_path)
    if not path.exists() or not path.is_file():
        raise FileNotFoundError(f"Аудиофайл не найден: {path}")

    y, sr = librosa.load(str(path), sr=22050, mono=True, duration=max_duration)
    if y.size == 0:
        raise ValueError("Пустой аудиопоток")

    duration = float(librosa.get_duration(path=str(path)))
    onset_env = librosa.onset.onset_strength(y=y, sr=sr)

    tempo_beat, _ = librosa.beat.beat_track(
        y=y,
        sr=sr,
        onset_envelope=onset_env,
        start_bpm=120.0,
    )
    beat_bpm = float(np.asarray(tempo_beat).reshape(-1)[0]) if np.asarray(tempo_beat).size else 0.0

    candidates = [beat_bpm]
    if hasattr(librosa.feature, "tempo"):
        tempo_prior = librosa.feature.tempo(onset_envelope=onset_env, sr=sr, start_bpm=120.0)
        if np.asarray(tempo_prior).size:
            candidates.append(float(np.asarray(tempo_prior).reshape(-1)[0]))

    bpm = _select_best_bpm(candidates, center_bpm=120.0)
    musical_key = _estimate_key(y, sr)

    rms = float(np.sqrt(np.mean(y ** 2)))
    peak = float(np.max(np.abs(y)))
    rms_db = float(20 * np.log10(max(rms, 1e-9)))
    peak_db = float(20 * np.log10(max(peak, 1e-9)))

    return AudioAnalysisData(
        bpm=round(bpm, 1),
        musical_key=musical_key,
        duration=round(duration, 2),
        rms_db=round(rms_db, 1),
        peak_db=round(peak_db, 1),
    )
