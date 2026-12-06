"""Fetch complete, narrowly defined federal disclosure collections from official federal sources."""
import argparse
import csv
import hashlib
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
    return {key: item.get(key) for key in ("last_modified", "url", "size", "hash")}


class EmptyDataStore(ValueError):
    pass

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
        if expected == 0 and not part["records"]:
            raise EmptyDataStore(f"DataStore returned zero rows for {group['id']}")
        if expected != part["total"] or expected <= 0 or not part["records"]:
            raise ValueError(f"Source changed or collection is empty: {group['id']}")
        records = part["records"]
        rows.extend(records)
        offset += len(records)
    if len(rows) != expected or len({r["_id"] for r in rows}) != expected:
        raise ValueError(f"Incomplete collection: {group['id']}")
    return compact(group, rows)


def compact(group, rows):
    result = []
    for raw in rows:
        item = {k: str(raw[f]).replace("\r\n", "\n").strip() for k, f in FIELDS.items() if raw.get(f) is not None and str(raw[f]).strip()}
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

def verify_file(path, resource):
    # The publisher supplies MD5 for file identity. HTTPS authenticates the source.
    if not resource["size"] or path.stat().st_size != resource["size"]:
        raise ValueError("Federal CSV size does not match the catalogue")
    with path.open("rb") as stream:
        digest = hashlib.file_digest(stream, lambda: hashlib.md5(usedforsecurity=False)).hexdigest()
    if digest != resource["hash"]:
        raise ValueError("Federal CSV checksum does not match the catalogue")


def collect_file(path, resource, groups):
    verify_file(path, resource)
    selected = [[] for _ in groups]
    owners = {}
    for i, group in enumerate(groups):
        if set(group["filters"]) != {"owner_org"}:
            raise ValueError("CSV recovery requires an owner-only filter")
        # Do not approximate arbitrary full-text searches. This reviewed collection
        # includes the named program and its streams under their common prefix.
        query = group.get("query")
        if query and query != {"prog_name_en": "Sport Support Program"}:
            raise ValueError("No reviewed CSV equivalent for this DataStore query")
        owners.setdefault(group["filters"]["owner_org"], []).append(i)
    csv.field_size_limit(4 * 1024 * 1024)
    with path.open(encoding="utf-8-sig", newline="") as stream:
        reader = csv.reader(stream, strict=True)
        names = next(reader)
        required = {"owner_org", *FIELDS.values()}
        if not required.issubset(names) or len(set(names)) != len(names):
            raise ValueError("Unexpected federal CSV columns")
        owner = names.index("owner_org")
        for values in reader:
            if len(values) != len(names):
                raise ValueError(f"Malformed federal CSV near line {reader.line_num}")
            candidates = owners.get(values[owner])
            if not candidates:
                continue
            row = dict(zip(names, values))
            for i in candidates:
                if groups[i].get("query") and not re.match(
                    r"^Sport Support Program(?:$|\s*-)", row["prog_name_en"].strip(), re.I
                ):
                    continue
                selected[i].append(row)
    if not all(selected):
        raise ValueError("A federal CSV collection is empty")
    return [compact(group, rows) for group, rows in zip(groups, selected)]


def download_file(resource, groups):
    url = resource["url"]
    if url != f"https://open.canada.ca/data/dataset/{PACKAGE}/resource/{RESOURCE}/download/grants.csv":
        raise ValueError("Unexpected federal download URL")
    if not 0 < resource["size"] <= 5_000_000_000:
        raise ValueError("Check the size of the federal CSV before downloading")
    with tempfile.TemporaryDirectory() as work:
        path = Path(work) / "grants.csv"
        with urlopen(Request(url, headers={"User-Agent": "CoolCode.ca Grant Trail open data"}), timeout=180) as response:
            if response.status != 200 or not response.geturl().startswith("https://"):
                raise ValueError("Expected the complete federal CSV over HTTPS")
            with path.open("wb") as out:
                while chunk := response.read(1024 * 1024):
                    if out.tell() + len(chunk) > resource["size"]:
                        raise ValueError("Federal CSV exceeds the catalogue size")
                    out.write(chunk)
        return collect_file(path, resource, groups)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--bulk-file", type=Path, help="Verify and import an already downloaded current official grants.csv")
    args = parser.parse_args()
    config = json.loads((ROOT / "config/collections.json").read_text())
    if len({g["id"] for g in config}) != len(config) or not all(re.fullmatch("[a-z0-9-]+", g["id"]) for g in config):
        raise ValueError("Collection IDs must be unique lowercase slugs")
    resource = edition()
    source_date = resource["last_modified"]
    method = "datastore"
    if args.bulk_file:
        batches = collect_file(args.bulk_file, resource, config)
        method = "official-csv"
    else:
        try:
            with ThreadPoolExecutor(max_workers=3) as pool:
                batches = list(pool.map(collect, config))
        except EmptyDataStore as error:
            print(f"{error}. Checking the complete official CSV instead.", flush=True)
            batches = download_file(resource, config)
            method = "official-csv"
    if edition() != resource:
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
    manifest["method"] = method
    if method == "official-csv":
        manifest["file"] = {k: resource[k] for k in ("url", "size", "hash")}
    out = ROOT / "web/data"
    with tempfile.TemporaryDirectory(dir=out) as d:
        p = Path(d)
        for filename, data in (("records.json", rows), ("manifest.json", manifest)):
            (p / filename).write_text(json.dumps(data, ensure_ascii=False, separators=(",",":"))+"\n")
        for filename in ("records.json","manifest.json"):
            (p / filename).replace(out / filename)

if __name__ == "__main__":
    main()
