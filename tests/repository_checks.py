"""Check release metadata and parse packaged source without a Home Assistant instance."""

import argparse
import json
from pathlib import Path
import re
from struct import unpack
from subprocess import run
from urllib.parse import urlsplit

ROOT = Path(__file__).resolve().parents[1]
COMPONENT = ROOT / "custom_components" / "tc002_control_center"


def json_object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f"Repeated JSON key: {key}")
        result[key] = value
    return result


def read_json(path):
    try:
        return json.loads(path.read_text(encoding="utf-8"), object_pairs_hook=json_object)
    except ValueError as error:
        raise ValueError(f"{path.relative_to(ROOT)}: {error}") from error


def check_release_metadata(manifest):
    documentation = urlsplit(manifest["documentation"])
    issues = urlsplit(manifest["issue_tracker"])
    repo = documentation.path.strip("/").split("/")[:2]
    tracker = issues.path.strip("/").split("/")
    if (
        documentation.scheme != "https" or documentation.netloc != "github.com"
        or issues.scheme != "https" or issues.netloc != "github.com"
        or len(repo) != 2 or not all(repo) or tracker != [*repo, "issues"]
    ):
        raise ValueError("Set documentation and issue_tracker to the actual GitHub repository before publishing.")
    if not manifest["codeowners"] or not all(
        re.fullmatch(r"@[A-Za-z0-9](?:[A-Za-z0-9-]{0,37}[A-Za-z0-9])?", owner)
        for owner in manifest["codeowners"]
    ):
        raise ValueError("Add at least one real GitHub maintainer handle to manifest.json.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--release", action="store_true", help="Require completed GitHub metadata.")
    args = parser.parse_args()
    manifest = read_json(COMPONENT / "manifest.json")
    marketplace = read_json(ROOT / "hacs.json")
    if manifest["domain"] != COMPONENT.name or manifest["name"] != marketplace["name"]:
        raise ValueError("Home Assistant and Marketplace integration identities differ.")
    if not all(re.fullmatch(r"[0-9]+\.[0-9]+\.[0-9]+", version) for version in (
        manifest["version"], marketplace["homeassistant"],
    )):
        raise ValueError("Use dotted version numbers in manifest.json and hacs.json.")
    if not manifest["config_flow"] or not manifest["single_config_entry"]:
        raise ValueError("This version must expose its single-clock setup flow.")
    if args.release:
        check_release_metadata(manifest)

    for path in sorted((COMPONENT / "translations").glob("*.json")):
        read_json(path)
    for path in sorted(COMPONENT.glob("*.py")):
        compile(path.read_text(encoding="utf-8"), str(path), "exec")
    for path in sorted((COMPONENT / "frontend").glob("*.js")):
        code = path.read_text(encoding="utf-8")
        imports = re.findall(r"""(?:\bfrom\s+|\bimport\s+)["'](\./[^"']+)["']""", code)
        for target in imports:
            if not (path.parent / target).is_file():
                raise ValueError(f"{path.name}: missing module {target}")
        if run(["node", "--check", "--input-type=module", "-"], input=code.encode("utf-8")).returncode:
            raise ValueError(f"JavaScript syntax error in {path.name}")

    for name, size in (("icon.png", 256), ("icon@2x.png", 512)):
        icon = (COMPONENT / "brand" / name).read_bytes()
        if icon[:16] != b"\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR" or unpack(">II", icon[16:24]) != (size, size):
            raise ValueError(f"Brand asset {name} must be a {size} × {size} PNG.")
    print(f"PASS repository structure, metadata, brand images and syntax ({manifest['version']})")


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError) as error:
        raise SystemExit(str(error)) from error
