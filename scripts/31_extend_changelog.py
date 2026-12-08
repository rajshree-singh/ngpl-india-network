# -*- coding: utf-8 -*-
"""
31_extend_changelog.py  --  REVISION R1.

metadata/changelog.csv records every correction made to this dataset, with the
original value, the correction, the reason and the source. The revision makes
corrections and additions, so they are recorded here in the same eight columns.

Existing rows are never altered. Rows are appended.

Usage:  python 31_extend_changelog.py <v5_root> <out_dir>
"""
import csv, os, sys

ROOT, OUT = sys.argv[1], sys.argv[2]
os.makedirs(OUT, exist_ok=True)
path = os.path.join(ROOT, "metadata", "changelog.csv")
existing = list(csv.DictReader(open(path, encoding="utf-8-sig", newline="")))
COLS = ["date", "file", "field", "issue", "original", "correction", "reason", "source"]
if list(existing[0]) != COLS:
    raise SystemExit(f"INCOMPLETE -- changelog columns are {list(existing[0])}, expected {COLS}")

D = "2026-12-07"
NEW = [
dict(date=D, file="data_processed/node_vulnerability.csv; metadata/data_dictionary.csv",
     field="metric_certainty",
     issue=("The column labelled a node 'certain' when the stated and drawable "
            "topologies agreed about it. Both topologies are built from the same "
            "incomplete source and carry the same unverified interconnection "
            "assumption, so agreement between them says nothing about physical "
            "accuracy. It says only that the five missing coordinates do not move "
            "that node. The word 'certain' claimed more than the data supports."),
     original="metric_certainty, values 'certain -- the two graphs agree' / 'uncertain -- ...'",
     correction=("Column renamed stability_under_coordinate_missingness, values "
                 "'stable' / 'unstable', with wording that names coordinate "
                 "missingness as the cause and distinguishes it from physical "
                 "network vulnerability. No node changed side: the split is still "
                 "27 stable and 29 unstable."),
     reason="A label must not assert a kind of certainty the underlying test cannot establish.",
     source="Peer review of DIB-D-26-02682, reviewer 4 point 5 and reviewer 7 point 3."),

dict(date=D, file="data_processed/network_summary.csv; data_processed/node_vulnerability.csv",
     field="operational topology",
     issue=("Both published graphs mix pipelines in service with pipelines under "
            "construction, so both describe the AUTHORISED network rather than the "
            "operating one. Connectivity, redundancy and bridge counts computed "
            "over future infrastructure do not describe present-day resilience."),
     original="two graphs: stated (47 edges) and drawable (39 edges)",
     correction=("Third graph added, 'operational', over the 21 edges whose "
                 "pipeline the register records as Operational, keeping all 56 "
                 "nodes so the three are comparable. It has 36 components against "
                 "10, a largest component of 17 against 34, and 141 reachable "
                 "pairs against 579. node_vulnerability.csv gains eight "
                 "operational columns. No published value was altered."),
     reason="The authorised network and the operating network are different objects and were being reported as one.",
     source="Peer review of DIB-D-26-02682, reviewer 4 point 2 and reviewer 7 point 1."),

dict(date=D, file="data_processed/table3_geocoding_outcome.csv",
     field="Table 3",
     issue=("The published Table 3 reported 22 route points with exactly one "
            "in-state candidate and 19 with more than one. That is 41 of 56, so "
            "fifteen route points were unaccounted for in a table captioned as a "
            "partition by candidate count. Its second row also reported the error "
            "profile of the most-populous rule, which the Geocoding section states "
            "was rejected, while the caption presented the table as describing the "
            "rule that was used."),
     original="Exactly one 22 / More than one (most populous chosen) 19; 4 wrong by >25 km; largest error 945 km",
     correction=("Recomputed from node_geocode_review.csv over all 56 route points: "
                 "zero candidates 4, exactly one 33, more than one 19. Reports the "
                 "rule adopted, not the rule rejected: 51 coordinates assigned, 1 "
                 "recorded ambiguous, 44 compared against the working coordinate "
                 "table, largest disagreement 13.35 km, none above the 25 km "
                 "threshold. The figure 22 could not be reproduced from the "
                 "geocoding record by any subset and is not carried forward."),
     reason="A table captioned as a partition must cover every member, and must describe the method actually used.",
     source="Peer review of DIB-D-26-02682, reviewer 3 point 2, reviewer 4 point 4, reviewer 7 point 8."),

dict(date=D, file="README.md; manuscript",
     field="independent coordinate table",
     issue=("The geocoding rule and the Table 3 caption described "
            "data_raw/legacy_v0/legacy_node_coordinates.csv as 'an independent "
            "coordinate table'. It is the authors' own earlier working file: every "
            "row's legacy_source field reads 'v0 tables, provenance unknown', and "
            "the folder README describes it as coordinates of unknown provenance "
            "merged from two earlier node tables. It is not independent and cannot "
            "verify a coordinate. It decides 18 of the 56 coordinates."),
     original="an independent coordinate table",
     correction=("Described as the authors' earlier working coordinate table, of "
                 "unknown provenance, retained for corroboration and tie-breaking "
                 "only. Agreement with it is corroboration, not verification. Its "
                 "deposited path is given, and the evidence is stated: across the "
                 "18 nodes it decided, agreement runs 0.01 to 12.63 km, median "
                 "0.83 km, so the 25 km threshold never came close to binding."),
     reason="A source must not be called independent when the authors produced it themselves.",
     source="Peer review of DIB-D-26-02682, reviewer 4 point 4 and reviewer 7 point 7."),

dict(date=D, file="data_processed/pipeline_operations.csv; data_processed/operations_reporting_groups.csv",
     field="reporting_group_id",
     issue=("The MIS prints one figure covering Hazira-Vijaipur-Jagdishpur (17.03) "
            "and Dahej-Vijaipur (17.11). v3.0.0 records it against both identifiers, "
            "flagged is_merged_figure. A user summing gas_supplied_mmscmd across the "
            "file therefore double-counts it: the naive total is 662.40 MMSCMD where "
            "the correct total is 501.50, an overstatement of 160.90 MMSCMD."),
     original="is_merged_figure flag only; no aggregation-safe table",
     correction=("Column reporting_group_id added, naming the unit the regulator "
                 "reports on. New table operations_reporting_groups.csv, 68 rows, "
                 "carries each printed figure exactly once and is safe to sum. No "
                 "value in pipeline_operations.csv was altered, removed or divided; "
                 "node_throughput.csv already counted a merged figure once."),
     reason="A flag that naive aggregation does not honour is not enough to prevent the error it warns about.",
     source="Peer review of DIB-D-26-02682, reviewer 7 point 4."),

dict(date=D, file="data_processed/operations_utilisation_check.csv; data_processed/operations_utilisation_summary.csv",
     field="utilisation identity tolerance",
     issue=("The capacity-utilisation identity check recorded its outcome as free "
            "text and the manuscript described a row read out of place as breaking "
            "the identity 'by a wide margin'. Neither states the numerical tolerance "
            "that 'OK' represents, nor how many records passed, failed or could not "
            "be checked."),
     original="utilisation_check free text, e.g. 'OK (68.9 vs printed 69)'",
     correction=("Residuals recovered per row and summarised: 70 records, 60 passed, "
                 "0 failed, 10 not checked because an input is NA. Residual median "
                 "0.20, 95th percentile 1.00, maximum 2.00 percentage points, so the "
                 "tolerance the published data implies is 2.0 percentage points. The "
                 "standing rule is restated: a row with NA among the three figures is "
                 "not checked, never passed."),
     reason="A tolerance must be stated as a number, and recovered from the data rather than asserted.",
     source="Peer review of DIB-D-26-02682, reviewer 7 point 12."),

dict(date=D, file="data_processed/centroid_sensitivity_sinuosity.csv; data_processed/centroid_sensitivity_state_coverage.csv",
     field="centroid displacement sensitivity",
     issue=("Coordinates are settlement centroids and the OpenStreetMap comparison "
            "found facility offsets of 0.08 to 3.6 km, but nothing stated how far the "
            "derived flags move if every centroid is wrong by that much."),
     original="offsets reported; effect on derived flags not assessed",
     correction=("Bounds computed for the sinuosity flag: of 21 assessable pipelines, "
                 "5 have a flag that could flip at a 3.6 km displacement because their "
                 "ratio sits near the 1.6 threshold. The state-coverage half is NOT "
                 "assessed: deciding a border crossing needs a state-boundary polygon "
                 "layer which this dataset does not ship, and the file records that 23 "
                 "of 37 verdicts depend on which state a located node falls in rather "
                 "than estimating an answer."),
     reason="A sensitivity that cannot be computed from the deposit is reported as not computable, never estimated.",
     source="Peer review of DIB-D-26-02682, reviewer 6 point 6."),

dict(date=D, file="data_processed/register_changes.csv; data_processed/register_subtotal_movements.csv",
     field="register currency",
     issue=("The movement between the 31 December 2025 and 30 June 2026 register "
            "releases was stated in prose only, so a user could not join the two "
            "releases programmatically."),
     original="prose section 'Currency: the register after this release'",
     correction=("Two machine-readable tables published. Three identifier changes and "
                 "five printed subtotals, with all five arithmetic closures verified. "
                 "One observation is added: 21.24.NGPL Vijaipur-Bina carries an "
                 "authorisation date of 9 October 2025, before the release transcribed "
                 "here, yet does not appear in it, so the register is not necessarily "
                 "complete as at its own stated date."),
     reason="A comparison a user is expected to rely on should be a file, not a paragraph.",
     source="Peer review of DIB-D-26-02682, reviewer 7 point 15; PNGRB register releases of 31 Dec 2025 and 30 Jun 2026."),

dict(date=D, file="requirements.txt",
     field="dependency versions",
     issue=("requirements.txt declined to pin versions and claimed that 'the released "
            "package records the versions used'. No file in the deposit records them, "
            "so the claim was unsupported, and two reviewers asked for pinning."),
     original="pandas>=1.5, numpy>=1.23, ... with a note declining to pin",
     correction=("Versions pinned, Python version stated, and the unsupported claim "
                 "removed."),
     reason="Reproducibility claims must be either supported by the deposit or withdrawn.",
     source="Peer review of DIB-D-26-02682, reviewer 6 point 7 and reviewer 7 point 14."),
]

for r in NEW:
    if set(r) != set(COLS):
        raise SystemExit(f"INCOMPLETE -- a new row has columns {sorted(set(r))}")

out = existing + NEW
with open(os.path.join(OUT, "changelog.csv"), "w", encoding="utf-8", newline="") as f:
    w = csv.DictWriter(f, fieldnames=COLS); w.writeheader(); w.writerows(out)

print(f"changelog.csv   {len(existing)} -> {len(out)} rows   (+{len(NEW)})")
for r in NEW:
    print(f"   {r['date']}  {r['field']}")
