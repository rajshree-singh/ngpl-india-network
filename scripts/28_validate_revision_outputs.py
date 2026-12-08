# -*- coding: utf-8 -*-
"""
28_validate_revision_outputs.py  --  gate the R1 revision outputs.

Eight check groups. A group that cannot run reports INCOMPLETE and the script
exits non-zero; it is never reported as passed.

  V1  network_summary.csv still reproduces the two PUBLISHED graphs exactly
  V2  the operational graph is a strict subgraph of the stated graph
  V3  Table 3 partitions all 56 route points and agrees with the geocoding record
  V4  Table 3a accounts for every route point without a coordinate
  V5  reporting groups carry each printed MIS figure exactly once
  V6  the utilisation summary agrees with the per-row file it summarises
  V7  register-change subtotals close arithmetically
  V8  every output file carries a provenance_category column
  V9  the graph is simple, and pairs-lost counts surviving nodes only
  V10 all three published graphs recomputed from the edge list

--mutate corrupts copies of the outputs and requires every corruption to be
rejected. Ten mutations, one per failure mode the groups are meant to catch.

Usage:
  python 28_validate_revision_outputs.py <out_dir> <published_data_processed>
  python 28_validate_revision_outputs.py <out_dir> <published_data_processed> --mutate
"""
import csv, os, shutil, sys, tempfile

OUT, DP = sys.argv[1], sys.argv[2]
MUTATE = "--mutate" in sys.argv
R = lambda d, n: list(csv.DictReader(open(os.path.join(d, n), encoding="utf-8-sig", newline="")))


def audit(out, dp):
    fail, ran = [], {}

    def check(g, cond, msg):
        ran[g] = ran.get(g, 0) + 1
        if not cond:
            fail.append(f"{g}: {msg}")

    ns = R(out, "network_summary.csv")
    pub = {p["graph"]: p for p in R(dp, "network_summary.csv")}
    t3 = R(out, "table3_geocoding_outcome.csv")
    t3a = R(out, "table3a_unresolved_reasons.csv")
    rg = R(out, "operations_reporting_groups.csv")
    po = R(out, "pipeline_operations.csv")
    us = R(out, "operations_utilisation_summary.csv")[0]
    uc = R(out, "operations_utilisation_check.csv")
    sub = R(out, "register_subtotal_movements.csv")
    gr = R(dp, "node_geocode_review.csv")
    edges = R(dp, "pipeline_edges.csv")
    master = R(dp, "pipeline_master.csv")

    byg = {r["graph"]: r for r in ns}

    # V1 -- published graphs must still reproduce
    for g in ("stated", "drawable"):
        check("V1", g in byg, f"{g} row missing from network_summary.csv")
        if g in byg:
            for col in ("n_nodes", "n_edges", "n_components", "largest_component",
                        "reachable_pairs", "n_articulation_points", "n_bridges",
                        "mean_degree"):
                check("V1", byg[g][col] == pub[g][col],
                      f"{g}.{col}: {byg[g][col]} != published {pub[g][col]}")

    # V2 -- operational must be a strict subgraph of stated
    check("V2", "operational" in byg, "no operational row")
    if "operational" in byg:
        st = {m["pipeline_id"]: m["status"] for m in master}
        n_op = sum(1 for e in edges if st.get(e["pipeline_id"]) == "Operational")
        check("V2", int(byg["operational"]["n_edges"]) == n_op,
              f"operational edges {byg['operational']['n_edges']} != {n_op} recomputed")
        check("V2", int(byg["operational"]["n_edges"]) < int(byg["stated"]["n_edges"]),
              "operational graph is not a strict subgraph of stated")
        check("V2", int(byg["operational"]["n_components"]) >= int(byg["stated"]["n_components"]),
              "removing edges cannot reduce the component count")
        check("V2", int(byg["operational"]["reachable_pairs"]) <= int(byg["stated"]["reachable_pairs"]),
              "removing edges cannot raise reachable pairs")

    # V3 -- Table 3 partitions all 56 and matches the geocoding record
    body = [r for r in t3 if r["candidate_entries_in_permitted_states"] != "Total"]
    tot = [r for r in t3 if r["candidate_entries_in_permitted_states"] == "Total"]
    check("V3", len(tot) == 1, "Table 3 has no single Total row")
    check("V3", sum(int(r["route_points"]) for r in body) == len(gr),
          f"bands sum to {sum(int(r['route_points']) for r in body)}, geocoding record has {len(gr)}")
    if tot:
        check("V3", int(tot[0]["route_points"]) == len(gr), "Total route_points wrong")
        res = sum(1 for r in gr if r["coordinate_status"] == "resolved")
        check("V3", int(tot[0]["coordinate_assigned"]) == res,
              f"Total assigned {tot[0]['coordinate_assigned']} != {res} resolved in the record")
        check("V3", sum(int(r["coordinate_assigned"]) for r in body) == res,
              "band assigned counts do not sum to the resolved count")
        check("V3", int(tot[0]["disagreements_over_25km"]) == 0,
              "a disagreement over the 25 km threshold is reported as accepted")

    # V4 -- Table 3a accounts for every route point without a coordinate
    noc = [r for r in gr if r["coordinate_status"] != "resolved"]
    check("V4", len(t3a) == len(noc),
          f"Table 3a has {len(t3a)} rows, {len(noc)} route points lack a coordinate")
    check("V4", sorted(r["node_name"] for r in t3a) == sorted(r["node_name"] for r in noc),
          "Table 3a node names do not match the geocoding record")
    for r in t3a:
        check("V4", r["obstacle_kind"].strip() != "", f"{r['node_name']}: no obstacle kind")

    # V5 -- reporting groups carry each printed figure exactly once
    num = lambda v: (None if v in ("", "NA") else float(v))
    naive = sum(num(r["gas_supplied_mmscmd"]) for r in po if num(r["gas_supplied_mmscmd"]) is not None)
    dedup = sum(num(r["gas_supplied_mmscmd"]) for r in rg if num(r["gas_supplied_mmscmd"]) is not None)
    merged = [r for r in po if r["is_merged_figure"] == "TRUE"]
    expect = sum(num(r["gas_supplied_mmscmd"]) for r in merged
                 if num(r["gas_supplied_mmscmd"]) is not None) / 2
    check("V5", abs((naive - dedup) - expect) < 1e-6,
          f"deduplication removed {naive-dedup:.2f}, merged rows imply {expect:.2f}")
    check("V5", len(rg) == len(po) - len(merged) // 2,
          f"group rows {len(rg)} inconsistent with {len(po)} rows and {len(merged)} merged")
    for r in po:
        check("V5", r.get("reporting_group_id", "").startswith("RG:"),
              f"{r['pipeline_id']}: missing reporting_group_id")
    # Every group's figures must equal its members' figures EXACTLY, as strings,
    # so that an NA cannot become a 0. Comparing sums would miss that: adding
    # 0.0 leaves a total unchanged. The mutation self-test caught this gap.
    bykey = {}
    for r in po:
        bykey.setdefault((r["month"], r["reporting_group_id"]), []).append(r)
    for g in rg:
        mem = bykey.get((g["month"], g["reporting_group_id"]), [])
        check("V5", bool(mem),
              f"{g['reporting_group_id']} {g['month']}: no member rows in pipeline_operations.csv")
        if mem:
            for col in ("gas_supplied_mmscmd", "determined_capacity_mmscmd",
                        "capacity_utilisation_pct"):
                vals = {m[col] for m in mem}
                check("V5", len(vals) == 1,
                      f"{g['reporting_group_id']} {g['month']} {col}: members disagree {sorted(vals)}")
                check("V5", g[col] == mem[0][col],
                      f"{g['reporting_group_id']} {g['month']} {col}: group '{g[col]}' "
                      f"!= member '{mem[0][col]}' (an NA must never become a 0)")

    # V6 -- utilisation summary must agree with its own per-row file
    passed = sum(1 for r in uc if r["outcome"] == "passed")
    notck = sum(1 for r in uc if r["outcome"] == "not_checked")
    failed = sum(1 for r in uc if r["outcome"] == "failed")
    check("V6", int(us["records_passed"]) == passed, "summary passed count disagrees")
    check("V6", int(us["records_not_checked"]) == notck, "summary not-checked count disagrees")
    check("V6", int(us["records_failed"]) == failed, "summary failed count disagrees")
    check("V6", passed + notck + failed == len(uc), "outcomes do not account for every row")
    rs = [float(r["residual_pct_points"]) for r in uc if r["residual_pct_points"] != "NA"]
    check("V6", abs(max(rs) - float(us["residual_max_pct_points"])) < 1e-9,
          "summary max residual disagrees with the rows")
    check("V6", all(x <= float(us["tolerance_implied_pct_points"]) + 1e-9 for x in rs),
          "a residual exceeds the tolerance the summary claims")

    # V7 -- register subtotal closures
    G = {s["quantity"]: (int(s["printed_from"]), int(s["printed_to"])) for s in sub}
    check("V7", G["PL Unique IDs"][0] + 2 == G["PL Unique IDs"][1], "identifier count does not close")
    check("V7", G["Common Carrier authorised length"][0] + 425 - 100
          == G["Common Carrier authorised length"][1], "Common Carrier total does not close")
    check("V7", G["Tie-in authorised length"][0] + 105 + 100
          == G["Tie-in authorised length"][1], "Tie-in total does not close")
    check("V7", G["Under Construction Common Carrier (Section 42) table total"][0] - 100 + 425
          == G["Under Construction Common Carrier (Section 42) table total"][1],
          "Section 42 table total does not close")
    for s in sub:
        check("V7", int(s["movement"]) == int(s["printed_to"]) - int(s["printed_from"]),
              f"{s['quantity']}: movement column wrong")

    # V8 -- provenance on every output
    for name in ("network_summary.csv", "table3_geocoding_outcome.csv",
                 "table3a_unresolved_reasons.csv", "operations_reporting_groups.csv",
                 "operations_utilisation_check.csv", "register_changes.csv",
                 "register_subtotal_movements.csv",
                 "centroid_sensitivity_sinuosity.csv"):
        rows = R(out, name)
        check("V8", "provenance_category" in rows[0], f"{name}: no provenance_category")
        check("V8", all(r["provenance_category"].strip() for r in rows),
              f"{name}: an empty provenance_category")

    # V9 -- two properties the revised manuscript states about the graph.
    # Both were true when written and neither was tested, so a later release
    # could falsify a published sentence with nothing to catch it. A claim in
    # the paper that no check defends is a claim waiting to go stale.
    edges = R(dp, "pipeline_edges.csv")
    pairs = [frozenset((e["from_node_id"], e["to_node_id"])) for e in edges]
    check("V9", len(pairs) == len(set(pairs)),
          "the graph is published as SIMPLE, but pipeline_edges.csv holds "
          f"{len(pairs)} rows with only {len(set(pairs))} distinct endpoint "
          "pairs: a parallel edge has appeared and the degree, bridge and "
          "articulation figures no longer mean what the article says")
    check("V9", not any(len(q) < 2 for q in pairs),
          "an edge joins a node to itself; the published measures assume none")

    # pairs_lost_on_removal counts only pairs among the SURVIVING nodes, so it
    # can never exceed the pairs available once the node is gone.
    nv = R(dp, "node_vulnerability.csv")
    ns = {r["graph"]: r for r in R(dp, "network_summary.csv")}
    n = len(nv)
    for g in ("stated", "drawable", "operational"):
        col = f"pairs_lost_on_removal_{g}"
        if col not in nv[0]:
            continue
        cap = (n - 1) * (n - 2) // 2
        total = int(ns[g]["reachable_pairs"])
        for r in nv:
            v = int(r[col])
            check("V9", 0 <= v <= min(cap, total),
                  f"[{g}] {r['node_name']}: pairs_lost_on_removal = {v}, outside "
                  f"0..{min(cap, total)}. The published definition counts pairs "
                  "among surviving nodes only; a value above this means pairs "
                  "involving the removed node are being counted")

    # V10 -- recompute the three published graphs from the edge list.
    # Until this existed, the only thing defending the headline figures was a
    # comparison against another copy of themselves, which a mutation test
    # showed catches nothing once both copies move together. These numbers are
    # the article's main claims; they are now derived here, from pipeline_edges
    # and the node table, and compared with what network_summary.csv prints.
    sel = {"stated":      lambda e: True,
           "drawable":    lambda e: e["geometry_available"].strip().upper() == "TRUE",
           "operational": lambda e: e["status"].strip() == "Operational"}
    nodes = [r["node_id"] for r in nv]
    for g, keep in sel.items():
        if g not in ns:
            continue
        es = [(e["from_node_id"], e["to_node_id"]) for e in edges if keep(e)]
        adj = {x: set() for x in nodes}
        for a, b in es:
            adj[a].add(b); adj[b].add(a)
        seen, comps = set(), []
        for x in nodes:
            if x in seen:
                continue
            stack, comp = [x], []
            seen.add(x)
            while stack:
                y = stack.pop(); comp.append(y)
                for z in adj[y]:
                    if z not in seen:
                        seen.add(z); stack.append(z)
            comps.append(len(comp))
        want = ns[g]
        check("V10", len(es) == int(want["n_edges"]),
              f"[{g}] network_summary prints {want['n_edges']} edges; the edge "
              f"list yields {len(es)}")
        check("V10", len(comps) == int(want["n_components"]),
              f"[{g}] network_summary prints {want['n_components']} components; "
              f"recomputed {len(comps)}")
        check("V10", max(comps) == int(want["largest_component"]),
              f"[{g}] largest component printed {want['largest_component']}, "
              f"recomputed {max(comps)}")
        reach = sum(c * (c - 1) // 2 for c in comps)
        check("V10", reach == int(want["reachable_pairs"]),
              f"[{g}] reachable pairs printed {want['reachable_pairs']}, "
              f"recomputed {reach}")
        md = round(2 * len(es) / len(nodes), 3)
        check("V10", abs(md - float(want["mean_degree"])) < 5e-4,
              f"[{g}] mean degree printed {want['mean_degree']}, recomputed {md}")

    for g in ("V1", "V2", "V3", "V4", "V5", "V6", "V7", "V8", "V9", "V10"):
        if ran.get(g, 0) == 0:
            raise SystemExit(f"INCOMPLETE -- {g} ran no assertions")
    return fail, ran


MUTATIONS = [
    ("a parallel edge introduced, so the graph is no longer simple",
     "pipeline_edges.csv",
     lambda rs: rs.append({**rs[1], "edge_id": "E999",
                           "from_node_id": rs[0]["from_node_id"],
                           "to_node_id": rs[0]["to_node_id"]})),
    ("pairs_lost_on_removal inflated past what the surviving nodes allow",
     "node_vulnerability.csv",
     lambda rs: rs[0].__setitem__("pairs_lost_on_removal_stated", "99999")),
    ("published 'stated' graph value silently changed", "network_summary.csv",
     lambda rs: rs[0].__setitem__("reachable_pairs", "999")),
    ("operational graph given more edges than stated", "network_summary.csv",
     lambda rs: rs[2].__setitem__("n_edges", "99")),
    ("operational component count lowered below stated", "network_summary.csv",
     lambda rs: rs[2].__setitem__("n_components", "1")),
    ("a Table 3 band count inflated so it no longer partitions 56",
     "table3_geocoding_outcome.csv", lambda rs: rs[1].__setitem__("route_points", "40")),
    ("Table 3 reports an accepted coordinate beyond the 25 km threshold",
     "table3_geocoding_outcome.csv", lambda rs: rs[-1].__setitem__("disagreements_over_25km", "3")),
    ("an unresolved route point dropped from Table 3a",
     "table3a_unresolved_reasons.csv", lambda rs: rs.pop()),
    ("reporting_group_id stripped from a row", "pipeline_operations.csv",
     lambda rs: rs[0].__setitem__("reporting_group_id", "")),
    ("a merged figure left duplicated in the group table",
     "operations_reporting_groups.csv",
     lambda rs: rs[0].__setitem__("gas_supplied_mmscmd", "0")),
    ("utilisation summary claims a tighter tolerance than the rows support",
     "operations_utilisation_summary.csv",
     lambda rs: rs[0].__setitem__("tolerance_implied_pct_points", "0.1")),
    ("a register subtotal altered so the closure breaks",
     "register_subtotal_movements.csv", lambda rs: rs[1].__setitem__("printed_to", "40000")),
]


def mutate_and_check():
    print(f"mutation self-test: {len(MUTATIONS)} corruptions, each must be rejected\n")
    caught = 0
    for i, (label, fname, corrupt) in enumerate(MUTATIONS, 1):
        with tempfile.TemporaryDirectory() as td:
            d = os.path.join(td, "out")
            shutil.copytree(OUT, d)
            # Some checks read the published tables (dp) rather than the
            # revision outputs (out). When the two are the same directory --
            # which is how this package ships -- the corruption must be visible
            # on both sides, or a mutation aimed at those checks would quietly
            # test nothing and report itself as uncaught.
            same = os.path.abspath(OUT) == os.path.abspath(DP)
            if same:
                d_dp = d
            else:
                d_dp = os.path.join(td, "dp")
                shutil.copytree(DP, d_dp)
            target = d if os.path.exists(os.path.join(d, fname)) else d_dp
            p = os.path.join(target, fname)
            rows = R(target, fname)
            cols = list(rows[0])
            corrupt(rows)
            with open(p, "w", encoding="utf-8", newline="") as f:
                w = csv.DictWriter(f, fieldnames=cols); w.writeheader(); w.writerows(rows)
            try:
                bad, _ = audit(d, d_dp)
            except SystemExit as e:
                bad = [str(e)]
            except Exception as e:
                bad = [f"raised {type(e).__name__}: {e}"]
            ok = bool(bad)
            caught += ok
            print(f"  {i:>2}. {'REJECTED' if ok else 'NOT CAUGHT':<11} {label}")
            if not ok:
                print("      ^^ this corruption passed every check -- the validator is too weak")
    print(f"\n{caught}/{len(MUTATIONS)} corruptions rejected")
    return caught == len(MUTATIONS)


if MUTATE:
    sys.exit(0 if mutate_and_check() else 1)

fail, ran = audit(OUT, DP)
print("assertions run per group:", {k: ran[k] for k in sorted(ran)})
print("total assertions:", sum(ran.values()))
if fail:
    print(f"\n{len(fail)} FAILURES:")
    for f in fail[:40]:
        print("   ", f)
    sys.exit(1)
print("\nREVISION OUTPUTS VALIDATED -- all groups ran, all checks passed")
