#!/usr/bin/env python3
"""Adds the plugins' new releases to index.json.

For each plugin of sources.json, its GitHub Releases (not drafts nor
prereleases) not yet listed: the zip downloaded and checked (the release's
SHA256SUMS.txt, one folder named by the id, its kode-plugin.json of that id,
the tag's version and an SDK), then listed with its SHA-256 and size. A
release once listed is never changed: Kode trusts the SHA-256 it was given.
The plugin's name, description and icon follow its newest release.

Needs `gh` (GH_TOKEN in CI). Usage: tools/sync.py [--check]
(--check: exit 1 if index.json would change, writing nothing).
"""

import hashlib
import io
import json
import re
import subprocess
import sys
import urllib.request
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
ID = re.compile(r"^[a-z0-9][a-z0-9-]*$")
SDK = re.compile(r"^\d+\.\d+$")


def gh_json(*args):
    return json.loads(subprocess.run(["gh", *args], check=True, capture_output=True, text=True).stdout)


def download(url):
    with urllib.request.urlopen(url, timeout=120) as answer:
        return answer.read()


def version_key(version):
    return tuple(int(part) if part.isdigit() else 0 for part in re.split(r"[.-]", version))


def checked_release(plugin_id, repository, release):
    """The index's entry for `release`, or None (and why) when it is not a plugin's."""
    version = release["tagName"].removeprefix("v")
    assets = {asset["name"]: asset for asset in release["assets"]}
    name = f"kode-plugin-{plugin_id}-{version}-macos-arm64.zip"
    if name not in assets or "SHA256SUMS.txt" not in assets:
        return None, f"no {name} with SHA256SUMS.txt"
    data = download(assets[name]["url"])
    sha256 = hashlib.sha256(data).hexdigest()
    sums = download(assets["SHA256SUMS.txt"]["url"]).decode()
    if f"{sha256}  {name}" not in sums.splitlines():
        return None, "its SHA-256 is not the one SHA256SUMS.txt gives"
    with zipfile.ZipFile(io.BytesIO(data)) as archive:
        names = [n for n in archive.namelist() if not n.startswith("__MACOSX/")]
        if any(n.startswith("/") or ".." in n.split("/") or n.split("/")[0] != plugin_id for n in names):
            return None, f"it must hold one folder, {plugin_id}"
        manifest = json.loads(archive.read(f"{plugin_id}/kode-plugin.json"))
    if manifest.get("id") != plugin_id or manifest.get("version") != version:
        return None, f"its manifest says {manifest.get('id')} {manifest.get('version')}"
    if not SDK.match(str(manifest.get("sdk", ""))):
        return None, "its manifest has no SDK"
    entry = {
        "version": version,
        "sdk": manifest["sdk"],
        "url": f"https://github.com/{repository}/releases/download/{release['tagName']}/{name}",
        "sha256": sha256,
        "size": len(data),
    }
    return (entry, manifest), None


def main():
    check = "--check" in sys.argv[1:]
    sources = json.loads((ROOT / "sources.json").read_text())["plugins"]
    index_path = ROOT / "index.json"
    index = json.loads(index_path.read_text()) if index_path.exists() else {"plugins": []}
    by_id = {plugin["id"]: plugin for plugin in index["plugins"]}
    failed = False
    for source in sources:
        plugin_id, repository = source["id"], source["repository"]
        if not ID.match(plugin_id):
            sys.exit(f"{plugin_id}: not a plugin id")
        plugin = by_id.setdefault(plugin_id, {"id": plugin_id, "releases": []})
        plugin["repository"] = f"https://github.com/{repository}"
        listed = {release["version"] for release in plugin["releases"]}
        releases = gh_json("release", "list", "-R", repository, "--exclude-drafts",
                           "--exclude-pre-releases", "--json", "tagName", "--limit", "100")
        newest = None
        tags = sorted((r["tagName"] for r in releases), key=lambda t: version_key(t.removeprefix("v")))
        for tag in tags:
            # Listed ones are not read again, but the newest: the plugin's name and description.
            if tag.removeprefix("v") in listed and tag != tags[-1]:
                continue
            release = gh_json("release", "view", tag, "-R", repository, "--json", "tagName,assets")
            checked, why = checked_release(plugin_id, repository, release)
            if checked is None:
                print(f"{repository} {tag}: skipped, {why}", file=sys.stderr)
                failed = True
                continue
            entry, manifest = checked
            newest = manifest
            if entry["version"] not in listed:
                plugin["releases"].append(entry)
                listed.add(entry["version"])
                print(f"{repository} {tag}: listed")
        if newest is not None:
            plugin["name"] = newest["name"]
            plugin["description"] = newest.get("description", "")
            plugin["icon"] = newest.get("icon", "")
        plugin["releases"].sort(key=lambda r: version_key(r["version"]))
    index["plugins"] = sorted((p for p in by_id.values() if p["releases"]), key=lambda p: p["id"])
    keys = ("id", "name", "description", "repository", "icon", "releases")
    index["plugins"] = [{key: plugin.get(key, "") for key in keys} for plugin in index["plugins"]]
    text = json.dumps(index, indent=2, ensure_ascii=False) + "\n"
    changed = not index_path.exists() or index_path.read_text() != text
    if check:
        sys.exit(1 if changed else 0)
    if changed:
        index_path.write_text(text)
    sys.exit(1 if failed else 0)


if __name__ == "__main__":
    main()
