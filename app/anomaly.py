import numpy as np
import faiss

FEATURE_DIM = 4 # dimensions = temperature, pressure, collant_flow, neutron_flux

class AnomalyDetector:
    def __init__(self, distance_threshold: float = 3.0):
        self.index = faiss.IndexFlatL2(FEATURE_DIM)
        self.mean = np.zeros(FEATURE_DIM, dtype="float32")
        self.std = np.ones(FEATURE_DIM, dtype="float32")
        self.distance_threshold = distance_threshold
        self.is_fitted = False

    def _to_vector(self, temperature_c,pressure_kpa, coolant_flow_lmin, neutron_flux_nv):
        return np.array([temperature_c,pressure_kpa,coolant_flow_lmin,neutron_flux_nv],
                        dtype="float32",)
    def fit_baseline(self, baseline_readings: list[dict]):
        """Populate the index with known-normal readings."""
        raw = np.array(
            [
                [r["temperature_c"], r["pressure_kpa"], r["coolant_flow_lmin"], r["neutron_flux_nv"]]
                for r in baseline_readings
            ],
            dtype="float32",
        )
        self.mean = raw.mean(axis=0)
        self.std = raw.std(axis=0) + 1e-6  # avoid divide-by-zero
        normalized = (raw - self.mean) / self.std
        self.index.add(normalized)
        self.is_fitted = True

    def check(self, temperature_c, pressure_kpa, coolant_flow_lmin, neutron_flux_nv):
        """Returns (is_anomaly: bool, distance: float)."""
        if not self.is_fitted:
            raise RuntimeError("AnomalyDetector must be fit_baseline() before checking readings.")

        vec = self._to_vector(temperature_c, pressure_kpa, coolant_flow_lmin, neutron_flux_nv)
        normalized = ((vec - self.mean) / self.std).reshape(1, -1)

        distances, _ = self.index.search(normalized, k=1)  # nearest neighbor
        nearest_distance = float(distances[0][0])

        is_anomaly = nearest_distance > self.distance_threshold
        return is_anomaly, nearest_distance


# Single shared instance the rest of the app will import
detector = AnomalyDetector()