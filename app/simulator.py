import random
from datetime import datetime, timedelta, timezone
import argparse
import time
import httpx


def generate_baseline_readings(n: int = 1000, reactor_id: str = "REACTOR-A") -> list[dict]:
    """
    Generate n synthetic 'normal operation' readings with realistic noise.
    These represent what the reactor looks like when nothing is wrong —
    this is what the FAISS index gets trained on.
    """
    readings = []
    base_time = datetime.now(timezone.utc)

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

def generate_normal_reading(reactor_id: str) -> dict:
    """One realistic 'normal operation' reading, same distribution as baseline."""
    return {
        "reactor_id": reactor_id,
        "temperature_c": random.gauss(310.0, 3.0),
        "pressure_kpa": random.gauss(1525.0, 15.0),
        "coolant_flow_lmin": random.gauss(45.0, 1.5),
        "neutron_flux_nv": random.gauss(8.0, 0.4),
    }


def generate_anomaly_reading(reactor_id: str, kind: str = "overheat") -> dict:
    """A deliberately abnormal reading, shaped by anomaly type."""
    reading = generate_normal_reading(reactor_id)

    if kind == "overheat":
        reading["temperature_c"] += random.uniform(120, 200)
        reading["coolant_flow_lmin"] -= random.uniform(20, 35)
    elif kind == "loss_of_flow":
        reading["coolant_flow_lmin"] -= random.uniform(35, 44)
    elif kind == "power_transient":
        reading["neutron_flux_nv"] += random.uniform(5, 12)
        reading["pressure_kpa"] += random.uniform(100, 300)

    return reading


def run_simulator(
    url: str,
    reactor_id: str,
    interval: float,
    force_inject: bool,
    random_anomaly_chance: float,
):
    print(f"Streaming synthetic telemetry for {reactor_id} to {url} every {interval}s")
    print("Ctrl+C to stop.\n")

    cycle = 0
    with httpx.Client() as client:
        while True:
            cycle += 1
            inject = force_inject and cycle == 3  # force one clean anomaly early, after normal baseline shows
            random_inject = (not force_inject) and (random.random() < random_anomaly_chance)

            if inject or random_inject:
                kind = random.choice(["overheat", "loss_of_flow", "power_transient"])
                reading = generate_anomaly_reading(reactor_id, kind=kind)
                label = f"ANOMALY ({kind})"
            else:
                reading = generate_normal_reading(reactor_id)
                label = "normal"

            try:
                resp = client.post(url, json=reading, timeout=5.0)
                resp.raise_for_status()
                result = resp.json()
                flag = "🔴" if result.get("is_anomaly") else "🟢"
                print(f"[{cycle}] {flag} {label} — temp={reading['temperature_c']:.1f}°C "
                      f"distance={result.get('distance')}")
            except httpx.HTTPError as e:
                print(f"[{cycle}] request failed: {e}")

            time.sleep(interval)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="ReactGuard telemetry simulator")
    parser.add_argument("--url", default="http://localhost:8000/api/v1/telemetry")
    parser.add_argument("--reactor-id", default="REACTOR-A")
    parser.add_argument("--interval", type=float, default=1.0, help="seconds between readings")
    parser.add_argument("--inject-overheat", action="store_true",
                         help="force a single overheat anomaly a few cycles in")
    parser.add_argument("--anomaly-chance", type=float, default=0.02,
                         help="probability per cycle of a random anomaly (ignored if --inject-overheat set)")
    args = parser.parse_args()

    run_simulator(
        url=args.url,
        reactor_id=args.reactor_id,
        interval=args.interval,
        force_inject=args.inject_overheat,
        random_anomaly_chance=args.anomaly_chance,
    )