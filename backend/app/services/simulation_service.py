import math
import random
import asyncio
import time
from typing import Dict, Any

from app.db.redis_client import get_sim_state, set_sim_state, delete_sim_state


# 1. MATEMATİK VE HESAPLAMA MOTORU -------------------------------------------------------------------------------

# İHA'nın kendine en yakın hedefi bulması için tüm hedeflerle olan uzaklığını hesaplarız.
def calculate_distance(x1: float, y1: float, x2: float, y2: float) -> float:    
    # -> float: Fonksiyon işini bitirdiğinde geriye virgüllü bir sayı (mesafe sonucu) döndüreceğini garanti eder.
    return math.sqrt((x2 - x1)**2 + (y2 - y1)**2)


# Simülasyonu başlatır
async def initialize_simulation(scenario_id: int, iha_count: int, target_count: int, map_w: int, map_h: int):
    
    # Dışarıdan ne gelirse gelsin, haritayı KESİNLİKLE 1600x900'e sabitliyoruz.
    # Böylece Radar ile Python hesaplamaları %100 uyumlu olacak.
    map_w = 1600
    map_h = 900

    # 1. İHA LİSTESİ
    ihalar = []
    for i in range(iha_count):   # Mesela iha_count 3 gelirse döngü 0,1,2 için 3 defa çalışır.
        ihalar.append({          # Her yeni döngüde yeni İHA verisini alıp listemizin en sonuna yazar.
            "id": i + 1,                                    # burası sayesinde ihalara sırayla 1,2,3 id numaralarını verdik.
            "x": random.uniform(100, map_w - 100),          # Harita eninde rastgele yerleşir
            "y": random.uniform(100, map_h - 100),          # Harita boyunda rastgele yerleşir
            "battery": 100.0,                               # Başlangıç bataryası %100
            "force_rtb": False,                             # Operatörün manuel geri çağırma (RTB) şalteri
            "damage": 60,                                   # ihanın vurduğu hasar
            "ammo": 4,                                      # 4 adet füze taşıyor
            "last_hit_id": None                             # Son vurduğu hedefin hafıza kaydı
        })

    # 2. HEDEF LİSTESİ
    targets = []
    for i in range(target_count):
        is_critical = random.choices([True, False], weights=[20, 80])[0]    # %20 ihtimalle kritik hedef oluyor.
        
        targets.append({
            "id": i + 1,
            "x": random.uniform(100, map_w - 100),
            "y": random.uniform(100, map_h - 100),
            "is_active": True,                              # Hedef aktif mi yoksa vurulmuş mu onu söyler
            "is_critical": is_critical,                     # Kritik hedef olup olmadığı
            "hp": 100                                       # Hedefin dayanıklılık puanı/hedefin canı
        })


    # RAM de tutulma yeri (veriler oluşturduğumuz dict'te tutuluyor)
    # İHA ve hedef bilgisi içeren listeler tek bir pakette toplanıyor ve diğer senaryolarla karışmaması için üzerine id numarası yazılıyor.
    state_dict = { # active_simulations sözlüğü yerine geçici bir Python sözlüğü oluşturduk.
        "scenario_id": scenario_id,
        "is_running": True,
        "map_width": map_w,
        "map_height": map_h,

        "ihalar": ihalar,
        "targets": targets,

        # Burada sayaşlarımız başlar: Şuan hepsini 0'dan başlatıp simülasyon sonucunda güncellenmiş verilerimizi arayüzümüzden kullanıcıya veririz.
        "metrics": {
            "destroyed_targets": 0, 
            "crashed_uavs": 0, 
            "rtb_uavs": 0,
            "total_ammo_used": 0, 
            "total_distance": 0.0, 
            "start_time": time.time()
        }
    }
    
    await set_sim_state(scenario_id, state_dict)    # Oluşturulan paketi doğrudan Redis'e yazıyoruz.
    return state_dict                               # Oluşturduğumuz devasa koordinat paketini gösterir.


# 2. ASENKRON SİMÜLASYON DÖNGÜSÜ -------------------------------------------------------------------------------

async def simulation_loop(scenario_id: int):

    speed = 15.0          # FPS=10 -> Motor 1 saniyede 10 defa çalışır demek. speed=15.0 -> o 10 kareden bir tanesinde attığı adımın büyüklüğüdür.
    battery_drain = 0.5   # Her adımda bataryası 0.5 azalır.

    while True:
        
        state = await get_sim_state(scenario_id) # Her 0.1 saniyede istenen senaryonun güncel durumunu Redis'ten çeker.
        if not state or not state.get("is_running"): # Senaryo yoksa işlemi iptal ederiz
            break

        # Tam ortaya üssü kurar
        base_x = state.get("map_width", 1600) / 2
        base_y = state.get("map_height", 900) / 2

        # for dögüsüyle bir ihanın başına gelebilecek tüm durumları değerlendiriyoruz
        for iha in state["ihalar"][:]:    # [:] ile listenin bir kopyası üzerinde geziyoruz, böylece asıl listemiz bozulmuyor.

            # 1. Bataryası biten İHA için "Son Dalış" veya "Kendini İmha (Zeroize)" Protokolü
            if iha["battery"] <= 0:

                if state["targets"]:
                    # Haritada hedef varsa en yakın olanı bulur
                    closest_target = min(state["targets"], key=lambda t: calculate_distance(iha["x"], iha["y"], t["x"], t["y"]))   # key=lambda -> hedeflerin isimlerine değil, Öklid (mesafe) formülüne bakarak kendisine en yakın hedefi seçermesini sağlar.
                    distance = calculate_distance(iha["x"], iha["y"], closest_target["x"], closest_target["y"])
                    
                    # Eğer düşerken bir aktif hedefe çok yakınsa (50 piksel), üstüne çakılarak son hasarını ver
                    if distance <= 50.0 and closest_target["is_active"]:
                        closest_target["hp"] -= iha["damage"]

                        if closest_target["hp"] <= 0:                   # Uçağın düşmesiyle hedefin canını kontrol eder.
                            closest_target["is_active"] = False         # Hedef yok olmuşsa pasif duruma getirir.
                            state["metrics"]["destroyed_targets"] += 1  # Yok Edilen Hedefler" sayacını 1 artırır
                
                # Düşen İHA'yı radardan siler ve bu ihanın döngüsünü bitirir
                state["ihalar"].remove(iha)             # Böylece döngü tekrar başladığında bu iha listemizden silinmiş olur.
                state["metrics"]["crashed_uavs"] += 1   # Düşen İHA sayacı artar
                continue 

            # İHA, bulunduğu noktadan üsse dönmesi için tam olarak ne kadar bataryaya ihtiyacı olduğunu hesaplar
            dist_to_base = calculate_distance(iha["x"], iha["y"], base_x, base_y)
            required_battery = (dist_to_base / speed) * battery_drain

            active_targets = []
            for t in state["targets"]:       
                if t["is_active"] == True and t["id"] != iha.get("last_hit_id"):    # Hedef aktifse VE az önce vurduğu hedefin aynısı değilse (ihanın aynı hedefe geri dönmesi verimsiz olur)
                    active_targets.append(t)                                        # Yeni aktif hedefler listemize eklenir


            # 2. KAMİKAZE (HVT) VE ÜSSE DÖNÜŞ (RTB) KARAR MEKANİZMASI
            # Aktif hedef kalmadıysa üsse döner
            if not active_targets: 
                target = {"x": base_x, "y": base_y, "is_base": True}

            # Aktif hedef varsa en yakını hesaplar
            else:
                nearest_target = min(active_targets, key=lambda t: calculate_distance(iha["x"], iha["y"], t["x"], t["y"]))

                no_ammo = iha["ammo"] <= 0
                forced_rtb = iha["force_rtb"]
                critical_battery = iha["battery"] <= (required_battery + 2.0)
                critical_target = nearest_target.get("is_critical")

                should_return_to_base = (
                    no_ammo 
                    or forced_rtb
                    or (critical_battery and not critical_target)
                    )

                if should_return_to_base:
                    target = {"x": base_x, "y": base_y, "is_base": True}

                # Hiçbiri gerçekleşmediyse en yakına gider
                else:
                    target = nearest_target


            distance = calculate_distance(iha["x"], iha["y"], target["x"], target["y"])

            # 3. Hedefe, benim bir saniyede alabileceğim yoldan daha az mesafe kaldıysa
            if distance <= speed:  
                state["metrics"]["total_distance"] += distance # metrics kısmına gittiğimiz mesafeyi ekleriz

                # İhamız kendini hedefe kitler
                iha["x"] = target["x"]  
                iha["y"] = target["y"]

                # Eğer hedefimiz üs değilse ateşler ve mermi sayacı artar
                if not target.get("is_base"):
                    target["hp"] -= iha["damage"]       
                    iha["ammo"] -= 1                    
                    iha["last_hit_id"] = target["id"]   
                    state["metrics"]["total_ammo_used"] += 1

                    # Eğer hedefimizin canı bittiyse pasif duruma getirir ve vurulan hedef sayacı artar
                    if target["hp"] <= 0:               
                        target["is_active"] = False     
                        state["metrics"]["destroyed_targets"] += 1

            # Henüz hedefe ulaşmadıysa ilerlemeye devam eder ve kat edilen yol sayacı artar
            else:
                dx = target["x"] - iha["x"]
                dy = target["y"] - iha["y"]
                iha["x"] += (dx / distance) * speed
                iha["y"] += (dy / distance) * speed
                iha["battery"] -= battery_drain
                state["metrics"]["total_distance"] += speed

        await set_sim_state(scenario_id, state)     # Her adımın sonunda güncel hesaplamayı Redis'e kaydeder (redis_client)
        await asyncio.sleep(0.1)                    # Simülasyonun 10 FPS çalışmasını sağlar.
        # Mesela 2.0 yapsaydık; ihalar saniyede 1 kez hareket edeceği için radarda atlayarak ilerlerdi.
        

# 3. ACİL DURUM PROTOKOLLERİ ---------------------------------------------------------------------------------

# Simülasyonu durdurur
async def stop_simulation(scenario_id: int) -> dict:
    # await -> Redis veriyi bulup getirene kadar sen bu satırda bekletir. Ama bu sırada bütün sunucuyu felç etmez, diğer operatörlerin API isteklerine cevap verir.
    # Eğer await yazmasaydık, Python Redis'in işini bitirmesini bir milisaniye bile beklemeden yıldırım hızıyla bir alt satıra atlardı.
    # state değişkeninin içine de gerçek uçuş verisi kopyalanamazdı.
    state = await get_sim_state(scenario_id)

    if state and state.get("is_running"):               # Simülasyon varsa ve aktifse girer
        state["is_running"] = False                     # Durdurur
        await set_sim_state(scenario_id, state)         # Durdurulduğunu Redis'e kaydet

        metrics = state["metrics"]                      # metrics paketini getir
        duration = time.time() - metrics["start_time"]  # Toplam çalışma zamanını hesaplar

        # state'in içindeki target'lara tek tek bak ve aktif olanlara bak. 
        # Bu koşulu sağlayanlara 1 ver ve hepsini topla. Böylece Kalan hedef sayısını buluruz.
        remaining_targets = sum(1 for t in state["targets"] if t["is_active"])

        return {
            "scenario_id": scenario_id,
            "destroyed_targets": metrics["destroyed_targets"],
            "remaining_targets": remaining_targets,
            "crashed_uavs": metrics["crashed_uavs"],
            "rtb_uavs": metrics["rtb_uavs"],
            "total_ammo_used": metrics["total_ammo_used"],
            "total_distance": round(metrics["total_distance"], 2),
            "mission_duration_seconds": round(duration, 2),
            "success": metrics["destroyed_targets"] > 0
        }
    return None


# Simülasyonu siler
async def delete_simulation_state(scenario_id: int):
    await stop_simulation(scenario_id)                  # Simülasyon Durdurulmadan senaryo silinmeye çalışıldıysa önce gidip motoru durdurur.
    await delete_sim_state(scenario_id)                 # Çalışması durdurulmuş senaryoyu Redis'ten tamamen siler


# Belirli bir İha'yı siler (Manuel Kaza/Düşürme)
async def drop_iha_from_simulation(scenario_id: int, iha_id: int) -> bool:      # Hangi senaryoda hangi ihanın vurulacağını belirler
    state = await get_sim_state(scenario_id)                                    # Doğru senaryoyu bulup state değişkenine yazar (REDIS)

    if not state or not state.get("is_running"):            # Senaryo yoksa yada durduruşmuşsa
        return False                                        # Hata verir
        
    for index, iha in enumerate(state.get("ihalar", [])):   # state'deki ihalar listesine girer ve her birini numaralandırır
        if iha["id"] == iha_id:                             # gönderilen ihanın id'si bizim listemizdekilerden herhangi biri ile eşleşiyorsa if'e girer
            state["ihalar"].pop(index)                      # O indexteki iha'yı siler
            state["metrics"]["crashed_uavs"] += 1           # Düşen/kaybolan iha'yı metrics ksımımıza yazar (1 ekler) ve işlem true döner.
            await set_sim_state(scenario_id, state)         # Düşme olayını Redis'e kaydet
            return True
            
    return False        # Tüm ihaları taradıktan sonra o id'ye sahip bir iha bulamazsa False döner.


# Manuel geri çağırma - RTB
async def force_iha_rtb(scenario_id: int, iha_id: int) -> bool:   # Üsttekinin aynısı
    state = await get_sim_state(scenario_id)
    if not state or not state.get("is_running"):
        return False

    for iha in state.get("ihalar", []):                     # ihalar paketindeki tüm ihaları tarar.
        if iha["id"] == iha_id:                             # Gelen id 'de bir iha varsa girer

            if not iha.get("force_rtb"):                    # İha zaten RTB modundaysa girmez.
                iha["force_rtb"] = True                     # Değilse, RTB moduna alınır.
                state["metrics"]["rtb_uavs"] += 1           # Üsse dönen iha sayısı 1 artar.
                await set_sim_state(scenario_id, state)     # Geri çağırma olayını Redis'e kaydet
            return True                                     # İstenen iha bulunup üsse döndüğü için True döner.
    return False                                            # İstenen id'de bir iha bulunamadıysa False döner.