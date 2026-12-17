"""Unit tests for package/scripts/osdr_query.py (standard library only)."""

import io
import sys
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from unittest import mock

SCRIPT_DIR = Path(__file__).resolve().parent.parent / "package" / "scripts"
sys.path.insert(0, str(SCRIPT_DIR))

import osdr_query  # noqa: E402


class TestSwapCharFactor(unittest.TestCase):
    def test_swaps_characteristic_to_factor_value(self):
        url = osdr_query.build(
            "samples", ["organism=musculus", "tissue=liver", "sex=female"], "json.records", False
        )
        swapped = osdr_query.swap_char_factor(url)
        self.assertIsNotNone(swapped)
        self.assertIn("study.characteristics.organism=/musculus/", swapped)
        self.assertIn("study.factor%20value.material%20type=/liver/", swapped)
        self.assertIn("study.factor%20value.sex=/female/", swapped)
        self.assertNotIn("study.characteristics.sex=", swapped)

    def test_swaps_factor_value_to_characteristic(self):
        url = osdr_query.build(
            "samples", ["organism=musculus", "factor.sex=female"], "json.records", False
        )
        swapped = osdr_query.swap_char_factor(url)
        self.assertIsNotNone(swapped)
        self.assertIn("study.characteristics.sex=/female/", swapped)
        self.assertNotIn("study.factor%20value.sex=", swapped)

    def test_swaps_both_directions_simultaneously_in_single_url(self):
        url = osdr_query.build(
            "samples", ["sex=female", "factor.age=12"], "json.records", False
        )
        swapped = osdr_query.swap_char_factor(url)
        self.assertIsNotNone(swapped)
        self.assertIn("study.factor%20value.sex=/female/", swapped)
        self.assertIn("study.characteristics.age=/12/", swapped)

    def test_returns_none_when_no_swappable_field_present(self):
        url = osdr_query.build("datasets", ["organism=drosophila"], "json.records", False)
        self.assertIsNone(osdr_query.swap_char_factor(url))


class TestSummariseAndCliGuards(unittest.TestCase):
    def test_html_200_maintenance_page_returns_nonzero(self):
        buf = io.StringIO()
        with redirect_stdout(buf):
            rc = osdr_query.summarise(
                "https://visualization.osdr.nasa.gov/biodata/api/v2/query/datasets/",
                200,
                b"<!DOCTYPE html><html><body>Maintenance</body></html>",
                "json.records",
                5,
            )
        self.assertEqual(rc, 1)
        self.assertIn("HTML page", buf.getvalue())

    def test_accession_sort_handles_non_dashed_values(self):
        buf = io.StringIO()
        body = b'[{"id.accession": "OSD-10"}, {"id.accession": "OSD-2"}, {"id.accession": "CUSTOM"}]'
        with redirect_stdout(buf):
            rc = osdr_query.summarise(
                "https://visualization.osdr.nasa.gov/biodata/api/v2/query/datasets/",
                200,
                body,
                "json.records",
                5,
            )
        self.assertEqual(rc, 0)
        self.assertIn("OSD-2, OSD-10, CUSTOM", buf.getvalue())

    def test_enrich_datasets_handles_html_body_gracefully(self):
        buf = io.StringIO()
        with mock.patch.object(osdr_query, "fetch", return_value=(200, b"<html>503</html>")):
            with redirect_stdout(buf):
                rc = osdr_query.enrich_datasets(["OSD-352"])
        self.assertEqual(rc, 0)
        self.assertIn("HTML response", buf.getvalue())

    def test_flag_only_invocation_returns_nonzero(self):
        buf = io.StringIO()
        with redirect_stdout(buf):
            rc = osdr_query.main(["--limit", "5"])
        self.assertEqual(rc, 1)


if __name__ == "__main__":
    unittest.main()
