"""SolidWorks çizim PDF'ini resme çevirir ve ölçü yazıları ekler (geometriden ölçülen gerçek değerler)."""
import sys, numpy as np, cv2, fitz
sys.path.insert(0, r"D:\NadiroForge_AI\backend")
from nadiroforge import drawing_pipeline as dp

def txt_img(s, scale=1.1, th=2):
    (w, h), b = cv2.getTextSize(s, cv2.FONT_HERSHEY_SIMPLEX, scale, th)
    im = np.full((h + b + 8, w + 8, 3), 255, np.uint8)
    cv2.putText(im, s, (4, h + 4), cv2.FONT_HERSHEY_SIMPLEX, scale, (0, 0, 0), th, cv2.LINE_AA)
    return im

def paste(img, t, x, y):
    h, w = t.shape[:2]
    x, y = int(x), int(y)
    if x < 0 or y < 0 or y + h > img.shape[0] or x + w > img.shape[1]:
        return
    img[y:y + h, x:x + w] = np.minimum(img[y:y + h, x:x + w], t)

def arrow(img, a, b):
    cv2.arrowedLine(img, a, b, (0, 0, 0), 1, cv2.LINE_AA, tipLength=12 / max(1, np.hypot(b[0]-a[0], b[1]-a[1])))
    cv2.arrowedLine(img, b, a, (0, 0, 0), 1, cv2.LINE_AA, tipLength=12 / max(1, np.hypot(b[0]-a[0], b[1]-a[1])))

def fmt(v):
    v = round(v * 2) / 2
    return f"{v:g}"

def make(pdf, png, bbox, dias=()):
    d = fitz.open(pdf); d[0].get_pixmap(dpi=200).save(png)
    import re as _re
    if len(_re.findall(r"\d", d[0].get_text())) >= 4:  # SolidWorks ölçüleri zaten eklemiş: gerçek çizim, dokunma
        return None
    img = cv2.imread(png)
    g0 = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
    ink0 = (g0 < 160).astype(np.uint8)
    n, lab, st, _ = cv2.connectedComponentsWithStats(cv2.dilate(ink0, np.ones((41, 41), np.uint8)))
    views = []
    for k in range(1, n):
        x, y, w_, h_ = st[k, :4]
        if w_ * h_ < 2500:
            continue
        sub = ink0 * (lab == k)
        cs, _ = cv2.findContours(sub, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
        big = max(cv2.contourArea(c) for c in cs)
        cs = [c for c in cs if cv2.contourArea(c) > 0.05 * big]  # eksen çizgisi kesikleri hariç
        xs = np.concatenate([c[:, 0, 0] for c in cs]); ys = np.concatenate([c[:, 0, 1] for c in cs])
        views.append({"box": [int(x), int(y), int(x + w_), int(y + h_)], "obj": [int(xs.min()), int(ys.min()), int(xs.max()), int(ys.max())]})
    ins = lambda a, b: a is not b and a["box"][0] >= b["box"][0] and a["box"][1] >= b["box"][1] and a["box"][2] <= b["box"][2] and a["box"][3] <= b["box"][3]
    views = [v for v in views if not any(ins(v, o) for o in views)]
    ext = [e for v in views for e in (v["obj"][2] - v["obj"][0], v["obj"][3] - v["obj"][1])]
    cands = [e / b for e in ext for b in bbox if b > 0]
    def fit(c):
        errs = [min(abs(e / c - b) / b for b in bbox) for e in ext]
        ok = [x for x in errs if x < 0.012]
        return (len(ok), -sum(ok))
    s = max(cands, key=fit)
    g = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
    inside = lambda a, b: a is not b and a["box"][0] >= b["box"][0] and a["box"][1] >= b["box"][1] and a["box"][2] <= b["box"][2] and a["box"][3] <= b["box"][3]
    def snap(val, ref):  # gerçek resimdeki gibi tasarım değeri yaz (piksel ölçümü ±%6)
        best = min(ref, key=lambda r: abs(r - val), default=None)
        return best if best and abs(best - val) <= 0.14 * best else val
    for v in views:
        x0, y0, x1, y1 = v["box"]
        a, b, c, e = v["obj"]
        wmm, hmm = (c - a) / s, (e - b) / s
        if wmm < 3 or hmm < 3: continue
        # yatay ölçü altta
        yy = e + 45
        cv2.line(img, (a, e + 8), (a, yy + 8), (0, 0, 0), 1); cv2.line(img, (c, e + 8), (c, yy + 8), (0, 0, 0), 1)
        arrow(img, (a, yy), (c, yy))
        t = txt_img(fmt(snap(wmm, bbox))); paste(img, t, (a + c) / 2 - t.shape[1] / 2, yy - t.shape[0] - 2)
        # düşey ölçü solda
        xx = a - 45
        cv2.line(img, (a - 8, b), (xx - 8, b), (0, 0, 0), 1); cv2.line(img, (a - 8, e), (xx - 8, e), (0, 0, 0), 1)
        arrow(img, (xx, b), (xx, e))
        t = cv2.rotate(txt_img(fmt(snap(hmm, bbox))), cv2.ROTATE_90_COUNTERCLOCKWISE); paste(img, t, xx - t.shape[1] - 2, (b + e) / 2 - t.shape[0] / 2)
        # daireler
        cc = cv2.HoughCircles(cv2.GaussianBlur(g[y0:y1, x0:x1], (5, 5), 0), cv2.HOUGH_GRADIENT, 1.2, 30, param1=100, param2=45, minRadius=8, maxRadius=int(min(x1-x0, y1-y0)/2))
        done = []
        inkv = (g[y0:y1, x0:x1] < 160).astype(np.uint8)
        inkv = cv2.dilate(inkv, np.ones((5, 5), np.uint8))
        for cx, cy, r in (cc[0] if cc is not None else []):
            ang = np.linspace(0, 2 * np.pi, 120, endpoint=False)
            px_ = np.clip((cx + r * np.cos(ang)).astype(int), 0, inkv.shape[1] - 1); py_ = np.clip((cy + r * np.sin(ang)).astype(int), 0, inkv.shape[0] - 1)
            if inkv[py_, px_].mean() < 0.9: continue
            if any(abs(cx-p)<5 and abs(cy-q)<5 for p,q in done): continue
            done.append((cx, cy)); cx += x0; cy += y0
            px, py = int(cx + r * 0.707), int(cy - r * 0.707)
            cv2.line(img, (px, py), (px + 40, py - 40), (0, 0, 0), 1); cv2.line(img, (px + 40, py - 40), (px + 90, py - 40), (0, 0, 0), 1)
            paste(img, txt_img("O" + fmt(snap(2 * r / s, list(dias) or bbox))), px + 42, py - 75)
    cv2.imwrite(png, img)
    return s

if __name__ == "__main__":
    print(make(sys.argv[1], sys.argv[2], [float(x) for x in sys.argv[3:]]))
