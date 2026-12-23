"""Print the numbers behind README.md, the descriptions and the views.  python3 scripts/facts.py"""
import collections, csv, json, pathlib

ROOT = pathlib.Path(__file__).resolve().parent.parent
load = lambda n: list(csv.DictReader(open(ROOT / "data" / n, encoding="utf-8")))
C = collections.Counter
D, S, B = load("dams.csv"), load("by-state.csv"), load("by-decade.csv")
RATED, WORST = ("Satisfactory", "Fair", "Poor", "Unsatisfactory"), ("Poor", "Unsatisfactory")
pc = lambda a, b: f"{a:,} of {b:,} = {100 * a / b:.1f}%"
print("inventory updated", json.loads((ROOT / "archive/sources.json").read_text())["inventoryUpdated"], "dams", f"{len(D):,}")
print("hazard", dict(C(d["hazard_potential"] for d in D)))
print("condition, all", dict(C(d["condition"] or "blank" for d in D)))
H = [d for d in D if d["hazard_potential"] == "High"]
R = [d for d in H if d["condition"] in RATED]
W = [d for d in R if d["condition"] in WORST]
print("high hazard potential:", dict(C(d["condition"] or "blank" for d in H)))
print("  rated", pc(len(R), len(H)), "| poor or unsatisfactory, of rated", pc(len(W), len(R)), "| of all", pc(len(W), len(H)))
M = [d for d in R if d["separate_structure"] == "no"]
print("  leaving out separate structures", pc(sum(d["condition"] in WORST for d in M), len(M)))
print("  condition dated 2022 or later", pc(sum(d["condition_date"] >= "2022" for d in R), len(R)), "no date", sum(not d["condition_date"] for d in R),
      "| before 2015", sum("" < d["condition_date"] < "2015" for d in R))
for o in ("Private", "Local Government", "State", "Federal", "Public Utility"):
    h = [d for d in H if d["owner_type"] == o]
    r = [d for d in h if d["condition"] in RATED]
    print("  ", o, "all dams", sum(d["owner_type"] == o for d in D), "high", len(h), "rated", pc(len(r), len(h)), "worst", pc(sum(d["condition"] in WORST for d in r), len(r)))
print("  high, Not Available by reporter", C(d["source_agency"] for d in H if d["condition"] == "Not Available").most_common(8))
print("  high, Not Rated or blank by state", C(d["state"] for d in H if d["condition"] in ("Not Rated", "")).most_common(5))
print("states by share, 50 or more rated:")
for s in sorted((s for s in S if int(s["high_rated"]) >= 50), key=lambda s: -float(s["high_poor_or_unsatisfactory_share"])):
    print("  ", s["state"], s["high_poor_or_unsatisfactory_share"], s["high_poor_or_unsatisfactory"], "of", s["high_rated"], "rated, of", s["high_hazard"])
print("under 50 rated:", [(s["state"], s["high_rated"], s["high_hazard"]) for s in S if int(s["high_rated"]) < 50])
print("most dams", [(s["state"], s["dams"]) for s in sorted(S, key=lambda s: -int(s["dams"]))[:5]])
print("most high hazard", [(s["state"], s["high_hazard"]) for s in sorted(S, key=lambda s: -int(s["high_hazard"]))[:4]])
known = sum(int(b["dams"]) for b in B if b["completed"] != "not known")
print("year known", pc(known, len(D)), "| 1950-79", pc(sum(int(b["dams"]) for b in B if b["completed"] in ("1950s", "1960s", "1970s")), known))
for b in B:
    print("  ", b["completed"], b["dams"], b["share_of_dated_dams"], "| high rated", b["high_rated"], b["high_poor_or_unsatisfactory_share"])
Y = C(d["year_completed"] for d in D)
print("years ending in 0 or 5 left out:", {k: sum(Y[str(y)] for y in range(k, k + 10) if y % 5) for k in (1950, 1960, 1970)}, "1959-1961", [Y[str(y)] for y in (1959, 1960, 1961)])
print("since 2010", sum(int(d["year_completed"] or 0) >= 2010 for d in D))
print("year not known, by state", [(s["state"], pc(int(s["year_not_known"]), int(s["dams"]))) for s in sorted(S, key=lambda s: -int(s["year_not_known"]))[:5]])
ht = [float(d["height_ft"]) for d in D if d["height_ft"]]
print("height known", len(ht), "under 25 ft", pc(sum(h < 25 for h in ht), len(ht)), "over 100 ft", sum(h > 100 for h in ht))
print("purpose", C(d["purpose"] or "blank" for d in D).most_common(5))
print("separate structures", sum(d["separate_structure"] == "yes" for d in D), "| names withheld", sum(d["name_withheld"] == "yes" for d in D),
      "| no name at all", sum(not d["dam_name"] and d["name_withheld"] == "no" for d in D))
print("largest storage", [(d["dam_name"], d["state"], d["storage_acre_ft"]) for d in sorted(D, key=lambda d: -float(d["storage_acre_ft"] or 0))[:4]])
print("record last updated before 2022", pc(sum(d["record_updated"] < "2022" for d in D), len(D)), C(d["source_agency"] for d in D if d["record_updated"] < "2022").most_common(4))
