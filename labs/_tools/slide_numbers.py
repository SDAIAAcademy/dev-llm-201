"""The numbers on the slides that are not quoted from a source: each is computed here.

The kiosk desk (the Markets and Kiosks Desk) is the decks' parallel example; its sizes and volumes are
illustrative inputs, stated below. Prices come from data/price_sheet.json.

    uv run python _tools/slide_numbers.py
"""

import json
from pathlib import Path

LABS = Path(__file__).resolve().parents[1]
PRICES = json.loads((LABS / "data" / "price_sheet.json").read_text(encoding="utf-8"))["models"]


def monthly(input_tokens: int, output_tokens: int, volume: int, alias: str = "gemma-31b") -> float:
    p = PRICES[alias]
    return (input_tokens * p["input_usd_per_m"] + output_tokens * p["output_usd_per_m"]) / 1e6 * volume


def day3() -> None:
    print("Day 3 · whole-book-or-sections (kiosk rule book: 40 sections, 6,400 tokens; two sections 700; 80 out; 5,000 a month)")
    print(f"  whole book  ${monthly(6400, 80, 5000):.2f} a month")
    print(f"  two sections ${monthly(700, 80, 5000):.2f} a month")
    print(f"  at 400 sections (64,000 tokens) ${monthly(64000, 80, 5000):.2f} a month")

    print("Day 3 · search-metrics (four kiosk questions, gold section, top three found)")
    rows = [("MR-04", ["MR-04", "MR-09", "MR-01"]), ("MR-12", ["MR-02", "MR-12", "MR-30"]),
            ("MR-07", ["MR-07", "MR-08", "MR-06"]), ("MR-21", ["MR-03", "MR-05", "MR-11"])]
    hit1 = sum(found[0] == gold for gold, found in rows) / len(rows)
    rec3 = sum(gold in found for gold, found in rows) / len(rows)
    print(f"  hit@1 = {hit1:.2f}   recall@3 = {rec3:.2f}")

    print("Day 3 · fusion (reciprocal rank fusion, k = 60)")
    ranks = {"MR-04": (1, 4), "MR-09": (2, None), "MR-12": (3, 1)}
    for sid, (kw, emb) in ranks.items():
        score = sum(1 / (60 + r) for r in (kw, emb) if r)
        print(f"  {sid}: keywords {kw}, embeddings {emb} -> {score:.4f}")


def day4() -> None:
    print("Day 4 · grader-agreement (kiosk desk: 40 answers labelled by an officer)")
    # confusion counts: grader says supported / unsupported against the officer's label
    tp, fn, fp, tn = 22, 3, 5, 10  # officer supported: 25 (22 + 3); officer unsupported: 15 (5 + 10)
    n = tp + fn + fp + tn
    agree = (tp + tn) / n
    p_yes = ((tp + fp) / n) * ((tp + fn) / n)
    p_no = ((fn + tn) / n) * ((fp + tn) / n)
    kappa = (agree - (p_yes + p_no)) / (1 - (p_yes + p_no))
    print(f"  agreement {agree:.0%}, Cohen's kappa {kappa:.2f}, unsupported answers the grader passed: {fp} of {fp + tn}")

    print("Day 4 · error-counts (kiosk desk pilot: 80 traces, notes grouped)")
    counts = {"answered from an old rule": 18, "wrong market named": 9, "no disclosure": 6, "tool error not handled": 5,
              "ok": 42}
    failed = sum(v for k, v in counts.items() if k != "ok")
    for k, v in counts.items():
        if k != "ok":
            print(f"  {k}: {v} ({v / failed:.0%} of failures)")

    print("Day 4 · latency (kiosk desk: 20 latencies in seconds)")
    lat = sorted([1.1, 1.3, 0.9, 1.2, 1.0, 1.4, 1.2, 3.8, 1.1, 1.3, 1.0, 1.2, 0.9, 1.5, 1.1, 4.6, 1.2, 1.0, 1.3, 1.1])
    median = (lat[9] + lat[10]) / 2
    p90 = lat[17]  # nearest-rank 90th percentile: the 18th of 20
    print(f"  median {median:.2f} s, 90th percentile {p90:.2f} s, 95th {lat[18]:.2f} s, slowest {lat[-1]:.2f} s, mean {sum(lat) / len(lat):.2f} s")

    print("Day 4 · cost-per-request (kiosk desk: 900 in, 120 out)")
    for alias in PRICES:
        print(f"  {alias}: ${monthly(900, 120, 1, alias):.6f} a request, ${monthly(900, 120, 5000, alias):.2f} for 5,000")


if __name__ == "__main__":
    day3()
    day4()
