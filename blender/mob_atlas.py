"""Mobile atlases: 720 px wide frames (was 900), lighter WebP. A/Aoff/B from post-processed PNGs, C by resizing existing atlases."""
import cv2, glob, os, sys
W = 720; N = 4
pp, dst = '/home/claude/pp/m', '/home/claude/site/atlas/m'
Q = {'A': 80, 'Aoff': 80, 'B': 76, 'C': 76}
for ch in ('A', 'Aoff', 'B'):
    files = sorted(glob.glob(f'{pp}/{ch}/*.png'))
    out = f'{dst}/{ch}'; os.makedirs(out, exist_ok=True)
    for a in range(0, len(files), N):
        imgs = []
        for f in files[a:a + N]:
            im = cv2.imread(f); h = round(im.shape[0] * W / im.shape[1])
            imgs.append(cv2.resize(im, (W, h), interpolation=cv2.INTER_AREA))
        cv2.imwrite(f'{out}/{a // N:02d}.webp', cv2.vconcat(imgs), [cv2.IMWRITE_WEBP_QUALITY, Q[ch]])
    print(ch, len(files))
for f in sorted(glob.glob(f'{dst}/C/*.webp')):
    im = cv2.imread(f)
    if im.shape[1] <= W: continue
    h = round(im.shape[0] * W / im.shape[1])
    cv2.imwrite(f, cv2.resize(im, (W, h), interpolation=cv2.INTER_AREA), [cv2.IMWRITE_WEBP_QUALITY, Q['C']])
print('C done')
