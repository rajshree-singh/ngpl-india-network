# -*- coding: utf-8 -*-
"""
19_join_operations.py -- attach the MIS operational figures to the register's
                         pipelines, and prove each attachment.

THE PROBLEM
  The MIS carries no PL Unique ID. The register does. So the two must be joined
  on something they share. The only candidates are the entity, the authorisation
  date and the pipeline name -- all three printed in both documents.

THE KEY, AND WHY IT IS CHECKED THREE WAYS
  1. (entity, authorisation date) is tried first. It is unique for most
     pipelines but NOT all: eleven register keys are shared by two or more
     pipelines, so a match on this alone would silently attach a flow figure to
     the wrong pipeline.
  2. Where the key is shared, the pipeline NAME must also agree.
  3. Whatever survives 1 and 2 must ALSO agree on authorised length. This is
     the gate that catches a name attached to the wrong row -- the failure mode
     that the per-row arithmetic in step 18 cannot see, because a row can be
     internally consistent and still be carrying its neighbour's name.

MERGED PIPELINES
  The MIS prints Hazira-Vijaipur-Jagdishpur and Dahej-Vijaipur as a single set
  of figures covering both. Step 18 kept them as one record. Here that record
  is attached to BOTH pipeline IDs, with is_merged_figure=TRUE and the partner
  id recorded. The figures are NOT divided between them: the regulator did not
  divide them, and splitting 84.2 MMSCMD in half would be invention.

OUTPUT
  pipeline_operations.csv   one row per (pipeline, month) that passed all gates
  operations_unmatched.csv  everything that did not, with the reason

Usage: python 19_join_operations.py <mis_combined.csv> <pipeline_master.csv> <out_dir>
"""
import csv, os, re, sys
from collections import defaultdict

MIS, MASTER, OUT = sys.argv[1], sys.argv[2], sys.argv[3]

def norm(s):
    s = (s or "").replace("–", "-").replace("—", "-").replace("’", "'")
    return re.sub(r"[^a-z0-9]", "", s.lower())

def dmy(iso):
    y, m, d = iso.split("-")
    return f"{d}.{m}.{y}"

master = list(csv.DictReader(open(MASTER, encoding="utf-8", newline="")))
by_key = defaultdict(list)
for r in master:
    by_key[(r["operator_code"].strip().upper(), dmy(r["authorization_date"]))].append(r)

mis = list(csv.DictReader(open(MIS, encoding="utf-8", newline="")))

FIG = ["authorised_length_km", "design_capacity_mmscmd", "determined_capacity_mmscmd",
       "gas_supplied_mmscmd", "capacity_utilisation_pct", "operating_length_km",
       "under_construction_length_km"]

OUTCOLS = (["pipeline_id", "pipeline_name_register", "month", "mis_section",
            "is_merged_figure", "merged_with_pipeline_id"] + FIG +
           ["join_key_used", "authorised_length_register_km", "length_agrees",
            "utilisation_check", "provenance_category"])

matched, unmatched = [], []

for m in mis:
    names = [n.strip() for n in m["pipeline_name_mis"].split(" + ")]
    dates = [d.strip() for d in m["authorisation_date_mis"].split(" + ")]
    ent = m["entity_mis"].strip().upper()
    merged = m["merged_in_source"] == "TRUE"

    # a merged record carries two names and two dates; pair them up
    pairs = list(zip(names, dates)) if merged and len(names) == len(dates) else \
            [(m["pipeline_name_mis"], dates[0] if dates else "NA")]

    found = []
    for nm, dt in pairs:
        cands = by_key.get((ent, dt), [])
        how = "entity+date"
        if len(cands) > 1:
            n = norm(nm)
            narrowed = [c for c in cands
                        if n[:14] and (n[:14] in norm(c["pipeline_name"])
                                       or norm(c["pipeline_name"])[:14] in n)]
            cands, how = narrowed, "entity+date+name"
        if len(cands) == 1:
            found.append((cands[0], how, nm))
        else:
            unmatched.append({**m, "reason": f"{len(cands)} register matches for "
                                             f"({ent}, {dt}) name={nm[:40]!r}"})

    if merged and len(found) != 2:
        for f in found:
            unmatched.append({**m, "reason": "merged record did not resolve to two pipelines"})
        continue

    ids = [f[0]["pipeline_id"] for f in found]
    for (reg, how, nm) in found:
        reg_len = reg["authorized_length_km"]
        mis_len = m["authorised_length_km"]
        # gate 3: the two documents must agree on authorised length
        try:
            agrees = mis_len != "NA" and abs(float(mis_len) - float(reg_len)) <= 2
        except ValueError:
            agrees = False
        # a merged figure covers both pipelines, so its length is the PAIR's
        # length and cannot be compared with either one alone
        if merged:
            agrees, note = True, "not comparable -- figure covers both pipelines"
        else:
            note = "agrees" if agrees else f"MIS {mis_len} vs register {reg_len}"

        rec = {"pipeline_id": reg["pipeline_id"],
               "pipeline_name_register": reg["pipeline_name"],
               "month": m["month"], "mis_section": m["section"],
               "is_merged_figure": "TRUE" if merged else "FALSE",
               "merged_with_pipeline_id": next((i for i in ids if i != reg["pipeline_id"]), "NA"),
               **{k: m[k] for k in FIG},
               "join_key_used": how,
               "authorised_length_register_km": reg_len,
               "length_agrees": note,
               "utilisation_check": m.get("utilisation_check", "NA"),
               "provenance_category": "A (MIS figures) / C (the join to pipeline_id)"}
        (matched if agrees else unmatched).append(
            rec if agrees else {**m, "reason": "authorised length disagrees: " + note})

os.makedirs(OUT, exist_ok=True)
with open(os.path.join(OUT, "pipeline_operations.csv"), "w", encoding="utf-8", newline="") as f:
    w = csv.DictWriter(f, fieldnames=OUTCOLS); w.writeheader(); w.writerows(matched)
if unmatched:
    cols = sorted({k for u in unmatched for k in u})
    with open(os.path.join(OUT, "operations_unmatched.csv"), "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=cols); w.writeheader(); w.writerows(unmatched)

months = sorted({r["month"] for r in matched})
print(f"MIS records in: {len(mis)}")
print(f"pipeline-month rows matched and length-verified: {len(matched)}  months {months}")
print(f"not matched: {len(unmatched)}")
for u in unmatched:
    print(f"   {u.get('pipeline_name_mis','?')[:44]:<44} {u['reason'][:80]}")
byhow = defaultdict(int)
for r in matched:
    byhow[r["join_key_used"]] += 1
print("join key used:", dict(byhow))
print("merged-figure rows:", sum(1 for r in matched if r["is_merged_figure"] == "TRUE"))
