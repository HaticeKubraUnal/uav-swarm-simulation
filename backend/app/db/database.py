import os
from sqlmodel import SQLModel, create_engine, Session
from dotenv import load_dotenv

# .env dosyasindaki degiskenleri sisteme yükler
load_dotenv()

# .env dosyasindan DATABASE_URL'i ceker. Eger bulamazsa varsayilan adresi kullanir
DATABASE_URL = os.getenv(
    "DATABASE_URL", 
    "postgresql://postgres:staj123@localhost:5432/iha_db"
)

# PostgreSQL motorunu olusturur. echo=True terminalde SQL sorgularini gormemizi saglar
engine = create_engine(DATABASE_URL, echo=True)

# Tabloları Oluşturma Fonksiyonu
# Git models.py'deki şablonlara bakar, sonra Engine üzerinden veritabanına bağlanır ve o şablonlara uygun boş tabloları oluştur.
def create_db_and_tables():
    SQLModel.metadata.create_all(engine)

# FastAPI için otomatik veritabanı kapı yöneticisidir. Durmadan Session kısmını yazmamızı engeller.
def get_session():
    with Session(engine) as session:
        yield session
