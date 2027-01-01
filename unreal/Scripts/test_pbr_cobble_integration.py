"""Opt-in native-size generator/importer preflight integration.

Run explicitly with NumPy installed. No Unreal or Blender runtime is exercised:
only bpy.app.version_string is stubbed; all maps, PNG encoding and manifest
writing use the original generator. Temporary output is cleaned automatically.
"""
from contextlib import redirect_stdout
from importlib.util import module_from_spec, spec_from_file_location
import io
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
from types import SimpleNamespace
import unittest
from unittest.mock import patch

from pbr_pom_contract import SUFFIXES, validate_sources


class NativeCobbleIntegrationTest(unittest.TestCase):
    def test_real_generator_files_pass_preflight_and_tampering_fails(self):
        root = Path(__file__).resolve().parents[2]
        spec = spec_from_file_location("make_cobble_for_integration",
                                       root / "tools/art3d/pbr/make_cobble.py")
        generator = module_from_spec(spec)
        spec.loader.exec_module(generator)
        bpy_stub = SimpleNamespace(app=SimpleNamespace(version_string="test stub (not Blender)"))
        with TemporaryDirectory(prefix="shardbound-cobble-integration-") as tmp:
            with patch.dict(sys.modules, {"bpy": bpy_stub}), redirect_stdout(io.StringIO()):
                generator.main(["--out", tmp, "--size", "2048"])
            files = validate_sources(tmp, "Cobble")
            self.assertEqual(set(files), set(SUFFIXES))
            # Change one compressed pixel-stream byte without changing header
            # or framing; the unchanged manifest must prevent UE asset writes.
            with files["H"].open("r+b") as stream:
                stream.seek(45)
                byte = stream.read(1)
                stream.seek(45)
                stream.write(bytes([byte[0] ^ 1]))
            with self.assertRaisesRegex(ValueError, "SHA-256 mismatch.*Cobble_H"):
                validate_sources(tmp, "Cobble")


if __name__ == "__main__":
    unittest.main()
