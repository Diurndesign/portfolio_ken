"""Build a clean OFF pass: identical to the ON pass everywhere except on the LEDs themselves.
usage: python leds_pass.py on_dir off_dir out_dir   (PNG frames, same names)"""
import cv2, numpy as np, glob, os, sys
on_dir, off_dir, out = sys.argv[1:4]
os.makedirs(out, exist_ok=True)
k = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (5, 5))
for f in sorted(glob.glob(f'{off_dir}/*.png')):
    name = os.path.basename(f)
    on = cv2.imread(f'{on_dir}/{name}'); off = cv2.imread(f)
    d = cv2.absdiff(cv2.GaussianBlur(on, (3, 3), 0), cv2.GaussianBlur(off, (3, 3), 0)).max(axis=2)
    m = (d > 26).astype(np.uint8) * 255
    m = cv2.morphologyEx(m, cv2.MORPH_OPEN, np.ones((2, 2), np.uint8))   # drop isolated noise
    m = cv2.dilate(m, k)
    m = cv2.GaussianBlur(m, (0, 0), 1.2)
    a = cv2.merge([m, m, m])
    res = cv2.add(cv2.multiply(on, 255 - a, scale=1 / 255), cv2.multiply(off, a, scale=1 / 255))
    cv2.imwrite(f'{out}/{name}', res)
print('done', out)
