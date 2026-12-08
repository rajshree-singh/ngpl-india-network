# -*- coding: utf-8 -*-
"""
29_merge_operational_and_relabel.py  --  REVISION R1, reviewers 4.5 and 7.3,
                                         and the merge of the operational graph.

TWO JOBS

1. MERGE the operational topology into node_vulnerability.csv.
   The file's own design is "every metric reported for each graph". v3.0.0 had
   two graphs; there are now three. Keeping the operational columns in a
   separate file would duplicate node_id and node_name and leave a user joining
   two files to compare three graphs. They are merged.

2. RELABEL metric_certainty, which two reviewers object to and are right about.

   > R4.5: "Agreement between the full and drawable graphs does not establish
   >  that a metric is 'certain.' Both retain assumptions about connectivity and
   >  omitted routes. Please use labels specific to coordinate-missingness
   >  sensitivity and distinguish this analysis from physical network
   >  vulnerability."
   > R7.3: "Labelling 27 nodes as certain is potentially misleading... A
   >  terminology such as stable under coordinate missingness would more
   >  appropriately describe this classification."

   The published column says `certain` when the stated and drawable graphs agree
   about a node. Both graphs are built from the same incomplete source and both
   carry the same unverified interconnection assumption, so agreement between
   them says nothing about physical accuracy. It says only that the five missing
   coordinates do not move this node's numbers.

   The column is therefore renamed `stability_under_coordinate_missingness`,
   taking the values `stable` and `unstable`, and its wording no longer uses
   the word certain at all. NO NODE CHANGES SIDE: the 27/29 split is identical,
   because the underlying test is unchanged. Only the claim made about it is.

Usage:  python 29_merge_operational_and_relabel.py <data_processed> <out_dir>
"""
import csv, os, sys

DP, OUT = sys.argv[1], sys.argv[2]
R = lambda d, n: list(csv.DictReader(open(os.path.join(d, n), encoding="utf-8-sig", newline="")))

nv = R(DP, "node_vulnerability.csv")
op = {r["node_id"]: r for r in R(OUT, "node_vulnerability_operational.csv")}
os.makedirs(OUT, exist_ok=True)

if len(nv) != len(op):
    raise SystemExit(f"INCOMPLETE -- {len(nv)} nodes published, {len(op)} operational rows")

STABLE = "stable -- the five missing coordinates do not move this node's measures"
UNSTABLE = ("unstable -- this node's measures differ between the topology the "
            "register states and the topology that can be drawn; the difference "
            "is caused by missing coordinates, not by the physical network")

OP_COLS = ["degree_operational", "betweenness_operational", "is_articulation_operational",
           "components_after_removal_operational",
           "largest_component_after_removal_operational",
           "pairs_lost_on_removal_operational", "rank_betweenness_operational",
           "in_operational_graph"]

out, moved, n_stable = [], 0, 0
for r in nv:
    o = op[r["node_id"]]
    new = {}
    for k, v in r.items():
        if k == "metric_certainty":
            was_certain = v.strip().lower().startswith("certain")
            new["stability_under_coordinate_missingness"] = STABLE if was_certain else UNSTABLE
            n_stable += was_certain
            moved += 1
        else:
            new[k] = v
    for c in OP_COLS:
        new[c] = o[c]
    out.append(new)

if moved != len(nv):
    raise SystemExit("INCOMPLETE -- metric_certainty not present on every row")

# the relabel must not change which side any node falls on
pub_certain = sum(1 for r in nv if r["metric_certainty"].strip().lower().startswith("certain"))
if n_stable != pub_certain:
    raise SystemExit(f"INCOMPLETE -- relabel moved nodes: {n_stable} stable vs "
                     f"{pub_certain} published certain")

with open(os.path.join(OUT, "node_vulnerability.csv"), "w", encoding="utf-8", newline="") as f:
    w = csv.DictWriter(f, fieldnames=list(out[0])); w.writeheader(); w.writerows(out)

print("node_vulnerability.csv rebuilt")
print(f"   rows {len(out)}   columns {len(nv[0])} -> {len(out[0])}")
print(f"   metric_certainty -> stability_under_coordinate_missingness")
print(f"   stable {n_stable}   unstable {len(out)-n_stable}   "
      f"(published certain/uncertain was {pub_certain}/{len(nv)-pub_certain} -- unchanged)")
print(f"   added {len(OP_COLS)} operational columns")
inop = sum(1 for r in out if r["in_operational_graph"] == "TRUE")
print(f"   nodes present in the operational graph: {inop} of {len(out)}")
print(f"\n   the word 'certain' now appears in the file: "
      f"{any('certain' in str(v).lower() for r in out for v in r.values())}")
