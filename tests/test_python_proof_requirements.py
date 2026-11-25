import json

from bench.latvia.python_proof_requirements import ARCHIVE, RATIO, SIMILARITY, compare_labels

REPORT = ARCHIVE / "python-proof-requirements"


def test_rule_label_join_reproduces_from_saved_transcripts():
    data = compare_labels()
    assert data == json.loads((REPORT / "rule-labels.json").read_text())
    assert len(data["distinct_rule_labels"]) == 24
    assert data["proofs_citing_ar"] == 30
    assert data["all_labels_present"] == {"full": 30, "no_similarity": 6, "circles": 6}


def test_archived_single_fact_trials_share_controls_and_coordinates():
    def measurement(stem):
        return json.loads((REPORT / f"{stem}.json").read_text())["solver_measurement"]

    control = measurement("trace-labels-control")
    ratio = measurement("trace-labels-ratio")
    similarity = measurement("trace-labels-similarity")
    for row in (ratio, similarity):
        assert row["points"] == control["points"]
        assert row["enabled_rule_ids"] == control["enabled_rule_ids"]
        assert row["source_rule_config_sha256"] == control["source_rule_config_sha256"]
    assert not control["solved"] and not ratio["solved"]
    assert ratio["added_assumption"] == RATIO
    assert similarity["added_assumption"] == SIMILARITY
    assert similarity["solved"] and similarity["proof"]
