import hashlib
import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from verify_supply_chain import verify


class SupplyChainTests(unittest.TestCase):
    def test_accepts_matching_evidence_and_rejects_tampering(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            sbom = root / "image.spdx.json"
            digest = root / "image.sha256"
            image_id = root / "image-id.txt"
            sbom.write_text(json.dumps({"spdxVersion": "SPDX-2.3", "packages": []}), encoding="utf-8")
            digest.write_text(f"{hashlib.sha256(sbom.read_bytes()).hexdigest()}  {sbom.name}\n", encoding="utf-8")
            image_id.write_text("sha256:" + "a" * 64, encoding="utf-8")
            verify(str(sbom), str(digest), str(image_id))
            sbom.write_text(sbom.read_text(encoding="utf-8") + "\n", encoding="utf-8")
            with self.assertRaises(ValueError):
                verify(str(sbom), str(digest), str(image_id))


if __name__ == "__main__":
    unittest.main()
