import os
from datetime import datetime, timedelta
from passlib.context import CryptContext
from jose import jwt, JWTError
from dotenv import load_dotenv
from fastapi.security import OAuth2PasswordBearer
from fastapi import Depends, HTTPException, status

# .env dosyasını okur ve içindeki değişkenleri Python'un hafızasına yükler.
load_dotenv() 

# GÜVENLİK AYARLARI
SECRET_KEY = os.getenv("SECRET_KEY")     # Şifreyi .env dosyasından çekiyoruz!
ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = 30 

# Bcrypt Algoritması
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="users/login")

# ŞİFRELEME FONKSİYONLARI
# 1. Dışarıdan gelen düz şifreyi (örn: "12345") karmaşık bir metne çevirir
# Kayıt olma
def get_password_hash(password: str):
    return pwd_context.hash(password)

# 2. Kullanıcının girdiği şifre ile veritabanındaki karmaşık şifreyi karşılaştırır
# Giriş Yapma
def verify_password(plain_password: str, hashed_password: str):
    return pwd_context.verify(plain_password, hashed_password)


# JWT - JSON Web Token ÜRETİMİ
# Kullanıcı başarıyla giriş yaptığında ona verilecek süreli dijital kartı basar
def create_access_token(data: dict, expires_delta: timedelta | None = None):
    # data: Kartın üzerine yazılacak bilgi (Örneğin: {"sub": "ali123"})
    # expires_delta: Kartın ne kadar süre geçerli olacağı
    # None = None -> Eğer bana süre vermeyi unutursan sistem çökmesin, None gelsin

    to_encode = data.copy()     # asıl kullanıcı verisini bozmamak için verinin bir kopyasını oluşturur.
    
    # Kartın son kullanma tarihini hesaplar
    if expires_delta:
        expire = datetime.utcnow() + expires_delta
    else:
        expire = datetime.utcnow() + timedelta(minutes=15)   # Eğer ileride bir gün kod yazarken bu makineye süre göndermeyi unutursam, sistem açıkta kalmasın diye default 15 dakikalık ömür biçer.
        
    to_encode.update({"exp": expire})   # Hesaplanan saati alır ve kartın içine "exp" etiketiyle yazar.
    
    # SECRET_KEY'imizi kullanarak kartı şifreler
    # Hazırlanan bu kartı (to_encode), .env dosyasındaki SECRET_KEY ve kriptografi formülüyle presleyip mühürler.
    encoded_jwt = jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)
    return encoded_jwt


# API'ye gelen kişinin Tokenini alıp sahte mi, süresi dolmuş mu diye kontrol eder.
def get_current_user(token: str = Depends(oauth2_scheme)):

    credentials_exception = HTTPException(  # Geçersiz olanlar için bir hata paketi oluşturuyoruz
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Kimlik doğrulanamadı veya token süresi doldu",
        headers={"WWW-Authenticate": "Bearer"},
    )

    # Token sahtelik kontolü yapılır, bir hata varsa direkt except'e atlar.
    try:
        # Token(jwt) decode ile şifrelememize uygun olarak çözülür ve çıkan verileri poyload'a atar.
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM]) 
        
        # Token başarıyla açıldıktan sonra içindeki sub etiketine bakılır ve username'e kaydedilir.
        username: str = payload.get("sub")
        if username is None:    # Token orijinal olsa da isim kısmı boş bırakılmışsa
            raise credentials_exception # Hata verir.
            
    except JWTError:
        # Token bozuksa, sahteyse veya süresi geçmişse sistem anında buraya düşer
        raise credentials_exception
        
    return {"username": username}

    # İleride projeye "Sadece yetkili komutanlar (Admin) simülasyon başlatabilir" kuralını eklediğimizde, 
    # dönen bu isme bakıp veritabanından kişinin rütbesini kontrol edecek ve motoru ateşleyip ateşlememeye tam o anda karar vereceğiz 