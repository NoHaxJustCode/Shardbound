"""Puts the rendered frames together: drawn sky, paper grain, captions from art-source/opening/narration.csv, name cards,
scratch music. Writes opening-animatic.mp4, hero-cael.mp4, hero-mira.mp4, opening-captions.srt and a storyboard sheet.
    python finish.py <frames_dir> <out_dir>"""
import sys, os, csv, subprocess, math
import numpy as np, cv2
from PIL import Image, ImageDraw, ImageFont, ImageFilter
from concurrent.futures import ProcessPoolExecutor
import grade
cv2.setNumThreads(1)

ROOT = os.path.abspath(os.path.dirname(os.path.abspath(__file__)) + "/../../..")
W, H, FPS = 1920, 1080, 30
Z = W / 1280          # 2D sizes below are written for 1280x720
FONT = ROOT + "/art-source/ui/fonts/"
ORDER = [("archive", 9), ("break", 8), ("five", 16), ("gate", 10), ("title", 4)]
LINES = list(csv.DictReader(open(ROOT + "/art-source/opening/narration.csv")))
HERO = {"cael": ("CAEL", "Blade  ·  sword, close combat", "#ff9a4d", "#2a1c26"), "mira": ("MIRA", "Lancer  ·  spear, long reach", "#5fe0d0", "#112b36")}

def rgb(h): return np.array([int(h[i:i + 2], 16) for i in (1, 3, 5)], np.float32)
def font(name, size): return ImageFont.truetype(FONT + name, size)
rng = np.random.default_rng(5)
DITHER = rng.uniform(-.7, .7, (H, W, 1)).astype(np.float32)     # just enough to stop the sky banding
P = lambda *v: tuple(int(round(x * Z)) for x in v)

def caption(im, text, alpha):
    d = Image.new("RGBA", im.size); g = ImageDraw.Draw(d); f = font("AlegreyaSans-Bold.ttf", int(34 * Z)); w = g.textlength(text, font=f)
    x, y = (W - w) / 2, H - 86 * Z
    g.rounded_rectangle((x - 24 * Z, y - 10 * Z, x + w + 24 * Z, y + 48 * Z), 14 * Z, (14, 12, 24, int(205 * alpha)))
    g.text((x, y), text, font=f, fill=(255, 248, 232, int(255 * alpha)))
    im.alpha_composite(d)

def finish(im, fade):
    a = np.asarray(im.convert("RGB"), np.float32) + DITHER
    return Image.fromarray((a * fade).clip(0, 255).astype(np.uint8))

def prologue_frame(job):
    src, out, shot, f, n, i = job; t = f / FPS
    if shot == "title":
        im = Image.fromarray((grade.sky("title") * 255).astype(np.uint8)).convert("RGBA")
        g = ImageDraw.Draw(im); f1 = font("Alegreya.ttf", int(128 * Z)); s = "SHARDBOUND"; w = g.textlength(s, font=f1)
        sh = Image.new("RGBA", im.size); ImageDraw.Draw(sh).text(((W - w) / 2, 262 * Z), s, font=f1, fill=(12, 26, 56, 200)); im.alpha_composite(sh.filter(ImageFilter.GaussianBlur(9)))
        g = ImageDraw.Draw(im); g.text(((W - w) / 2, 258 * Z), s, font=f1, fill=(255, 250, 232, 255))
        g.polygon([P(640, 428), P(656, 456), P(640, 486), P(624, 456)], fill=(122, 234, 220, 255))
    else:
        im = Image.fromarray((grade.paint(f"{src}/{shot}_{f:04d}", shot, t) * 255).astype(np.uint8)).convert("RGBA")
    if shot == "break":                                   # the breaking: one soft flash, no strobing
        a = max(0, 1 - abs(t - 2.0) / .55)
        if a > 0: im.alpha_composite(Image.new("RGBA", im.size, (255, 250, 235, int(200 * a))))
    for l in LINES:
        s, e = float(l["start"]), float(l["end"])
        if l["shot"] == shot and s <= t < e: caption(im, l["text"], min(1, (t - s) / .25, (e - t) / .25))
    finish(im, min(1, (f + 1) / 12, (n - f) / 12)).save(f"{out}/{i:05d}.png", compress_level=1)

def hero_frame(job):
    src, out, who, f = job; t = f / FPS; name, kit_, col, dark = HERO[who]
    im = Image.fromarray((grade.paint(f"{src}/{who}_{f:04d}", who) * 255).astype(np.uint8)).convert("RGBA")
    r = np.random.default_rng(21); d = Image.new("RGBA", (W, H)); g = ImageDraw.Draw(d)
    for _ in range(36):          # leaves and petals on the wind
        x, y, s, v = r.uniform(0, 1280), r.uniform(0, 720), r.uniform(2, 5.5), r.uniform(30, 90)
        x = (x + v * t) % 1320 - 20; y = y + 14 * math.sin(t * 2 + x / 90); a = x / 40 + t * 3
        ca, sa = math.cos(a) * s * 1.6, math.sin(a) * s * 1.6
        g.polygon([P(x - ca, y - sa), P(x - sa * .4, y + ca * .4), P(x + ca, y + sa), P(x + sa * .4, y - ca * .4)],
                  fill=[(196, 222, 96, 215), (255, 240, 206, 215), (150, 196, 80, 215)][int(r.integers(3))])
    im.alpha_composite(d)
    a = min(1, max(0, (t - 3.0) / .4))
    if a > 0:
        c = tuple(int(v) for v in rgb(col))
        d = Image.new("RGBA", im.size); g = ImageDraw.Draw(d); al = int(255 * a); x = 80 - (1 - a) * 60
        g.polygon([P(x - 30, 452), P(x + 430, 426), P(x + 414, 596), P(x - 46, 612)], fill=(16, 22, 36, int(212 * a)))
        g.line([P(x - 30, 452), P(x + 430, 426)], fill=c + (al,), width=int(5 * Z))
        g.text(P(x, 448), name, font=font("Alegreya.ttf", int(100 * Z)), fill=(255, 250, 235, al))
        g.text(P(x + 4, 558), kit_, font=font("AlegreyaSans-Regular.ttf", int(29 * Z)), fill=c + (al,))
        im.alpha_composite(d)
    finish(im, min(1, (f + 1) / 10)).save(f"{out}/{f:05d}.png", compress_level=1)

def encode(frames, out, audio=None, secs=0):
    cmd = ["ffmpeg", "-loglevel", "error", "-y", "-framerate", str(FPS), "-i", f"{frames}/%05d.png"]
    if audio: cmd += ["-i", audio, "-af", f"volume=0.5,afade=t=out:st={secs - 3}:d=3", "-c:a", "aac", "-b:a", "192k", "-t", str(secs)]
    subprocess.run(cmd + ["-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "17", "-preset", "slow", "-movflags", "+faststart", out], check=True)

def stamp(t): ms = round(t * 1000); return f"{ms // 3600000:02d}:{ms // 60000 % 60:02d}:{ms // 1000 % 60:02d},{ms % 1000:03d}"

if __name__ == "__main__":
    src, out = sys.argv[1:3]; os.makedirs(out, exist_ok=True)
    if "--heroes" in sys.argv:                            # just the two reveals
        with ProcessPoolExecutor(4) as ex:
            for who in HERO:
                d = f"{src}/_{who}"; os.makedirs(d, exist_ok=True)
                list(ex.map(hero_frame, [(src, d, who, f) for f in range(6 * FPS)])); encode(d, f"{out}/hero-{who}.mp4")
        sys.exit()
    pro = f"{src}/_pro"; os.makedirs(pro, exist_ok=True); jobs = []; offset = {}; i = 0
    for shot, secs in ORDER:
        offset[shot] = i / FPS
        for f in range(secs * FPS): jobs.append((src, pro, shot, f, secs * FPS, i)); i += 1
    with ProcessPoolExecutor(4) as ex:
        list(ex.map(prologue_frame, jobs))
        for who in HERO:
            d = f"{src}/_{who}"; os.makedirs(d, exist_ok=True)
            list(ex.map(hero_frame, [(src, d, who, f) for f in range(6 * FPS)])); encode(d, f"{out}/hero-{who}.mp4")
    encode(pro, f"{out}/opening-animatic.mp4", ROOT + "/art-source/audio/music/wilds.ogg", i // FPS)
    with open(f"{out}/opening-captions.srt", "w") as s:
        for k, l in enumerate(LINES, 1):
            s.write(f"{k}\n{stamp(offset[l['shot']] + float(l['start']))} --> {stamp(offset[l['shot']] + float(l['end']))}\n{l['text']}\n\n")
    picks = [int((offset[s] + x) * FPS) for s, x in (("archive", 5), ("break", 6), ("five", 4.6), ("five", 14.2), ("gate", 7.5), ("title", 2))]
    tiles = [Image.open(f"{pro}/{p:05d}.png").resize((640, 360)) for p in picks]
    tiles += [Image.open(f"{src}/_{w}/{150:05d}.png").resize((640, 360)) for w in HERO]
    sheet = Image.new("RGB", (1280, 1440))
    for k, t in enumerate(tiles): sheet.paste(t, (k % 2 * 640, k // 2 * 360))
    sheet.save(f"{out}/opening-storyboard.png")
    print("length", i / FPS, "s")
