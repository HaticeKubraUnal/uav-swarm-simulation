import asyncio
import json
from fastapi import APIRouter, WebSocket, WebSocketDisconnect
from app.db.redis_client import redis_client

# canlı radar verisini frontend'e kesintisiz ve gecikmesiz aktaran WebSocket iletişim hattıdır.
router = APIRouter()    

@router.websocket("/ws/radar")
async def radar_endpoint(websocket: WebSocket):

    # Gelen radar bağlantı isteğini onaylar ve çift yönlü canlı hattı başlatır.
    await websocket.accept()

    try:    # Bağlantı açık olduğu sürece yapılacak işlemler:
        while True:   # İletişim kopana kadar döngü devam eder.
            live_state = None
            
            # Redis'teki tüm simülasyon anahtarlarını ("sim_state:*") bulur.
            keys = await redis_client.keys("sim_state:*")
            
            # Bulduğu anahtarları tarar ve aktif olanı bulup live_state'e atar.
            for key in keys:
                data = await redis_client.get(key)
                if data:
                    state = json.loads(data)
                    if state.get("is_running") == True:
                        live_state = state
                        break
                # Bulamazsa buradan None döner
            
            if live_state:
                await websocket.send_json(live_state)
                # await -> radar bulduğu simülasyonun bilgilerini tarayıcıya yollarken sunucunun donmasını engeller.

            else:
                await websocket.send_json({"is_running": False, "ihalar": [], "targets": []})
                # await -> içi boş veri yollanırken sunucunun kilitlenmesini engeller.
            
            # 10 FPS hızında veri gönderir - ihaların takılmadan/ışınlanmadan ilerlemesini sağlar.
            # Ayrıca while döngüsünün hızını yavaşlatır böylece çökmeyi engeller.
            await asyncio.sleep(0.1) 

    # Eğer radar ekranını açan kullanıcı sekmeyi kapatırsa veya interneti koparsa, sistem çökmez. Hata verir.        
    except WebSocketDisconnect:
        print("Taktiksel terminal bağlantısı kesildi.")
        