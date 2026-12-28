import sys, cv2, kit
im = kit.develop(sys.argv[1], px=float(sys.argv[3]) if len(sys.argv) > 3 else 1); cv2.imwrite(sys.argv[2], im[..., :3] if im[..., 3].min() > 250 else im)
