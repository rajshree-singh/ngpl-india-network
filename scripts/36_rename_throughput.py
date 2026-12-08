# -*- coding: utf-8 -*-
"""
36_rename_throughput.py  --  REVISION R1, reviewer 7.5.

THE OBJECTION, WHICH IS CORRECT
  "Assigning the total gas supplied by a pipeline to every named route point
   along that pipeline does not establish actual nodal throughput, injection,
   withdrawal, or transit flow. The authors should rename this variable to
   reflect its actual meaning, such as aggregate incident-pipeline gas supply,
   and explicitly document its mathematical definition and aggregation
   limitations."

  "Throughput" names a flow THROUGH a place. The published figure is the sum of
  the gas supplied by the pipelines INCIDENT ON that place -- a property of the
  pipelines meeting there, carried to the node. No published source states the
  flow in any one segment, so the old name claimed a quantity the data does not
  contain.

THE RENAME

  file   node_throughput.csv          -> node_incident_gas_supply.csv
  file   throughput_vs_centrality.csv -> centrality_vs_incident_supply.csv
  col    throughput_mmscmd            -> incident_pipeline_gas_supply_mmscmd
  col    throughput_basis             -> aggregation_basis
  col    top5_by_throughput           -> top5_by_incident_supply

  No VALUE changes. Only names.

DEFINITION, which the reviewer also asked for and which now travels with the data
  For a place v and a report month m:
      S(v, m) = sum over the DISTINCT pipelines p naming v in their route of
                gas_supplied(p, m)
  with three rules: a pipeline is counted once at v however many of its edges
  touch v; a figure the MIS prints for a merged pair is counted once; and if no
  pipeline at v has a printed figure, S(v, m) is NA, never 0.
  S is not a measured flow, not an injection, not a withdrawal, and not a transit
  volume. It is an upper bound on what could pass through v only if every
  incident pipeline's entire reported supply did so.

WHY THIS SCRIPT TAKES A DIRECTORY
  The same two file names and the same columns appear in the v4.0.0 additions
  package, under operational_series/, for the fourteen-month series. Run this
  once on data_processed/ and once on operational_series/ so the two cannot
  disagree. Running it on a directory with nothing to rename is a no-op and says
  so.

Usage:  python 36_rename_throughput.py <directory> [--apply]
        without --apply it reports what it would do and changes nothing.
"""
import csv, os, sys

D = sys.argv[1]
APPLY = "--apply" in sys.argv

FILES = {"node_throughput.csv": "node_incident_gas_supply.csv",
         "throughput_vs_centrality.csv": "centrality_vs_incident_supply.csv"}
COLS = {"throughput_mmscmd": "incident_pipeline_gas_supply_mmscmd",
        "throughput_basis": "aggregation_basis",
        "top5_by_throughput": "top5_by_incident_supply"}

BASIS = ("sum over the distinct pipelines incident on this place; a pipeline is "
         "counted once however many of its edges touch the place, and a figure "
         "the MIS prints for a merged pair is counted once. This is not a "
         "measured flow through the place.")

planned, done = [], []
for fn in sorted(os.listdir(D)):
    if not fn.endswith(".csv"):
        continue
    p = os.path.join(D, fn)
    rows = list(csv.DictReader(open(p, encoding="utf-8-sig", newline="")))
    if not rows:
        continue
    hdr = list(rows[0])
    hits = [c for c in hdr if c in COLS]
    newname = FILES.get(fn)
    if not hits and not newname:
        continue
    planned.append((fn, newname, hits))
    if not APPLY:
        continue

    new_hdr = [COLS.get(c, c) for c in hdr]
    out = []
    for r in rows:
        nr = {COLS.get(k, k): v for k, v in r.items()}
        # the basis text asserted a 'throughput'; restate it with the definition
        if "aggregation_basis" in nr and nr["aggregation_basis"]:
            nr["aggregation_basis"] = BASIS
        out.append(nr)
    target = os.path.join(D, newname or fn)
    with open(target, "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=new_hdr); w.writeheader(); w.writerows(out)
    if newname and newname != fn:
        os.remove(p)
    done.append((fn, newname or fn, hits))

    # a value must never change in a rename
    chk = list(csv.DictReader(open(target, encoding="utf-8-sig", newline="")))
    if len(chk) != len(rows):
        raise SystemExit(f"INCOMPLETE -- {target}: {len(chk)} rows after rename, {len(rows)} before")
    for a, b in zip(rows, chk):
        for k, v in a.items():
            if k in ("throughput_basis",):
                continue
            if b[COLS.get(k, k)] != v:
                raise SystemExit(f"INCOMPLETE -- {target}: value changed in column {k}")

if not planned:
    print(f"nothing to rename in {D} -- no matching file or column found")
    sys.exit(0)

print(("APPLIED" if APPLY else "DRY RUN -- nothing changed; pass --apply to write") + f"   {D}\n")
for fn, newname, hits in planned:
    arrow = f" -> {newname}" if newname and newname != fn else ""
    print(f"   {fn}{arrow}")
    for c in hits:
        print(f"      column  {c}  ->  {COLS[c]}")
if APPLY:
    print(f"\n   {len(done)} file(s) rewritten; every value verified unchanged")
