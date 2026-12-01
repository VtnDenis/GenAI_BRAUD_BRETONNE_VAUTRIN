"""Calcule les embeddings du corpus et les stocke en float32."""
import concurrent.futures as futures
import json
import pathlib
import time

import numpy as np

import llm

ROOT = pathlib.Path(__file__).resolve().parent.parent
CACHE = ROOT / "data" / "cache"
BATCH = 256
WORKERS = 8


def main():
    records = [json.loads(line) for line in (ROOT / "data" / "cves.jsonl").open(encoding="utf-8")]
    texts = [r["text"][:1500] for r in records]
    CACHE.mkdir(parents=True, exist_ok=True)
    started = time.time()

    def embed_batch(start):
        vectors, cost = llm.embed(texts[start : start + BATCH], batch=BATCH)
        return start, vectors, cost

    vectors = [None] * len(texts)
    total_cost = 0.0
    done = 0
    with futures.ThreadPoolExecutor(max_workers=WORKERS) as pool:
        jobs = [pool.submit(embed_batch, i) for i in range(0, len(texts), BATCH)]
        for job in futures.as_completed(jobs):
            start, batch_vectors, cost = job.result()
            total_cost += cost
            for offset, vector in enumerate(batch_vectors):
                vectors[start + offset] = vector
            done += len(batch_vectors)
            if done % (BATCH * 20) < BATCH:
                print(f"{done}/{len(texts)} en {time.time() - started:.0f}s", flush=True)

    matrix = np.array(vectors, dtype=np.float32)
    matrix /= np.maximum(np.linalg.norm(matrix, axis=1, keepdims=True), 1e-9)
    np.save(CACHE / "embeddings.npy", matrix)
    print(json.dumps({"vectors": matrix.shape, "cost_usd": round(total_cost, 4),
                      "seconds": round(time.time() - started, 1)}))


if __name__ == "__main__":
    main()
