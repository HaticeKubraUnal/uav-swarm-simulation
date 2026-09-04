import asyncio
from fastapi import APIRouter, WebSocket, WebSocketDisconnect
from app.services.simulation_service import active_simulations

# canlı radar verisini frontend'e kesintisiz ve gecikmesiz aktaran WebSocket iletişim hattıdır.
router = APIRouter()    

@router.websocket("/ws/radar")
async def radar_endpoint(websocket: WebSocket):

    # Gelen radar bağlantı isteğini onaylar ve çift yönlü canlı hattı başlatır.
    await websocket.accept()

    try:    # Bağlantı açık olduğu sürece yapılacak işlemler:
        while True:   # İletişim kopana kadar döngü devam eder.
            live_state = None
            
            # RAM'deki tüm simülasyonları tarar ve aktif olanı bulur ve sonucu lice_state 'e atar.
            for sim_id, state in active_simulations.items():
                if state.get("is_running") == True:
                    live_state = state
                    break
                # Bulamazsa buradan None döner
            
            if live_state:
                await websocket.send_json(live_state)
                # await -> radar bulduğu simülasyonun bilgilerini tarayıcııya yollarken sunucunun donmasını engeller.

            else:
                await websocket.send_json({"is_running": False, "ihalar": [], "targets": []})
                # await -> içi boş veri yollanırken sunucunun kilitlenmesini engeller.
            
            # 10 FPS hızında veri gönderir - ihaların takılmadan/ışınlanmadan ilerlemesini sağlar.
            # Ayrıca while döngüsünün hızını yavaşlatır böylece çökmeyi engeller.
            await asyncio.sleep(0.1) 

    # Eğer radar ekranını açan kullanıcı sekmeyi kapatırsa veya interneti koparsa, sistem çökmez. Hata verir.        
    except WebSocketDisconnect:
        print("Taktiksel terminal bağlantısı kesildi.")
