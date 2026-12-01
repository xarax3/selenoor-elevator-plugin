#!/usr/bin/env python3
"""Validate the three Jira release artifacts before upload."""

import hashlib
import sys
import zipfile
from pathlib import Path
from xml.etree import ElementTree as ET

ROOT = Path(__file__).resolve().parents[1]
ARTIFACTS = {
    "selenoor-elevator-jira9.jar": ("3.11.5", False),
    "selenoor-elevator-jira10.jar": ("4.0.0", False),
    "selenoor-elevator-jira11.jar": ("4.0.0", True),
}
LOGO = ROOT / "branding/selenoor-logo-256.png"


def manifest_headers(raw: bytes) -> dict[str, str]:
    text = raw.decode("utf-8").replace("\r\n ", "")
    result = {}
    for line in text.splitlines():
        if not line or ": " not in line:
            continue
        key, value = line.split(": ", 1)
        result[key] = value
    return result


def check(path: Path, version: str, jakarta: bool) -> None:
    with zipfile.ZipFile(path) as jar:
        if jar.testzip():
            raise ValueError(f"{path.name}: corrupt ZIP entry")
        manifest = manifest_headers(jar.read("META-INF/MANIFEST.MF"))
        descriptor = ET.fromstring(jar.read("atlassian-plugin.xml"))
        info = descriptor.find("plugin-info")
        vendor = info.find("vendor") if info is not None else None
        if manifest.get("Atlassian-Plugin-Key") != "com.sapling.elevator":
            raise ValueError(f"{path.name}: plugin key changed")
        if manifest.get("Bundle-Version") != version or info.findtext("version") != version:
            raise ValueError(f"{path.name}: expected plugin version {version}")
        if manifest.get("Bundle-Vendor") != "Selenoor" or vendor is None or vendor.get("name") != "Selenoor":
            raise ValueError(f"{path.name}: Selenoor vendor metadata missing")
        if descriptor.get("name") != "Selenoor Elevator for Jira":
            raise ValueError(f"{path.name}: product name is not branded")
        if jar.read("images/marketplace/selenoor-logo.png") != LOGO.read_bytes():
            raise ValueError(f"{path.name}: canonical logo missing")
        imports = manifest.get("Import-Package", "")
        if jakarta and ("jakarta.servlet" not in imports or "javax.servlet" in imports):
            raise ValueError(f"{path.name}: Jakarta servlet imports are not correct")
        if not jakarta and ("javax.servlet" not in imports or "jakarta.servlet" in imports):
            raise ValueError(f"{path.name}: javax servlet imports are not correct")
        print(f"PASS {path.name} version={version} jakarta={str(jakarta).lower()} sha256={hashlib.sha256(path.read_bytes()).hexdigest()}")


def main() -> int:
    artifacts = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "release-assets"
    try:
        for filename, (version, jakarta) in ARTIFACTS.items():
            path = artifacts / filename
            if not path.is_file():
                raise FileNotFoundError(f"missing release artifact: {path}")
            check(path, version, jakarta)
    except Exception as error:
        print(f"FAIL {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
