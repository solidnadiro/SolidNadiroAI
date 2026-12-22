"""SolidNadiro serbest tasarım yardımcı kütüphanesi (ayrı ortam: .venv_cad, CadQuery).

Model kodu `import nf_cad as nf` ile kullanır. Hepsi isteğe bağlıdır: model kendi geometrisini de serbestçe yazabilir.
Birim mm, Z yukarı (zemin Z=0). Montaj STEP'i SolidWorks için ayrıca Y yukarı çevrilir (çalıştırıcı yapar).

İçerik:
- RENK: malzeme/rol renk paleti (RGBA 0..1)
- guvenli_radyus / guvenli_pah / fil_ayagi: başarısız olursa parçayı bozmadan atlayan kenar işlemleri
- Hazır parçalar (katalog ölçüleriyle): rulman, nema_motor, civata_din912, somun_din934, pul_din125, disli,
  gt2_kasnak, sigma_profil, kutu_profil, boru, mil, lama
- insert_yuvasi: ısıl insert kör delikleri
- Montaj: parçaları adı, rengi, malzemesi ve konumuyla toplar (aynı ad = aynı parçanın kopyası)
"""
from __future__ import annotations

import math

import cadquery as cq

# ------------------------------------------------------------------ renkler (RGBA)
class Palet(dict):
    """Renk sözlüğü; nf.RENK["govde"], nf.RENK.govde ve nf.RENK.GOVDE aynı renktir. Bilinmeyen ad çelik rengi verir."""

    def __missing__(self, k):
        k = str(k).strip().lower()
        return dict.get(self, k) or dict.get(self, "celik")

    def __getattr__(self, k):
        if k.startswith("__"):
            raise AttributeError(k)
        return self[k]


RENK = Palet({
    "govde": (0.17, 0.21, 0.27, 1.0),       # koyu grafit-lacivert (PETG-CF, boyalı sac)
    "govde_acik": (0.25, 0.30, 0.37, 1.0),
    "vurgu": (0.78, 0.14, 0.14, 1.0),       # kırmızı vurgu
    "alu": (0.78, 0.81, 0.85, 1.0),         # alüminyum
    "celik": (0.60, 0.63, 0.67, 1.0),       # çelik, mil, cıvata
    "paslanmaz": (0.70, 0.72, 0.74, 1.0),
    "siyah": (0.10, 0.11, 0.13, 1.0),       # motor, kauçuk, TPU
    "kaucuk": (0.06, 0.06, 0.07, 1.0),
    "pirinc": (0.83, 0.64, 0.24, 1.0),
    "pcb": (0.10, 0.34, 0.22, 1.0),
    "sari": (0.95, 0.72, 0.10, 1.0),
    "mavi": (0.15, 0.35, 0.70, 1.0),
    "yesil": (0.20, 0.55, 0.30, 1.0),
    "beyaz": (0.92, 0.92, 0.92, 1.0),
    "ahsap": (0.62, 0.43, 0.25, 1.0),
    "cam": (0.75, 0.85, 0.92, 0.35),
})


def renk(r) -> tuple:
    """'govde' gibi ad, (r,g,b) ya da (r,g,b,a) ya da '#rrggbb' -> RGBA."""
    if isinstance(r, str):
        if r.startswith("#") and len(r) == 7:
            return tuple(int(r[i:i + 2], 16) / 255 for i in (1, 3, 5)) + (1.0,)
        return RENK[r]
    t = tuple(float(x) for x in r)
    return t if len(t) == 4 else t + (1.0,)


# ------------------------------------------------------------------ güvenli kenar işlemleri
def guvenli_radyus(wp: cq.Workplane, secici: str, r: float) -> cq.Workplane:
    try:
        out = wp.edges(secici).fillet(r)
        return out if out.val().isValid() else wp
    except Exception:  # noqa: BLE001
        return wp


def kose_yuvarla(wp: cq.Workplane, r: float) -> cq.Workplane:
    """Dış kutunun dört köşesindeki düşey kenarları yuvarlatır (hepsi olmazsa gövde olduğu gibi kalır)."""
    b = wp.val().BoundingBox()
    try:
        out = wp.newObject([e for e in wp.edges("|Z").vals() if min(abs(e.Center().x - b.xmin), abs(e.Center().x - b.xmax)) < 0.01
                            and min(abs(e.Center().y - b.ymin), abs(e.Center().y - b.ymax)) < 0.01]).fillet(r)
        return out if out.val().isValid() else wp
    except Exception:  # noqa: BLE001
        return wp


def guvenli_pah(wp: cq.Workplane, secici: str, d: float) -> cq.Workplane:
    try:
        out = wp.edges(secici).chamfer(d)
        return out if out.val().isValid() else wp
    except Exception:  # noqa: BLE001
        return wp


def fil_ayagi(wp: cq.Workplane, d: float = 0.5) -> cq.Workplane:
    """3B baskı parçasında tabla tarafı (<Z) kenarına küçük pah."""
    return guvenli_pah(wp, "<Z", d)


def insert_yuvasi(wp: cq.Workplane, noktalar, cap: float = 4.1, derinlik: float = 6.2) -> cq.Workplane:
    """Seçili yüzün çalışma düzleminde ısıl insert kör delikleri (varsayılan M3x5.7)."""
    return wp.pushPoints(list(noktalar)).hole(cap, depth=derinlik)


# ------------------------------------------------------------------ standart tablolar (ISO/DIN)
# M: (adım, baş çapı dk, baş yüksekliği k, imbus s) DIN 912 / ISO 4762
_DIN912 = {2: (0.4, 3.8, 2, 1.5), 2.5: (0.45, 4.5, 2.5, 2), 3: (0.5, 5.5, 3, 2.5), 4: (0.7, 7, 4, 3),
           5: (0.8, 8.5, 5, 4), 6: (1.0, 10, 6, 5), 8: (1.25, 13, 8, 6), 10: (1.5, 16, 10, 8),
           12: (1.75, 18, 12, 10), 16: (2.0, 24, 16, 14), 20: (2.5, 30, 20, 17), 24: (3.0, 36, 24, 19)}
# M: (anahtar ağzı s, yükseklik m) DIN 934 / ISO 4032
_DIN934 = {2: (4, 1.6), 2.5: (5, 2), 3: (5.5, 2.4), 4: (7, 3.2), 5: (8, 4), 6: (10, 5), 8: (13, 6.5),
           10: (17, 8), 12: (19, 10), 16: (24, 13), 20: (30, 16), 24: (36, 19)}
# M: (iç d1, dış d2, kalınlık h) DIN 125-A / ISO 7089
_DIN125 = {2: (2.2, 5, 0.3), 2.5: (2.7, 6, 0.5), 3: (3.2, 7, 0.5), 4: (4.3, 9, 0.8), 5: (5.3, 10, 1),
           6: (6.4, 12, 1.6), 8: (8.4, 16, 1.6), 10: (10.5, 20, 2), 12: (13, 24, 2.5), 16: (17, 30, 3),
           20: (21, 37, 3), 24: (25, 44, 4)}
# Rulman tanımları: kod -> (d, D, B)
RULMANLAR = {"608": (8, 22, 7), "625": (5, 16, 5), "626": (6, 19, 6), "6000": (10, 26, 8), "6001": (12, 28, 8),
             "6002": (15, 32, 9), "6003": (17, 35, 10), "6004": (20, 42, 12), "6005": (25, 47, 12),
             "6200": (10, 30, 9), "6201": (12, 32, 10), "6202": (15, 35, 11), "6203": (17, 40, 12),
             "6204": (20, 47, 14), "6205": (25, 52, 15), "6206": (30, 62, 16), "6305": (25, 62, 17),
             "61805": (25, 37, 7), "61808": (40, 52, 7), "6800": (10, 19, 5), "6900": (10, 22, 6)}
# NEMA flanş: boyut -> (gövde kenarı, delik aralığı, pilot çapı, mil çapı, vida)
NEMA = {11: (28.2, 23, 22, 5, 2.5), 14: (35.2, 26, 22, 5, 3), 17: (42.3, 31, 22, 5, 3), 23: (56.4, 47.14, 38.1, 6.35, 5)}


def _m(M) -> float:
    return float(str(M).upper().lstrip("M"))


def civata_din912(M=3, L=10) -> cq.Workplane:
    """İmbus başlı cıvata. Baş Z=0..k (üstte), gövde Z=0'dan -L'ye. Basitleştirilmiş diş yok (ölçü doğru)."""
    d = _m(M)
    _, dk, k, s = _DIN912.get(d, (0, 1.6 * d + 0.5, d, 0.8 * d))
    head = cq.Workplane("XY").circle(dk / 2).extrude(k)
    head = head.faces(">Z").workplane().polygon(6, s / math.cos(math.pi / 6)).cutBlind(-min(k * 0.6, k - 0.3))
    head = guvenli_pah(head, ">Z", min(0.4, k * 0.1))
    shank = cq.Workplane("XY").circle(d / 2).extrude(-float(L))
    shank = guvenli_pah(shank, "<Z", min(0.5, d * 0.1))
    return head.union(shank)


def somun_din934(M=3) -> cq.Workplane:
    """Altıgen somun, Z=0..m, ortası delik."""
    d = _m(M)
    s, m = _DIN934.get(d, (1.6 * d, 0.8 * d))
    n = cq.Workplane("XY").polygon(6, s / math.cos(math.pi / 6)).extrude(m).faces(">Z").workplane().hole(d)
    return n


def pul_din125(M=3) -> cq.Workplane:
    d = _m(M)
    d1, d2, h = _DIN125.get(d, (d * 1.07, d * 2, d * 0.2))
    return cq.Workplane("XY").circle(d2 / 2).circle(d1 / 2).extrude(h)


def rulman(d=None, D=None, B=None, kod: str | None = None) -> cq.Workplane:
    """Sabit bilyalı rulman (iç bilezik + dış bilezik + conta görünümü). Eksen Z, Z=0..B, merkez orijinde."""
    if kod:
        d, D, B = RULMANLAR[str(kod).replace("-2RS", "").replace("ZZ", "").strip()]
    d, D, B = float(d), float(D), float(B)
    w = (D - d) / 2
    ring_out = cq.Workplane("XY").circle(D / 2).circle(D / 2 - w * 0.28).extrude(B)
    ring_in = cq.Workplane("XY").circle(d / 2 + w * 0.28).circle(d / 2).extrude(B)
    seal = cq.Workplane("XY").workplane(offset=B * 0.12).circle(D / 2 - w * 0.27).circle(d / 2 + w * 0.27).extrude(B * 0.76)
    r = ring_out.union(seal).union(ring_in)
    return guvenli_pah(r, "%CIRCLE", min(0.3, B * 0.05))


def nema_motor(boyut=17, L=40.0, mil_L=24.0) -> cq.Workplane:
    """Step motor. Gövde Z=0..L, ön flanş Z=L'de, mil +Z yönünde (Z=L+2 .. L+2+mil_L). Merkez XY orijinde."""
    a, hole, pilot, shaft, screw = NEMA[int(boyut)]
    body = cq.Workplane("XY").rect(a, a).extrude(L)
    body = guvenli_pah(body, "|Z", a * 0.08)
    body = body.faces(">Z").workplane().rect(hole, hole, forConstruction=True).vertices().hole(screw, 4.5)
    pil = cq.Workplane("XY").workplane(offset=L).circle(pilot / 2).extrude(2)
    sh = cq.Workplane("XY").workplane(offset=L + 2).circle(shaft / 2).extrude(mil_L)
    flat = cq.Workplane("XY").workplane(offset=L + 2 + 1).center(shaft / 2 - 0.25, 0).rect(1.0, shaft).extrude(mil_L)
    return body.union(pil).union(sh.cut(flat))


def _involute_profile(m: float, z: int, alpha_deg: float = 20.0, n_pts: int = 8):
    """Dişli profilinin dış konturu (XY noktaları)."""
    alpha = math.radians(alpha_deg)
    rp = m * z / 2
    rb = rp * math.cos(alpha)
    ra = rp + m
    rf = max(rp - 1.25 * m, rb * 0.95 if z > 41 else rp - 1.25 * m)

    def inv(a):
        return math.tan(a) - a
    pts = []
    half = math.pi / (2 * z) + inv(alpha)  # diş yarı açısı (taban dairesinde)
    for i in range(z):
        c = 2 * math.pi * i / z
        side1, side2 = [], []
        for k in range(n_pts + 1):
            r = max(rb, rf) + (ra - max(rb, rf)) * k / n_pts
            t = math.sqrt(max(0.0, (r / rb) ** 2 - 1))
            phi = t - math.atan(t)  # involüt kutup açısı
            side1.append((r, c - half + phi))
            side2.append((r, c + half - phi))
        seq = side1 + list(reversed(side2))
        if rf < side1[0][0] - 1e-6:  # taban dairesi altında radyal diş dibi
            seq = [(rf, side1[0][1])] + seq + [(rf, side2[0][1])]
        pts += [(r * math.cos(a), r * math.sin(a)) for r, a in seq]
    return pts


def disli(m=1.0, z=20, b=10.0, delik=0.0) -> cq.Workplane:
    """Düz dişli (gerçek involüt profil). Eksen Z, Z=0..b."""
    g = cq.Workplane("XY").polyline(_involute_profile(float(m), int(z))).close().extrude(float(b))
    if delik:
        g = g.faces(">Z").workplane().hole(float(delik))
    return g


def gt2_kasnak(z=20, b=6.0, delik=5.0, flans=True) -> cq.Workplane:
    """GT2 kasnak (2 mm hatve). Dişler basitleştirilmiş, hatve çapı doğru. Eksen Z, göbek Z=0..8, dişli kısım üstte."""
    pd = 2.0 * z / math.pi
    od = pd - 0.508
    hub = cq.Workplane("XY").circle(max(od, 10) / 2 + 1).extrude(8)
    teeth = cq.Workplane("XY").workplane(offset=8 + (1 if flans else 0)).polygon(int(z), od).extrude(b)
    out = hub.union(teeth)
    if flans:
        f1 = cq.Workplane("XY").workplane(offset=8).circle(od / 2 + 1.5).extrude(1)
        f2 = cq.Workplane("XY").workplane(offset=9 + b).circle(od / 2 + 1.5).extrude(1)
        out = out.union(f1).union(f2)
    if delik:
        out = out.faces(">Z").workplane().hole(float(delik))
    return out


def sigma_profil(seri=20, L=100.0) -> cq.Workplane:
    """Alüminyum sigma (T-kanallı) profil, kesit XY'de ortalı, Z=0..L. seri: 20/30/40/45."""
    a = float(seri)
    slot = {20: 6.2, 30: 8.2, 40: 8.2, 45: 10.2}.get(int(seri), a * 0.2)
    depth = a * 0.3
    sk = cq.Workplane("XY").rect(a, a).extrude(L)
    for ang in (0, 90, 180, 270):
        cut = (cq.Workplane("XY").center(a / 2 - depth / 2 + 0.01, 0).rect(depth, slot).extrude(L)
               .rotate((0, 0, 0), (0, 0, 1), ang))
        under = (cq.Workplane("XY").center(a / 2 - depth * 0.62, 0).rect(depth * 0.5, slot * 1.9).extrude(L)
                 .rotate((0, 0, 0), (0, 0, 1), ang))
        sk = sk.cut(cut).cut(under)
    sk = sk.faces(">Z").workplane().hole(a * 0.25)
    return guvenli_radyus(sk, "|Z", a * 0.04)


def kutu_profil(a=40.0, b=40.0, t=2.0, L=500.0, r=None) -> cq.Workplane:
    """Dikdörtgen kutu profil, kesit XY'de ortalı, Z=0..L."""
    o = cq.Workplane("XY").rect(a, b).extrude(L)
    o = guvenli_radyus(o, "|Z", r if r is not None else t * 1.5)
    i = cq.Workplane("XY").rect(a - 2 * t, b - 2 * t).extrude(L)
    i = guvenli_radyus(i, "|Z", max(0.2, (r if r is not None else t * 1.5) - t))
    return o.cut(i)


def boru(D=30.0, t=2.0, L=100.0) -> cq.Workplane:
    return cq.Workplane("XY").circle(D / 2).circle(D / 2 - t).extrude(L)


def mil(d=8.0, L=100.0, pah=0.5) -> cq.Workplane:
    return guvenli_pah(cq.Workplane("XY").circle(d / 2).extrude(L), "%CIRCLE", pah)


def lama(g=40.0, t=5.0, L=200.0) -> cq.Workplane:
    """Lama/plaka: X boyunca L, Y genişlik g, Z kalınlık t; alt yüz Z=0, ortalı."""
    return cq.Workplane("XY").box(L, g, t, centered=(True, True, False))


# ------------------------------------------------------------------ sınırları açık yazılan basit gövdeler (küçük modeller için)
def blok(x0, x1, y0, y1=None, z0=None, z1=None) -> cq.Workplane:
    """Köşe koordinatlarıyla dikdörtgen blok. Küçük model bazen blok(en, boy, yükseklik) yazar: X/Y'de ortalı, altı Z=0 sayılır."""
    if isinstance(y1, (tuple, list)) and len(y1) == 6:
        x0, x1, y0, y1, z0, z1 = y1
    elif z1 is None:
        yer = y1 if isinstance(y1, (tuple, list)) and len(y1) == 3 else (0, 0, 0)
        x0, x1, y0, y1, z0, z1 = yer[0] - x0 / 2, yer[0] + x0 / 2, yer[1] - x1 / 2, yer[1] + x1 / 2, yer[2], yer[2] + y0
    (x0, x1), (y0, y1), (z0, z1) = sorted((x0, x1)), sorted((y0, y1)), sorted((z0, z1))
    return cq.Workplane("XY").box(x1 - x0, y1 - y0, z1 - z0, centered=False).translate((x0, y0, z0))


def silindir(cap, a0, a1, yer=(0, 0), eksen="Z") -> cq.Workplane:
    """`eksen` boyunca a0..a1 arası silindir. yer: öteki iki koordinat (Z için x,y; X için y,z; Y için x,z)."""
    a0, a1 = sorted((float(a0), float(a1)))
    u, v = float(yer[0]), float(yer[1])
    p, d = {"X": ((a0, u, v), (1, 0, 0)), "Y": ((u, a0, v), (0, 1, 0)), "Z": ((u, v, a0), (0, 0, 1))}[str(eksen).upper()[-1]]
    return cq.Workplane().add(cq.Solid.makeCylinder(float(cap) / 2, a1 - a0, cq.Vector(*p), cq.Vector(*d)))


def u_braket(x=80.0, y=40.0, z=80.0, t=5.0) -> cq.Workplane:
    """U braket: altta plaka (Z=0..t), X'in iki ucunda t kalınlığında dik kollar; iki kolun arası boş."""
    x, y, z, t = float(x), float(y), float(z), float(t)
    return (blok(-x / 2, x / 2, -y / 2, y / 2, 0, t).union(blok(-x / 2, -x / 2 + t, -y / 2, y / 2, 0, z))
            .union(blok(x / 2 - t, x / 2, -y / 2, y / 2, 0, z)))


def l_braket(x=60.0, y=40.0, z=60.0, t=5.0) -> cq.Workplane:
    """L braket: altta plaka (Z=0..t), +X ucunda dik kol."""
    x, y, z, t = float(x), float(y), float(z), float(t)
    return blok(-x / 2, x / 2, -y / 2, y / 2, 0, t).union(blok(x / 2 - t, x / 2, -y / 2, y / 2, 0, z))


def acik_kutu(x=100.0, y=70.0, z=40.0, t=3.0, kule=8.0) -> cq.Workplane:
    """Üstü açık kutu gövde: taban ve duvarlar t kalınlığında, dört iç köşede kapak vidası için kare kule."""
    x, y, z, t = float(x), float(y), float(z), float(t)
    g = blok(-x / 2, x / 2, -y / 2, y / 2, 0, z).cut(blok(-x / 2 + t, x / 2 - t, -y / 2 + t, y / 2 - t, t, z + 1))
    for i in (-1, 1) if kule else ():
        for j in (-1, 1):
            g = g.union(blok(i * x / 2, i * (x / 2 - t - kule), j * y / 2, j * (y / 2 - t - kule), 0, z))
    return g


def kirp(sekil, x, y, z) -> cq.Workplane:
    """Parçanın dış ölçü kutusundan (X/Y ortalı, Z=0..z) taşan yerlerini keser."""
    return sekil.intersect(blok(-x / 2, x / 2, -y / 2, y / 2, 0, z))


def kademeli(kademe) -> cq.Workplane:
    """Alttan üste [çap, boy] kademeleriyle dönel gövde: [[40, 50], [5, 15]] = Ø40x50 gövde ve ucunda Ø5x15 mil."""
    z, out = 0.0, None
    for cap, boy in kademe:
        s = silindir(cap, z, z + float(boy))
        out = s if out is None else out.union(s)
        z += float(boy)
    return out


def cevrede(sekil, n) -> cq.Workplane:
    """Şekli Z ekseni etrafında n kez eşit aralıkla çoğaltır ve birleştirir."""
    out = sekil
    for k in range(1, int(n)):
        out = out.union(sekil.rotate((0, 0, 0), (0, 0, 1), 360.0 * k / int(n)))
    return out


def pervane(cap=100.0, boy=12.0, gobek=20.0, n=5, aci=30.0, kalinlik=2.0) -> cq.Workplane:
    """Eğik kanatlı pervane: göbek Z=0..boy, kanatlar göbekten Ø cap'a kadar, ekseni Z. Göbek deliği yok."""
    cap, boy, gobek = float(cap), float(boy), float(gobek)
    a = math.radians(max(5.0, min(80.0, abs(float(aci)))))
    t = min(float(kalinlik), boy * 0.4)
    gen = min((boy - t * math.cos(a)) / math.sin(a), math.pi * gobek / int(n) / math.cos(a) * 0.9, cap * 0.3)
    r0 = gobek * 0.25
    k = (cq.Workplane("XY").box(cap / 2 - r0 + 2, max(gen, t), t, centered=(False, True, True))
         .rotate((0, 0, 0), (1, 0, 0), math.degrees(a)).translate((r0, 0, boy / 2)))
    k = k.intersect(silindir(cap, 0, boy))
    return cevrede(k, n).union(silindir(gobek, 0, boy))


_renk = renk
COTS_DIR = None  # çalıştırıcı ayarlar: hazır STEP'lerin klasörü (kullanıcının ekledikleri + araştırmada indirilenler)


def hazir_parca(dosya: str) -> cq.Workplane:
    """Kullanıcının eklediği ya da araştırmada indirilen parça STEP'i (yalnız proje klasöründeki cots_step içinden)."""
    from pathlib import Path
    if COTS_DIR is None:
        raise FileNotFoundError("Hazır parça klasörü yok")
    name = Path(str(dosya)).name
    p = Path(COTS_DIR) / name
    if p.suffix.lower() not in (".step", ".stp") or not p.is_file():
        have = ", ".join(sorted(x.name for x in Path(COTS_DIR).glob("*.st*p"))) or "yok"
        raise FileNotFoundError(f"Hazır parça bulunamadı: {name} (mevcut: {have}). Listede olmayan parçayı "
                                "cadquery ile kendin modelle")
    return cq.importers.importStep(str(p))


def eklenen(dosya: str) -> cq.Workplane:
    """Kullanıcının STEP parçası, dış kutusu X/Y'de ortalı ve alt yüzü Z=0 olacak şekilde taşınmış."""
    g = hazir_parca(dosya)
    b = cq.Compound.makeCompound(g.vals()).BoundingBox()
    return g.translate((-(b.xmin + b.xmax) / 2, -(b.ymin + b.ymax) / 2, -b.zmin))


def boy_degistir(sekil, eksen: str = "Z", kesit: float = 0.0, fark: float = 0.0) -> cq.Workplane:
    """Hazır parçanın boyunu özelliklerini bozmadan değiştirir: `eksen` üzerinde `kesit` konumundan ikiye ayırır,
    üst yarıyı `fark` kadar öteler, araya aynı kesiti uzatır (fark > 0) ya da aradaki dilimi çıkarır (fark < 0).
    Kesit, parçanın sabit kesitli bir bölgesinden geçmeli (delik, diş ya da kademe ortasından değil)."""
    from OCP.BRepPrimAPI import BRepPrimAPI_MakePrism
    from OCP.gp import gp_Vec
    shp = sekil.val() if isinstance(sekil, cq.Workplane) and sekil.size() == 1 else (
        cq.Compound.makeCompound(sekil.vals()) if isinstance(sekil, cq.Workplane) else sekil)
    if abs(fark) < 1e-9:
        return cq.Workplane().add(shp)
    k = "XYZ".index(str(eksen).upper())
    bb = shp.BoundingBox()
    lo, hi = [bb.xmin, bb.ymin, bb.zmin], [bb.xmax, bb.ymax, bb.zmax]
    ust0 = kesit - min(0.0, fark)  # kısaltmada [kesit, kesit + |fark|] dilimi atılır
    if not (lo[k] < kesit < hi[k] and ust0 < hi[k]):
        raise ValueError(f"boy_degistir: kesit {kesit:g} (fark {fark:g}) parçanın {eksen} aralığında değil "
                         f"[{lo[k]:.2f}, {hi[k]:.2f}]")

    def dilim(a, b):
        p0, d = [v - 1 for v in lo], [hi[i] - lo[i] + 2 for i in range(3)]
        p0[k], d[k] = a, b - a
        return shp.intersect(cq.Solid.makeBox(*d, cq.Vector(*p0)))
    vec = [0.0, 0.0, 0.0]
    vec[k] = fark
    alt, ust = dilim(lo[k] - 1, kesit), dilim(ust0, hi[k] + 1).moved(cq.Location(cq.Vector(*vec)))
    parcalar = [ust]
    if fark > 0:
        yuzler = [f for f in alt.Faces() if f.geomType() == "PLANE" and abs(getattr(f.normalAt(), "xyz"[k])) > 0.999
                  and abs(getattr(f.Center(), "xyz"[k]) - kesit) < 1e-6]
        if not yuzler:
            raise ValueError("boy_degistir: kesitte düz yüz bulunamadı; başka bir kesit konumu seç")
        parcalar = [cq.Shape.cast(BRepPrimAPI_MakePrism(f.wrapped, gp_Vec(*vec)).Shape()) for f in yuzler] + parcalar
    return cq.Workplane().add(alt.fuse(*parcalar).clean())


# ------------------------------------------------------------------ montaj
def konum(yer=(0, 0, 0), don=(0, 0, 0)) -> cq.Location:
    """Önce X, sonra Y, sonra Z ekseni etrafında döndür (sabit eksenler, derece), sonra öteleme."""
    x, y, z = (list(yer) + [0, 0, 0])[:3]
    rx, ry, rz = (list(don) + [0, 0, 0])[:3]
    L = cq.Location(cq.Vector(float(x), float(y), float(z)))
    for axis, ang in (((0, 0, 1), rz), ((0, 1, 0), ry), ((1, 0, 0), rx)):
        if ang:
            L = L * cq.Location(cq.Vector(0, 0, 0), cq.Vector(*axis), float(ang))
    return L


from nf_kur import Kurucu  # noqa: E402


class Montaj(Kurucu):
    """Parçaları toplar. Aynı `ad` ile tekrar eklenen parça, ilk eklenen geometrinin kopyasıdır (sekil verilmezse).

    m = nf.Montaj("Masaüstü robot kol")
    m.ekle("P01_taban", taban(), renk="govde", malzeme="PETG-CF", yer=(0, 0, 0))
    m.ekle("B11_din912_M3x10", nf.civata_din912(3, 10), renk="celik", kategori="baglanti", yer=(10, 0, 8))
    m.ekle("B11_din912_M3x10", yer=(-10, 0, 8))          # kopya
    m.izin("B11_din912_M3x10", "P01_taban")             # bilerek iç içe (cıvata deliğinde) -> çakışma sayılmaz
    """

    # ekle() için yaygın başka yazımlar -> asıl ad (model farklı ad kullansa da program çalışsın)
    ES_AD = {"konum": "yer", "pozisyon": "yer", "pos": "yer", "position": "yer", "location": "loc", "nokta": "yer",
             "rotasyon": "don", "rot": "don", "rotation": "don", "aci": "don", "name": "ad", "isim": "ad",
             "shape": "sekil", "parca": "sekil", "geometri": "sekil", "obj": "sekil", "color": "renk",
             "material": "malzeme", "category": "kategori", "note": "not_", "aciklama": "not_"}

    def __init__(self, ad: str = "Montaj", *_, **__):
        self.ad = str(ad)
        self.parcalar: dict[str, dict] = {}
        self.sira: list[str] = []
        self.izinler: set[frozenset] = set()
        self.baglar: set[frozenset] = set()

    @staticmethod
    def _ad(x) -> str:
        """'A1_P02_civata#3' (3. kopya) -> 'A1_P02_civata'."""
        return str(x).split("#")[0].strip()

    def ekle(self, ad: str = "", sekil=None, renk="celik", malzeme: str = "", yer=(0, 0, 0), don=(0, 0, 0),
             kategori: str = "", loc: cq.Location | None = None, not_: str = "", **ek):
        for k, v in ek.items():
            a = self.ES_AD.get(k)
            if a is None:
                raise TypeError(f"ekle() '{k}' parametresini bilmiyor")
            if a == "ad":
                ad = v
            elif a == "sekil":
                sekil = v
            elif a == "renk":
                renk = v
            elif a == "malzeme":
                malzeme = v
            elif a == "kategori":
                kategori = v
            elif a == "not_":
                not_ = v
            elif a == "don":
                don = v
            elif isinstance(v, cq.Location):
                loc = v
            else:
                yer = v
        if isinstance(yer, cq.Location):
            loc = yer
        elif isinstance(yer, cq.Vector):
            yer = yer.toTuple()
        ad = self._ad(ad)
        L = loc if loc is not None else konum(yer, don)
        p = self.parcalar.get(ad)
        if p is None:
            if sekil is None:
                raise ValueError(f"'{ad}' ilk kez ekleniyor ama sekil verilmedi (kayıtlı parçalar: "
                                 f"{', '.join(self.sira) or 'yok'})")
            p = {"ad": ad, "sekil": sekil, "renk": _renk(renk), "malzeme": malzeme,
                 "kategori": kategori, "konumlar": [], "not": not_}
            self.parcalar[ad] = p
            self.sira.append(ad)
        p["konumlar"].append(L)
        return self

    def kopya(self, ad: str, yer=(0, 0, 0), don=(0, 0, 0)):
        return self.ekle(ad, None, yer=yer, don=don)

    def _cift(self, args) -> frozenset:
        """Argümanlardaki parça adları (kayıtlı olanlar öncelikli); 'Concentric', 'eksen=Z' gibi ekler yok sayılır."""
        adlar = [self._ad(x) for x in args if isinstance(x, str)]
        kayitli = list(dict.fromkeys(x for x in adlar if x in self.parcalar))
        return frozenset(kayitli[:2] if len(kayitli) >= 2 else adlar[:2])

    def izin(self, a: str, b: str = "", *ek, **_):
        """a ile b'nin iç içe geçmesi bilerek (cıvata-delik, mil-rulman pres geçme): çakışma denetimi atlar."""
        c = self._cift((a, b, *ek))
        self.izinler.add(c)
        self.baglar.add(c)
        return self

    def bagla(self, a: str, b: str = "", *ek, **_):
        """a ve b mekanik olarak bağlı (dokunmasalar da, ör. kayışla): kopuk parça denetiminde birlikte sayılır.
        Mate değildir, parçayı taşımaz: konumu `yer`/`don` belirler. Fazladan mate bilgisi (tür, eksen) yok sayılır."""
        self.baglar.add(self._cift((a, b, *ek)))
        return self


from nf_mek import (  # noqa: E402  (nf_mek bu dosyayı kullanır: en sonda)
    bilezik, catal, cene, civata_havsa, civata_iso4017, delikli_blok, disli_gobek, kama, kaplin, kasnak, kayis, kol, kulp, plakali_kulp, makara,
    mentese_yaprak, motor, motor_ayagi, segman, tambur, tekerlek, tutamak, vidali_mil, yan_plaka, yatak_blok, yatak_duvar, yatak_flans)
