"""Download the National Inventory of Dams (US Army Corps of Engineers).
    python3 scripts/fetch.py        (standard library only)

Writes archive/dams.csv.gz, the columns we use for every dam, and archive/sources.json. The full file is about
70 MB and lists owners' names, so it is not kept. The names of private dams, many of which are a person's name, are left out
here too (see hide_name), so they reach neither archive/ nor data/.
"""
import csv, datetime, gzip, hashlib, io, json, pathlib, re, time, urllib.request

HERE = pathlib.Path(__file__).resolve().parent
ARCHIVE = HERE.parent / "archive"
UA = "datahub-commons-refresh/1.0 (+https://github.com/datasets)"
URL = "https://nid.sec.usace.army.mil/api/nation/csv"
KEEP = ["Federal ID", "NID ID", "Dam Name", "State", "County", "River or Stream Name", "Latitude", "Longitude",
        "Primary Owner Type", "Primary Purpose", "Primary Dam Type", "Year Completed", "NID Height (Ft)", "Dam Length (Ft)",
        "NID Storage (Acre-Ft)", "Hazard Potential Classification", "Condition Assessment", "Condition Assessment Date",
        "Last Inspection Date", "Source Agency", "Is Associated Structure?", "Data Last Updated"]
PUBLIC = {"Federal", "State", "Local Government", "Public Utility"}
FORENAMES = set((HERE / "forenames.txt").read_text().split())
# Words that describe a dam or a place, not a person
PLAIN = set("""dam dams lake lakes pond ponds reservoir reservoirs res site structure str no number upper lower middle north south east west big little great
creek river stream brook branch fork run mill valley hollow mountain canyon draw gulch spring springs ridge island park road ranch farm dike levee
detention retention basin watershed ws water supply lagoon irrigation diversion storage flood control city county town village state memorial project
and the of at on in for saint st""".split())
ABBREVIATIONS = set("st ft mt nw sw cr rd dr lk pk wtr".split())
# Words that show a public dam is called after a stream, a town or a flood control scheme
PLACE = set("creek crk cr ck river stream brook watershed wtrshd ws scs frs frd wid site structure str city county town village municipal state wma college".split())
LARGE = 10000   # acre-feet: a private dam this large almost always belongs to a company
INITIALS = re.compile(r"\b[A-Z]\.? ?[A-Z]?\.? [A-Z][a-z]{2,}|[A-Z][a-z]{2,},? [A-Z]\.? ?[A-Z]?\.?(?= |$)|\b[A-Z]\. ?[A-Z]\.|,")


def words(text):
    return [w.strip("'").lower() for w in re.findall(r"[A-Za-z']+", text) if w.strip("'")]


def hide_name(dam, owner_type, storage):
    """True if a dam's name should be left out because it might be a private person's.

    Many private dams carry their owner's full name, in too many forms for a rule to find, so every name goes unless the dam is large.
    A large private dam's or a small public dam's name goes if it has initials, or a forename beside another word that isn't plain.
    A name with Jr, Sr or a forename in brackets goes at any size, as does one word followed by another in brackets.
    A small public dam's name also goes if it has two words that aren't plain and nothing that shows it is called after a place.
    """
    if not dam:
        return False
    public = owner_type in PUBLIC
    if not public and storage < LARGE:
        return True
    if re.search(r"\b[JS]r\b", dam) or re.fullmatch(r"[A-Z][a-z]+ \([A-Z][a-z]+\)", dam) or any(FORENAMES & (set(words(x)) - PLAIN) for x in re.findall(r"\(([^)]*)", dam)):
        return True
    if public and storage >= 1000:
        return False
    rest = [w for w in words(dam) if w not in PLAIN]
    letters = [w for w in rest if len(w) == 1 or len(w) == 2 and not set(w) & set("aeiouy") and w not in ABBREVIATIONS]
    if len(rest) > 1 and any(w in FORENAMES for w in rest):
        return True
    long = [w for w in rest if len(w) > 2]
    if public and len(long) > 1 and not PLACE & set(words(dam)):
        return True
    return len(rest) > len(letters) > 0 and bool(INITIALS.search(dam) or re.match(r"[A-Z][a-z]? ", dam))


def get(url):
    for attempt in range(1, 6):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": UA}), timeout=300) as r:
                return r.read()
        except Exception as e:  # noqa: BLE001 - retry network errors, then fail loudly
            if attempt == 5:
                raise SystemExit(f"fetch: {e}")
            time.sleep(10 * attempt)


if __name__ == "__main__":
    body = get(URL)
    lines = io.StringIO(body.decode("utf-8-sig"), newline="")
    note = next(csv.reader([lines.readline()]))
    if note[0] != "Data Last Updated:" or not re.fullmatch(r"\d{4}-\d\d-\d\d", note[1]):
        raise SystemExit(f"fetch: the first line isn't the usual update note: {note}")
    table = csv.DictReader(lines)
    missing = [c for c in [*KEEP, "Owner Names"] if c not in table.fieldnames]
    if missing:
        raise SystemExit(f"fetch: columns missing: {missing}")
    out, n, withheld = io.StringIO(newline=""), 0, 0
    w = csv.writer(out, lineterminator="\n")
    w.writerow([*KEEP, "Name Withheld"])
    for r in sorted(table, key=lambda r: r["Federal ID"]):
        hide = hide_name(r["Dam Name"], r["Primary Owner Type"], float(r["NID Storage (Acre-Ft)"] or 0))
        if hide:
            r["Dam Name"] = ""
            withheld += 1
        w.writerow([*[r[c] for c in KEEP], "yes" if hide else "no"])
        n += 1
    ARCHIVE.mkdir(exist_ok=True)
    (ARCHIVE / "dams.csv.gz").write_bytes(gzip.compress(out.getvalue().encode("utf-8"), 9, mtime=0))
    (ARCHIVE / "sources.json").write_text(json.dumps({
        "retrieved": datetime.date.today().isoformat(), "userAgent": UA, "inventoryUpdated": note[1], "dams": n, "namesWithheld": withheld,
        "note": "dams.csv.gz keeps the columns used, as served and sorted by Federal ID; names of smaller private dams are left out",
        "files": [{"name": "nation.csv", "url": URL, "bytes": len(body), "sha256": hashlib.sha256(body).hexdigest()}]}, indent=2) + "\n")
    print(f"{n} dams, updated {note[1]}, {withheld} names withheld")
