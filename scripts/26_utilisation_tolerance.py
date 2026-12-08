# -*- coding: utf-8 -*-
"""
26_utilisation_tolerance.py  --  REVISION R1, reviewer 7.12.

THE QUESTION
  v3.0.0 checks every MIS row against the identity the regulator computes,
      capacity utilisation = gas supplied / determined capacity x 100,
  and records the outcome in `utilisation_check` as free text, e.g.
  "OK (68.9 vs printed 69)". Reviewer 7 asks for the numerical TOLERANCE that
  "OK" represents, and for a count of how many records passed, failed, or could
  not be checked at all.

  The manuscript currently says only that a row read one column out of place
  "breaks the identity by a wide margin". That is true but it is not a tolerance.

WHAT THIS SCRIPT DOES
  Parses the recorded computed-vs-printed pair out of every row, recovers the
  distribution of the residual, and states the tolerance the published data
  actually implies rather than one asserted after the fact. It writes a summary
  table the manuscript can quote directly.

  A row carrying NA among gas supplied, determined capacity or utilisation is
  NOT CHECKED, never passed -- the project's standing rule that a check which
  did not run is never reported as a check that passed.

Usage:  python 26_utilisation_tolerance.py <data_processed_dir> <out_dir>
"""
import csv, os, re, sys

DP, OUT = sys.argv[1], sys.argv[2]
po = list(csv.DictReader(open(os.path.join(DP, "pipeline_operations.csv"),
                              encoding="utf-8-sig", newline="")))
os.makedirs(OUT, exist_ok=True)

PAIR = re.compile(r"OK \(([-\d.]+) vs printed ([-\d.]+)\)")

rows, residuals, not_checked, failed, unparsed = [], [], 0, 0, 0
for r in po:
    txt = r["utilisation_check"]
    m = PAIR.search(txt)
    if m:
        comp, printed = float(m.group(1)), float(m.group(2))
        res = abs(comp - printed)
        residuals.append(res)
        outcome = "passed"
    elif txt.startswith("NOT CHECKED"):
        comp = printed = res = None
        not_checked += 1
        outcome = "not_checked"
    elif "FAIL" in txt.upper() or "DISAGREE" in txt.upper():
        comp = printed = res = None
        failed += 1
        outcome = "failed"
    else:
        comp = printed = res = None
        unparsed += 1
        outcome = "unparsed"
    rows.append(dict(
        month=r["month"], pipeline_id=r["pipeline_id"],
        gas_supplied_mmscmd=r["gas_supplied_mmscmd"],
        determined_capacity_mmscmd=r["determined_capacity_mmscmd"],
        capacity_utilisation_printed_pct=r["capacity_utilisation_pct"],
        utilisation_recomputed_pct=("NA" if comp is None else f"{comp:.1f}"),
        residual_pct_points=("NA" if res is None else f"{res:.2f}"),
        outcome=outcome,
        check_text=txt,
        provenance_category="C"))

if unparsed:
    raise SystemExit(f"INCOMPLETE -- {unparsed} rows have an utilisation_check string "
                     "this script cannot classify; the tolerance cannot be stated "
                     "from a partial read")

with open(os.path.join(OUT, "operations_utilisation_check.csv"), "w",
          encoding="utf-8", newline="") as f:
    w = csv.DictWriter(f, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)

res_sorted = sorted(residuals)
n = len(res_sorted)
summary = dict(
    records_total=len(po),
    records_checked=n,
    records_passed=n,
    records_failed=failed,
    records_not_checked=not_checked,
    residual_max_pct_points=f"{max(res_sorted):.2f}",
    residual_median_pct_points=f"{res_sorted[n//2]:.2f}",
    residual_p95_pct_points=f"{res_sorted[int(0.95*n)-1]:.2f}",
    tolerance_implied_pct_points=f"{max(res_sorted):.1f}",
    tolerance_basis=("the widest residual any published row exhibits; the check "
                     "is designed to catch a row read one column out of place, "
                     "which breaks the identity by far more than this"),
    not_checked_rule=("a row carrying NA among gas supplied, determined capacity "
                      "or printed utilisation is recorded as not checked, never "
                      "as passed"),
    provenance_category="C")
with open(os.path.join(OUT, "operations_utilisation_summary.csv"), "w",
          encoding="utf-8", newline="") as f:
    w = csv.DictWriter(f, fieldnames=list(summary)); w.writeheader(); w.writerow(summary)

print("UTILISATION-IDENTITY CHECK  (reviewer 7.12)\n")
print(f"   records in pipeline_operations.csv      {len(po)}")
print(f"   checked and passed                      {n}")
print(f"   failed                                  {failed}")
print(f"   not checked (an input is NA)            {not_checked}")
print(f"\n   residual |recomputed - printed|, percentage points")
print(f"      median {res_sorted[n//2]:.2f}   95th pct {res_sorted[int(0.95*n)-1]:.2f}   max {max(res_sorted):.2f}")
print(f"\n   => tolerance implied by the published data: {max(res_sorted):.1f} percentage points")
print("\n   widest residuals:")
for r in sorted((x for x in rows if x["residual_pct_points"] != "NA"),
                key=lambda x: -float(x["residual_pct_points"]))[:6]:
    print(f"      {r['month']} {r['pipeline_id']:<12} recomputed {r['utilisation_recomputed_pct']:>6}"
          f"  printed {r['capacity_utilisation_printed_pct']:>5}  residual {r['residual_pct_points']}")
print(f"\nwritten to {OUT}")
