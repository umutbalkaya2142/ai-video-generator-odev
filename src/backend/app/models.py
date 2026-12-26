from sqlalchemy import Column, Integer, String, Text, DateTime
from datetime import datetime, timezone
from .database import Base


class GenerationAttempt(Base):
    __tablename__ = "generation_attempts"

    id = Column(Integer, primary_key=True)
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc), index=True)


class Story(Base):
    __tablename__ = "stories"
    
    id = Column(Integer, primary_key=True, index=True)
    topic = Column(String, index=True)
    story_text = Column(Text, nullable=True)
    video_path = Column(String, nullable=True)
    status_message = Column(String, default="Başlatılıyor...")
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))
