# -*- coding: utf-8 -*-
"""
22_build_operational_topology.py  --  REVISION R1, reviewers 4.2 and 7.1.

WHY THIS EXISTS
  v3.0.0 reports two graphs, `stated` (47 edges) and `drawable` (39 edges).
  Both mix pipelines that are in service with pipelines still being built, so
  both describe the network India has AUTHORISED, not the one it is OPERATING.
  Reviewer 4 (point 2) and Reviewer 7 (point 1) both ask for the operational
  subset to be reported separately, because connectivity, redundancy and bridge
  counts computed over future infrastructure say nothing about present-day
  resilience.

  This script adds a third graph, `operational`, over the edges whose pipeline
  carries status == "Operational" in pipeline_master.csv. It keeps all 56 nodes,
  exactly as the other two graphs do, so the three are directly comparable and
  the fragmentation that the under-construction pipelines are currently hiding
  becomes visible rather than being averaged away.

SELF-CHECK BEFORE ANY NEW NUMBER IS BELIEVED
  The algorithms below are re-implementations. Before reporting anything about
  the operational graph, the script recomputes the TWO PUBLISHED graphs and
  requires every value to match data_processed/network_summary.csv exactly.
  If any published value fails to reproduce, the script reports INCOMPLETE and
  exits non-zero: a new number computed by code that cannot reproduce the old
  ones is worthless.

EVERYTHING WRITTEN HERE IS CATEGORY C.
  Nothing here is stated by the register. `status` is Category A; every graph
  measure derived from it is C.

Usage:  python 22_build_operational_topology.py <data_processed_dir> <out_dir>
"""
import csv, os, sys
from collections import deque

DP, OUT = sys.argv[1], sys.argv[2]
R = lambda n: list(csv.DictReader(open(os.path.join(DP, n), encoding="utf-8-sig", newline="")))

edges = R("pipeline_edges.csv")
nodes = R("pipeline_nodes.csv")
master = R("pipeline_master.csv")
published = R("network_summary.csv")

NODES = [n["node_id"] for n in nodes]
NAME = {n["node_id"]: n["node_name"] for n in nodes}
STATUS = {m["pipeline_id"]: m["status"] for m in master}

INTERCONNECTION = ("two pipelines naming the same place are treated as "
                   "connected there; the register does not state physical "
                   "interconnection")


def build(pairs):
    adj = {n: set() for n in NODES}
    for a, b in pairs:
        if a != b:
            adj[a].add(b); adj[b].add(a)
    return adj


def components(adj, skip=None):
    seen, comps = set(), []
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
        comps.append(cur)
    return comps


def pair_count(comps):
    return sum(len(c) * (len(c) - 1) // 2 for c in comps)


def articulation_points(adj):
    disc, low, parent, ap = {}, {}, {}, set()
    timer = [0]
    for root in adj:
        if root in disc:
            continue
        stack = [(root, iter(sorted(adj[root])))]
        disc[root] = low[root] = timer[0]; timer[0] += 1
        parent[root] = None
        root_children = 0
        while stack:
            u, it = stack[-1]
            advanced = False
            for v in it:
                if v not in disc:
                    parent[v] = u
                    disc[v] = low[v] = timer[0]; timer[0] += 1
                    if u == root:
                        root_children += 1
                    stack.append((v, iter(sorted(adj[v]))))
                    advanced = True
                    break
                elif v != parent[u]:
                    low[u] = min(low[u], disc[v])
            if not advanced:
                stack.pop()
                if stack:
                    p = stack[-1][0]
                    low[p] = min(low[p], low[u])
                    if parent[p] is not None and low[u] >= disc[p]:
                        ap.add(p)
        if root_children > 1:
            ap.add(root)
    return ap


def bridges(adj):
    adj = {k: set(v) for k, v in adj.items()}
    base = len(components(adj))
    out = set()
    for u in list(adj):
        for v in list(adj[u]):
            if u >= v:
                continue
            adj[u].discard(v); adj[v].discard(u)
            if len(components(adj)) > base:
                out.add((u, v))
            adj[u].add(v); adj[v].add(u)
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


# ------------------------------------------------------------ the three graphs
E_STATED = [(e["from_node_id"], e["to_node_id"]) for e in edges]
E_DRAWABLE = [(e["from_node_id"], e["to_node_id"])
              for e in edges if e["geometry_available"] == "TRUE"]
E_OPERATIONAL = [(e["from_node_id"], e["to_node_id"])
                 for e in edges if STATUS.get(e["pipeline_id"], "") == "Operational"]

GRAPHS = {"stated": E_STATED, "drawable": E_DRAWABLE, "operational": E_OPERATIONAL}
DEFN = {
    "stated": "all edges the register's pipeline names imply",
    "drawable": "only edges whose endpoints both have coordinates",
    "operational": ("only edges belonging to pipelines the register records as "
                    "Operational; under-construction pipelines excluded"),
}

M = {}
for g, pairs in GRAPHS.items():
    adj = build(pairs)
    comps = components(adj)
    M[g] = dict(adj=adj, n_edges=len(pairs), n_comp=len(comps),
                largest=max((len(c) for c in comps), default=0),
                pairs=pair_count(comps),
                ap=articulation_points(adj), br=bridges(adj),
                bc=betweenness(adj),
                deg={n: len(adj[n]) for n in NODES})

# ------------------------------- SELF-CHECK: reproduce the published two graphs
print("SELF-CHECK -- reproducing the published graphs before trusting the new one")
pub = {p["graph"]: p for p in published}
fail = []
for g in ("stated", "drawable"):
    if g not in pub:
        raise SystemExit(f"INCOMPLETE -- network_summary.csv has no row for '{g}'")
    want, got = pub[g], M[g]
    for col, val in (("n_nodes", len(NODES)), ("n_edges", got["n_edges"]),
                     ("n_components", got["n_comp"]), ("largest_component", got["largest"]),
                     ("reachable_pairs", got["pairs"]),
                     ("n_articulation_points", len(got["ap"])),
                     ("n_bridges", len(got["br"])),
                     ("mean_degree", round(2 * got["n_edges"] / len(NODES), 3))):
        exp = want[col]
        ok = (f"{val}" == exp) or (abs(float(val) - float(exp)) < 1e-9)
        print(f"   {g:<12} {col:<24} published {exp:>6}  recomputed {val!s:>6}  {'ok' if ok else 'MISMATCH'}")
        if not ok:
            fail.append(f"{g}.{col}: published {exp}, recomputed {val}")
if fail:
    print("\nINCOMPLETE -- this code cannot reproduce the published numbers:")
    for f in fail:
        print("   ", f)
    raise SystemExit(1)
print("   all published values reproduced exactly\n")

# ----------------------------------------------------------------- the outputs
os.makedirs(OUT, exist_ok=True)

rows = []
for g in ("stated", "drawable", "operational"):
    m = M[g]
    rows.append(dict(
        graph=g, definition=DEFN[g], n_nodes=len(NODES), n_edges=m["n_edges"],
        n_components=m["n_comp"], largest_component=m["largest"],
        reachable_pairs=m["pairs"], n_articulation_points=len(m["ap"]),
        n_bridges=len(m["br"]),
        mean_degree=round(2 * m["n_edges"] / len(NODES), 3),
        provenance_category="C"))
with open(os.path.join(OUT, "network_summary.csv"), "w", encoding="utf-8", newline="") as f:
    w = csv.DictWriter(f, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)

# per-node operational columns, to be merged into node_vulnerability.csv
nrows = []
m = M["operational"]
base = components(m["adj"])
for n in NODES:
    after = components(m["adj"], skip=n)
    own = next((c for c in base if n in c), [])
    nrows.append(dict(
        node_id=n, node_name=NAME[n],
        degree_operational=m["deg"][n],
        betweenness_operational=round(m["bc"][n], 6),
        is_articulation_operational="TRUE" if n in m["ap"] else "FALSE",
        components_after_removal_operational=len(after),
        largest_component_after_removal_operational=max((len(c) for c in after), default=0),
        pairs_lost_on_removal_operational=(m["pairs"] - pair_count(after)
                                           - max(len(own) - 1, 0)),
        in_operational_graph="TRUE" if m["deg"][n] > 0 else "FALSE",
        interconnection_basis=INTERCONNECTION,
        provenance_category="C"))
order = sorted(nrows, key=lambda r: (-r["betweenness_operational"], r["node_name"]))
for i, r in enumerate(order, 1):
    r["rank_betweenness_operational"] = i
with open(os.path.join(OUT, "node_vulnerability_operational.csv"), "w",
          encoding="utf-8", newline="") as f:
    w = csv.DictWriter(f, fieldnames=list(order[0])); w.writeheader(); w.writerows(order)

# ----------------------------------------------------------------------- report
print("TABLE 2, extended to three graphs")
hdr = ["measure", "stated", "drawable", "operational"]
keys = [("Nodes", "n_nodes"), ("Edges", "n_edges"), ("Connected components", "n_components"),
        ("Largest component (nodes)", "largest_component"),
        ("Reachable node pairs", "reachable_pairs"),
        ("Articulation points", "n_articulation_points"), ("Bridges", "n_bridges"),
        ("Mean degree", "mean_degree")]
byg = {r["graph"]: r for r in rows}
print(f"   {hdr[0]:<28}{hdr[1]:>10}{hdr[2]:>11}{hdr[3]:>13}")
for label, k in keys:
    print(f"   {label:<28}{byg['stated'][k]!s:>10}{byg['drawable'][k]!s:>11}{byg['operational'][k]!s:>13}")
iso = sum(1 for r in nrows if r["in_operational_graph"] == "FALSE")
print(f"\n   nodes with no operational edge: {iso} of {len(NODES)}")
print(f"\nwritten to {OUT}")
