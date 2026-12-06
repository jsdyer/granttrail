import csv
import hashlib
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import refresh


class FederalCSV(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.path = Path(tmp.name) / "grants.csv"
        self.groups = [{"id": "sport", "filters": {"owner_org": "pch"},
                        "query": {"prog_name_en": "Sport Support Program"}},
                       {"id": "new", "filters": {"owner_org": "new"}}]
        with self.path.open("w", encoding="utf-8-sig", newline="") as f:
            writer = csv.DictWriter(f, fieldnames=[*refresh.FIELDS.values(), "owner_org", "recipient_postal_code"])
            writer.writeheader()
            for i, (owner, program) in enumerate([
                ("pch", "Sport Support Program"),
                ("pch", "Sport Support Program - National Sport Organizations"),
                ("pch", "Unrelated Sport Support Program"),
                ("pch", "Sport Support Programming"),
                ("new", "Programme, bilingue"),
            ]):
                writer.writerow(dict(owner_org=owner, prog_name_en=program, recipient_legal_name="Example",
                                     ref_number=str(i), agreement_title_fr="Titre\r\ncomplet", recipient_postal_code="omitted"))
        self.resource = {"size": self.path.stat().st_size,
                         "hash": hashlib.md5(self.path.read_bytes(), usedforsecurity=False).hexdigest()}

    def test_scope_and_compact_fields(self):
        sport, new = refresh.collect_file(self.path, self.resource, self.groups)
        self.assertEqual([r["ref"] for r in sport], ["0", "1"])
        self.assertEqual(new[0]["title"], "Titre\ncomplet")
        self.assertNotIn("recipient_postal_code", new[0])

    def test_reject_truncated_changed_or_empty(self):
        for updates in ({"size": 1}, {"hash": "0" * 32}):
            with self.assertRaises(ValueError):
                refresh.collect_file(self.path, {**self.resource, **updates}, self.groups)
        self.groups[1]["filters"]["owner_org"] = "absent"
        with self.assertRaisesRegex(ValueError, "empty"):
            refresh.collect_file(self.path, self.resource, self.groups)

    def test_do_not_guess_other_full_text_searches(self):
        self.groups[0]["query"]["prog_name_en"] = "other"
        with self.assertRaisesRegex(ValueError, "No reviewed"):
            refresh.collect_file(self.path, self.resource, self.groups)

    def test_only_a_genuine_zero_result_requests_csv_recovery(self):
        with patch.object(refresh, "request", return_value={"total": 0, "records": []}):
            with self.assertRaises(refresh.EmptyDataStore):
                refresh.collect(self.groups[0])
        with patch.object(refresh, "request", return_value={"total": 300, "records": []}):
            with self.assertRaisesRegex(ValueError, "Source changed") as failure:
                refresh.collect(self.groups[0])
            self.assertNotIsInstance(failure.exception, refresh.EmptyDataStore)

    def test_empty_api_uses_one_verified_edition_and_refuses_replacement_mid_run(self):
        root = self.path.parent
        (root / "config").mkdir()
        (root / "config/collections.json").write_text(json.dumps(self.groups))
        out = root / "web/data"
        out.mkdir(parents=True)
        resource = dict(self.resource, last_modified="2026-12-05", url="https://open.canada.ca/example")
        batches = refresh.collect_file(self.path, resource, self.groups)
        with patch.object(refresh, "ROOT", root), patch.object(sys, "argv", ["refresh.py"]), \
                patch.object(refresh, "collect", side_effect=refresh.EmptyDataStore("empty")), \
                patch.object(refresh, "download_file", return_value=batches) as download, \
                patch.object(refresh, "edition", return_value=resource) as edition:
            refresh.main()
            download.assert_called_once_with(resource, self.groups)
            before = (out / "manifest.json").read_bytes()
            manifest = json.loads(before)
            self.assertEqual(manifest["method"], "official-csv")
            self.assertEqual(manifest["source_rows"], 3)
            edition.side_effect = [resource, dict(resource, hash="0" * 32)]
            with self.assertRaisesRegex(ValueError, "replaced"):
                refresh.main()
            self.assertEqual((out / "manifest.json").read_bytes(), before)
