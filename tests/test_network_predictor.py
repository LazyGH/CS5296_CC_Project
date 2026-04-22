from __future__ import annotations

from pytest import approx

from src.policies.base import NetworkPredictor


def test_network_predictor_ema_update() -> None:
    predictor = NetworkPredictor(alpha=0.5, window=4)
    ema, jitter = predictor.update(20.0)
    assert ema == 20.0
    assert jitter == 0.0

    ema, jitter = predictor.update(40.0)
    assert ema == approx(30.0)
    assert jitter > 0.0
