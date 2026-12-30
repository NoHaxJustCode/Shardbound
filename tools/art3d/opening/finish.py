"""Puts the rendered frames together: drawn sky, paper grain, captions from art-source/opening/narration.csv, name cards,
scratch music. Writes opening-animatic.mp4, hero-cael.mp4, hero-mira.mp4, opening-captions.srt and a storyboard sheet.
    python finish.py <frames_dir> <out_dir>"""
import sys, os, csv, subprocess, math
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from concurrent.futures import ProcessPoolExecutor

ROOT = os.path.abspath(os.path.dirname(os.path.abspath(__file__)) + "/../../..")
W, H, FPS = 1280, 720, 12
FONT = ROOT + "/art-source/ui/fonts/"
ORDER = [("archive", 9), ("break", 8), ("five", 16), ("gate", 10), ("title", 4)]
SKY = {"archive": ("#17193f", "#c9789a"), "break": ("#1c1740", "#d0606c"), "five": ("#202a5c", "#8d7fb5"), "gate": ("#2b3566", "#f0a86e"), "title": ("#121430", "#2e3566")}
LINES = list(csv.DictReader(open(ROOT + "/art-source/opening/narration.csv")))
HERO = {"cael": ("CAEL", "Blade  ·  sword, close combat", "#e06a2b", "#2a1c26"), "mira": ("MIRA", "Lancer  ·  spear, long reach", "#1f9a98", "#112b36")}

def rgb(h): return np.array([int(h[i:i + 2], 16) for i in (1, 3, 5)], np.float32)
def font(name, size): return ImageFont.truetype(FONT + name, size)
rng = np.random.default_rng(5)
GRAIN = (rng.standard_normal((H // 2, W // 2)) * 3.5).astype(np.float32).repeat(2, 0).repeat(2, 1)[..., None]

def sky(shot):
    top, low = (rgb(c) for c in SKY[shot]); k = (np.linspace(0, 1, H)[:, None, None] ** 1.4).astype(np.float32)
    a = np.broadcast_to(top + (low - top) * np.floor(k * 9) / 9, (H, W, 3))          # flat printed bands, not a smooth fade
    return Image.fromarray(a.astype(np.uint8), "RGB").convert("RGBA")

def caption(im, text, alpha):
    d = Image.new("RGBA", im.size); g = ImageDraw.Draw(d); f = font("AlegreyaSans-Bold.ttf", 36); w = g.textlength(text, font=f)
    x, y = (W - w) / 2, H - 92
    g.rounded_rectangle((x - 26, y - 12, x + w + 26, y + 52), 14, (14, 12, 24, int(205 * alpha)))
    g.text((x, y), text, font=f, fill=(255, 248, 232, int(255 * alpha)))
    im.alpha_composite(d)

def grain(im, fade):
    a = np.asarray(im.convert("RGB"), np.float32) + GRAIN
    return Image.fromarray((a * fade).clip(0, 255).astype(np.uint8))

def prologue_frame(job):
    src, out, shot, f, n, i = job; t = f / FPS; im = sky(shot)
    if shot == "title":
        g = ImageDraw.Draw(im); f1 = font("Alegreya.ttf", 118); s = "SHARDBOUND"; w = g.textlength(s, font=f1)
        g.text(((W - w) / 2, 270), s, font=f1, fill=(255, 246, 226, 255))
        g.polygon([(W / 2, 430), (W / 2 + 14, 456), (W / 2, 482), (W / 2 - 14, 456)], fill=(122, 234, 220, 255))
    else:
        im.alpha_composite(Image.open(f"{src}/{shot}_{f:04d}.png").convert("RGBA"))
    if shot == "break":                                   # the breaking: one soft flash, no strobing
        a = max(0, 1 - abs(t - 2.0) / .55)
        if a > 0: im.alpha_composite(Image.new("RGBA", im.size, (255, 250, 235, int(200 * a))))
    for l in LINES:
        s, e = float(l["start"]), float(l["end"])
        if l["shot"] == shot and s <= t < e: caption(im, l["text"], min(1, (t - s) / .25, (e - t) / .25))
    grain(im, min(1, (f + 1) / 5, (n - f) / 5)).save(f"{out}/{i:05d}.png")

def hero_frame(job):
    src, out, who, f = job; t = f / FPS; name, kit, col, dark = HERO[who]
    im = Image.new("RGBA", (W, H), tuple(int(v) for v in rgb(dark)) + (255,)); g = ImageDraw.Draw(im)
    k = min(1, t / .5); k = k * k * (3 - 2 * k); c = tuple(int(v) for v in rgb(col))
    for x0, w, fill in ((520, 420, c), (990, 70, c), (1100, 24, (244, 236, 216)), (430, 30, (244, 236, 216))):   # slanted bands sweeping in
        x = x0 + (1 - k) * 900 + 12 * math.sin(t * 1.3 + x0)
        g.polygon([(x + 190, 0), (x + 190 + w, 0), (x + w - 60, H), (x - 60, H)], fill=fill)
    im.alpha_composite(Image.open(f"{src}/{who}_{f:04d}.png").convert("RGBA"))
    a = min(1, max(0, (t - 3.0) / .4))
    if a > 0:
        d = Image.new("RGBA", im.size); g = ImageDraw.Draw(d); al = int(255 * a); x = 80 - (1 - a) * 60
        g.polygon([(x - 30, 432), (x + 470, 400), (x + 450, 590), (x - 50, 610)], fill=(14, 12, 24, int(225 * a)))
        g.text((x, 428), name, font=font("Alegreya.ttf", 108), fill=(255, 248, 232, al))
        g.text((x + 4, 548), kit, font=font("AlegreyaSans-Regular.ttf", 30), fill=c + (al,))
        im.alpha_composite(d)
    grain(im, min(1, (f + 1) / 4)).save(f"{out}/{f:05d}.png")

def encode(frames, out, audio=None, secs=0):
    cmd = ["ffmpeg", "-loglevel", "error", "-y", "-framerate", str(FPS), "-i", f"{frames}/%05d.png"]
    if audio: cmd += ["-i", audio, "-af", f"volume=0.5,afade=t=out:st={secs - 3}:d=3", "-c:a", "aac", "-b:a", "128k", "-t", str(secs)]
    subprocess.run(cmd + ["-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "27", "-movflags", "+faststart", out], check=True)

def stamp(t): ms = round(t * 1000); return f"{ms // 3600000:02d}:{ms // 60000 % 60:02d}:{ms // 1000 % 60:02d},{ms % 1000:03d}"

if __name__ == "__main__":
    src, out = sys.argv[1:3]; os.makedirs(out, exist_ok=True)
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
    tiles += [Image.open(f"{src}/_{w}/{60:05d}.png").resize((640, 360)) for w in HERO]
    sheet = Image.new("RGB", (1280, 1440))
    for k, t in enumerate(tiles): sheet.paste(t, (k % 2 * 640, k // 2 * 360))
    sheet.save(f"{out}/opening-storyboard.png")
    print("length", i / FPS, "s")
