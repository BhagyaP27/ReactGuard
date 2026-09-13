from fastapi import FastAPI, Depends
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from app.database import init_db, get_session
from app.models import TelemetryRecord, TelemetryIn
from app.anomaly import detector
from app.simulator import generate_baseline_readings


app = FastAPI(title="ReactGuard Telemetry Pipeline")

@app.on_event("startup")
async def on_startup():
    await init_db()
    baseline = generate_baseline_readings(n=1000)
    detector.fit_baseline(baseline)
    print(f"Anomaly detector fitted on {len(baseline)} baseline readings")

@app.post("/api/v1/telemetry")
async def ingest_telemetry(
    reading: TelemetryIn,
    session: AsyncSession = Depends(get_session),
):
    record = TelemetryRecord(
        timestamp=reading.timestamp,
        reactor_id=reading.reactor_id,
        temperature_c=reading.temperature_c,
        pressure_kpa=reading.pressure_kpa,
        coolant_flow_lmin=reading.coolant_flow_lmin,
        neutron_flux_nv=reading.neutron_flux_nv,
    )
    session.add(record)
    await session.commit()
    await session.refresh(record)
    return {"status": "stored", "id": record.id}


@app.get("/api/v1/telemetry/{reactor_id}")
async def get_recent_readings(
    reactor_id: str,
    limit: int = 10,
    session: AsyncSession = Depends(get_session),
):
    result = await session.execute(
        select(TelemetryRecord)
        .where(TelemetryRecord.reactor_id == reactor_id)
        .order_by(TelemetryRecord.timestamp.desc())
        .limit(limit)
    )
    records = result.scalars().all()
    return records