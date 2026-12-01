import subprocess
import tempfile
import unittest
import zipfile
import io
import sys
from pathlib import Path
from xml.etree import ElementTree as ET

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
from normalize_jar import normalize_bytes

BRAND = ROOT / "scripts/brand-jar.py"
LOGO = ROOT / "branding/selenoor-logo-256.png"


def archive_with_time(timestamp):
    result = io.BytesIO()
    with zipfile.ZipFile(result, "w") as jar:
        entry = zipfile.ZipInfo("payload.txt", date_time=timestamp)
        jar.writestr(entry, b"stable content")
    return result.getvalue()


class BrandJarTests(unittest.TestCase):
    def test_brands_metadata_and_logo_preserving_key_and_version(self):
        with tempfile.TemporaryDirectory() as temp:
            source = Path(temp) / "input.jar"
            output = Path(temp) / "output.jar"
            with zipfile.ZipFile(source, "w") as jar:
                jar.writestr("META-INF/MANIFEST.MF", b"Manifest-Version: 1.0\r\nAtlassian-Plugin-Key: com.sapling.elevator\r\nBundle-Name: Elevator for JIRA\r\nBundle-Vendor: Sapling Valley\r\nBundle-Version: 4.0.0\r\n\r\n")
                jar.writestr("atlassian-plugin.xml", b'<atlassian-plugin key="com.sapling.elevator" name="Elevator for JIRA"><plugin-info><description>Elevator</description><version>4.0.0</version><vendor name="Sapling Valley" url="https://example.invalid"/><param name="plugin-logo">images/marketplace/01-logo.png</param><param name="vendor-icon">images/marketplace/vendor-logo-16x16.png</param><param name="vendor-logo">images/marketplace/vendor-logo-72x72.png</param></plugin-info></atlassian-plugin>')
                jar.writestr("keep.txt", b"unchanged")

            subprocess.run(["python3", str(BRAND), str(source), str(output), "--logo", str(LOGO)], check=True, capture_output=True)
            with zipfile.ZipFile(output) as jar:
                self.assertIsNone(jar.testzip())
                descriptor = ET.fromstring(jar.read("atlassian-plugin.xml"))
                info = descriptor.find("plugin-info")
                self.assertEqual("com.sapling.elevator", descriptor.get("key"))
                self.assertEqual("Selenoor Elevator for Jira", descriptor.get("name"))
                self.assertEqual("4.0.0", info.findtext("version"))
                self.assertEqual("Selenoor", info.find("vendor").get("name"))
                self.assertEqual("https://selenoor.ir/", info.find("vendor").get("url"))
                self.assertEqual(b"unchanged", jar.read("keep.txt"))
                self.assertEqual(LOGO.read_bytes(), jar.read("images/marketplace/selenoor-logo.png"))
                manifest = jar.read("META-INF/MANIFEST.MF").decode().replace("\r\n ", "")
                self.assertIn("Atlassian-Plugin-Key: com.sapling.elevator", manifest)
                self.assertIn("Bundle-Version: 4.0.0", manifest)
                self.assertIn("Bundle-Vendor: Selenoor", manifest)
            second = Path(temp) / "second.jar"
            subprocess.run(["python3", str(BRAND), str(output), str(second), "--logo", str(LOGO)], check=True, capture_output=True)
            self.assertEqual(output.read_bytes(), second.read_bytes())

    def test_refuses_same_input_and_output(self):
        with tempfile.TemporaryDirectory() as temp:
            source = Path(temp) / "input.jar"
            source.write_bytes(b"preserve")
            result = subprocess.run(["python3", str(BRAND), str(source), str(source)], capture_output=True)
            self.assertNotEqual(0, result.returncode)
            self.assertEqual(b"preserve", source.read_bytes())

    def test_normalizes_timestamps_in_nested_jars_deterministically(self):
        outputs = []
        for timestamp in ((2024, 1, 1, 0, 0, 0), (2025, 2, 2, 0, 0, 0)):
            nested = archive_with_time(timestamp)
            outer = io.BytesIO()
            with zipfile.ZipFile(outer, "w") as jar:
                entry = zipfile.ZipInfo("META-INF/lib/nested.jar", date_time=timestamp)
                jar.writestr(entry, nested)
            outputs.append(normalize_bytes(outer.getvalue()))
        self.assertEqual(outputs[0], outputs[1])


if __name__ == "__main__":
    unittest.main()
