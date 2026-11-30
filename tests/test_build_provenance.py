# SPDX-License-Identifier: GPL-3.0-or-later
from pathlib import Path
import json
import sys
import tempfile
import unittest
import zipfile

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
from bootstrap import ARCHIVE_SHA256
from build import assembler_provenance, package
from srot import sha256


class BuildProvenanceTests(unittest.TestCase):
    def test_external_entrypoint_is_not_attributed_to_the_windows_archive(self):
        with tempfile.TemporaryDirectory() as directory:
            executable = Path(directory) / "assembler-wrapper"
            executable.write_bytes(b"caller supplied fixture, not an ASEM distribution")
            provenance = assembler_provenance(executable, bootstrapped=False)
            self.assertIsNone(provenance["assembler_archive_sha256"])
            self.assertEqual(provenance["assembler_entrypoint"]["sha256"],
                             sha256(executable.read_bytes()))
            self.assertEqual(provenance["assembler_entrypoint"]["source"], "external")
            self.assertNotEqual(provenance["assembler"], "ASEM-51 1.3")

    def test_only_verified_bootstrap_keeps_the_original_distribution_digest(self):
        with tempfile.TemporaryDirectory() as directory:
            executable = Path(directory) / "ASEMW.EXE"
            executable.write_bytes(b"fixture; test caller marks completed bootstrap")
            provenance = assembler_provenance(executable, bootstrapped=True)
            self.assertEqual(provenance["assembler_archive_sha256"], ARCHIVE_SHA256)
            self.assertEqual(provenance["assembler_entrypoint"]["source"], "verified-bootstrap")

    def test_release_zip_preserves_actual_external_provenance(self):
        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory)
            executable = output / "entrypoint"
            executable.write_bytes(b"external test fixture")
            provenance = assembler_provenance(executable, bootstrapped=False)
            package(output, [], provenance)
            manifest = json.loads((output / "build-manifest.json").read_text())
            with zipfile.ZipFile(next(output.glob("Compasless-*.zip"))) as archive:
                packaged = json.loads(archive.read("build-manifest.json"))
            self.assertEqual(packaged, manifest)
            self.assertIsNone(packaged["assembler_archive_sha256"])
            self.assertEqual(packaged["assembler_entrypoint"], provenance["assembler_entrypoint"])
