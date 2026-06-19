import os
import asyncio
import aiohttp
import time
from src.generator import generate_event

TARGET_URL = os.getenv("TARGET_URL", "http://aggregator:8080/publish")

async def send_event(session, event):
    try:
        async with session.post(TARGET_URL, json=event) as response:
            print(f"Status: {response.status}")
            return response.status
    except Exception as e:
        print(f"Error: {e}")
        return str(e)

async def main():
    print("🚀 Mengirim 1 event...")

    start_time = time.time()

    # Buat 1 event unik
    event = generate_event(False, [])

    async with aiohttp.ClientSession() as session:
        await send_event(session, event)

    end_time = time.time()
    print(f"✅ Selesai! Waktu eksekusi: {end_time - start_time:.2f} detik")

if __name__ == "__main__":
    asyncio.run(main())