from typing import Optional
from sqlmodel import Field, SQLModel
from datetime import datetime

class MissionReport(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    scenario_id: int = Field(foreign_key="scenario.id", index=True)
    
    destroyed_targets: int = Field(default=0)
    remaining_targets: int = Field(default=0)
    crashed_uavs: int = Field(default=0)
    rtb_uavs: int = Field(default=0)
    total_ammo_used: int = Field(default=0)
    total_distance: float = Field(default=0.0)
    
    mission_duration_seconds: float = Field(default=0.0)
    success: bool = Field(default=False)
    
    created_at: datetime = Field(default_factory=datetime.utcnow)