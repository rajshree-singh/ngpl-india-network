# -*- coding: utf-8 -*-
"""
24_build_reporting_groups.py  --  REVISION R1, reviewer 7.4.

THE PROBLEM
  The MIS prints one set of operational figures covering Hazira-Vijaipur-
  Jagdishpur (17.03) and Dahej-Vijaipur (17.11) together. v3.0.0 records that
  single figure against BOTH pipeline identifiers, flagged is_merged_figure.
  Keeping the figure attached to both identifiers is right -- it preserves what
  the source prints and never divides a number the regulator did not divide --
  but a user who sums gas_supplied_mmscmd across pipeline_operations.csv
  double-counts it. The flag is present; naive aggregation does not honour it.

THE FIX, WHICH DOES NOT ALTER A SINGLE PUBLISHED VALUE
  Add `reporting_group_id`: the unit the REGULATOR actually reports on. A merged
  pair shares one group; every other pipeline is its own group. Then publish a
  deduplicated table with one row per group per month, in which each printed
  figure appears exactly once and is therefore safe to sum.

  pipeline_operations.csv keeps every row and every value it has today. Nothing
  is removed, divided or restated; one column is added and one derived table
  published beside it.

  node_throughput.csv already counts a merged figure once, so it is unaffected.

Usage:  python 24_build_reporting_groups.py <data_processed_dir> <out_dir>
"""
import csv, os, sys
from collections import defaultdict

DP, OUT = sys.argv[1], sys.argv[2]
po = list(csv.DictReader(open(os.path.join(DP, "pipeline_operations.csv"),
                              encoding="utf-8-sig", newline="")))
os.makedirs(OUT, exist_ok=True)

NUM = lambda v: (None if v in ("", "NA") else float(v))

# ---- group id: a merged pair shares the id built from both members, sorted so
#      the two rows of a pair always derive the same id independently.
def group_id(r):
    me = r["pipeline_id"]
    partner = r["merged_with_pipeline_id"]
    if r["is_merged_figure"] == "TRUE" and partner not in ("", "NA"):
        return "RG:" + "+".join(sorted((me, partner)))
    return "RG:" + me


for r in po:
    r["reporting_group_id"] = group_id(r)

with open(os.path.join(OUT, "pipeline_operations.csv"), "w",
          encoding="utf-8", newline="") as f:
    w = csv.DictWriter(f, fieldnames=list(po[0])); w.writeheader(); w.writerows(po)

# ---- deduplicated reporting-group table: one row per group per month
groups = defaultdict(list)
for r in po:
    groups[(r["month"], r["reporting_group_id"])].append(r)

out, inconsistent = [], []
for (month, gid), rs in sorted(groups.items()):
    members = sorted(r["pipeline_id"] for r in rs)
    # every member of a group must carry the same printed figure, or the group
    # is not what the regulator reported on and must not be collapsed
    vals = {r["gas_supplied_mmscmd"] for r in rs}
    if len(vals) > 1:
        inconsistent.append((month, gid, sorted(vals)))
        continue
    r0 = rs[0]
    out.append(dict(
        month=month,
        reporting_group_id=gid,
        n_pipelines_in_group=len(members),
        pipeline_ids=";".join(members),
        pipeline_names=";".join(sorted(r["pipeline_name_register"] for r in rs)),
        is_merged_reporting="TRUE" if len(members) > 1 else "FALSE",
        gas_supplied_mmscmd=r0["gas_supplied_mmscmd"],
        determined_capacity_mmscmd=r0["determined_capacity_mmscmd"],
        capacity_utilisation_pct=r0["capacity_utilisation_pct"],
        mis_section=r0["mis_section"],
        aggregation_note=("this row carries each printed MIS figure exactly once; "
                          "sum THIS table, not pipeline_operations.csv, when "
                          "aggregating gas supplied"),
        provenance_category="A, C"))

if inconsistent:
    print("INCOMPLETE -- members of a reporting group disagree on the printed figure:")
    for m, g, v in inconsistent:
        print(f"   {m} {g} {v}")
    raise SystemExit(1)

with open(os.path.join(OUT, "operations_reporting_groups.csv"), "w",
          encoding="utf-8", newline="") as f:
    w = csv.DictWriter(f, fieldnames=list(out[0])); w.writeheader(); w.writerows(out)

# ------------------------------------------------------------------- report
naive = sum(NUM(r["gas_supplied_mmscmd"]) for r in po
            if NUM(r["gas_supplied_mmscmd"]) is not None)
dedup = sum(NUM(r["gas_supplied_mmscmd"]) for r in out
            if NUM(r["gas_supplied_mmscmd"]) is not None)
merged_rows = [r for r in po if r["is_merged_figure"] == "TRUE"]
merged_groups = [r for r in out if r["is_merged_reporting"] == "TRUE"]

print(f"pipeline_operations.csv      {len(po)} rows, + reporting_group_id")
print(f"operations_reporting_groups  {len(out)} rows "
      f"({len(merged_groups)} merged, {len(out)-len(merged_groups)} single)")
print(f"\nmerged-figure rows in pipeline_operations.csv: {len(merged_rows)}")
for r in merged_rows:
    print(f"   {r['month']}  {r['pipeline_id']:<12} gas={r['gas_supplied_mmscmd']:>6}"
          f"  group={r['reporting_group_id']}")
print(f"\nsum of gas_supplied_mmscmd")
print(f"   over pipeline_operations.csv rows (naive)        {naive:>8.2f} MMSCMD")
print(f"   over operations_reporting_groups.csv (correct)   {dedup:>8.2f} MMSCMD")
print(f"   overstatement avoided                            {naive-dedup:>8.2f} MMSCMD"
      f"   ({(naive-dedup)/dedup*100:.1f}% of the correct total)")

# per-month, since the paper quotes monthly figures
print("\nby month")
for month in sorted({r["month"] for r in po}):
    a = sum(NUM(r["gas_supplied_mmscmd"]) for r in po
            if r["month"] == month and NUM(r["gas_supplied_mmscmd"]) is not None)
    b = sum(NUM(r["gas_supplied_mmscmd"]) for r in out
            if r["month"] == month and NUM(r["gas_supplied_mmscmd"]) is not None)
    print(f"   {month}   naive {a:>7.2f}   deduplicated {b:>7.2f}   difference {a-b:>6.2f}")
print(f"\nwritten to {OUT}")
