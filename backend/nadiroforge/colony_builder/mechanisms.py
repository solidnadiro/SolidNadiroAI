"""Hazır mekanizmalar: model yalnız türünü ve ölçüsünü seçer, parçaları ve aralarındaki bağlantıyı program yazar.

Küçük modeller mil-yatak-tekerlek zincirini her seferinde baştan kurarken yön ve ölçü hatası yapıyor. Burada her
mekanizma parametreli bir işlevdir: iskelette tek satır ({"id", "mek", "olcu"}) olan mekanizma `ac()` ile gerçek
parçalara ve bağlantılara açılır. Sonuç yine aynı ölçümden geçer (nf_kur.py): mekanizma da denetimsiz kabul edilmez.

Mekanizmanın yerel çerçevesi: X = mil/hareket ekseni, Z = oturduğu yüzden dışarı. Taşıyan parçaya "alt" ile bağlanır; program
ayakların yerini o yüzde kendisi hesaplar. Birden çok ayak, taşıyan yüzde ayrı kapılar olarak açılır.
"""
from __future__ import annotations

import math
import re

# mil çapı -> rulman (dış çap, genişlik): 60xx / 62x serisi
RULMAN = {3: (10, 4), 4: (13, 5), 5: (16, 5), 6: (19, 6), 8: (22, 7), 10: (26, 8), 12: (28, 8), 15: (32, 9), 17: (35, 10), 20: (42, 12),
          25: (47, 12), 30: (55, 13)}
YON = {"X": (1, 0, 0), "Y": (0, 1, 0), "Z": (0, 0, 1)}


def _v(s: str) -> tuple:
    k = 1 if s[0] != "-" else -1
    return tuple(k * c for c in YON[s[-1]])


def _cross(a, b):
    return (a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0])


def _ad(v) -> str:
    k = max(range(3), key=lambda i: abs(v[i]))
    return ("+" if v[k] > 0 else "-") + "XYZ"[k]


class Mek:
    """Bir mekanizmanın açılımı: parçalar, iç bağlantılar, taşıyan yüzdeki ayaklar ve dışarı açılan kapılar."""

    def __init__(self, mid: str, olcu: dict, hedef: dict | None, kullan: set[str]):
        self.id, self.o, self.hedef, self.kullan = mid, olcu, hedef, kullan
        self.parts, self.cons, self.ayak, self.dis = [], [], [], {}
        self.asili = False
        # taşıyan yüzün mekanizma X ve Y yönündeki boyu (bilinmiyorsa 0)
        self.X, self.Y = (hedef["X"], hedef["Y"]) if hedef else (0.0, 0.0)

    def n(self, ad: str, vars_: float) -> float:
        """Modelin verdiği ölçü; yoksa ya da anlamsızsa varsayılan."""
        m = re.search(r"\d+(?:[.,]\d+)?", str(self.o.get(ad) if self.o.get(ad) is not None else ""))
        x = float(m.group(0).replace(",", ".")) if m else 0.0
        return x if x > 0 else float(vars_)

    def var(self, ad: str, vars_: bool = True) -> bool:
        s = str(self.o.get(ad, "")).strip().lower()
        return vars_ if not s else s not in ("yok", "hayır", "hayir", "false", "0", "no", "none")

    def p(self, ad, hazir, kutu, kapi=None, adet=1, donel=False, malzeme="Çelik", renk="celik", uretim="CNC", gorev=""):
        self.parts.append({"id": f"{self.id}_{ad}", "adet": adet, "gorev": gorev or ad.replace("_", " "), "kutu": [round(float(v), 3) for v in kutu],
                           "kapi": {k: {"yer": [round(float(c), 3) for c in y], "yon": d} for k, (y, d) in (kapi or {}).items()},
                           "malzeme": malzeme, "renk": renk, "uretim": uretim, "kademe": [], "hazir": f"nf.{hazir}",
                           "eksen": "doner" if donel else "", "olcu": "", "mek": self.id})

    def es(self, a, b, hizala=None, ad="takılır"):
        c = {"a": f"{self.id}_{a}", "b": f"{self.id}_{b}", "tip": "es", "ad": ad}
        self.cons.append({**c, "hizala": hizala} if hizala else c)

    def temas(self, a, b):
        self.cons.append({"a": f"{self.id}_{a}", "b": f"{self.id}_{b}", "tip": "temas"})

    def vida(self, a, b, M, adet, aralik, hizala):
        self.cons.append({"a": f"{self.id}_{a}", "b": f"{self.id}_{b}", "tip": "vidali", "M": M, "adet": adet, "aralik": aralik, "hizala": hizala})

    def yatakla(self, parca: str, d: float) -> tuple[float, float]:
        """Mil çapına uygun rulman; standart değilse burç deliği (0, 0)."""
        r = next((RULMAN[k] for k in RULMAN if abs(k - d) < 0.05), None)
        if not r or not self.var("rulman"):
            return 0.0, 0.0
        self.p(parca, f"rulman({d:g}, {r[0]:g}, {r[1]:g})", (r[0], r[0], r[1]), adet=2, donel=True, uretim="standart", gorev=f"rulman {d:g}x{r[0]}x{r[1]}")
        return float(r[0]), float(r[1])

    def motor(self, en, boy, mil, mb, kare=False):
        self.p("motor", f"motor({en:g}, {boy:g}, {mil:g}, {mb:g}, kare={kare})", (en, en, boy + mb), {"yuz": ((0, 0, boy), "+Z"), "mil": ((0, 0, boy + mb), "+Z")},
               donel=True, uretim="hazır", renk="siyah" if kare else "celik", gorev="motor")


# ------------------------------------------------------------------------------------------------ mekanizmalar
def yatakli_mil(m: Mek):
    d = m.n("mil", 10)
    yuk = next((k for k in ("makara", "tambur", "tekerlek", "disli", "kasnak") if k in _tr(m.o.get("yuk"))), "")
    yc, ye = m.n("yuk_cap", max(4 * d, 40)), m.n("yuk_en", 30)
    a = m.n("aralik", ye + 6)
    D, B = m.yatakla("rulman", d)
    t = max(B, 8.0, m.n("duvar", 10))
    if m.X:
        a = min(a, m.X - 2 * t)
        ye = min(ye, a - 2)
    a = max(a, (ye + 2) if yuk else 0)
    yv = D or d + 0.2
    h = max(m.n("yukseklik", 0), (yc / 2 + 5) if yuk else 0, yv / 2 + 8)
    y, z = max(yv + 16, 30), h + yv / 2 + 8
    c1, c2 = (25.0 if "mil_arka" in m.kullan else 3.0), (m.n("cikinti", 25) if "mil_ucu" in m.kullan else 3.0)
    L = c1 + 2 * t + a + c2
    m.p("duvar", f"yatak_duvar({t:g}, {y:g}, {z:g}, [[0, {h:g}, {yv:g}]])", (t, y, z),
        {"ds": ((-t / 2, 0, h), "-X"), "dg": ((t / 2, 0, h), "+X"), "ys": ((-t / 2, 0, h), "+X"), "yg": ((t / 2, 0, h), "-X")},
        adet=2, malzeme="Alüminyum", renk="alu", gorev="yatak duvarı")
    m.p("mil", f"kademeli([[{d:g}, {L:g}]])", (d, d, L), {"y1": ((0, 0, c1), "+Z"), "y2": ((0, 0, L - c2), "-Z"), "orta": ((0, 0, c1 + t + a / 2), "+Z")}, donel=True)
    m.es("duvar#1.ds", "mil.y1", ["+Z", "+X"], "yataktan geçirilir")
    m.es("mil.y2", "duvar#2.dg", ["+X", "+Z"], "ikinci yatağa oturur")
    if D:
        m.es("duvar#1.ys", "rulman#1.alt", None, "yuvasına preslenir")
        m.es("duvar#2.yg", "rulman#2.alt", None, "yuvasına preslenir")
        m.temas("mil.alt", "rulman#1.alt")
    if yuk:
        fn = {"disli": f"disli_gobek({m.n('modul', 2):g}, {max(12, round(yc / m.n('modul', 2)) - 2)}, {ye:g}, {d:g})",
              "kasnak": f"kasnak({yc - 4:g}, {ye:g}, {d:g})"}.get(yuk, f"{yuk}({yc:g}, {ye:g}, {d:g})")
        if yuk == "disli":
            yc = m.n("modul", 2) * max(14, round(yc / m.n("modul", 2)))
        m.p(yuk, fn, (yc, yc, ye), {"orta": ((0, 0, ye / 2), "-Z")}, donel=True, malzeme="Plastik", renk="vurgu", gorev=yuk)
        m.es("mil.orta", f"{yuk}.orta", ["+X", "+X"], "milin ortasına geçirilir")
        m.dis["yuk"] = f"{yuk}.ust"
    vid = {"M": 4 if t >= 9 else 3, "adet": 2, "aralik": [0, round(y * 0.55, 1)]}
    m.ayak = [("duvar#1.alt", -(a + t) / 2, 0, vid), ("duvar#2.alt", (a + t) / 2, 0, vid)]
    m.dis.update(mil_ucu="mil.ust", mil_arka="mil.alt")


def teker_aks(m: Mek):
    d, cap, en = m.n("mil", 6), m.n("teker", 40), m.n("teker_en", 12)
    t, h = max(8.0, 1.5 * d), m.n("yukseklik", 0) or max(d + 6, 12)
    h = min(max(h, d / 2 + 6), max(cap / 2 - d / 2 - 6, d / 2 + 6))
    w = m.X or m.n("genislik", 80) - 2 * (en + 3)
    c, bos = 4.0, 3.0
    L = w + 2 * (bos + en + c)
    z, y = h + d / 2 + 4, d + 26
    m.p("yatak", f"yatak_blok({t:g}, {y:g}, {z:g}, {h:g}, {d + 0.2:g})", (t, y, z), {"ds": ((-t / 2, 0, h), "-X"), "dg": ((t / 2, 0, h), "+X")},
        adet=2, malzeme="Plastik", renk="alu", uretim="3B baskı", gorev="aks yatağı")
    y1 = c + en + bos + 2
    m.p("aks", f"kademeli([[{d:g}, {L:g}]])", (d, d, L), {"y1": ((0, 0, y1), "+Z"), "y2": ((0, 0, L - y1), "-Z"), "t1": ((0, 0, c), "+Z"),
                                                         "t2": ((0, 0, L - c), "-Z")}, donel=True, gorev="aks mili")
    m.p("teker", f"tekerlek({cap:g}, {en:g}, {d:g})", (cap, cap, en), adet=2, donel=True, malzeme="Kauçuk", renk="siyah", uretim="hazır", gorev="tekerlek")
    m.es("yatak#1.ds", "aks.y1", ["+Z", "+X"], "yataktan geçirilir")
    m.es("aks.y2", "yatak#2.dg", ["+X", "+Z"], "ikinci yataktan geçer")
    m.es("aks.t1", "teker#1.alt", ["+X", "+X"], "ucuna geçirilir")
    m.es("aks.t2", "teker#2.alt", ["+X", "+X"], "ucuna geçirilir")
    if d in (4, 5, 6, 8, 10, 12):
        s, D = {4: (0.4, 8.8), 5: (0.6, 10.7), 6: (0.7, 12.2), 8: (0.8, 15.2), 10: (1.0, 17.6), 12: (1.0, 19.6)}[d]
        m.p("segman", f"segman({d:g})", (D, D, s), adet=2, donel=True, uretim="standart", gorev="segman")
        m.parts[-1]["kutu"] = None
        m.es("teker#1.alt", "segman#1.alt", None, "tekerleği tutar")
        m.es("teker#2.alt", "segman#2.alt", None, "tekerleği tutar")
    vid = {"M": 3, "adet": 2, "aralik": [0, d + 16]}
    x = w / 2 - t / 2 - 2
    m.ayak = [("yatak#1.alt", -x, 0, vid), ("yatak#2.alt", x, 0, vid)]
    m.dis.update(mil_ucu="aks.ust", mil_arka="aks.alt")
    m.asili = True


def disli_cifti(m: Mek):
    mod = m.n("modul", 2)
    z1, z2 = max(12, round(m.n("z1", 15))), max(12, round(m.n("z2", 45)))
    en, d = m.n("en", 12), m.n("mil", 10)
    C = mod * (z1 + z2) / 2 + 0.05 * mod
    r1, r2 = mod * (z1 / 2 + 1), mod * (z2 / 2 + 1)
    D, B = m.yatakla("rulman", d)
    if D:
        m.parts[-1]["adet"] = 4
    t, a = max(B, 10.0), max(en + 6, m.n("aralik", en + 8))
    yv = D or d + 0.2
    h = max(m.n("yukseklik", 0), max(r1, r2) + 5)
    y, z = C + yv + 20, h + yv / 2 + 10
    m.p("duvar", f"yatak_duvar({t:g}, {y:g}, {z:g}, [[{-C / 2:g}, {h:g}, {yv:g}], [{C / 2:g}, {h:g}, {yv:g}]])", (t, y, z),
        {f"{k}{i}": ((s * t / 2, q * C / 2, h), e) for i, q in ((1, -1), (2, 1)) for k, s, e in
         (("ds", -1, "-X"), ("dg", 1, "+X"), ("ys", -1, "+X"), ("yg", 1, "-X"))}, adet=2, malzeme="Alüminyum", renk="alu", gorev="yan plaka")
    for i, (zz, r, ad, faz) in enumerate(((z1, r1, "pinyon", 0.0), (z2, r2, "disli", 180 + 180 / z2)), 1):
        c1, c2 = (25.0, 3.0) if (i == 1 and "giris" in m.kullan) else (3.0, 25.0 if i == 2 else 3.0)
        L = c1 + 2 * t + a + c2
        m.p(f"mil{i}", f"kademeli([[{d:g}, {L:g}]])", (d, d, L), {"y1": ((0, 0, c1), "+Z"), "y2": ((0, 0, L - c2), "-Z"), "orta": ((0, 0, c1 + t + a / 2), "+Z")}, donel=True)
        m.p(ad, f"disli_gobek({mod:g}, {zz}, {en:g}, {d:g}, {faz:.4f})", (2 * r, 2 * r, en), {"orta": ((0, 0, en / 2), "-Z")}, donel=True,
            renk="pirinc" if i == 1 else "celik", gorev=f"{zz} dişli, modül {mod:g}")
        m.es(f"duvar#1.ds{i}", f"mil{i}.y1", ["+Y", "+X"], "yataktan geçirilir")
        m.es(f"mil{i}.y2", f"duvar#2.dg{i}", ["+X", "+Y"], "ikinci yatağa oturur")
        m.es(f"mil{i}.orta", f"{ad}.orta", ["+X", "+X"], "mile geçirilir")
        if D:
            m.es(f"duvar#1.ys{i}", f"rulman#{2 * i - 1}.alt", None, "yuvasına preslenir")
            m.es(f"duvar#2.yg{i}", f"rulman#{2 * i}.alt", None, "yuvasına preslenir")
            m.temas(f"mil{i}.alt", "rulman#1.alt")
    m.temas("pinyon.alt", "disli.alt")
    vid = {"M": 4, "adet": 2, "aralik": [0, round(y * 0.6, 1)]}
    m.ayak = [("duvar#1.alt", -(a + t) / 2, 0, vid), ("duvar#2.alt", (a + t) / 2, 0, vid)]
    m.dis.update(giris="mil1.alt", cikis="mil2.ust", mil_ucu="mil2.ust", mil_arka="mil1.alt")


def kayis_kasnak(m: Mek):
    C, k1, k2 = m.n("eksen_arasi", 100), m.n("kasnak1", 20), m.n("kasnak2", 50)
    C = max(C, (k1 + k2) / 2 + 10)
    en, d1, d2 = m.n("en", 12), m.n("mil1", 5), m.n("mil2", 8)
    mc, mb = m.n("motor_cap", 40), m.n("motor_boy", 40)
    f = min(1.5, en * 0.12)
    bw = en - 2 * f - 1
    motorlu = m.var("motor")
    if m.X and C + mc / 2 + 25 > m.X:
        C = max((k1 + k2) / 2 + 6, m.X - mc / 2 - 25)
    if motorlu:
        m.motor(mc, mb, d1, en + 6)
        m.parts[-1]["kapi"]["ky"] = {"yer": [0, 0, mb + 3], "yon": "+Z"}
        bir = "motor"
        m.ayak.append(("motor.alt", -C / 2, 0, {"M": 3, "adet": 4, "aralik": [round(mc * 0.5, 1)] * 2}))
    cap = d2 + 14
    a = cap + 18
    m.p("yatak", f"yatak_flans({cap:g}, {mb:g}, {d2 + 0.2:g}, {a:g})", (a, a, mb), {"i": ((0, 0, 2), "+Z")}, malzeme="Alüminyum", renk="alu", gorev="flanşlı yatak")
    m.p("mil", f"kademeli([[{d2:g}, {mb + en + 6:g}]])", (d2, d2, mb + en + 6), {"ky": ((0, 0, mb + 1), "+Z")}, donel=True)
    m.es("yatak.i", "mil.alt", ["+X", "+X"], "yatağa takılır")
    m.ayak.append(("yatak.alt", C / 2, 0, {"M": 4, "adet": 4, "aralik": [round(a - 11, 1)] * 2}))
    if not motorlu:
        bir = "yatak1"
        cap1 = d1 + 14
        m.p("yatak1", f"yatak_flans({cap1:g}, {mb:g}, {d1 + 0.2:g}, {cap1 + 18:g})", (cap1 + 18, cap1 + 18, mb), {"i": ((0, 0, 2), "+Z")}, malzeme="Alüminyum", renk="alu", gorev="flanşlı yatak")
        m.p("mil1", f"kademeli([[{d1:g}, {mb + en + 6:g}]])", (d1, d1, mb + en + 6), {"ky": ((0, 0, mb + 1), "+Z")}, donel=True)
        m.es("yatak1.i", "mil1.alt", ["+X", "+X"], "yatağa takılır")
        m.ayak.insert(0, ("yatak1.alt", -C / 2, 0, {"M": 4, "adet": 4, "aralik": [round(cap1 + 7, 1)] * 2}))
        bir = "mil1"
    for i, (k, d, tas) in enumerate(((k1, d1, bir), (k2, d2, "mil")), 1):
        m.p(f"kasnak{i}", f"kasnak({k:g}, {en:g}, {d:g})", (k + 4, k + 4, en), {"k": ((0, 0, f + 0.5), "+Z")}, donel=True, malzeme="Alüminyum", renk="alu", gorev="kasnak")
        m.es(f"{tas}.ky", f"kasnak{i}.alt", ["+X", "+X"], "mile geçirilir")
    x0 = -(C + k2 / 2 - k1 / 2) / 2
    dis = max(k1, k2) + 4
    m.p("kayis", f"kayis({C:g}, {k1:g}, {k2:g}, {bw:g})", (C + (k1 + k2) / 2 + 4, dis, bw), {"k1": ((x0, 0, 0), "-Z"), "k2": ((x0 + C, 0, 0), "-Z")},
        malzeme="Kauçuk", renk="siyah", uretim="standart", gorev="kayış")
    m.es("kasnak1.k", "kayis.k1", ["+X", "+X"], "kasnaklara sarılır")
    m.es("kasnak2.k", "kayis.k2", ["+X", "+X"], "ikinci kasnağa sarılır")
    m.dis.update(mil_ucu="mil.ust")


def bant_konveyor(m: Mek):
    L, W, cap, d = m.n("uzunluk", 300), m.n("genislik", 80), m.n("tambur", 30), m.n("mil", 8)
    ty, gap = 8.0, 6.0
    z = cap + 14
    C = L - z
    H = max(m.n("yukseklik", 90), z + 20)
    motorlu = m.var("motor")
    ic = W + 2 * gap
    for s, ad in ((-1, "yan_sol"), (1, "yan_sag")):
        tahrik = motorlu and s > 0
        # konveyörün boyu X, genişliği Y; plaka iç yüzünden dış yüzüne delikler
        m.p(ad, f"yan_plaka({L:g}, {ty:g}, {z:g}, [[{-C / 2:g}, {z / 2:g}, {d + 0.2:g}], [{C / 2:g}, {z / 2:g}, {d + 0.2 if not tahrik else 9:g}]])", (L, ty, z),
            {**{f"d{i}": ((q * C / 2, s * ty / 2, z / 2), "-Y" if s < 0 else "+Y") for i, q in ((1, -1), (2, 1))},
             **{f"a{i}": ((q * (C / 2 - cap / 2 - 22), s * ty / 2, z / 2), "-Y" if s < 0 else "+Y") for i, q in ((1, -1), (2, 1))}},
            malzeme="Alüminyum", renk="alu", gorev="yan plaka")
    # tambur ekseni Y: alt ucu yan_sol dışında
    boy = ty + gap
    for i in (1, 2):
        son = [] if motorlu and i == 2 else [[d, boy]]
        kad = [[d, boy], [cap, W], *son]
        top = sum(b for _c, b in kad)
        delik = f".cut(nf.silindir(5.1, {top - 26:g}, {top + 1:g}))" if not son else ""
        m.p(f"tambur{i}", f"kademeli({kad!r}){delik}", (cap, cap, top),
            {"s": ((0, 0, 0), "+Z"), "o": ((0, 0, boy + 1), "+Z"), **({"g": ((0, 0, top), "-Z")} if son else {"g": ((0, 0, top), "+Z")})}, donel=True, gorev="tambur")
        m.es(f"yan_sol.d{i}", f"tambur{i}.s", ["+X", "+X"], "yan plakaya takılır")
        if son:
            m.es(f"tambur{i}.g", f"yan_sag.d{i}", ["+X", "+X"], "karşı plakaya oturur")
    m.p("bant", f"kayis({C:g}, {cap:g}, {cap:g}, {W - 2:g})", (C + cap + 4, cap + 4, W - 2), {"k1": ((-C / 2, 0, 0), "-Z"), "k2": ((C / 2, 0, 0), "-Z")},
        malzeme="Kauçuk", renk="siyah", uretim="standart", gorev="taşıma bandı")
    m.es("tambur1.o", "bant.k1", ["+X", "+X"], "tamburlara sarılır")
    m.es("tambur2.o", "bant.k2", ["+X", "+X"], "ikinci tambura sarılır")
    if motorlu:
        m.motor(42.3, 40, 5, 24, kare=True)
        m.vida("yan_sag.d2", "motor.yuz", 3, 4, [31, 31], ["+X", "+X"])
        m.temas("motor.mil", "tambur2.alt")
    aw = 24.0
    m.p("ayak", f"delikli_blok({aw:g}, 8, {H:g}, [])", (aw, 8, H), {"b": ((0, -4, H - z / 2), "-Y"), "c": ((0, 4, H - z / 2), "+Y")}, adet=4, malzeme="Alüminyum", renk="govde", gorev="ayak")
    k = 0
    for ad, uc, yy in (("yan_sol", "c", -1), ("yan_sag", "b", 1)):
        for i, q in ((1, -1), (2, 1)):
            k += 1
            m.vida(f"{ad}.a{i}", f"ayak#{k}.{uc}", 4, 2, [0, round(z * 0.5, 1)], ["+X", "+X"])
            m.ayak.append((f"ayak#{k}.alt", q * (C / 2 - cap / 2 - 22), yy * (ic / 2 + ty + 4), {"M": 3, "adet": 1, "aralik": [0, 0]}))
    m.asili = True
    m.dis.update(mil_ucu="tambur1.alt")


def mentese(m: Mek):
    en, boy, pim = m.n("en", 40), m.n("boy", 20), m.n("pim", 3)
    adet = max(1, min(3, round(m.n("adet", 2 if m.X >= 100 else 1))))
    if m.X:
        en = min(en, (m.X - 6) / adet - 4)
    if m.Y:
        boy = max(12.0, min(boy, m.Y * 0.3))  # yaprak plakanın ortasına kadar uzamasın
    dis = pim + 4
    r = dis / 2
    for ad, cift in (("yaprak_a", True), ("yaprak_b", False)):
        m.p(ad, f"mentese_yaprak({en:g}, {boy:g}, {pim:g}, cift={cift})", (en, boy + dis, dis),
            {"p": ((0, boy / 2 + r, r), "+Y"), "px": ((-en / 2, boy / 2 + r, r), "+X")}, adet=adet, renk="celik", uretim="sac", gorev="menteşe yaprağı")
    m.p("pim", f"kademeli([[{pim:g}, {en:g}]])", (pim, pim, en), adet=adet, donel=True, gorev="menteşe pimi", uretim="standart")
    vid = {"M": 3, "adet": 2, "aralik": [round(en * 0.5, 1), 0]}
    for k in range(1, adet + 1):
        x = 0.0 if adet == 1 else (k - (adet + 1) / 2) * m.X * 0.62 / (adet - 1)
        m.ayak.append((f"yaprak_a#{k}.alt", x, ("kenar", r + boy / 2 - 0.5), vid))
        m.es(f"yaprak_a#{k}.p", f"yaprak_b#{k}.p", ["+X", "-X"], "boğumları iç içe geçer")
        m.es(f"yaprak_a#{k}.px", f"pim#{k}.alt", None, "boğumlardan geçirilir")
        m.temas(f"pim#{k}.alt", f"yaprak_b#{k}.alt")
        m.dis.setdefault("b", []).append((f"yaprak_b#{k}.alt", x, ("kenar", r + boy / 2 - 0.5), vid))


def lineer_eksen(m: Mek):
    d, dv = m.n("ray", 10), m.n("vida", 8)
    ax, ay, az = m.n("araba_x", 60), m.n("araba_y", 90), m.n("araba_z", 0) or max(d, dv) + 14
    ra = min(m.n("ray_arasi", ay * 0.64), ay - d - 8)
    motorlu, vidali = m.var("motor"), m.var("vidali", True)
    motorlu = motorlu and vidali
    D, B = m.yatakla("rulman", dv) if vidali else (0.0, 0.0)
    t = max(B, 14.0)
    ek = 3 + 25 + 3 + 8 if motorlu else 0
    top = m.n("uzunluk", 0) or (m.X or 300)
    top = min(top, m.X) if m.X else top
    ic = max(ax + 20, top - 2 * t - ek - (4 if motorlu else 0))
    h = max(az / 2 + 4, 22 if motorlu else 0, m.n("yukseklik", 0))
    by, bz = ra + d + 20, h + max(d, D or dv) / 2 + 7
    dv_yv = D or dv + 0.2
    kap = {}
    for ad, yy in (("1", -ra / 2), ("2", ra / 2), ("v", 0.0)):
        kap.update({f"ds{ad}": ((-t / 2, yy, h), "-X"), f"dg{ad}": ((t / 2, yy, h), "+X"), f"ys{ad}": ((-t / 2, yy, h), "+X"), f"yg{ad}": ((t / 2, yy, h), "-X")})
    m.p("uc_blok", f"delikli_blok({t:g}, {by:g}, {bz:g}, [[{-ra / 2:g}, {h:g}, {d:g}], [{ra / 2:g}, {h:g}, {d:g}]" + (f", [0, {h:g}, {dv_yv:g}]" if vidali else "") + "])",
        (t, by, bz), kap, adet=2, malzeme="Alüminyum", renk="alu", gorev="uç blok")
    L = ic + 2 * t
    ort = L / 2 - ax / 2
    m.p("ray", f"kademeli([[{d:g}, {L:g}]])", (d, d, L), {"y1": ((0, 0, 0), "+Z"), "y2": ((0, 0, L), "-Z"), "o": ((0, 0, ort), "+Z")}, adet=2, donel=True, gorev="kılavuz mil")
    m.p("araba", f"delikli_blok({ax:g}, {ay:g}, {az:g}, [[{-ra / 2:g}, {az / 2:g}, {d + 0.2:g}], [{ra / 2:g}, {az / 2:g}, {d + 0.2:g}], [0, {az / 2:g}, {dv + 0.2:g}]])",
        (ax, ay, az), {k: ((-ax / 2, yy, az / 2), "-X") for k, yy in (("r1", -ra / 2), ("r2", ra / 2), ("v", 0))}, malzeme="Alüminyum", renk="mavi", gorev="kayan araba")
    for i in (1, 2):
        m.es(f"uc_blok#1.ds{i}", f"ray#{i}.y1", ["+Z", "+X"], "uç bloğa takılır")
        m.es(f"ray#{i}.y2", f"uc_blok#2.dg{i}", ["+X", "+Z"], "karşı bloğa oturur")
        m.es(f"ray#{i}.o", f"araba.r{i}", ["+X", "+Z"], "araba millere geçirilir")
    if vidali:
        Lv = L + (12 if motorlu else 3)
        m.p("vidali_mil", f"vidali_mil({dv:g}, {Lv:g})", (dv, dv, Lv), {"y1": ((0, 0, 0), "+Z"), "y2": ((0, 0, L), "-Z"), "o": ((0, 0, ort), "+Z"), "k": ((0, 0, L + 3), "+Z")}, donel=True, gorev="vidalı mil")
        m.es("uc_blok#1.dsv", "vidali_mil.y1", ["+Z", "+X"], "yataktan geçirilir")
        m.es("vidali_mil.y2", "uc_blok#2.dgv", ["+X", "+Z"], "ikinci yatağa oturur")
        m.es("vidali_mil.o", "araba.v", ["+X", "+Z"], "arabadaki somundan geçer")
        if D:
            m.es("uc_blok#1.ysv", "rulman#1.alt", None, "yuvasına preslenir")
            m.es("uc_blok#2.ygv", "rulman#2.alt", None, "yuvasına preslenir")
            m.temas("vidali_mil.alt", "rulman#1.alt")
    kay = -(ek + (4 if motorlu else 0)) / 2
    x1, x2 = kay - (ic + t) / 2, kay + (ic + t) / 2
    vid = {"M": 5, "adet": 2, "aralik": [0, round(ra * 0.55, 1)]}
    m.ayak = [("uc_blok#1.alt", x1, 0, vid), ("uc_blok#2.alt", x2, 0, vid)]
    if motorlu:
        mz = h + 21.2
        m.p("kaplin", f"kaplin({dv:g}, 5, 20, 25)", (20, 20, 25), {"k": ((0, 0, 0), "-Z")}, donel=True, malzeme="Alüminyum", renk="pirinc", uretim="hazır", gorev="kaplin")
        m.es("vidali_mil.k", "kaplin.k", ["+X", "+X"], "vidalı milin ucuna takılır")
        m.p("motor_plaka", f"delikli_blok(8, 50, {mz:g}, [[0, {h:g}, 12]])", (8, 50, mz), {"m": ((4, 0, h), "+X")}, malzeme="Alüminyum", renk="alu", gorev="motor plakası")
        m.motor(42.3, 40, 5, 24, kare=True)
        m.vida("motor_plaka.m", "motor.yuz", 3, 4, [31, 31], ["+Y", "+X"])
        m.temas("motor.mil", "kaplin.alt")
        m.ayak.append(("motor_plaka.alt", x2 + t / 2 + 31 + 4, 0, {"M": 3, "adet": 2, "aralik": [0, 30]}))
    m.dis.update(araba="araba.ust", mil_ucu="vidali_mil.ust" if vidali else "ray#1.ust")


def vidali_cene(m: Mek):
    d, ac = m.n("mil", 12), m.n("aciklik", 40)
    X, Y = m.X or m.n("uzunluk", 160), min(m.n("cene_en", 60), (m.Y or 1e9))
    z, tc, ts = m.n("cene_yukseklik", 40), 18.0, 18.0
    ac = min(ac, X - 2 * tc - ts - 15)
    h = max(d / 2 + 6, z * 0.45)
    m.p("sabit_cene", f"cene({tc:g}, {Y:g}, {z:g})", (tc, Y, z), {"a": ((tc / 2, 0, h), "+X")}, gorev="sabit çene", renk="govde")
    m.p("hareketli_cene", f"cene({tc:g}, {Y:g}, {z:g}, agiz=-1).cut(nf.silindir({d + 0.2:g}, 6, {tc:g}, yer=(0, {h:g}), eksen='X'))".replace(
        f"6, {tc:g}, yer", f"{tc / 2 - 12:g}, {tc:g}, yer"), (tc, Y, z), {"v": ((tc / 2 - 12, 0, h), "+X")}, gorev="hareketli çene", renk="mavi")
    sy = max(d + 24, Y * 0.6)
    m.p("somun_blok", f"delikli_blok({ts:g}, {sy:g}, {h + d / 2 + 8:g}, [[0, {h:g}, {d + 0.1:g}]])", (ts, sy, h + d / 2 + 8), {"g": ((ts / 2, 0, h), "-X")}, gorev="vidalı mil yatağı", renk="govde")
    x_s, x_h, x_b = -X / 2 + tc / 2, -X / 2 + tc + ac + tc / 2, X / 2 - ts / 2
    bas, kc = d + 6, max(5.0, round(d * 0.5))
    Lg = (x_b + ts / 2) - (x_h + tc / 2 - 12) + max(12, ac * 0.4)
    m.p("vidali_mil", f"vidali_mil({d:g}, {Lg:g}, {bas:g}, 16, {kc:g})", (bas, bas, Lg + 16),
        {"g": ((0, 0, (x_b + ts / 2) - (x_h + tc / 2 - 12)), "+Z"), "u": ((0, 0, 0), "-Z"), "k": ((0, 0, Lg + 8), "+X")}, donel=True, gorev="vidalı mil")
    kb = max(60.0, 5 * d)
    t = kc * 1.8
    m.p("kol", f"tutamak({kb:g}, {kc:g})", (t, t, kb), {"o": ((0, 0, kb / 2), "-Z")}, donel=True, gorev="çevirme kolu")
    m.es("hareketli_cene.v", "vidali_mil.u", ["+Y", "+X"], "çenenin yuvasına girer")
    m.es("vidali_mil.g", "somun_blok.g", ["+X", "+Y"], "dişli yataktan geçer")
    m.es("vidali_mil.k", "kol.o", None, "milin başındaki delikten geçirilir")
    b = min(Y * 0.55, Y - 16)
    m.ayak = [("sabit_cene.alt", x_s, 0, {"M": 6, "adet": 2, "aralik": [0, round(b, 1)]}),
              ("somun_blok.alt", x_b, 0, {"M": 5, "adet": 2, "aralik": [0, round(sy - 16, 1)]}),
              ("hareketli_cene.alt", x_h, 0, None)]
    m.dis.update(mil_ucu="vidali_mil.ust")


def mafsal(m: Mek):
    pim, boy, en = m.n("pim", 8), m.n("kol_boy", 100), m.n("kol_en", 0)
    en = max(en, 2.2 * pim)
    kal, aci = m.n("kol_kalinlik", 8), math.radians(max(0.0, min(150.0, m.n("aci", 30))))
    ic, t = kal + 0.4, 6.0
    h = max(m.n("yukseklik", 0), en / 2 + 10)
    x, y = ic + 2 * t + 0.0, max(2.2 * pim, pim + 8, 40)
    x_t = x
    d = max(2.2 * pim, pim + 8)
    m.p("catal", f"catal({ic:g}, {y:g}, {h:g}, {t:g}, {pim:g})", (x_t, y, h + d / 2), {"i": ((-ic / 2, 0, h), "+X"), "s": ((-x / 2, 0, h), "+X")}, malzeme="Alüminyum", renk="alu", gorev="mafsal çatalı")
    m.p("kol", f"kol({boy:g}, {en:g}, {kal:g}, {pim:g})", (boy + en, en, kal), {"p": ((-boy / 2, 0, -0.2), "-Z"), "u": ((boy / 2, 0, kal), "+Z")}, malzeme="Alüminyum", renk="mavi", gorev="kol")
    m.p("pim", f"kademeli([[{pim + 4:g}, 2], [{pim:g}, {x + 3:g}]])", (pim + 4, pim + 4, x + 5), {"o": ((0, 0, 2), "+Z")}, donel=True, gorev="mafsal pimi")
    m.es("catal.i", "kol.p", [[0, round(math.cos(aci), 6), round(math.sin(aci), 6)], "+X"], "çatalın arasına girer")
    m.parts[0]["kapi"]["s"]["yon"] = "-X"
    m.es("catal.s", "pim.o", None, "kulaklardan geçirilir")
    m.temas("pim.alt", "kol.alt")
    m.ayak = [("catal.alt", 0, 0, {"M": 4, "adet": 2, "aralik": [0, round(y - 12, 1)]})]
    m.dis.update(uc="kol.u", kol="kol.u")


def motor_braketi(m: Mek):
    en, boy, mil, mb = m.n("motor_cap", 40), m.n("motor_boy", 50), m.n("mil", 5), m.n("mil_boy", 20)
    kare = "nema" in _tr(m.o) or "step" in _tr(m.o)
    t = max(4.0, m.n("kalinlik", 5))
    h = max(m.n("yukseklik", 0), en / 2 + t + 6)
    w = max(en + 4, 30)
    # milin görünen boyu istenen boydur: duvarın içinde kalan kısım ve vida başlarının (M3, 3 mm) önündeki boşluk eklenir
    m.motor(en, boy, mil, mb + t + 4, kare)
    x = max(boy * 0.8, 40)
    if m.X:
        x = min(x, m.X)
    m.p("ayak", f"motor_ayagi({x:g}, {w:g}, {h:g}, {t:g}, {mil + 4:g})", (x, w, h + w / 2), {"m": ((x / 2 - t, 0, h), "-X")}, renk="govde", uretim="sac", gorev="L motor ayağı")
    a = 31.0 if kare else round(en * 0.5, 1)
    m.vida("ayak.m", "motor.yuz", 3, 4, [a, a], ["+Y", "+X"])
    m.ayak = [("ayak.alt", 0, 0, {"M": 4, "adet": 4, "aralik": [round(x * 0.45, 1), round(w * 0.6, 1)]})]
    m.dis.update(mil_ucu="motor.mil")


def _tr(s) -> str:
    return str(s or "").lower().translate(str.maketrans("ıişğüöç", "iisguoc")).replace("̇", "")


# ad: (işlev, hangi üründe önerilir, katalog satırı, içindeki parçalar, yatayda X ekseni hedefin kısa kenarı mı)
KATALOG = {
    "yatakli_mil": (yatakli_mil, r"mil|saft|yatak|rulman|makara|tambur|cikrik|bobin|silindir|merdane",
                    'iki dik yatak duvarı + rulman + yatay mil, istenirse ortada dönen parça. olcu: mil, aralik (duvar arası), yukseklik (mil ekseni), '
                    'yuk ("makara|tambur|tekerlek|disli|kasnak|yok"), yuk_cap, yuk_en. Kapılar: alt, mil_ucu', r"yatak|duvar|mil|saft|rulman|makara|tambur", False),
    "teker_aks": (teker_aks, r"teker|aks|araba|arac|sasi|vagon|el arabasi",
                  "aks + iki yatak bloğu + iki tekerlek (araba şasisinde sasi.alt yüzüne bağlanır; her aks için bir tane). olcu: mil, teker (çap), teker_en. Kapılar: alt, mil_ucu",
                  r"teker|aks|yatak|mil", True),
    "disli_cifti": (disli_cifti, r"disli|reduktor|pinyon|sanziman|cark",
                    "iki yan plaka + rulmanlı iki paralel mil + kavrayan iki düz dişli. olcu: modul, z1, z2, en (diş genişliği), mil. Kapılar: alt, giris, cikis", r"disli|pinyon|mil|yan_plaka|duvar|rulman|yatak", True),
    "kayis_kasnak": (kayis_kasnak, r"kayis|kasnak|triger|zincir",
                     "düz bir yüze (çoğunlukla dik plakaya) vidalı motor + flanşlı yatakta ikinci mil + iki kasnak + kayış. olcu: eksen_arasi, kasnak1, kasnak2, en, mil1, mil2, motor_cap, motor_boy. Kapılar: alt, mil_ucu",
                     r"kayis|kasnak|motor|mil|yatak|rulman", False),
    "bant_konveyor": (bant_konveyor, r"konveyor|bant|tasima band",
                      "komple bantlı konveyör: iki yan plaka + iki tambur + bant + dört ayak + motor (taşıyan parça istemez). olcu: uzunluk, genislik (bant), tambur (çap), yukseklik, motor (var|yok). Kapılar: alt",
                      r"yan|plaka|tambur|bant|ayak|motor|mil|sase", False),
    "mentese": (mentese, r"mentese|kapi|kapak|katlan|dolap",
                'iki plakayı yan yana bağlayan pimli menteşe. olcu: en, boy, pim, adet. İki bağlantı ister: {"a": "sabit.ust", "b": "mentese.a"} ve {"a": "kapak.ust", "b": "mentese.b"}',
                r"mentese|pim|yaprak", False),
    "lineer_eksen": (lineer_eksen, r"lineer|eksen|kizak|ray|kayar|cnc|araba|vidali mil",
                     "iki uç blok + iki kılavuz mil + vidalı mil + kayan araba + step motor. olcu: uzunluk, ray (çap), vida (çap), araba_x, araba_y, motor (var|yok). Kapılar: alt, araba (arabanın üstü)",
                     r"blok|tutucu|destek|ray|kilavuz|mil|vida|araba|motor|kaplin|rulman", False),
    "vidali_cene": (vidali_cene, r"mengene|pres|sikma|cene|iskence|kelepce",
                    "sabit çene + kayan çene + vidalı mil + yatağı + çevirme kolu, düz tabanın üstüne. olcu: mil, aciklik, cene_en, cene_yukseklik. Kapılar: alt",
                    r"cene|mil|vida|kol|somun|yatak|blok", False),
    "mafsal": (mafsal, r"mafsal|eklem|robot|kol|kaldirac|pim|pedal",
               "çatal + pim + dönen kol. olcu: pim, kol_boy, kol_en, kol_kalinlik, aci (kolun yatayla açısı). Kapılar: alt, uc (kolun ucu)", r"catal|pim|kol|mafsal|eklem", False),
    "motor_braketi": (motor_braketi, r"motor|fan|pervane|pompa|vantilator|matkap|karistirici",
                      "L ayak üstünde yatay motor; mili ayağın dik yüzünden dışarı çıkar. olcu: motor_cap, motor_boy, mil, mil_boy, yukseklik (mil ekseni). Kapılar: alt, mil_ucu (pervane, teker, kasnak buraya geçer)",
                      r"motor|braket|ayak|tutucu", False),
}


def catalog_for(*texts: str, limit: int = 4) -> str:
    """Ürün tarifine uyan mekanizmaların kısa listesi (küçük modelin bağlamına sığacak kadar)."""
    t = _tr(" ".join(str(x or "") for x in texts))
    puan = sorted(((len(set(re.findall(v[1], t))), -i, k) for i, (k, v) in enumerate(KATALOG.items())), reverse=True)
    return "\n".join(f'- "{k}": {KATALOG[k][2]}' for n, _i, k in puan[:limit] if n)


def tur(ad) -> str:
    a = re.sub(r"\W+", "_", _tr(ad)).strip("_")
    return a if a in KATALOG else ""


_KESIN = {"mentese": r"mentese", "vidali_cene": r"mengene", "disli_cifti": r"disli_(cift|kutu|grup|mek)|reduktor", "kayis_kasnak": r"kayis_(kasnak|tahrik|mek|grup)",
          "teker_aks": r"aks_(teker|grup|mek)|(on|arka)_aks$|teker_aks", "lineer_eksen": r"lineer|kizak_(mek|grup)", "bant_konveyor": r"konveyor_(mek|unit|grup)|bant_konveyor"}


DIS = ("mil_ucu", "mil_arka", "giris", "cikis", "uc", "kol", "araba", "yuk")  # mekanizmanın dışa açılan uçları


def olcu_oku(s) -> dict:
    """"modül 2, z1: 15, z2: 45" -> {"modul": 2, "z1": 15, "z2": 45}"""
    if isinstance(s, dict):
        return s
    return {k: float(v) for k, v in re.findall(r"([a-z_]+\d?)\s*[:=]?\s*(\d+(?:\.\d+)?)", _tr(s))}


# kullanıcının istediği makinenin kendisi: şablonda yoksa program ekler, onu oluşturan tek tek parçaları içine alır
_ANA = {"bant_konveyor": r"konveyor", "vidali_cene": r"mengene", "disli_cifti": r"reduktor|disli cift", "lineer_eksen": r"line[ae]r (eksen|modul)"}


def tani(tpl: dict, prompt: str = "") -> None:
    """Şablonda model mekanizmayı tarif edip "mek" alanını boş bırakmışsa adından ve görevinden doldurur."""
    parts = [p for p in tpl.get("parcalar") or [] if isinstance(p, dict)]
    for p in parts:
        if tur(p.get("mek")):
            continue
        ad, t = re.sub(r"\W+", "_", _tr(p.get("id"))), _tr(f"{p.get('id')} {p.get('gorev')}")
        bul = next((k for k, pat in _KESIN.items() if re.search(pat, ad)), "")
        if not bul and "mekanizma" in t and not re.search(r"taban|plaka|sasi|govde|sase|kaide", ad):
            puan = sorted((len(set(re.findall(v[3], t))), k) for k, v in KATALOG.items())
            bul = puan[-1][1] if puan[-1][0] >= 2 else ""
        if bul:
            # içindeki parçalar ayrıca yazıldıysa model bilerek ayrı kurmuş: mekanizmaya çevrilmez (menteşe tek parça yazılır)
            ic = [q for q in parts if q is not p and re.search(KATALOG[bul][3], _tr(q.get("id")))]
            if bul == "mentese" or not ic:
                p["mek"] = bul
    for ana, pat in _ANA.items():
        if re.search(pat, _tr(prompt)) and parts and not any(tur(p.get("mek")) == ana for p in parts):
            yeni = {"id": ana, "mek": ana, "gorev": KATALOG[ana][2][:80], "adet": 1, "olcu": "", "eksen": ""}
            tasir = tur(parts[0].get("mek")) or (re.search(KATALOG[ana][3], _sade(parts[0])) and not re.search(r"taban|sasi|govde|kaide", _sade(parts[0])))
            parts = [yeni, *parts] if tasir else [parts[0], yeni, *parts[1:]]
            tpl["parcalar"] = list(parts)
            if not tasir:
                tpl["baglantilar"] = [{"a": yeni["id"], "b": parts[0]["id"], "tip": "vidali", "aciklama": ""}, *(tpl.get("baglantilar") or [])]
    # model aynı mekanizmayı iki bölüme (yan_plakalar + disli_grubu) ya da içindeki mili ayrı bir mekanizma olarak yazmış
    for tek in ("disli_cifti", "kayis_kasnak", "vidali_cene", "bant_konveyor", "teker_aks", "lineer_eksen", "yatakli_mil"):
        ayni = [p for p in parts if tur(p.get("mek")) == tek]
        if not ayni:
            continue
        kal = max(ayni, key=lambda p: bool(re.search(_KESIN.get(tek, r"mil_|aks"), _sade(p))))
        fazla = [] if tek in ("teker_aks", "lineer_eksen") or len(ayni) < 2 or _ortak(ayni) else [p for p in ayni if p is not kal]
        fazla += [p for p in parts if tek != "yatakli_mil" and tur(p.get("mek")) == "yatakli_mil"
                  and (_bagli(tpl, p, ayni) or re.search(KATALOG[tek][3], _sade(p)))]
        # mekanizmanın kendi parçaları (mil, yatak, yan plaka...) ayrıca da listelenmiş
        fazla += [p for p in parts[1:] if not tur(p.get("mek")) and not p.get("dosya") and re.search(KATALOG[tek][3], _sade(p))
                  and not re.search(r"taban|sasi|govde|kaide", _sade(p))]
        if re.search(r"\bmotor\b", KATALOG[tek][3]):  # tahrikli mekanizmanın motoru zaten içinde
            fazla += [p for p in parts if tur(p.get("mek")) == "motor_braketi"]
        if fazla:
            _kat(tpl, kal, fazla)
            parts = [p for p in parts if not any(p is q for q in fazla)]


def _sade(p: dict) -> str:
    return re.sub(r"\W+", "_", _tr(p.get("id")))


def _ortak(ps: list[dict]) -> bool:
    """Adları ortak bir kelime taşıyorsa (on_aks, arka_aks) bilerek tekrar edilmiştir."""
    return bool(set.intersection(*(set(re.split(r"[\W_]+", re.sub(r"\d+", "", _tr(p.get("id"))))) - {""} for p in ps)))


def _uclar(c) -> tuple[str, str]:
    return tuple(str(c.get(k) or "").split(".")[0].split("#")[0] for k in ("a", "b")) if isinstance(c, dict) else ("", "")


def _bagli(tpl: dict, p: dict, ps: list[dict]) -> bool:
    ids = {str(q.get("id")) for q in ps}
    return any(str(p.get("id")) in _uclar(c) and ids & set(_uclar(c)) for c in tpl.get("baglantilar") or [])


def _kat(tpl: dict, kal: dict, fazla: list[dict]) -> None:
    """Fazla parçaları şablondan atar, onlara giden bağlantıları kalana çevirir."""
    at = {str(p.get("id")) for p in fazla}
    tpl["parcalar"] = [p for p in tpl["parcalar"] if not any(p is q for q in fazla)]
    yeni = []
    for c in tpl.get("baglantilar") or []:
        if isinstance(c, dict):
            c = {**c, **{k: kal["id"] for k in ("a", "b") if str(c.get(k) or "").split(".")[0].split("#")[0] in at}}
            if _uclar(c)[0] == _uclar(c)[1]:
                continue
        yeni.append(c)
    tpl["baglantilar"] = yeni


STD = {"alt": ((0, 0, 0), "-Z"), "ust": ((0, 0, 1), "+Z"), "sag": ((.5, 0, .5), "+X"), "sol": ((-.5, 0, .5), "-X"), "on": ((0, -.5, .5), "-Y"),
       "arka": ((0, .5, .5), "+Y")}


def _kapi(p: dict, kapi: str):
    """Kapının yerel yeri ve yönü; yoksa None."""
    if kapi in p["kapi"]:
        return [float(v) for v in p["kapi"][kapi]["yer"]], p["kapi"][kapi]["yon"]
    if kapi in STD and p["kutu"]:
        y, d = STD[kapi]
        return [c * k for c, k in zip(y, p["kutu"])], d
    return None


def _plaka_yuzu(h: dict, kapi: str) -> str:
    """Mekanizma plakaya oturacaksa: olmayan kapı yerine plakanın geniş yüzü, yüzün dışında/içinde yazılmış kapı yerine yüzün kendisi."""
    ince = min(range(3), key=lambda i: h["kutu"][i])
    plaka = h["kutu"][ince] < 0.25 * sorted(h["kutu"])[1]
    if not _kapi(h, kapi):
        return ("sag", "on", "ust")[ince] if plaka else "ust"
    q = h["kapi"].get(kapi)
    if plaka and q and "XYZ".index(q["yon"][1]) == ince:
        art = q["yon"][0] == "+"
        q["yer"] = list(q["yer"])
        q["yer"][ince] = (h["kutu"][2] if art else 0.0) if ince == 2 else (1 if art else -1) * h["kutu"][ince] / 2
    return kapi


def ac(st: dict) -> dict:
    """İskeletteki mekanizmaları gerçek parça ve bağlantılara açar. Sorunlar st["mek_sorun"] içinde döner."""
    meks = [p for p in st["parcalar"] if p.get("mek")]
    if not meks:
        return st
    import copy
    parts = [copy.deepcopy(p) for p in st["parcalar"] if not p.get("mek")]
    by = {p["id"]: p for p in parts}
    cons = [dict(c) for c in st["baglantilar"]]
    sorun, dis, asili = [], {}, False
    ids = {p["id"] for p in meks}
    for mp in meks:
        mid = mp["id"]
        fn, _pat, _txt, _ic, kisa = KATALOG[mp["mek"]]
        bag = [(c, me, o) for c in cons for me, o in (("a", "b"), ("b", "a")) if c[me].split(".")[0].split("#")[0] == mid]
        kullan = {c[me].partition(".")[2] for c, me, _o in bag}
        ayakli = []  # taşıyan parçaya oturan bağlantılar (menteşede iki tane)
        for c, me, o in bag:
            kapi = c[me].partition(".")[2]
            hid, _, hk = c[o].partition(".")
            h = by.get(hid.split("#")[0])
            disari = kapi in DIS
            if h and not disari and not h.get("eksen") and h.get("kutu"):
                hk = _plaka_yuzu(h, hk)
                ince = min(range(3), key=lambda i: h["kutu"][i])
                if mp["mek"] == "mentese" and h["kutu"][ince] < 0.25 * sorted(h["kutu"])[1] and (kenar := "XYZ".index(_kapi(h, hk)[1][1])) != ince:
                    # yaprak plakanın ince kenarına yazılmış: geniş yüze oturur, pim o kenar boyunca durur
                    hk = ("sag", "arka", "ust")[ince]
                    mp["olcu_mek"] = {"yon": "XYZ"[3 - ince - kenar], **mp["olcu_mek"]}
            if h and not disari and not h.get("eksen") and _kapi(h, hk):
                ayakli.append((c, kapi, h, hid, hk))
        if mp["mek"] == "mentese" and len(ayakli) > 1:  # iki kanadı menteşe konumlar; aralarına ayrıca yazılan bağlantı onunla çelişir
            ikisi = {q[2]["id"] for q in ayakli}
            cons[:] = [c for c in cons if len(ikisi) < 2 or {c[k].split(".")[0].split("#")[0] for k in ("a", "b")} != ikisi]
        tasiyan = {h["id"] for _c, _k, h, _hid, _hk in ayakli}
        for c, me, o in bag:  # mil taşıyan parçaya ayrıca "yataklanmış": mekanizmanın kendi yatağı var
            if c in cons and c[me].partition(".")[2] in DIS and (
                    (hid := c[o].split(".")[0].split("#")[0]) in tasiyan or (parts and hid == parts[0]["id"] and not by[hid].get("eksen"))):
                cons.remove(c)
        hedef = None
        if ayakli:
            _c, _k, h, _hid, hk = ayakli[0]
            _yer, yon = _kapi(h, hk)
            duz = [e for e in "XYZ" if e != yon[1]]
            boy = {e: h["kutu"]["XYZ".index(e)] if h["kutu"] else 0.0 for e in duz}
            istek = str(mp["olcu_mek"].get("yon") or "").upper()[-1:]
            ex = istek if istek in duz else (min if kisa else max)(duz, key=lambda e: boy[e])
            ey = next(e for e in duz if e != ex)
            hedef = {"X": boy[ex], "Y": boy[ey]}
        olc = dict(mp["olcu_mek"])
        if mp["mek"] == "motor_braketi":  # mile takılan pervane/teker tabana değmesin
            donen = [by[c[o].split(".")[0].split("#")[0]] for c, me, o in bag if c in cons and c[me].partition(".")[2] in DIS and c[o].split(".")[0].split("#")[0] in by]
            cap = max([q["kutu"][0] for q in donen if q.get("kutu") and q.get("eksen")] or [0])
            if cap:
                olc["yukseklik"] = max(Mek(mid, olc, None, set()).n("yukseklik", 0), cap / 2 + 8)
        m = Mek(mid, olc, hedef, kullan)
        fn(m)
        asili = asili or (m.asili and (not ayakli or _kapi(ayakli[0][2], ayakli[0][4])[1] == "-Z"))
        parts += m.parts
        by.update({p["id"]: p for p in m.parts})
        dis[mid] = {k: f"{mid}_{v}" for k, v in m.dis.items() if isinstance(v, str)}
        yeni = []
        for i, (c, _k, h, hid, hk) in enumerate(ayakli):
            if i and not isinstance(m.dis.get("b"), list):
                if hid != ayakli[0][3]:
                    sorun.append(f"{mid} hem {ayakli[0][3]} hem {hid} parçasına oturtulmuş: tek \"alt\" bağlantısı yeter, ayakları program yerleştirir")
                cons.remove(c)
                continue
            yer, yon = _kapi(h, hk)
            n = _v(yon)
            duz = [e for e in "XYZ" if e != yon[1]]
            e_x = ex if ex in duz else duz[0]
            x = _v("+" + e_x)
            y = _cross(n, x)
            ayaklar, ters = (m.ayak, False) if not i else (m.dis["b"], True)
            for k, (uc, dx, dy, vid) in enumerate(ayaklar, 1):
                if isinstance(dy, tuple):  # kenara hizalı: menteşe pimi tam plaka kenarının üstünde
                    kenar = h["kutu"]["XYZ".index(_ad(y)[1])] / 2 - dy[1]
                    dy = -kenar if ters else kenar
                    merkez = [v if a == yon[1] else (h["kutu"][2] / 2 if a == "Z" else 0.0) for a, v in zip("XYZ", yer)]
                else:
                    merkez = yer
                ad = f"{mid}_{'b' if ters else 'a'}{k}"
                h["kapi"][ad] = {"yer": [round(q + dx * a + dy * b, 3) + 0.0 for q, a, b in zip(merkez, x, y)], "yon": yon}
                yeni.append({"a": f"{hid}.{ad}", "b": f"{mid}_{uc}", "hizala": [("-" if ters else "+") + e_x, "+X"],
                             **({"tip": "vidali", **vid} if vid else {"tip": "es", "ad": "üstünde kayar"})})
            if ters:  # kapağın tutamağı menteşenin karşı kenarında durur
                for q in cons:
                    for me, o2 in (("a", "b"), ("b", "a")):
                        if q[me] == f"{hid}.ust" and re.search(r"kulp|tutamak|tutamac|kilit|mandal", _tr(q[o2])) and (k2 := by.get(q[o2].split(".")[0].split("#")[0])):
                            dy = max(0.0, h["kutu"]["XYZ".index(_ad(y)[1])] / 2 - max((k2.get("kutu") or [20, 20])[:2]) / 2 - 6)
                            h["kapi"]["karsi"] = {"yer": [round(a + dy * b, 3) + 0.0 for a, b in zip(yer, y)], "yon": yon}
                            q[me] = f"{hid}.karsi"
            if h is parts[0] and not h.get("olcu") and not h.get("hazir") and h["kutu"] and yon == "+Z":  # ölçüsü verilmemiş taban mekanizmanın ayaklarına yetsin
                for q in yeni:
                    if q["a"].startswith(f"{hid}.{mid}_"):
                        g = h["kapi"][q["a"].split(".", 1)[1]]["yer"]
                        h["kutu"] = [k if abs(g[i]) * 2 + 14 <= k else math.ceil((abs(g[i]) * 2 + 40) / 10) * 10.0 for i, k in enumerate(h["kutu"][:2])] + [h["kutu"][2]]
            cons.remove(c)
        cons = cons + yeni + m.cons
    # dışa açılan uçlar (mil_ucu ...) gerçek parçaların kapısına çevrilir
    for c in list(cons):
        for me in ("a", "b"):
            pid, _, kapi = c[me].partition(".")
            if pid.split("#")[0] in ids:
                mid = pid.split("#")[0]
                hedef_uc = dis[mid].get(kapi) or (dis[mid].get("mil_ucu") if c["tip"] == "gecme" else "")
                if hedef_uc:
                    c[me] = hedef_uc
                else:
                    sorun.append(f"{c[me]}: {mid} mekanizmasında böyle bir kapı yok (var olanlar: alt, {', '.join(dis[mid])})")
                    cons.remove(c)
                    break
        if c["tip"] == "gecme" and c in cons and by.get(c["b"].split(".")[0].split("#")[0], {}).get("mek"):
            c["a"], c["b"] = c["b"], c["a"]  # mil hep mekanizmanınki
    if len(parts) and parts[0].get("mek") and not asili and meks:
        pass  # taşıyan parça yok: mekanizmanın ilk parçası zemindir
    return {**st, "parcalar": parts, "baglantilar": cons, "asili": asili, "mek_sorun": sorun, "ham": st}
