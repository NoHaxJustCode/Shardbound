import sys, cv2, numpy as np, kit
im = kit.develop(sys.argv[1], px=1.0).astype(np.float32) / 255
h, w = im.shape[:2]
top, low = (np.array(c, np.float32) / 255 for c in (((235, 196, 160), (250, 232, 214)) if len(sys.argv) < 4 else ((92, 56, 46), (150, 104, 128))))
sky = top + (low - top) * np.linspace(0, 1, h)[:, None, None]
out = im[..., :3] * im[..., 3:] + sky * (1 - im[..., 3:])
glow = cv2.resize(out, (w // 4, h // 4), interpolation=cv2.INTER_AREA)
glow = cv2.GaussianBlur(np.maximum(glow - 0.72, 0), (0, 0), 6)
out = 1 - (1 - out) * (1 - np.clip(cv2.resize(glow, (w, h)) * 0.9, 0, 1))
cv2.imwrite(sys.argv[2], (np.clip(out, 0, 1) * 255 + .5).astype(np.uint8))
