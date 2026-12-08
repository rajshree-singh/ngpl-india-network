# -*- coding: utf-8 -*-
"""
35_nonlinear_exclusion_test.py  --  REVISION R1, reviewer 7.9.

THE REQUEST
  "The assumption that consecutive names represent connected pipeline segments is
   particularly questionable for the merged and branching pipeline authorisations
   explicitly identified in this section. The authors should document how these
   non-linear configurations are represented and assess whether excluding their
   uncertain connections materially changes the published network measures."

  That is a request for a TEST, not a description. This runs it.

WHICH PIPELINES
  Three, not the two the manuscript names. pipeline_topology.csv records a
  topology_note saying the printed order is not a single traversal for:
    17.03.NGPL  a merged authorisation (HVJ + GREP + DVPL/VDPL); 'Vijaipur'
                appears twice in the name and is kept once
    17.20.NGPL  a known branching line; the printed order is not a path
    17.11.NGPL  states two segments (Dahej-Vijaipur, Vijaipur-Dadri) and shares
                its length and capacity cell with 17.03
  The manuscript names only the first two. 17.11 has the same defect and is
  included here; the revision should name all three.

WHAT IS EXCLUDED
  Every edge derived from that pipeline's printed route-point order. The nodes
  stay: a place does not cease to exist because one pipeline's traversal is
  uncertain. Only the inferred adjacency goes.

HOW TO READ THE RESULT
  Removing edges can only break a graph up, so components can only rise and
  reachable pairs can only fall. The question is by how much, and whether the
  node RANKING survives -- a published centrality ranking that reorders when an
  uncertain assumption is dropped is not a finding, it is an artefact.

Usage:  python 35_nonlinear_exclusion_test.py <data_processed> <out_dir>
"""
import csv, os, sys
from collections import deque

DP, OUT = sys.argv[1], sys.argv[2]
R = lambda n: list(csv.DictReader(open(os.path.join(DP, n), encoding="utf-8-sig", newline="")))
edges, nodes, topo = R("pipeline_edges.csv"), R("pipeline_nodes.csv"), R("pipeline_topology.csv")
published = R("network_summary.csv")
os.makedirs(OUT, exist_ok=True)

NODES = [n["node_id"] for n in nodes]
NAME = {n["node_id"]: n["node_name"] for n in nodes}

# recover the flagged set from the data rather than hard-coding it
FLAG = [t["pipeline_id"] for t in topo
        if "not a single path" in t["topology_note"].lower()
        or "not a simple path" in t["topology_note"].lower()
        or "not a single traversal" in t["topology_note"].lower()
        or "two segments" in t["topology_note"].lower()]
if not FLAG:
    raise SystemExit("INCOMPLETE -- no pipeline carries a non-linear topology_note; "
                     "the test cannot select its own subjects")


def build(es):
    adj = {n: set() for n in NODES}
    for e in es:
        a, b = e["from_node_id"], e["to_node_id"]
        if a != b:
            adj[a].add(b); adj[b].add(a)
    return adj


def components(adj, skip=None):
    seen, out = set(), []
    for s in adj:
        if s in seen or s == skip:
            continue
        q, cur = deque([s]), []
        seen.add(s)
        while q:
            u = q.popleft(); cur.append(u)
            for v in adj[u]:
                if v not in seen and v != skip:
                    seen.add(v); q.append(v)
        out.append(cur)
    return out


def betweenness(adj):
    bc = {n: 0.0 for n in adj}
    for s in adj:
        stack, preds, sigma = [], {n: [] for n in adj}, {n: 0.0 for n in adj}
        dist = {n: -1 for n in adj}
        sigma[s], dist[s] = 1.0, 0
        q = deque([s])
        while q:
            u = q.popleft(); stack.append(u)
            for v in sorted(adj[u]):
                if dist[v] < 0:
                    dist[v] = dist[u] + 1; q.append(v)
                if dist[v] == dist[u] + 1:
                    sigma[v] += sigma[u]; preds[v].append(u)
        delta = {n: 0.0 for n in adj}
        while stack:
            w = stack.pop()
            for u in preds[w]:
                delta[u] += (sigma[u] / sigma[w]) * (1 + delta[w])
            if w != s:
                bc[w] += delta[w]
    n = len(adj)
    norm = 1.0 / ((n - 1) * (n - 2)) if n > 2 else 1.0
    return {k: v * norm for k, v in bc.items()}


def ranks(bc):
    order = sorted(NODES, key=lambda n: (-bc[n], NAME[n]))
    return {n: i + 1 for i, n in enumerate(order)}


def spearman(a, b, keys):
    n = len(keys)
    d2 = sum((a[k] - b[k]) ** 2 for k in keys)
    return 1 - 6 * d2 / (n * (n * n - 1))


def measure(es, label, excluded):
    adj = build(es)
    comps = components(adj)
    bc = betweenness(adj)
    return dict(scenario=label, pipelines_excluded=excluded, n_edges=len(es),
                n_components=len(comps),
                largest_component=max((len(c) for c in comps), default=0),
                reachable_pairs=sum(len(c) * (len(c) - 1) // 2 for c in comps),
                _bc=bc, _rk=ranks(bc))


base = measure(edges, "published", "none")

# ------- the published graph must reproduce before any comparison is believed
pub = {p["graph"]: p for p in published}["stated"]
for col, got in (("n_edges", base["n_edges"]), ("n_components", base["n_components"]),
                 ("largest_component", base["largest_component"]),
                 ("reachable_pairs", base["reachable_pairs"])):
    if str(got) != pub[col]:
        raise SystemExit(f"INCOMPLETE -- cannot reproduce published {col}: "
                         f"{got} vs {pub[col]}")

scen = [base]
for p in FLAG:
    scen.append(measure([e for e in edges if e["pipeline_id"] != p],
                        f"without {p}", p))
scen.append(measure([e for e in edges if e["pipeline_id"] not in FLAG],
                    "without all flagged", ";".join(FLAG)))

# betweenness is comparable only over the nodes that still carry one
rows = []
for s in scen:
    rho = spearman(base["_rk"], s["_rk"], NODES)
    moved = sum(1 for n in NODES if base["_rk"][n] != s["_rk"][n])
    top10 = [n for n in NODES if base["_rk"][n] <= 10]
    kept = sum(1 for n in top10 if s["_rk"][n] <= 10)
    rows.append(dict(
        scenario=s["scenario"], pipelines_excluded=s["pipelines_excluded"],
        n_edges=s["n_edges"], n_components=s["n_components"],
        largest_component=s["largest_component"], reachable_pairs=s["reachable_pairs"],
        edges_removed=base["n_edges"] - s["n_edges"],
        reachable_pairs_lost=base["reachable_pairs"] - s["reachable_pairs"],
        reachable_pairs_lost_pct=f"{(base['reachable_pairs']-s['reachable_pairs'])/base['reachable_pairs']*100:.1f}",
        spearman_rank_vs_published=f"{rho:.4f}",
        nodes_whose_rank_moved=moved,
        top10_retained=f"{kept}/10",
        provenance_category="C"))

with open(os.path.join(OUT, "nonlinear_exclusion_test.csv"), "w",
          encoding="utf-8", newline="") as f:
    w = csv.DictWriter(f, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)

print("NON-LINEAR AUTHORISATION EXCLUSION TEST  (reviewer 7.9)\n")
print(f"   pipelines carrying a non-linear topology_note: {', '.join(FLAG)}")
print(f"   (the manuscript names only 17.03 and 17.20)\n")
hdr = f"   {'scenario':<26}{'edges':>7}{'comps':>7}{'largest':>9}{'pairs':>8}{'lost%':>8}{'rank rho':>10}{'moved':>7}{'top10':>8}"
print(hdr); print("   " + "-" * (len(hdr) - 3))
for r in rows:
    print(f"   {r['scenario']:<26}{r['n_edges']:>7}{r['n_components']:>7}"
          f"{r['largest_component']:>9}{r['reachable_pairs']:>8}"
          f"{r['reachable_pairs_lost_pct']:>8}{r['spearman_rank_vs_published']:>10}"
          f"{r['nodes_whose_rank_moved']:>7}{r['top10_retained']:>8}")
print(f"\nwritten to {OUT}")
