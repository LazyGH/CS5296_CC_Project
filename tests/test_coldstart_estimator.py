from __future__ import annotations

from src.simulator.coldstart import LaplaceColdStartEstimator, gap_to_bin_index


def test_gap_to_bin_index() -> None:
    bins = [30, 120, 600]
    assert gap_to_bin_index(15_000, bins) == 0
    assert gap_to_bin_index(30_000, bins) == 1
    assert gap_to_bin_index(180_000, bins) == 2
    assert gap_to_bin_index(900_000, bins) == 3
    assert gap_to_bin_index(None, bins) == 3


def test_laplace_smoothed_probability() -> None:
    estimator = LaplaceColdStartEstimator([30, 120, 600], support_warning_threshold=2)
    probability, bin_index, low_support = estimator.estimate(200_000)
    assert bin_index == 2
    assert probability == 0.5
    assert low_support

    estimator.update(200_000, True)
    estimator.update(200_000, False)
    probability, _, low_support = estimator.estimate(200_000)
    assert probability == 0.5
    assert not low_support
    assert estimator.get_total_count(2) == 2
    assert estimator.get_cold_count(2) == 1
    assert estimator.get_support(2) == 2
