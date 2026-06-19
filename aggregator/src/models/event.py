from sqlalchemy import Column, String, JSON, DateTime, UniqueConstraint, Integer
from sqlalchemy.ext.declarative import declarative_base
import datetime

Base = declarative_base()

class ProcessedEvent(Base):
    __tablename__ = "processed_events"

    id = Column(Integer, primary_key=True, index=True)
    topic = Column(String, index=True, nullable=False)
    event_id = Column(String, index=True, nullable=False)
    timestamp = Column(DateTime, default=datetime.datetime.utcnow)
    source = Column(String)
    payload = Column(JSON)

    # KUNCI UTAMA DEDUPLIKASI: Constraint unik gabungan
    __table_args__ = (UniqueConstraint('topic', 'event_id', name='_topic_event_uc'),)