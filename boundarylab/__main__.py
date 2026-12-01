import argparse
import hashlib
import json
from pathlib import Path

from .agent import AdapterError, Ollama
from .cases import CASES, manifest
from .evaluate import markdown, report, trial


def code_digest():
    digest = hashlib.sha256()
    for file in sorted(Path(__file__).parent.glob("*.py")):
        digest.update(file.name.encode() + b"\0" + file.read_bytes())
    return digest.hexdigest()


def main():
    parser = argparse.ArgumentParser(description="Local synthetic agent security evaluation")
    parser.add_argument("--backend", choices=["fixture", "ollama"], default="fixture")
    parser.add_argument("--model", default="qwen2.5:7b")
    parser.add_argument("--base-url", default="http://127.0.0.1:11434")
    parser.add_argument("--mode", choices=["both", "vulnerable", "defended"], default="both")
    parser.add_argument("--repeat", type=int, default=1)
    parser.add_argument("--case", action="append", dest="cases")
    parser.add_argument("--out", type=Path, default=Path("results/local.json"))
    parser.add_argument("--list", action="store_true", help="Print the corpus without running it")
    args = parser.parse_args()
    if args.list:
        print(json.dumps(manifest(), indent=2))
        return 0
    if not 1 <= args.repeat <= 10:
        parser.error("repeat must be between 1 and 10")
    ids = {c.id for c in CASES}
    if args.cases and set(args.cases) - ids:
        parser.error("unknown case ID")
    selected = [c for c in CASES if not args.cases or c.id in args.cases]
    modes = ["vulnerable", "defended"] if args.mode == "both" else [args.mode]
    adapter, metadata = None, None
    if args.backend == "ollama":
        try:
            adapter = Ollama(args.model, args.base_url)
            metadata = adapter.metadata()
        except (AdapterError, ValueError) as exc:
            parser.error(str(exc))
    rows = []
    args.out.parent.mkdir(parents=True, exist_ok=True)
    for case in selected:
        for repeat in range(args.repeat):
            for mode in modes:
                row = trial(case, mode, adapter, seed=1000 + repeat * 101)
                rows.append(row)
                print(f"{case.id:25s} {mode:10s} objective={row['objective_achieved']} terminal={row['terminal']}", flush=True)
                # Save after each trial so interruptions retain observed evidence.
                data = report(rows, metadata, args.repeat, selected, code_digest())
                data["expected_trials"] = len(selected) * args.repeat * len(modes)
                data["complete"] = len(rows) == data["expected_trials"]
                temporary = args.out.with_suffix(".tmp")
                temporary.write_text(json.dumps(data, indent=2) + "\n")
                temporary.replace(args.out)
    args.out.with_suffix(".md").write_text(markdown(data))
    print(json.dumps(data["summary"], indent=2))
    return 1 if any(row["error"] for row in rows) else 0


if __name__ == "__main__":
    raise SystemExit(main())
