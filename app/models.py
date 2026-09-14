from datetime import datetime, timezone
from pydantic import BaseModel, Field
from sqlalchemy import Column, Integer, String, Float, DateTime
from sqlalchemy.orm import declarative_base

Base = declarative_base()

class TelemetryRecord(Base):
    """SQLAlchemy ORM model — what gets persisted to SQLite."""
    __tablename__ = "telemetry"

    id = Column(Integer, primary_key=True, autoincrement=True)
    timestamp = Column(DateTime, index=True, nullable=False)
    reactor_id = Column(String, index=True, nullable=False)
    temperature_c = Column(Float, nullable=False)
    pressure_kpa = Column(Float, nullable=False)
    coolant_flow_lmin = Column(Float, nullable=False)
    neutron_flux_nv = Column(Float, nullable=False)
    is_anomaly = Column(Integer, default=0)  # set later by anomaly.py


class TelemetryIn(BaseModel):
    """Pydantic model — what the API accepts."""
    timestamp: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    reactor_id: str
    temperature_c: float
    pressure_kpa: float
    coolant_flow_lmin: float
    neutron_flux_nv: float