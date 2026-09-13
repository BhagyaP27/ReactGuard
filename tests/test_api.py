import pytest
import pytest_asyncio
from httpx import AsyncClient, ASGITransport

from app.main import app
from app.database import init_db
from app.anomaly import detector
from app.simulator import generate_baseline_readings


@pytest_asyncio.fixture
async def client():
    await init_db()
    if not detector.is_fitted:
        baseline = generate_baseline_readings(n=500, reactor_id="TEST-REACTOR")
        detector.fit_baseline(baseline)

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        yield ac


@pytest.mark.asyncio
async def test_ingest_normal_reading(client):
    payload = {
        "reactor_id": "TEST-REACTOR",
        "temperature_c": 310.0,
        "pressure_kpa": 1525.0,
        "coolant_flow_lmin": 45.0,
        "neutron_flux_nv": 8.0,
    }
    resp = await client.post("/api/v1/telemetry", json=payload)
    assert resp.status_code == 200
    data = resp.json()
    assert data["status"] == "stored"
    assert data["is_anomaly"] is False


@pytest.mark.asyncio
async def test_ingest_anomalous_reading(client):
    payload = {
        "reactor_id": "TEST-REACTOR",
        "temperature_c": 500.0,
        "pressure_kpa": 1525.0,
        "coolant_flow_lmin": 5.0,
        "neutron_flux_nv": 8.0,
    }
    resp = await client.post("/api/v1/telemetry", json=payload)
    assert resp.status_code == 200
    assert resp.json()["is_anomaly"] is True


@pytest.mark.asyncio
async def test_ingest_rejects_invalid_payload(client):
    resp = await client.post("/api/v1/telemetry", json={"reactor_id": "TEST-REACTOR"})
    assert resp.status_code == 422  # missing required fields


@pytest.mark.asyncio
async def test_health_status_reflects_ingested_readings(client):
    for _ in range(3):
        await client.post("/api/v1/telemetry", json={
            "reactor_id": "STATUS-TEST",
            "temperature_c": 310.0,
            "pressure_kpa": 1525.0,
            "coolant_flow_lmin": 45.0,
            "neutron_flux_nv": 8.0,
        })

    resp = await client.get("/api/v1/health/status", params={"reactor_id": "STATUS-TEST"})
    assert resp.status_code == 200
    data = resp.json()
    assert data["total_readings"] >= 3