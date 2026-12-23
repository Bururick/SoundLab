from app.database.connection import SessionLocal
from app.database.models import Track


def add_track(title, artist=None, file_path=None):
    session = SessionLocal()

    try:
        track = Track(
            title=title,
            artist=artist,
            file_path=file_path
        )

        session.add(track)
        session.commit()
        session.refresh(track)

        return track

    except Exception:
        session.rollback()
        raise

    finally:
        session.close()

def get_all_tracks():
    session = SessionLocal()

    try:
        return session.query(Track).order_by(Track.id).all()
    finally:
        session.close()        

def search_tracks(query):
    session = SessionLocal()

    try:
        return session.query(Track).filter(
            (Track.title.ilike(f"%{query}%")) |
            (Track.artist.ilike(f"%{query}%"))
        ).all()

    finally:
        session.close()

def update_track(track_id, **kwargs):
    session = SessionLocal()

    try:
        track = session.query(Track).filter(
            Track.id == track_id
        ).first()

        if track is None:
            return False

        allowed_fields = {
            "title", "artist", "file_path", "cover_path", "duration",
            "bpm", "musical_key", "guitar_tuning", "notes"
        }

        for field, value in kwargs.items():
            if field in allowed_fields:
                setattr(track, field, value)

        session.commit()
        return True

    except Exception:
        session.rollback()
        raise

    finally:
        session.close()

def delete_track(track_id):
    session = SessionLocal()

    try:
        track = session.query(Track).filter(
            Track.id == track_id
        ).first()

        if track is None:
            return False

        session.delete(track)
        session.commit()
        return True

    except Exception:
        session.rollback()
        raise

    finally:
        session.close()