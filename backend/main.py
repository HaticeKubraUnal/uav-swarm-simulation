from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware # YENİ EKLENDİ: CORS İzni
from app.db.database import create_db_and_tables
from app.models.user import User
from app.models.scenario import Scenario
from app.routers.scenario_router import router as scenario_router  # Yazdığımız senaryo router'ını içeri aktarıyoruz
from app.routers.user_router import router as user_router  # Yazdığımız user router'ını içeri aktarıyoruz
from app.routers import ws_router

# FastAPI Uygulamasını Başlatma
app = FastAPI(title="İHA Sürü Simülasyonu API")

# --- CORS GÜVENLİK DUVARI İZİNLERİ ---
# Tarayıcılar güvenlik gereği, farklı portların birbiriyle konuşmasını engeller, biz bunlara izin veriyoruz.
# (Radar 5500, backend 8000 portunda).
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Frontend'in (5500 portu) bağlanmasına izin verir
    allow_credentials=True,
    allow_methods=["*"],  # POST, GET, DELETE gibi tüm işlemlere izin verir
    allow_headers=["*"],  # Token gönderimi (Authorization) için izin verir
)

@app.on_event("startup")    # Sunucuya şunu der: "Sen çalışmaya başlar başlamaz (startup), kullanıcılardan istek almadan önce,
def on_startup():           # git şu create_db_and_tables() fonksiyonunu bir kere çalıştır ki tablolarımız hazır olsun."
    create_db_and_tables()

# Router'ı ana uygulamaya dahil ediyoruz (Bağlantı noktası)
app.include_router(scenario_router)
app.include_router(user_router)
app.include_router(ws_router.router)

@app.get("/")
def read_root():
    return {"mesaj": "İHA Simülasyonu Kurumsal Mimaride Çalışıyor!"}