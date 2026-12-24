from datetime import datetime

from sqlalchemy import Column, DateTime, Float, ForeignKey, Integer, String, Text
from sqlalchemy.orm import relationship

from app.database.connection import Base


class Track(Base):
    __tablename__ = "tracks"

    id = Column(Integer, primary_key=True, index=True)
    title = Column(String(255), nullable=False)
    artist = Column(String(255))
    file_path = Column(String(500))
    cover_path = Column(String(500))
    duration = Column(Float)
    bpm = Column(Float)
    musical_key = Column(String(20))
    guitar_tuning = Column(String(50), default="Standard")
    notes = Column(Text)
    created_at = Column(DateTime, default=datetime.utcnow)

    analysis = relationship(
        "AnalysisResult",
        back_populates="track",
        cascade="all, delete-orphan",
    )

    attachments = relationship(
        "Attachment",
        back_populates="track",
        cascade="all, delete-orphan",
    )


class AnalysisResult(Base):
    __tablename__ = "analysis_results"

    id = Column(Integer, primary_key=True, index=True)
    track_id = Column(Integer, ForeignKey("tracks.id"), nullable=False)
    bpm = Column(Float)
    musical_key = Column(String(20))
    analyzed_at = Column(DateTime, default=datetime.utcnow)

    track = relationship("Track", back_populates="analysis")


class Attachment(Base):
    __tablename__ = "attachments"

    id = Column(Integer, primary_key=True, index=True)
    track_id = Column(Integer, ForeignKey("tracks.id"), nullable=False)
    filename = Column(String(255), nullable=False)
    file_path = Column(String(500), nullable=False)
    file_type = Column(String(50))

    track = relationship("Track", back_populates="attachments")
