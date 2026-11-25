import json

import pytest

from bench import compare_light


def test_light_matrix_checks_every_eligible_problem_and_policy(tmp_path, monkeypatch):
    dataset = {str(i): "setup ? goal" for i in range(60)}
    failed = set(list(dataset)[:26])
    sample = compare_light.select(dataset, failed)
    assert sum(label == "archived_proved" for label in sample.values()) == 2
    assert sum(label == "archived_unproved" for label in sample.values()) == 2
    failed_file = tmp_path / "failed.txt"
    failed_file.write_text("\n".join(failed))
    monkeypatch.setattr(compare_light, "FAILURES", failed_file)
    monkeypatch.setattr(compare_light, "read_problems", lambda path: dataset)
    monkeypatch.setattr(compare_light, "inputs", lambda domain: ({}, {}))
    rows = []
    for name in sample:
        for policy in ("ddar", *compare_light.POLICIES):
            rows.append(dict(name=name, policy=policy, solved=False, proof=None, aux=[], depth=1,
                             failure_reason="time limit (60s)", wall_time=61))
    for domain in compare_light.DOMAINS:
        (tmp_path / f"{domain}.json").write_text(json.dumps(
            dict(domain=domain, sample=sample, sample_salt=compare_light.SALT, file_sha256={}, measurements=rows)))
    assert "60 measurements include 0 proofs" in compare_light.summarize(tmp_path)
    path = tmp_path / "circles.json"
    report = json.loads(path.read_text())
    report["measurements"].pop()
    path.write_text(json.dumps(report))
    with pytest.raises(ValueError, match="baseline failures"):
        compare_light.summarize(tmp_path)
