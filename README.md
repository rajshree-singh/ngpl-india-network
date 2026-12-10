# Indian Natural Gas Pipeline Network — Graph and GIS Dataset

**Status: RELEASED.** Every file in this record is complete and validated.
Section 9 lists exactly what is here; §9.2 lists what is deliberately not.

**One thing to read before using `gis/`.** The routes in `gis/` are straight
segments between named route points. They are labelled
`NOT_AN_ALIGNMENT = true` and they are **not** pipeline alignments. Distances
measured along them are not route distances, and anything overlaid on them —
hazard, population, land use — produces a figure about a line this project drew,
not about a pipeline (§8.1, §8.5, §8.8).

| | |
|---|---|
| Version | 5.0.0 (2026-12-07) — peer-review revision; see §13 |
| DOI | [10.5281/zenodo.22810050](https://doi.org/10.5281/zenodo.22810050) (concept — all versions); this version is [10.5281/zenodo.24966861](https://doi.org/10.5281/zenodo.24966861) — see §11 |
| Primary source | PNGRB, *Natural Gas Pipeline Networks in India — December 2025* |
| Coverage | 99 authorized natural gas pipelines; 37 in analytical scope; 27 in the graph; **three topologies**; operational figures for 2 months |
| Spatial reference | EPSG:4326 published; EPSG:7755 for all metric operations |
| Licence | CC BY 4.0 for data, MIT for code — see §11 |

---

## 1. What this dataset is

A machine-readable reconstruction of India's authorized natural gas pipeline
network, built from the Petroleum and Natural Gas Regulatory Board's periodic
NGPL register, with a node–edge graph representation, straight-segment route
geometry and node- and edge-level network measures.

It is intended for national-scale network analysis. It is **not** an engineering
dataset: it contains no surveyed alignments, no as-built centrelines, and no
facility coordinates. §8 states the limitations precisely.

## 2. Provenance categories

Every variable in this dataset belongs to exactly one category, and the category
is recorded in `metadata/data_dictionary.csv`. This separation is the dataset's
central discipline.

| | Category | Meaning |
|---|---|---|
| **A** | Source-derived | Transcribed from the PNGRB register or another cited document. Pipeline IDs, names, operators, lengths, capacities, authorization dates, states. |
| **B** | GIS-derived | Computed from spatial data. Route lengths, buffer intersections, zonal statistics. |
| **C** | Derived analytical | Computed from A and/or B. Exposure scores, graph metrics, centrality. |

A Category-C value must never occupy a Category-A column. This rule was violated
once during development and is now enforced by an automated check (§7).

## 3. Scope — why 99, 37 and 27

Three nested populations, each with a stated inclusion rule.

**99 pipelines — the authoritative universe.** Every distinct `PL Unique ID` in
the December 2025 register, across all nine of its tables. Published in full so
that nothing is silently excluded.

**37 pipelines — the analytical scope** (`in_graph_scope = TRUE`). All
**Common Carrier** pipelines: 21 operational, 10 under construction, 6 under
construction via Section 42. Common Carrier is the only subset whose boundary is
defined by a criterion the source itself states, and it sums exactly to the
32,702 km national transmission grid the register publishes on page 1. The 18
tie-in and 44 dedicated pipelines are excluded because they are single-consumer
spurs and field connections (0.2–194 km), not network elements.

**27 pipelines — the v1 graph** (`in_graph_v1 = TRUE`). The Common Carrier
pipelines that are **linear**. The remaining 10 are **areal** — "Assam Regional
Network", "KG Basin Network", "High Pressure Gujarat Gas Grid" and others name a
*service area*, not a route. The register gives them no endpoints even in
principle, so they cannot be given nodes without inventing them. They are
retained in the master table, flagged, and deferred to a documented v2.

## 4. The node provenance rule

**The only place the register states a route point for a Common Carrier pipeline
is that pipeline's own name.** "Kochi-Koottanad-Bangalore-Mangalore" *is* the
source stating that route, in that order — and it supplies segment ordering as
well as node identity.

Nothing else in the register gives a route point. An earlier version of this
dataset carried a `Start Point` / `End Point` / `Intermediate Points` field
containing ~65 place names; a full-text search established that **39 of them
appear nowhere in the source**, and roughly 10 more appear only as the names of
CGD Geographical Areas, which are not route points. All 63 are listed in
`data_processed/unsourced_locations.csv` with the pipelines that used them. They
are excluded from the graph and published rather than deleted, so that "why is
Rajahmundry not a node?" has a documented answer.

## 5. Coordinates

Node coordinates come from the **GeoNames** gazetteer (`IN.txt`), downloaded
once and cited in `data_raw/external/SOURCES.md` with URL, size, SHA-256 prefix,
licence and access date.

**They are populated-place centroids. They are not pipeline facility locations,**
and every row says so in `coordinate_accuracy`. Hazira the settlement is not the
Hazira LNG terminal.

### 5.1 State-constrained matching

A place name alone is not geocodable. *Dwarka* is a town in Gujarat and a
district of Delhi with 220× the population; *Maharajganj* exists in Uttar
Pradesh, Bihar and Tripura. Every lookup is therefore constrained by the
register: a node may only match a gazetteer entry inside one of the states its
own pipeline is recorded as passing through (Category A, verified in Step 1).

### 5.2 Homonym resolution

The state constraint is necessary but **not sufficient**. A homonym inside an
allowed state still has to be resolved, and it is never resolved by population
size. Measured against the independent legacy coordinate table:

| candidates in allowed states | nodes | wrong by >25 km | worst error |
|---|---|---|---|
| exactly one | 22 | 0 | 13 km |
| more than one | 19 | 4 | **945 km** |

Selecting by population placed *Hazira* in Haryana rather than Gujarat, 945 km
from the true location, because pipeline 17.03 genuinely passes through Haryana
and the state filter could not reject it. The rule now is:

1. exactly one in-state match → accept;
2. more than one, and an independent coordinate agrees within 25 km → accept the
   nearest, recorded as *two independent sources concur*, with the distance;
3. otherwise → **AMBIGUOUS**, reported, never guessed.

### 5.3 Corroboration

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
`metadata/changelog.csv`.)*

Seven resolved nodes have **no independent corroboration** — Dwarka,
Hazaribagh, Jammu, Jamnagar, Nellore, Ranchi, Vijayawada. Each matched a unique
in-state gazetteer entry, which is the strongest single-source evidence
available, but it remains a single source.

### 5.4 Name variants

Accepted variants are recorded in the build script with a reason, and each was
confirmed by *both* name similarity and spatial agreement:

| register | gazetteer | offset | reason |
|---|---|---|---|
| Bangalore | Bengaluru | — | official renaming, 2014 |
| Mangalore | Mangaluru | — | official renaming, 2014 |
| Tuticorin | Thoothukudi | — | official renaming, 2018 |
| Bhatinda | Bathinda | — | register spelling |
| Hissar | Hisar | — | register spelling |
| Mehsana | Mahesana | 1.99 km | official spelling |
| Taloja | Taloje | 1.74 km | Taloja MIDC, Raigad district |
| Dhamra | Dhamara | 5.59 km | Dhamra port, Bhadrak district |
| Ennore | Ennur | 3.76 km | now part of Chennai; port renamed Kamarajar |

## 6. Coordinate reference systems

| Use | CRS |
|---|---|
| Published geometry | EPSG:4326 |
| Length, area, buffering | **EPSG:7755** (WGS 84 / India NSF LCC) |

EPSG:3395 (World Mercator) must not be used for metric work here. A 5 km buffer
built in it has a true half-width of 4.5–4.9 km varying with latitude, and
inflates route length by up to 9%.

## 7. Validation

5.0.0 adds `scripts/28_validate_revision_outputs.py` — **800 assertions in ten
groups**, with a 10-mutation self-test, gating everything the revision changed.
Its first group is the important one: it recomputes the two topologies published
in 3.0.0 and refuses to report anything about the new third topology unless all
sixteen published values reproduce exactly. A new number from code that cannot
reproduce the old ones is worthless.

`scripts/10_validate_master.py` — **44 checks in seven groups**, exit code 0 only
when every check passes *and* no group is skipped.

1. Shape and keys
2. Category totals reproduced against page 1 of the register
3. All seven per-table subtotals, authorized and operating
4. No fabricated values — every NA carries a specific explanation
5. Provenance completeness — every row cites a table and row number
6. **Independent cross-check** against a separate transcription of the source
7. **Row-span verification** against the PDF text — date, capacity and operator
   each checked inside that row's own span

Groups 6 and 7 are the only ones that compare the data against a source
independent of the file being checked. If either is skipped the summary reports
`INCOMPLETE`, never success. Internal consistency alone would pass on a silently
altered capacity, a swapped operator, or a length exchanged between two
pipelines in a way that preserves the subtotal.

`scripts/11_validate_nodes.py` — **23 checks in five groups**. Group 5 does not
trust the stored `legacy_delta_km`: it recomputes every offset from the
independent coordinate table, because a coordinate can be moved without its
metadata being updated, and a stale stored number would conceal exactly that.

`scripts/12_validate_routes.py` — **47 checks in six groups**. The load-bearing
one is group 2: the set of vertices in `pipeline_routes.geojson` must be a
**subset** of the set of resolved node coordinates. If it holds, no coordinate in
the route file was invented, moved or interpolated. Group 4 recomputes every
geodesic length from the geometry rather than reading the stored value.

Every validator was mutation-tested — the output is deliberately corrupted N ways
and each corruption must be rejected. A validator that has never failed has not
been shown to work. The table of counts, and which harnesses ship, is below.

`scripts/13_validate_tables.py` — **52 checks in five groups**, covering the
states, coverage, offtake and edge tables. Two carry the step. **S-12** recomputes
every coverage verdict from the master, the node candidates and the node table and
rejects the stored value if it disagrees, because a finding that says "the source
contradicts itself" must be reproducible from the inputs rather than asserted by
the file making the claim. **O-02** is the offtake closure proof (below).

`scripts/15_validate_vulnerability.py` — **49 checks in five groups**. Its group 2
recomputes every graph metric with **networkx** and requires exact agreement on
the discrete measures and agreement to 1e-9 on betweenness. That cross-check
exists because `14_build_vulnerability.py` implements components, articulation
points, bridges and betweenness by hand so a reviewer can read them; a
hand-rolled graph algorithm that nothing has checked is not evidence. If networkx
is absent the group is SKIPPED and the script exits non-zero — never reported as
a pass.

**It immediately earned its place.** The hand-written betweenness was exactly
twice the correct value: on an undirected graph Brandes visits every pair from
both ends, so the accumulated score must be halved before normalising. The error
changed no ranks, so nothing in the printed output looked wrong. Only the
independent implementation caught it.

Four validators run their own self-test with `--mutate`. **Only those four counts
are reproducible from this record. Do not cite a figure for the other two.**

| validator | mutations | caught | harness in this record? |
|---|---|---|---|
| `10_validate_master.py` | — | — | **no.** Mutation testing shaped it (§7 of the file records a changed capacity and a swapped operator both passing a weaker test) but the harness was not kept |
| `11_validate_nodes.py` | — | — | **no.** Same: the note above group 5 records a stored `legacy_delta_km` letting Hazira move to Haryana undetected |
| `12_validate_routes.py` | 14 | 14 | yes |
| `13_validate_tables.py` | 15 | 15 | yes |
| `15_validate_vulnerability.py` | 15 | 15 | yes |
| `17_validate_dictionary_coverage.py` | 8 | 8 | yes, one mutation per rule |
| `21_validate_operations.py` | 7 | 7 | yes |

An earlier version of this README credited `10_validate_master.py` with 13 caught
mutations and printed the table twice, once truncated. The figure was not
reproducible from anything in the record, so it has been withdrawn rather than
restated. See `metadata/changelog.csv`.

Two of these checks were written after a mutation escaped. `O-13` exists because
re-pointing a CGD tap-off from one GAIL pipeline to another GAIL pipeline passed
every check: the operator still matched. The table now stores the register's own
pipeline name alongside the ID, copied from the master, so an altered ID leaves a
name that no longer belongs to it.

### 7.1 A trap that affects every CSV here

Pandas' default `na_values` list contains the literal string `NA`. A column
written with an explicit `NA` sentinel is read back as `NaN`, and `.astype(str)`
then yields `"nan"`. Four of the NA-discipline checks — the ones whose whole
purpose is to stop a missing value being written as `0` — silently tested nothing
until this was found. Validators in this package therefore read with
`keep_default_na=False, na_values=[], dtype=str` and coerce numeric columns by
name. **Validate the bytes on disk, not a library's interpretation of them.**

### 7.2 Closure proofs

Three totals printed in the register are reproduced by transcriptions built
independently of them. A reader can check each against the public PDF without
running any code — which is worth more than any number of internal assertions.

| what | register prints | this dataset | source |
|---|---|---|---|
| Common Carrier length | 32,702 km | 32,702.2 km | p.1 |
| Tie-in length | 792 km | 792.31 km | p.1 |
| Dedicated length | 779 km | 779.335 km | p.1 |
| Operational CGD tap-offs | 558 km | 558.032 km | p.13 |
| Under-construction CGD tap-offs | 558 km | 557.802 km | p.18 |

## 8. Known limitations

Stated as limitations, not defects — a limitation is documented, a defect is not.

**8.1 There are no route alignments.** No surveyed or as-built centreline exists
in this dataset or in any source available to it.

The parametric-arc geometry of earlier versions is **rejected and removed**: it
left Indian territory, passing through Nepal and several hundred kilometres into
the Bay of Bengal and Arabian Sea.

`gis/pipeline_routes.geojson` replaces it with straight **geodesic segments
between the gazetteer points the register names in each pipeline's own title**.
Every feature carries `geometry_type = "reconstructed_straight_segment"` and
`NOT_AN_ALIGNMENT = true`. It is a reading aid and a basis for coarse national
analysis. It is not a right of way and must not be used for routing, land
matters, encroachment, or any distance-to-pipeline figure presented as fact.

Whether OpenStreetMap could supply real alignments was tested directly
(`06_survey_osm_pipelines.py`) and the answer is no: of 30 in-scope pipeline
names probed against OSM `man_made=pipeline` features, **2 matched**. One
pipeline is well covered — Kochi–Koottanad–Bangalore–Mangalore, whose OSM
fragments total roughly 913 km against 1,104 km authorized. That survey has two
defects of its own, recorded here rather than quietly dropped: its south-eastern
quadrant failed with HTTP 429 and was never retried, so its totals are floors
rather than totals; and its bounding boxes extend past the national border, so
its results include two pipelines in Qinghai, China. Neither defect changes the
finding, which rests on the name-match test, not the totals.

An earlier working version carried a 5 km corridor buffer and seismic,
population and flood exposure tables built on the rejected geometry. None of
them is in this record; see §9.2 for why they were not rebuilt.

**8.2 Coordinates are settlement centroids, not facilities.** See §5.

**8.3 The graph covers 27 of 37 in-scope pipelines.** See §3.

**8.4 Five of the 56 nodes have no coordinate** — *Vijaipur*, *Chainsa*,
*Maharajganj*, *Kanai Chhata*, *Panitar*.

*Vijaipur* is a GAIL facility rather than a settlement and is genuinely absent
from a populated-place gazetteer: the three exact name matches lie 158, 500 and
633 km away and are different places. It requires a separately cited source, and
it is the consequential one — an interconnection on three pipelines (17.03,
17.11, 5.03), and the sole cause of five of the eight gapped segments.
*Chainsa*, *Maharajganj* (Tripura), *Kanai Chhata* and *Panitar* have no
defensible candidate.

All five are **published as rows** with `coordinate_status` set, not dropped, so
that the route and edge tables can express the gap rather than conceal it.

**8.5 There are no hazard, exposure or risk measures in this record.** No
column here scores seismic, flood or population exposure, and none should be
inferred from what is here. An earlier working version had such fields; they
were built on geometry this project rejected (§8.1) and were not rebuilt (§9.2).
Anyone adding such a layer should attach it to the node coordinates or to the
register's own per-pipeline state list, never to the straight segments in
`gis/`, and should note that 5 of 56 nodes have no coordinate at all (§8.4) and
10 of 37 in-scope pipelines have no route representation (§8.3).

**8.6 Length semantics.** The register publishes authorized, operating and
under-construction length separately; all three are carried as distinct fields
and none is overwritten by a computed value.

**8.7 Single-snapshot model.** The dataset represents the December 2025 register.
Authorizations are amended over time — pipeline 5.11's terminus changed from
Shrirampur to Panitar in 2022 — and this model cannot express that history.
Earlier releases of the same register (§10) are used to verify and to date
changes, never to contribute rows.

**8.8 For eight pipelines the register contradicts itself, and the route points
it names are demonstrably incomplete.**

The register states a Common Carrier pipeline's route points only in its name,
and the states it crosses in a separate column. Those two facts must agree.
`pipeline_state_coverage.csv` compares them for all 27 linear pipelines.

For **eight**, every named point is located and yet the register records states
that none of them enters. The clearest case is `5.08`, named *Ennore-Tuticorin* —
both in Tamil Nadu — while the register also records Karnataka, Andhra Pradesh
and Puducherry. A route between two Tamil Nadu towns cannot enter those states.

| pipeline | name | states recorded that no named point enters |
|---|---|---|
| 17.12 | Dadri-Bawana-Nangal | Haryana, Himachal Pradesh, Uttarakhand |
| 5.08 | Ennore-Tuticorin | Andhra Pradesh, Karnataka, Puducherry |
| 17.15 | Kochi-Koottanad-Bangalore-Mangalore | Puducherry, Tamil Nadu |
| 5.01 | Mehsana-Bhatinda | Haryana, Rajasthan |
| 5.13 | Mumbai-Nagpur-Jharsuguda | Chhattisgarh, Madhya Pradesh |
| 17.05 | Dahej-Uran-Panvel-Dabhol | Dadra & Nagar Haveli and Daman & Diu |
| 17.04 | Kakinada-Hyderabad-Uran-Ahmedabad | Karnataka |
| 17.16 | Dabhol-Bangalore | Goa |

This is a **source-internal** result: it uses nothing but two columns of the
public PDF, and needs no gazetteer, no third party and no code to verify.

**The register itself supplies the confirmation.** In the under-construction CGD
table (p.17) the same pipeline 5.08 is written not as "Ennore-Tuticorin" but as
the acronym **`ETBPNMTPL`** — seven initials where the name in Table 1 gives two —
and the row recording it is *Puducherry District* tapping off it directly. The
document therefore contains, in two different tables, both the short name and
evidence that the short name is not the whole route.

**A second, independent signal agrees.** Comparing each pipeline's authorised
length against the geodesic through its named points flags ten pipelines above a
ratio of 1.6 — 17.12 at 2.62, 5.08 at 2.60, 5.01 at 2.51. **Six pipelines are
flagged by both tests**, which are computed from entirely different columns.

**Four pipelines cannot be judged and are NOT counted** — 17.03, 17.09, 5.03 and
5.11. Each has a node with no coordinate, and an unlocated node is
indistinguishable from an unnamed route point. 17.03 appears to miss Madhya
Pradesh only because Vijaipur is unresolved, and Vijaipur is *in* Madhya Pradesh.
Counting those would be reporting our own missing data as a discovery about the
source. Check `S-14` fails the build if any such row is ever promoted to a
finding.

**What this does and does not establish.** It establishes that these pipelines
have route points the register does not name. It does **not** establish where
those points are. `straight_line_total_km` must therefore not be used as a length
estimate for any of the eight.

**8.9 One unlocated node carries most of the topological cost.** *Vijaipur* has
degree 5 — the second-busiest point in the network after Uran — and no
coordinate. Over the edges the register states, the graph has 10 components; over
the edges that can be drawn, 17. Locating Vijaipur alone would merge 4 of those
7 lost components. The drawable-component count is an artefact of missing
coordinates and must never be reported as network fragmentation; both counts are
published side by side for that reason.

**8.10 The network graph assumes that pipelines sharing a place name are
connected there, and the register never says so.** Uran is named by 17.04, 17.05,
17.14 and 17.19, so this graph has those four pipelines meeting at Uran. The
register gives each pipeline's route points and nothing about physical
interconnection. The inference is reasonable — these are major terminals and a
grid is only useful if it interconnects — but it is an inference. If two
pipelines pass through the same town without a tie-in, the graph contains a
connection that does not exist and every figure in §8.11 shifts. Every row of
`node_vulnerability.csv` and `edge_criticality.csv` carries this in
`interconnection_basis`. **This is the largest single threat to the validity of
the vulnerability analysis.**

**8.11 The network has almost no redundancy, and its third most central point is
one we cannot locate.** All figures are Category C and are published twice —
over the topology the register states, and over the topology this dataset can
draw. Quoting one without the other misleads in opposite directions.

| | register's topology | drawable |
|---|---|---|
| edges | 47 | 39 |
| components | 10 | 17 |
| largest component | 34 nodes | 24 nodes |
| articulation points | 27 | 23 |
| bridges | 44 of 47 | 39 of 39 |

**44 of 47 segments are bridges** — cutting any one of them disconnects part of
the network. The reconstructed graph is very nearly a tree. Whether the physical
system is equally fragile cannot be answered from the register, because the
register does not describe interconnection (§8.10).

Ranked by betweenness on the register's own topology, the three most central
points are **Uran** (degree 6, 345 node pairs lost on removal), **Dahej** (272)
and **Vijaipur** (242). Vijaipur is third of 56 — and it is one of the five nodes
with no coordinate. On the drawable graph it falls to rank 24, a shift of 21
places, purely because the data cannot place it.

That is the finding: **the point this network most depends on is the one a
populated-place gazetteer does not contain**, because it is an industrial
facility rather than a settlement. The other four unlocated nodes are degree-1
leaves and cost the analysis almost nothing. The failure is concentrated, not
diffuse.

29 of 56 nodes have metrics that differ between the two graphs and are labelled
`uncertain` in `metric_certainty`. For those, no single figure should be quoted
without its range.

## 9. Contents

This block lists **every file in the record and nothing else.** Inputs that the
scripts retrieve rather than redistribute are in §9.1; files not included in this
version are in §9.2. An earlier release of this README listed four files here
that are not in the record, including the source PDF — see `metadata/changelog.csv`.

```
data_raw/                                    immutable after ingest
  external/SOURCES.md                        publisher, licence, checksums  COMPLETE
  legacy_v0/                                 superseded versions, preserved COMPLETE

data_processed/                              32 files, 440 columns
  pipeline_master.csv          99 rows, 20 cols, 44/44 checks passing       COMPLETE
  pipeline_topology.csv        37 rows; 27 linear / 10 areal                COMPLETE
  node_candidates.csv          74 waypoint rows, 56 distinct names          COMPLETE
  unsourced_locations.csv      63 excluded locations, with reasons          COMPLETE
  node_geocode_review.csv      every candidate + evidence, for audit        COMPLETE
  pipeline_nodes.csv           56 nodes, 51 resolved, 23/23 checks passing   COMPLETE
  route_segments.csv           47 waypoint pairs; 39 drawable, 8 gapped      COMPLETE
  route_status.csv             37 rows; geometry status per pipeline         COMPLETE
  pipeline_states.csv          157 rows, one per pipeline x state, Cat. A     COMPLETE
  pipeline_state_coverage.csv  37 rows; the s8.8 finding, Category C          COMPLETE
  pipeline_offtakes.csv        115 CGD tap-offs; closes on 558 km twice       COMPLETE
  pipeline_edges.csv           47 edges; 8 published without geometry         COMPLETE
  node_vulnerability.csv       56 nodes; every metric on both graphs, Cat. C   COMPLETE
  edge_criticality.csv         47 edges; bridge status on both graphs          COMPLETE
  network_summary.csv          3 rows, one per graph (stated/drawable/operational) COMPLETE
  node_missingness_sensitivity.csv  56 rows; cost of one missing coordinate   COMPLETE
  ranking_agreement.csv        2 rows; stated vs drawable rank agreement      COMPLETE
  pipeline_operations.csv      70 rows; gas supplied and utilisation, 2 months COMPLETE
  node_incident_gas_supply.csv 112 rows; incident-pipeline supply at each node COMPLETE
  centrality_vs_incident_supply.csv 2 rows; does structure track reported use? COMPLETE
  operations_reporting_groups.csv 68 rows; deduplicated, safe to sum          COMPLETE
  table2a_operational_betweenness.csv 9 rows; betweenness on all three graphs COMPLETE
  operations_source_disagreements.csv  4 rows; where PNGRB documents differ   COMPLETE

gis/
  pipeline_routes.geojson      24 features, 39 segments, 47/47 checks        COMPLETE

metadata/
  changelog.csv                substantive corrections, with sources        COMPLETE
  data_dictionary.csv          all 311 published columns, with category     COMPLETE

scripts/                       27 files; numbered, deterministic, in order  COMPLETE
  ngpl_paths.py                package root + the shared state normaliser
```

### 9.1 Inputs retrieved, not redistributed

These three are **not in the record** and must be obtained before the steps that
need them will run. This is a licensing constraint, not an omission; see
`LICENSE-DATA.md`.

| Input | Where it goes | How to get it | What needs it |
|---|---|---|---|
| `20251231_NGPL.pdf` | `data_raw/` | `https://www.pngrb.gov.in/eng-web/data-bank.html` — PNGRB's own terms apply | `10_validate_master.py` group 7 (5 of its 44 checks). Without it that script prints `INCOMPLETE`, **which is correct behaviour, not a failure** |
| GeoNames `IN.txt`, `admin1CodesASCII.txt` | `data_raw/external/gazetteer/` | `scripts/00b_fetch_gazetteer.py` downloads both and writes checksums to `SOURCES.md` | steps 04, 04b, 05 |
| OSM extract | not stored | `scripts/06_survey_osm_pipelines.py` queries Overpass at run time | step 06 only, which is **evidence, never data** (§8.1) |

The OSM survey output is deliberately absent: OSM is ODbL and this record is
CC BY 4.0, so redistributing a derived extract here would be a licence conflict.
`.gitignore` records the reason.

### 9.2 Not included in this version

Named here so that nothing in the record advertises a file that does not exist.
None of these is required by any published value or figure.

- **Hazard, population and flood exposure layers**, and the integrated analytical
  table that would join them. A seismic layer was designed as IS 1893 zones
  cross-checked against GSHAP peak ground acceleration; it is not published
  because the cross-check could not be obtained, and a single hand-read hazard
  layer with no independent check does not meet the standard the rest of this
  record is held to. Attaching hazard to the straight-line geometry in
  `pipeline_routes.geojson` would in any case produce fictitious exposure
  lengths, because that geometry is a reconstruction between waypoints and not a
  surveyed route (§8.1).
- **A 5 km corridor buffer.** Same reason: a buffer around reconstructed
  geometry would look like a right-of-way and is not one.

## 10. Reproduction

```bash
python scripts/00b_fetch_gazetteer.py        # downloads GeoNames, writes SOURCES.md
python scripts/01_build_pipeline_master.py   # the 99-row authoritative universe
python scripts/10_validate_master.py         # gate — must print ALL CHECKS PASSED
python scripts/03_build_node_candidates.py   # topology + node names from the source
python scripts/04_geocode_nodes.py           # state-constrained geocoding
python scripts/04b_resolve_unresolved.py     # evidence for anything unresolved
python scripts/11_validate_nodes.py          # gate — must print ALL CHECKS PASSED
python scripts/05_resolve_facility_nodes.py  # facility audit (OSM, evidence only)
python scripts/06_survey_osm_pipelines.py    # alignment survey (evidence only)
python scripts/07_build_routes.py            # reconstructed route geometry
python scripts/12_validate_routes.py         # gate — must print VALIDATION PASSED
python scripts/02_build_pipeline_states.py   # states, long format + the §8.8 finding
python scripts/08_build_offtakes.py          # CGD tap-offs, closes on 558 km
python scripts/09_build_edges.py             # the graph edge list
python scripts/13_validate_tables.py         # gate — must print VALIDATION PASSED
python scripts/14_build_vulnerability.py     # centrality, cut points, bridges
python scripts/15_validate_vulnerability.py  # gate — needs networkx installed
python scripts/16_missing_node_sensitivity.py       # cost of one missing coordinate
python scripts/17_validate_dictionary_coverage.py   # gate — metadata, not data
python scripts/18_extract_mis.py <mis.pdf> <YYYY-MM> <dir>  # read a MIS report
python scripts/19_join_operations.py ...            # attach flow to pipelines
python scripts/20_build_throughput.py ...           # throughput per node
python scripts/21_validate_operations.py            # gate — steps 18 to 20

# validator self-tests — each must catch every mutation
python scripts/12_validate_routes.py --mutate   # 14/14
python scripts/13_validate_tables.py --mutate   # 15/15
python scripts/15_validate_vulnerability.py --mutate  # 15/15
python scripts/17_validate_dictionary_coverage.py --mutate  # 8/8
python scripts/21_validate_operations.py --mutate           # 7/7
```

**59 mutations ship and all 59 are re-runnable by you.** Scripts 10 and 11 have
no `--mutate` harness. Mutation testing did shape them — the comment at
`10_validate_master.py` §7 records that a "value occurs somewhere in the PDF"
test accepted a changed capacity, because `86` occurs inside other numbers, and a
swapped operator, because `GAIL` occurs on neighbouring rows; the note in
`11_validate_nodes.py` records that a stored `legacy_delta_km` let Hazira be moved
to Haryana undetected, which is why group 5 recomputes it. Both findings are in
the code. Neither harness is included, so do not read a figure for those two.

**Step 10 will print `INCOMPLETE` until you put the source PDF in `data_raw/`.**
That is the validator working, not failing: 5 of its 44 checks verify the
transcription against the PDF's own row spans, and it refuses to report
`ALL CHECKS PASSED` while any group is skipped. The PDF is not redistributed
here (§9.1). The other four validators run on the record alone and pass:
23, 47, 52 and 49 checks respectively — 215 in total across the five.

**Step 17 checks the metadata, not the data.** It compares
`metadata/data_dictionary.csv` against the real headers in `data_processed/` in
both directions — every published column documented, every documented column
published, orders agreeing, every category in {A, B, C}, no duplicates. It exists
because `node_geocode_review.csv` was once published with none of its 26 columns
documented and no check noticed.

**Paths need no configuration.** `scripts/ngpl_paths.py` resolves the package
root as the parent of the folder it sits in, so the package runs unchanged from a
Windows desktop, a Linux path, a Google Drive mount or a git clone. Setting
`NGPL_ROOT` overrides it, which lets a reviewer point the scripts at a copy
without editing anything. The resolved root and the reason for it appear in every
"missing input" message, so a path problem never presents as a data problem.

`ngpl_paths.py` also holds the single copy of the state-name normaliser. Three
separate hand-written copies existed at one point and each was separately wrong:
`Meghalaya & Sikkim` is two states, `UT of Jammu & Kashmir` is one, `UT of Dadra
& Nagar Haveli and Daman & Diu` is one containing two ampersands and the word
"and", and pipeline 17.18 prints the city `Agartala` in the states column. Any
splitter that reaches for `&` before consuming those compounds returns the wrong
count.

The register tables are transcribed as literal data inside
`01_build_pipeline_master.py` rather than extracted programmatically. The source
PDF is word-processor generated, with merged cells, split headers and intra-word
line breaks; automated table extraction on it fails silently. The script is
therefore itself the transcription record, and its correctness is demonstrated by
reproducing the register's own published subtotals — a check any reader can
verify against the public PDF without running the code.

## 11. Sources, licence and citation

### Every source used, and what each one contributed

All PNGRB documents are listed on one page, `https://www.pngrb.gov.in/eng-web/data-bank.html`,
which carries the current releases and the archive alike. Each file is served from
`https://www.pngrb.gov.in/data-bank/<filename>.pdf`; the two URLs are not
interchangeable -- the first is the page a reader browses, the second is where the
files themselves live. Direct URLs, each one opened and checked on 1 October 2026:

| Document | URL |
|---|---|
| *PNGRB MIS Report: NGPL*, month of October 2025 | `https://www.pngrb.gov.in/data-bank/20251031-NGPL-MIS-Report.pdf` |
| *PNGRB MIS Report: NGPL*, month of July 2026 | `https://www.pngrb.gov.in/data-bank/20260731-NGPL-MIS-Report.pdf` |
| *PNGRB MIS Report: CGD*, month of July 2026 | `https://www.pngrb.gov.in/data-bank/20260731-CGD-MIS.pdf` |

| # | Document or dataset | Publisher | What it gave this dataset |
|---|---|---|---|
| 1 | *Natural Gas Pipeline Networks in India*, **31 December 2025** | PNGRB | **The primary source.** Every Category-A value: the 99 pipelines, names, operators, authorisation dates, lengths, capacities, states, and the 115 city-gas tap-offs |
| 2 | *Natural Gas Pipeline Networks in India*, **30 June 2026** | PNGRB | Currency check (§8.7). Confirms all 99 identifiers survive and the register has grown to 101 |
| 3 | The same register, **4 earlier releases** — 2 Dec 2022, 23 May 2022, 25 Jun 2021, 27 Aug 2020 | PNGRB | Verification of readings only. Never used to add a row |
| 4 | *PNGRB MIS Report: NGPL*, month of **October 2025** | PNGRB, Statistics Division | Gas supplied, capacity utilisation, determined capacity, operating length |
| 5 | *PNGRB MIS Report: NGPL*, month of **July 2026** | PNGRB, Statistics Division | The same figures nine months later, giving two independent snapshots |
| 6 | *PNGRB MIS Report: CGD*, month of **July 2026** | PNGRB, Statistics Division | Independent check on the 91 Geographical Area identifiers; 89 of 91 appear in its 308 areas |
| 7 | GeoNames `IN.txt`, `admin1CodesASCII.txt` — `https://www.geonames.org/` | GeoNames (CC BY 4.0) | Every Category-B value: the node coordinates |
| 8 | District Faridabad, Police Station Chhainsa — `https://faridabad.nic.in/` | Government of Haryana | The official spelling and district of Chhainsa. No coordinate assigned |
| 9 | EOI, GAIL Complex Vijaipur — `https://www.gailonline.com/` | GAIL (India) Limited | That Vijaipur is a GAIL facility in Guna district. No coordinate assigned |
| 10 | OpenStreetMap — `https://www.openstreetmap.org/` (ODbL) | OSM contributors | Alignment survey, **evidence only**, not redistributed (§8.1) |
| 11 | Natural Earth 1:10m, India point-of-view edition — `https://www.naturalearthdata.com/` | Natural Earth | Country outline on Figure 1 only |
| 12 | EPSG Geodetic Parameter Dataset — `https://epsg.org/` | IOGP | CRS definitions: EPSG:4326 and EPSG:7755 |

Six of the twelve are publications of the same regulator. Documents 1 to 3 are
releases of one register; 4 to 6 are a different series entirely, issued monthly
by PNGRB's Statistics Division, carrying operational figures the register does
not contain.

**Software** whose results are published here: NetworkX (the independent
cross-check of every graph measure), SciPy (Spearman and Kendall correlations),
pdfplumber (ruled-line reading of the MIS tables), pyproj (geodesic lengths).

**Primary.** Petroleum and Natural Gas Regulatory Board (PNGRB), *Natural Gas
Pipeline Networks in India — December 2025*. Earlier releases used for
verification: 2 December 2022, 23 May 2022, 25 June 2021, 27 August 2020, from
`https://www.pngrb.gov.in/eng-web/data-bank.html`.

**Gazetteer.** GeoNames, `IN.txt` and `admin1CodesASCII.txt`, CC-BY 4.0,
`https://www.geonames.org/`. Access date and checksums in
`data_raw/external/SOURCES.md`.

**Third-party corroboration.** Global Energy Monitor, `https://www.gem.wiki/`,
used only where no PNGRB release settles a question, and cited as third-party.

**Licence.** Everything in `data_processed/`, `gis/` and `metadata/` is
CC BY 4.0. The code in `scripts/` is MIT. Two licences are used because code and
data have different conventions; both are permissive. Full terms, and what the
licence does *not* cover, are in `LICENSE-DATA.md` and `LICENSE`.

**Citation.** Cite the Zenodo record, not this README:

> R. Singh, I. Naqvi, P. Jain, ngpl-india-network: a provenance-separated
> reconstruction of India's authorised natural gas transmission network,
> Zenodo, version 5.0.0, 2026. https://doi.org/10.5281/zenodo.24966861

Zenodo also mints a **concept DOI**, `10.5281/zenodo.22810050`, which always
resolves to the newest version. Cite the version DOI above in anything that
quotes a figure or a file size from this record, because those change between
versions; the concept DOI is for pointing a reader at "the dataset" in general.
Earlier versions remain published and citable: 3.0.0 is
`10.5281/zenodo.23077809`, 2.0.1 is `10.5281/zenodo.22961485`, 2 is
`10.5281/zenodo.22879173` and 1 is `10.5281/zenodo.22810051`. Version 4.0.0,
`10.5281/zenodo.23276273`, holds an additions archive only and is not a complete
release; 5.0.0 supersedes it.

`CITATION.cff` carries the same information in machine-readable form; GitHub and
Zenodo both read it. **The creator list must be identical in three places: the
Zenodo record, `CITATION.cff`, and the dataset reference in any paper citing
this record.** All three list Rajshree Singh, Ila Naqvi and Pallavi Jain,
Department of Computer Application, Jaypee Institute of Information Technology,
Noida. If one changes, change all three in the same sitting — a reader who
clicks the DOI sees the mismatch immediately. All three creators carry ORCID iDs
on the Zenodo record; `CITATION.cff` does not yet repeat them, and the field is
left out rather than filled with a placeholder.

**The accompanying article has four authors; this dataset has three, and that is
deliberate.** A dataset credits the people who made the dataset. Lakshay Saini
contributed to the article — the CRediT statement records writing, review and
editing — and not to the transcription, geocoding, graph
construction or validation published here, so he appears on the Zenodo record as
a contributor rather than a creator. A paper and the dataset it describes may legitimately
carry different author lists; the article's CRediT statement is what records each
person's contribution to the article. This is written down so that nobody has to
infer it from the difference between the two lists.

## 12. The operational layer, and what its `month` column means

Four files carry figures the register does not publish: what each pipeline
actually supplied. They come from a different PNGRB series, the monthly
*MIS Report: NGPL* issued by the Board's Statistics Division, and two releases
of it are used — the report titled **month of October 2025** and the report
titled **month of July 2026**.

### 12.1 The `month` column is the report's name, not a measurement date

This matters and it is easy to get wrong, so it is stated plainly here.

`month` reproduces the month printed in the **title** of the report the row came
from: `2025-10` and `2026-07`. It identifies the document. It is **not** an
assertion about the calendar month in which the figures were measured, because
the regulator states that separately — and does not state it the same way twice:

| Report | Title line | Reference period the same page states |
|---|---|---|
| `20251031-NGPL-MIS-Report.pdf` | NATURAL GAS PIPELINES: MONTH OF OCTOBER 2025 | the physical-progress table is headed **(as on SEPTEMBER 2025)**; the two total-length lines above it also say SEPTEMBER 2025 |
| `20260731-NGPL-MIS-Report.pdf` | NATURAL GAS PIPELINES: MONTH OF JULY 2026 | the table heading carries **no** qualifier; the two total-length lines above it say **as on June 2026** |

The qualifier is not even uniform inside one report: in the October 2025 file,
page 1 — the page every published row comes from — is headed *as on September
2025*, while page 7 is headed *as on October 2025*. Both reports label the flow
column *Monthly Natural Gas Supplied*, so the flow figure is a month's flow; the
regulator does not say, on the page the figures are printed on, which month that
is beyond the title.

Every row published here was read from a single page per report: page 1 of the
October 2025 file and page 3 of the July 2026 file. Nothing in this dataset
resolves the ambiguity above, and nothing in it should be read as having
resolved it. A user who needs the measurement month rather than the report name
must take it from those pages, which is why both direct URLs are in §11.

### 12.2 What the four files hold

| File | Rows | What it is |
|---|---|---|
| `pipeline_operations.csv` | 70 | one row per (pipeline, report): gas supplied, determined capacity, utilisation, operating and under-construction length, plus the join that attached it to a `pipeline_id` and the checks that attachment passed |
| `node_incident_gas_supply.csv` | 112 | per route point per report: the gas supplied by the **distinct** pipelines meeting there, the count of incident pipelines with and without a figure, the completeness status, and the unweighted betweenness already published for that node. An attribute of the pipelines meeting there, **not** a flow through the point, and **not** safe to sum across nodes |
| `centrality_vs_incident_supply.csv` | 2 | the rank agreement between the two, per report. A comparison, not a validation of either |
| `operations_reporting_groups.csv` | 68 | the same figures deduplicated to one row per reporting group per month, in which each printed figure appears exactly once and which **is** safe to sum |
| `operations_source_disagreements.csv` | 4 | the MIS rows **not** carried into `pipeline_operations.csv`, each with the reason — three are two PNGRB publications disagreeing about the same pipeline |

Three rules the build refuses to break, all enforced by
`scripts/21_validate_operations.py`:

- A blank or a dash becomes `NA`, never `0`. A pipeline that is not yet
  operational supplies no gas; that is not the same as supplying zero.
- The MIS prints **one** set of figures covering Hazira–Vijaipur–Jagdishpur and
  Dahej–Vijaipur. That figure is recorded against both identifiers with
  `is_merged_figure=TRUE` and is never divided between them. At a node where
  both meet, it is counted once.
- Throughput is **not** fed to NetworkX as an edge weight: an edge weight there
  is a distance, so the busiest pipelines would have been treated as the most
  costly to traverse. The published unweighted betweenness is kept and
  throughput placed beside it as a second, independent ranking.

## 13. Change log

### 5.0.0 — peer-review revision, 7 December 2026

Revision of DIB-D-26-02682 in response to four referee reports. Fourteen
changes, each recorded as a row in `metadata/changelog.csv` naming the reviewer
point behind it (`metadata/changelog.csv` grows from 39 rows to 63). **No value published in 3.0.0 was altered**; columns and files were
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
- **`15_validate_vulnerability.py` repaired.** The script still read
  `metric_certainty` after that column was renamed, so it raised
  `AttributeError` on the dataset it validates; and its check V-05 required
  `network_summary.csv` to hold exactly `stated` and `drawable`, so it failed
  once the operational row was added. Both were found while drafting the revised
  manuscript, after the other revision outputs had been validated. The rename
  check now reads the new column, and V-05 requires the two graphs it compares to
  be **present** rather than to be the only ones, with a new V-05b requiring graph
  names to be unique. The script runs 50 checks and catches 15 of 15 mutations.
  The lesson is recorded here because it is the same failure as the throughput
  rename, where scripts 20 and 21 were updated: a rename is not complete until
  every script that reads the old name has been **re-run**, not merely reviewed.
- **Two portability defects fixed, found by running the validators on a
  reviewer-equivalent machine** (Windows 10, Python 3.9.4, SciPy 1.6.2) rather
  than only in the environment that built the release. Script 17's mutation
  self-test used `os.symlink`, which needs Developer Mode on Windows and raised
  `WinError 1314`, so the self-test could not run; it now copies instead.
  Scripts 16, 20 and 21 read the SciPy correlation through the named result
  attribute, added in SciPy 1.9, so script 21 raised `AttributeError` and could
  not run at all on SciPy 1.6; they now index the result, which every version
  supports and which returns bit-identical values. Reviewer point 7.14 asks for
  a reproducible package: a validator that only runs on recent libraries does
  not meet that, and neither defect was visible from inside the build
  environment.
- **The suite was verified on an independent machine.** Windows 11, Python
  3.12.0, pandas 3.1.2, SciPy 1.18.1, NetworkX 3.7 — a different operating
  system and different library versions from the machine that built the release.
  Every validator passed and all **71 of 71** mutations were caught: 12 (14/14),
  13 (15/15), 15 (15/15), 17 (8/8), 21 (7/7), 28 (12/12, 800 assertions). Script
  10 was not run there; it needs the source PDF, which is not redistributed.
  Versions for both machines are in `metadata/build_environment.csv`.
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
- **"Throughput" renamed.** The figure attached to a place is the sum of the gas
  supplied by the pipelines *incident on* it, not a flow measured *through* it;
  no published source states the flow in any one segment. `node_throughput.csv`
  becomes `node_incident_gas_supply.csv` and `throughput_vs_centrality.csv`
  becomes `centrality_vs_incident_supply.csv`; `throughput_mmscmd` becomes
  `incident_pipeline_gas_supply_mmscmd`. **No value changed** — 112 rows, 18 NA
  before and after. The definition now travels with the data: for a place *v* in
  month *m*, the figure is the sum over the DISTINCT pipelines naming *v* of the
  gas each supplied, counting a pipeline once however many of its edges touch
  *v*, counting a merged pair's figure once, and taking NA where no incident
  pipeline has a printed figure. It is an upper bound on what could pass through
  *v* only if every incident pipeline's entire reported supply did so.
- **Non-linear authorisations tested, not just described.** Three pipelines carry
  a note saying the printed route order is not a single traversal: 17.03 (a
  merged authorisation), 17.20 (a branching line) and **17.11** (two segments,
  sharing 17.03's length and capacity cell) — the third was not named in the
  earlier text. Excluding their inferred adjacency **does change the published
  measures materially**: dropping 17.03 alone loses 41% of reachable pairs,
  17.20 alone 32%, and all three together **71%**, with the betweenness ranking
  falling to a Spearman correlation of 0.73 against the published one and only
  five of the published top ten surviving. Reported in
  `nonlinear_exclusion_test.csv`.

### 3.0.0 — correction applied in place, 1 October 2026

Zenodo permits the owner of a record to replace its files within 30 days of
publication, and recommends doing so for minor corrections rather than issuing a
new version. This record was published on 1 October 2026 and corrected the same
day under that rule. The DOI is unchanged, and **no published value changed**.
A copy downloaded before the correction differs from this one in five files and
in nothing else:

- `month` in the four MIS-derived files had been described as "Month the MIS
  reports". The source does not support that: each report's title names one month
  while the physical-progress table states another period, and the two reports do
  not state it the same way. Rewritten in the data dictionary and documented in
  §12.1.
- The data bank was cited as `https://www.pngrb.gov.in/data-bank/`. That path
  serves the PDF files but returns no page. The listing page is
  `https://www.pngrb.gov.in/eng-web/data-bank.html`; corrected in README,
  `CITATION.cff` and `scripts/00a_fetch_source.py`, which had been pointing a
  fetch at a page that does not exist. Direct file URLs for all three MIS reports
  added to §11, each one opened and checked.
- §12 added: the operational layer had been documented only as four lines in the
  file listing, which is not enough for a reader who has the data and not the
  paper.
- `metadata/changelog.csv` grew from 37 rows to 39, recording the two corrections
  above with their page citations.

Substantive corrections to earlier versions are recorded in
`metadata/changelog.csv` with file, issue, original value, correction, reason and
source. The largest to date:

- Pipeline universe fixed at 99 with a stated inclusion rule, replacing four
  mutually inconsistent tables of 21, 25, 71 and 98 IDs. The 25-row version was
  bounded by a page break in the source, not by any criterion.
- Route point fields removed as unsourced; 63 locations excluded and published.
- Node coordinates rebuilt from a cited gazetteer under a state constraint.
  Four coordinates corrected, the largest by 945 km.
- Reconstructed curved routes rejected; all derived GIS layers invalidated.
- `n_states_verbatim` removed: a derived count inside a source-derived table,
  and wrong wherever "&" formed part of a single state name.
- Curved-arc geometry deleted and replaced by labelled straight-segment
  reconstruction with explicit gaps (v0.4).
- Path resolution and state-name normalisation consolidated into
  `scripts/ngpl_paths.py`, replacing twelve hard-coded roots and three divergent
  normalisers (v0.4).
- CGD tap-off tables transcribed from register pages 9–13 and 17–18; both
  reproduce the register's printed 558 km total (v0.5).
- Edge table published with its eight geometry-less edges retained, so that the
  network cannot appear better connected than the source states (v0.5).
- State-coverage cross-check added; eight pipelines shown to have route points
  the register does not name, four explicitly excluded as inconclusive (v0.5).
- Vulnerability analysis added, every metric computed over both the stated and
  the drawable topology so the cost of the unlocated nodes is visible (v0.6).
- Hand-written betweenness corrected: it was exactly 2x too large, caught only by
  the networkx cross-check, ranks unaffected (v0.6).
- Per-node missingness sensitivity added: for each node in turn, how far the
  other 55 nodes' betweenness moves if that node had no coordinate (2.0.0).
- `node_geocode_review.csv` was published with none of its 26 columns in the data
  dictionary. Added, and `scripts/17_validate_dictionary_coverage.py` now tests
  the dictionary against the real headers in both directions so the gap cannot
  reopen silently (2.0.1).
- Release metadata completed: `CITATION.cff` gained the creator names and
  affiliation, the repository URL and the DOI, and `LICENSE` gained the
  copyright holder; all had been left unfilled at first release (2.0.1).
- README corrected: §9 had listed four files that are not in the record, the
  source PDF among them, and this header had read "IN PROGRESS — not yet
  suitable for publication" with version `v0.6-dev` long after release. §6 listed
  a CRS for a seismic layer that does not exist and §8.5 described
  `*_exposure_score` fields that no file contains (2.0.1).
- Mutation-test count corrected from 57 to the 52 that ship with a re-runnable
  harness; the 13 credited to `10_validate_master.py` had no harness in the
  record and were withdrawn rather than restated (2.0.1).
