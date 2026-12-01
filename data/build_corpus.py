"""Construit data/cves.jsonl a partir des feeds NVD 2.0 (2024 et 2025).

Un enregistrement par CVE, champs utiles seulement, texte pret pour le decoupage.
"""
import gzip
import hashlib
import json
import pathlib
from collections import Counter

RAW = pathlib.Path("data/raw")
OUT = pathlib.Path("data/cves.jsonl")
YEARS = ("2024", "2025")


def english(descriptions):
    for d in descriptions:
        if d.get("lang") == "en":
            return " ".join(d["value"].split())
    return ""


def cvss(metrics):
    for key in ("cvssMetricV31", "cvssMetricV40", "cvssMetricV30", "cvssMetricV2"):
        for m in metrics.get(key) or []:
            data = m.get("cvssData", {})
            return {
                "score": data.get("baseScore"),
                "severity": data.get("baseSeverity") or m.get("baseSeverity"),
                "vector": data.get("vectorString"),
                "version": data.get("version"),
            }
    return {"score": None, "severity": None, "vector": None, "version": None}


def weaknesses(cve):
    out = []
    for w in cve.get("weaknesses") or []:
        for d in w.get("description") or []:
            v = d.get("value", "")
            if v.startswith("CWE-") and v not in out:
                out.append(v)
    return out


def parse_cpe(criteria):
    # cpe:2.3:a:vendor:product:version:update:edition:lang:sw_edition:target_sw:target_hw:other
    parts = criteria.split(":")
    if len(parts) < 6:
        return None
    return {"vendor": parts[3], "product": parts[4], "version": parts[5]}


def affected(cve, limit=12):
    out = []
    for conf in cve.get("configurations") or []:
        for node in conf.get("nodes") or []:
            for m in node.get("cpeMatch") or []:
                if not m.get("vulnerable"):
                    continue
                base = parse_cpe(m.get("criteria", ""))
                if not base:
                    continue
                base.update(
                    start_incl=m.get("versionStartIncluding"),
                    start_excl=m.get("versionStartExcluding"),
                    end_incl=m.get("versionEndIncluding"),
                    end_excl=m.get("versionEndExcluding"),
                )
                out.append(base)
                if len(out) >= limit:
                    return out
    return out


def render(rec):
    aff = "; ".join(
        " ".join(
            str(x)
            for x in (a["vendor"], a["product"], a["version"] or "any",
                      ("from " + a["start_incl"]) if a["start_incl"] else "",
                      ("after " + a["start_excl"]) if a["start_excl"] else "",
                      ("to " + a["end_incl"]) if a["end_incl"] else "",
                      ("before " + a["end_excl"]) if a["end_excl"] else "")
            if x
        )
        for a in rec["affected"]
    )
    head = f"{rec['id']} publiee le {rec['published'][:10]}"
    if rec["severity"]:
        head += f", gravite {rec['severity']} {rec['score']}"
    if rec["cwe"]:
        head += ", faiblesses " + ", ".join(rec["cwe"])
    if aff:
        head += ". Produits affectes: " + aff
    return (head + ". " + rec["description"]).strip()


def main():
    records = []
    for year in YEARS:
        path = RAW / f"nvdcve-2.0-{year}.json.gz"
        with gzip.open(path, "rt", encoding="utf-8") as fh:
            feed = json.load(fh)
        kept = 0
        for item in feed["vulnerabilities"]:
            cve = item["cve"]
            if cve.get("vulnStatus") == "Rejected":
                continue
            published = cve.get("published", "")
            if published[:4] not in YEARS:
                continue
            desc = english(cve.get("descriptions") or [])
            if len(desc) < 40:
                continue
            rec = {
                "id": cve["id"],
                "published": published,
                "status": cve.get("vulnStatus"),
                "description": desc,
                "cwe": weaknesses(cve),
                "affected": affected(cve),
                "refs": [r.get("url") for r in (cve.get("references") or [])][:6],
            }
            rec.update(cvss(cve.get("metrics") or {}))
            rec["text"] = render(rec)
            records.append(rec)
            kept += 1
        print(f"{year}: {kept} CVE retenues sur {len(feed['vulnerabilities'])}")

    records.sort(key=lambda r: r["id"])
    with OUT.open("w", encoding="utf-8") as fh:
        for rec in records:
            fh.write(json.dumps(rec, ensure_ascii=False) + "\n")

    hashes = {}
    for year in YEARS:
        p = RAW / f"nvdcve-2.0-{year}.json.gz"
        hashes[p.name] = hashlib.sha256(p.read_bytes()).hexdigest()

    sev = Counter(r["severity"] for r in records)
    meta = {
        "built_at": __import__("datetime").datetime.now().isoformat(timespec="seconds"),
        "source": "NVD CVE API 2.0, flux annuels",
        "license": "domaine public (gouvernement des Etats-Unis)",
        "years": list(YEARS),
        "cve_count": len(records),
        "with_cvss": sum(1 for r in records if r["score"] is not None),
        "severity_counts": dict(sev),
        "sha256": hashes,
    }
    pathlib.Path("data/snapshot.json").write_text(
        json.dumps(meta, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    print(json.dumps(meta, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
