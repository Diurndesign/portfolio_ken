"""One image file per frame, for both screens (no tall atlases: each frame decodes and uploads alone).
  fd/<ch>/NNNN.webp : computer, 1920 px wide (16:9)
  fm/<ch>/NNNN.jpg  : phone, 720 px wide (9:16), JPEG = hardware decoding on iPhone
Sources: post-processed PNGs (pp/<d|m>/<ch>) and, for the desk scene C, the 1920/900 px renders."""
import cv2, glob, os, sys
H = '/home/claude'; SITE = f'{H}/site'
def frames(src_glob):
    out = []
    for f in sorted(glob.glob(src_glob)):
        n = int(''.join(c for c in os.path.basename(f) if c.isdigit()))
        out.append((n, f))
    return out
JOBS = [
    ('d', 'A', f'{H}/pp/d/A/*.png'), ('d', 'Aoff', f'{H}/pp/d/Aoff/*.png'), ('d', 'B', f'{H}/pp/d/B/*.png'), ('d', 'C', f'{H}/gpu/d/C/*.jpg'),
    ('m', 'A', f'{H}/pp/m/A/*.png'), ('m', 'B', f'{H}/pp/m/B/*.png'), ('m', 'C', f'{H}/gpu/m/C/*.jpg'),
]
QD = {'A': 86, 'Aoff': 86, 'B': 82, 'C': 86}; QM = {'A': 84, 'B': 80, 'C': 84}
only = sys.argv[1:]
for s, ch, g in JOBS:
    if only and f'{s}/{ch}' not in only: continue
    od = f'{SITE}/{"fd" if s == "d" else "fm"}/{ch}'; os.makedirs(od, exist_ok=True)
    W = 1920 if s == 'd' else 720
    for n, f in frames(g):
        im = cv2.imread(f)
        if im.shape[1] != W:
            im = cv2.resize(im, (W, round(im.shape[0] * W / im.shape[1])), interpolation=cv2.INTER_AREA if im.shape[1] > W else cv2.INTER_CUBIC)
        if s == 'd': cv2.imwrite(f'{od}/{n:04d}.webp', im, [cv2.IMWRITE_WEBP_QUALITY, QD[ch]])
        else: cv2.imwrite(f'{od}/{n:04d}.jpg', im, [cv2.IMWRITE_JPEG_QUALITY, QM[ch]])
    print(s, ch, len(os.listdir(od)))
