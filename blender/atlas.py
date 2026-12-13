"""Pack frames/<set>/<chapter>/NNNN.webp into atlases of 4 frames stacked vertically: atlas/<set>/<chapter>/NN.webp"""
import cv2, glob, os, sys
src, dst = sys.argv[1], sys.argv[2]
N = 4
for s in ('d', 'm'):
    for ch in ('A', 'Aoff', 'B', 'C'):
        files = sorted(glob.glob(f'{src}/{s}/{ch}/*.png')) or sorted(glob.glob(f'{src}/{s}/{ch}/*.webp'))
        if not files: continue
        q = 86 if ch.startswith('A') or ch == 'B' else 76
        os.makedirs(f'{dst}/{s}/{ch}', exist_ok=True)
        for a in range(0, len(files), N):
            imgs = [cv2.imread(f) for f in files[a:a + N]]
            cv2.imwrite(f'{dst}/{s}/{ch}/{a // N:02d}.webp', cv2.vconcat(imgs), [cv2.IMWRITE_WEBP_QUALITY, q])
        print(s, ch, len(files), '->', (len(files) + N - 1) // N)
