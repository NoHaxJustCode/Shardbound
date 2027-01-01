"""Puts the rendered frames together: drawn sky, paper grain, captions from art-source/opening/narration.csv, name cards,
scratch music. Writes opening-animatic.mp4, hero-cael.mp4, hero-mira.mp4, opening-captions.srt and a storyboard sheet.
    python finish.py <frames_dir> <out_dir>"""
import sys, os, csv, subprocess, math, argparse
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from concurrent.futures import ProcessPoolExecutor

ROOT = os.path.abspath(os.path.dirname(os.path.abspath(__file__)) + "/../../..")
from quality import W, H, FPS, ORDER, HERO_SECONDS, px, points, encode_args, verify_clip, sample_frames, verify_audio
from narration import build_narration
FONT = ROOT + "/art-source/ui/fonts/"
SKY = {"archive": ("#17193f", "#c9789a"), "break": ("#1c1740", "#d0606c"), "five": ("#202a5c", "#8d7fb5"), "gate": ("#2b3566", "#f0a86e"), "title": ("#121430", "#2e3566")}
with open(ROOT + "/art-source/opening/narration.csv", encoding="utf-8", newline="") as stream:
    LINES = list(csv.DictReader(stream))
HERO = {"cael": ("CAEL", "Blade  ·  sword, close combat", "#e06a2b", "#2a1c26"), "mira": ("MIRA", "Lancer  ·  spear, long reach", "#1f9a98", "#112b36")}

def rgb(h): return np.array([int(h[i:i + 2], 16) for i in (1, 3, 5)], np.float32)
def font(name, size): return ImageFont.truetype(FONT + name, px(size))
rng = np.random.default_rng(5)
GRAIN = (rng.standard_normal((H // 2, W // 2)) * 3.5).astype(np.float32).repeat(2, 0).repeat(2, 1)[..., None]

def sky(shot):
    top, low = (rgb(c) for c in SKY[shot]); k = (np.linspace(0, 1, H)[:, None, None] ** 1.4).astype(np.float32)
    a = np.broadcast_to(top + (low - top) * np.floor(k * 9) / 9, (H, W, 3))          # flat printed bands, not a smooth fade
    return Image.fromarray(a.astype(np.uint8), "RGB").convert("RGBA")

def caption(im, text, alpha):
    d = Image.new("RGBA", im.size); g = ImageDraw.Draw(d); f = font("AlegreyaSans-Bold.ttf", 36); w = g.textlength(text, font=f)
    x, y = (W - w) / 2, H - px(92)
    g.rounded_rectangle((x - px(26), y - px(12), x + w + px(26), y + px(52)), px(14), (14, 12, 24, int(205 * alpha)))
    g.text((x, y), text, font=f, fill=(255, 248, 232, int(255 * alpha)))
    im.alpha_composite(d)

def grain(im, fade):
    a = np.asarray(im.convert("RGB"), np.float32) + GRAIN
    return Image.fromarray((a * fade).clip(0, 255).astype(np.uint8))

def prologue_frame(job):
    src, out, shot, f, n, i = job; t = f / FPS; im = sky(shot)
    if shot == "title":
        g = ImageDraw.Draw(im); f1 = font("Alegreya.ttf", 118); s = "SHARDBOUND"; w = g.textlength(s, font=f1)
        g.text(((W - w) / 2, px(270)), s, font=f1, fill=(255, 246, 226, 255))
        g.polygon(points([(640, 430), (654, 456), (640, 482), (626, 456)]), fill=(122, 234, 220, 255))
    else:
        im.alpha_composite(load_frame(f"{src}/{shot}_{f:04d}.png"))
    if shot == "break":                                   # the breaking: one soft flash, no strobing
        a = max(0, 1 - abs(t - 2.0) / .55)
        if a > 0: im.alpha_composite(Image.new("RGBA", im.size, (255, 250, 235, int(200 * a))))
    for l in LINES:
        s, e = float(l["start"]), float(l["end"])
        if l["shot"] == shot and s <= t < e: caption(im, l["text"], min(1, (t - s) / .25, (e - t) / .25))
    grain(im, min(1, ((f + 1) / FPS) / (5 / 12), ((n - f) / FPS) / (5 / 12))).save(f"{out}/{i:05d}.png")

def hero_frame(job):
    src, out, who, f, *index = job; t = f / FPS; name, kit, col, dark = HERO[who]
    im = Image.new("RGBA", (W, H), tuple(int(v) for v in rgb(dark)) + (255,)); g = ImageDraw.Draw(im)
    k = min(1, t / .5); k = k * k * (3 - 2 * k); c = tuple(int(v) for v in rgb(col))
    for x0, w, fill in ((520, 420, c), (990, 70, c), (1100, 24, (244, 236, 216)), (430, 30, (244, 236, 216))):   # slanted bands sweeping in
        x = x0 + (1 - k) * 900 + 12 * math.sin(t * 1.3 + x0)
        g.polygon(points([(x + 190, 0), (x + 190 + w, 0), (x + w - 60, 720), (x - 60, 720)]), fill=fill)
    im.alpha_composite(load_frame(f"{src}/{who}_{f:04d}.png"))
    a = min(1, max(0, (t - 3.0) / .4))
    if a > 0:
        d = Image.new("RGBA", im.size); g = ImageDraw.Draw(d); al = int(255 * a); x = 80 - (1 - a) * 60
        g.polygon(points([(x - 30, 432), (x + 470, 400), (x + 450, 590), (x - 50, 610)]), fill=(14, 12, 24, int(225 * a)))
        g.text((px(x), px(428)), name, font=font("Alegreya.ttf", 108), fill=(255, 248, 232, al))
        g.text((px(x + 4), px(548)), kit, font=font("AlegreyaSans-Regular.ttf", 30), fill=c + (al,))
        im.alpha_composite(d)
    grain(im, min(1, ((f + 1) / FPS) / (4 / 12))).save(f"{out}/{(index[0] if index else f):05d}.png")

def load_frame(path):
    with Image.open(path) as frame:
        if frame.size != (W, H):
            raise ValueError(f"{path}: {frame.size}, expected {(W, H)}; rerender source, do not upscale")
        return frame.convert("RGBA")

def validate_source(src):
    for name, seconds in ORDER[:-1] + [(hero, HERO_SECONDS) for hero in HERO]:
        for f in range(seconds * FPS):
            path = f"{src}/{name}_{f:04d}.png"
            with Image.open(path) as frame:
                if frame.size != (W, H):
                    raise ValueError(f"{path}: {frame.size}, expected {(W, H)}; rerender source")

def encode(frames, out, secs, audio=None, narration=None):
    subprocess.run(encode_args(frames, out, secs, audio, narration), check=True)
    verify_clip(out, secs)
    if narration:
        verify_audio(out, secs)

def stamp(t): ms = round(t * 1000); return f"{ms // 3600000:02d}:{ms // 60000 % 60:02d}:{ms // 1000 % 60:02d},{ms % 1000:03d}"

def finish_samples(src, out):
    """Native-rate 1s render per shot/hero, not a deployable video set."""
    src = os.path.join(src, "quality-check")
    out = os.path.join(out, "quality-check")
    for name, seconds in ORDER[:-1] + [(hero, HERO_SECONDS) for hero in HERO]:
        d = os.path.join(src, "_sample_" + name)
        os.makedirs(d, exist_ok=True)
        os.makedirs(out, exist_ok=True)
        for index, frame in enumerate(sample_frames(name)):
            if name in HERO:
                hero_frame((src, d, name, frame, index))
            else:
                prologue_frame((src, d, name, frame, seconds * FPS, index))
        encode(d, os.path.join(out, f"sample-{name}.mp4"), 1)

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("frames_dir")
    parser.add_argument("out_dir")
    parser.add_argument("--sample", action="store_true")
    parser.add_argument("--voice-dir", help="Per-cue dry 48kHz mono PCM16 WAV files")
    parser.add_argument("--require-narration", action="store_true")
    args = parser.parse_args()
    src, out = args.frames_dir, args.out_dir
    if args.sample and (args.voice_dir or args.require_narration):
        parser.error("Quality samples are silent, not narrated exports")
    if args.require_narration and not args.voice_dir:
        parser.error("--require-narration needs --voice-dir")
    if args.sample:
        finish_samples(src, out)
        sys.exit(0)
    dry_voice = None
    if args.voice_dir:
        # Fail before expensive frame work if any line is missing or does not fit.
        dry_voice = build_narration(ROOT + "/art-source/opening/narration.csv", args.voice_dir,
                                    os.path.join(out, "opening-narration-dry.wav"))
    else:
        print("Scratch export: no narration supplied; not a narrated release.", flush=True)
    validate_source(src); os.makedirs(out, exist_ok=True)
    pro = f"{src}/_pro"; os.makedirs(pro, exist_ok=True); jobs = []; offset = {}; i = 0
    for shot, secs in ORDER:
        offset[shot] = i / FPS
        for f in range(secs * FPS): jobs.append((src, pro, shot, f, secs * FPS, i)); i += 1
    with ProcessPoolExecutor(max_workers=min(4, os.cpu_count() or 1)) as ex:
        list(ex.map(prologue_frame, jobs))
        for who in HERO:
            d = f"{src}/_{who}"; os.makedirs(d, exist_ok=True)
            list(ex.map(hero_frame, [(src, d, who, f) for f in range(HERO_SECONDS * FPS)])); encode(d, f"{out}/hero-{who}.mp4", HERO_SECONDS)
    encode(pro, f"{out}/opening-animatic.mp4", i // FPS, ROOT + "/art-source/audio/music/wilds.ogg", dry_voice)
    with open(f"{out}/opening-captions.srt", "w", encoding="utf-8") as s:
        for k, l in enumerate(LINES, 1):
            s.write(f"{k}\n{stamp(offset[l['shot']] + float(l['start']))} --> {stamp(offset[l['shot']] + float(l['end']))}\n{l['text']}\n\n")
    picks = [int((offset[s] + x) * FPS) for s, x in (("archive", 5), ("break", 6), ("five", 4.6), ("five", 14.2), ("gate", 7.5), ("title", 2))]
    tiles = [Image.open(f"{pro}/{p:05d}.png").resize((640, 360)) for p in picks]
    tiles += [Image.open(f"{src}/_{w}/{5 * FPS:05d}.png").resize((640, 360)) for w in HERO]
    sheet = Image.new("RGB", (1280, 1440))
    for k, t in enumerate(tiles): sheet.paste(t, (k % 2 * 640, k // 2 * 360))
    sheet.save(f"{out}/opening-storyboard.png")
    print("length", i / FPS, "s")
