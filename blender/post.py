"""Post-process rendered PNG frames: bloom, gentle sharpening, vignette, film grain -> WebP."""
import cv2, numpy as np, sys, os, glob

src, dst = sys.argv[1], sys.argv[2]
q = int(sys.argv[3]) if len(sys.argv) > 3 else 78
os.makedirs(dst, exist_ok=True)
files = sorted(glob.glob(f'{src}/f*.png') + glob.glob(f'{src}/f*.jpg'))
maxw = int(sys.argv[4]) if len(sys.argv) > 4 else 0
BW = float(os.environ.get('BLOOM', '1'))
vig = None
rng = np.random.default_rng(1)
for i, f in enumerate(files):
    ext = '.png' if os.environ.get('FMT') == 'png' else '.webp'
    out = os.path.join(dst, os.path.splitext(os.path.basename(f))[0][1:] + ext)
    if os.path.exists(out) and os.path.getmtime(out) > os.path.getmtime(f):
        continue
    img = cv2.imread(f)
    if maxw and img.shape[1] > maxw:
        img = cv2.resize(img, (maxw, round(img.shape[0] * maxw / img.shape[1])), interpolation=cv2.INTER_AREA)
    sk = img.shape[1] / 1024
    h, w = img.shape[:2]
    if vig is None:
        yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
        d = np.sqrt(((xx - w / 2) / (w / 2)) ** 2 + ((yy - h / 2) / (h / 2)) ** 2)
        vig = np.clip(1.0 - 0.28 * np.clip(d - 0.55, 0, None) ** 1.6, 0, 1)
        vig = (np.dstack([vig] * 3) * 255).astype(np.uint8)
    # bloom from highlights at quarter size
    small = cv2.resize(img, (w // 4, h // 4), interpolation=cv2.INTER_AREA)
    lum = cv2.cvtColor(small, cv2.COLOR_BGR2GRAY)
    _, mask = cv2.threshold(lum, 170 if BW >= 1 else 215, 255, cv2.THRESH_TOZERO)
    hi = cv2.bitwise_and(small, small, mask=(mask > 0).astype(np.uint8) * 255)
    b1 = cv2.GaussianBlur(hi, (0, 0), 3 * sk)
    b2 = cv2.GaussianBlur(hi, (0, 0), 10 * sk)
    bloom = cv2.addWeighted(b1, 0.55 * BW, b2, 0.7 * BW, 0)
    bloom = cv2.resize(bloom, (w, h), interpolation=cv2.INTER_LINEAR)
    img = cv2.add(img, bloom)
    # gentle unsharp (frames get upscaled in the browser)
    blur = cv2.GaussianBlur(img, (0, 0), 1.0)
    img = cv2.addWeighted(img, 1.18, blur, -0.18, 0)
    # vignette
    img = cv2.multiply(img, vig, scale=1 / 255)
    # grain
    g = rng.normal(0, float(os.environ.get('GRAIN', '3.2')), (h // 2, w // 2)).astype(np.float32)
    g = cv2.resize(g, (w, h), interpolation=cv2.INTER_LINEAR)
    img = np.clip(img.astype(np.int16) + g[..., None].astype(np.int16), 0, 255).astype(np.uint8)
    cv2.imwrite(out, img, [cv2.IMWRITE_WEBP_QUALITY, q] if ext == '.webp' else [cv2.IMWRITE_PNG_COMPRESSION, 1])
print('done', len(files), dst)
