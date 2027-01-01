import struct
import tempfile
import unittest
from pathlib import Path

from stage_opening_media import CLIPS, stage


def box(kind, body):
    return struct.pack(">I4s", len(body) + 8, kind) + body


# A synthetic box fixture, not a playable movie.
MP4 = box(b"ftyp", b"isom") + box(b"moov", b"metadata") + box(b"mdat", b"media")


class StageOpeningMediaTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.source = Path(self.tmp.name) / "exports"
        self.project = Path(self.tmp.name) / "unreal"
        self.source.mkdir()
        self.project.mkdir()
        (self.project / "Shardbound.uproject").touch()
        self.target = self.project / "Content" / "Movies"
        for name in CLIPS:
            (self.source / name).write_bytes(MP4)

    def test_check_without_writing(self):
        self.assertEqual(len(stage(self.source, self.project, check=True)), 3)
        self.assertFalse(self.target.exists())

    def test_stage_and_idempotent_restage(self):
        first = stage(self.source, self.project)
        self.assertEqual(first, stage(self.source, self.project))
        self.assertEqual(sorted(p.name for p in self.target.iterdir()), sorted(CLIPS))
        for name in CLIPS:
            self.assertEqual((self.target / name).read_bytes(), MP4)

    def test_missing_file_no_partial_stage(self):
        (self.source / CLIPS[-1]).unlink()
        with self.assertRaisesRegex(ValueError, "Missing"):
            stage(self.source, self.project)
        self.assertFalse(self.target.exists())

    def test_truncated_movie_no_partial_stage(self):
        (self.source / CLIPS[-1]).write_bytes(MP4[:-1])
        with self.assertRaisesRegex(ValueError, "invalid box"):
            stage(self.source, self.project)
        self.assertFalse(self.target.exists())

    def test_wrong_container(self):
        (self.source / CLIPS[-1]).write_bytes(box(b"free", b"not movie"))
        with self.assertRaisesRegex(ValueError, "missing MP4"):
            stage(self.source, self.project)
        self.assertFalse(self.target.exists())

    def test_refuses_conflicting_target(self):
        self.target.mkdir(parents=True)
        (self.target / CLIPS[-1]).write_bytes(b"existing")
        with self.assertRaisesRegex(ValueError, "Will not overwrite"):
            stage(self.source, self.project)
        self.assertEqual((self.target / CLIPS[-1]).read_bytes(), b"existing")
        self.assertEqual(len(list(self.target.iterdir())), 1)

    def test_ignores_extra_files(self):
        (self.source / "unrelated.mp4").write_bytes(MP4)
        stage(self.source, self.project)
        self.assertFalse((self.target / "unrelated.mp4").exists())


if __name__ == "__main__":
    unittest.main()
