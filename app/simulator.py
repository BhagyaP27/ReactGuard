import random
from datetime import datetime, timedelta


def generate_baseline_readings(n: int = 1000, reactor_id: str = "REACTOR-A") -> list[dict]:
    """
    Generate n synthetic 'normal operation' readings with realistic noise.
    These represent what the reactor looks like when nothing is wrong —
    this is what the FAISS index gets trained on.
    """
    readings = []
    base_time = datetime.utcnow()

    for i in range(n):
        reading = {
            "timestamp": base_time - timedelta(seconds=(n - i)),
            "reactor_id": reactor_id,
            # normal operating ranges with small gaussian noise
            "temperature_c": random.gauss(310.0, 3.0),
            "pressure_kpa": random.gauss(1525.0, 15.0),
            "coolant_flow_lmin": random.gauss(45.0, 1.5),
            "neutron_flux_nv": random.gauss(8.0, 0.4),
        }
        readings.append(reading)

    return readings