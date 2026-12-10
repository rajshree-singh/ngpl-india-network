# -*- coding: utf-8 -*-
"""
33_update_readme.py  --  REVISION R1: bring README.md to 5.0.0.

Targeted edits only. Every replacement must match exactly once or the script
stops: a README edited by fuzzy match is worse than one left alone.

Usage:  python 33_update_readme.py <v5_root>
"""
import os, sys

ROOT = sys.argv[1]
p = os.path.join(ROOT, "README.md")
s = open(p, encoding="utf-8").read()
before = len(s)

E = []

# ---------------------------------------------------------------- header block
E.append((
"""| Version | 3.0.0 (2026-10-01, corrected in place the same day — see §13) |
| DOI | [10.5281/zenodo.23077809](https://doi.org/10.5281/zenodo.23077809) — see §11 |
| Primary source | PNGRB, *Natural Gas Pipeline Networks in India — December 2025* |
| Coverage | 99 authorized natural gas pipelines; 37 in analytical scope; 27 in the graph; operational figures for 2 months |""",
"""| Version | 5.0.0 (2026-12-07) — peer-review revision; see §13 |
| DOI | [10.5281/zenodo.22810050](https://doi.org/10.5281/zenodo.22810050) (concept — all versions); this version is [10.5281/zenodo.24966861](https://doi.org/10.5281/zenodo.24966861) — see §11 |
| Primary source | PNGRB, *Natural Gas Pipeline Networks in India — December 2025* |
| Coverage | 99 authorized natural gas pipelines; 37 in analytical scope; 27 in the graph; **three topologies**; operational figures for 2 months |"""))

# ------------------------------------------------- §5.3, stale counts and the
# characterisation of the comparison table
E.append((
"""### 5.3 Corroboration

40 of 47 resolved nodes were cross-checked against an independent coordinate
table of unknown provenance, used only to disambiguate and to verify — never as
a published value.

| | |
|---|---|
| median offset | 0.76 km |
| 90th percentile | 5.32 km |
| maximum | 13.35 km (Koottanad) |
| disagreements > 25 km | **0** |""",
"""### 5.3 Corroboration

**This table is not independent, and the word was withdrawn in 5.0.0.**
`data_raw/legacy_v0/legacy_node_coordinates.csv` is the authors' own earlier
working file. Every row's `legacy_source` field reads "v0 tables, provenance
unknown", and the folder README describes it as coordinates of unknown
provenance merged from two earlier node tables. Agreement with it is therefore
**corroboration, not verification**: it is a second reading by the same hands,
not an external authority. It decides 18 of the 56 coordinates, because it is
the tie-break wherever more than one in-state candidate exists.

44 of the 51 resolved nodes were compared against it. It is never published as a
coordinate value.

| | |
|---|---|
| median offset | 0.86 km |
| 90th percentile | 6.57 km |
| maximum | 13.35 km (Koottanad) |
| disagreements > 25 km | **0** |

Across the 18 nodes the table actually decided, agreement runs 0.01 to 12.63 km,
median 0.83 km — so the 25 km tie-break threshold never came close to binding.

*(The counts and the first two percentiles above were stale in 3.0.0, which read
"40 of 47", 0.76 km and 5.32 km. They were carried from 2.0.1 and not recomputed
when four further nodes gained a comparison. Corrected here; see
`metadata/changelog.csv`.)*"""))

# ------------------------------------------------------------- §7 validation
E.append((
"""## 7. Validation

`scripts/10_validate_master.py` — **44 checks in seven groups**, exit code 0 only
when every check passes *and* no group is skipped.""",
"""## 7. Validation

5.0.0 adds `scripts/28_validate_revision_outputs.py` — **615 assertions in eight
groups**, with a 10-mutation self-test, gating everything the revision changed.
Its first group is the important one: it recomputes the two topologies published
in 3.0.0 and refuses to report anything about the new third topology unless all
sixteen published values reproduce exactly. A new number from code that cannot
reproduce the old ones is worthless.

`scripts/10_validate_master.py` — **44 checks in seven groups**, exit code 0 only
when every check passes *and* no group is skipped."""))

# ------------------------------------------------------------ §9 contents head
E.append((
"""data_processed/                              21 files, 311 columns""",
"""data_processed/                              30 files, 419 columns"""))

# ------------------------------------------------------- §13 new changelog head
E.append((
"""## 13. Change log

### 3.0.0 — correction applied in place, 1 October 2026""",
"""## 13. Change log

### 5.0.0 — peer-review revision, 7 December 2026

Revision of DIB-D-26-02682 in response to four referee reports. Nine changes,
each recorded as a row in `metadata/changelog.csv` naming the reviewer point
behind it. **No value published in 3.0.0 was altered**; columns and files were
added, one column was renamed, and one table was corrected.

- **A third topology.** 3.0.0 reported two graphs, `stated` (47 edges) and
  `drawable` (39 edges). Both mix pipelines in service with pipelines still being
  built, so both describe the network India has *authorised*, not the one it is
  *operating*. `operational` is added over the 21 edges whose pipeline the
  register records as Operational, keeping all 56 nodes so the three are
  comparable. It has **36 components against 10**, a largest component of **17
  against 34**, and **141 reachable pairs against 579**. Thirty-two of the 56
  route points have no operational edge at all, and 18 of the 21 operational
  edges are bridges.
- **`metric_certainty` renamed** `stability_under_coordinate_missingness`, values
  `stable` / `unstable`. Agreement between two graphs built from the same
  incomplete source is not physical accuracy; it shows only that the five missing
  coordinates do not move a node. No node changed side — still 27 and 29.
- **Table 3 corrected.** The published version covered 41 of 56 route points and
  reported the error profile of the most-populous rule, which §5.2 says was
  rejected, under a caption describing the rule that was used. Recomputed over
  all 56: zero candidates 4, exactly one 33, more than one 19.
- **"Independent coordinate table" withdrawn** — see §5.3.
- **`reporting_group_id`** added to `pipeline_operations.csv`, with
  `operations_reporting_groups.csv` beside it. Summing the pipeline file
  double-counts the merged MIS figure: 662.40 MMSCMD against a correct 501.50.
- **Utilisation tolerance stated**: 70 records, 60 passed, 0 failed, 10 not
  checked; residual median 0.20, maximum 2.00 percentage points.
- **Centroid sensitivity bounded** for the sinuosity flag — 5 of 21 assessable
  pipelines could flip at ±3.6 km. The state-coverage half is **not** assessed,
  because it needs a state-boundary layer this dataset does not ship.
- **Register changes published** as two machine-readable tables, with all five
  arithmetic closures verified.
- **Dependency versions.** `requirements.txt` previously declined to pin and
  claimed the package recorded the versions used; nothing in it did. It now
  points at `metadata/build_environment.csv`, written by
  `scripts/32_record_environment.py` on the machine that builds the release.

### 3.0.0 — correction applied in place, 1 October 2026"""))

for old, new in E:
    n = s.count(old)
    if n != 1:
        raise SystemExit(f"INCOMPLETE -- pattern matched {n} times, expected 1:\n"
                         f"{old[:140]}")
    s = s.replace(old, new)

open(p, "w", encoding="utf-8").write(s)
print(f"README.md updated: {len(E)} edits, {before} -> {len(s)} chars")
for i, (o, _) in enumerate(E, 1):
    print(f"   {i}. {o.splitlines()[0][:70]}")
