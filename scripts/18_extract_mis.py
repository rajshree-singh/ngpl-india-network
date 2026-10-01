# -*- coding: utf-8 -*-
"""
18_extract_mis.py -- read a PNGRB NGPL MIS report into a table, and PROVE the
                     result rather than assume it.

WHY THE MIS CAN BE READ BY MACHINE WHEN THE REGISTER COULD NOT
  The register's tables are not ruled. Nothing in them can detect a row that has
  slipped one column sideways, so it was transcribed by hand (see
  01_build_pipeline_master.py). The MIS tables ARE ruled, so the cells can be
  read by position instead of by counting words. Reading by position is what
  makes an empty cell visible: an under-construction pipeline supplies no gas,
  the report leaves that cell blank or prints a dash, and neither means zero.

THREE THINGS THIS SCRIPT REFUSES TO DO
  1. It never turns a blank or a dash into 0. Blank and dash both become NA.
  2. It never splits a merged block. Where the report prints one set of figures
     across two pipelines (Hazira-Vijaipur-Jagdishpur and Dahej-Vijaipur share
     one row of numbers), the pair is published as ONE record carrying both
     names, flagged merged_in_source=TRUE. Dividing those figures between two
     pipelines would invent data the regulator did not publish.
  3. It never writes a row it could not verify. Rows go to a review file.

TWO GATES, BOTH FROM THE REPORT'S OWN ARITHMETIC
  Gate 1, per row: capacity utilisation % = gas supplied / determined capacity
    x 100. A row read one column out of place breaks this by a wide margin.
  Gate 2, per table: the authorised-length column must sum to the TOTAL the
    report prints at the foot of that table.
  A row that cannot be checked -- because the figures are NA -- is reported as
  unchecked, never as passed. (See vacuous_zero: a check that did not run must
  not be counted as a check that passed.)

Usage:  python 18_extract_mis.py <report.pdf> <YYYY-MM> <out_dir>
"""
import csv, os, re, sys, warnings
warnings.filterwarnings("ignore")
import pdfplumber

PDF, MONTH, OUT = sys.argv[1], sys.argv[2], sys.argv[3]

SECTIONS = {"OPERATIONAL COMMON CARRIER PIPELINE": "operational",
            "PARTIALLY COMMISSIONED COMMON CARRIER PIPELINE": "partially_commissioned",
            "UNDER CONSTRUCTION COMMON CARRIER PIPELINE": "under_construction"}

# header text -> our column name. Matched on a normalised prefix, because the
# two reports word the headers slightly differently and wrap them over lines.
HEADER = [("s. no", "sno"), ("pipeline name", "pipeline_name_mis"), ("entity", "entity_mis"),
          ("authorisation dat", "authorisation_date_mis"), ("authorised length", "authorised_length_km"),
          ("authorised capaci", "design_capacity_mmscmd"), ("design/ determine", "determined_capacity_mmscmd"),
          ("monthly natural g", "gas_supplied_mmscmd"), ("capacity utilisat", "capacity_utilisation_pct"),
          ("operating length", "operating_length_km"), ("under constructio", "under_construction_length_km"),
          ("lowered length", "lowered_length_km"), ("welded length", "welded_length_km"),
          ("hydrotested lengt", "hydrotested_length_km"), ("target date of co", "target_completion"),
          ("passing through s", "states_mis")]

FIELDS = [c for _, c in HEADER]
OUTCOLS = (["month", "section", "merged_in_source", "merged_with"] + FIELDS)

norm = lambda s: re.sub(r"\s+", " ", (s or "")).strip()
low = lambda s: norm(s).lower()

def val(c):
    """Blank or dash -> NA. A printed 0 stays 0. Thousands separators removed."""
    s = norm(c)
    if s == "" or s in ("-", "–", "—"):
        return "NA"
    return s.replace(",", "")

rows_out, review, totals_report = [], [], []

with pdfplumber.open(PDF) as pdf:
    for page in pdf.pages:
        for tbl in page.extract_tables({"vertical_strategy": "lines",
                                        "horizontal_strategy": "lines"}):
            # find this table's header row and build a column map for it
            colmap, hdr_i = None, None
            for i, r in enumerate(tbl):
                joined = low(" ".join(x or "" for x in r))
                if "s. no" in joined and "pipeline name" in joined:
                    colmap = {}
                    for ci, cell in enumerate(r):
                        t = low(cell)
                        for prefix, name in HEADER:
                            if t.startswith(prefix) and name not in colmap:
                                colmap[name] = ci
                    hdr_i = i
                    break
            if not colmap or "gas_supplied_mmscmd" not in colmap:
                continue

            # a section heading may sit ABOVE the header row (the two reports
            # differ on this). Carry it in, or the whole first table is dropped.
            section, prev = None, None
            for r in tbl[:hdr_i]:
                ju = norm(" ".join(x or "" for x in r)).upper()
                h = next((v for k, v in SECTIONS.items() if ju.startswith(k)), None)
                if h:
                    section = h
            tally = {}
            for r in tbl[hdr_i + 1:]:
                first = norm(r[0]) if r else ""
                joined_u = norm(" ".join(x or "" for x in r)).upper()
                hit = next((v for k, v in SECTIONS.items() if joined_u.startswith(k)), None)
                if hit:
                    section, prev = hit, None
                    continue
                if section is None:
                    continue
                if first.upper().startswith("TOTAL") or norm(" ".join(x or "" for x in r[:2])).upper() == "TOTAL":
                    tot = val(r[colmap["authorised_length_km"]]) if colmap["authorised_length_km"] < len(r) else "NA"
                    totals_report.append((section, tot))
                    continue
                if not re.fullmatch(r"\d{1,3}", first):
                    continue

                rec = {"month": MONTH, "section": section,
                       "merged_in_source": "FALSE", "merged_with": "NA"}
                for name, ci in colmap.items():
                    rec[name] = val(r[ci]) if ci < len(r) else "NA"
                for f in FIELDS:
                    rec.setdefault(f, "NA")

                # a row carrying only a serial, a name and a date is the second
                # half of a merged block: its figures live on the row above.
                figures = [rec[f] for f in ("authorised_length_km", "design_capacity_mmscmd",
                                            "determined_capacity_mmscmd", "operating_length_km")]
                if all(x == "NA" for x in figures) and rec["pipeline_name_mis"] != "NA" and prev is not None:
                    prev["merged_in_source"] = "TRUE"
                    prev["merged_with"] = rec["pipeline_name_mis"]
                    prev["pipeline_name_mis"] += " + " + rec["pipeline_name_mis"]
                    if rec["authorisation_date_mis"] != "NA":
                        prev["authorisation_date_mis"] += " + " + rec["authorisation_date_mis"]
                    continue

                rows_out.append(rec)
                prev = rec
                tally[section] = tally.get(section, 0.0) + (
                    float(rec["authorised_length_km"]) if rec["authorised_length_km"] != "NA" else 0.0)

# ---------------- gate 1: the regulator's own identity ----------------------
checked = unchecked = 0
keep = []
for rec in rows_out:
    d, s, u = (rec["determined_capacity_mmscmd"], rec["gas_supplied_mmscmd"],
               rec["capacity_utilisation_pct"])
    if "NA" in (d, s, u):
        rec["utilisation_check"] = "NOT CHECKED -- a figure is NA"
        unchecked += 1
        keep.append(rec)
        continue
    try:
        calc = float(s) / float(d) * 100 if float(d) else 0.0
        if abs(calc - float(u)) <= 2.0:
            rec["utilisation_check"] = f"OK ({calc:.1f} vs printed {u})"
            checked += 1
            keep.append(rec)
        else:
            rec["utilisation_check"] = f"FAILED: printed {u}, computed {calc:.1f}"
            review.append(rec)
    except ValueError:
        rec["utilisation_check"] = "FAILED: non-numeric"
        review.append(rec)

# ---------------- gate 2: close each table on its printed TOTAL -------------
print(f"[{MONTH}] {os.path.basename(PDF)}")
mine = {}
for rec in keep:
    if rec["authorised_length_km"] != "NA":
        mine[rec["section"]] = mine.get(rec["section"], 0.0) + float(rec["authorised_length_km"])
closed = 0
for section, tot in totals_report:
    if tot == "NA":
        continue
    m, p = mine.get(section, 0.0), float(tot)
    ok = abs(m - p) <= 2
    closed += ok
    print(f"  {section:<24} authorised km  mine {m:>8,.0f}  printed {p:>8,.0f}   "
          f"{'CLOSES' if ok else 'DOES NOT CLOSE  (difference ' + format(p-m, ',.0f') + ')'}")

os.makedirs(OUT, exist_ok=True)
for fn, data in (("mis_operations.csv", keep), ("mis_operations_review.csv", review)):
    if data:
        with open(os.path.join(OUT, fn), "w", encoding="utf-8", newline="") as f:
            w = csv.DictWriter(f, fieldnames=OUTCOLS + ["utilisation_check"])
            w.writeheader(); w.writerows(data)

merged = [r for r in keep if r["merged_in_source"] == "TRUE"]
print(f"  rows written {len(keep)}   utilisation verified {checked}   "
      f"unchecked (NA present) {unchecked}   sent for review {len(review)}")
for r in merged:
    print(f"  MERGED IN SOURCE: {r['pipeline_name_mis'][:70]}")
for r in review:
    print(f"  REVIEW: {r['pipeline_name_mis'][:40]} -- {r['utilisation_check']}")
