"""Shared full-quality opening export settings and a decoded-frame verification gate."""
import json
import os
from fractions import Fraction
import subprocess

RESOLUTION = os.environ.get("SHARDBOUND_CINEMATIC_RES", "1440")
if RESOLUTION not in ("1080", "1440"):
    raise ValueError("SHARDBOUND_CINEMATIC_RES must be 1080 or 1440")
W, H = {"1080": (1920, 1080), "1440": (2560, 1440)}[RESOLUTION]
FPS = 30
SAMPLES = 32
ORDER = [("archive", 9), ("break", 8), ("five", 16), ("gate", 10), ("title", 4)]
HERO_SECONDS = 6
SAMPLE_START = {"archive": 1, "break": 2, "five": 4, "gate": 5, "cael": 2, "mira": 2}

def sample_frames(name):
    start = SAMPLE_START[name] * FPS
    return range(start, start + FPS)
PROLOGUE_SECONDS = sum(s for _, s in ORDER)

def px(n):
    """Scale the existing 1280x720 layout into native full-resolution drawing units."""
    return round(n * W / 1280)

def points(coords):
    return [(px(x), px(y)) for x, y in coords]

def encode_args(frames, output, seconds, audio=None, narration=None):
    """Encode every rendered frame once at native 30fps; no interpolation/upscaling."""
    n = seconds * FPS
    cmd = ["ffmpeg", "-loglevel", "error", "-y", "-framerate", str(FPS),
           "-start_number", "0", "-i", f"{frames}/%05d.png"]
    if narration:
        # Stem is already timed/peak-limited. Keep the bed below the narrator
        # throughout so cue transitions do not pump or obscure speech.
        cmd += ["-i", str(narration)]
        if audio:
            cmd += ["-i", str(audio), "-filter_complex",
                    f"[1:a]aformat=sample_rates=48000:channel_layouts=stereo[voice];"
                    f"[2:a]aformat=sample_rates=48000:channel_layouts=stereo,volume=0.20,apad,"
                    f"afade=t=out:st={max(0, seconds - 3)}:d=3[bed];"
                    f"[voice][bed]amix=inputs=2:duration=first:normalize=0[mix]",
                    "-map", "0:v:0", "-map", "[mix]"]
        else:
            cmd += ["-map", "0:v:0", "-map", "1:a:0"]
        cmd += ["-c:a", "aac", "-ar", "48000", "-ac", "2", "-b:a", "192k"]
    elif audio:
        cmd += ["-i", audio, "-af", f"volume=0.5,apad,afade=t=out:st={max(0, seconds - 3)}:d=3",
                "-c:a", "aac", "-ar", "48000", "-ac", "2", "-b:a", "192k"]
    return cmd + ["-c:v", "libx264", "-preset", "medium", "-profile:v", "high",
                  "-level:v", "5.0" if H == 1440 else "4.0", "-pix_fmt", "yuv420p", "-crf", "18",
                  "-maxrate", "30M" if H == 1440 else "20M", "-bufsize", "60M" if H == 1440 else "40M", "-g", "60",
                  "-r", str(FPS), "-fps_mode", "cfr", "-frames:v", str(n),
                  "-t", str(seconds), "-movflags", "+faststart", str(output)]

def assert_probe(data, seconds):
    """Check actual frame count, every decoded frame's PTS, codec and size."""
    streams = data.get("streams", [])
    if len(streams) != 1:
        raise ValueError("Expected exactly one selected video stream")
    stream = streams[0]
    if (stream.get("codec_name"), stream.get("pix_fmt"), stream.get("width"), stream.get("height")) != ("h264", "yuv420p", W, H):
        raise ValueError(f"Expected {W}x{H} H.264/yuv420p: {stream}")
    if any(Fraction(stream.get(k, "0")) != FPS for k in ("r_frame_rate", "avg_frame_rate")):
        raise ValueError("Expected exact 30fps video rates")
    frames = data.get("frames", [])
    if len(frames) != seconds * FPS:
        raise ValueError(f"Expected {seconds * FPS} decoded frames; got {len(frames)}")
    # ffprobe formats times to six decimals. Accept <= 2us rounding.
    for i, frame in enumerate(frames):
        if abs(Fraction(frame["best_effort_timestamp_time"]) - Fraction(i, FPS)) > Fraction(2, 1000000):
            raise ValueError(f"Non-uniform video timestamp at frame {i}")
    if abs(Fraction(stream["duration"]) - seconds) > Fraction(2, 1000000):
        raise ValueError(f"Unexpected clip duration {stream['duration']}")

def verify_clip(path, seconds):
    raw = subprocess.check_output(["ffprobe", "-v", "error", "-select_streams", "v:0",
        "-show_entries", "stream=codec_name,profile,level,pix_fmt,width,height,r_frame_rate,avg_frame_rate,duration,bit_rate:frame=best_effort_timestamp_time:format=bit_rate,size",
        "-show_frames", "-show_streams", "-show_format", "-of", "json", str(path)], text=True)
    data = json.loads(raw)
    assert_probe(data, seconds)
    print(json.dumps({"file": str(path), "verified_frames": len(data["frames"]),
                      "video": data["streams"][0], "container": data.get("format")}), flush=True)

def assert_audio_probe(data, seconds):
    streams = data.get("streams", [])
    if len(streams) != 1:
        raise ValueError("Expected one audio stream for narrated export")
    stream = streams[0]
    if (stream.get("codec_name"), stream.get("sample_rate"), stream.get("channels")) != ("aac", "48000", 2):
        raise ValueError(f"Expected stereo AAC at 48kHz: {stream}")
    if abs(Fraction(stream["duration"]) - seconds) > Fraction(1, 20):
        raise ValueError(f"Unexpected audio duration: {stream['duration']}")

def verify_audio(path, seconds):
    raw = subprocess.check_output(["ffprobe", "-v", "error", "-select_streams", "a",
        "-show_entries", "stream=codec_name,sample_rate,channels,duration",
        "-show_streams", "-of", "json", str(path)], text=True)
    assert_audio_probe(json.loads(raw), seconds)
