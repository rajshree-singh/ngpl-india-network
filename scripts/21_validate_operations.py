# -*- coding: utf-8 -*-
"""
21_validate_operations.py -- validation for the operational layer (steps 18-20).

WHAT THIS CHECKS
  G1  every pipeline_id in pipeline_operations.csv exists in pipeline_master.csv
  G2  the MIS authorised length agrees with the register's, within 2 km, EXCEPT
      for a merged figure, which covers two pipelines and cannot be compared
      with either one alone
  G3  the regulator's own identity holds on every row that carries all three
      figures:  utilisation % = gas supplied / determined capacity x 100
  G4  NA discipline: no 0 sits where the source printed a dash or a blank. A
      pipeline that supplies no gas has NA, not 0, in gas_supplied_mmscmd
      unless the report printed a numeral 0
  G5  a merged figure appears against exactly two pipelines, each naming the
      other in merged_with_pipeline_id
  G6  node_incident_gas_supply.csv: a node's incident gas supply is NA whenever none of the
      pipelines meeting there has a flow figure -- never 0
  G7  node_incident_gas_supply.csv: incident gas supply counts each pipeline once per node, and
      counts a merged pair once, not twice
  G8  centrality_vs_incident_supply.csv reproduces from node_incident_gas_supply.csv

  A check that cannot run is reported as SKIPPED and the script exits non-zero.
  A skip is not a pass (see metadata/changelog.csv and the README on this).

Run:
  python 21_validate_operations.py            normal validation
  python 21_validate_operations.py --mutate   self-test: corrupt copies and
                                              confirm every corruption FAILS
"""
import csv, os, sys
from collections import defaultdict

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ngpl_paths import DP, require

require("data_processed/pipeline_operations.csv",
        "data_processed/node_incident_gas_supply.csv",
        "data_processed/centrality_vs_incident_supply.csv",
        "data_processed/pipeline_master.csv",
        "data_processed/pipeline_edges.csv")

def read(name, root=None):
    with open(os.path.join(root or DP, name), encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))          # text only; "NA" stays "NA"

def audit(root=None):
    """Return (failures, skipped, n_checks). Pure, so --mutate can reuse it."""
    fail, skip, n = [], [], 0
    ops = read("pipeline_operations.csv", root)
    thr = read("node_incident_gas_supply.csv", root)
    agr = read("centrality_vs_incident_supply.csv", root)
    master = {r["pipeline_id"]: r for r in read("pipeline_master.csv", root)}
    edges = read("pipeline_edges.csv", root)

    # ---- G1 ----------------------------------------------------------------
    n += 1
    bad = sorted({r["pipeline_id"] for r in ops if r["pipeline_id"] not in master})
    if bad:
        fail.append(f"G1 pipeline_id not in the register: {bad[:6]}")

    # ---- G2 ----------------------------------------------------------------
    n += 1
    bad = []
    for r in ops:
        if r["is_merged_figure"] == "TRUE":
            continue
        a, b = r["authorised_length_km"], r.get("authorised_length_register_km", "NA")
        if "NA" in (a, b):
            continue
        try:
            if abs(float(a) - float(b)) > 2:
                bad.append(f"{r['pipeline_id']}/{r['month']} MIS {a} vs register {b}")
        except ValueError:
            bad.append(f"{r['pipeline_id']}/{r['month']} non-numeric length")
    if bad:
        fail.append(f"G2 authorised length disagrees on {len(bad)} row(s): {bad[:4]}")

    # ---- G3 ----------------------------------------------------------------
    checked = 0
    bad = []
    for r in ops:
        d, s, u = (r["determined_capacity_mmscmd"], r["gas_supplied_mmscmd"],
                   r["capacity_utilisation_pct"])
        if "NA" in (d, s, u):
            continue
        try:
            calc = float(s) / float(d) * 100 if float(d) else 0.0
            checked += 1
            if abs(calc - float(u)) > 2.0:
                bad.append(f"{r['pipeline_id']}/{r['month']} printed {u} computed {calc:.1f}")
        except ValueError:
            bad.append(f"{r['pipeline_id']}/{r['month']} non-numeric")
    n += 1
    if checked == 0:
        skip.append("G3 utilisation identity: no row carried all three figures")
    elif bad:
        fail.append(f"G3 utilisation identity fails on {len(bad)} row(s): {bad[:4]}")

    # ---- G4 ----------------------------------------------------------------
    n += 1
    # an under-construction pipeline supplies no gas. The source prints a dash
    # or leaves the cell blank; step 18 writes NA. A 0 here would be a claim
    # that the pipeline ran and delivered nothing.
    bad = [f"{r['pipeline_id']}/{r['month']}" for r in ops
           if r["mis_section"] == "under_construction"
           and r["gas_supplied_mmscmd"] == "0"]
    if bad:
        fail.append(f"G4 a 0 sits where the source printed no figure: {bad[:5]}")

    # ---- G5 ----------------------------------------------------------------
    n += 1
    merged = defaultdict(list)
    for r in ops:
        if r["is_merged_figure"] == "TRUE":
            merged[(r["month"], tuple(sorted([r["pipeline_id"], r["merged_with_pipeline_id"]])))].append(r)
    for (month, pair), rs in merged.items():
        if len(rs) != 2 or {r["pipeline_id"] for r in rs} != set(pair):
            fail.append(f"G5 merged figure for {pair} in {month} appears on {len(rs)} row(s), expected 2")

    # ---- G6 ----------------------------------------------------------------
    n += 1
    bad = [f"{r['node_id']}/{r['month']}" for r in thr
           if r["pipelines_with_flow_data"] == "NA" and r["incident_pipeline_gas_supply_mmscmd"] != "NA"]
    if bad:
        fail.append(f"G6 incident supply is a number where no pipeline has flow data: {bad[:5]}")
    bad = [f"{r['node_id']}/{r['month']}" for r in thr
           if r["pipelines_with_flow_data"] != "NA" and r["incident_pipeline_gas_supply_mmscmd"] == "NA"]
    if bad:
        fail.append(f"G6 incident supply is NA where flow data exists: {bad[:5]}")

    # ---- G7 ----------------------------------------------------------------
    n += 1
    pipes_at = defaultdict(set)
    for e in edges:
        pipes_at[e["from_node_id"]].add(e["pipeline_id"])
        pipes_at[e["to_node_id"]].add(e["pipeline_id"])
    supplied, partner = {}, {}
    for r in ops:
        if r["gas_supplied_mmscmd"] != "NA":
            supplied[(r["month"], r["pipeline_id"])] = float(r["gas_supplied_mmscmd"])
            if r["is_merged_figure"] == "TRUE":
                partner[(r["month"], r["pipeline_id"])] = r["merged_with_pipeline_id"]
    bad = []
    for r in thr:
        if r["incident_pipeline_gas_supply_mmscmd"] == "NA":
            continue
        seen, tot = set(), 0.0
        for p in sorted(pipes_at.get(r["node_id"], set())):
            k = (r["month"], p)
            if k not in supplied:
                continue
            if k in partner:
                pair = tuple(sorted([p, partner[k]]))
                if pair in seen:
                    continue
                seen.add(pair)
            tot += supplied[k]
        if abs(tot - float(r["incident_pipeline_gas_supply_mmscmd"])) > 0.02:
            bad.append(f"{r['node_id']}/{r['month']} stored {r['incident_pipeline_gas_supply_mmscmd']} recomputed {tot:.2f}")
    if bad:
        fail.append(f"G7 incident supply does not recompute on {len(bad)} row(s): {bad[:4]}")

    # ---- G8 ----------------------------------------------------------------
    n += 1
    try:
        from scipy.stats import spearmanr
        for a in agr:
            sub = [r for r in thr if r["month"] == a["month"] and r["incident_pipeline_gas_supply_mmscmd"] != "NA"]
            if len(sub) != int(a["n_nodes_compared"]):
                fail.append(f"G8 {a['month']}: n_nodes_compared {a['n_nodes_compared']} "
                            f"but {len(sub)} nodes have an incident supply")
                continue
            # Indexing works on every SciPy version. The named attribute
            # form needs SciPy 1.9, and raised AttributeError on SciPy 1.6
            # on a reviewer-equivalent machine.
            rho = spearmanr([float(r["betweenness_stated"]) for r in sub],
                            [float(r["incident_pipeline_gas_supply_mmscmd"]) for r in sub])[0]
            if abs(rho - float(a["spearman_rho"])) > 1e-3:
                fail.append(f"G8 {a['month']}: stored rho {a['spearman_rho']} recomputed {rho:.4f}")
    except ImportError:
        skip.append("G8 rank agreement: scipy not installed (pip install scipy)")

    return fail, skip, n


def mutations(root):
    """Corrupt copies of the outputs. Every one must be caught."""
    import shutil, tempfile
    base_ops = read("pipeline_operations.csv")
    base_thr = read("node_incident_gas_supply.csv")

    def make(fn, mutate_ops=None, mutate_thr=None):
        td = tempfile.mkdtemp()
        os.makedirs(os.path.join(td, "data_processed"), exist_ok=True)
        for f in ("pipeline_master.csv", "pipeline_edges.csv", "centrality_vs_incident_supply.csv"):
            shutil.copy(os.path.join(DP, f), os.path.join(td, "data_processed", f))
        ops = [dict(r) for r in base_ops]
        thr = [dict(r) for r in base_thr]
        if mutate_ops: mutate_ops(ops)
        if mutate_thr: mutate_thr(thr)
        for f, rows in (("pipeline_operations.csv", ops), ("node_incident_gas_supply.csv", thr)):
            with open(os.path.join(td, "data_processed", f), "w", encoding="utf-8", newline="") as fh:
                w = csv.DictWriter(fh, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)
        return os.path.join(td, "data_processed")   # audit() joins root + filename

    def first(rows, **kw):
        for r in rows:
            if all(r[k] == v for k, v in kw.items()):
                return r
        return rows[0]

    yield ("a flow figure attached to a pipeline the register does not list",
           make(None, mutate_ops=lambda o: o[0].__setitem__("pipeline_id", "99.99.NGPL")))
    yield ("the MIS authorised length changed so it no longer matches the register",
           make(None, mutate_ops=lambda o: first(o, is_merged_figure="FALSE")
                .__setitem__("authorised_length_km", "12345")))
    yield ("gas supplied altered so the utilisation no longer closes",
           make(None, mutate_ops=lambda o: first(o, is_merged_figure="FALSE")
                .__setitem__("gas_supplied_mmscmd", "999")))
    yield ("NA replaced by 0 on an under-construction pipeline",
           make(None, mutate_ops=lambda o: first(o, mis_section="under_construction")
                .__setitem__("gas_supplied_mmscmd", "0")))
    yield ("one half of a merged pair deleted",
           make(None, mutate_ops=lambda o: o.remove(first(o, is_merged_figure="TRUE"))))
    yield ("a node given an incident supply although no pipeline there has flow data",
           make(None, mutate_thr=lambda t: first(t, pipelines_with_flow_data="NA")
                .update({"incident_pipeline_gas_supply_mmscmd": "42.0"})))
    yield ("a node's stored incident supply nudged off its recomputed value",
           make(None, mutate_thr=lambda t: next(
               r for r in t if r["incident_pipeline_gas_supply_mmscmd"] != "NA")
               .__setitem__("incident_pipeline_gas_supply_mmscmd", "0.01")))


def main():
    if "--mutate" in sys.argv:
        fail, skip, _ = audit()
        if fail or skip:
            print("REFUSING to self-test: the real package does not pass.")
            for x in fail + skip: print("  - " + x)
            return 1
        caught = total = 0
        print("MUTATION SELF-TEST -- every corruption must FAIL\n")
        for label, td in mutations(DP):
            total += 1
            f, s, _ = audit(td)
            ok = bool(f)
            caught += ok
            print(f"  {'CAUGHT ' if ok else 'MISSED '} {label}")
            if not ok:
                print("           this corruption passed every gate")
        print(f"\n{caught}/{total} mutations caught")
        if caught == total:
            print("Mutation self-test passed.")
            return 0
        print("MUTATION SELF-TEST FAILED.")
        return 1

    fail, skip, n = audit()
    ops = read("pipeline_operations.csv")
    thr = read("node_incident_gas_supply.csv")
    print(f"pipeline_operations.csv  {len(ops)} rows   node_incident_gas_supply.csv  {len(thr)} rows")
    print(f"{n} check groups ran")
    for s in skip: print(f"  SKIP  {s}")
    for f in fail: print(f"  FAIL  {f}")
    if skip:
        print("\nINCOMPLETE -- a skipped check is not a passed check.")
        return 1
    if fail:
        print(f"\n{len(fail)} CHECK GROUP(S) FAILED")
        return 1
    print("\nSTEP 18-20 VALIDATION PASSED -- all checks ran, all checks passed")
    return 0


if __name__ == "__main__":
    rc = main()
    if "ipykernel" not in sys.modules:
        sys.exit(rc)
