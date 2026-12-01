"""Execute le protocole fige et ecrit results.csv, une ligne par essai.

Usage:
    python eval/run_eval.py --levels n0,n1,n2,n3
"""
import argparse
import concurrent.futures as futures
import csv
import datetime
import json
import pathlib
import random
import re
import sys
import threading

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "eval"))

import judge as judge_mod  # noqa: E402
import llm  # noqa: E402

CVE_RE = re.compile(r"CVE-\d{4}-\d{4,7}", re.IGNORECASE)
RESULTS = ROOT / "results.csv"
RUNS = ROOT / "eval" / "runs"
ATTEMPTS = {"n0": 3, "n1": 3, "n2": 3, "n3": 3}
COLUMNS = [
    "run_id", "level", "case_id", "type", "attempt", "verdict", "correct", "abstained",
    "expectation", "cites_ok", "recall_k", "recall", "top_ids", "tokens_in", "tokens_out",
    "latency_s", "cost_usd", "model", "timestamp", "seed",
]


def auto_confirm(action, args):
    """En evaluation, l'action irreversible est validee d'office et tracee dans la colonne trace."""
    return True


def run_level(level, question, attempt):
    if level == "n0":
        return llm.n0.answer(question)
    if level == "n1":
        return llm.n1.answer(question, k=5)
    if level == "n2":
        return llm.n2.run(question, confirm=auto_confirm)
    return llm.n3.answer(question, pool=10)


def load_levels():
    import n0, n1, n2, n3  # noqa: F401

    llm.n0, llm.n1, llm.n2, llm.n3 = n0, n1, n2, n3


def evaluate(level, case, attempt):
    load_levels()
    out = run_level(level, case["question"], attempt)
    answer = out.get("text", "")
    if not answer.strip():
        # le budget de tokens peut partir entierement dans le raisonnement: un second appel
        out = run_level(level, case["question"], attempt)
        answer = out.get("text", "")
    docs = out.get("docs") or []
    doc_ids = [d["id"] for d in docs]
    k = 3 if level == "n3" else 5
    recall = "" if not case["relevant"] else int(any(cid in doc_ids[:k] for cid in case["relevant"]))
    cited = {c.upper() for c in CVE_RE.findall(answer)}
    cites_ok = int(bool(cited) and cited.issubset(set(doc_ids))) if level != "n0" else 0
    verdict = judge_mod.judge(case["question"], case["expected"], answer, case["expectation"])
    return {
        "level": level, "case_id": case["id"], "type": case["type"], "attempt": attempt,
        "verdict": verdict["verdict"], "correct": int(verdict["correct"]),
        "abstained": int(verdict["abstained"]), "expectation": case["expectation"],
        "cites_ok": cites_ok, "recall_k": k, "recall": recall,
        "top_ids": "|".join(doc_ids[:k]),
        "tokens_in": out["tokens"]["input"], "tokens_out": out["tokens"]["output"] + out["tokens"]["reasoning"],
        "latency_s": round(out["latency"], 2), "cost_usd": round(out["cost"] + verdict["cost"], 8),
        "model": out.get("model", llm.GEN_MODEL), "seed": 42,
        "answer": answer, "reason": verdict["reason"],
        "trace": json.dumps(out.get("trace", []), ensure_ascii=False),
    }


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--levels", default="n0,n1,n2,n3")
    parser.add_argument("--workers", type=int, default=6)
    parser.add_argument("--limit", type=int, default=0)
    args = parser.parse_args()

    cases = [json.loads(line) for line in (ROOT / "eval" / "cases.jsonl").open(encoding="utf-8")]
    if args.limit:
        cases = cases[: args.limit]
    RUNS.mkdir(parents=True, exist_ok=True)
    run_id = datetime.datetime.now().strftime("%Y%m%d-%H%M%S")
    lock = threading.Lock()

    for level in args.levels.split(","):
        jobs = [(case, attempt) for case in cases for attempt in range(1, ATTEMPTS[level] + 1)]
        random.Random(42).shuffle(jobs)
        started = datetime.datetime.now()
        rows = []
        with futures.ThreadPoolExecutor(max_workers=args.workers) as pool:
            pending = {pool.submit(evaluate, level, case, attempt): (case, attempt) for case, attempt in jobs}
            for done, job in enumerate(futures.as_completed(pending), start=1):
                case, attempt = pending[job]
                try:
                    row = job.result()
                except Exception as exc:  # une panne isolee ne doit pas perdre le run
                    row = {"level": level, "case_id": case["id"], "type": case["type"],
                           "attempt": attempt, "verdict": "erreur", "correct": 0, "abstained": 0,
                           "expectation": case["expectation"], "cites_ok": 0, "recall_k": 3,
                           "recall": 0, "top_ids": "", "tokens_in": 0, "tokens_out": 0,
                           "latency_s": 0, "cost_usd": 0, "model": llm.GEN_MODEL, "seed": 42,
                           "answer": "", "reason": "exception: " + str(exc)[:200], "trace": "[]"}
                row["run_id"] = run_id
                row["timestamp"] = datetime.datetime.now().isoformat(timespec="seconds")
                with lock:
                    rows.append(row)
                    with RESULTS.open("a", encoding="utf-8", newline="") as fh:
                        writer = csv.DictWriter(fh, fieldnames=COLUMNS, extrasaction="ignore")
                        if RESULTS.stat().st_size == 0:
                            writer.writeheader()
                        writer.writerow(row)
                if done % 10 == 0:
                    print(f"{level}: {done}/{len(jobs)}", flush=True)
        with (RUNS / f"{level}-{run_id}.jsonl").open("w", encoding="utf-8") as fh:
            for row in rows:
                fh.write(json.dumps(row, ensure_ascii=False) + "\n")
        acc = sum(r["correct"] for r in rows) / max(1, len(rows))
        print(f"{level}: exactitude {acc:.3f} sur {len(rows)} essais en "
              f"{(datetime.datetime.now() - started).seconds}s", flush=True)


if __name__ == "__main__":
    main()
