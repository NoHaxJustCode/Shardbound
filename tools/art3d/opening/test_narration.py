import tempfile
import unittest
import wave
from pathlib import Path
from array import array
from narration import build_narration, load_cues, read_take, pcm, RATE
from quality import encode_args, assert_audio_probe, PROLOGUE_SECONDS

CSV = Path(__file__).resolve().parents[3] / "art-source/opening/narration.csv"

class NarrationTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        self.cues = load_cues(CSV)
        self.output = self.root / "stem.wav"
        for cue, _, _ in self.cues:
            self.make(cue)

    def tearDown(self):
        self.temp.cleanup()

    def make(self, cue, frames=2400, value=3000, rate=RATE):
        # A deterministic nonmusical test signal; not an audio asset.
        with wave.open(str(self.root / f"{cue}.wav"), "wb") as w:
            w.setparams((1, 2, rate, 0, "NONE", "not compressed"))
            w.writeframes(array("h", [value] * frames).tobytes())

    def test_timeline(self):
        self.assertEqual(len(self.cues), 9)
        self.assertEqual(self.cues[0][1], RATE)
        self.assertEqual(self.cues[-1][1], 38 * RATE)
        build_narration(CSV, self.root, self.output)
        with wave.open(str(self.output), "rb") as w:
            self.assertEqual(w.getnframes(), PROLOGUE_SECONDS * RATE)
            data = pcm(w.readframes(w.getnframes()))
        for _, start, end in self.cues:
            self.assertEqual(data[start - 1], 0)
            self.assertEqual(data[start], 0)
            self.assertEqual(data[start + 600], 6000)
            self.assertEqual(data[end - 1], 0)
        self.assertEqual(data[-1], 0)

    def test_missing_take(self):
        (self.root / "PRO-003.wav").unlink()
        with self.assertRaisesRegex(ValueError, "missing or unreadable"):
            build_narration(CSV, self.root, self.output)
        self.assertFalse(self.output.exists())

    def test_overlong(self):
        self.make("PRO-003", frames=3 * RATE)
        with self.assertRaisesRegex(ValueError, "exceeds cue"):
            build_narration(CSV, self.root, self.output)

    def test_incompatible_rate(self):
        self.make("PRO-003", rate=44100)
        with self.assertRaisesRegex(ValueError, "48 kHz"):
            build_narration(CSV, self.root, self.output)

    def test_silent_or_clipped(self):
        for value in (0, 32767):
            self.make("PRO-003", value=value)
            with self.subTest(value=value), self.assertRaisesRegex(ValueError, "silent/too quiet or clipped"):
                build_narration(CSV, self.root, self.output)

    def test_invalid_cue(self):
        broken = self.root / "bad.csv"
        for edit in (("PRO-002,break","PRO-001,break"), ("PRO-001,archive,1.0,7.6","PRO-001,archive,1.0,10.0"),
                     ("PRO-004,five,3.4","PRO-004,five,2.0")):
            broken.write_text(CSV.read_text(encoding="utf-8").replace(*edit), encoding="utf-8")
            with self.subTest(edit=edit), self.assertRaises(ValueError):
                load_cues(broken)

    def test_mixer_mapping(self):
        cmd = encode_args("frames", "out.mp4", 47, "bed.ogg", "voice.wav")
        self.assertIn("[mix]", cmd)
        self.assertIn("-filter_complex", cmd)
        self.assertIn("volume=0.20", cmd[cmd.index("-filter_complex")+1])
        self.assertIn("normalize=0", cmd[cmd.index("-filter_complex")+1])
        voice_only = encode_args("frames", "out.mp4", 47, narration="voice.wav")
        self.assertIn("1:a:0", voice_only)
        self.assertNotIn("-filter_complex", voice_only)

    def test_audio_probe(self):
        stream = {"codec_name": "aac", "sample_rate": "48000", "channels": 2, "duration": "47.000"}
        assert_audio_probe({"streams": [stream]}, 47)
        with self.assertRaises(ValueError):
            assert_audio_probe({"streams": []}, 47)
        for k, v in (("duration", "46.8"), ("channels", 1), ("codec_name", "mp3")):
            with self.subTest(k=k), self.assertRaises(ValueError):
                assert_audio_probe({"streams": [{**stream, k:v}]}, 47)
