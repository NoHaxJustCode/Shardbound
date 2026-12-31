import cv2,numpy as np
t=[cv2.resize(cv2.imread(f"/tmp/ten/out/{i:02d}.png"),(960,540),interpolation=cv2.INTER_AREA) for i in range(1,11)]
g=np.full((5*540+4*8,2*960+8,3),255,np.uint8)
for i,a in enumerate(t): y,x=(i//2)*548,(i%2)*968; g[y:y+540,x:x+960]=a
cv2.imwrite("/tmp/ten/out/sheet.jpg",g,[cv2.IMWRITE_JPEG_QUALITY,93])
