"""Fetch complete, narrowly defined federal disclosure collections from the GC DataStore."""
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from decimal import Decimal, InvalidOperation
import json
from pathlib import Path
import re
import tempfile
import time
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import Request, urlopen

ROOT = Path(__file__).resolve().parents[1]
PACKAGE = "432527ab-7aac-45b5-81d6-7597107a7013"
RESOURCE = "1d15a62f-5656-49ad-8c88-f40ce689d831"
API = "https://open.canada.ca/data/api/3/action/"
SOURCE = "https://open.canada.ca/data/en/dataset/" + PACKAGE
# The compact edition deliberately omits street addresses and postal codes.
FIELDS = {
    "ref": "ref_number", "version": "amendment_number", "amended": "amendment_date",
    "recipient": "recipient_legal_name", "alias": "recipient_operating_name",
    "city": "recipient_city", "province": "recipient_province", "riding": "federal_riding_name_en",
    "country": "recipient_country", "program": "prog_name_en", "title": "agreement_title_en",
    "title_fr": "agreement_title_fr", "number": "agreement_number", "value": "agreement_value",
    "start": "agreement_start_date", "end": "agreement_end_date", "kind": "agreement_type",
}
def request(action, **params):
    url = API + action + "?" + urlencode(params)
    for attempt in range(4):
        try:
            with urlopen(Request(url, headers={"User-Agent": "CoolCode.ca Grant Trail open data"}), timeout=100) as response:
                data = json.load(response)
            if not data.get("success"):
                raise ValueError(f"{action} rejected by publisher")
            return data["result"]
        except (HTTPError, URLError, TimeoutError) as error:
            if attempt == 3 or isinstance(error, HTTPError) and 400 <= error.code < 429:
                raise
            time.sleep(2 ** attempt)
def edition():
    resources = request("package_show", id=PACKAGE)["resources"]
    item = next(r for r in resources if r["id"] == RESOURCE)
    return item["last_modified"]
def collect(group):
    rows = []
    expected = None
    fields = ",".join(["_id", *FIELDS.values()])
    offset = 0
    while expected is None or offset < expected:
        part = request("datastore_search", resource_id=RESOURCE, filters=json.dumps(group["filters"]),
                       fields=fields, limit=500, offset=offset, sort="_id asc",
                       **({"q": json.dumps(group["query"])} if group.get("query") else {}))
        if expected is None:
            expected = part["total"]
        if expected != part["total"] or expected <= 0 or not part["records"]:
            raise ValueError(f"Source changed or collection is empty: {group['id']}")
        records = part["records"]
        rows.extend(records)
        offset += len(records)
    if len(rows) != expected or len({r["_id"] for r in rows}) != expected:
        raise ValueError(f"Incomplete collection: {group['id']}")
    result = []
    for raw in rows:
        item = {k: str(raw[f]).strip() for k, f in FIELDS.items() if raw.get(f) is not None and str(raw[f]).strip()}
        if not item.get("ref") or not item.get("recipient"):
            raise ValueError("Missing disclosure reference or recipient")
        if item.get("title_fr") and not item.get("title"):
            item["title"] = item["title_fr"]
        item.pop("title_fr", None)
        if "value" in item:
            try:
                amount = Decimal(item["value"])
            except InvalidOperation as exc:
                raise ValueError("Invalid agreement value") from exc
            if not amount.is_finite():
                raise ValueError("Nonfinite value")
            item["value"] = format(amount, "f")
        item["collection"] = group["id"]
        item["owner"] = group["filters"]["owner_org"]
        result.append(item)
    print(group["id"], len(result), flush=True)
    return result

def main():
    config = json.loads((ROOT / "config/collections.json").read_text())
    if len({g["id"] for g in config}) != len(config) or not all(re.fullmatch("[a-z0-9-]+", g["id"]) for g in config):
        raise ValueError("Collection IDs must be unique lowercase slugs")
    source_date = edition()
    with ThreadPoolExecutor(max_workers=3) as pool:
        batches = list(pool.map(collect, config))
    if edition() != source_date:
        raise ValueError("Source was replaced during retrieval. Retry after publication finishes.")
    seen = set()
    for group, batch in zip(config,batches):
        # Keep collections disjoint. A reference can have multiple amendment rows.
        keys = {(r["owner"], r["ref"], r.get("version"), r.get("amended")) for r in batch}
        if seen.intersection(keys):
            raise ValueError("Overlapping collection definitions")
        seen.update(keys)
    rows = [r for batch in batches for r in batch]
    now = datetime.now(timezone.utc).isoformat(timespec="seconds").replace("+00:00","Z")
    manifest = {"source": SOURCE, "resource_id": RESOURCE, "source_modified": source_date,
                "checked_at": now, "source_rows": len(rows),
                "collections": [{**group,"records":len(batch)} for group,batch in zip(config,batches)]}
    out = ROOT / "web/data"
    with tempfile.TemporaryDirectory(dir=out) as d:
        p = Path(d)
        for filename, data in (("records.json", rows), ("manifest.json", manifest)):
            (p / filename).write_text(json.dumps(data, ensure_ascii=False, separators=(",",":"))+"\n")
        for filename in ("records.json","manifest.json"):
            (p / filename).replace(out / filename)

if __name__ == "__main__":
    main()
