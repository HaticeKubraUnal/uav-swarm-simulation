import asyncio
from fastapi import APIRouter, Depends, HTTPException
from sqlmodel import Session
from app.db.database import get_session
from app.core.security import get_current_user
from app.models.scenario import Scenario, MissionReport
from app.schemas.scenario import ScenarioCreate, ScenarioUpdate
from sqlalchemy import text

from app.db.redis_client import get_sim_state
from app.services.simulation_service import (
    initialize_simulation, 
    simulation_loop, 
    stop_simulation, 
    delete_simulation_state,
    force_iha_rtb,
    drop_iha_from_simulation
)

router = APIRouter(prefix="/scenarios", tags=["Scenarios"])


# 0. Tüm Senaryoları Listeleme
@router.get("/")

# Veritabanı ile güvenli bir Session açar. İşlem bittiğinde bağlantıyı otomatik kapatarak PostgreSQL sunucusunun şişmesini veya yorulmasını engeller.
# İstek atan kişinin geçerli bir JWT token'ı olup olmadığını kontrol eder. Yoksa içine girmeden anında (401) yetki hatası fırlatır.
def get_all_scenarios(db: Session = Depends(get_session), current_user: dict = Depends(get_current_user)):

    # Local Import
    # Python bu kütüphaneyi sunucu başlarken değil, sadece bu fonksiyon tetiklendiği saniye çağırır ve kilitlenmeyi engeller.
    from sqlmodel import select

    scenarios = db.exec(select(Scenario)).all()    # Aslında SELECT * FROM scenario demek. .all() -> hepsini seç demek
    return scenarios


# 1. Yeni Senaryo Oluşturma
@router.post("/")
def create_scenario(scenario: ScenarioCreate, session: Session = Depends(get_session)):

    # Gelen verileri yazıyoruz
    db_scenario = Scenario(
        name=scenario.name,
        iha_count=scenario.iha_count,
        target_count=scenario.target_count,
        map_width=scenario.map_width,
        map_height=scenario.map_height,
        creator_username=scenario.creator_username
    )
    
    session.add(db_scenario)
    session.commit()
    session.refresh(db_scenario)
    
    return {"scenario": db_scenario, "message": "Senaryo başarıyla oluşturuldu"}


# 2. Kayıtlı Senaryoyu RAM'e Kaydetme ve Motoru Ateşleme
@router.post("/{scenario_id}/start")
async def start_scenario(scenario_id: int, db: Session = Depends(get_session), current_user: dict = Depends(get_current_user)):
    
    scenario = db.get(Scenario, scenario_id) # Veritabanınında kullanıcının verdiği id'deki Scenario'nun bilgilerini "scenario"ya atar.
    if not scenario:
        raise HTTPException(status_code=404, detail="Senaryo bulunamadı")   # Öyle bir id'de senaryo yoksa hata verir.

    # Kullanıcının girdiği bilgileri simulation_service kısmında yazdığımız initialize_simulation fonksiyonuna gönderip bir paket oluşturur.
    initial_state = await initialize_simulation(
        scenario_id=scenario.id,
        iha_count=scenario.iha_count,
        target_count=scenario.target_count,
        map_w=scenario.map_width,
        map_h=scenario.map_height
    )

    # Oluşturulan paketi hareket ettirecek asenkron motoru arka planda başlatır.
    asyncio.create_task(simulation_loop(scenario_id))

    return {"message": f"Senaryo {scenario_id} başlatıldı.", "state": initial_state}


# 3. Senaryo Durdurma
@router.post("/{scenario_id}/stop")
async def stop_scenario(scenario_id: int, session: Session = Depends(get_session)):
    report_data = await stop_simulation(scenario_id)
    if not report_data:
        raise HTTPException(status_code=404, detail="Aktif simülasyon bulunamadı.")
    
    # YENİ: Raporu veritabanına kaydet
    db_report = MissionReport(**report_data)
    session.add(db_report)
    session.commit()
    session.refresh(db_report)
    
    return {"message": "Simülasyon durduruldu", "report": db_report}


# 4. Kısmi Senaryo Güncelleme
@router.patch("/{scenario_id}")
def update_scenario(scenario_id: int, scenario_in: ScenarioUpdate, db: Session = Depends(get_session), current_user: dict = Depends(get_current_user)): # Depends -> Geçerli bir JWT Token var mı diye kontrol eder.
    
    scenario = db.get(Scenario, scenario_id)
    if not scenario:
        raise HTTPException(status_code=404, detail="Güncellenecek senaryo bulunamadı.")

    # Pydantic'in sihri: Sadece kullanıcının değiştirdiği verileri al, boşları yoksay
    update_data = scenario_in.model_dump(exclude_unset=True) # .model_dump -> Pydantic kütüphanesinde bir veri modelini Python sözlüğüne dönüştürür. exclude_unset=True -> Kullanıcının doldurmadığı hiçbir değeri bu sözlüğe dahil etme
    
    # Gelen verileri tek tek yazar. Mesela {"iha_count": 50, "name": "Gece Uçuşu"} bu gelsin.
    for key, value in update_data.items(): # İlk turda key=iha_count ve value=50 olur -> 2.Turda key=name ve value=Gece Uçuşu olur ...
        setattr(scenario, key, value)   # İlk turda "iha_count": 50 işlemini yapar, 2. turda "name": "Gece Uçuşu" işlemini yapar. Diğer satırlara dokunmaz.
    
    db.add(scenario)
    db.commit()
    db.refresh(scenario)

    return {"message": f"Senaryo {scenario_id} başarıyla güncellendi.", "scenario": scenario}


# 5. Senaryo Silme
@router.delete("/{scenario_id}")
async def delete_scenario(scenario_id: int, session: Session = Depends(get_session)):
    # 1. Önce silinecek senaryoyu bul
    scenario = session.get(Scenario, scenario_id)
    if not scenario:
        raise HTTPException(status_code=404, detail="Senaryo bulunamadı")
    
    # <--- YENİ EKLENDİ (REDIS): Redis'ten de silmesi için delete_simulation_state eklendi
    await delete_simulation_state(scenario_id)

    # 2. POSTGRESQL GÜVENLİĞİ AŞIMI: 
    # Senaryoya ait eski görev raporları varsa onları temizle ki hata vermesin
    session.execute(text("DELETE FROM missionreport WHERE scenario_id = :sid"), {"sid": scenario_id})
    
    # 3. Sonra ana senaryoyu sistemden sil
    session.delete(scenario)
    session.commit()
    
    return {"message": f"Senaryo {scenario_id} ve ona bağlı raporlar tamamen silindi."}



# --------------------- ACİL DURUM VE TELEMETRİ UÇ NOKTALARI ---------------------

# 6. Canlı Telemetriyi Oku - Debugging
@router.get("/{scenario_id}/state")
async def get_live_state(scenario_id: int, current_user: dict = Depends(get_current_user)):
    state = await get_sim_state(scenario_id)
    if not state:
        raise HTTPException(status_code=404, detail="Simülasyon aktif değil veya Redis'te bulunamadı.")
    return state


# 7. Canlı Uçuşta Görev İptali (Manuel RTB)
@router.patch("/{scenario_id}/ihalar/{iha_id}/rtb")
async def abort_mission(scenario_id: int, iha_id: int, current_user: dict = Depends(get_current_user)):
    success = await force_iha_rtb(scenario_id, iha_id)
    if not success:
        raise HTTPException(status_code=404, detail="Simülasyon veya belirtilen İHA bulunamadı.")
    return {"message": f"İHA {iha_id} için görev iptal edildi, üsse dönüyor."}


# 8. Canlı Uçuşta İHA Düşürme (Kaza/Vurulma)
@router.delete("/{scenario_id}/ihalar/{iha_id}/crash")
async def crash_iha(scenario_id: int, iha_id: int, current_user: dict = Depends(get_current_user)):
    success = await drop_iha_from_simulation(scenario_id, iha_id)
    if not success:
        raise HTTPException(status_code=404, detail="Simülasyon veya belirtilen İHA bulunamadı.")
    return {"message": f"İHA {iha_id} vuruldu/düştü ve radardan silindi."}


# 9. Görev Raporlarını Getir
@router.get("/{scenario_id}/report")
def get_scenario_report(scenario_id: int, db: Session = Depends(get_session), current_user: dict = Depends(get_current_user)):
    from sqlmodel import select
    
    # order_by(desc()) ile en son oynatılan operasyon en üstte çıkar
    statement = select(MissionReport).where(MissionReport.scenario_id == scenario_id).order_by(MissionReport.id.desc())
    reports = db.exec(statement).all()
    
    if not reports:
        raise HTTPException(status_code=404, detail="Bu senaryoya ait bir görev raporu bulunamadı.")
        
    return reports


# 10. Görev Raporu Silme
@router.delete("/reports/{report_id}")
def delete_report(report_id: int, db: Session = Depends(get_session), current_user: dict = Depends(get_current_user)):
    # Raporu ID'sine göre bul
    report = db.get(MissionReport, report_id)
    if not report:
        raise HTTPException(status_code=404, detail="Silinecek rapor bulunamadı.")
    
    db.delete(report)
    db.commit()
    
    return {"message": f"Kayıt #{report_id} başarıyla silindi."}
