# -*- coding: utf-8 -*-
"""
23_build_geocoding_tables.py  --  REVISION R1, reviewers 3.2, 4.4 and 7.8.

WHAT WAS WRONG WITH THE PUBLISHED TABLE 3
  As submitted it read:
      Exactly one                          22   wrong by >25 km 0   largest 13 km
      More than one (most populous chosen) 19   wrong by >25 km 4   largest 945 km
  Two defects.
  (a) 22 + 19 = 41 of 56 route points. Fifteen are unaccounted for, although the
      caption presents the table as a partition by candidate count.
  (b) The second row reports the error profile of the MOST-POPULOUS rule, which
      the Geocoding section says was REJECTED, while the caption presents the
      table as describing the rule that was used. A reader cannot tell from it
      whether four published coordinates are wrong by up to 945 km. They are not.
  The figure 22 could not be reproduced from node_geocode_review.csv by any
  subset this script could construct; it is not reproduced here.

WHAT THIS WRITES
  table3_geocoding_outcome.csv   the corrected partition, covering all 56 nodes,
                                 reporting the rule that was ADOPTED
  table3a_unresolved_reasons.csv the specific obstacle for each node that did
                                 not receive a coordinate (reviewer 3.2)

ON THE WORD "INDEPENDENT"
  The comparison table used to break ties is data_raw/legacy_v0/
  legacy_node_coordinates.csv. Its own README describes it as "coordinates of
  unknown provenance, merged from two earlier node tables", and every row's
  legacy_source field says "(v0 tables, provenance unknown)". It is the authors'
  own earlier working file. It is therefore NOT an independent reference, and
  agreement with it is corroboration, not verification. The column headings
  below say so. The manuscript must stop calling it independent.

EVERYTHING HERE IS CATEGORY C, derived from the Category-A/B geocoding record.

Usage:  python 23_build_geocoding_tables.py <data_processed_dir> <out_dir>
"""
import csv, os, sys

DP, OUT = sys.argv[1], sys.argv[2]
gr = list(csv.DictReader(open(os.path.join(DP, "node_geocode_review.csv"),
                              encoding="utf-8-sig", newline="")))
os.makedirs(OUT, exist_ok=True)

if len(gr) != 56:
    raise SystemExit(f"INCOMPLETE -- expected 56 route points, found {len(gr)}")


def n_in_state(r):
    v = r["n_matches_in_state"]
    return int(v) if v not in ("", "NA") else None


def delta(r):
    v = r["legacy_delta_km"]
    return float(v) if v not in ("", "NA") else None


BANDS = [("Zero", lambda k: k == 0),
         ("Exactly one", lambda k: k == 1),
         ("More than one", lambda k: k is not None and k > 1)]

rows, covered = [], 0
for label, test in BANDS:
    sel = [r for r in gr if test(n_in_state(r))]
    covered += len(sel)
    ds = [delta(r) for r in sel if delta(r) is not None]
    assigned = sum(1 for r in sel if r["coordinate_status"] == "resolved")
    amb = sum(1 for r in sel if r["coordinate_status"] == "ambiguous")
    rows.append(dict(
        candidate_entries_in_permitted_states=label,
        route_points=len(sel),
        coordinate_assigned=assigned,
        recorded_ambiguous=amb,
        no_coordinate=len(sel) - assigned,
        compared_against_working_table=len(ds),
        largest_disagreement_km=(f"{max(ds):.2f}" if ds else "NA"),
        median_disagreement_km=(f"{sorted(ds)[len(ds)//2]:.2f}" if ds else "NA"),
        disagreements_over_25km=sum(1 for d in ds if d > 25),
        provenance_category="C"))

# a partition must cover every route point; anything else is a reporting error
if covered != len(gr):
    raise SystemExit(f"INCOMPLETE -- bands cover {covered} of {len(gr)} route points; "
                     "this table claims to be a partition and is not")

alld = [delta(r) for r in gr if delta(r) is not None]
rows.append(dict(
    candidate_entries_in_permitted_states="Total",
    route_points=len(gr),
    coordinate_assigned=sum(1 for r in gr if r["coordinate_status"] == "resolved"),
    recorded_ambiguous=sum(1 for r in gr if r["coordinate_status"] == "ambiguous"),
    no_coordinate=sum(1 for r in gr if r["coordinate_status"] != "resolved"),
    compared_against_working_table=len(alld),
    largest_disagreement_km=f"{max(alld):.2f}",
    median_disagreement_km=f"{sorted(alld)[len(alld)//2]:.2f}",
    disagreements_over_25km=sum(1 for d in alld if d > 25),
    provenance_category="C"))

with open(os.path.join(OUT, "table3_geocoding_outcome.csv"), "w",
          encoding="utf-8", newline="") as f:
    w = csv.DictWriter(f, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)

# ------------------------------------------- Table 3a: why each node failed
KIND = {}
un = []
for r in gr:
    if r["coordinate_status"] == "resolved":
        continue
    cty, ins = r["n_matches_country"], r["n_matches_in_state"]
    cty_i = int(cty) if cty not in ("", "NA") else 0
    ins_i = int(ins) if ins not in ("", "NA") else 0
    if r["coordinate_status"] == "ambiguous":
        kind = "multiple in-state candidates, none corroborated"
    elif cty_i == 0:
        kind = "name absent from the gazetteer entirely"
    else:
        kind = "name present in the gazetteer but never inside a permitted state"
    KIND[kind] = KIND.get(kind, 0) + 1
    un.append(dict(
        node_name=r["node_name"],
        coordinate_status=r["coordinate_status"],
        gazetteer_matches_in_permitted_states=ins_i,
        gazetteer_matches_countrywide=cty_i,
        obstacle_kind=kind,
        obstacle_as_recorded=r["status"],
        provenance_category="C"))
un.sort(key=lambda r: r["node_name"])
with open(os.path.join(OUT, "table3a_unresolved_reasons.csv"), "w",
          encoding="utf-8", newline="") as f:
    w = csv.DictWriter(f, fieldnames=list(un[0])); w.writeheader(); w.writerows(un)

# ------------------------------------------------------------------- report
print("TABLE 3 (corrected) -- outcome of state-constrained matching, all 56 route points\n")
hdr = ("candidates", "points", "assigned", "ambig", "none", "compared", "median km", "max km", ">25 km")
print("   " + "".join(f"{h:>12}" if i else f"{h:<22}" for i, h in enumerate(hdr)))
for r in rows:
    print("   " + f"{r['candidate_entries_in_permitted_states']:<22}"
          + f"{r['route_points']:>12}{r['coordinate_assigned']:>12}"
          + f"{r['recorded_ambiguous']:>12}{r['no_coordinate']:>12}"
          + f"{r['compared_against_working_table']:>12}"
          + f"{r['median_disagreement_km']:>12}{r['largest_disagreement_km']:>12}"
          + f"{r['disagreements_over_25km']:>12}")
print("\n   published table said: exactly one 22, more than one 19 -> 41 of 56")
print("\nTABLE 3a -- why each route point has no coordinate\n")
for r in un:
    print(f"   {r['node_name']:<16} {r['coordinate_status']:<11} "
          f"in-state {r['gazetteer_matches_in_permitted_states']:>3}  "
          f"countrywide {r['gazetteer_matches_countrywide']:>3}   {r['obstacle_kind']}")
print("\n   the five failures fall into three distinct kinds:")
for k, v in sorted(KIND.items(), key=lambda x: -x[1]):
    print(f"      {v}  {k}")
print(f"\nwritten to {OUT}")
