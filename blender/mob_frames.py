"""Mobile: one small WebP per frame (720 px wide) in fm/<chapter>/NNNN.webp.
Phones decode a single frame quickly and keep it as a normal GPU texture (no tall atlases)."""
import cv2, glob, os
W = 540
pp, site = '/home/claude/pp/m', '/home/claude/site'
Q = {'A': 78, 'Aoff': 76, 'B': 70, 'C': 78}
for ch in ('A', 'Aoff', 'B'):
    out = f'{site}/fm/{ch}'; os.makedirs(out, exist_ok=True)
    for f in sorted(glob.glob(f'{pp}/{ch}/*.png')):
        im = cv2.imread(f); h = round(im.shape[0] * W / im.shape[1])
        n = int(os.path.basename(f)[:4])
        cv2.imwrite(f'{out}/{n:04d}.jpg', cv2.resize(im, (W, h), interpolation=cv2.INTER_AREA), [cv2.IMWRITE_JPEG_QUALITY, Q[ch], cv2.IMWRITE_JPEG_PROGRESSIVE, 0])
# C: no PNG source kept; convert the existing 540 px WebP frames (or rebuild them from atlas/d/C)
out = f'{site}/fm/C'
for f in sorted(glob.glob(f'{out}/*.webp')):
    cv2.imwrite(f[:-5] + '.jpg', cv2.imread(f), [cv2.IMWRITE_JPEG_QUALITY, Q['C']])
for ch in ('A', 'Aoff', 'B', 'C'):
    print(ch, len(glob.glob(f'{site}/fm/{ch}/*.jpg')))
