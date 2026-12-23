"""Build data/*.csv from archive/dams.csv.gz (written by scripts/fetch.py).
    python3 scripts/build.py        (standard library only)

dams.csv: every dam in the inventory. by-state.csv and by-decade.csv: counts by hazard potential, and the condition
ratings of the dams with high hazard potential. Stops if a code is unknown, an identifier repeats, the inventory
shrinks a lot or the totals don't agree.
"""
import collections, csv, datetime, gzip, io, json, pathlib

ROOT = pathlib.Path(__file__).resolve().parent.parent
STATES = {s.split(":")[1].replace("_", " "): s.split(":")[0] for s in """AL:Alabama AK:Alaska AZ:Arizona AR:Arkansas CA:California CO:Colorado
CT:Connecticut DE:Delaware DC:District_of_Columbia FL:Florida GA:Georgia HI:Hawaii ID:Idaho IL:Illinois IN:Indiana IA:Iowa KS:Kansas
KY:Kentucky LA:Louisiana ME:Maine MD:Maryland MA:Massachusetts MI:Michigan MN:Minnesota MS:Mississippi MO:Missouri MT:Montana
NE:Nebraska NV:Nevada NH:New_Hampshire NJ:New_Jersey NM:New_Mexico NY:New_York NC:North_Carolina ND:North_Dakota OH:Ohio OK:Oklahoma
OR:Oregon PA:Pennsylvania RI:Rhode_Island SC:South_Carolina SD:South_Dakota TN:Tennessee TX:Texas UT:Utah VT:Vermont VA:Virginia
WA:Washington WV:West_Virginia WI:Wisconsin WY:Wyoming PR:Puerto_Rico GU:Guam VI:Virgin_Islands AS:American_Samoa
MP:Northern_Mariana_Islands""".split()}
TERRITORIES = {"PR", "GU", "VI", "AS", "MP"}
HAZARD = ["High", "Significant", "Low", "Undetermined"]
RATED = ["Satisfactory", "Fair", "Poor", "Unsatisfactory"]
UNRATED = ["Not Rated", "Not Available", ""]
OWNERS = {"Private", "Local Government", "State", "Federal", "Public Utility", "Tribal Government", "Not Listed", ""}


def stop(message):
    raise SystemExit("build: " + message)


source = json.loads((ROOT / "archive" / "sources.json").read_text())
TODAY = datetime.date.fromisoformat(source["retrieved"])
odd = collections.Counter()


def clean(text):
    return " ".join(text.split())


def day(text):
    """MM/DD/YYYY to an ISO date; blank if missing or impossible"""
    if not text:
        return ""
    d = datetime.datetime.strptime(text, "%m/%d/%Y").date()
    if not datetime.date(1850, 1, 1) < d <= TODAY:
        odd["date out of range"] += 1
        return ""
    return d.isoformat()


def positive(text, label):
    """A size; the inventory shows 0 where it has no figure"""
    n = float(text or 0)
    if n < 0:
        stop(f"{label} below zero: {text}")
    if n == 0 and text:
        odd[f"{label} 0, left blank"] += 1
    return "" if n == 0 else f"{n:.1f}".rstrip("0").rstrip(".")


def write(name, header, rows):
    with open(ROOT / "data" / name, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(header)
        w.writerows(rows)
    print(f"{name}: {len(rows)} rows, {(ROOT / 'data' / name).stat().st_size:,} bytes")


dams, seen = [], set()
state, decade = collections.defaultdict(collections.Counter), collections.defaultdict(collections.Counter)
for r in csv.DictReader(io.StringIO(gzip.decompress((ROOT / "archive" / "dams.csv.gz").read_bytes()).decode("utf-8"), newline="")):
    key, hazard, condition = r["Federal ID"].strip(), r["Hazard Potential Classification"], r["Condition Assessment"]
    if not key or key in seen:
        stop(f"identifier missing or repeated: {key!r}")
    seen.add(key)
    if r["State"] not in STATES or hazard not in HAZARD or condition not in RATED + UNRATED or r["Primary Owner Type"] not in OWNERS:
        stop(f"unknown code: {key} {r['State']!r} {hazard!r} {condition!r} {r['Primary Owner Type']!r}")
    part = r["Is Associated Structure?"].lower()
    if part not in ("yes", "no"):
        stop(f"associated structure {part!r}")
    year = int(r["Year Completed"] or 0)
    if year and not 1600 < year <= TODAY.year:
        stop(f"year completed {key} {year}")
    lat, lon = float(r["Latitude"] or 0), float(r["Longitude"] or 0)
    where = [f"{lat:.5f}", f"{lon:.5f}"]
    if not (-15 < lat < 72 and (-180 <= lon < -64 or lon > 140)) or lat == 0:
        where = ["", ""]
        odd["no usable position"] += 1
    dams.append([key, clean(r["Dam Name"]), r["Name Withheld"], r["State"], clean(r["County"]), clean(r["River or Stream Name"]), *where,
                 r["Primary Owner Type"], r["Primary Purpose"], r["Primary Dam Type"], year or "",
                 positive(r["NID Height (Ft)"], "height"), positive(r["Dam Length (Ft)"], "length"),
                 positive(r["NID Storage (Acre-Ft)"], "storage"), hazard, condition, day(r["Condition Assessment Date"]),
                 day(r["Last Inspection Date"]), part, r["Source Agency"], day(r["Data Last Updated"])])
    for c in (state[r["State"]], decade[0 if not year else max(1890, year // 10 * 10)]):
        c["dams"] += 1
        c["separate"] += part == "yes"
        c[hazard] += 1
        if hazard == "High":
            c["high " + condition] += 1
if len(dams) != source["dams"] or len(dams) < 88000:
    stop(f"{len(dams)} dams")
if len(state) < 51 or set(decade) != {0, *range(1890, TODAY.year // 10 * 10 + 1, 10)}:
    stop(f"{len(state)} states, decades {sorted(decade)}")


def counts(c):
    """dams, by hazard potential, then the condition of those with high hazard potential"""
    if sum(c[h] for h in HAZARD) != c["dams"] or sum(c["high " + k] for k in RATED + UNRATED) != c["High"]:
        stop("a group's parts don't add up")
    rated, worst = sum(c["high " + k] for k in RATED), c["high Poor"] + c["high Unsatisfactory"]
    return [c["dams"], *[c[h] for h in HAZARD], *[c["high " + k] for k in RATED], c["High"] - rated, rated, worst,
            round(100 * worst / rated, 1) if rated else ""]


COUNTS = ["dams", "high_hazard", "significant_hazard", "low_hazard", "undetermined_hazard", "high_satisfactory", "high_fair", "high_poor",
          "high_unsatisfactory", "high_no_rating", "high_rated", "high_poor_or_unsatisfactory", "high_poor_or_unsatisfactory_share"]
write("dams.csv", ["dam_id", "dam_name", "name_withheld", "state", "county", "river", "latitude", "longitude", "owner_type", "purpose", "dam_type",
                   "year_completed", "height_ft", "length_ft", "storage_acre_ft", "hazard_potential", "condition", "condition_date",
                   "last_inspection_date", "separate_structure", "source_agency", "record_updated"], sorted(dams, key=lambda d: (d[3], d[0])))
rows = [[s, STATES[s], "territory" if STATES[s] in TERRITORIES else "state", *counts(c), c["separate"], c["dams"] - decade_known]
        for s, c in sorted(state.items()) for decade_known in [sum(1 for d in dams if d[3] == s and d[11])]]
write("by-state.csv", ["state", "state_code", "type", *COUNTS, "separate_structures", "year_not_known"], rows)
known = len(dams) - decade[0]["dams"]
write("by-decade.csv", ["completed", "first_year", "share_of_dated_dams", *COUNTS],
      [["not known" if not k else "before 1900" if k == 1890 else f"{k}s", k if k > 1890 else "",
        round(100 * c["dams"] / known, 1) if k else "", *counts(c)] for k, c in sorted(decade.items(), key=lambda t: t[0] or 9999)])
if sum(r[3] for r in rows) != len(dams) or sum(c["dams"] for c in decade.values()) != len(dams):
    stop("groups don't add up to the inventory")
print(dict(odd))
