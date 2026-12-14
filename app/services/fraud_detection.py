"""Fraud detection for boutique orders.

Scores order features for fraud suspicion on a 0..1 scale (higher = more
suspicious) using scikit-learn IsolationForest trained on historical normal
orders. When scikit-learn is unavailable the detector degrades gracefully:
:meth:`score` returns ``0.0`` and :meth:`is_fraudulent`` returns ``False``.

Features considered
-------------------
``order_total``, ``quantity``, ``new_customer``, ``device_seen_before``,
``billing_shipping_mismatch``, ``checkout_velocity_minutes``,
``pep_store_selected``.
"""

from __future__ import annotations

import math
from typing import Any

try:
    from sklearn.ensemble import IsolationForest

    _SKLEARN_AVAILABLE = True
except Exception:  # pragma: no cover - sklearn is a hard dependency here, guarded for safety
    _SKLEARN_AVAILABLE = False
    IsolationForest = None  # type: ignore[assignment]


class FraudDetector:
    """IsolationForest-based fraud scorer.

    ``train`` fits the model on a list of normal (non-fraudulent) order feature
    dicts. ``score`` maps the model's anomaly signal to a 0..1 suspicion score
    where higher means more suspicious. ``is_fraudulent`` thresholds the score.
    """

    FEATURE_NAMES: tuple[str, ...] = (
        "order_total",
        "quantity",
        "new_customer",
        "device_seen_before",
        "billing_shipping_mismatch",
        "checkout_velocity_minutes",
        "pep_store_selected",
    )

    def __init__(self) -> None:
        self._model: Any = None
        self._fitted = False
        self._raw_min: float | None = None
        self._raw_max: float | None = None

    # ------------------------------------------------------------------ #
    # Helpers
    # ------------------------------------------------------------------ #
    @staticmethod
    def _feature_vector(features: dict[str, Any]) -> list[float]:
        return [
            float(features.get("order_total", 0.0) or 0.0),
            float(features.get("quantity", 0) or 0),
            float(bool(features.get("new_customer", False))),
            float(bool(features.get("device_seen_before", False))),
            float(bool(features.get("billing_shipping_mismatch", False))),
            float(features.get("checkout_velocity_minutes", 0.0) or 0.0),
            float(bool(features.get("pep_store_selected", False))),
        ]

    # ------------------------------------------------------------------ #
    # Public API
    # ------------------------------------------------------------------ #
    def train(self, reference_orders: list[dict[str, Any]]) -> None:
        """Fit IsolationForest on historical normal orders.

        No-op (leaves the detector unfitted) when scikit-learn is unavailable
        or no reference orders are supplied.
        """
        if not _SKLEARN_AVAILABLE or IsolationForest is None:
            self._model = None
            self._fitted = False
            return
        if not reference_orders:
            self._model = None
            self._fitted = False
            return

        X = [self._feature_vector(order) for order in reference_orders]
        self._model = IsolationForest(
            n_estimators=100,
            contamination=0.1,
            random_state=42,
        )
        self._model.fit(X)
        # Record the decision-function range seen on normal training orders so
        # new orders can be scored relative to the "normal" band.
        train_raw = [float(v) for v in self._model.decision_function(X)]
        self._raw_min = min(train_raw)
        self._raw_max = max(train_raw)
        self._fitted = True

    def score(self, features: dict[str, Any]) -> float:
        """Return a 0..1 suspicion score (higher = more suspicious).

        Returns ``0.0`` when the model is unavailable or unfitted.
        """
        if not _SKLEARN_AVAILABLE or self._model is None or not self._fitted:
            return 0.0

        X = [self._feature_vector(features)]
        raw = float(self._model.decision_function(X)[0])
        # IsolationForest decision_function: higher = more normal, lower = anomaly.
        # Map to a 0..1 suspicion score relative to the normal training band so
        # the threshold is stable regardless of the raw signal magnitude.
        if self._raw_min is not None and self._raw_max is not None and self._raw_max > self._raw_min:
            span = self._raw_max - self._raw_min
            suspicious = (self._raw_max - raw) / span
        else:
            # Degenerate training band: fall back to a steep logistic.
            suspicious = 1.0 / (1.0 + math.exp(raw * 8.0))
        return round(min(max(suspicious, 0.0), 1.0), 4)

    def is_fraudulent(self, features: dict[str, Any], threshold: float = 0.7) -> bool:
        """Return ``True`` when ``score(features) >= threshold``."""
        return self.score(features) >= float(threshold)
