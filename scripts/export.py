"""Run every query in queries.py, write outputs/metrics.json and the readable
sql/02_kpis.sql, then assert a set of invariants (NFR1).

Usage: python -I scripts/export.py [--db olist.db]
"""
import argparse
import json
import os
import sqlite3
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from queries import QUERIES  # noqa: E402


def run(con, sql):
    cur = con.execute(sql)
    cols = [d[0] for d in cur.description]
    return [dict(zip(cols, row)) for row in cur.fetchall()]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--db", default="olist.db")
    ap.add_argument("--out", default="outputs/metrics.json")
    ap.add_argument("--sqlout", default="sql/02_kpis.sql")
    a = ap.parse_args()

    con = sqlite3.connect(a.db)
    results, meta = {}, {}
    for name, spec in QUERIES.items():
        rows = run(con, spec["sql"])
        results[name] = rows
        meta[name] = {"description": spec["description"], "row_count": len(rows)}
        print(f"  {name:16s} {len(rows):>5} rows")

    # ---------- invariants (NFR1): the dashboard may only show what these allow
    h = results["headline"][0]
    gap = {r["bucket"]: r for r in results["rating_gap"]}
    cov = {r["reason"]: r["orders"] for r in results["coverage"]}
    q = results["quality"][0]
    failures = []

    def check(label, cond, detail=""):
        (print(f"  OK   {label}") if cond else failures.append(f"{label} {detail}"))

    check("delivered = on-time + late",
          gap["on_time"]["orders"] + gap["late"]["orders"] == h["delivered_orders"])
    check("every source order is analysed or accounted for",
          h["delivered_orders"] + sum(cov.values()) == q["source_orders"],
          f'{h["delivered_orders"]} + {sum(cov.values())} != {q["source_orders"]}')
    check("delay bands sum to delivered orders",
          sum(r["orders"] for r in results["delay_bands"]) == h["delivered_orders"])
    check("monthly orders sum to delivered orders",
          sum(r["orders"] for r in results["monthly"]) == h["delivered_orders"])
    check("reviews + missing reviews = delivered orders",
          h["reviews"] + q["delivered_without_review"] == h["delivered_orders"])
    check("rating gap is positive and under 100pp",
          0 < gap["late"]["low_rating_rate"] - gap["on_time"]["low_rating_rate"] < 100)
    check("on-time rate between 0 and 100", 0 <= h["on_time_rate"] <= 100)
    check("every ranked route meets the minimum order count",
          all(r["orders"] >= 200 for r in results["routes"]))
    check("every ranked seller meets the minimum order count",
          all(r["orders"] >= 50 for r in results["sellers"]))
    check("route late_low_rated never exceeds late_orders",
          all(r["late_low_rated"] <= r["late_orders"] for r in results["routes"]))
    check("adjusted gap is smaller than the crude gap but still large",
          0 < results["adjusted_gap"][0]["adjusted_gap_pp"]
            <= gap["late"]["low_rating_rate"] - gap["on_time"]["low_rating_rate"])
    check("blame shares sum to 100",
          abs(sum(r["share_of_late"] for r in results["blame"]) - 100) < 0.2)

    # --- the text evidence and the policy counterfactual
    tb = {r["bucket"]: r for r in results["text_blame"]}
    check("delivery complaints never exceed the reviews they come from",
          all(r["blames_delivery"] <= r["low_rated_with_text"] for r in tb.values()))
    check("non-receipt claims are a subset of delivery complaints",
          all(r["says_never_arrived"] <= r["blames_delivery"] for r in tb.values()))
    check("late low-ratings blame delivery more than on-time ones do",
          tb["late"]["pct_blames_delivery"] > tb["on_time"]["pct_blames_delivery"])
    check("late low-ratings blame the product LESS (the double dissociation)",
          tb["late"]["pct_blames_product"] < tb["on_time"]["pct_blames_product"])

    pf = {r["policy"]: r for r in results["policy_frontier"]}
    actual = next(r for k, r in pf.items() if k.startswith("actual"))
    check("the rating model reproduces the rule actually in use, within 1 point",
          abs(actual["predicted_low_rating_rate"] - actual["observed_low_rating_rate"]) < 1.0,
          f'{actual["predicted_low_rating_rate"]} vs {actual["observed_low_rating_rate"]}')
    route = sorted((r for k, r in pf.items() if k.startswith("route")),
                   key=lambda r: r["avg_promised_days"])
    check("quoting more days raises the share of promises kept, monotonically",
          all(a["on_time_rate"] < b["on_time_rate"] for a, b in zip(route, route[1:])))
    check("every policy is judged on the same orders",
          len({r["test_orders"] for r in pf.values()}) == 1)

    payload = {
        "generated_from": os.path.basename(a.db),
        "source": "Olist Brazilian E-Commerce, Kaggle, CC BY-NC-SA 4.0",
        "note": "Historical Brazilian marketplace data, Sep 2016 to Aug 2018. Figures do not transfer to other markets.",
        "meta": meta,
        "invariants_passed": len(failures) == 0,
        "data": results,
    }
    os.makedirs(os.path.dirname(a.out), exist_ok=True)
    with open(a.out, "w", encoding="utf-8") as f:
        json.dump(payload, f, indent=1)

    with open(a.sqlout, "w", encoding="utf-8") as f:
        f.write("-- GENERATED from scripts/queries.py -- edit that file, not this one.\n")
        f.write("-- Run after sql/01_build.sql.  Every published figure comes from here.\n")
        for name, spec in QUERIES.items():
            f.write(f"\n-- =====================================================\n")
            f.write(f"-- {name}\n")
            for line in spec["description"].strip().splitlines():
                f.write(f"-- {line.strip()}\n")
            f.write("-- =====================================================\n")
            f.write(spec["sql"] + ";\n")

    print(f"\nwrote {a.out} and {a.sqlout}")
    if failures:
        print("\nINVARIANT FAILURES:")
        for x in failures:
            print("  FAIL " + x)
        sys.exit(1)
    print("All invariants passed.")


if __name__ == "__main__":
    main()
