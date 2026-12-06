"""Build crawlable grant disclosures from the same verified edition used by search."""
from collections import Counter
from decimal import Decimal
from html import escape
import json
from urllib.parse import quote, urlencode
from xml.etree import ElementTree as ET

PROVINCES = dict(AB="Alberta", BC="British Columbia", MB="Manitoba", NB="New Brunswick",
                 NL="Newfoundland and Labrador", NS="Nova Scotia", NT="Northwest Territories",
                 NU="Nunavut", ON="Ontario", PE="Prince Edward Island", QC="Quebec",
                 SK="Saskatchewan", YT="Yukon")
LICENCE = "https://open.canada.ca/en/open-government-licence-canada"

def link(href, label):
    return f'<a href="{escape(href, quote=True)}">{escape(label)}</a>'

def list_links(items):
    return '<ul class="dirs">' + ''.join(f'<li>{link(href,title)}</li>' for href,title in items) + '</ul>'

def example_records(rows):
    cards = []
    for row in sorted(rows, key=lambda r: (r.get("amended") or r.get("start") or "", r["ref"]), reverse=True)[:8]:
        kind = ("Original disclosure" if row.get("version") == "0" else
                "Amendment " + row["version"] if row.get("version") else "Version unspecified")
        title = row.get("title") or row.get("program") or "Disclosed agreement"
        value = "Value unavailable" if not row.get("value") else f'${Decimal(row["value"]):,.2f} CAD agreement value'
        details = [row.get("city"), row.get("province")]
        if row.get("amended"):
            details.append("Amended " + row["amended"])
        elif row.get("start"):
            details.append("Starts " + row["start"])
        report = "https://search.open.canada.ca/grants/record/" + quote(",".join((row["owner"],row["ref"],"current")), safe="")
        cards.append(f'<article><div class="terms"><span>{escape(kind)}</span><strong>{escape(value)}</strong></div><h3>{escape(row["recipient"])}</h3><p>{escape(title)}</p>'
                     f'<p>{escape(" · ".join(d for d in details if d))}</p>{link(report, "Federal record · " + row["ref"])}</article>')
    return ''.join(cards)

def render_collections(stage, tool, page):
    manifest = json.loads((stage / "data/manifest.json").read_text())
    rows = json.loads((stage / "data/records.json").read_text())
    groups = manifest["collections"]
    if not rows or len(rows) != manifest["source_rows"] or len(rows) != sum(g["records"] for g in groups):
        raise ValueError("Disclosure totals disagree")
    checked = manifest["checked_at"][:10]
    modified = manifest["source_modified"][:10]
    scope = (f'{len(rows):,} disclosure records across {len(groups)} collections. Federal source file modified '
             f'{modified}. CoolCode checked it on {checked}.')
    scope += (" Verified against the complete federal CSV." if manifest.get("method") == "official-csv"
              else " Retrieved through the federal DataStore.")
    source = link(manifest["source"], "Government of Canada dataset and data dictionary")
    dates = f'<p class="dates">{escape(scope)} {source}.</p>'
    on_coolcode = tool["source"].rstrip("/") == "https://github.com/jsdyer/" + tool["id"] and tool["id"] != "coolcode-tool-template"
    base = "https://coolcode.ca" + tool["url"]
    paths = []

    def save(path, title, description, content):
        paths.append(path)
        location = stage / path
        location.mkdir(parents=True)
        back = "../" * len(path.strip("/").split("/"))
        canonical = f'<link rel="canonical" href="{escape(base + path)}">' if on_coolcode else ""
        track = '<script defer src="/assets/tool-metrics.js" referrerpolicy="no-referrer"></script>' if on_coolcode else ""
        (location / "index.html").write_text(f'''<!doctype html>
<html lang="en-CA"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{escape(title)} · Grant Trail · CoolCode</title><meta name="description" content="{escape(description)}">{canonical}
<meta name="theme-color" content="#ad251b"><link rel="icon" type="image/svg+xml" href="{back}trail.svg"><link rel="stylesheet" href="{back}style.css">{track}</head><body class="directory" data-tool-id="{escape(tool["id"])}">
<a class="skip" href="#main">Skip to content</a><header>{link(back,"← Search Grant Trail")}{link(back+"collections/","All collections")}</header>
<main id="main"><h1>{escape(title)}</h1><p class="intro">{escape(description)}</p>{content}{dates}</main>
<footer>{link("https://coolcode.ca/","CoolCode.ca")} · {link(LICENCE,"Open Government Licence – Canada")}</footer></body></html>''')

    collection_links = [(g["id"] + "/", g["title"] + f' ({g["records"]:,} records)') for g in groups]
    save("collections/", "Federal grant and contribution collections",
         "Choose a collection to see recipients, recent disclosures and provincial or territorial breakdowns.",
         list_links(collection_links) + '<p>Counts include original records and reported amendments. Locations describe recipients. '
         + link("https://search.open.canada.ca/grants/","Search all federal departments") + '.</p>')
    for group in groups:
        group_id = group["id"]
        subset = [row for row in rows if row["collection"] == group_id]
        if len(subset) != group["records"] or not subset:
            raise ValueError("A collection is incomplete")
        provinces = Counter(row["province"] for row in subset if row.get("country") == "CA" and row.get("province") in PROVINCES)
        group_path = "collections/" + group_id + "/"
        places = [(ab.lower()+"/", f'{PROVINCES[ab]} ({count:,})') for ab,count in sorted(provinces.items(),key=lambda pair:PROVINCES[pair[0]]) if count >= 5]
        intro = f'{len(subset):,} disclosure records. {group["scope"]}'
        content = f'<p>{link("../../#"+urlencode({"collection":group_id}),"Search all records in this collection")}</p>'
        if places:
            content += '<h2>Recipient locations with at least five records</h2>' + list_links(places)
        content += '<h2>Recently started or amended agreements</h2>' + example_records(subset)
        save(group_path,group["title"] + " funding disclosures",intro,content)
        for ab, count in provinces.items():
            if count < 5:
                continue
            place_rows = [r for r in subset if r.get("country") == "CA" and r.get("province") == ab]
            params = {"collection":group_id,"province":ab}
            cities = Counter(r["city"].strip().casefold() for r in place_rows if r.get("city"))
            labels = {r["city"].strip().casefold():r["city"] for r in place_rows if r.get("city")}
            body = f'<p>{link("../../../#"+urlencode(params),"Search these disclosures by recipient, city, riding or agreement")}</p>'
            if cities:
                body += '<h2>Explore recipient communities</h2>' + list_links([
                    ("../../../#"+urlencode({**params,"q":labels[city]}),f'{labels[city]} ({n:,} records)') for city,n in cities.most_common(5)])
            body += '<h2>Recently started or amended agreements</h2>' + example_records(place_rows)
            body += f'<p>{link("../", "Other locations in this collection")}. {link("https://coolcode.ca/contractpatterns/", "Explore federal contract disclosures")}.</p>'
            name = PROVINCES[ab]
            save(group_path + ab.lower() + "/", group["title"] + " funding in " + name,
                 f'{count:,} disclosures with a recipient address in {name}. Each amount is the reported agreement value. The project may take place elsewhere.',body)
    if on_coolcode:
        urls = ET.Element("urlset", xmlns="http://www.sitemaps.org/schemas/sitemap/0.9")
        for path in paths:
            ET.SubElement(ET.SubElement(urls,"url"),"loc").text = base + path
        ET.ElementTree(urls).write(stage / "sitemap.xml",encoding="utf-8",xml_declaration=True)
    def options(items):
        return ''.join(f'<option value="{escape(key)}">{escape(name)}</option>' for key,name in items)
    region_codes = {r["province"] for r in rows if r.get("country") == "CA" and r.get("province") in PROVINCES}
    page = page.replace("<!-- collection-options -->", options([(g["id"], g["title"]) for g in groups]))
    page = page.replace("<!-- province-options -->", options(sorted(((ab,PROVINCES[ab]) for ab in region_codes),key=lambda item:item[1])))
    # All bars share the same denominator. Each row links to its collection and search.
    largest = max(g["records"] for g in groups)
    entries = []
    for group in sorted(groups, key=lambda g: -g["records"]):
        label = group["title"]
        count = group["records"]
        detail = link("./collections/" + group["id"] + "/", label)
        query = "#" + urlencode({"collection":group["id"]})
        unit = "record" if count == 1 else "records"
        entries.append(f'<li><strong>{detail}</strong><a class="open-count" href="{query}" '
                       f'aria-label="Search {count:,} {unit} in {escape(label, quote=True)}">'
                       f'<span class="bar" aria-hidden="true"><i style="width:{100*count/largest:.4f}%"></i></span>'
                       f'<span>Search {count:,} {unit}</span></a></li>')
    overview = ('<section id="overview"><h2>Disclosures by collection</h2>'
                '<p>Choose a bar to search that collection. Counts include original disclosures and amendments.</p>'
                '<ul class="counts">' + ''.join(entries) + '</ul>' + dates + '</section>')
    return page.replace("<!-- collections-summary -->", overview)
