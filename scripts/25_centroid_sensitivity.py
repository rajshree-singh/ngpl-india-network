# -*- coding: utf-8 -*-
"""
25_centroid_sensitivity.py  --  REVISION R1, reviewer 6.6.

THE QUESTION
  Published coordinates are settlement centroids, not facility locations. A
  comparison with OpenStreetMap facility data for seven nodes found offsets of
  0.08-3.6 km. Reviewer 6 asks how far the derived FLAGS move if every centroid
  is wrong by up to that much:
     (a) the sinuosity_flag in route_status.csv, which marks a pipeline whose
         authorised length is unexplained by the straight line through its
         named points, and
     (b) the coverage_verdict in pipeline_state_coverage.csv.

WHAT THIS SCRIPT CAN AND CANNOT ANSWER
  (a) IS computable from the deposit. Each segment length is a geodesic distance
      between two centroids. Displacing both endpoints by up to d km can change
      that length by at most 2d, and a pipeline's straight-line total by at most
      2d per segment. Taking the worst case in each direction bounds the ratio,
      and the script reports which flags could flip inside that bound.

  (b) IS NOT computable from the deposit, and this script does not pretend
      otherwise. Deciding whether a 3.6 km shift moves a node across a state
      boundary requires a state-boundary polygon layer. The dataset ships a
      country outline only (Natural Earth 1:10m, used for orientation in Fig. 1).
      The script reports which nodes are decisive for a verdict -- the ones whose
      state membership a verdict actually depends on -- so the manuscript can
      state the exposure precisely instead of either ignoring the question or
      inventing an answer to it.

  A bound is reported, not a simulation. No coordinate is moved in any published
  file, and nothing here is written back into the dataset.

Usage:  python 25_centroid_sensitivity.py <data_processed_dir> <out_dir> [offset_km]
"""
import csv, os, sys

DP, OUT = sys.argv[1], sys.argv[2]
D_KM = float(sys.argv[3]) if len(sys.argv) > 3 else 3.6

R = lambda n: list(csv.DictReader(open(os.path.join(DP, n), encoding="utf-8-sig", newline="")))
seg = R("route_segments.csv")
rst = R("route_status.csv")
cov = R("pipeline_state_coverage.csv")
nodes = R("pipeline_nodes.csv")
os.makedirs(OUT, exist_ok=True)

NUM = lambda v: (None if v in ("", "NA") else float(v))

# ---------------------------------------------- (a) sinuosity flag sensitivity
drawn = {}
for s in seg:
    if NUM(s["straight_line_km"]) is not None:
        drawn.setdefault(s["pipeline_id"], []).append(NUM(s["straight_line_km"]))

rows, could_flip = [], 0
for r in rst:
    L = NUM(r["straight_line_total_km"])
    A = NUM(r["authorized_length_km"])
    segs = drawn.get(r["pipeline_id"], [])
    if L is None or A is None or not segs or L <= 0:
        rows.append(dict(pipeline_id=r["pipeline_id"], pipeline_name=r["pipeline_name"],
                         topology_class=r["topology_class"], n_segments=len(segs),
                         straight_line_km="NA", authorized_length_km=r["authorized_length_km"],
                         ratio_published="NA", ratio_min_bound="NA", ratio_max_bound="NA",
                         flag_published=r["sinuosity_flag"], flag_could_change="NOT_ASSESSED",
                         reason="no straight-line length: areal pipeline or no drawable segment",
                         offset_km=D_KM, provenance_category="C"))
        continue
    # worst case: every segment shortens / lengthens by 2d, floored at zero
    lo = max(sum(max(x - 2 * D_KM, 0.0) for x in segs), 1e-9)
    hi = sum(x + 2 * D_KM for x in segs)
    ratio = A / L
    # ratio is authorised / straight-line, so the LONGEST straight line gives the
    # SMALLEST ratio and vice versa
    r_lo, r_hi = A / hi, A / lo
    THRESH = 1.6
    pub_over = ratio > THRESH
    flips = (r_lo <= THRESH < r_hi) or (pub_over != (r_lo > THRESH)) or (pub_over != (r_hi > THRESH))
    could_flip += bool(flips)
    rows.append(dict(
        pipeline_id=r["pipeline_id"], pipeline_name=r["pipeline_name"],
        topology_class=r["topology_class"], n_segments=len(segs),
        straight_line_km=f"{L:.2f}", authorized_length_km=f"{A:.2f}",
        ratio_published=f"{ratio:.3f}",
        ratio_min_bound=f"{r_lo:.3f}", ratio_max_bound=f"{r_hi:.3f}",
        flag_published=r["sinuosity_flag"],
        flag_could_change="TRUE" if flips else "FALSE",
        reason=f"bound assumes every segment length moves by up to 2 x {D_KM} km",
        offset_km=D_KM, provenance_category="C"))

with open(os.path.join(OUT, "centroid_sensitivity_sinuosity.csv"), "w",
          encoding="utf-8", newline="") as f:
    w = csv.DictWriter(f, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)

# ------------------------------- (b) which verdicts depend on a node's state
dec = []
for c in cov:
    n_un = int(c["n_nodes_unresolved"]) if c["n_nodes_unresolved"] not in ("", "NA") else 0
    nn = int(c["n_nodes"]) if c["n_nodes"] not in ("", "NA") else 0
    verdict = c["coverage_verdict"]
    # a verdict can only move on a border crossing if it was decided by which
    # states the located nodes fall in
    depends = verdict in ("complete", "incomplete_route_points_unnamed") and nn > 0
    dec.append(dict(
        pipeline_id=c["pipeline_id"], pipeline_name=c["pipeline_name"],
        coverage_verdict=verdict, n_nodes=nn, n_nodes_unresolved=n_un,
        n_states_register=c["n_states_register"], n_states_reached=c["n_states_reached"],
        verdict_depends_on_node_state="TRUE" if depends else "FALSE",
        assessable_from_this_dataset="FALSE",
        reason=("deciding whether a shift of up to "
                f"{D_KM} km moves a node across a state boundary requires a "
                "state-boundary polygon layer, which this dataset does not "
                "include; only the country outline is shipped"),
        offset_km=D_KM, provenance_category="C"))
with open(os.path.join(OUT, "centroid_sensitivity_state_coverage.csv"), "w",
          encoding="utf-8", newline="") as f:
    w = csv.DictWriter(f, fieldnames=list(dec[0])); w.writeheader(); w.writerows(dec)

# ------------------------------------------------------------------- report
assessed = [r for r in rows if r["flag_could_change"] != "NOT_ASSESSED"]
flagged = [r for r in assessed if r["flag_published"] not in ("", "NA", "none")]
print(f"CENTROID SENSITIVITY  (offset bound +/- {D_KM} km per node)\n")
print(f"(a) sinuosity flag, threshold ratio 1.6")
print(f"    pipelines assessed                 {len(assessed)} of {len(rows)}")
print(f"    pipelines whose flag could change  {could_flip}")
if could_flip:
    for r in assessed:
        if r["flag_could_change"] == "TRUE":
            print(f"      {r['pipeline_id']:<12} {r['pipeline_name'][:34]:<34} "
                  f"ratio {r['ratio_published']:>6}  bound [{r['ratio_min_bound']}, {r['ratio_max_bound']}]")
print(f"\n(b) state-coverage verdict")
dep = sum(1 for d in dec if d["verdict_depends_on_node_state"] == "TRUE")
print(f"    verdicts that depend on which state a located node falls in: {dep} of {len(dec)}")
print(f"    assessable from this dataset: NO -- no state-boundary layer is shipped.")
print(f"    The manuscript should state this exposure rather than estimate it.")
print(f"\nwritten to {OUT}")
