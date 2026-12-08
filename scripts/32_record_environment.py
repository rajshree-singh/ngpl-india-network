# -*- coding: utf-8 -*-
"""
32_record_environment.py  --  REVISION R1, reviewers 6.7 and 7.14.

Writes metadata/build_environment.csv: the Python version, the exact version of
every dependency, the platform, and the SHA-256 of each retrieved source file.

WHY A SCRIPT RATHER THAN A HAND-WRITTEN LIST
  Earlier releases of requirements.txt asserted that "the released package
  records the versions used". Nothing in the package did. A hand-written list
  would have the same defect the moment the build environment moved. This reads
  the running interpreter, so the record cannot drift from the build that
  produced the files.

RUN THIS ON THE MACHINE THAT BUILDS THE RELEASE, immediately after the build
scripts, and ship the result. Running it anywhere else records that machine, not
the build, which would be worse than recording nothing.

Usage:  python 32_record_environment.py <package_root>
"""
import csv, hashlib, os, platform, sys

ROOT = sys.argv[1] if len(sys.argv) > 1 else "."
PKGS = ["pandas", "numpy", "pypdf", "openpyxl", "pyproj", "networkx", "scipy",
        "requests", "pdfplumber"]

try:
    import importlib.metadata as md
except ImportError:
    raise SystemExit("INCOMPLETE -- importlib.metadata unavailable; "
                     "cannot record versions and will not guess them")

rows = [dict(item="python", value=".".join(map(str, sys.version_info[:3])),
             kind="interpreter", note="interpreter on the machine where this script was last run"),
        dict(item="platform", value=platform.platform(), kind="interpreter",
             note="operating system and architecture of that machine")]

missing = []
for p in PKGS:
    try:
        rows.append(dict(item=p, value=md.version(p), kind="dependency",
                         note="version present on that machine"))
    except md.PackageNotFoundError:
        missing.append(p)
        rows.append(dict(item=p, value="NOT INSTALLED", kind="dependency",
                         note="not present in the build environment; any step "
                              "needing it did not run"))

# checksums of whatever the fetch scripts retrieved, if they are present
raw = os.path.join(ROOT, "data_raw")
if os.path.isdir(raw):
    for d, _, fs in os.walk(raw):
        for fn in sorted(fs):
            if fn.lower().endswith((".pdf", ".txt")):
                p = os.path.join(d, fn)
                h = hashlib.sha256(open(p, "rb").read()).hexdigest()
                rows.append(dict(item=os.path.relpath(p, ROOT).replace("\\", "/"),
                                 value=h, kind="source_checksum",
                                 note="SHA-256 of a retrieved source file"))

out = os.path.join(ROOT, "metadata", "build_environment.csv")
os.makedirs(os.path.dirname(out), exist_ok=True)

# Rows this script does NOT generate -- the release's own record of which
# machine produced it, which machines verified it, and what that verification
# found -- are carried through untouched. An earlier run of this script
# overwrote them, which silently destroyed curated evidence; a script that
# records provenance must not be able to delete provenance.
GENERATED = {"interpreter", "dependency", "source_checksum"}
curated = []
if os.path.exists(out):
    with open(out, encoding="utf-8", newline="") as f:
        for r in csv.DictReader(f):
            if r.get("kind") not in GENERATED:
                curated.append({k: r.get(k, "") for k in
                                ("item", "value", "kind", "note")})

with open(out, "w", encoding="utf-8", newline="") as f:
    w = csv.DictWriter(f, fieldnames=["item", "value", "kind", "note"])
    w.writeheader(); w.writerows(rows + curated)

if curated:
    print(f"   carried through {len(curated)} curated row(s) this script does "
          f"not generate")
print(f"metadata/build_environment.csv  {len(rows) + len(curated)} rows")
for r in rows:
    if r["kind"] != "source_checksum":
        print(f"   {r['item']:<14} {r['value']}")
n_sum = sum(1 for r in rows if r["kind"] == "source_checksum")
print(f"   source checksums recorded: {n_sum}")
if missing:
    print(f"\n   NOT INSTALLED: {', '.join(missing)}")
    print("   If a build step needed one of these, it did not run. Check before shipping.")
