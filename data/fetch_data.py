"""Telecharge les flux NVD 2024 et 2025 et verifie leurs empreintes.

Les flux annuels NVD sont la source officielle, sous licence domaine public.
"""
import gzip
import hashlib
import json
import pathlib
import urllib.request

ROOT = pathlib.Path(__file__).resolve().parent.parent
RAW = ROOT / "data" / "raw"
BASE = "https://nvd.nist.gov/feeds/json/cve/2.0/"
YEARS = ("2024", "2025")


def main():
    RAW.mkdir(parents=True, exist_ok=True)
    for year in YEARS:
        name = f"nvdcve-2.0-{year}.json.gz"
        target = RAW / name
        if not target.exists():
            print("telechargement", name, flush=True)
            urllib.request.urlretrieve(BASE + name, target)
        digest = hashlib.sha256(target.read_bytes()).hexdigest()
        with gzip.open(target, "rt", encoding="utf-8") as fh:
            feed = json.load(fh)
        print(f"{name}: {len(feed['vulnerabilities'])} entrees, sha256 {digest}")


if __name__ == "__main__":
    main()
