from fastapi import FastAPI, Depends, Query
from sqlalchemy.orm import Session
from sqlalchemy import text  # Ditambahkan untuk query database yang fleksibel
from src.database.session import SessionLocal, init_db, save_event_idempotent
from src.api.schemas import EventCreate
import time

app = FastAPI(title="Distributed Log Aggregator")

# State untuk statistik (Ditambahkan 'topics' dengan tipe set agar otomatis unik)
stats = {
    "received": 0,
    "unique_processed": 0,
    "duplicate_dropped": 0,
    "topics": set(),  
    "start_time": time.time()
}

@app.on_event("startup")
def startup_event():
    init_db()

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

@app.post("/publish")
async def publish_event(event: EventCreate, db: Session = Depends(get_db)):
    stats["received"] += 1
    stats["topics"].add(event.topic)  # Poin Tambahan: Mencatat nama topik yang masuk
    
    # Logika Deduplikasi Persisten
    is_new = save_event_idempotent(db, event.model_dump())
    
    if is_new:
        stats["unique_processed"] += 1
        return {"status": "processed", "event_id": event.event_id}
    else:
        stats["duplicate_dropped"] += 1
        return {"status": "ignored", "detail": "duplicate event"}

@app.get("/events")
async def get_events(
    topic: str = Query(..., description="Filter event unik berdasarkan nama topik"), 
    limit: int = Query(50, description="Maksimal data yang diambil (mencegah browser hang)"),
    db: Session = Depends(get_db)
):
    """
    Mengambil daftar event unik yang telah sukses diproses berdasarkan topik.
    Diberi limit agar browser/Swagger UI tidak crash saat merender belasan ribu data.
    """
    try:
        # Menambahkan klausa LIMIT ke query SQL
        result = db.execute(
            text("SELECT event_id, topic, timestamp, source, payload FROM processed_events WHERE topic = :topic LIMIT :limit"), 
            {"topic": topic, "limit": limit}
        )
        return [dict(row) for row in result.mappings()]
    except Exception as e:
        db.rollback()
        return {
            "status": "error",
            "message": "Terjadi kesalahan saat mengambil data",
            "detail": str(e)
        }

# --- PERBAIKAN: Endpoint GET /stats dengan list 'topics' ---
@app.get("/stats")
async def get_stats():
    return {
        "received": stats["received"],
        "unique_processed": stats["unique_processed"],
        "duplicate_dropped": stats["duplicate_dropped"],
        "topics": list(stats["topics"]),  # Mengubah set menjadi list agar valid jadi JSON
        "uptime": f"{int(time.time() - stats['start_time'])}s"
    }