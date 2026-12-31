"""Tests for the fraud detection service."""

import pytest

from app.services.fraud_detection import FraudDetector


def _normal_order(**overrides) -> dict:
    features = {
        "order_total": 85.0,
        "quantity": 1,
        "new_customer": False,
        "device_seen_before": True,
        "billing_shipping_mismatch": False,
        "checkout_velocity_minutes": 45.0,
        "pep_store_selected": True,
    }
    features.update(overrides)
    return features


@pytest.fixture
def detector() -> FraudDetector:
    # The IsolationForest scorer needs scikit-learn (optional ``extras``
    # extra). Without it the detector degrades to 0.0 by design, so the
    # trained-model assertions cannot run — but the degradation itself is
    # still covered by ``test_ungraceful_when_untrained``.
    pytest.importorskip("sklearn", reason="extras not installed")
    d = FraudDetector()
    normal = [
        _normal_order(order_total=40.0, quantity=1),
        _normal_order(order_total=120.0, quantity=2),
        _normal_order(order_total=65.0, quantity=1),
        _normal_order(order_total=200.0, quantity=3),
        _normal_order(order_total=55.0, quantity=1),
        _normal_order(order_total=90.0, quantity=2),
        _normal_order(order_total=150.0, quantity=1),
        _normal_order(order_total=70.0, quantity=1),
    ]
    d.train(normal)
    return d


def test_normal_order_scores_low(detector: FraudDetector) -> None:
    normal = _normal_order()
    score = detector.score(normal)
    assert 0.0 <= score <= 1.0
    assert score < 0.5
    assert detector.is_fraudulent(normal) is False


def test_suspicious_order_scores_higher(detector: FraudDetector) -> None:
    normal = _normal_order()
    suspicious = _normal_order(
        order_total=1600.0,
        quantity=6,
        new_customer=True,
        device_seen_before=False,
        billing_shipping_mismatch=True,
        checkout_velocity_minutes=2.0,
    )

    normal_score = detector.score(normal)
    suspicious_score = detector.score(suspicious)

    assert suspicious_score > normal_score
    assert detector.is_fraudulent(suspicious) is True


def test_ungraceful_when_untrained() -> None:
    detector = FraudDetector()
    assert detector.score(_normal_order()) == 0.0
    assert detector.is_fraudulent(_normal_order()) is False
