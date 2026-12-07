#!/usr/bin/env python3
"""Read-only checks for current products, publication copies and site links."""

import argparse
from html.parser import HTMLParser
import json
from pathlib import Path
from urllib.parse import unquote, urlsplit
import xml.etree.ElementTree as ET

from verify_reforged_catalog import verify as verify_reforged

ORIGIN = "https://bb-reforged-ru.pages.dev"
PRODUCT_ROUTES = {
    "original_dlc": "/mods/original/",
    "reforged": "/mods/reforged/",
    "legends": "/mods/legends/",
    "vanilla_plus": "/collections/vanilla-plus/",
}
ORIGINAL_COPIES = ("README_RU.md", "CREDITS_AND_SOURCE.md", "SHA256SUMS.txt")
VANILLA_PLUS_SUMMARY_KEYS = {
    "page", "base_profile", "state", "enabled_addons", "public_release",
    "private_profile", "last_confirmed_installed_profile",
}


class Links(HTMLParser):
    def __init__(self):
        super().__init__()
        self.urls = []

    def handle_starttag(self, tag, attrs):
        self.urls.extend(value for key, value in attrs if key in ("href", "src") and value)


def verify(root: Path) -> list[str]:
    root = root.resolve()
    site = root / "site"
    catalog = json.loads((site / "product_catalog.json").read_text(encoding="utf-8"))
    status = json.loads((site / "status.json").read_text(encoding="utf-8"))
    products = catalog["products"]
    errors = verify_reforged(root)

    def equal(label, actual, expected):
        if actual != expected:
            errors.append(f"{label}: {actual!r} != {expected!r}")

    for product, key in (("original_dlc", "original"), ("reforged", "reforged"), ("legends", "legends")):
        equal(f"{product} candidate copies", products[product]["private_candidate"], status[key]["private_candidate"])
    summary = status.get("vanilla_plus")
    if not isinstance(summary, dict):
        errors.append("vanilla_plus summary must be an object")
        summary = {}
    missing = VANILLA_PLUS_SUMMARY_KEYS - summary.keys()
    if missing:
        errors.append("vanilla_plus summary missing required keys: " + ", ".join(sorted(missing)))
    for key, value in summary.items():
        equal(f"vanilla_plus {key}", products["vanilla_plus"].get(key), value)
    for product, route in PRODUCT_ROUTES.items():
        equal(f"{product} public route", products[product]["page"], route)

    legends = products["legends"]
    candidate, runtime = legends["private_candidate"], legends["runtime"]
    for label, value in (("candidate installed", candidate["installed"]),
                         ("status candidate installed", status["legends"]["private_candidate"].get("installed")),
                         ("runtime candidate installed", runtime["private_candidate_installed_in_game"])):
        if type(value) is not bool:
            errors.append(f"Legends {label} must be a boolean")
    equal("Legends current candidate installed flag", runtime["private_candidate_installed_in_game"], candidate["installed"])
    equal("Legends installed candidate copies", runtime["installed_candidate"], status["legends"]["installed_candidate"])
    equal("Legends pending candidate copies", runtime["pending_candidate"], status["legends"]["pending_candidate"])
    equal("Legends installed delivery identity", runtime["installed_candidate"], runtime["delivery"]["installed_candidate"])
    if candidate["installed"] is True:
        equal("Legends current installed identity", str(candidate["revision"]), str(runtime["installed_candidate"]))
    else:
        equal("Legends pending identity", str(candidate["revision"]), str(runtime["pending_candidate"]))

    profile = products["vanilla_plus"]["private_profile"]
    summary_profile = summary.get("private_profile")
    for label, value in (("profile installed", profile.get("installed")),
                         ("summary profile installed", summary_profile.get("installed")
                          if isinstance(summary_profile, dict) else None)):
        if type(value) is not bool:
            errors.append(f"Vanilla+ {label} must be a boolean")
    if profile["installed"] is True:
        equal("Vanilla+ installed identity", profile["revision"], products["vanilla_plus"]["last_confirmed_installed_profile"])

    for name in ORIGINAL_COPIES:
        if (root / "docs/original" / name).read_bytes() != (site / "guides/original" / name).read_bytes():
            errors.append(f"Original publication copy differs: {name}")

    # This one release is added during Pages preparation, as documented in README.
    declared_asset = status["public_beta"]["path"]

    def check_url(url, source):
        parsed = urlsplit(url)
        if parsed.scheme or parsed.netloc:
            if f"{parsed.scheme}://{parsed.netloc}" != ORIGIN:
                return
        if not parsed.path:
            return
        path = unquote(parsed.path)
        if path == declared_asset:
            return
        target = (site / path.lstrip("/")) if path.startswith("/") else (source.parent / path)
        if path.endswith("/"):
            target /= "index.html"
        target = target.resolve()
        if not target.is_relative_to(site) or not target.is_file():
            errors.append(f"Missing or unsafe local site target: {source.relative_to(root)} -> {url}")

    for page in sorted(site.rglob("*.html")):
        parser = Links()
        parser.feed(page.read_text(encoding="utf-8"))
        for url in parser.urls:
            check_url(url, page)
    for route in PRODUCT_ROUTES.values():
        check_url(route, site / "index.html")
    check_url(status["latest_change"], site / "index.html")

    sitemap = site / "sitemap.xml"
    locations = [node.text for node in ET.parse(sitemap).findall(".//{http://www.sitemaps.org/schemas/sitemap/0.9}loc")]
    if len(locations) != len(set(locations)):
        errors.append("Duplicate sitemap URL")
    for url in locations:
        if not isinstance(url, str) or not url.startswith(ORIGIN + "/"):
            errors.append(f"Unexpected sitemap origin: {url!r}")
        else:
            check_url(url, sitemap)
    return errors


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path(__file__).resolve().parents[1])
    args = parser.parse_args()
    try:
        errors = verify(args.root)
    except (OSError, ValueError, KeyError, TypeError, AttributeError, ET.ParseError) as error:
        print(f"ERROR: unreadable or invalid project input: {error}")
        return 2
    if errors:
        print("FAIL: published project state is inconsistent")
        for error in errors:
            print(f"- {error}")
        return 1
    print("PASS: current products, installed identities, publication copies and local site links agree")
    print("Scope: source metadata only; HTTP publication, game acceptance and full translation remain separate.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
