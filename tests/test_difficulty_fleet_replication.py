import numpy as np
import pytest
from scipy.special import expit

from bench.difficulty_fleet_persistence import missed_after
from bench.difficulty_fleet_replication import paired_intervals, planned_pairs
from bench.difficulty_fleet_transfer import calibrate, metrics


def test_crossed_intervals_keep_the_seed_and_figure_effects_paired():
    # Each seed has zero mean within each figure after averaging the two seeds.
    differences = np.array([[1, 1, -1], [-1, -1, 1]])
    intervals = paired_intervals(differences, np.array([0, 0, 1]), draws=512)
    assert intervals["fixed_seed_figure_bootstrap_95"] == [0, 0]
    assert intervals["fixed_figure_seed_bootstrap_95"] == [-0.333333, 0.333333]
    assert intervals["crossed_seed_figure_bootstrap_95"] == [-1, 1]


def test_distinct_seed_sampling_matches_the_finite_population():
    np.testing.assert_allclose(missed_after(np.array([0, 1, 2, 3, 4]), 4, 2), [1, .5, 1/6, 0, 0])


def test_plan_rejects_duplicate_job_ids():
    job = {"id": "one", "kind": "train", "run": "one", "seed": 1}
    with pytest.raises(ValueError, match="Duplicate job"):
        planned_pairs([job, job])


def test_worker_ability_is_calibrated_with_the_given_reference_offsets():
    offsets = np.array([-2.0, -0.5, 0.5, 1.0])
    observed = np.array([[0, 0, 0, 1], [1, 1, 0, 1]])
    intercepts = calibrate(offsets, observed)
    np.testing.assert_allclose(expit(intercepts[:, None] + offsets).mean(axis=1), [.3, .7], atol=1e-7)


def test_auc_compares_only_scores_within_the_same_calibration_fold():
    observed = np.array([[1, 0, 1, 0]])
    result = metrics(observed, np.array([[.2, .1, .9, .8]]), np.array([0, 0, 1, 1]))
    assert result["mean_within_checkpoint_auc"] == 1
