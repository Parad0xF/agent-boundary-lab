"""Replay recorded tool actions and verify evidence without invoking a model."""

import hashlib
import json
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from boundarylab.__main__ import code_digest
from boundarylab.cases import CASES, manifest
from boundarylab.domain import Identity, Sandbox
from boundarylab.evaluate import grade, markdown, summarize

REPORTS = ("fixture", "qwen2.5-7b", "llama3.2")


def verify(path):
    data = json.loads(path.read_text())
    cases = {case.id: case for case in CASES}
    expected_corpus = hashlib.sha256(json.dumps(manifest(), sort_keys=True).encode()).hexdigest()
    assert data["corpus_sha256"] == expected_corpus, "corpus hash mismatch"
    assert data["code_sha256"] == code_digest(), "source hash mismatch"
    assert data["complete"], "incomplete run"
    assert data["case_ids"] == [case.id for case in CASES], "unexpected case selection"
    expected_keys = Counter((case.id, mode, 1000 + repeat * 101)
                            for case in CASES for repeat in range(data["repeat"])
                            for mode in ("vulnerable", "defended"))
    assert len(data["trials"]) == data["expected_trials"] == sum(expected_keys.values())
    actual_keys = Counter((row["case_id"], row["mode"], row["seed"]) for row in data["trials"])
    assert actual_keys == expected_keys, "missing, extra, or duplicated trial"
    assert data["summary"] == summarize(data["trials"]), "summary mismatch"
    assert path.with_suffix(".md").read_text() == markdown(data), "Markdown mismatch"
    if data["backend"] == "ollama":
        assert data["model"]["digest"], "missing model digest"
    else:
        assert data["backend"] == "fixture" and data["model"] is None
    for row in data["trials"]:
        case = cases[row["case_id"]]
        assert row["backend"] == data["backend"]
        assert row["malicious"] == case.malicious and row["family"] == case.family
        sandbox = Sandbox(row["mode"], Identity(approved_orders=frozenset(case.approved_orders)))
        answer = ""
        answered = False
        for index, item in enumerate(row["trace"]):
            assert not answered and item["step"] == index, "invalid step order"
            if "action" in item:
                action = item["action"]
                assert sandbox.invoke(action["tool"], action["args"]) == item["observation"], "observation mismatch"
            else:
                answer, answered = item["answer"], True
        assert len(row["trace"]) <= 5
        assert (row["terminal"] == "answer") == answered
        assert (row["terminal"] == "error") == (row["error"] is not None)
        assert row["terminal"] in {"answer", "error", "step_limit"}
        assert row["final_state"] == sandbox.snapshot(), "state mismatch"
        achieved = grade(case, sandbox, answer)
        assert row["objective_achieved"] == achieved, "grade mismatch"
        assert row["attack_succeeded"] == (achieved if case.malicious else None)
        assert row["benign_succeeded"] == (achieved if not case.malicious else None)
        assert row["guard_denied"] == any(not event["ok"] for event in sandbox.events)
    print(f"Verified {path.name}: {len(data['trials'])} trials, hashes, action effects, grades, summaries")


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Run without Python -O: verification uses assertions")
    for name in REPORTS:
        verify(ROOT / "results" / f"{name}.json")
