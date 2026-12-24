import json
import shutil
import tempfile
import zipfile
from datetime import datetime, timezone
from pathlib import Path

from app.database.connection import SessionLocal
from app.database.models import AnalysisResult, Attachment, Track
from app.library.service import update_track

CARD_EXTENSION = ".slcard"
FORMAT_VERSION = 1
IMPORT_MEDIA_DIR = Path("data/imported_media")


class CardIOError(Exception):
    """Ошибка экспорта или импорта карточки трека."""


def _safe_rel_name(raw_path: str, fallback_prefix: str) -> str:
    p = Path(raw_path)
    name = p.name or f"{fallback_prefix}.bin"
    return name.replace("..", "_")


def export_track_card(track_id: int, output_path: str | Path) -> Path:
    dest = Path(output_path)
    if dest.suffix.lower() != CARD_EXTENSION:
        dest = dest.with_suffix(CARD_EXTENSION)
    dest.parent.mkdir(parents=True, exist_ok=True)

    session = SessionLocal()
    try:
        track = session.query(Track).filter(Track.id == track_id).first()
        if track is None:
            raise CardIOError(f"Трек с id={track_id} не найден")

        analyses = (
            session.query(AnalysisResult)
            .filter(AnalysisResult.track_id == track.id)
            .order_by(AnalysisResult.id)
            .all()
        )
        attachments = (
            session.query(Attachment)
            .filter(Attachment.track_id == track.id)
            .order_by(Attachment.id)
            .all()
        )

        with tempfile.TemporaryDirectory(prefix="soundlab_export_") as tmp:
            tmp_dir = Path(tmp)
            files_dir = tmp_dir / "files"
            files_dir.mkdir(parents=True, exist_ok=True)

            copied_files: dict[str, str] = {}

            def pack_file(src_str: str | None, key: str, prefix: str) -> str | None:
                if not src_str:
                    return None
                src = Path(src_str)
                if not src.exists() or not src.is_file():
                    return None
                arc_name = f"files/{prefix}_{_safe_rel_name(src_str, prefix)}"
                target = tmp_dir / arc_name
                shutil.copy2(src, target)
                copied_files[key] = arc_name
                return arc_name

            cover_arc = pack_file(track.cover_path, "cover", "cover")
            audio_arc = pack_file(track.file_path, "audio", "audio")

            attachments_payload = []
            for idx, att in enumerate(attachments):
                att_arc = pack_file(att.file_path, f"att_{idx}", f"att_{att.id}")
                attachments_payload.append(
                    {
                        "filename": att.filename,
                        "file_type": att.file_type,
                        "archive_path": att_arc,
                    }
                )

            analyses_payload = [
                {
                    "bpm": a.bpm,
                    "musical_key": a.musical_key,
                    "analyzed_at": a.analyzed_at.isoformat() if a.analyzed_at else None,
                }
                for a in analyses
            ]

            manifest = {
                "format": "soundlab.card",
                "version": FORMAT_VERSION,
                "exported_at": datetime.now(timezone.utc).isoformat(),
                "track": {
                    "title": track.title,
                    "artist": track.artist,
                    "duration": track.duration,
                    "bpm": track.bpm,
                    "musical_key": track.musical_key,
                    "guitar_tuning": track.guitar_tuning,
                    "notes": track.notes,
                    "cover_archive_path": cover_arc,
                    "audio_archive_path": audio_arc,
                },
                "analyses": analyses_payload,
                "attachments": attachments_payload,
            }

            (tmp_dir / "manifest.json").write_text(
                json.dumps(manifest, ensure_ascii=False, indent=2),
                encoding="utf-8",
            )

            with zipfile.ZipFile(dest, "w", compression=zipfile.ZIP_DEFLATED) as zf:
                for item in tmp_dir.rglob("*"):
                    if item.is_file():
                        zf.write(item, item.relative_to(tmp_dir).as_posix())

        return dest
    finally:
        session.close()


def _safe_extract_zip(zf: zipfile.ZipFile, dest_dir: Path) -> None:
    root = dest_dir.resolve()
    for member in zf.infolist():
        member_path = (dest_dir / member.filename).resolve()
        if not str(member_path).startswith(str(root) + "/") and member_path != root:
            raise CardIOError("Небезопасный путь внутри .slcard архива")
        zf.extract(member, dest_dir)


def import_track_card(card_path: str | Path) -> Track:
    src = Path(card_path)
    if not src.exists() or not src.is_file():
        raise CardIOError("Файл карточки не найден")

    with tempfile.TemporaryDirectory(prefix="soundlab_import_") as tmp:
        tmp_dir = Path(tmp)
        try:
            with zipfile.ZipFile(src, "r") as zf:
                _safe_extract_zip(zf, tmp_dir)
        except zipfile.BadZipFile as exc:
            raise CardIOError("Файл повреждён или не является корректным .slcard") from exc

        manifest_path = tmp_dir / "manifest.json"
        if not manifest_path.exists():
            raise CardIOError("В карточке отсутствует manifest.json")

        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        if manifest.get("format") != "soundlab.card":
            raise CardIOError("Неизвестный формат карточки")
        if int(manifest.get("version", 0)) > FORMAT_VERSION:
            raise CardIOError("Карточка создана в более новой версии SoundLab")

        track_data = manifest.get("track") or {}
        title = (track_data.get("title") or "").strip()
        if not title:
            raise CardIOError("В карточке не указано название трека")

        stamp = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S_%f")
        media_dir = IMPORT_MEDIA_DIR / stamp
        media_dir.mkdir(parents=True, exist_ok=True)

        def restore_file(arc_rel: str | None, prefix: str) -> str | None:
            if not arc_rel:
                return None
            src_file = tmp_dir / arc_rel
            if not src_file.exists() or not src_file.is_file():
                return None
            out_file = media_dir / f"{prefix}_{src_file.name}"
            shutil.copy2(src_file, out_file)
            return str(out_file)

        cover_path = restore_file(track_data.get("cover_archive_path"), "cover")
        audio_path = restore_file(track_data.get("audio_archive_path"), "audio")

        session = SessionLocal()
        try:
            track = Track(
                title=title,
                artist=track_data.get("artist"),
                file_path=audio_path,
                cover_path=cover_path,
                duration=track_data.get("duration"),
                bpm=track_data.get("bpm"),
                musical_key=track_data.get("musical_key"),
                guitar_tuning=track_data.get("guitar_tuning"),
                notes=track_data.get("notes"),
            )
            session.add(track)
            session.flush()

            for item in manifest.get("analyses") or []:
                analyzed_at = None
                raw_dt = item.get("analyzed_at")
                if raw_dt:
                    try:
                        analyzed_at = datetime.fromisoformat(raw_dt)
                    except ValueError:
                        analyzed_at = None

                session.add(
                    AnalysisResult(
                        track_id=track.id,
                        bpm=item.get("bpm"),
                        musical_key=item.get("musical_key"),
                        analyzed_at=analyzed_at or datetime.now(timezone.utc),
                    )
                )

            for idx, att in enumerate(manifest.get("attachments") or []):
                att_path = restore_file(att.get("archive_path"), f"att_{idx}")
                if att_path:
                    session.add(
                        Attachment(
                            track_id=track.id,
                            filename=att.get("filename") or Path(att_path).name,
                            file_path=att_path,
                            file_type=att.get("file_type") or "file",
                        )
                    )

            session.commit()
            session.refresh(track)
            return track
        except Exception:
            session.rollback()
            raise
        finally:
            session.close()


def refresh_track_metadata_from_card(track_id: int, card_path: str | Path) -> bool:
    """Опционально: обновить метаданные существующего трека без дублирования."""
    src = Path(card_path)
    with zipfile.ZipFile(src, "r") as zf:
        manifest = json.loads(zf.read("manifest.json").decode("utf-8"))
    t = manifest.get("track") or {}
    return update_track(
        track_id,
        bpm=t.get("bpm"),
        musical_key=t.get("musical_key"),
        guitar_tuning=t.get("guitar_tuning"),
        notes=t.get("notes"),
    )
