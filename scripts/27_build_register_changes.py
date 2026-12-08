# -*- coding: utf-8 -*-
"""
27_build_register_changes.py  --  REVISION R1, reviewer 7.15.

THE REQUEST
  "The authors should clearly identify the dataset as a fixed December 2025
   network snapshot with operational attributes from separate reporting periods
   and provide a machine-readable register-change table to facilitate temporally
   consistent reuse."

  v3.0.0 states these changes in prose (section "Currency: the register after
  this release") but publishes no file, so a user cannot join the two releases
  programmatically. This writes that file.

PROVENANCE
  Category A. Every value is read directly off one of the two register PDFs:
  31 December 2025 and 30 June 2026. Nothing is inferred, and the comparison is
  deliberately restricted to the identifier set and to subtotals printed in both
  documents, so that any reader can check it against the PDFs without running
  code. The June 2026 release has NOT been transcribed; whether the 37 Common
  Carrier route-point names survive into it is not asserted.

SELF-CHECK
  The three subtotal movements must close arithmetically against the identifier
  changes, and against the Section 42 table total both releases print. If any
  closure fails the script reports INCOMPLETE and exits non-zero rather than
  publishing a table whose own arithmetic does not hold.

Usage:  python 27_build_register_changes.py <out_dir>
"""
import csv, os, sys

OUT = sys.argv[1]
os.makedirs(OUT, exist_ok=True)

FROM, TO = "2025-12-31", "2026-06-30"
SRC = "PNGRB, Natural Gas Pipeline Networks in India, releases of 31 Dec 2025 and 30 Jun 2026"

# ---- identifier-level changes, as printed in the two releases
changes = [
    dict(pl_unique_id="5.16.NGPL", pipeline_name="Kochi-Kanyakumari-Thoothukudi",
         change_type="added", category_from="NA", category_to="Common Carrier",
         operator="IOCL", authorisation_date="2026-03-09", authorised_length_km="425",
         note="authorised after the December 2025 release; appears in the July 2026 MIS"),
    dict(pl_unique_id="21.24.NGPL", pipeline_name="Vijaipur-Bina",
         change_type="added", category_from="NA", category_to="Tie-in",
         operator="GAIL", authorisation_date="2025-10-09", authorised_length_km="105",
         note="authorisation date precedes the December 2025 release, yet the "
              "pipeline does not appear in it; the register is therefore not "
              "necessarily complete as at its own stated date"),
    dict(pl_unique_id="21.17.NGPL", pipeline_name="Jamnagar-Dwarka",
         change_type="reclassified", category_from="Common Carrier (Section 42 table)",
         category_to="Tie-in", operator="NA", authorisation_date="NA",
         authorised_length_km="100",
         note="carries a tie-in identifier but is printed in the Under "
              "Construction Common Carrier (Section 42) table of the December "
              "2025 release; pipeline_master.csv records that anomaly in notes. "
              "In the June 2026 release the row has left the Common Carrier table"),
]
for c in changes:
    c.update(release_from=FROM, release_to=TO, source_document=SRC,
             provenance_category="A")
with open(os.path.join(OUT, "register_changes.csv"), "w", encoding="utf-8", newline="") as f:
    w = csv.DictWriter(f, fieldnames=list(changes[0])); w.writeheader(); w.writerows(changes)

# ---- subtotals printed in both releases
sub = [
    dict(quantity="PL Unique IDs", printed_from="99", printed_to="101", unit="count"),
    dict(quantity="Common Carrier authorised length", printed_from="32702",
         printed_to="33027", unit="km"),
    dict(quantity="Tie-in authorised length", printed_from="792", printed_to="997", unit="km"),
    dict(quantity="Dedicated authorised length", printed_from="779", printed_to="779", unit="km"),
    dict(quantity="Under Construction Common Carrier (Section 42) table total",
         printed_from="1535", printed_to="1860", unit="km"),
]
for s in sub:
    s["movement"] = str(int(s["printed_to"]) - int(s["printed_from"]))
    s.update(release_from=FROM, release_to=TO, source_document=SRC, provenance_category="A")
with open(os.path.join(OUT, "register_subtotal_movements.csv"), "w",
          encoding="utf-8", newline="") as f:
    w = csv.DictWriter(f, fieldnames=list(sub[0])); w.writeheader(); w.writerows(sub)

# ------------------------------------------------------------------ closures
G = {s["quantity"]: (int(s["printed_from"]), int(s["printed_to"])) for s in sub}
CLOSURES = [
    ("PL Unique IDs: 99 + 2 added = 101",
     G["PL Unique IDs"][0] + 2 == G["PL Unique IDs"][1]),
    ("Common Carrier: 32,702 + 425 (5.16 added) - 100 (21.17 reclassified out) = 33,027",
     G["Common Carrier authorised length"][0] + 425 - 100
     == G["Common Carrier authorised length"][1]),
    ("Tie-in: 792 + 105 (21.24 added) + 100 (21.17 reclassified in) = 997",
     G["Tie-in authorised length"][0] + 105 + 100 == G["Tie-in authorised length"][1]),
    ("Dedicated: unchanged at 779",
     G["Dedicated authorised length"][0] == G["Dedicated authorised length"][1]),
    ("Section 42 table: 1,535 - 100 + 425 = 1,860",
     G["Under Construction Common Carrier (Section 42) table total"][0] - 100 + 425
     == G["Under Construction Common Carrier (Section 42) table total"][1]),
]
print("REGISTER CHANGES, 31 Dec 2025 -> 30 Jun 2026\n")
print("   arithmetic closures against the printed subtotals:")
bad = 0
for label, ok in CLOSURES:
    print(f"      {'ok  ' if ok else 'FAIL'}  {label}")
    bad += (not ok)
if bad:
    raise SystemExit(f"\nINCOMPLETE -- {bad} closure(s) failed; table not trustworthy")

print("\n   identifier changes:")
for c in changes:
    print(f"      {c['pl_unique_id']:<12} {c['change_type']:<13} {c['pipeline_name'][:38]:<38} "
          f"{c['authorised_length_km']:>4} km")
print("\n   none of the 99 December identifiers was withdrawn.")
print(f"\nwritten to {OUT}")
