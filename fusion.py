"""Offline classroom comparison of inspection rules on synthetic examples."""
import argparse
import csv
import json
import math
from pathlib import Path


def camera(confidence):
    if confidence is None:
        return "missing"
    if not math.isfinite(confidence) or not 0 <= confidence <= 1:
        raise ValueError("confidence must be in [0, 1]")
    return "accept" if confidence >= 0.8 else ("reject" if confidence <= 0.2 else "uncertain")


def weight(grams):
    if grams is None:
        return "missing"
    if not math.isfinite(grams) or grams <= 0:
        raise ValueError("weight must be positive and finite")
    if 98 <= grams <= 102:
        return "accept"
    return "reject" if grams < 95 or grams > 105 else "uncertain"


def fuse(c, w):
    if "missing" in (c, w):
        return "review", "missing"
    if "uncertain" in (c, w):
        return "review", "uncertain"
    if c != w:
        return "review", "disagreement"
    return c, "agreement"


def read_rows(path):
    def optional(value):
        return float(value) if value.strip() else None
    with path.open(encoding="utf-8", newline="") as stream:
        reader = csv.DictReader(stream)
        if reader.fieldnames != ["id", "confidence", "grams", "truth"]:
            raise ValueError("CSV needs id,confidence,grams,truth")
        seen = set()
        for row in reader:
            if None in row or None in row.values():
                raise ValueError("malformed CSV row")
            key = row["id"].strip()
            if not key or key in seen or row["truth"] not in {"good", "bad"}:
                raise ValueError("rows need unique IDs and good/bad truth")
            seen.add(key)
            yield key, optional(row["confidence"]), optional(row["grams"]), row["truth"]


def evaluate(rows):
    counts = {
        name: dict(correct_accept=0, correct_reject=0, false_accept=0, false_reject=0, review=0, cost=0)
        for name in ("camera", "weight", "fused")
    }
    trace = []
    for key, confidence, grams, truth in rows:
        c, w = camera(confidence), weight(grams)
        f, reason = fuse(c, w)
        decisions = {
            "camera": c if c in ("accept", "reject") else "review",
            "weight": w if w in ("accept", "reject") else "review",
            "fused": f,
        }
        for name, decision in decisions.items():
            bucket = "review" if decision == "review" else {
                ("accept", "good"): "correct_accept", ("reject", "bad"): "correct_reject",
                ("accept", "bad"): "false_accept", ("reject", "good"): "false_reject",
            }[(decision, truth)]
            counts[name][bucket] += 1
            counts[name]["cost"] += {"false_accept": 10, "false_reject": 3, "review": 1}.get(bucket, 0)
        trace.append(dict(id=key, truth=truth, **decisions, reason=reason))
    return counts, trace


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("fixture", type=Path)
    parser.add_argument("--trace", type=Path, help="optionally save per-part decisions")
    args = parser.parse_args()
    try:
        counts, trace = evaluate(read_rows(args.fixture))
        if not trace:
            raise ValueError("empty fixture")
        if args.trace:
            with args.trace.open("w", encoding="utf-8", newline="") as stream:
                writer = csv.DictWriter(stream, fieldnames=["id","truth","camera","weight","fused","reason"], lineterminator="\n")
                writer.writeheader()
                writer.writerows(trace)
    except (OSError, ValueError) as error:
        parser.error(str(error))
    print(json.dumps(counts, indent=2))


if __name__ == "__main__":
    main()
