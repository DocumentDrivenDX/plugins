#!/usr/bin/env python3
"""Build zipped Google Antigravity plugin bundles and marketplace.json.

Reads `.claude-plugin/marketplace.json` for catalog metadata and plugin order,
packages each plugin under `plugins/<name>/` that ships an Antigravity manifest
(`.antigravity-plugin/plugin.json` or `plugin.json`) into a deterministic `.zip`,
and writes an Antigravity-compatible `marketplace.json` (`source: {url, sha256}`)
plus `SHA256SUMS.txt`.

Usage:
    python3 scripts/build-antigravity-marketplace.py \
        [--out dist/antigravity] \
        [--base-url https://github.com/DocumentDrivenDX/plugins/releases/download/antigravity-latest] \
        [--require-all]
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import stat
import sys
import zipfile

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_BASE_URL = (
    "https://github.com/DocumentDrivenDX/plugins/releases/download/antigravity-latest"
)
ALLOWED_MANIFEST_FIELDS = {
    "$schema",
    "name",
    "displayName",
    "description",
    "version",
    "disabled",
    "logo",
    "suggestedPrompts",
    "skills",
    "author",
    "homepage",
    "repository",
    "license",
    "keywords",
    "extensions",
}
KEBAB_RE = re.compile(r"^[a-z0-9]+(-[a-z0-9]+)*$")
FIXED_ZIP_TIME = (1980, 1, 1, 0, 0, 0)
OMITTED_RELPATHS = {".claude-plugin/marketplace.json"}


def find_manifest(plugin_dir: Path) -> Path | None:
    for rel in (".antigravity-plugin/plugin.json", "plugin.json"):
        candidate = plugin_dir / rel
        if candidate.is_file():
            return candidate
    return None


def validate_manifest(plugin_dir: Path, manifest_path: Path) -> dict:
    data = json.loads(manifest_path.read_text(encoding="utf-8"))
    if not isinstance(data, dict):
        raise ValueError(f"{manifest_path}: manifest must be a JSON object")

    unknown = sorted(set(data) - ALLOWED_MANIFEST_FIELDS)
    if unknown:
        raise ValueError(
            f"{manifest_path}: unsupported Antigravity fields: {', '.join(unknown)}"
        )

    for key in ("name", "version", "description"):
        val = data.get(key)
        if not isinstance(val, str) or not val.strip():
            raise ValueError(f"{manifest_path}: missing required string field {key!r}")

    if not KEBAB_RE.match(data["name"]):
        raise ValueError(
            f"{manifest_path}: name {data['name']!r} must be lowercase kebab-case"
        )

    if data["name"] != plugin_dir.name:
        raise ValueError(
            f"{manifest_path}: name {data['name']!r} must match directory {plugin_dir.name!r}"
        )

    suggested = data.get("suggestedPrompts")
    if suggested is not None:
        if (
            not isinstance(suggested, list)
            or len(suggested) > 3
            or any(not isinstance(s, str) or not s.strip() for s in suggested)
        ):
            raise ValueError(
                f"{manifest_path}: suggestedPrompts must be at most 3 non-empty strings"
            )

    logo = data.get("logo")
    if logo is not None:
        if not isinstance(logo, str) or not logo.strip() or logo.startswith("/") or "://" in logo:
            raise ValueError(f"{manifest_path}: logo {logo!r} must be a relative path inside the plugin")
        if Path(logo).suffix.lower() not in {".svg", ".png", ".jpg", ".jpeg", ".webp"}:
            raise ValueError(f"{manifest_path}: unsupported logo format {logo!r}")
        logo_path = (plugin_dir / logo).resolve()
        if not logo_path.is_file() or plugin_dir.resolve() not in logo_path.parents:
            raise ValueError(f"{manifest_path}: logo file not found inside plugin: {logo!r}")

    claude_manifest_path = plugin_dir / ".claude-plugin/plugin.json"
    if claude_manifest_path.is_file():
        claude = json.loads(claude_manifest_path.read_text(encoding="utf-8"))
        for field in ("name", "version"):
            if claude.get(field) != data.get(field):
                raise ValueError(
                    f"{manifest_path}: {field} {data.get(field)!r} disagrees with "
                    f".claude-plugin/plugin.json {claude.get(field)!r}"
                )

    mcp_path = plugin_dir / "mcp_config.json"
    if mcp_path.is_file():
        mcp = json.loads(mcp_path.read_text(encoding="utf-8"))
        if not isinstance(mcp, dict) or not isinstance(mcp.get("mcpServers"), dict):
            raise ValueError(f"{mcp_path}: must contain an object 'mcpServers'")

    logo = data.get("logo")
    if logo is not None:
        if not isinstance(logo, str) or logo.startswith(("/", "http://", "https://")) or ".." in Path(logo).parts:
            raise ValueError(f"{manifest_path}: logo {logo!r} must be a relative path inside the plugin")
        if Path(logo).suffix.lower() not in {".svg", ".png", ".jpg", ".jpeg", ".webp"}:
            raise ValueError(f"{manifest_path}: unsupported logo extension for {logo!r}")
        if not (plugin_dir / logo).is_file():
            raise ValueError(f"{manifest_path}: logo file not found at {plugin_dir / logo}")

    return data


def build_zip(plugin_dir: Path, zip_path: Path) -> str:
    zip_path.parent.mkdir(parents=True, exist_ok=True)
    files = sorted(
        p
        for p in plugin_dir.rglob("*")
        if p.is_file() and ".git" not in p.relative_to(plugin_dir).parts
    )
    with zipfile.ZipFile(zip_path, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        for file_path in files:
            rel = file_path.relative_to(plugin_dir).as_posix()
            if rel in OMITTED_RELPATHS:
                continue
            info = zipfile.ZipInfo(rel, date_time=FIXED_ZIP_TIME)
            mode = stat.S_IMODE(os.stat(file_path).st_mode)
            perm = 0o755 if (mode & 0o111) else 0o644
            info.external_attr = (stat.S_IFREG | perm) << 16
            info.compress_type = zipfile.ZIP_DEFLATED
            zf.writestr(info, file_path.read_bytes())
    return hashlib.sha256(zip_path.read_bytes()).hexdigest()


def build_marketplace(
    repo_root: Path, out_dir: Path, base_url: str, require_all: bool
) -> tuple[dict, list[str]]:
    claude_mp_path = repo_root / ".claude-plugin/marketplace.json"
    claude_mp = json.loads(claude_mp_path.read_text(encoding="utf-8"))

    if not base_url.startswith("https://"):
        raise ValueError(f"base-url must use https:// (got {base_url!r})")
    base_url = base_url.rstrip("/")

    out_dir.mkdir(parents=True, exist_ok=True)
    plugins_out: list[dict] = []
    sums: list[str] = []
    skipped: list[str] = []

    for entry in claude_mp.get("plugins", []):
        name = entry["name"]
        source = entry["source"]
        plugin_dir = (repo_root / source).resolve()
        if not plugin_dir.is_dir():
            raise ValueError(f"listed plugin {name!r} not found at {plugin_dir}")

        manifest_path = find_manifest(plugin_dir)
        if manifest_path is None:
            if require_all:
                raise ValueError(
                    f"plugin {name!r} at {plugin_dir} has no .antigravity-plugin/plugin.json"
                )
            skipped.append(name)
            continue

        manifest = validate_manifest(plugin_dir, manifest_path)
        version = manifest["version"]
        zip_name = f"{name}-{version}.zip"
        zip_path = out_dir / zip_name
        sha256 = build_zip(plugin_dir, zip_path)
        sums.append(f"{sha256}  {zip_name}")

        item = {
            "name": name,
            "version": version,
            "description": manifest["description"],
            "source": {
                "url": f"{base_url}/{zip_name}",
                "sha256": sha256,
            },
        }
        if manifest.get("displayName"):
            item["displayName"] = manifest["displayName"]
        plugins_out.append(item)

    marketplace = {
        "name": claude_mp["name"],
        "description": "DocumentDrivenDX plugins for Google Antigravity",
        "owner": claude_mp.get("owner", {"name": "DocumentDrivenDX"}),
        "plugins": plugins_out,
    }
    mp_path = out_dir / "marketplace.json"
    mp_path.write_text(
        json.dumps(marketplace, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )
    sums_path = out_dir / "SHA256SUMS.txt"
    sums_path.write_text("\n".join(sums) + ("\n" if sums else ""), encoding="utf-8")
    return marketplace, skipped


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo", type=Path, default=ROOT)
    parser.add_argument("--out", type=Path, default=ROOT / "dist/antigravity")
    parser.add_argument("--base-url", default=DEFAULT_BASE_URL)
    parser.add_argument(
        "--require-all",
        action="store_true",
        help="Fail if any listed plugin lacks an Antigravity manifest",
    )
    args = parser.parse_args()

    try:
        marketplace, skipped = build_marketplace(
            args.repo, args.out, args.base_url, args.require_all
        )
    except (OSError, ValueError, KeyError, json.JSONDecodeError) as err:
        print(f"error: {err}", file=sys.stderr)
        return 1

    built = [f"{p['name']}@{p['version']}" for p in marketplace["plugins"]]
    print(f"built {len(built)} Antigravity plugin bundle(s): {', '.join(built) or 'none'}")
    if skipped:
        print(
            f"skipped {len(skipped)} plugin(s) without .antigravity-plugin/plugin.json: "
            f"{', '.join(skipped)}",
            file=sys.stderr,
        )
    return 0


if __name__ == "__main__":
    sys.exit(main())
