"""Bağlantıdan montaj: model yalnız "neyin nesi neye, nasıl bağlı" der; konumu, deliği ve vidayı program hesaplar.

Her parça kendi yerel koordinatındadır: X/Y'de ortalı, alt yüzü Z=0, dönel parçanın ekseni Z. Parçanın kutusundan altı
kapı kendiliğinden doğar (alt, ust, sol, sag, on, arka); ortada olmayan yer için model kapı ekler {"yer", "yon"}.
Kapı yönü parçadan DIŞARI bakar. Bağlantıda iki kapı karşı karşıya gelir:
  oturma   yüz yüze (kaynak, yapıştırma, ağırlıkla oturma)
  vidali   yüz yüze + vidalar: geçiş deliğini, kılavuz deliğini ve cıvatayı program koyar
  es       kapılar çakışır (hazır mekanizmanın delikleri ve boşlukları biçiminde hazırdır); hizala = [a ekseni, b ekseni] paralel
  temas    yerleştirmez, yalnız ikisinin değdiğini söyler (dişli kavraması, kızak yüzü)
  gecme    a = milin ucu, b = deliğin ağzı: mil deliğe `gir` kadar girer, deliği program açar
İkisi de yerleşmiş parçalar arasındaki bağlantı taşımaz, ölçülür (ör. milin ikinci yatağı).
Sorunlar (kim, mesaj) olarak toplanır; kim = parça kimliği ya da "yapi" (yerleşim/bağlantı planı).
"""
import contextlib
import math
import traceback

import cadquery as cq

YON = {"+X": (1, 0, 0), "-X": (-1, 0, 0), "+Y": (0, 1, 0), "-Y": (0, -1, 0), "+Z": (0, 0, 1), "-Z": (0, 0, -1)}
VIDA_BOY = (4, 5, 6, 8, 10, 12, 16, 20, 25, 30, 35, 40, 45, 50, 60, 70, 80, 100, 120)
GECIS = {2: 2.4, 2.5: 2.9, 3: 3.4, 4: 4.5, 5: 5.5, 6: 6.6, 8: 9, 10: 11, 12: 13.5, 16: 17.5, 20: 22, 24: 26}
KILAVUZ = {2: 1.6, 2.5: 2.05, 3: 2.5, 4: 3.3, 5: 4.2, 6: 5, 8: 6.8, 10: 8.5, 12: 10.2, 16: 14, 20: 17.5, 24: 21}


# ------------------------------------------------------------------ küçük vektör/matris yardımcıları
def _add(a, b, k=1.0):
    return tuple(x + k * y for x, y in zip(a, b))


def _dot(a, b):
    return sum(x * y for x, y in zip(a, b))


def _cross(a, b):
    return (a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0])


def _rot(axis, deg):
    n = math.sqrt(_dot(axis, axis))
    x, y, z = (c / n for c in axis)
    c, s = math.cos(math.radians(deg)), math.sin(math.radians(deg))
    t = 1 - c
    return [[t * x * x + c, t * x * y - s * z, t * x * z + s * y],
            [t * x * y + s * z, t * y * y + c, t * y * z - s * x],
            [t * x * z - s * y, t * y * z + s * x, t * z * z + c]]


def _mul(a, b):
    return [[sum(a[i][k] * b[k][j] for k in range(3)) for j in range(3)] for i in range(3)]


def _app(r, v):
    return tuple(sum(r[i][k] * v[k] for k in range(3)) for i in range(3))


def cevir(u, w):
    """u yönünü w'ye getiren en küçük dönüş (parça gereksiz yere yan yatmasın)."""
    c = _dot(u, w)
    if c > 0.99999:
        return [[1, 0, 0], [0, 1, 0], [0, 0, 1]]
    if c < -0.99999:
        return _rot((0, 0, 1) if abs(u[2]) < 0.9 else (1, 0, 0), 180)
    return _rot(_cross(u, w), math.degrees(math.acos(max(-1.0, min(1.0, c)))))


def _yon(v):
    if isinstance(v, str):
        s = v.strip().upper().replace(" ", "")
        s = s if s[:1] in "+-" else "+" + s
        if s not in YON:
            raise ValueError(f"yön '{v}' geçersiz: +X -X +Y -Y +Z -Z")
        return YON[s]
    n = math.sqrt(sum(float(c) ** 2 for c in v)) or 1.0
    return tuple(float(c) / n for c in v)


def _sekil(obj):
    if isinstance(obj, cq.Workplane):
        vals = [v for v in obj.vals() if isinstance(v, cq.Shape)]
        if not any(v.Solids() for v in vals):
            vals = [obj.findSolid()]
        obj = vals[0] if len(vals) == 1 else cq.Compound.makeCompound(vals)
    if not isinstance(obj, cq.Shape) or not obj.Solids():
        raise ValueError("fonksiyon katı döndürmedi (return ile Workplane ver)")
    return obj


class Kurucu:
    """nf.Montaj'ın bağlantıyla yerleştiren yarısı (Montaj bundan türer)."""

    def _kur_hazirla(self):
        if not hasattr(self, "kp"):
            self.kb_cift, self.notlar = set(), []
            self.kp, self.kb, self.sorunlar, self.yuvalar, self.oneri, self.kaba = {}, [], [], [], [], False

    def sorun(self, kim, msg):
        if (kim, msg) not in self.sorunlar:
            self.sorunlar.append((kim, msg))

    def parca(self, pid, uret, kutu=None, kapi=None, renk="govde", malzeme="", kategori="", eksen="", adet=1, dokunma=False):
        """uret: yerel koordinatta katı döndüren fonksiyon. Hata bu parçayla sınırlı kalır, yerine kutusu konur."""
        self._kur_hazirla()
        kutu = [float(v) for v in kutu] if kutu else None
        shp = None
        try:
            shp = _sekil(uret() if callable(uret) else uret)
        except Exception as e:  # noqa: BLE001
            no = next((ln for ln in reversed(traceback.extract_tb(e.__traceback__)) if ln.filename == "model.py"), None)
            src = getattr(self, "kaynak", "").splitlines()
            satir = src[no.lineno - 1].strip() if no and 0 < no.lineno <= len(src) else ""
            self.sorun(pid, f"program hatası {type(e).__name__}: {str(e)[:200]}" + (f" | hatalı satır: {satir}" if satir else ""))
        if shp is None:
            kutu = kutu or [20, 20, 20]
            shp = cq.Workplane("XY").box(*kutu, centered=(True, True, False)).val()
        if len(shp.Solids()) > 1:
            with contextlib.suppress(Exception):
                ss = shp.Solids()
                shp = ss[0].fuse(*ss[1:]).clean()
            n = len(shp.Solids())
            if n > 1:
                self.sorun(pid, f"parça tek katı değil, birbirine değmeyen {n} ayrı gövde çıktı: hepsini gövdeye değdir ya da fazlasını sil")
        bb = shp.BoundingBox()
        got = [bb.xlen, bb.ylen, bb.zlen]
        fark = [abs(g - k) > max(1.0, (0.08 if eksen else 0.04) * k) for g, k in zip(got, kutu)] if kutu else []
        if kutu and any(fark[:2]) and abs(kutu[0] - kutu[1]) < 0.5:  # kanatlı/dişli dönel parça: kutu değil çap ölçülür
            yc = 2 * max(math.hypot(v.x, v.y) for v in shp.tessellate(0.3)[0])
            if abs(yc - kutu[0]) <= max(1.0, (0.08 if eksen else 0.04) * kutu[0]):
                fark[0] = fark[1] = False
            else:
                got[0] = got[1] = yc
        if any(fark):
            self.sorun(pid, "dış ölçü {}x{}x{} mm olmalıydı, çıkan {}x{}x{} mm (X x Y x Z). Çizdiğin: X {:g}..{:g}, "
                       "Y {:g}..{:g}, Z {:g}..{:g}; olması gereken: X ±{:g}, Y ±{:g}, Z 0..{:g}".format(
                           *(f"{v:g}" for v in kutu), *(f"{round(v, 1):g}" for v in got),
                           *(round(v, 1) + 0.0 for v in (bb.xmin, bb.xmax, bb.ymin, bb.ymax, bb.zmin, bb.zmax)),
                           kutu[0] / 2, kutu[1] / 2, kutu[2]))
        # aynı parça başka orijinde çizildiyse yerine çekilir: küçük modelin en sık hatası
        ox, oy = -(bb.xmin + bb.xmax) / 2, -(bb.ymin + bb.ymax) / 2
        # tek sayıda kanatlı parçanın kutu merkezi ekseninden azıcık kaçıktır: o kayma düzeltilmez
        d = (ox if abs(ox) > 0.2 * bb.xlen else 0.0, oy if abs(oy) > 0.2 * bb.ylen else 0.0, -bb.zmin)
        if any(abs(v) > 1e-6 for v in d):
            shp = shp.translate(cq.Vector(*d))
        x, y, z = kutu or got
        kapilar = {"alt": ((0, 0, 0), (0, 0, -1)), "ust": ((0, 0, z), (0, 0, 1)), "sag": ((x / 2, 0, z / 2), (1, 0, 0)),
                   "sol": ((-x / 2, 0, z / 2), (-1, 0, 0)), "on": ((0, -y / 2, z / 2), (0, -1, 0)),
                   "arka": ((0, y / 2, z / 2), (0, 1, 0))}
        for ad, k in (kapi or {}).items():
            try:
                kapilar[str(ad)] = (tuple(float(v) for v in k["yer"]), _yon(k["yon"]))
            except Exception as e:  # noqa: BLE001
                self.sorun("yapi", f"{pid}.{ad} kapısı okunamadı: {e}")
        self.kp[pid] = {"sekil": shp, "kapi": kapilar, "renk": renk, "malzeme": malzeme, "kategori": kategori, "yer": {},
                        "kutu": (x, y, z), "eksen": eksen, "adet": int(adet or 1), "ad_kapi": set(kapi or {}), "dokunma": dokunma}

    def birlestir(self, a, b, tip="oturma", **ek):
        self._kur_hazirla()
        self.kb.append({"a": a, "b": b, "tip": tip, **ek})

    def yuva(self, a, b):
        """b'nin girdiği yeri a'dan oyar: model küçük bir iç içe geçmeyi gideremediyse program yapar."""
        self._kur_hazirla()
        self.yuvalar.append((a, b))

    def _yuva_ac(self, a, b):
        for ka in self.kp[a]["yer"]:
            for kb in self.kp[b]["yer"]:
                w = self.kp[b]["sekil"].moved(self._loc(*self.kp[b]["yer"][kb]))
                self._kes((a, ka, ""), w)

    # -------------------------------------------------------------- yerleşim
    def _uc(self, s):
        """'ayak#2.ust' -> (parça, kopya, kapı)"""
        p, _, kapi = str(s).partition(".")
        pid, _, no = p.partition("#")
        if pid not in self.kp:
            raise KeyError(f"'{pid}' diye parça yok (var olanlar: {', '.join(self.kp)})")
        if kapi not in self.kp[pid]["kapi"]:
            raise KeyError(f"'{pid}' parçasında '{kapi}' kapısı yok (var olanlar: {', '.join(self.kp[pid]['kapi'])})")
        return pid, int(no or 1), kapi

    def _dunya(self, u):
        pid, k, kapi = u
        R, t = self.kp[pid]["yer"][k]
        p, d = self.kp[pid]["kapi"][kapi]
        return _add(_app(R, p), t), _app(R, d)

    def yerlestir(self):
        """Bağlantıları çözer, delik/vida işler, parçaları montaja ekler."""
        self._kur_hazirla()
        if not self.kp:
            return
        bag = []
        for c in self.kb:
            try:
                bag.append({**c, "ua": self._uc(c["a"]), "ub": self._uc(c["b"])})
            except KeyError as e:
                self.sorun("yapi", f"{c['a']} - {c['b']} bağlantısı: {e.args[0]}")
        temas, bag = [c for c in bag if c["tip"] == "temas"], [c for c in bag if c["tip"] != "temas"]
        self.kb_cift = {frozenset((c["ua"][0], c["ub"][0])) for c in bag + temas}
        ilk = next(iter(self.kp))
        self.kp[ilk]["yer"][1] = ([[1, 0, 0], [0, 1, 0], [0, 0, 1]], (0.0, 0.0, 0.0))
        kalan, kapanan = list(bag), []
        ilerledi = True
        while ilerledi:
            ilerledi = False
            for c in list(kalan):
                (pa, ka, _), (pb, kb, _) = c["ua"], c["ub"]
                va, vb = ka in self.kp[pa]["yer"], kb in self.kp[pb]["yer"]
                if not (va or vb):
                    continue
                kalan.remove(c)
                ilerledi = True
                if va and vb:
                    kapanan.append(c)
                    continue
                sabit, yeni = (c["ua"], c["ub"]) if va else (c["ub"], c["ua"])
                p, d = self._dunya(sabit)
                q, e = self.kp[yeni[0]]["kapi"][yeni[2]]
                hedef = tuple(-v for v in d)
                R = cevir(e, hedef)
                if c.get("hizala"):  # iki parçanın verilen yerel eksenleri paralel olsun: d çevresinde döndürülür
                    ha, hb = c["hizala"] if va else c["hizala"][::-1]
                    w = _app(self.kp[sabit[0]]["yer"][sabit[1]][0], _yon(ha))
                    s = _app(R, _yon(hb))
                    R = _mul(_rot(d, math.degrees(math.atan2(_dot(_cross(s, w), d), _dot(s, w)))), R)
                if c.get("don"):
                    R = _mul(_rot(d, float(c["don"])), R)
                gir = float(c.get("gir") or 0) if c["tip"] == "gecme" else 0.0
                t = _add(_add(p, d, -gir), _app(R, q), -1)
                self.kp[yeni[0]]["yer"][yeni[1]] = (R, t)
        kopuk = [pid for pid, p in self.kp.items() if not p["yer"]]
        for pid, p in self.kp.items():
            if not p["yer"]:
                self.sorun("yapi", f"{pid}: hiçbir bağlantısı yok, yeri belli değil. Bir parçaya bağla")
                p["yer"][1] = ([[1, 0, 0], [0, 1, 0], [0, 0, 1]], (0.0, 0.0, 0.0))
        for c in kapanan:
            self._olc(c)
        for pid, p in self.kp.items():
            eksik = [k for k in range(1, p["adet"] + 1) if k not in p["yer"]]
            if eksik and pid not in kopuk:
                self.sorun("yapi", f"{pid} {p['adet']} adet ama {', '.join(f'{pid}#{k}' for k in eksik)} hiçbir yere bağlanmamış: her kopya için "
                                   "ayrı bağlantı yaz")
        if not kopuk:
            self._yon_denetle(bag)
        if self.kaba and not self.sorunlar:
            for c in bag:
                if c["tip"] == "vidali":
                    self._vidali(c)
        if not self.kaba:
            for a, b in self.yuvalar:
                if a in self.kp and b in self.kp:
                    self._yuva_ac(a, b)
            for c in bag:
                if c["ua"][1] in self.kp[c["ua"][0]]["yer"] and c["ub"][1] in self.kp[c["ub"][0]]["yer"]:
                    try:
                        {"gecme": self._gecme, "vidali": self._vidali, "es": self._es}.get(c["tip"], self._oturma)(c)
                    except Exception as e:  # noqa: BLE001
                        self.sorun("yapi", f"{c['a']} - {c['b']} bağlantısı işlenemedi: {type(e).__name__}: {str(e)[:120]}")
        for pid, p in self.kp.items():
            for R, t in p["yer"].values():
                self.ekle(pid, p["sekil"], renk=p["renk"], malzeme=p["malzeme"], kategori=p["kategori"], loc=self._loc(R, t))
        for c in temas:
            self.bagla(c["ua"][0], c["ub"][0])
        zmin = min(s.moved(L).BoundingBox().zmin for p in self.kp.values() for s in [p["sekil"]]
                   for L in [self._loc(*y) for y in p["yer"].values()])
        if zmin < -0.5 and not self.sorunlar:
            alt = [pid for pid, p in self.kp.items() for y in p["yer"].values()
                   if p["sekil"].moved(self._loc(*y)).BoundingBox().zmin < zmin + 0.5]
            if ilk not in alt and not getattr(self, "asili", False):
                self.sorun("yapi", f"{', '.join(alt)} ilk parçanın ({ilk}) alt yüzünden {-zmin:.1f} mm aşağı sarkıyor. İlk parça "
                                   "yere/masaya oturan parça olmalı ya da bağlantı kapısı yanlış")

    @staticmethod
    def _loc(R, t):
        return cq.Location(cq.Plane(origin=t, xDir=tuple(r[0] for r in R), normal=tuple(r[2] for r in R)))

    # -------------------------------------------------------------- ölçüm
    def _yon_denetle(self, bag):
        """Dönel parçalar: yan (yuvarlak) yüzden bağlanmamalı, ekseni araştırmanın dediği yönde olmalı, dönerken çarpmamalı."""
        for c in bag:
            for u, o in ((c["ua"], c["b"]), (c["ub"], c["a"])):
                p = self.kp[u[0]]
                if p["eksen"] and c["tip"] not in ("gecme", "es") and abs(p["kapi"][u[2]][1][2]) < 0.7:
                    self.sorun("yapi", f"{u[0]}.{u[2]}: {u[0]} yuvarlak parça, yan yüzü düz değil, {o} oraya bağlanamaz. {u[0]} için "
                                       "eksenine dik düz uç yüzünü kullan (alt, ust ya da araya eklenen +Z/-Z kapısı)")
        for pid, p in self.kp.items():
            if p["eksen"] not in ("yatay", "dikey"):  # hazır mekanizmanın parçası: yönünü mekanizma verir
                continue
            for R, _t in list(p["yer"].values())[:1]:
                cikan = "dikey" if abs(R[2][2]) > 0.7 else "yatay"
                if cikan != p["eksen"]:
                    kom = next((o for c in bag for u, o in ((c["ua"], c["ub"]), (c["ub"], c["ua"])) if u[0] == pid
                                and not self.kp[o[0]]["eksen"]), None)
                    if not kom:
                        continue  # bağlandığı dönel parça düzelince bu da düzelir
                    if p["eksen"] == "yatay":
                        x, _y, z = self.kp[kom[0]]["kutu"]
                        yer = (f'{kom[0]} parçasına yana bakan şu kapıyı ekle: "kapi": {{"{pid}_yeri": {{"yer": [{x / 2:g}, 0, {z * 0.7:g}], '
                               f'"yon": "+X"}}}} ve bağlantıda {kom[0]}.{kom[2]} yerine {kom[0]}.{pid}_yeri yaz')
                    else:
                        yer = f"{kom[0]}.{kom[2]} yerine {kom[0]}.ust kapısını kullan"
                    self.sorun("yapi", f"{pid} ekseni {cikan} çıktı, {p['eksen']} olmalı. {yer}")
        if not self.kaba:
            return
        for pid, p in self.kp.items():  # aynı parçanın kopyaları üst üste konmuş
            yy = list(p["yer"].items())
            for i, (k, y) in enumerate(yy):
                for n, w in yy[i + 1:]:
                    if p["sekil"].moved(self._loc(*y)).intersect(p["sekil"].moved(self._loc(*w))).Volume() > 5:
                        self.sorun("yapi", f"{pid}#{k} ile {pid}#{n} aynı yerde: her kopyayı taşıyan parçada ayrı bir kapıya bağla")
                        return
        komsu = {frozenset((c["ua"][0], c["ub"][0])) for c in bag}
        ad = list(self.kp)
        for i, a in enumerate(ad):
            for b in ad[i + 1:]:
                pa, pb = self.kp[a], self.kp[b]
                if frozenset((a, b)) in komsu or not (pa["eksen"] or pb["eksen"]) or a == b:
                    continue
                for ya in pa["yer"].values():
                    for yb in pb["yer"].values():
                        s = pa["sekil"].moved(self._loc(*ya)).intersect(pb["sekil"].moved(self._loc(*yb)))
                        if s.Volume() > 5:
                            e = s.BoundingBox()
                            boy = {"X": e.xlen, "Y": e.ylen, "Z": e.zlen}
                            k = min(boy, key=boy.get)
                            self.sorun("yapi", f"{a} ile {b} çarpışıyor: {k} yönünde {boy[k] + 3:.0f} mm uzaklaştır (taşıyan "
                                               "parçayı yükselt, kapının yerini ya da parçanın boyunu/çapını değiştir)")
                            return

    def _es(self, c):
        self.bagla(c["ua"][0], c["ub"][0])

    def _dolu(self, u, nokta):
        """Dünya noktasında bu parça kopyasının malzemesi var mı."""
        R, t = self.kp[u[0]]["yer"][u[1]]
        q = _add(nokta, t, -1)
        yerel = cq.Vector(*(sum(R[k][i] * q[k] for k in range(3)) for i in range(3)))
        p = self.kp[u[0]]  # 2. ve sonraki kopyalarda 1. kopya için açılan delik "boşluk" sayılmaz
        return any(s.isInside(yerel, 1e-6) for s in (p["sekil"] if u[1] == min(p["yer"]) else p.get("ham", p["sekil"])).Solids())

    def _kes(self, u, tool):
        """Dünya koordinatındaki takımı parçadan çıkarır (kopyalarda yalnız 1. kopyadan: geometri ortaktır)."""
        if u[1] != min(self.kp[u[0]]["yer"]) or self.kp[u[0]].get("dokunma"):  # kullanıcının STEP parçası değiştirilmez
            return
        p = self.kp[u[0]]
        p.setdefault("ham", p["sekil"])
        yeni = p["sekil"].cut(tool.moved(self._loc(*p["yer"][u[1]]).inverse))
        if yeni.isValid() and yeni.Volume() > 1e-6:
            p["sekil"] = yeni

    def _olc(self, c):
        (p, d), (q, e) = self._dunya(c["ua"]), self._dunya(c["ub"])
        aci = math.degrees(math.acos(max(-1.0, min(1.0, abs(_dot(d, e))))))
        fark = _add(q, p, -1)
        boy = _dot(fark, d)
        yan = math.sqrt(max(0.0, _dot(fark, fark) - boy * boy))
        if aci > 1:
            self.sorun("yapi", f"{c['a']} ile {c['b']}: yönler {aci:.0f}° farklı, bu bağlantı kapanmıyor")
        elif c["tip"] == "gecme" and yan > 0.2:
            self.sorun("yapi", f"{c['a']} ile {c['b']}: eksenler {yan:.1f} mm kaçık. Kapı yerini ya da parça ölçüsünü düzelt")
        elif c["tip"] == "gecme":
            gir = float(c.get("gir") or 0)
            if abs(-boy - gir) > 1:
                pid = c["ua"][0]
                self.oneri.append({"parca": pid, "boy": round(gir + boy, 2)})
                self.sorun("yapi", f"{c['a']} ile {c['b']}: mil deliğe {-boy:.1f} mm giriyor, {gir:g} mm olmalı. {pid} boyunu "
                                   f"{gir + boy:+.1f} mm değiştir ya da taşıyan kapıların arasını ayarla")
        elif c["tip"] == "es" and yan > 0.2:
            self.sorun("yapi", f"{c['a']} ile {c['b']}: {yan:.1f} mm kaçık. Bu mekanizmanın ayaklarını taşıyan kapıları ve ölçüleri düzelt")
        elif abs(boy) > 0.2:
            self.sorun("yapi", f"{c['a']} ile {c['b']}: yüzler arasında {abs(boy):.1f} mm {'boşluk' if boy > 0 else 'iç içe geçme'} var")

    @staticmethod
    def _eksenler(d):
        """Yüz düzleminin (u, v) eksenleri: Z'ye bakan yüzde X,Y; X'e bakanda Y,Z; Y'ye bakanda X,Z."""
        k = max(range(3), key=lambda i: abs(d[i]))
        e = [(1, 0, 0), (0, 1, 0), (0, 0, 1)]
        u = e[1] if k == 0 else e[0]
        u = _add(u, d, -_dot(u, d))
        n = math.sqrt(_dot(u, u))
        u = tuple(x / n for x in u)
        v = _cross(d, u)
        return u, (v if max(v, key=abs) > 0 else tuple(-x for x in v))

    def _yuzler(self, pid, yon):
        """Parçanın gerçekten var olan düz yüzleri (aynı türden yöne bakan, büyükten küçüğe): kapı buraya taşınabilir."""
        out = []
        for f in self.kp[pid]["sekil"].Faces():
            if f.geomType() != "PLANE":
                continue
            n, m = f.normalAt().toTuple(), f.Center().toTuple()
            if max(abs(v) for v in n) < 0.999 or (abs(n[2]) > 0.5) != (abs(yon[2]) > 0.5):
                continue
            k = max(range(3), key=lambda i: abs(n[i]))
            out.append((f.Area(), "{" + f'"yer": [{", ".join(f"{round(v, 1) + 0.0:g}" for v in m)}], "yon": "{"+" if n[k] > 0 else "-"}{"XYZ"[k]}"' + "}"))
        out.sort(key=lambda q: -q[0])
        return (". Parçanın gerçek düz yüzleri: " + ", ".join(t for _a, t in out[:4])) if out else ""

    def _oturma(self, c):
        """Yüz teması: iki parçanın da temas düzleminde malzemesi olan ortak nokta aranır."""
        ua, ub = c["ua"], c["ub"]
        p, d = self._dunya(ua)
        kut = [self.kp[u[0]]["sekil"].moved(self._loc(*self.kp[u[0]]["yer"][u[1]])).BoundingBox() for u in (ua, ub)]
        lo = [max(getattr(b, k) for b in kut) for k in ("xmin", "ymin", "zmin")]
        hi = [min(getattr(b, k) for b in kut) for k in ("xmax", "ymax", "zmax")]
        u, v = self._eksenler(d)
        ort = tuple((a + b) / 2 for a, b in zip(lo, hi))
        ort = _add(ort, d, _dot(_add(p, ort, -1), d))
        bu, bv = (abs(sum((h - l) * abs(w) for h, l, w in zip(hi, lo, ek))) * 0.49 for ek in (u, v))
        n = 8
        sa = sb = ortak = 0
        for i in range(-n, n + 1):
            for j in range(-n, n + 1):
                m = _add(_add(ort, u, bu * i / n), v, bv * j / n)
                a, b = self._dolu(ua, _add(m, d, -0.15)), self._dolu(ub, _add(m, d, 0.15))
                sa, sb, ortak = sa + a, sb + b, ortak + (a and b)
        if ortak:
            return True
        if not sa or not sb:
            kim, uc = (ua, c["a"]) if not sa else (ub, c["b"])
            yer, yon = self.kp[kim[0]]["kapi"][kim[2]]
            self.sorun(kim[0], f"'{kim[2]}' kapısında ({', '.join(f'{x:g}' for x in yer)}) bağlanacak yüz yok: orada düz bir yüz olmalı "
                               f"ve {c['b'] if uc == c['a'] else c['a']} buna oturacak{self._yuzler(kim[0], yon)}")
        else:
            self.sorun("yapi", f"{c['a']} ile {c['b']} aynı düzlemde ama yüzleri üst üste gelmiyor (temas alanı 0)")
        return False

    def _gecme(self, c):
        ua, ub = c["ua"], c["ub"]  # a = mil ucu, b = delik ağzı
        cap, gir = float(c.get("cap") or 0), float(c.get("gir") or 0)
        if cap <= 0 or gir <= 0:
            self.sorun("yapi", f"{c['a']} - {c['b']}: gecme için cap ve gir (mm) gerekli")
            return
        p, d = self._dunya(ua)
        u, v = self._eksenler(d)
        cev = [_add(tuple(0.0 for _ in p), u, math.cos(k * math.pi / 4)) for k in range(8)]
        cev = [_add(w, v, math.sin(k * math.pi / 4)) for k, w in enumerate(cev)]
        ic = _add(p, d, -min(1.0, gir / 2))
        ince = sum(self._dolu(ua, _add(ic, w, cap * 0.42)) for w in cev)
        kalin = sum(self._dolu(ua, _add(ic, w, cap * 0.65)) for w in cev)
        if ince >= 6 and kalin > 2:  # uç kalın bırakılmış: deliğe giren boyu program mil çapına tornalar
            geri = cq.Vector(*(-x for x in d))
            taban = cq.Vector(*_add(p, d, 0.5))
            self._kes(ua, cq.Solid.makeCylinder(500, gir + 0.5, taban, geri).cut(cq.Solid.makeCylinder(cap / 2, gir + 0.5, taban, geri)))
            kalin = sum(self._dolu(ua, _add(ic, w, cap * 0.65)) for w in cev)
            if kalin <= 2:
                self.notlar.append(f"{ua[0]}: ucu Ø{cap:g}x{gir:g} mm mil olarak program inceltti")
        if ince < 6 or kalin > 2:
            ne = "orada malzeme yok" if ince < 6 else f"mil Ø{cap:g}'ten kalın"
            self.sorun(ua[0], f"'{ua[2]}' kapısında Ø{cap:g} mil ucu olmalı, en az {gir:g} mm boyunca: {ne}")
        q, e = self._dunya(ub)
        agiz = _add(q, e, -min(1.0, gir / 2))
        et = sum(self._dolu(ub, _add(agiz, w, cap * 0.62)) for w in cev)
        if et < 6:
            self.sorun(ub[0], f"'{ub[2]}' kapısında Ø{cap:g} mil için göbek/et yok: kapının çevresinde en az Ø{cap * 1.6:.0f} dolu malzeme "
                              f"olmalı, {gir:g} mm derin (deliği program açar)")
        tool = cq.Solid.makeCylinder((cap + 0.1) / 2, gir + 0.3 + 0.5, cq.Vector(*_add(q, e, 0.5)),
                                     cq.Vector(*(-x for x in e)))
        self._kes(ub, tool)
        self.bagla(ua[0], ub[0])
        # milin serbest boyu başka bir parçanın (ör. braket kolu) içinden geçiyorsa geçiş deliğini de program açar
        boy = 0.0
        while boy < 400 and self._dolu(ua, _add(p, d, -boy - 0.5)) and sum(
                self._dolu(ua, _add(_add(p, d, -boy - 0.5), w, cap * 0.65)) for w in cev[::2]) < 2:
            boy += 1.0
        if boy > gir:
            gecis = cq.Solid.makeCylinder(cap / 2 + 0.5, boy, cq.Vector(*p), cq.Vector(*(-x for x in d)))
            for pid, o in self.kp.items():
                if pid in (ua[0], ub[0]):
                    continue
                for k in o["yer"]:
                    if o["sekil"].moved(self._loc(*o["yer"][k])).intersect(gecis).Volume() > 1e-3:
                        self._kes((pid, k, ""), gecis)

    def _kalinlik(self, u, p, d, en=60.0):
        """p'den d yönünde kesintisiz malzeme kalınlığı."""
        k, adim = 0.0, 0.25
        while k < en and self._dolu(u, _add(p, d, k + 0.1)):
            k += adim
        return k

    def _vidali(self, c):
        if not self._oturma(c):
            return
        import nf_cad as nf
        ua, ub = c["ua"], c["ub"]
        p, d = self._dunya(ua)
        u, v = self._eksenler(d)
        if c.get("hizala"):  # vida aralığı dünyaya değil, a parçasının verilen eksenine göre
            u = _app(self.kp[ua[0]]["yer"][ua[1]][0], _yon(c["hizala"][0]))
            v = _cross(d, u)
        M = min(GECIS, key=lambda m: abs(m - nf._m(c.get("M") or 4)))
        adet = max(1, min(12, int(c.get("adet") or 4)))
        ar = c.get("aralik") or 0
        ar = [float(x) for x in (ar if isinstance(ar, (list, tuple)) else [ar, ar])][:2] or [0.0]
        ar = ar if len(ar) == 2 else ar * 2
        if adet == 1:
            yerler = [(0.0, 0.0)]
        elif adet == 2:
            yerler = [(ar[0] / 2, ar[1] / 2), (-ar[0] / 2, -ar[1] / 2)] if not (ar[0] and ar[1] and c.get("duz")) else []
            yerler = yerler or [(ar[0] / 2, 0), (-ar[0] / 2, 0)]
        elif adet == 4 and not c.get("daire"):
            yerler = [(i * ar[0] / 2, j * ar[1] / 2) for i in (1, -1) for j in (1, -1)]
        else:
            r = float(c.get("daire") or ar[0]) / 2
            yerler = [(r * math.cos(2 * math.pi * k / adet), r * math.sin(2 * math.pi * k / adet)) for k in range(adet)]
        def yer_var(q, y, a, b):  # vida deliğinin çevresi de dolu olmalı: kenardan taşan vida sayılmaz
            m = _add(_add(_add(p, u, a), v, b), d, y)
            return self._dolu(q, m) and all(self._dolu(q, _add(m, e, i * 0.75 * M)) for e in (u, v) for i in (1, -1))

        def dolu_mu(a, b):
            return yer_var(ua, -0.3, a, b) and yer_var(ub, 0.3, a, b)

        def iyi(yy):
            return all(dolu_mu(*y) for y in yy) and all(math.dist(a, b) >= 2.2 * M for n, a in enumerate(yy) for b in yy[n + 1:])
        if not iyi(yerler) and adet > 1 and not c.get("daire"):
            # verilen aralık yüze sığmıyor ya da boşluğa geliyor: iki parçada da eti olan en yakın aralığı program bulur
            kut = [self.kp[q[0]]["sekil"].moved(self._loc(*self.kp[q[0]]["yer"][q[1]])).BoundingBox() for q in (ua, ub)]
            enb = [min(abs(b.xlen * w[0]) + abs(b.ylen * w[1]) + abs(b.zlen * w[2]) for b in kut) for w in (u, v)]
            bas = [abs(max((y[i] for y in yerler), key=abs)) for i in (0, 1)]
            isaret = [tuple((y[i] > 0) - (y[i] < 0) for i in (0, 1)) for y in yerler]
            adim = [[bas[i]] + [k * 1.0 for k in range(int(M), int(enb[i] / 2) + 1, 2)] if any(q[i] for q in isaret) else [0.0]
                    for i in (0, 1)]
            aday = sorted(((x, y) for x in adim[0] for y in adim[1]), key=lambda q: math.dist(q, bas))
            for x, y in aday if adet in (2, 4) else ():
                yer = [(q[0] * x, q[1] * y) for q in isaret]
                if min(math.dist(a, b) for n, a in enumerate(yer) for b in yer[n + 1:]) >= 2.2 * M and all(dolu_mu(*q) for q in yer):
                    yerler = yer
                    break
            else:  # dar ayak (dik plakanın altı): dört vida sığmıyorsa uzun yönde iki vida
                for i in sorted((0, 1), key=lambda i: -enb[i]):
                    cift = [((k, 0.0), (-k, 0.0)) if i == 0 else ((0.0, k), (0.0, -k)) for k in range(int(enb[i] * 0.3), math.ceil(1.1 * M) - 1, -1)]
                    if y := next((y for y in cift if all(dolu_mu(*q) for q in y)), None):
                        yerler = list(y)
                        break
        bos = []
        if self.kaba:  # iskelet aşaması: yalnız vidalar iki yüzün üstüne düşüyor mu
            for a, b in yerler:
                for q, y, ad in ((ua, -0.3, c["a"]), (ub, 0.3, c["b"])):
                    if not yer_var(q, y, a, b):
                        bos.append((a, b, ad))
                        break
            yerler_say, yerler = len(yerler), []
        else:
            yerler_say = len(yerler)
        for a, b in yerler:
            m = _add(_add(p, u, a), v, b)
            ta, tb = self._kalinlik(ua, m, tuple(-x for x in d)), self._kalinlik(ub, m, d)
            va = yer_var(ua, -0.3, a, b)
            if ta < 0.5 or tb < 0.5 or not va or not yer_var(ub, 0.3, a, b):
                bos.append((a, b, c["a"] if ta < 0.5 or not va else c["b"]))
                continue
            # baş ince parçanın dış yüzünde durur, vida kalına girer
            ince, kalin, t, der, yon = (ub, ua, tb, ta, d) if tb <= ta else (ua, ub, ta, tb, tuple(-x for x in d))
            if t > 40:
                self.sorun(ince[0], f"vida yerinde ({a:g}, {b:g}) et {t:.0f} mm: vidanın geçmesi için ince flanş/ayak gerekir")
                continue
            tut = min(der - (0.5 if der > 2 * M else 0), 2.5 * M)
            L = next((x for x in reversed(VIDA_BOY) if x <= t + tut), VIDA_BOY[0])
            ust = _add(m, yon, t)
            ters = cq.Vector(*(-x for x in yon))
            self._kes(ince, cq.Solid.makeCylinder(GECIS[M] / 2, t + 1, cq.Vector(*_add(ust, yon, 0.5)), ters))
            self._kes(kalin, cq.Solid.makeCylinder(KILAVUZ[M] / 2, min(der + 0.5, L - t + 1.0) + 0.0, cq.Vector(*m), ters))
            ad = f"VIDA_M{M:g}x{L}"
            R = cevir((0, 0, 1), yon)
            self.ekle(ad, nf.civata_din912(M, L) if ad not in self.parcalar else None, renk="celik", kategori="baglanti",
                      malzeme="Çelik 8.8", loc=self._loc(R, ust))
            self.izin(ad, ua[0])
            self.izin(ad, ub[0])
        if bos:
            a, b, kim = bos[0]
            q = ua if kim == c["a"] else ub
            if not self.kaba:  # iskelet doğruydu, çizilen parçada vida yeri yok: modelleme ajanı ekler
                R, t = self.kp[q[0]]["yer"][q[1]]
                nok = [_add(_add(_add(p, u, x), v, y), t, -1) for x, y, k in bos if k == kim]
                yerel = ["(" + ", ".join(f"{round(sum(R[k][i] * m[k] for k in range(3)), 1) + 0.0:g}" for i in range(3)) + ")" for m in nok]
                self.sorun(q[0], f"vida yerleri boş ya da kenarda: {', '.join(yerel)} noktalarının çevresi en az Ø{2.5 * M:g} dolu olmalı "
                                 f"(köşeye vida kulesi ya da kulak ekle, içeri {2 * M:g} mm derin)"
                                 + self._yuzler(q[0], self.kp[q[0]]["kapi"][q[2]][1]))
                return
            self.sorun("yapi", f"{c['a']} - {c['b']}: {len(bos)}/{yerler_say} vida boşa geliyor (merkezden {a:g}, {b:g} mm noktasında "
                               f"{kim.split('.')[0]} yok). aralik değerini küçült ya da kapıyı yüzün ortasına al: iki parça da vidaların altında dolu olmalı")
