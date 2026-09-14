from contextlib import asynccontextmanager
from fastapi import FastAPI, Depends
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func

from app.database import init_db, get_session
from app.models import TelemetryRecord, TelemetryIn
from app.anomaly import detector
from app.simulator import generate_baseline_readings

@asynccontextmanager
async def lifespan(app: FastAPI):
    # --- startup ---
    await init_db()
    baseline = generate_baseline_readings(n=1000)
    detector.fit_baseline(baseline)
    print(f"Anomaly detector fitted on {len(baseline)} baseline readings.")

    yield  # app runs while paused here

    # --- shutdown (this is where it'd go) ---

app = FastAPI(title="ReactGuard Telemetry Pipeline", lifespan=lifespan)

@app.post("/api/v1/telemetry")
async def ingest_telemetry(
    reading: TelemetryIn,
    session: AsyncSession = Depends(get_session),
):
    is_anomaly, distance = detector.check(
        reading.temperature_c,
        reading.pressure_kpa,
        reading.coolant_flow_lmin,
        reading.neutron_flux_nv,
    )

    record = TelemetryRecord(
        timestamp=reading.timestamp,
        reactor_id=reading.reactor_id,
        temperature_c=reading.temperature_c,
        pressure_kpa=reading.pressure_kpa,
        coolant_flow_lmin=reading.coolant_flow_lmin,
        neutron_flux_nv=reading.neutron_flux_nv,
        is_anomaly=int(is_anomaly),
    )
    session.add(record)
    await session.commit()
    await session.refresh(record)

    return {
        "status": "stored",
        "id": record.id,
        "is_anomaly": is_anomaly,
        "distance": round(distance, 4),
    }


@app.get("/api/v1/health/status")
async def health_status(
    reactor_id: str | None = None,
    session: AsyncSession = Depends(get_session),
):
    query = select(TelemetryRecord)
    if reactor_id:
        query = query.where(TelemetryRecord.reactor_id == reactor_id)

    total_result = await session.execute(
        select(func.count()).select_from(query.subquery())
    )
    total_readings = total_result.scalar()

    anomaly_query = query.where(TelemetryRecord.is_anomaly == 1)
    anomaly_result = await session.execute(
        select(func.count()).select_from(anomaly_query.subquery())
    )
    anomaly_count = anomaly_result.scalar()

    risk_score = round(anomaly_count / total_readings, 4) if total_readings else 0.0

    return {
        "reactor_id": reactor_id or "ALL",
        "total_readings": total_readings,
        "anomaly_count": anomaly_count,
        "risk_score": risk_score,
        "status": "CRITICAL" if risk_score > 0.1 else "NOMINAL",
    }