import pytest
from app.anomaly import AnomalyDetector
from app.simulator import generate_baseline_readings


@pytest.fixture
def fitted_detector():
    detector = AnomalyDetector(distance_threshold=3.0)
    baseline = generate_baseline_readings(n=500, reactor_id="TEST-REACTOR")
    detector.fit_baseline(baseline)
    return detector


def test_detector_raises_before_fitting():
    detector = AnomalyDetector()
    with pytest.raises(RuntimeError):
        detector.check(310.0, 1525.0, 45.0, 8.0)


def test_normal_reading_not_flagged(fitted_detector):
    is_anomaly, distance = fitted_detector.check(310.0, 1525.0, 45.0, 8.0)
    assert is_anomaly is False
    assert distance < fitted_detector.distance_threshold


def test_overheat_reading_flagged(fitted_detector):
    is_anomaly, distance = fitted_detector.check(500.0, 1525.0, 5.0, 8.0)
    assert is_anomaly is True
    assert distance > fitted_detector.distance_threshold


def test_distance_increases_with_deviation(fitted_detector):
    """Sanity check: further from baseline mean should mean larger distance."""
    _, small_dev = fitted_detector.check(315.0, 1525.0, 45.0, 8.0)
    _, large_dev = fitted_detector.check(400.0, 1525.0, 45.0, 8.0)
    assert large_dev > small_dev