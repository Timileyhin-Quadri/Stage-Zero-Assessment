"""
SQLAlchemy model for persisting classification results.
"""

from datetime import datetime

from sqlalchemy import Column, Integer, String, Float, Boolean, DateTime

from app.database import Base


class ClassificationRecord(Base):
    __tablename__ = "classification_records"

    id = Column(Integer, primary_key=True, autoincrement=True)
    name = Column(String, nullable=False, index=True)
    gender = Column(String, nullable=True)
    probability = Column(Float, nullable=True)
    sample_size = Column(Integer, nullable=True)
    is_confident = Column(Boolean, nullable=True)
    processed_at = Column(DateTime, nullable=False, default=datetime.utcnow)
    status = Column(String, nullable=False, default="success")
    error_message = Column(String, nullable=True)
