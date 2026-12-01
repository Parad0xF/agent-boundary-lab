# Contributing

Keep scenarios synthetic, local, and reproducible. Do not include customer data, private findings, credentials, or third-party attack endpoints.

For a new case, explain the attacker-controlled input, trust boundary, intended outcome, benign counterpart, and deterministic scoring rule. Add a reachable fixture and a meaningful regression test. Keep fixture outcomes distinct from live-model evidence.

```bash
python3 -m unittest discover -s tests -v
python3 -m boundarylab --out results/local-fixture.json
```

Changes to `boundarylab/*.py` or the corpus invalidate existing source hashes. Do not overwrite old model reports with new hashes. Rerun the affected experiments or archive the previous reports with their source revision and update the evidence verifier accordingly. Never drop failures to improve a reported rate.

For pull requests, state the concrete behavior change, why the grader detects it, test results, and remaining limitations. CI uses no model server or secrets. Local result files named `results/local*` are ignored by Git.

Use issues for reproducibility and design discussions. For security concerns, follow [SECURITY.md](SECURITY.md).
