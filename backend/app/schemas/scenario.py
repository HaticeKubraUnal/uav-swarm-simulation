from typing import Optional
from pydantic import BaseModel

# Yeni Kayıt Şeması
class ScenarioCreate(BaseModel):
    name: str
    iha_count: int
    target_count: int
    map_width: float
    map_height: float
    creator_username: str = "System"

# Güncelleme Şeması (PATCH)
class ScenarioUpdate(BaseModel):
    name: Optional[str] = None
    iha_count: Optional[int] = None
    target_count: Optional[int] = None
    map_width: Optional[float] = None
    map_height: Optional[float] = None
    last_updated_by: str | None = None