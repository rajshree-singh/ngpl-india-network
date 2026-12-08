# -*- coding: utf-8 -*-
"""
30_extend_data_dictionary.py  --  REVISION R1.

metadata/data_dictionary.csv documents every column of every published table, and
17_validate_dictionary_coverage.py checks it in BOTH directions: every published
header documented, every documented header published, same order, provenance in
{A,B,C}, no (file, column) pair twice. The revision adds nine tables and nine
columns, so the dictionary must grow or script 17 fails.

RULE FOLLOWED HERE
  Existing entries are never rewritten. A column that already has a description
  keeps it verbatim. Only genuinely new (file, column) pairs are added, plus one
  rename -- metric_certainty becoming stability_under_coordinate_missingness --
  whose description is rewritten because the old one asserted certainty the data
  does not support (reviewers 4.5 and 7.3).

  The script then rebuilds the dictionary in published-header order, because
  script 17 requires the order to match.

Usage:  python 30_extend_data_dictionary.py <v5_root> <out_dir>
"""
import csv, glob, os, sys

ROOT, OUT = sys.argv[1], sys.argv[2]
DP = os.path.join(ROOT, "data_processed")
os.makedirs(OUT, exist_ok=True)

existing = list(csv.DictReader(open(os.path.join(ROOT, "metadata", "data_dictionary.csv"),
                                    encoding="utf-8-sig", newline="")))
have = {(r["file"], r["column"]): r for r in existing}

# ------------------------------------------------------------------ new entries
# (file, column) -> (provenance, unit, description)
N = {}

def add(f, cols):
    for c, (p, u, d) in cols.items():
        N[(f, c)] = dict(file=f, column=c, provenance_category=p, unit=u, description=d)

add("node_vulnerability.csv", {
 "stability_under_coordinate_missingness": ("C", "text",
    "Whether this node's measures are unchanged between the stated and drawable "
    "topologies. Replaces metric_certainty. Agreement between those two graphs "
    "shows only that the five missing coordinates do not move this node; both "
    "graphs are built from the same source and carry the same unverified "
    "interconnection assumption, so it is NOT a statement about physical accuracy."),
 "degree_operational": ("C", "count", "Degree on the operational topology (edges of pipelines the register records as Operational)."),
 "betweenness_operational": ("C", "ratio", "Normalised unweighted betweenness centrality on the operational topology."),
 "is_articulation_operational": ("C", "TRUE/FALSE", "Whether removing this node increases the component count of the operational topology."),
 "components_after_removal_operational": ("C", "count", "Components of the operational topology after removing this node."),
 "largest_component_after_removal_operational": ("C", "count", "Largest component of the operational topology after removing this node."),
 "pairs_lost_on_removal_operational": ("C", "count", "Reachable pairs lost among the REMAINING nodes when this node is removed from the operational topology; pairs involving the removed node itself are excluded."),
 "rank_betweenness_operational": ("C", "rank", "Rank by betweenness_operational, 1 = highest."),
 "in_operational_graph": ("C", "TRUE/FALSE", "Whether this node has at least one operational edge. FALSE for 32 of the 56 route points."),
})

add("pipeline_operations.csv", {
 "reporting_group_id": ("C", "text",
    "The unit the regulator actually reports on. Pipelines sharing one printed MIS "
    "figure share a group id; every other pipeline is its own group. Sum "
    "operations_reporting_groups.csv, not this file, when aggregating gas supplied: "
    "summing this file double-counts a merged figure."),
})

add("table3_geocoding_outcome.csv", {
 "candidate_entries_in_permitted_states": ("C", "text", "Band: Zero, Exactly one, More than one, or Total. The bands partition all 56 route points."),
 "route_points": ("C", "count", "Route points in this band."),
 "coordinate_assigned": ("C", "count", "Route points in this band that received a published coordinate."),
 "recorded_ambiguous": ("C", "count", "Route points recorded ambiguous: in-state candidates exist but none was corroborated."),
 "no_coordinate": ("C", "count", "Route points in this band with no published coordinate."),
 "compared_against_working_table": ("C", "count", "Route points for which a comparison against the authors' earlier working coordinate table was possible."),
 "largest_disagreement_km": ("C", "km", "Largest distance between the accepted coordinate and the working table, in this band."),
 "median_disagreement_km": ("C", "km", "Median of the same distances."),
 "disagreements_over_25km": ("C", "count", "Accepted coordinates disagreeing with the working table by more than the 25 km tie-break threshold. Zero throughout."),
 "provenance_category": ("C", "text", "C: derived from the Category-A/B geocoding record."),
})

add("table3a_unresolved_reasons.csv", {
 "node_name": ("A", "text", "Route point name as printed in the pipeline name."),
 "coordinate_status": ("C", "text", "unresolved or ambiguous."),
 "gazetteer_matches_in_permitted_states": ("B", "count", "GeoNames entries with this name inside the states the register records for the pipeline."),
 "gazetteer_matches_countrywide": ("B", "count", "GeoNames entries with this name anywhere in India."),
 "obstacle_kind": ("C", "text", "Which of three kinds of failure applies: name absent from the gazetteer entirely; present but never inside a permitted state; or multiple in-state candidates, none corroborated."),
 "obstacle_as_recorded": ("C", "text", "The status string recorded in node_geocode_review.csv, verbatim."),
 "provenance_category": ("C", "text", "C."),
})

add("nonlinear_exclusion_test.csv", {
 "scenario": ("C", "text", "Which pipelines' inferred adjacency is excluded in this run."),
 "pipelines_excluded": ("C", "text", "PL Unique IDs excluded, semicolon separated."),
 "n_edges": ("C", "count", "Edges remaining."),
 "n_components": ("C", "count", "Connected components."),
 "largest_component": ("C", "count", "Nodes in the largest component."),
 "reachable_pairs": ("C", "count", "Reachable unordered node pairs."),
 "edges_removed": ("C", "count", "Edges removed relative to the published graph."),
 "reachable_pairs_lost": ("C", "count", "Reachable pairs lost relative to the published graph."),
 "reachable_pairs_lost_pct": ("C", "percent", "The same loss as a percentage of the published 579."),
 "spearman_rank_vs_published": ("C", "ratio", "Spearman correlation of the betweenness ranking against the published ranking over all 56 nodes."),
 "nodes_whose_rank_moved": ("C", "count", "Nodes whose betweenness rank differs from the published ranking."),
 "top10_retained": ("C", "text", "How many of the published top ten remain in the top ten."),
 "provenance_category": ("C", "text", "C."),
})

add("table2a_operational_betweenness.csv", {
 "node_id": ("A", "text", "Route point identifier."),
 "node_name": ("A", "text", "Route point name as printed in the pipeline name."),
 "betweenness_stated": ("C", "ratio", "Normalised unweighted betweenness on the stated topology (47 edges)."),
 "betweenness_drawable": ("C", "ratio", "Normalised unweighted betweenness on the drawable topology (39 edges)."),
 "betweenness_operational": ("C", "ratio", "Normalised unweighted betweenness on the operational topology (21 edges). Only nine of the 56 route points are non-zero here."),
 "degree_operational": ("C", "count", "Degree on the operational topology."),
 "is_articulation_operational": ("C", "TRUE/FALSE", "Whether removing this node increases the component count of the operational topology."),
 "provenance_category": ("C", "text", "C."),
})

add("operations_reporting_groups.csv", {
 "month": ("A", "YYYY-MM", "Month printed on the MIS report title. Not a statement of the measurement period; see README."),
 "reporting_group_id": ("C", "text", "Group key shared by pipelines reported under one printed figure."),
 "n_pipelines_in_group": ("C", "count", "Pipelines in this reporting group. 2 for the merged pair, 1 otherwise."),
 "pipeline_ids": ("A", "text", "Semicolon-separated PL Unique IDs in the group."),
 "pipeline_names": ("A", "text", "Semicolon-separated register pipeline names in the group."),
 "is_merged_reporting": ("C", "TRUE/FALSE", "TRUE where the MIS prints one figure covering more than one pipeline."),
 "gas_supplied_mmscmd": ("A", "MMSCMD", "Gas supplied as printed, carried exactly once per group. NA where the source prints a dash or an empty cell; never 0."),
 "determined_capacity_mmscmd": ("A", "MMSCMD", "Determined capacity as printed. NA where absent."),
 "capacity_utilisation_pct": ("A", "percent", "Capacity utilisation as printed. May exceed 100; see README."),
 "mis_section": ("A", "text", "Which MIS table the row came from."),
 "aggregation_note": ("C", "text", "Standing instruction: sum this table rather than pipeline_operations.csv."),
 "provenance_category": ("C", "text", "Row-level provenance. The gas, capacity and utilisation figures are A, carried verbatim from the MIS; the grouping that deduplicates them is C."),
})

add("operations_utilisation_check.csv", {
 "month": ("A", "YYYY-MM", "Month printed on the MIS report title."),
 "pipeline_id": ("A", "text", "PL Unique ID."),
 "gas_supplied_mmscmd": ("A", "MMSCMD", "As printed."),
 "determined_capacity_mmscmd": ("A", "MMSCMD", "As printed."),
 "capacity_utilisation_printed_pct": ("A", "percent", "Utilisation as printed by the regulator."),
 "utilisation_recomputed_pct": ("C", "percent", "gas supplied / determined capacity x 100, recomputed. NA where an input is NA."),
 "residual_pct_points": ("C", "percentage points", "Absolute difference between recomputed and printed. NA where the check could not run."),
 "outcome": ("C", "text", "passed, failed, or not_checked. A row with NA among the three figures is not_checked, never passed."),
 "check_text": ("C", "text", "The utilisation_check string recorded in pipeline_operations.csv, verbatim."),
 "provenance_category": ("C", "text", "C."),
})

add("operations_utilisation_summary.csv", {
 "records_total": ("C", "count", "Rows in pipeline_operations.csv."),
 "records_checked": ("C", "count", "Rows on which the identity check could run."),
 "records_passed": ("C", "count", "Rows passing within the stated tolerance."),
 "records_failed": ("C", "count", "Rows failing the identity check."),
 "records_not_checked": ("C", "count", "Rows where an input is NA, so the check did not run."),
 "residual_max_pct_points": ("C", "percentage points", "Largest residual across checked rows."),
 "residual_median_pct_points": ("C", "percentage points", "Median residual."),
 "residual_p95_pct_points": ("C", "percentage points", "95th percentile residual."),
 "tolerance_implied_pct_points": ("C", "percentage points", "The tolerance the published data implies, recovered from the residuals rather than asserted."),
 "tolerance_basis": ("C", "text", "How the tolerance figure was arrived at."),
 "not_checked_rule": ("C", "text", "The standing rule that an unrunnable check is never reported as passed."),
 "provenance_category": ("C", "text", "C."),
})

add("centroid_sensitivity_sinuosity.csv", {
 "pipeline_id": ("A", "text", "PL Unique ID."),
 "pipeline_name": ("A", "text", "Register pipeline name."),
 "topology_class": ("A", "text", "linear or areal."),
 "n_segments": ("C", "count", "Drawable segments contributing a straight-line length."),
 "straight_line_km": ("B", "km", "Published straight-line total through the located named points."),
 "authorized_length_km": ("A", "km", "Authorised length as printed in the register."),
 "ratio_published": ("C", "ratio", "Authorised length divided by straight-line length, as published."),
 "ratio_min_bound": ("C", "ratio", "Lowest ratio consistent with every centroid being displaced by up to the stated offset."),
 "ratio_max_bound": ("C", "ratio", "Highest such ratio."),
 "flag_published": ("C", "text", "sinuosity_flag as published in route_status.csv."),
 "flag_could_change": ("C", "TRUE/FALSE/NOT_ASSESSED", "Whether the 1.6 threshold falls inside the bound, so the flag is not robust to centroid displacement."),
 "reason": ("C", "text", "How the bound is constructed."),
 "offset_km": ("C", "km", "Displacement bound assumed, 3.6 km, the largest facility offset observed in the OpenStreetMap comparison."),
 "provenance_category": ("C", "text", "C. A bound, not a simulation; no coordinate is moved in any published file."),
})

add("centroid_sensitivity_state_coverage.csv", {
 "pipeline_id": ("A", "text", "PL Unique ID."),
 "pipeline_name": ("A", "text", "Register pipeline name."),
 "coverage_verdict": ("C", "text", "coverage_verdict as published in pipeline_state_coverage.csv."),
 "n_nodes": ("C", "count", "Named route points on this pipeline."),
 "n_nodes_unresolved": ("C", "count", "Route points without a coordinate."),
 "n_states_register": ("A", "count", "States the register lists for this pipeline."),
 "n_states_reached": ("C", "count", "States containing at least one located route point."),
 "verdict_depends_on_node_state": ("C", "TRUE/FALSE", "Whether the verdict is decided by which state a located node falls in, and so could move if a node crossed a boundary."),
 "assessable_from_this_dataset": ("C", "FALSE", "Always FALSE: deciding a border crossing needs a state-boundary polygon layer, which this dataset does not ship."),
 "reason": ("C", "text", "Why the question cannot be answered from the deposit."),
 "offset_km": ("C", "km", "Displacement bound the question is posed at."),
 "provenance_category": ("C", "text", "C."),
})

add("register_changes.csv", {
 "pl_unique_id": ("A", "text", "PL Unique ID as printed."),
 "pipeline_name": ("A", "text", "Pipeline name as printed."),
 "change_type": ("A", "text", "added, withdrawn or reclassified, between the two register releases."),
 "category_from": ("A", "text", "Category in the 31 December 2025 release, or NA if absent."),
 "category_to": ("A", "text", "Category in the 30 June 2026 release."),
 "operator": ("A", "text", "Operating entity as printed."),
 "authorisation_date": ("A", "YYYY-MM-DD", "Authorisation date as printed."),
 "authorised_length_km": ("A", "km", "Authorised length as printed."),
 "note": ("C", "text", "What the change means for a user joining the two releases."),
 "release_from": ("A", "YYYY-MM-DD", "Earlier register release."),
 "release_to": ("A", "YYYY-MM-DD", "Later register release."),
 "source_document": ("A", "text", "The two register PDFs the values were read from."),
 "provenance_category": ("A", "text", "A: read directly off the two register PDFs."),
})

add("register_subtotal_movements.csv", {
 "quantity": ("A", "text", "Subtotal printed in both releases."),
 "printed_from": ("A", "number", "Value printed in the 31 December 2025 release."),
 "printed_to": ("A", "number", "Value printed in the 30 June 2026 release."),
 "unit": ("A", "text", "km or count."),
 "movement": ("C", "number", "printed_to minus printed_from."),
 "release_from": ("A", "YYYY-MM-DD", "Earlier release."),
 "release_to": ("A", "YYYY-MM-DD", "Later release."),
 "source_document": ("A", "text", "The two register PDFs."),
 "provenance_category": ("A", "text", "A, except movement, which is C."),
})

# ------------------------------------------- rebuild in published-header order
rows, missing, carried, added = [], [], 0, 0
for path in sorted(glob.glob(os.path.join(DP, "*.csv"))):
    fname = os.path.basename(path)
    hdr = next(csv.reader(open(path, encoding="utf-8-sig", newline="")))
    for col in hdr:
        key = (fname, col)
        if key in have:
            rows.append(have[key]); carried += 1
        elif key in N:
            rows.append(N[key]); added += 1
        else:
            missing.append(key)

if missing:
    print(f"INCOMPLETE -- {len(missing)} published columns have no dictionary entry:")
    for f, c in missing[:40]:
        print(f"   {f}  ->  {c}")
    raise SystemExit(1)

# a documented pair that is no longer published must be dropped, not left behind
published = {(os.path.basename(p), c)
             for p in glob.glob(os.path.join(DP, "*.csv"))
             for c in next(csv.reader(open(p, encoding="utf-8-sig", newline="")))}
dropped = [k for k in have if k not in published]

with open(os.path.join(OUT, "data_dictionary.csv"), "w", encoding="utf-8", newline="") as f:
    w = csv.DictWriter(f, fieldnames=["file", "column", "provenance_category", "unit", "description"])
    w.writeheader(); w.writerows(rows)

print(f"data_dictionary.csv   {len(existing)} -> {len(rows)} entries")
print(f"   carried unchanged {carried}   newly added {added}   dropped {len(dropped)}")
if dropped:
    for f_, c_ in dropped:
        print(f"      - {f_}  {c_}")
print(f"   files documented  {len({r['file'] for r in rows})}")
