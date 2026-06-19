import os
from sqlalchemy import create_engine # <-- create_all dihapus dari sini
from sqlalchemy.orm import sessionmaker
from sqlalchemy.dialects.postgresql import insert
from src.models.event import ProcessedEvent, Base

DATABASE_URL = os.getenv("DATABASE_URL", "postgresql://user:pass@storage:5432/db")

engine = create_engine(
    DATABASE_URL, 
    pool_size=500,        # Kapasitas jalur utama
    max_overflow=500      # Kapasitas jalur cadangan saat macet
)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

def init_db():
    Base.metadata.create_all(bind=engine)

def save_event_idempotent(db, event_data: dict):
    stmt = insert(ProcessedEvent).values(
        topic=event_data['topic'],
        event_id=event_data['event_id'],
        timestamp=event_data['timestamp'],
        source=event_data['source'],
        payload=event_data['payload']
    ).on_conflict_do_nothing(index_elements=['topic', 'event_id'])
    
    result = db.execute(stmt)
    db.commit()
    return result.rowcount > 0