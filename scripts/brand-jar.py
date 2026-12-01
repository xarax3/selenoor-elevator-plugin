#!/usr/bin/env python3
"""Apply Selenoor's public identity to a licensed Elevator Jira artifact."""

import argparse
import os
import tempfile
import zipfile
from pathlib import Path
from xml.etree import ElementTree as ET

from normalize_jar import normalize_file

VENDOR = "Selenoor"
PRODUCT = "Selenoor Elevator for Jira"
URL = "https://selenoor.ir/"
LOGO = "images/marketplace/selenoor-logo.png"
LOGO_ASSETS = {LOGO, "images/pluginLogo.png"}


def update_manifest(data: bytes) -> bytes:
    text = data.decode("utf-8").replace("\r\n", "\n").replace("\n ", "")
    headers, separator, sections = text.partition("\n\n")
    values = {}
    order = []
    for line in headers.splitlines():
        if ": " not in line:
            raise ValueError(f"invalid manifest header: {line!r}")
        key, value = line.split(": ", 1)
        if key not in values:
            order.append(key)
        values[key] = value
    if values.get("Atlassian-Plugin-Key") != "com.sapling.elevator":
        raise ValueError("unexpected Atlassian plugin key")
    values.update({
        "Bundle-Name": PRODUCT,
        "Bundle-Description": PRODUCT,
        "Bundle-DocURL": URL,
        "Bundle-Vendor": VENDOR,
    })
    for key in values:
        if key not in order:
            order.append(key)
    rendered = []
    for key in order:
        raw = f"{key}: {values[key]}".encode("utf-8")
        first = True
        while raw:
            width = 72 if first else 71
            part, raw = raw[:width], raw[width:]
            rendered.append((b"" if first else b" ") + part)
            first = False
    result = b"\r\n".join(rendered)
    if separator:
        return result + b"\r\n\r\n" + sections.replace("\n", "\r\n").encode("utf-8")
    return result + b"\r\n"


def update_descriptor(data: bytes) -> bytes:
    root = ET.fromstring(data)
    info = root.find("plugin-info")
    if info is None:
        raise ValueError("atlassian-plugin.xml has no plugin-info")
    if root.get("key") != "com.sapling.elevator":
        raise ValueError("unexpected Atlassian plugin key")
    root.set("name", PRODUCT)
    description = info.find("description")
    if description is not None:
        description.text = "Selenoor's on-call rosters, issue escalation, and work distribution for Jira."
    vendor = info.find("vendor")
    if vendor is not None:
        vendor.set("name", VENDOR)
        vendor.set("url", URL)
    for param in info.findall("param"):
        name = param.get("name")
        if name in {"plugin-logo", "vendor-logo", "vendor-icon"}:
            param.text = LOGO
    return ET.tostring(root, encoding="utf-8", xml_declaration=True)


def brand_jar(source: Path, destination: Path, logo_path: Path) -> None:
    if not source.is_file():
        raise FileNotFoundError(f"input JAR not found: {source}")
    if destination.exists() and source.samefile(destination):
        raise ValueError("input and output refer to the same file")
    logo = logo_path.read_bytes()
    if not logo.startswith(b"\x89PNG\r\n\x1a\n"):
        raise ValueError("Selenoor logo must be a PNG")

    fd, temporary = tempfile.mkstemp(prefix=destination.name + ".", suffix=".tmp", dir=destination.parent)
    os.close(fd)
    try:
        with zipfile.ZipFile(source) as zin, zipfile.ZipFile(temporary, "w") as zout:
            names = set()
            for entry in zin.infolist():
                names.add(entry.filename)
                if entry.filename in LOGO_ASSETS:
                    payload = logo
                elif entry.filename == "META-INF/MANIFEST.MF":
                    payload = update_manifest(zin.read(entry.filename))
                elif entry.filename == "atlassian-plugin.xml":
                    payload = update_descriptor(zin.read(entry.filename))
                else:
                    payload = zin.read(entry.filename)
                zout.writestr(entry, payload)
            if "META-INF/MANIFEST.MF" not in names or "atlassian-plugin.xml" not in names:
                raise ValueError("input JAR is missing its Atlassian metadata")
            if LOGO not in names:
                zout.writestr(LOGO, logo, compress_type=zipfile.ZIP_DEFLATED)
            if "images/pluginLogo.png" not in names:
                zout.writestr("images/pluginLogo.png", logo, compress_type=zipfile.ZIP_DEFLATED)
        with zipfile.ZipFile(temporary) as check:
            bad = check.testzip()
            if bad:
                raise ValueError(f"corrupt ZIP entry after branding: {bad}")
        normalize_file(Path(temporary))
        os.replace(temporary, destination)
    except Exception:
        if os.path.exists(temporary):
            os.unlink(temporary)
        raise


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--logo", type=Path, default=Path(__file__).resolve().parents[1] / "branding/selenoor-logo-256.png")
    args = parser.parse_args()
    brand_jar(args.input, args.output, args.logo)
    print(f"Branded {args.input} -> {args.output}; plugin key and version preserved")


if __name__ == "__main__":
    main()
