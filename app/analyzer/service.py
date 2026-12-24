from datetime import datetime, timezone
from pathlib import Path
import re

from app.analyzer.engine import AudioAnalysisData, analyze_audio_file
from app.database.connection import SessionLocal
from app.database.models import AnalysisResult
from app.library.service import add_track, update_track


def _parse_title_artist(file_path: Path) -> tuple[str, str]:
    stem = re.sub(r"\s*\(\d+\)$", "", file_path.stem).strip()
    if " - " in stem:
        artist, title = stem.split(" - ", 1)
        artist = artist.strip() or "Unknown Artist"
        title = title.strip() or stem
        return title, artist
    return stem or "Untitled Track", "Unknown Artist"


def run_and_save_analysis(
    file_path: str | Path,
    track_id: int | None = None,
    apply_to_track: bool = True,
    create_if_missing: bool = True,
) -> tuple[AudioAnalysisData, int, int | None]:
    path = Path(file_path)
    result = analyze_audio_file(path)

    resolved_track_id = track_id
    created_new_track = False

    if resolved_track_id is None and create_if_missing:
        title, artist = _parse_title_artist(path)
        track = add_track(
            title=title,
            artist=artist,
            file_path=str(path),
        )
        resolved_track_id = track.id
        created_new_track = True

    session = SessionLocal()
    try:
        record = AnalysisResult(
            track_id=resolved_track_id,
            bpm=result.bpm,
            musical_key=result.musical_key,
            analyzed_at=datetime.now(timezone.utc),
        )
        session.add(record)
        session.commit()
        session.refresh(record)
        record_id = record.id
    except Exception:
        session.rollback()
        raise
    finally:
        session.close()

    if resolved_track_id is not None and (apply_to_track or created_new_track):
        update_track(
            resolved_track_id,
            file_path=str(path),
            duration=result.duration,
            bpm=result.bpm,
            musical_key=result.musical_key,
        )

    return result, record_id, resolved_track_id
