"""Build US presidential pardons, commutations and petitions by president and fiscal year since 1900 from the
US Department of Justice, Office of the Pardon Attorney.

Two pages: the clemency statistics tables (one per president) and the dated list of grants by the sitting president.
data/mass-clemency.csv is kept by hand (proclamations the tables leave out) and is only checked here.
Standard library only. Run: python3 scripts/build.py   (--archive reads the saved pages in archive/ instead)
"""
import csv
import re
import sys
import time
import urllib.error
import urllib.request
from datetime import date, datetime
from html.parser import HTMLParser
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
BASE = "https://www.justice.gov/pardon/"
STATS, LIST = "clemency-statistics", "clemency-grants-president-donald-j-trump-2025-present"
UA = {"User-Agent": "DataHub (+https://datahub.io)"}
NUMBERS = {"William McKinley": 25, "Theodore Roosevelt": 26, "William H. Taft": 27, "Woodrow Wilson": 28,
           "Warren Harding": 29, "Calvin Coolidge": 30, "Herbert Hoover": 31, "Franklin D. Roosevelt": 32,
           "Harry S. Truman": 33, "Dwight D. Eisenhower": 34, "John F. Kennedy": 35, "Lyndon B. Johnson": 36,
           "Richard M. Nixon": 37, "Gerald R. Ford": 38, "Jimmy Carter": 39, "Ronald Reagan": 40,
           "George H.W. Bush": 41, "William J. Clinton": 42, "George W. Bush": 43, "Barack H. Obama": 44,
           "Donald J. Trump": 45, "Joseph R. Biden": 46}
TRUMP_2, TRUMP_2_START = "Donald J. Trump (second term)", date(2025, 1, 20)
# Before 1945 Justice gives whole fiscal years to one president, so years of handover hold two presidents' grants
SHARED = {1902: "William McKinley (to 14 September 1901)", 1909: "William H. Taft (from 4 March 1909)",
          1913: "Woodrow Wilson (from 4 March 1913)", 1921: "Warren Harding (from 4 March 1921)",
          1924: "Warren Harding (to 2 August 1923)", 1929: "Herbert Hoover (from 4 March 1929)",
          1933: "Franklin D. Roosevelt (from 4 March 1933)"}


def fetch(page):
    if "--archive" in sys.argv:
        return (ROOT / "archive" / f"{page}.html").read_text()
    for attempt in range(5):
        try:
            with urllib.request.urlopen(urllib.request.Request(BASE + page, headers=UA), timeout=60) as r:
                return r.read().decode()
        except urllib.error.HTTPError:
            raise  # a refusal is final
        except OSError:
            if attempt == 4:
                raise
            time.sleep(15)


class Tables(HTMLParser):
    """Collect ('text', words) and ('row', [(cell, colspan), ...]) events in page order."""

    def __init__(self, html):
        super().__init__()
        self.events, self.cell, self.row, self.skip = [], None, None, 0
        self.feed(html)

    def handle_starttag(self, tag, attrs):
        if tag in ("script", "style"):
            self.skip += 1
        elif tag == "table":
            self.events.append(("table", None))
        elif tag == "tr":
            self.row = []
        elif tag in ("td", "th") and self.row is not None:
            self.cell, self.span = "", int(dict(attrs).get("colspan") or 1)
        elif tag == "br" and self.cell is not None:
            self.cell += " "

    def handle_endtag(self, tag):
        if tag in ("script", "style"):
            self.skip -= 1
        elif tag in ("td", "th") and self.cell is not None:
            self.row.append((" ".join(self.cell.split()), self.span))
            self.cell = None
        elif tag == "tr" and self.row is not None:
            self.events.append(("row", self.row))
            self.row = None

    def handle_data(self, data):
        if self.skip:
            return
        if self.cell is not None:
            self.cell += data
        elif data.strip():
            self.events.append(("text", " ".join(data.split())))


def num(s):
    s = s.replace(",", "").strip()
    if s in ("", "-"):
        return None
    assert s.isdigit(), s
    return int(s)


def add(*v):
    v = [x for x in v if x is not None]
    return sum(v) if v else None


def updated(html):
    m = re.search(r"Updated ([A-Z][a-z]+ \d{1,2}, \d{4})", html)
    assert m, "no 'Updated' date on the page"
    return datetime.strptime(m[1], "%B %d, %Y").date()


def share(granted, refused):
    return round(100 * granted / (granted + refused), 1) if granted + refused else None


HEADS = {  # number of value columns -> the header words each table shape must carry
    13: ["Pending", "PendingEnd", "Received", "Granted", "Denied", "Closed"],
    11: ["Pending", "Received", "Granted", "Denied", "Closed"],
    9: ["Pending", "Received", "Granted", "DeniedorClosed"],
    8: ["Pending", "Received", "Granted", "Denied", "Closed"],
    6: ["Pending", "Received", "Granted", "DeniedorClosed"]}


def parse_stats(html):
    """Return (rows, totals): one dict per president and fiscal year, plus the page's own Total rows."""
    rows, totals, president, head, sub = [], {}, None, None, None
    last_text = ""
    for kind, value in Tables(html).events:
        if kind == "text":
            if value in NUMBERS:
                last_text = value
            continue
        if kind == "table":
            president, head, sub = last_text, None, None
            assert president in NUMBERS and president not in totals, f"unexpected table for {president}"
            totals[president] = None
            continue
        label = value[0][0]
        if head is None:
            head = value
            assert label == "Fiscal Year", value
            continue
        if sub is None:
            sub = [c for c, _ in value]
            assert sub[0] in ("P", "Pardon"), sub
            continue
        width = sum(s for _, s in head[1:])
        names = [re.sub(r"Petitions|\W|Static", "", c) for c, _ in head[1:]]
        assert len(names) == len(HEADS[width]) and all(n.startswith(h) for n, h in zip(names, HEADS[width])), names
        v = []
        for cell, span in value[1:]:
            v += [num(cell)] + [None] * (span - 1)  # a merged cell holds pardons and commutations together
        merged = any(s > 1 for _, s in value[1:])
        assert len(v) == width, (president, value)
        r = {"split": width in (13, 11, 9) and not merged}
        i = 0
        def pair():
            nonlocal i
            i += 2
            return v[i - 2:i]
        if width in (8, 6):
            r["pending"], r["received"] = [v[0]], [v[1]]
            r["pardons"], r["commutations"] = v[2:4]
            r["respites"], r["remissions"] = (v[4], v[5]) if width == 8 else (None, v[4])
            if width == 8:
                r["denied"], r["closed"] = [v[6]], [v[7]]
            else:
                r["denied_or_closed"] = [v[5]]
        else:
            r["pending"] = pair()
            if width == 13:
                r["pending_end"] = pair()
            r["received"] = pair()
            r["pardons"], r["commutations"], r["remissions"], r["respites"] = *v[i:i + 3], None
            i += 3
            if width == 9:
                r["denied_or_closed"] = pair()
            else:
                r["denied"], r["closed"] = pair(), pair()
        if "denied" in r:
            r["denied_or_closed"] = [add(a, b) for a, b in zip(r["denied"], r["closed"])]
        if label.startswith("Total"):
            totals[president] = r
            continue
        m = re.fullmatch(r"(\d{4}) ?(?:\(([\d.]+) mos\.?\))?", label)
        assert m, label
        r.update(president=president, number=NUMBERS[president], year=int(m[1]), months=float(m[2] or 12), note="")
        rows.append(r)
    return rows, totals


def split_1945(rows):
    """Justice's Roosevelt table carries the whole of fiscal 1945, and Truman's repeats the 2.5 months after he
    took office. Take Truman's part out of Roosevelt's row so that no grant is counted twice."""
    f = next(r for r in rows if r["year"] == 1945 and r["number"] == 32)
    t = next(r for r in rows if r["year"] == 1945 and r["number"] == 33)
    t46 = next(r for r in rows if r["year"] == 1946)
    g = lambda r: add(r["pardons"], r["commutations"], r["respites"], r["remissions"])
    end = lambda r: r["pending"][0] + r["received"][0] - g(r) - r["denied_or_closed"][0]
    # Proof of the overlap: both rows run to the same number of petitions pending on 1 July 1945
    assert f["months"] == 12 and end(f) == end(t) == t46["pending"][0], "FY1945 rows no longer overlap"
    assert not f["respites"]
    full = g(f)
    for k in ("pardons", "commutations", "remissions"):
        f[k] -= t[k]
    f["received"] = [f["received"][0] - t["received"][0]]
    f["denied_or_closed"] = [f["denied_or_closed"][0] - t["denied_or_closed"][0]]
    f["denied"] = f["closed"] = [None]
    f["months"] = 12 - t["months"]
    assert end(f) == t["pending"][0]
    f["note"] = (f"Justice's row covers the whole fiscal year ({full} grants); the {g(t)} in Harry S. Truman's row "
                 "are taken out here so they are not counted twice")


def parse_list(html):
    """Counts by date from the list of grants. Entries marked (Amended) name people already listed."""
    out, names, current = [], [], None
    for kind, value in Tables(html).events:
        if kind == "text":
            m = re.fullmatch(r"([A-Z][a-z]+ \d{1,2}, \d{4})(?: [-–] (.+))?", value)
            if not m:
                continue
            current = None
            if m[2]:
                parts = re.findall(r"(\d+) (?:Posthumous )?(Pardon|Commutation)s?", m[2])
                assert parts, value
                n = {k: int(c) for c, k in parts}
                current = {"date": datetime.strptime(m[1], "%B %d, %Y").date(), "pardons": n.get("Pardon", 0),
                           "commutations": n.get("Commutation", 0), "amended": "Amended" in m[2], "names": 0}
                out.append(current)
        elif kind == "row" and current and not value[0][0].startswith("NAME"):
            current["names"] += 1
            if not current["amended"]:
                names.append(value[0][0])
            else:
                assert value[0][0] in names, f"amended entry for a new name on {current['date']}"
    for r in out:
        assert r["pardons"] + r["commutations"] == r["names"], r
    assert len(names) == len(set(names)), "a name is listed twice"
    assert out[0]["date"] == date(2025, 1, 21) and len(out) >= 34
    merged = {}
    for r in out:
        if not r["amended"]:
            d = merged.setdefault(r["date"], [0, 0])
            d[0] += r["pardons"]
            d[1] += r["commutations"]
    return merged


def write(name, header, rows, key):
    keys = [tuple(r[k] for k in key) for r in rows]
    assert len(keys) == len(set(keys)), f"duplicate keys in {name}"
    with open(ROOT / "data" / f"{name}.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=header, lineterminator="\n")
        w.writeheader()
        for r in rows:
            w.writerow({k: "" if r.get(k) is None else f"{r[k]:g}" if isinstance(r[k], float) else r[k] for k in header})
    print(f"{name}: {len(rows)} rows")


def main():
    stats_html = fetch(STATS)
    if "--archive" not in sys.argv:
        time.sleep(10)  # robots.txt: Crawl-delay: 10
    list_html = fetch(LIST)

    rows, totals = parse_stats(stats_html)
    assert set(totals) == set(NUMBERS), "the set of presidents on the statistics page changed: check the new table"
    rows.sort(key=lambda r: (r["year"], r["number"]))
    assert rows[0]["year"] == 1900 and rows[-1]["year"] >= 2025
    assert {r["year"] for r in rows} == set(range(1900, rows[-1]["year"] + 1))
    for p, t in totals.items():  # the page's own totals (1945 on) must equal the sum of its rows
        mine = [r for r in rows if r["president"] == p]
        if t:
            for k in ("pardons", "commutations", "remissions"):
                assert t[k] == sum(r[k] or 0 for r in mine), (p, k)
            for k in ("received", "denied_or_closed"):
                assert add(*t[k]) == sum(add(*r[k]) or 0 for r in mine), (p, k)
    split_1945(rows)

    by_year, by_type = [], []
    for r in rows:
        total = add(r["pardons"], r["commutations"], r["respites"], r["remissions"])
        refused = add(*r["denied_or_closed"])
        note = r["note"] or (f"Whole fiscal year; includes months under {SHARED[r['year']]}" if r["year"] in SHARED else "")
        base = {"president_number": r["number"], "president": r["president"], "fiscal_year": r["year"], "months": r["months"]}
        by_year.append({**base, "petitions_pending": add(*r["pending"]), "petitions_received": add(*r["received"]),
                        **{k: r[k] for k in ("pardons", "commutations", "respites", "remissions")}, "clemency_total": total,
                        "petitions_denied": add(*r.get("denied", [None])), "petitions_closed": add(*r.get("closed", [None])),
                        "petitions_denied_or_closed": refused, "grant_share": share(total, refused), "note": note})
        if r["split"]:
            for i, kind in enumerate(("pardon", "commutation")):
                get = lambda k: r.get(k, [None, None])[i]
                by_type.append({**base, "petition_type": kind, "petitions_pending": get("pending"),
                                "petitions_received": get("received"), "granted": r[kind + "s"],
                                "petitions_denied": get("denied"), "petitions_closed": get("closed"),
                                "petitions_denied_or_closed": get("denied_or_closed"), "petitions_pending_end": get("pending_end")})

    by_president = []
    for p, n in sorted(NUMBERS.items(), key=lambda x: x[1]):
        mine = [r for r in by_year if r["president"] == p]
        s = lambda k: add(*(r[k] for r in mine))
        months, total = sum(r["months"] for r in mine), s("clemency_total")
        by_president.append({"president_number": n, "president": p, "first_fiscal_year": mine[0]["fiscal_year"],
                             "last_fiscal_year": mine[-1]["fiscal_year"], "months_covered": months,
                             **{k: s(k) for k in ("pardons", "commutations", "respites", "remissions")},
                             "clemency_total": total, "clemency_per_year": round(total / months * 12, 1),
                             "petitions_received": s("petitions_received"),
                             "petitions_denied_or_closed": s("petitions_denied_or_closed"),
                             "grant_share": share(total, s("petitions_denied_or_closed")),
                             "source": "Clemency statistics table", "as_of": updated(stats_html)})
    grants, as_of = parse_list(list_html), updated(list_html)
    pardons, commutations = (sum(v[i] for v in grants.values()) for i in (0, 1))
    months = round((as_of - TRUMP_2_START).days / 365.25 * 12, 1)
    fy = lambda d: d.year + (d.month >= 10)
    by_president.append({"president_number": 47, "president": TRUMP_2, "first_fiscal_year": 2025, "last_fiscal_year": fy(as_of),
                         "months_covered": months, "pardons": pardons, "commutations": commutations,
                         "clemency_total": pardons + commutations,
                         "clemency_per_year": round((pardons + commutations) / months * 12, 1),
                         "source": "List of clemency grants", "as_of": as_of})
    since = [{"date": d, "fiscal_year": fy(d), "pardons": p, "commutations": c} for d, (p, c) in sorted(grants.items())]

    counts = ["pardons", "commutations", "respites", "remissions", "clemency_total"]
    ident = ["president_number", "president"]
    write("clemency-by-president", ident + ["first_fiscal_year", "last_fiscal_year", "months_covered"] + counts +
          ["clemency_per_year", "petitions_received", "petitions_denied_or_closed", "grant_share", "source", "as_of"],
          by_president, ["president_number"])
    write("clemency-by-fiscal-year", ident + ["fiscal_year", "months", "petitions_pending", "petitions_received"] + counts +
          ["petitions_denied", "petitions_closed", "petitions_denied_or_closed", "grant_share", "note"],
          by_year, ["president_number", "fiscal_year"])
    write("petitions-by-type", ident + ["fiscal_year", "months", "petition_type", "petitions_pending", "petitions_received",
          "granted", "petitions_denied", "petitions_closed", "petitions_denied_or_closed", "petitions_pending_end"],
          by_type, ["president_number", "fiscal_year", "petition_type"])
    write("grants-since-2025", ["date", "fiscal_year", "pardons", "commutations"], since, ["date"])
    mass = list(csv.DictReader(open(ROOT / "data" / "mass-clemency.csv")))
    assert len(mass) >= 7 and all(r["source_url"].startswith("https://") for r in mass)


if __name__ == "__main__":
    main()
