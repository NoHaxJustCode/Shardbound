import unittest
from copy import deepcopy
from fractions import Fraction
from quality import W, H, FPS, ORDER, PROLOGUE_SECONDS, HERO_SECONDS, encode_args, assert_probe, px, sample_frames

class QualityTests(unittest.TestCase):
    def setUp(self):
        self.data = {"streams": [{"codec_name":"h264","pix_fmt":"yuv420p","width":W,"height":H,
                                  "r_frame_rate":"30/1","avg_frame_rate":"30/1","duration":"1.000000"}],
                     "frames":[{"best_effort_timestamp_time":f"{i / FPS:.6f}"} for i in range(FPS)]}

    def test_duration_unchanged(self):
        self.assertEqual(PROLOGUE_SECONDS, 47)
        self.assertEqual(PROLOGUE_SECONDS * FPS, 1410)
        self.assertEqual(HERO_SECONDS * FPS, 180)
        self.assertEqual(sum(s for _, s in ORDER[:-1]) * FPS, 1290)
        self.assertEqual(px(1280), W)
        self.assertEqual(px(720), H)
        self.assertEqual(list(sample_frames("mira")), list(range(60, 90)))

    def test_cfr_encode_command(self):
        cmd = encode_args("frames", "clip.mp4", 47, "bed.ogg")
        for k, v in [("-framerate","30"),("-r","30"),("-frames:v","1410"),("-fps_mode","cfr"),("-crf","18"),
                     ("-profile:v","high"),("-pix_fmt","yuv420p"),("-ar","48000"),("-ac","2")]:
            self.assertEqual(cmd[cmd.index(k)+1], v)
        self.assertNotIn("-vf", cmd) # no upscaling or interpolation
        self.assertNotIn("-i", encode_args("frames", "sample.mp4", 1)[10:]) # no sample audio input

    def test_valid_probe(self):
        assert_probe(self.data, 1)

    def test_bad_size_rate_codec_duration(self):
        for k, v in [("width",1280),("height",720),("avg_frame_rate","12/1"),("r_frame_rate","12/1"),
                     ("pix_fmt","yuv444p"),("codec_name","hevc"),("duration","0.9")]:
            broken = deepcopy(self.data)
            broken["streams"][0][k] = v
            with self.subTest(k=k), self.assertRaises(ValueError): assert_probe(broken, 1)

    def test_missing_frame(self):
        self.data["frames"].pop()
        with self.assertRaises(ValueError): assert_probe(self.data, 1)

    def test_duplicate_timestamp(self):
        self.data["frames"][1]["best_effort_timestamp_time"] = "0.000000"
        with self.assertRaises(ValueError): assert_probe(self.data, 1)
