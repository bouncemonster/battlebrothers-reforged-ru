#!/usr/bin/env python3
"""Regression checks for the project's published state contract."""

import json
from pathlib import Path
import shutil
import tempfile
import unittest

from verify_project_state import verify

ROOT = Path(__file__).resolve().parents[1]


class PublishedStateTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory()
        self.addCleanup(self.temporary.cleanup)
        self.fixture = Path(self.temporary.name)
        shutil.copytree(ROOT / "site", self.fixture / "site")
        shutil.copytree(ROOT / "docs/original", self.fixture / "docs/original")

    def change_json(self, relative, change):
        path = self.fixture / relative
        data = json.loads(path.read_text(encoding="utf-8"))
        change(data)
        path.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")

    def test_prepared_candidate_is_not_advertised_as_installed(self):
        catalog = json.loads((ROOT / "site/product_catalog.json").read_text(encoding="utf-8"))
        legends = catalog["products"]["legends"]
        self.assertEqual(
            legends["runtime"]["private_candidate_installed_in_game"],
            legends["private_candidate"]["installed"],
            "The current candidate must not inherit the installed state of an older candidate",
        )

    def test_coherent_current_project_passes(self):
        self.assertEqual(verify(self.fixture), [])

    def test_older_install_cannot_mark_newer_candidate_installed(self):
        self.change_json("site/product_catalog.json", lambda data: data["products"]["legends"]["runtime"].update(private_candidate_installed_in_game=not data["products"]["legends"]["private_candidate"]["installed"]))
        self.assertTrue(any("Legends current candidate installed flag" in error for error in verify(self.fixture)))

    def test_installed_claim_requires_matching_delivered_revision(self):
        self.change_json("site/product_catalog.json", lambda data: data["products"]["legends"]["private_candidate"].update(installed=True))
        self.change_json("site/product_catalog.json", lambda data: data["products"]["legends"]["runtime"].update(private_candidate_installed_in_game=True))
        self.change_json("site/status.json", lambda data: data["legends"]["private_candidate"].update(installed=True))
        self.change_json("site/product_catalog.json", lambda data: data["products"]["legends"]["private_candidate"].update(revision="undelivered-candidate"))
        self.change_json("site/status.json", lambda data: data["legends"]["private_candidate"].update(revision="undelivered-candidate"))
        self.assertTrue(any("Legends current installed identity" in error for error in verify(self.fixture)))

    def test_status_copy_cannot_advertise_different_candidate(self):
        self.change_json("site/status.json", lambda data: data["legends"]["private_candidate"].update(revision="999"))
        self.assertTrue(any("legends candidate copies" in error for error in verify(self.fixture)))

    def test_vanilla_summary_cannot_be_empty_or_a_nonobject(self):
        for value in ({}, [], ""):
            with self.subTest(value=value):
                self.change_json("site/status.json", lambda data: data.update(vanilla_plus=value))
                self.assertTrue(any("vanilla_plus summary" in error for error in verify(self.fixture)))

    def test_vanilla_summary_requires_each_current_field(self):
        path = self.fixture / "site/status.json"
        original = path.read_bytes()
        for key in ("page", "base_profile", "state", "enabled_addons", "public_release",
                    "private_profile", "last_confirmed_installed_profile"):
            with self.subTest(missing_key=key):
                path.write_bytes(original)
                self.change_json("site/status.json", lambda data: data["vanilla_plus"].pop(key))
                self.assertTrue(any("vanilla_plus summary" in error and key in error
                                    for error in verify(self.fixture)))

    def test_vanilla_summary_may_omit_historical_profiles(self):
        def omit_history(data):
            data["vanilla_plus"] = {key: value for key, value in data["vanilla_plus"].items()
                                    if not key.startswith("historical_private_profile_")}

        self.change_json("site/status.json", omit_history)
        self.assertEqual(verify(self.fixture), [])

    def test_vanilla_installation_flags_require_booleans_in_each_copy(self):
        catalog_path, status_path = self.fixture / "site/product_catalog.json", self.fixture / "site/status.json"
        original_catalog, original_status = catalog_path.read_bytes(), status_path.read_bytes()
        for location in ("catalog", "status", "both"):
            for value in (0, 1, "false", "true", None, [], {}):
                with self.subTest(location=location, value=value):
                    catalog_path.write_bytes(original_catalog)
                    status_path.write_bytes(original_status)
                    if location in ("catalog", "both"):
                        self.change_json("site/product_catalog.json", lambda data: data["products"]["vanilla_plus"]["private_profile"].update(installed=value))
                    if location in ("status", "both"):
                        self.change_json("site/status.json", lambda data: data["vanilla_plus"]["private_profile"].update(installed=value))
                    self.assertTrue(any("Vanilla+" in error and "must be a boolean" in error
                                        for error in verify(self.fixture)))

    def test_legends_current_installation_flags_require_booleans(self):
        catalog_path, status_path = self.fixture / "site/product_catalog.json", self.fixture / "site/status.json"
        original_catalog, original_status = catalog_path.read_bytes(), status_path.read_bytes()
        for location in ("catalog candidate", "runtime candidate", "status candidate"):
            for value in (0, 1, "false", "true", None, [], {}):
                with self.subTest(location=location, value=value):
                    catalog_path.write_bytes(original_catalog)
                    status_path.write_bytes(original_status)
                    if location == "catalog candidate":
                        self.change_json("site/product_catalog.json", lambda data: data["products"]["legends"]["private_candidate"].update(installed=value))
                    elif location == "runtime candidate":
                        self.change_json("site/product_catalog.json", lambda data: data["products"]["legends"]["runtime"].update(private_candidate_installed_in_game=value))
                    else:
                        self.change_json("site/status.json", lambda data: data["legends"]["private_candidate"].update(installed=value))
                    self.assertTrue(any("Legends" in error and "must be a boolean" in error
                                        for error in verify(self.fixture)))

    def test_boolean_vanilla_installed_claim_accepts_matching_revision(self):
        def install(profile):
            profile["private_profile"]["installed"] = True
            profile["last_confirmed_installed_profile"] = "VP5"

        self.change_json("site/product_catalog.json", lambda data: install(data["products"]["vanilla_plus"]))
        self.change_json("site/status.json", lambda data: install(data["vanilla_plus"]))
        self.assertEqual(verify(self.fixture), [])

    def test_original_publication_copy_must_preserve_source_bytes(self):
        path = self.fixture / "site/guides/original/README_RU.md"
        path.write_bytes(path.read_bytes() + b"\nStale independent edit.\n")
        self.assertIn("Original publication copy differs: README_RU.md", verify(self.fixture))

    def test_missing_internal_target_is_rejected(self):
        path = self.fixture / "site/index.html"
        path.write_text(path.read_text(encoding="utf-8") + '<a href="/missing-product/">Broken</a>', encoding="utf-8")
        self.assertTrue(any("/missing-product/" in error for error in verify(self.fixture)))

    def test_duplicate_sitemap_route_is_rejected(self):
        path = self.fixture / "site/sitemap.xml"
        text = path.read_text(encoding="utf-8")
        text = text.replace("</urlset>", "<url><loc>https://bb-reforged-ru.pages.dev/</loc></url></urlset>")
        path.write_text(text, encoding="utf-8")
        self.assertIn("Duplicate sitemap URL", verify(self.fixture))


if __name__ == "__main__":
    unittest.main()
