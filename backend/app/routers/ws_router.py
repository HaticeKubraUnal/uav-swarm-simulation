import asyncio
import json
from fastapi import APIRouter, WebSocket, WebSocketDisconnect
from app.db.redis_client import redis_client

# canlı radar verisini frontend'e kesintisiz ve gecikmesiz aktaran WebSocket iletişim hattıdır.
router = APIRouter()    

# Geleneksel HTTP istekleri tek seferliktir; sen sayfayı yenilersin, sunucu cevap verir ve iletişim biter. 
# WebSocket ise sunucu ile tarayıcı arasında hiç kapanmayan, canlı bir radyo frekansı kurar.
@router.websocket("/ws/radar")
async def radar_endpoint(websocket: WebSocket):

    # Gelen radar bağlantı isteğini onaylar ve çift yönlü canlı hattı başlatır.
    await websocket.accept()

    try:    # Bağlantı açık olduğu sürece yapılacak işlemler:
        while True:   # İletişim kopana kadar döngü devam eder.
            live_state = None
            
            # .keys() -> Redis'in yerleşik arama motorudur
            # Redis'ten hafızandaki başlığı sim_state: ile başlayan tüm (*) kayıtların listesini getir
            # Mesela aynı anda birden fazla senaryo başlatıldığında keys bunu Python listesi olarak kaydeder
            # ["sim_state:1", "sim_state:2", "sim_state:3"]
            keys = await redis_client.keys("sim_state:*")    
            
            # Sunucu elindeki listeye bakar ve tek tek dolaşır.
            for key in keys:
                data = await redis_client.get(key)          # .get() -> Redis'ten sırası gelen kaydın karşısında ne yazdığını okur.
                if data:
                    state = json.loads(data)                # Redis sadece string saklayabilir ve sunucu bunu alıp Python'un içini okuyabileceği bir dict'e dönüştürür.
                    if state.get("is_running") == True:     # Aktif mi diye bakar
                        live_state = state                  # live_state -> İHA'ları, hedefleri ve batarya gibi metrikleri içeren pakettir. -> Her senaryo için oluşturur.
                        break
                # Bulamazsa buradan None döner
            
            # Aktif paket varsa
            if live_state:
                await websocket.send_json(live_state)       # Bu İHA bilgilerini arayüzde uçakların ekranda milisaniyelik bir tepkiyle hareket etmesini sağlar.
                # await -> radar bulduğu simülasyonun bilgilerini tarayıcıya yollarken sunucunun donmasını engeller.

            # Aktif paket yoksa
            else:
                await websocket.send_json({"is_running": False, "ihalar": [], "targets": []})
            
            # 10 FPS hızında veri gönderir - ihaların takılmadan/ışınlanmadan ilerlemesini sağlar.
            # Ayrıca while döngüsünün hızını yavaşlatır böylece çökmeyi engeller.
            await asyncio.sleep(0.1) 

    # Eğer radar ekranını açan kullanıcı sekmeyi kapatırsa veya interneti koparsa, sistem çökmez. Hata verir.        
    except WebSocketDisconnect:
        print("Tactical terminal disconnected.")
        