# -*- coding: utf-8 -*-
"""
34_build_table2a.py  --  REVISION R1: the operational-betweenness table.

WHY A TABLE AND NOT A THIRD SERIES ON FIGURE 2
  Figure 2 plots the 27 places with non-zero betweenness on the stated topology.
  Only 9 of those 27 have non-zero betweenness on the operational topology, so a
  third series would draw 18 points flat on zero. A reader reads a run of zeros
  as missing data, not as a finding, and the figure that currently answers one
  question clearly would answer two questions badly.

  The zeros ARE the finding, and they are better stated than plotted: of the 56
  places in the authorised network, only nine lie on a path between two others in
  the network that is actually operating.

  Figure 2 is therefore left alone -- it answers what missing COORDINATES do,
  which is a separate question from what under-construction PIPELINES do.

Usage:  python 34_build_table2a.py <data_processed> <out_dir>
"""
import csv, os, sys

DP, OUT = sys.argv[1], sys.argv[2]
nv = list(csv.DictReader(open(os.path.join(DP, "node_vulnerability.csv"),
                              encoding="utf-8-sig", newline="")))
os.makedirs(OUT, exist_ok=True)
F = lambda r, k: float(r[k])

for c in ("betweenness_stated", "betweenness_drawable", "betweenness_operational"):
    if c not in nv[0]:
        raise SystemExit(f"INCOMPLETE -- {c} missing; run 29_merge_operational_and_relabel.py first")

rows = []
for r in sorted(nv, key=lambda r: -F(r, "betweenness_operational")):
    if F(r, "betweenness_operational") <= 0:
        continue
    rows.append(dict(
        node_id=r["node_id"], node_name=r["node_name"],
        betweenness_stated=f"{F(r,'betweenness_stated'):.4f}",
        betweenness_drawable=f"{F(r,'betweenness_drawable'):.4f}",
        betweenness_operational=f"{F(r,'betweenness_operational'):.4f}",
        degree_operational=r["degree_operational"],
        is_articulation_operational=r["is_articulation_operational"],
        provenance_category="C"))

if not rows:
    raise SystemExit("INCOMPLETE -- no node has non-zero operational betweenness")

with open(os.path.join(OUT, "table2a_operational_betweenness.csv"), "w",
          encoding="utf-8", newline="") as f:
    w = csv.DictWriter(f, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)

n_all = len(nv)
n_fig2 = sum(1 for r in nv if F(r, "betweenness_stated") > 0)
n_inop = sum(1 for r in nv if r["in_operational_graph"] == "TRUE")
newcomers = [r for r in nv if F(r, "betweenness_operational") > 0 and F(r, "betweenness_stated") == 0]
if newcomers:
    raise SystemExit(f"INCOMPLETE -- {len(newcomers)} nodes have operational betweenness but "
                     "zero stated betweenness; Table 2a would omit them")

print(f"Table 2a -- {len(rows)} places with non-zero betweenness on the operational topology\n")
print(f"   {'place':<16}{'stated':>10}{'drawable':>11}{'operational':>14}{'deg':>5}")
for r in rows:
    print(f"   {r['node_name']:<16}{r['betweenness_stated']:>10}"
          f"{r['betweenness_drawable']:>11}{r['betweenness_operational']:>14}"
          f"{r['degree_operational']:>5}")
print(f"\n   places in the network                        {n_all}")
print(f"   places with any operational edge             {n_inop}")
print(f"   places with non-zero operational betweenness {len(rows)}")
print(f"   places in Figure 2 (non-zero stated)         {n_fig2}")
print(f"   -> a third Figure 2 series would be zero for {n_fig2-len(rows)} of {n_fig2} rows")
