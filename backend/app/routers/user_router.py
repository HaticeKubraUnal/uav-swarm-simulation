from fastapi import APIRouter, HTTPException, Depends, status
from fastapi.security import OAuth2PasswordRequestForm
from sqlmodel import Session, select
from datetime import timedelta

from app.db.database import engine
from app.models.user import User
from app.schemas.user import UserCreate
from app.core.security import (
    get_password_hash,
    verify_password,
    create_access_token,
    ACCESS_TOKEN_EXPIRE_MINUTES,
    oauth2_scheme 
)

router = APIRouter(prefix="/users", tags=["User Authentication"])

# 1. KAYIT OLMA
@router.post("/register", status_code=status.HTTP_201_CREATED)
def register_user(new_user: UserCreate):
    with Session(engine) as session:

        # 1. GÜVENLİK DUVARI: Önce veritabanına şunu sorarız: "Bu kullanıcı adıyla başka biri var mı?"
        existing_user = session.exec(select(User).where(User.username == new_user.username)).first()
        if existing_user:
            raise HTTPException(status_code=400, detail="Username already registered")
            
        # 2. GÜVENLİK DUVARI: Şifre en az 6 karakter mi? Kontrol eder. 
        if len(new_user.password) < 6:
            raise HTTPException(status_code=400, detail="Password must be at least 6 characters long")
        
        # Gelen basit şifreyi hashler
        hashed_password = get_password_hash(new_user.password)
        
        # SQLModel tablosuna yeni kullanıcının hashlenmiş şifresini yazarız
        db_user = User(username=new_user.username, hashed_password=hashed_password)
        
        # Veritabanına kaydederiz
        session.add(db_user)
        session.commit()
        
        return {"message": "User successfully created. You can now login!"}


# 2. GİRİŞ YAPMA
@router.post("/login")
def login(form_data: OAuth2PasswordRequestForm = Depends()):   # İçeri girmek isteyen kişiyi kapıda durdur (Depends()). 
    # Eline küresel standartlara uygun resmi giriş formunu tutuştur (OAuth2PasswordRequestForm). 
    # Kişi bu formdaki kullanıcı adı ve şifresini doldurduğunda formu elinden al ve içerdeki kodlara form_data adıyla teslim et.
    
    with Session(engine) as session:

        # Veritabanından kullanıcıyı bulur
        user = session.exec(select(User).where(User.username == form_data.username)).first()
        
        # Kullanıcı yoksa veya girdiği şifre veritabanındaki karmaşık şifreyle eşleşmiyorsa
        if not user or not verify_password(form_data.password, user.hashed_password):
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Incorrect username or password",
                headers={"WWW-Authenticate": "Bearer"},
            )
        
        # Şifre doğruysa belirlenen süreyi makineye gönder ve tokenimizi oluştur.
        token_expires = timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
        access_token = create_access_token(
            data={"sub": user.username}, 
            expires_delta=token_expires
        )
        
        return {"access_token": access_token, "token_type": "bearer"}


# 3. KİLİTLİ KAPI TESTİ (Sadece Token'ı olanlar girebilir)
@router.get("/me")
def get_my_profile(token: str = Depends(oauth2_scheme)):    # Depends(oauth2_scheme) -> "Kapıda dur, token yoksa içeri alma
    return {
        "message": "Congratulations! You have successfully entered the secret room.", 
        "your_token": token
    }

# Frontend tarafı (app.js), bazen kullanıcının oturumunun zaman aşımına uğrayıp uğramadığını anlamak için 
# arka planda buraya sessiz bir istek (ping) atar.
# 401 hatası dönerse, kullanıcının hesabından otomatik olarak çıkış yapar.