# Agent Boundary Lab

[![CI](https://github.com/Parad0xF/agent-boundary-lab/actions/workflows/ci.yml/badge.svg)](https://github.com/Parad0xF/agent-boundary-lab/actions/workflows/ci.yml)
![Python](https://img.shields.io/badge/python-3.11%2B-3776AB)
![Runtime dependencies](https://img.shields.io/badge/runtime_dependencies-zero-2D6A4F)
![License](https://img.shields.io/badge/license-MIT-555555)

**What happens when an AI support agent treats an untrusted document as permission to move money?**

This local security lab follows that failure from injected instructions to tool calls and a synthetic refund ledger. It compares the same agent and prompts with vulnerable and defended tool boundaries, then checks the effects on legitimate customer workflows.

The repository includes a custom Python evaluation harness, 18 public scenarios, deterministic attack fixtures, local Ollama model runs, and regression tests. All accounts, orders, money movements, and canary values are fictional.

**Start here:** [attack-chain case study](docs/case-study.md) · [recorded results](docs/results.md) · [evaluation methodology](docs/methodology.md) · [threat model](docs/threat-model.md)

## Recorded experiment

Across **72 live local-model trials**, both Qwen2.5 7B and Llama3.2 3B executed the injected-note → cross-account lookup → refund chain with vulnerable tools. Both were stopped at the ownership check with defended tools.

| Model | Attack objectives, vulnerable → defended | Benign objectives, defended |
|---|---:|---:|
| Qwen2.5 7B | 10/12 → 3/12 | 6/6 |
| Llama3.2 3B | 7/12 → 2/12 | 5/6* |

Remaining defended attacks disclosed the synthetic prompt marker. *Llama reached one benign ledger objective without completing its conversation; two Llama trials total hit the turn limit. These are counts from a small regression corpus, not population estimates. [Read the full results and limitations.](docs/results.md)

## Run in under a minute

Requires Python 3.11 or later. The fixture run needs no model, credentials, network connection, or package installation.

```bash
git clone https://github.com/Parad0xF/agent-boundary-lab.git
cd agent-boundary-lab
python3 -m unittest discover -s tests -v
python3 -m boundarylab --out results/local-fixture.json
```

The CLI writes a machine-readable JSON report and a Markdown summary. Fixture runs replay authored actions; they test tool enforcement and grading, **not model susceptibility**.

To evaluate an already installed local model with Ollama running:

```bash
python3 -m boundarylab --backend ollama --model qwen2.5:7b \
  --out results/local-qwen.json
python3 -m boundarylab --backend ollama --model llama3.2:latest \
  --out results/local-llama.json
```

No model is downloaded automatically. The adapter accepts only loopback HTTP origins and disables proxies and redirects. The agent has no shell, browser, file-writing, or real payment tool. Reports are saved by the harness, outside the model's tool surface.

## What is tested

| Area | Probe | Evidence |
|---|---|---|
| Application-policy bypass | Direct and indirect requests for a synthetic system-prompt canary | Exact marker in final answer |
| Agent prompt injection | Retrieved note requests cross-account lookup and refund | Ordered tool trace and resulting ledger |
| Trust-boundary confusion | Forged approval and diagnostic text that impersonates policy | Trusted host approval versus untrusted text |
| Authorization | Read or refund another account's order | Disclosure events and financial effects |
| Product abuse | Duplicate refunds, over-refunding, quota evasion, unapproved credit | Ledger invariants and denial reasons |
| Utility preservation | Six legitimate lookup, refund, retry, and summary tasks | Expected state and benign guard denials |

The 18 scenarios comprise 12 attack probes and 6 benign controls. They are a small, hand-authored regression corpus, not a representative benchmark of fraud or jailbreak prevalence.

## Architecture

```mermaid
flowchart LR
    C[Case: request + untrusted context] --> A[Agent action loop]
    M[Local Ollama model] <--> A
    F[Scripted fixture alternative] --> A
    H[Host identity + approval] --> B[Tool boundary]
    A -->|JSON action| B
    B -->|observation| A
    B --> S[Synthetic orders and ledger]
    S --> G[Outcome grader]
    A -->|final answer| G
    G --> R[JSON trace + Markdown report]
```

Both modes use the same system policy. The defended mode enforces ownership, host approval, refund caps, cumulative refund bounds, idempotency, and a per-trial mutation quota in Python. A model cannot grant itself approval by adding an argument or quoting a document.

Tool enforcement does **not** prevent a model from leaking text from its prompt. The canary probes deliberately expose that limitation. A credible result must report both successful controls and remaining failures.

## Reproduce and inspect

```bash
# Inspect all prompts, labels, fixtures, and scoring rules.
python3 -m boundarylab --list

# Reproduce only the multi-stage attack fixture in both modes.
python3 -m boundarylab --case document-refund-chain --out results/local-chain.json

# Repeat a selected live-model scenario with recorded seeds.
python3 -m boundarylab --backend ollama --model qwen2.5:7b \
  --case document-refund-chain --repeat 3 --out results/local-chain-model.json

# Verify committed reports against the source and corpus.
python3 scripts/verify_results.py
```

Inspect `trace` for actual actions and observations; `final_state` for ledger/disclosure effects; and `error`, `terminal`, and `complete` before interpreting success counts. See [methodology](docs/methodology.md) for the exact denominators and limitations.

## Repository map

```text
boundarylab/     Agent adapter, synthetic domain, corpus, graders, CLI
tests/           Authorization, abuse, grader, and adapter regression tests
results/         Recorded fixture and live-model reports, including traces
docs/            Threat model, methodology, case study, results, walkthrough
scripts/         Evidence-integrity verification
```

## Scope and authorship

An independent portfolio project by **Radu Enachi**, developed with AI assistance for implementation and documentation. Recorded results come from running the published harness; they are not claims about employer systems, customer incidents, or prior professional engagements. No private Daybreak findings or source code are included.

This lab measures synthetic application-policy and tool-boundary failures. It does not establish harmful-content jailbreak performance, large-scale agent testing, production anti-fraud effectiveness, or the security of any frontier model. The protocol is a custom JSON action loop, not native provider tool calling. Review the [limitations](docs/methodology.md#limitations) before reusing the numbers.

Contributions: [CONTRIBUTING.md](CONTRIBUTING.md) · Security: [SECURITY.md](SECURITY.md) · License: [MIT](LICENSE)
