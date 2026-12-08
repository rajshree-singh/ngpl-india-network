# -*- coding: utf-8 -*-
"""
20_build_throughput.py -- put the regulator's flow figures onto the network, and
                          ask whether the shape of the network predicts its use.

WHAT IS AND IS NOT CLAIMED
  The MIS reports gas supplied PER PIPELINE, for a month. It does not report
  flow per segment. So a pipeline's reported supply is attached to each of its edges
  as a PIPELINE-LEVEL ATTRIBUTE INHERITED BY ITS EDGES -- never as the flow in
  that segment, which nobody has published. A node's incident gas supply is the sum
  over the distinct pipelines meeting at it; a pipeline is counted once at a
  node however many of its edges touch it.

WHY NOT WEIGHTED BETWEENNESS
  In NetworkX an edge weight is a DISTANCE: a larger weight makes a path less
  attractive. Feeding incident supply in as a weight would therefore treat the
  busiest pipelines as the most costly to traverse, which is the opposite of
  what a reader would assume. Rather than invert the figures and hope the
  reader follows, this script keeps the published unweighted betweenness and
  puts incident supply beside it as a second, independent ranking. The question --
  do the two agree? -- is then answered by rank correlation, the same way
  16_missing_node_sensitivity.py compares rankings.

  Spearman rho and Kendall tau-b are computed over the nodes that have a
  supply figure. A node whose pipelines have no flow data gets NA, never 0:
  no data is not no gas.

Outputs
  node_incident_gas_supply.csv   per node per month: incident gas supply, betweenness, both ranks
  centrality_vs_incident_supply.csv  the rank agreement, per month
"""
import csv, os, sys
from collections import defaultdict
from scipy.stats import spearmanr, kendalltau

OPS, DP, OUT = sys.argv[1], sys.argv[2], sys.argv[3]

R = lambda n: list(csv.DictReader(open(os.path.join(DP, n), encoding="utf-8", newline="")))
edges = R("pipeline_edges.csv")
nodes = R("pipeline_nodes.csv")
vuln = {r["node_id"]: r for r in R("node_vulnerability.csv")}
ops = list(csv.DictReader(open(OPS, encoding="utf-8", newline="")))

name = {n["node_id"]: n["node_name"] for n in nodes}

# pipelines meeting at each node (distinct, so a pipeline counts once per node)
pipes_at = defaultdict(set)
for e in edges:
    pipes_at[e["from_node_id"]].add(e["pipeline_id"])
    pipes_at[e["to_node_id"]].add(e["pipeline_id"])

months = sorted({o["month"] for o in ops})
rows, summary = [], []

for month in months:
    supplied = {}
    for o in ops:
        if o["month"] != month:
            continue
        v = o["gas_supplied_mmscmd"]
        if v != "NA":
            # a merged figure covers two pipelines; it is recorded against both,
            # so count it ONCE at a node even if both pipelines meet there
            supplied[o["pipeline_id"]] = (float(v), o["is_merged_figure"] == "TRUE",
                                          o["merged_with_pipeline_id"])

    for nid in sorted(name):
        ps = pipes_at.get(nid, set())
        seen_merged, total, have, miss = set(), 0.0, [], []
        for p in sorted(ps):
            if p not in supplied:
                miss.append(p); continue
            val, merged, partner = supplied[p]
            if merged:
                key = tuple(sorted([p, partner]))
                if key in seen_merged:
                    continue          # already counted this shared figure here
                seen_merged.add(key)
            total += val
            have.append(p)
        b = vuln[nid]["betweenness_stated"]
        rows.append({
            "month": month, "node_id": nid, "node_name": name[nid],
            "degree_stated": vuln[nid]["degree_stated"],
            "betweenness_stated": b,
            "pipelines_at_node": ";".join(sorted(ps)) or "NA",
            "pipelines_with_flow_data": ";".join(have) or "NA",
            "pipelines_without_flow_data": ";".join(miss) or "NA",
            "incident_pipeline_gas_supply_mmscmd": f"{total:.2f}" if have else "NA",
            "aggregation_basis": ("sum over distinct pipelines meeting here; a figure "
                                 "the MIS prints for a merged pair is counted once"),
            "provenance_category": "C",
        })

    # rank agreement, over nodes that have both numbers
    sub = [r for r in rows if r["month"] == month and r["incident_pipeline_gas_supply_mmscmd"] != "NA"]
    x = [float(r["betweenness_stated"]) for r in sub]
    y = [float(r["incident_pipeline_gas_supply_mmscmd"]) for r in sub]
    if len(sub) > 2:
        # Indexing works on every SciPy version; the named attribute form
        # needs SciPy 1.9 or newer.
        rho = spearmanr(x, y)[0]
        tau = kendalltau(x, y, variant="b")[0]
        topb = {r["node_id"] for r in sorted(sub, key=lambda r: -float(r["betweenness_stated"]))[:5]}
        topt = {r["node_id"] for r in sorted(sub, key=lambda r: -float(r["incident_pipeline_gas_supply_mmscmd"]))[:5]}
        summary.append({"month": month, "n_nodes_compared": len(sub),
                        "spearman_rho": f"{rho:.4f}", "kendall_tau_b": f"{tau:.4f}",
                        "top5_shared": len(topb & topt),
                        "top5_by_betweenness": ";".join(sorted(name[i] for i in topb)),
                        "top5_by_incident_supply": ";".join(sorted(name[i] for i in topt)),
                        "provenance_category": "C"})

os.makedirs(OUT, exist_ok=True)
with open(os.path.join(OUT, "node_incident_gas_supply.csv"), "w", encoding="utf-8", newline="") as f:
    w = csv.DictWriter(f, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)
with open(os.path.join(OUT, "centrality_vs_incident_supply.csv"), "w", encoding="utf-8", newline="") as f:
    w = csv.DictWriter(f, fieldnames=list(summary[0])); w.writeheader(); w.writerows(summary)

print(f"node_incident_gas_supply.csv: {len(rows)} rows ({len(months)} months x {len(name)} nodes)")
for s in summary:
    print(f"\n  {s['month']}: {s['n_nodes_compared']} nodes have both a betweenness and an incident supply")
    print(f"    Spearman rho {s['spearman_rho']}   Kendall tau-b {s['kendall_tau_b']}"
          f"   top-5 overlap {s['top5_shared']}/5")
    print(f"    most central:     {s['top5_by_betweenness']}")
    print(f"    highest incident supply: {s['top5_by_incident_supply']}")
