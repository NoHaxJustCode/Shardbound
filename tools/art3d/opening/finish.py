"""Puts the rendered frames together: drawn sky, paper grain, captions from art-source/opening/narration.csv, name cards,
scratch music. Writes opening-animatic.mp4, hero-cael.mp4, hero-mira.mp4, opening-captions.srt and a storyboard sheet.
    python finish.py <frames_dir> <out_dir>"""
import sys, os, csv, subprocess, math
import numpy as np, cv2
from PIL import Image, ImageDraw, ImageFont
from concurrent.futures import ProcessPoolExecutor

ROOT = os.path.abspath(os.path.dirname(os.path.abspath(__file__)) + "/../../..")
W, H, FPS = 1920, 1080, 30
Z = W / 1280          # 2D sizes below are written for 1280x720
FONT = ROOT + "/art-source/ui/fonts/"
ORDER = [("archive", 9), ("break", 8), ("five", 16), ("gate", 10), ("title", 4)]
SKY = {"archive": ("#17193f", "#c9789a"), "break": ("#1c1740", "#d0606c"), "five": ("#202a5c", "#8d7fb5"), "gate": ("#2b3566", "#f0a86e"), "title": ("#121430", "#2e3566")}
LINES = list(csv.DictReader(open(ROOT + "/art-source/opening/narration.csv")))
HERO = {"cael": ("CAEL", "Blade  ·  sword, close combat", "#e06a2b", "#2a1c26"), "mira": ("MIRA", "Lancer  ·  spear, long reach", "#1f9a98", "#112b36")}

def rgb(h): return np.array([int(h[i:i + 2], 16) for i in (1, 3, 5)], np.float32)
def font(name, size): return ImageFont.truetype(FONT + name, size)
rng = np.random.default_rng(5)
DITHER = rng.uniform(-.7, .7, (H, W, 1)).astype(np.float32)     # just enough to stop the sky banding
P = lambda *v: tuple(int(round(x * Z)) for x in v)

def noise(cell, seed, stretch=3):
    g = np.random.default_rng(seed).random((H // cell + 3, W // (cell * stretch) + 3)).astype(np.float32)
    return cv2.resize(g, ((W // (cell * stretch) + 3) * cell * stretch, (H // cell + 3) * cell), interpolation=cv2.INTER_CUBIC)[:H, :W]

_skies = {}
def sky(shot):
    """A smooth painted sky: gradient, long banks of cloud, small stars high up and a glow near the horizon."""
    if shot not in _skies:
        top, low = (rgb(c) for c in SKY[shot]); y = np.linspace(0, 1, H, dtype=np.float32)[:, None, None]
        a = top + (low - top) * y ** 1.5
        n = noise(150, 3) * .6 + noise(60, 4) * .28 + noise(22, 5) * .12
        cloud = np.clip((n - .55) * 9, 0, 1)[..., None] * np.clip(1.15 - np.abs(y - .55) * 2, 0, 1)
        a = a + cloud * (np.minimum(low * 1.18 + 22, 255) - a) * .34
        under = np.clip(cloud - np.roll(cloud, int(-14 * Z), 0), 0, 1); a = a + under * (top - a) * .35
        yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
        a = a + np.exp(-(((xx - W * .5) / (W * .42)) ** 2 + ((yy - H * .98) / (H * .34)) ** 2))[..., None] * (rgb("#ffd9a8") - a) * .3
        im = Image.fromarray(a.clip(0, 255).astype(np.uint8), "RGB").convert("RGBA")
        d = Image.new("RGBA", (W, H)); g = ImageDraw.Draw(d); r = np.random.default_rng(12)
        for _ in range(360):
            x, sy = r.uniform(0, W), r.uniform(0, H * .6) ; q = r.uniform(.8, 2.2); al = int(230 * (1 - sy / (H * .65)))
            g.ellipse((x - q, sy - q, x + q, sy + q), fill=(255, 244, 222, al))
        im.alpha_composite(d); _skies[shot] = im
    return _skies[shot].copy()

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
    src, out, shot, f, n, i = job; t = f / FPS; im = sky(shot)
    if shot == "title":
        g = ImageDraw.Draw(im); f1 = font("Alegreya.ttf", int(118 * Z)); s = "SHARDBOUND"; w = g.textlength(s, font=f1)
        g.text(((W - w) / 2, 270 * Z), s, font=f1, fill=(255, 246, 226, 255))
        g.polygon([P(640, 430), P(654, 456), P(640, 482), P(626, 456)], fill=(122, 234, 220, 255))
    else:
        layer = Image.open(f"{src}/{shot}_{f:04d}.png").convert("RGBA"); im.alpha_composite(layer)
        a = np.asarray(im.convert("RGB"), np.float32)          # a soft bloom round lights and crystals
        hot = np.clip(a - 205, 0, None) * np.asarray(layer, np.float32)[..., 3:] / 255
        small = cv2.GaussianBlur(cv2.resize(hot, (W // 4, H // 4), interpolation=cv2.INTER_AREA), (0, 0), 6)
        a = a + cv2.resize(small, (W, H)) * .9
        im = Image.fromarray(a.clip(0, 255).astype(np.uint8)).convert("RGBA")
    if shot == "break":                                   # the breaking: one soft flash, no strobing
        a = max(0, 1 - abs(t - 2.0) / .55)
        if a > 0: im.alpha_composite(Image.new("RGBA", im.size, (255, 250, 235, int(200 * a))))
    for l in LINES:
        s, e = float(l["start"]), float(l["end"])
        if l["shot"] == shot and s <= t < e: caption(im, l["text"], min(1, (t - s) / .25, (e - t) / .25))
    finish(im, min(1, (f + 1) / 12, (n - f) / 12)).save(f"{out}/{i:05d}.png", compress_level=1)

def hero_frame(job):
    src, out, who, f = job; t = f / FPS; name, kit, col, dark = HERO[who]
    im = Image.new("RGBA", (W, H), tuple(int(v) for v in rgb(dark)) + (255,))
    k = min(1, t / .5); k = k * k * (3 - 2 * k); c = tuple(int(v) for v in rgb(col))
    big = Image.new("RGBA", (W * 2, H * 2)); g = ImageDraw.Draw(big); Q = lambda x, y: (x * Z * 2, y * Z * 2)
    for x0, w, fill in ((520, 420, c), (990, 70, c), (1100, 24, (244, 236, 216)), (430, 30, (244, 236, 216))):   # slanted bands sweeping in
        x = x0 + (1 - k) * 900 + 12 * math.sin(t * 1.3 + x0)
        g.polygon([Q(x + 190, -4), Q(x + 190 + w, -4), Q(x + w - 60, 724), Q(x - 60, 724)], fill=fill + (255,))
    dots = tuple(int(v * .72) for v in rgb(col))          # halftone dots inside the wide band, a ring turning behind the figure
    drift = (t * 14) % 22
    for row in range(-1, 36):
        y = row * 22 + drift; x = 520 + (1 - k) * 900 + 190 - y * 250 / 720
        for m in range(int(2 + 7 * y / 720)):
            px = x + 24 + m * 22 + (row % 2) * 11; rad = max(.8, 6.5 - m * .9)
            g.ellipse((*Q(px - rad, y - rad), *Q(px + rad, y + rad)), fill=dots + (255,))
    for rad, wdt, start in ((300, 5, 0), (326, 2, 90), (262, 2, 200)):
        for seg in range(3):
            a0 = start + seg * 120 + t * (18 if rad != 326 else -12)
            g.arc((*Q(850 - rad, 360 - rad), *Q(850 + rad, 360 + rad)), a0, a0 + 78, fill=(244, 236, 216, int(120 * k)), width=int(wdt * Z * 2))
    im.alpha_composite(big.resize((W, H), Image.LANCZOS))
    r = np.random.default_rng(21); d = Image.new("RGBA", (W, H)); g = ImageDraw.Draw(d)
    for _ in range(46):          # shards drifting up
        x, y, s, v = r.uniform(520, 1240), r.uniform(0, 720), r.uniform(3, 9), r.uniform(20, 70); y = (y - v * t) % 760 - 20
        g.polygon([P(x, y - s * 2), P(x + s * .7, y), P(x, y + s * 2), P(x - s * .7, y)], fill=(255, 240, 215, int(150 * k)))
    im.alpha_composite(d)
    fig = Image.open(f"{src}/{who}_{f:04d}.png").convert("RGBA")
    sh = Image.new("RGBA", (W, H), (10, 8, 18, 0)); sh.putalpha(fig.getchannel("A").point(lambda v: v * 110 // 255)); im.alpha_composite(sh, P(20, 12))
    im.alpha_composite(fig)
    a = min(1, max(0, (t - 3.0) / .4))
    if a > 0:
        d = Image.new("RGBA", im.size); g = ImageDraw.Draw(d); al = int(255 * a); x = 80 - (1 - a) * 60
        g.polygon([P(x - 30, 432), P(x + 470, 400), P(x + 450, 590), P(x - 50, 610)], fill=(14, 12, 24, int(225 * a)))
        g.text(P(x, 428), name, font=font("Alegreya.ttf", int(108 * Z)), fill=(255, 248, 232, al))
        g.text(P(x + 4, 548), kit, font=font("AlegreyaSans-Regular.ttf", int(30 * Z)), fill=c + (al,))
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
        with ProcessPoolExecutor() as ex:
            for who in HERO:
                d = f"{src}/_{who}"; os.makedirs(d, exist_ok=True)
                list(ex.map(hero_frame, [(src, d, who, f) for f in range(6 * FPS)])); encode(d, f"{out}/hero-{who}.mp4")
        sys.exit()
    pro = f"{src}/_pro"; os.makedirs(pro, exist_ok=True); jobs = []; offset = {}; i = 0
    for shot, secs in ORDER:
        offset[shot] = i / FPS
        for f in range(secs * FPS): jobs.append((src, pro, shot, f, secs * FPS, i)); i += 1
    with ProcessPoolExecutor() as ex:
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
