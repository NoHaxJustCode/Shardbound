import cv2, numpy as np
for name, ids in (("sheet-1-to-10", range(1, 11)), ("sheet-11-to-20", range(11, 21))):
    g = np.full((5 * 450 + 4 * 8, 1608, 3), 255, np.uint8)
    for i, n in enumerate(ids):
        y, x = (i // 2) * 458, (i % 2) * 808
        g[y:y + 450, x:x + 800] = cv2.resize(cv2.imread(f"/tmp/tw/out/{n:02d}.png"), (800, 450), interpolation=cv2.INTER_AREA)
    cv2.imwrite(f"/tmp/tw/out/{name}.jpg", g, [cv2.IMWRITE_JPEG_QUALITY, 92])
