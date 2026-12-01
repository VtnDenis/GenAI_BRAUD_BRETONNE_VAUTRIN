"""Liste les echecs d'un niveau avec la reponse produite, pour l'analyse d'erreurs."""
import csv
import json
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
LEVEL = sys.argv[1] if len(sys.argv) > 1 else "n0"
LIMIT = int(sys.argv[2]) if len(sys.argv) > 2 else 5

cases = {c["id"]: c for c in map(json.loads, (ROOT / "eval" / "cases.jsonl").read_text(encoding="utf-8").splitlines())}
answers = {}
for path in sorted((ROOT / "eval" / "runs").glob(LEVEL + "-*.jsonl")):
    for line in path.read_text(encoding="utf-8").splitlines():
        row = json.loads(line)
        answers.setdefault(row["case_id"], row)

with (ROOT / "results.csv").open(encoding="utf-8") as fh:
    rows = [r for r in csv.DictReader(fh) if r["level"] == LEVEL]

seen = set()
shown = 0
for r in rows:
    if r["correct"] == "1" or r["case_id"] in seen:
        continue
    seen.add(r["case_id"])
    case = cases[r["case_id"]]
    a = answers.get(r["case_id"], {})
    print("=" * 70)
    print(case["id"], "|", case["type"], "| attendu:", case["expectation"], "| verdict:", r["verdict"])
    print("Q:", case["question"])
    print("ATTENDU:", case["expected"])
    print("OBTENU:", a.get("answer", "")[:600].replace("\n", " "))
    print("JUGE:", a.get("reason", ""))
    shown += 1
    if shown >= LIMIT:
        break
