"""Hazır mekanizma parçaları ve ek standart parçalar: ölçüsü değişebilen, delikleri ve boşlukları hazır biçimler.

Hepsi yerel koordinatta: X/Y'de ortalı, alt yüzü Z=0, dönel parçanın ekseni Z. Kendi tasarımımızdır; standart parçaların
ölçüleri ISO/DIN tablolarındandır. backend/.../mechanisms.py bunları bağlantılarıyla birlikte montaja yazar.
"""
import math

import cadquery as cq

BOSLUK = 0.2  # dönen/kayan yüzeylerde çapta boşluk


def _nf():
    import nf_cad
    return nf_cad


def _delik(g, cap, z0, z1, yer=(0, 0), eksen="Z"):
    return g.cut(_nf().silindir(cap, z0, z1, yer=yer, eksen=eksen))


# ------------------------------------------------------------------ yatak, tekerlek, mil çevresi
def yatak_duvar(t, y, z, yuvalar, r=0.0):
    """Dik yatak duvarı, kalınlığı X. yuvalar: [[y, z, delik çapı], ...] X boyunca geçen yuvalar. Üst köşeleri yuvarlak."""
    nf = _nf()
    g = nf.blok(-t / 2, t / 2, -y / 2, y / 2, 0, z)
    r = r or min(y * 0.3, z * 0.3, 12)
    g = nf.guvenli_radyus(g, "|X and >Z", r)
    for yy, zz, cap in yuvalar:
        g = _delik(g, cap, -t, t, yer=(yy, zz), eksen="X")
    return nf.guvenli_pah(g, "%CIRCLE", 0.4)


def yatak_blok(t, y, z, h, cap):
    """Ayaklı yatak bloğu: geniş ayak + yuvarlak gövde, mil ekseni X, eksen yüksekliği h."""
    nf = _nf()
    ayak = min(8.0, max(3.0, h * 0.35))
    g = nf.blok(-t / 2, t / 2, -y / 2, y / 2, 0, ayak)
    d = 2 * (z - h)
    g = g.union(nf.blok(-t / 2, t / 2, -d / 2, d / 2, 0, h)).union(nf.silindir(d, -t / 2, t / 2, yer=(0, h), eksen="X"))
    return nf.guvenli_pah(_delik(g, cap, -t, t, yer=(0, h), eksen="X"), "%CIRCLE", 0.3)


def tekerlek(cap, en, mil, kol=5):
    """Lastikli görünümlü tekerlek: jant, göbek ve kollar arası boşaltmalar; ortada mil deliği."""
    nf = _nf()
    g = nf.guvenli_radyus(nf.silindir(cap, 0, en), "%CIRCLE", min(en * 0.18, cap * 0.05))
    gob, ic = max(mil * 2, mil + 6), cap * 0.74
    if ic - gob > 8:
        cep = nf.silindir(ic, 0, en * 0.22).cut(nf.silindir(gob, 0, en))
        g = g.cut(cep).cut(cep.translate((0, 0, en * 0.78)))
        dk, r = (ic - gob) / 2 * 0.62, (ic + gob) / 4
        if dk * kol < 2 * math.pi * r * 0.8:
            for k in range(kol):
                a = 2 * math.pi * k / kol
                g = _delik(g, dk, -1, en + 1, yer=(r * math.cos(a), r * math.sin(a)))
    return _delik(g, mil, -1, en + 1)


def makara(cap, en, mil, govde=0.0):
    """Flanşlı makara; ortada mil deliği."""
    f = max(2.0, min(5.0, en * 0.1))
    g = _nf().kademeli([[cap, f], [govde or cap * 0.6, en - 2 * f], [cap, f]])
    return _delik(g, mil, -1, en + 1)


def tambur(cap, en, mil):
    return _delik(_nf().guvenli_pah(_nf().silindir(cap, 0, en), "%CIRCLE", min(1.0, cap * 0.03)), mil, -1, en + 1)


def kasnak(cap, en, mil):
    """Düz kayış kasnağı: iki yanı flanşlı, kayış yüzü Ø cap; toplam en."""
    f = min(1.5, en * 0.12)
    g = _nf().kademeli([[cap + 4, f], [cap, en - 2 * f], [cap + 4, f]])
    gob, ic = max(2 * mil, mil + 6), cap - 8
    if ic - gob > 8:
        cep = _nf().silindir(ic, 0, en * 0.25).cut(_nf().silindir(gob, 0, en))
        g = g.cut(cep).cut(cep.translate((0, 0, en * 0.75)))
    return _delik(g, mil, -1, en + 1)


def kayis(c, cap1, cap2, en, kalinlik=2.0):
    """İki kasnağı saran kapalı kayış: kasnaklar X ekseninde c aralıkla, 1. kasnak -X'te. Kutusu ortalı."""
    def dis(e):
        r1, r2 = cap1 / 2 + e, cap2 / 2 + e
        a = math.asin((r1 - r2) / c)
        s, k = math.sin(a), math.cos(a)
        ust = [(r1 * s, r1 * k), (c + r2 * s, r2 * k)]
        w = cq.Workplane("XY").moveTo(*ust[0]).lineTo(*ust[1]).threePointArc((c + r2, 0), (ust[1][0], -ust[1][1]))
        return w.lineTo(ust[0][0], -ust[0][1]).threePointArc((-r1, 0), ust[0]).close().extrude(en)
    g = dis(kalinlik).cut(dis(0.0))
    return g.translate((-(c + cap2 / 2 - cap1 / 2) / 2, 0, 0))


def disli_gobek(m, z, en, mil, faz=0.0):
    """Göbek delikli düz dişli; faz: ilk dişin X ekseninden açısı (kavramada ayarlanır). Diş payı 0,1 m boşlukludur."""
    nf = _nf()
    g = nf.disli(m, z, en)
    if faz:
        g = g.rotate((0, 0, 0), (0, 0, 1), faz)
    dip = m * (z - 2.5)
    gob = max(2 * mil, mil + 6)
    if dip - gob > 16:
        cep = nf.silindir(dip - 4, 0, en * 0.25).cut(nf.silindir(gob, 0, en))
        g = g.cut(cep).cut(cep.translate((0, 0, en * 0.75)))
    return _delik(g, mil, -1, en + 1)


def yatak_flans(cap, boy, mil, taban=0.0):
    """Düz yüze vidalanan flanşlı yatak: kare ayak (Z=0) + boru gövde; mil ekseni Z."""
    nf = _nf()
    a = taban or max(cap + 16, 30)
    g = nf.guvenli_radyus(nf.blok(-a / 2, a / 2, -a / 2, a / 2, 0, 5), "|Z", 4).union(nf.silindir(cap, 0, boy))
    return _delik(g, mil, -1, boy + 1)


# ------------------------------------------------------------------ menteşe, mafsal
def mentese_yaprak(en, boy, pim, kalinlik=2.5, bogum=5, cift=True):
    """Menteşe yaprağı: X boyunca `en`, pim ekseni X yönünde, +Y ucunda, Z = pim merkezi. cift: 1-3-5. boğumlar, değilse 2-4.
    Kutusu Y'de ortalı; pim ekseni Y = boy/2 + dış yarıçap, Z = dış yarıçap."""
    nf = _nf()
    dis = pim + 4
    r, y0 = dis / 2, -boy / 2
    g = nf.blok(-en / 2, en / 2, y0, boy / 2, 0, kalinlik)
    w = en / bogum
    for k in range(bogum):
        if (k % 2 == 0) == cift:
            x0, x1 = -en / 2 + k * w + 0.15, -en / 2 + (k + 1) * w - 0.15
            g = g.union(nf.silindir(dis, x0, x1, yer=(boy / 2 + r, r), eksen="X")).union(nf.blok(x0, x1, boy / 2 - 1, boy / 2 + r, 0, kalinlik))
        else:
            x0, x1 = -en / 2 + k * w - 0.15, -en / 2 + (k + 1) * w + 0.15
            g = g.cut(nf.silindir(dis + 0.6, x0, x1, yer=(boy / 2 + r, r), eksen="X"))
    return _delik(g, pim + BOSLUK, -en, en, yer=(boy / 2 + r, r), eksen="X")


def catal(ic, y, h, t, pim, taban=6.0):
    """Mafsal çatalı: altta plaka, iki yanda yuvarlak uçlu kulak; pim ekseni X, yüksekliği h, kulak arası ic."""
    nf = _nf()
    x = ic + 2 * t
    d = max(2.2 * pim, pim + 8)
    g = nf.blok(-x / 2, x / 2, -y / 2, y / 2, 0, taban)
    for s in (-1, 1):
        a, b = s * ic / 2, s * x / 2
        g = g.union(nf.blok(a, b, -d / 2, d / 2, 0, h)).union(nf.silindir(d, a, b, yer=(0, h), eksen="X"))
    return _delik(g, pim + BOSLUK, -x, x, yer=(0, h), eksen="X")


def kol(boy, en, kalinlik, delik, uc=0.0):
    """Düz kol: iki ucu yuvarlak, iki ucunda göz deliği (merkezler arası boy, X ekseninde), kalınlığı Z."""
    nf = _nf()
    g = nf.blok(-boy / 2, boy / 2, -en / 2, en / 2, 0, kalinlik)
    for s in (-1, 1):
        g = g.union(nf.silindir(en, 0, kalinlik, yer=(s * boy / 2, 0)))
    ic = boy - en - 8
    if ic > 12 and en > 14:
        yarik = nf.blok(-ic / 2, ic / 2, -en * 0.18, en * 0.18, -1, kalinlik + 1)
        g = g.cut(nf.guvenli_radyus(yarik, "|Z", en * 0.17))
    return _delik(_delik(g, delik + BOSLUK, -1, kalinlik + 1, yer=(-boy / 2, 0)), (uc or delik) + BOSLUK, -1, kalinlik + 1, yer=(boy / 2, 0))


# ------------------------------------------------------------------ doğrusal hareket
def delikli_blok(x, y, z, delikler, yariklar=()):
    """X boyunca geçen delikleri olan blok: [[y, z, çap], ...]; kenarları pahlı."""
    nf = _nf()
    g = nf.guvenli_pah(nf.blok(-x / 2, x / 2, -y / 2, y / 2, 0, z), "|X and >Z", min(3, y * 0.05, z * 0.1))
    for yy, zz, cap in delikler:
        g = _delik(g, cap, -x, x, yer=(yy, zz), eksen="X")
    return g


def cene(x, y, z, delikler=(), agiz=1):
    """Mengene çenesi: X kalınlık, ağız yüzünde (agiz=+1: +X) yatay tırtıklar; istenirse X boyunca delikler."""
    nf = _nf()
    g = delikli_blok(x, y, z, delikler)
    for k in range(3):
        zz = z - 4 - k * 4
        if zz > z * 0.55:
            g = g.cut(nf.blok(agiz * x / 2 - 0.8, agiz * x / 2 + 0.8, -y, y, zz - 0.6, zz + 0.6))
    return g


def vidali_mil(cap, boy, bas_cap=0.0, bas_boy=0.0, kol_cap=0.0, hatve=0.0):
    """Trapez vidalı mil görünümü: gövde Ø cap, yüzeyde halka dişler; istenirse üst uçta delikli baş (çevirme kolu için)."""
    nf = _nf()
    h = hatve or max(2.0, round(cap * 0.2, 1))
    g = nf.silindir(cap, 0, boy)
    n = min(40, int((boy - 8) / h))
    d = min(cap * 0.08, 0.8)
    adim = (boy - 8) / max(1, n)
    halka = [nf.silindir(cap + 1, 4 + k * adim, 4 + k * adim + adim * 0.45).cut(nf.silindir(cap - 2 * d, 0, boy)).val() for k in range(n)]
    if halka:
        g = cq.Workplane().add(g.val().cut(*halka))
    if bas_cap:
        g = g.union(nf.silindir(bas_cap, boy, boy + bas_boy))
        if kol_cap:
            g = _delik(g, kol_cap + BOSLUK, -bas_cap, bas_cap, yer=(0, boy + bas_boy / 2), eksen="X")
    return g


def tutamak(boy, cap, topuz=0.0):
    """Çevirme çubuğu: iki ucunda topuz, ekseni Z."""
    t = topuz or cap * 1.8
    return _nf().guvenli_pah(_nf().kademeli([[t, t * 0.7], [cap, boy - 1.4 * t], [t, t * 0.7]]), "%CIRCLE", cap * 0.12)


def yan_plaka(x, y, z, delikler=()):
    """Konveyör yan plakası: uzunluk X, kalınlık Y, uçları yuvarlak; Y boyunca delikler [[x, z, çap], ...]."""
    nf = _nf()
    g = nf.guvenli_radyus(nf.blok(-x / 2, x / 2, -y / 2, y / 2, 0, z), "|Y", z * 0.45)
    for xx, zz, cap in delikler:
        g = _delik(g, cap, -y, y, yer=(xx, zz), eksen="Y")
    return g


# ------------------------------------------------------------------ ek standart parçalar
_ALTI = {3: (5.5, 2), 4: (7, 2.8), 5: (8, 3.5), 6: (10, 4), 8: (13, 5.3), 10: (16, 6.4), 12: (18, 7.5), 16: (24, 10), 20: (30, 12.5)}
_SEGMAN = {4: (0.4, 8.8), 5: (0.6, 10.7), 6: (0.7, 12.2), 8: (0.8, 15.2), 10: (1.0, 17.6), 12: (1.0, 19.6), 15: (1.0, 22.6), 16: (1.0, 24.4),
           20: (1.2, 29), 25: (1.2, 34.8), 30: (1.5, 41)}
_KAMA = ((8, 2, 2), (10, 3, 3), (12, 4, 4), (17, 5, 5), (22, 6, 6), (30, 8, 7), (38, 10, 8), (44, 12, 8), (50, 14, 9))
_BILEZIK = {3: (7, 5), 4: (8, 5), 5: (10, 6), 6: (12, 8), 8: (16, 8), 10: (20, 10), 12: (22, 12), 15: (25, 12), 16: (28, 12), 20: (32, 14), 25: (40, 16)}


def _yakin(tablo, d):
    return min(tablo, key=lambda k: abs(k - d))


def civata_iso4017(M=6, L=20):
    """Altıköşe başlı cıvata. Baş Z=0..k, gövde aşağı -L'ye."""
    nf = _nf()
    d = nf._m(M)
    s, k = _ALTI[_yakin(_ALTI, d)]
    bas = cq.Workplane("XY").polygon(6, s / math.cos(math.pi / 6)).extrude(k)
    return bas.union(nf.guvenli_pah(cq.Workplane("XY").circle(d / 2).extrude(-float(L)), "<Z", d * 0.1))


def civata_havsa(M=4, L=12):
    """Havşa başlı imbus cıvata (ISO 10642). Başın üstü Z=0, gövde -L'ye."""
    d = _nf()._m(M)
    k = d * 0.6
    g = cq.Workplane("XY").workplane(offset=-k).circle(d / 2).workplane(offset=k).circle(d).loft()
    return g.union(cq.Workplane("XY").circle(d / 2).extrude(-float(L))).cut(
        cq.Workplane("XY").polygon(6, d * 0.72).extrude(-k * 0.8))


def segman(mil=10):
    """Mil segmanı (DIN 471), eksen Z, Z=0..s."""
    d = _yakin(_SEGMAN, mil)
    s, dis = _SEGMAN[d]
    g = cq.Workplane("XY").circle(dis / 2).circle(d / 2).extrude(s)
    return g.cut(_nf().blok(-d * 0.18, d * 0.18, -dis, 0, -1, s + 1))


def kama(mil=20, L=20):
    """Paralel kama (DIN 6885 A), boy X, ortalı, Z=0..h."""
    _d, b, h = next((k for k in _KAMA if mil <= k[0]), _KAMA[-1])
    return _nf().guvenli_radyus(cq.Workplane("XY").box(L, b, h, centered=(True, True, False)), "|Z", b * 0.49)


def bilezik(mil=8):
    """Ayar bileziği (DIN 705): mile setskurla tutunur; eksen Z."""
    d = _yakin(_BILEZIK, mil)
    dis, b = _BILEZIK[d]
    g = _delik(_nf().guvenli_pah(_nf().silindir(dis, 0, b), "%CIRCLE", 0.4), mil, -1, b + 1)
    return _delik(g, max(1.6, d * 0.25), 0, dis, yer=(0, b / 2), eksen="X")


def kaplin(d1=5, d2=8, cap=0.0, boy=0.0):
    """Esnek mil kaplini: iki ucunda farklı delik, ortada yarıklar; eksen Z."""
    nf = _nf()
    cap, boy = cap or max(18.0, 2.2 * max(d1, d2)), boy or 25.0
    g = nf.guvenli_pah(nf.silindir(cap, 0, boy), "%CIRCLE", 0.6)
    g = _delik(_delik(g, d1, -1, boy / 2), d2, boy / 2, boy + 1)
    for k in range(3):
        z = boy / 2 + (k - 1) * 3
        s = 1 if k % 2 else -1
        g = g.cut(nf.blok(-cap, cap, s * cap * 0.2, s * cap, z - 0.5, z + 0.5))
    return g


def plakali_kulp(x, y, z):
    """Tam x*y*z kutusunu dolduran kulp: vidalanan taban plakası, iki ayak, üstte tutamak çubuğu."""
    nf = _nf()
    if y > x:
        return plakali_kulp(y, x, z).rotate((0, 0, 0), (0, 0, 1), 90)
    t, c = max(2.0, z * 0.18), max(2.0, min(y * 0.6, z * 0.3))
    g = nf.guvenli_radyus(nf.blok(-x / 2, x / 2, -y / 2, y / 2, 0, t), "|Z", min(x, y) * 0.2)
    for s in (-1, 1):
        g = g.union(nf.silindir(c, 0, z - c / 2, yer=(s * (x / 2 - c / 2), 0)))
        g = g.union(cq.Workplane("XY").sphere(c / 2).translate((s * (x / 2 - c / 2), 0, z - c / 2)))
    return g.union(nf.silindir(c, -x / 2 + c / 2, x / 2 - c / 2, yer=(0, z - c / 2), eksen="X"))


def kulp(boy, h, cap=8.0, taban=14.0):
    """Köprü kulp: iki ayak ve üstte yuvarlak çubuk; ayaklar arası boy X, alt yüz Z=0."""
    nf = _nf()
    g = nf.silindir(cap, -boy / 2 - cap / 2, boy / 2 + cap / 2, yer=(0, h - cap / 2), eksen="X")
    for s in (-1, 1):
        g = g.union(nf.silindir(cap, 0, h - cap / 2, yer=(s * boy / 2, 0))).union(nf.silindir(taban, 0, 3, yer=(s * boy / 2, 0)))
    return g


# ------------------------------------------------------------------ motor ve ayağı
def motor(en, boy, mil, mil_boy, kare=False):
    """Motor gövdesi (Z=0..boy) ve milinin (boy..boy+mil_boy) sade hali; bağlantı vidalarını montaj programı açar."""
    nf = _nf()
    if kare:
        g = nf.guvenli_pah(nf.blok(-en / 2, en / 2, -en / 2, en / 2, 0, boy), "|Z", en * 0.08)
        if boy > 24:  # sac paket: kapaklar arası hafif içeride
            g = g.cut(nf.blok(-en, en, -en, en, 9, boy - 9).cut(
                nf.guvenli_pah(nf.blok(-en / 2 + 0.6, en / 2 - 0.6, -en / 2 + 0.6, en / 2 - 0.6, 0, boy), "|Z", en * 0.1)))
    else:
        g = nf.guvenli_pah(nf.silindir(en, 0, boy), "<Z", min(2, en * 0.05))
        if boy > 24:
            g = g.cut(nf.silindir(en + 2, 8, 9).cut(nf.silindir(en - 1.2, 0, boy))).cut(
                nf.silindir(en + 2, boy - 9, boy - 8).cut(nf.silindir(en - 1.2, 0, boy)))
    return g.union(nf.guvenli_pah(nf.silindir(mil, boy, boy + mil_boy), ">Z", mil * 0.08))


def motor_ayagi(x, y, h, t, delik):
    """L motor ayağı: tabana basan ayak (Z=0..t) ve +X ucunda dik yüz (Y boyunca y); milin geçtiği delik yüksekliği h, yanlarda destek kaburgası."""
    nf = _nf()
    z = h + y / 2
    g = nf.blok(-x / 2, x / 2, -y / 2, y / 2, 0, t).union(nf.guvenli_radyus(nf.blok(x / 2 - t, x / 2, -y / 2, y / 2, 0, z), "|X and >Z", y * 0.2))
    return _delik(g, delik, x / 2 - t - 1, x / 2 + 1, yer=(0, h), eksen="X")
