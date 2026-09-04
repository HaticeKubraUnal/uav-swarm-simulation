from sqlmodel import SQLModel, Field
from datetime import datetime

class Scenario(SQLModel, table=True):
    id: int | None = Field(default=None, primary_key=True)
    name: str = Field(index=True)
    iha_count: int
    target_count: int
    map_width: int = Field(default=1600)
    map_height: int = Field(default=900)
    creator_username: str = Field(default="Sistem")
    last_updated_by: str | None = Field(default=None)

class SimulationLog(SQLModel, table=True):
    id: int | None = Field(default=None, primary_key=True)
    scenario_name: str
    completion_time_seconds: float
    success: bool

class MissionReport(SQLModel, table=True):
    id: int | None = Field(default=None, primary_key=True)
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