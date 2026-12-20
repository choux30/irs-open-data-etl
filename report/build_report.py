"""Self-contained HTML with accessible inline graphics and complete result tables."""

import csv
from datetime import date
from html import escape
from string import Template

from src.analysis import previous, queries, results
from src.extract import INDEX, ROOT

NAMES = {
    "CA": "California",
    "TX": "Texas",
    "NY": "New York",
    "FL": "Florida",
    "PA": "Pennsylvania",
    "OH": "Ohio",
    "IL": "Illinois",
    "NC": "North Carolina",
    "MI": "Michigan",
    "GA": "Georgia",
}


def fmt(x):
    if x is None:
        return "Unavailable"
    if isinstance(x, str):
        return escape(x)
    return f"{x:,}"


def table(rows):
    if not rows:
        return "<p>No matching rows for this snapshot.</p>"
    headings = "".join(
        f"<th scope='col'>{escape(k.replace('_', ' ').capitalize())}</th>" for k in rows[0]
    )
    body = "".join(
        "<tr>" + "".join(f"<td>{fmt(v)}</td>" for v in r.values()) + "</tr>" for r in rows
    )
    return f"<div class='scroll' tabindex='0'><table><thead><tr>{headings}</tr></thead><tbody>{body}</tbody></table></div>"


def strip(pct):
    return f"""<svg viewBox="0 0 500 14" width="100%" aria-hidden="true">
    <defs><pattern id="tiles{str(pct).replace(".", "_")}" width="5" height="14" patternUnits="userSpaceOnUse">
    <rect width="1.2" height="14" fill="#113e36"/></pattern></defs>
    <rect width="500" height="14" fill="#38645a"/><rect width="{pct * 5}" height="14" fill="#d2ef91"/>
    <rect width="500" height="14" fill="url(#tiles{str(pct).replace(".", "_")})"/></svg>"""


def bars(rows, label):
    if not rows:
        return "<p>No matching records.</p>"
    largest = max(r["organizations"] for r in rows)
    out = []
    for r in rows:
        val = r["organizations"]
        out.append(f"""<div class="bar"><span>{escape(label(r))}</span>
        <svg width="100%" height="12" aria-hidden="true"><rect width="100%" height="12" fill="#e9eee8"/>
        <rect width="{100 * val / largest}%" height="12" fill="currentColor"/></svg>
        <strong>{val:,}</strong></div>""")
    return "".join(out)


def render(db, home, month, scope):
    dest = home / "report" / month
    dest.mkdir(parents=True, exist_ok=True)
    outputs = results(db, month)
    geo, decades, wealth, subs, _found, forms, zero, austin, changes, quality = outputs.values()
    q = quality[0]
    n = q["rows_curated"]
    assets = wealth[0]
    pct = assets["share_pct"]
    c3 = sum(row["c3"] for row in subs)
    tx = next((r["organizations"] for r in geo if r["area"] == "TX"), 0)
    paired = sum(r["complete_pairs"] for r in zero)
    both = sum(r["both_zero"] for r in zero)
    if pct is None:
        headline = "Asset share unavailable"
        comparison = "There are no reported positive assets in this snapshot."
    else:
        headline = f"The largest 1% account for <em>{pct:.2f}%</em> of reported assets."
        top_share = 100 * assets["top_count"] / assets["reporters"]
        if assets["reporters"] < 100:
            headline = f"The largest reporter accounts for <em>{pct:.2f}%</em> of reported assets."
        comparison = f"""<div>Organizations reporting assets <b>Top {top_share:.2f}%</b></div>{strip(top_share)}
        <div>Share of reported assets <b>{pct:.2f}%</b></div>{strip(pct)}
        <p>The top {assets["top_count"]:,} of {assets["reporters"]:,} reporters account for
        ${assets["top_assets"]:,} of ${assets["total_assets"]:,}. We round the top 1% up to a whole organization. The ranking includes zeros and
        excludes {n - assets["reporters"]:,} missing amounts.</p>"""
    count = q["published_count"]
    warning = ""
    if count and count != q["rows_raw"]:
        delta = q["rows_raw"] - count
        warning = f"""<aside><b>Source count discrepancy</b>
        The IRS page lists {count:,} records. The four CSVs contain {q["rows_raw"]:,}
        ({delta:+,}, {100 * delta / count:+.2f}%). This falls within the project's 1% tolerance.
        The cause is unknown. All findings use the retained rows.</aside>"""
    change_text = f"No comparison available. The {previous(month)} snapshot has not been loaded."
    if changes:
        r = changes[0]
        change_text = f"Since {previous(month)}, {r['appeared']:,} EINs appeared, {r['disappeared']:,} disappeared and {r['status_changes']:,} changed status. These changes alone cannot establish revocation."
    findings = [
        f"{NAMES.get(geo[0]['area'], geo[0]['area'])} has {geo[0]['organizations']:,} records.",
        f"{sum(r['organizations'] for r in decades):,} records have a known ruling date.",
        f"{assets['reporters']:,} organizations report an asset amount.",
        f"{c3:,} organizations carry subsection 03.",
        "Asset medians use reported amounts, including zeros.",
        f"The most common requirement is {forms[0]['requirement']} ({forms[0]['organizations']:,} records).",
        f"{both:,} of {paired:,} complete income and revenue pairs are both zero.",
        f"{austin[0]['organizations']:,} Austin records include code {austin[0]['code']}."
        if austin
        else "No Austin activity codes.",
        change_text,
        f"{q['unknown_subsections']:,} records have an unmapped or missing subsection.",
    ]
    details = []
    for i, (key, sql) in enumerate(queries(month)):
        rows = outputs[key]
        comments = [s for s in sql.splitlines() if s.startswith("--")]
        title, method, _, caveat = [s.split(": ", 1)[1] for s in comments]
        if rows:
            with (dest / (key + ".csv")).open("w", newline="", encoding="utf8") as file:
                writer = csv.DictWriter(file, fieldnames=list(rows[0]))
                writer.writeheader()
                writer.writerows(rows)
        else:
            headers = [c[0] for c in db.execute(sql).description]
            (dest / (key + ".csv")).write_text(",".join(headers) + "\n")
        if key.startswith("10"):
            rows = [{k: r[k] for k in ["field_name", "null_count", "missing_pct"]} for r in rows]
        details.append(f"""<details><summary><small>{i + 1:02d}</small>{escape(title)}</summary>
        <div class="inside"><strong>{escape(findings[i])}</strong><p>{escape(method)} {escape(caveat)}</p>
        {table(rows)}<details class="sql"><summary>View SQL</summary>
        <pre tabindex="0">{escape(chr(10).join(line for line in sql.splitlines() if not line.startswith("--")))}</pre></details></div></details>""")
    sources = db.execute(
        """select source_file, rows_raw, rows_curated, sha256,cast(downloaded_at as date), posted
        from load_history where extract_month=? order by source_file""",
        [month],
    ).fetchall()
    lineage = table(
        [
            {"file": file, "raw": a, "retained": b, "sha256": sha}
            for file, a, b, sha, _, _ in sources
        ]
    )
    reasons = db.execute(
        "select reason,count(*) from rejects where extract_month=? group by 1 order by 1",
        [month],
    ).fetchall()
    reason_text = " ".join(f"{r.replace('_', ' ').capitalize()} ({num:,})." for r, num in reasons)
    source_note = (
        f"""<a href="{INDEX}">IRS Exempt Organizations Business Master File Extract</a>,
        posted {sources[0][5]} and accessed {sources[0][4]} UTC."""
        if scope != "demo"
        else "Synthetic fixture only. No IRS records."
    )
    template = Template((ROOT / "report/template.html").read_text())
    html = template.substitute(
        period=date.fromisoformat(month + "-01").strftime("%B %Y"),
        scope={
            "demo": "Synthetic demo",
            "all": "All four regions",
            "texas": "Texas only",
        }[scope],
        n=fmt(n),
        c3=f"{100 * c3 / n:.2f}%",
        c3count=fmt(c3),
        tx=fmt(tx),
        headline=headline,
        comparison=comparison,
        areas=bars(geo[:7], lambda r: NAMES.get(r["area"], r["area"])),
        cohorts=bars(decades[-7:], lambda r: str(r["decade"]) + "s"),
        warning=warning,
        details="".join(details),
        raw=fmt(q["rows_raw"]),
        rejects=fmt(q["rows_rejected"]),
        duplicate=fmt(q["duplicate_eins"]),
        negative=fmt(q["negative_incomes"]),
        zips=fmt(q["zip_warnings"]),
        future=fmt(q["future_rulings"]),
        reasons=escape(reason_text),
        source=source_note,
        lineage=lineage,
    )
    page = dest / "index.html"
    page.write_text(html, encoding="utf8")
    return page
