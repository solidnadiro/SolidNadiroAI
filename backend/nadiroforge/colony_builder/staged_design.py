"""Aşamalı ajanlarla montaj: küçük modelle de doğru bağlanan montaj.

Tek modelden her şeyi birden istemek yerine her ajan tek küçük iş yapar ve TEMİZ bellekle başlar; aralarında yalnız
kısa dosyalar taşınır:
  1. Araştırma ajanı: temel mekanizma bilgimize ve internete bakar -> sablon.json (hangi parça neye, nasıl bağlanır)
  2. Kurucu ajan: şablondan parçaların dış ölçüsünü, bağlantı kapılarını ve bağlantıları yazar -> yapi.json
     Konum yazmaz; konumu, geçiş deliğini, kılavuzu ve vidayı program hesaplar (scripts/cad_worker/nf_kur.py).
  3. Modelleme ajanı: her parçayı ayrı çağrıda, yalnız o parçanın ölçüsü ve kapılarıyla çizer -> parcalar_kod/<id>.py
Her adımı program ölçer (dış ölçü, kapıda malzeme, eksen, temas, çakışma) ve hatayı sayıyla yalnız ilgili ajana verir.
Şekil serbesttir; yalnız bağlantılar denetlenir. Yarıda kalırsa dosyalardan sürer.
"""
from __future__ import annotations

import ast
import base64
import hashlib
import json
import re
import subprocess
import unicodedata
from pathlib import Path
from typing import Callable

from . import free_design as FD
from . import knowledge as K
from . import mechanisms as M
from . import tree as T

LLM = Callable[[list[dict], int], str]

QUERY = """Ürün: {prompt}
Bu üründeki parçaların birbirine gerçekte nasıl bağlandığını internette arayacağız.
Yalnız JSON döndür: {{"sorgu": ["2 ya da 3 kısa İngilizce arama, ör. how is a fan blade attached to a motor shaft"]}}"""

RESEARCH = """Sen araştırma ajanısın. Aşağıdaki ürünün parçalarının birbirine NASIL bağlandığını belirle. Ölçü hesabı ve çizim yapma.

# Ürün
{prompt}
{user_parts}
# Temel bağlantı bilgisi
{known}
{mek}{web}
Yalnız JSON döndür:
{{"parcalar": [{{"id": "taban", {mekalan}"gorev": "tek cümle", "adet": 1, "olcu": "", "eksen": ""}}],
 "baglantilar": [{{"a": "parça", "b": "parça", "tip": "vidali | gecme | oturma", "aciklama": "hangi yüz/uç nereye, hangi yönde"}}]}}
tip: vidali = yüz yüze ve vidalı, gecme = mil/çubuk ucu deliğe girer, oturma = yüz yüze kaynak/yapıştırma/sıkı oturma.
olcu: kullanıcının bu parça için yazdığı BÜTÜN ölçü ve ayrıntılar, aynen (ör. "Ø40x50 gövde, Ø5x15 mil", "5 kanat"); yoksa boş.
adet: birbirinin aynı parçalar (iki yan duvar, dört ayak) TEK parça yazılır, adedi buraya. id tekil olsun: "yan_duvar".
eksen: yalnız silindirik/dönel parçada (motor, mil, pervane, dişli, tekerlek) yaz: çalışırken ekseni "yatay" mı "dikey" mi
(ör. masaüstü fanda hava öne üflendiği için motor ve pervane yatay). Öteki parçalarda boş bırak.
En altta yere oturan parça ilk sırada. Vidaları parça olarak yazma, program koyar. Her parça en az bir bağlantıda geçsin.
Kullanıcının saydığı parçaları ve ölçüleri değiştirme; gerçekten gerekmeyen parça ekleme."""

MEK = """
# Hazır mekanizmalar (parçalarını, millerini, yataklarını ve vidalarını program doğru ölçüyle kurar)
{katalog}
Ürünün bir bölümü bunlardan birine uyuyorsa o bölümü TEK parça olarak yaz ve "mek" alanına adını AYNEN koy, normal parçada "mek" boş kalır: {{"id": "on_aks", "mek": "teker_aks", "gorev": "ön aks", "adet": 1, "olcu": "kullanıcının verdiği ölçüler"}}.
Mekanizmanın içindeki parçaları (mil, yatak, tekerlek, dişli...) ayrıca YAZMA. Mekanizmayı taşıyan parçaya bir bağlantı yeter.
İki aks gibi tekrarları ayrı id ile yaz (on_aks, arka_aks). Uymayan bölümü normal parça olarak yaz.
"""

PORTS = """Her parça kendi yerel koordinatında (mm): X/Y'de ortalı, alt yüzü Z=0. "kutu": [X, Y, Z] tam dış ölçü.
Kapı = parçanın yüzündeki bağlantı noktası. Her parçada hazır kapılar vardır: "alt" (Z=0 yüzü), "ust" (en üst yüz),
"sag" (+X yüzü), "sol" (-X), "on" (-Y), "arka" (+Y); hepsi yüzün ortasında. Çoğu bağlantı için bunlar yeter.
Yüzün başka bir yeri gerekiyorsa parçaya adıyla ekle: "kapi": {"motor_yeri": {"yer": [40, 0, 60], "yon": "+X"}}, bağlantıda "govde.motor_yeri" yaz. Yer parçanın gerçek yüzünde, yön dışarı bakar.
Ör. X'i 100, kolları 5 mm olan U braketin iç kol yüzü: {"yer": [45, 0, 60], "yon": "-X"}.
Dönel parça (motor, mil, pervane, dişli, tekerlek) her zaman DİK çizilir, ekseni Z; montajda program yatırır. Onda "kapi" yazma:
"alt" = arka/alt yüz, "ust" = en uçtaki yüz (mil varsa milin ucu). Gövdesi basit silindirlerden oluşuyorsa kutu yerine
"kademe": [[çap, boy], ...] yaz, alttan üste. Ör. Ø30x40 gövde ve ucunda Ø6x20 mil: [[30, 40], [6, 20]]."""

STRUCT = """Sen kurucu ajansın. Şablondan montajın iskeletini yaz: parçaların dış ölçüsü ve bağlantıları. Konum yazma, program hesaplar.

# Ürün
{prompt}

# Şablon (araştırma ajanından)
{template}

# Kurallar
{ports}
Bağlantı tipleri:
- vidali: iki yüz karşı karşıya gelir. "M": vida, "adet": 2-4, "aralik": [u, v] vida merkezleri arası mm. Küçük yüze sığmalı.
- gecme: "mil" = milin ucundaki kapı, "delik" = deliğin ağzındaki kapı. "cap": mil çapı, "gir": deliğe giren boy. Deliği program açar.
- oturma: iki yüz karşı karşıya gelir, vidasız.
Yatay eksenli parça, taşıyan parçanın YAN yüzüne (sag, sol, on, arka ya da yana bakan kapı) bağlanır. Dönen parça çevresine çarpmamalı.
Şablondaki id'leri ve ölçüleri aynen kullan; ölçüsü verilmeyen parçaya makul ölçü ver. "adet" 1'den çoksa kopyalar duvar#1, duvar#2 diye bağlanır, her kopya için ayrı bağlantı: zeminde "kapi" ile iki yer aç.
İki yandan yataklanan mil: {{"mil": "mil.alt", "delik": "duvar#1.sag"}} ve {{"mil": "mil.ust", "delik": "duvar#2.sol"}}, ikisinde gir = duvar kalınlığı.
Mil boyunca ortada duran parça: "mil": "mil.ust", "gir": mil ucundan parçanın uzak yüzüne kadar olan boy (parçadan uzun olabilir).
Standart parça için "hazir" yaz: {ready}
{mek}{user_parts}
# Örnek (başka bir ürün: gövdeye yatay bağlı motor ve tekerlek)
{{"parcalar": [
 {{"id": "govde", "gorev": "tabla ve sağ kenarında dikey duvar", "kutu": [80, 60, 70], "malzeme": "Alüminyum", "renk": "govde", "uretim": "CNC"}},
 {{"id": "motor", "gorev": "gövde ve mil", "kademe": [[30, 40], [6, 20]], "malzeme": "Çelik", "renk": "celik", "uretim": "hazır"}},
 {{"id": "teker", "gorev": "Ø50 tekerlek, ortada Ø16 göbek", "kutu": [50, 50, 14], "malzeme": "Plastik", "renk": "siyah", "uretim": "3B baskı"}}],
"baglantilar": [
 {{"a": "govde.sag", "b": "motor.alt", "tip": "vidali", "M": 3, "adet": 4, "aralik": [16, 16]}},
 {{"mil": "motor.ust", "delik": "teker.alt", "tip": "gecme", "cap": 6, "gir": 12}}]}}
{feedback}
İlk parça yere oturan parça olsun. Yalnız JSON döndür."""

MEK_STRUCT = """
# Şablondaki hazır mekanizmalar ("mek" olanlar): kutu ve kademe yazma, yalnız bilinen ölçüleri sayı olarak ver
{katalog}
Yazımı: {{"id": "on_aks", "mek": "teker_aks", "olcu": {{"mil": 6, "teker": 40, "teker_en": 12}}}}
Taşıyan parçaya tek bağlantı: {{"a": "sasi.on_yer", "b": "on_aks.alt", "tip": "vidali"}}; ayakların ve vidaların yerini program bulur. Kapı mekanizmanın ortasına denk gelir:
şasinin altında öndeki aks için sasi'ye "kapi": {{"on_yer": {{"yer": [55, 0, 0], "yon": "-Z"}}}} ekle, arkadaki için x = -55.
Mekanizmanın miline geçen parça: {{"mil": "motor_grubu.mil_ucu", "delik": "pervane.alt", "tip": "gecme", "cap": 5, "gir": 12}}. Mekanizmanın içindeki parçaları ayrıca yazma.
"""

STEP_NOT = """
# Kullanıcının gerçek parçaları (STEP). Kullanılanı "dosya": "ad.step" ile yaz, kutu yazma, biçimini değiştirme:
{liste}
"""

EK_ADIM = """
# Adım adım kuruluyor. Şu parçalar kuruldu ve ölçüldü, onları yeniden yazma:
{kurulu}
Bu adımda YALNIZ şu parçaları ve bağlantılarını yaz: {yeni}
Kurulu bir parçanın yüzünde yeni kapı gerekiyorsa: "kapi_ekle": {{"govde": {{"raf_yeri": {{"yer": [0, 0, 80], "yon": "+Z"}}}}}}."""

LOOK = """Sen denetçi ajansın. Resimde programın kurduğu montaj var (solda önden çapraz, sağda arkadan çapraz görünüş).
# İstenen ürün
{prompt}
# Yeniden çizilebilecek parçalar (ad: şu anki hali)
{parts}
Konumlar, bağlantılar ve vida delikleri ölçüldü: delik, vida, konum ya da ölçü değişikliği isteme; şekli yeterli olan düz plakayı seçme. Yalnız BİÇİMİ görevine uymayan ya da gerçek ürüne göre fazla kaba kalan parçaları seç (en çok 3).
Her biri için modelleme ajanına somut, çizilebilir tek istek yaz (ör. "kolların dış köşelerini 8 mm yuvarla, ortalarına 20x30 pencere aç").
Yalnız JSON döndür: {{"duzelt": [{{"parca": "ad", "ne": "istek"}}]}}. Hepsi iyiyse {{"duzelt": []}}."""

FEEDBACK = """
# Önceki iskeletin
{old}
# Program kurdu ve ölçtü, bulduğu hatalar
{issues}
Bu hataları gider, çalışan kısımları aynen koru, iskeletin TAMAMINI yeniden yaz."""

PART = """Sen modelleme ajanısın. CadQuery ile TEK bir parça çiz.

# Parça: {pid}
{gorev}
Malzeme: {malzeme}
Dış ölçü: X={x:g}, Y={y:g}, Z={z:g} mm. X/Y'de ortalı, alt yüzü Z=0, üstü Z={z:g}. Dönel parçanın ekseni Z.
Hiçbir şey bu kutunun dışına taşmasın: X {x0:g}..{x1:g}, Y {y0:g}..{y1:g}, Z 0..{z:g}.
{olcu}{ipucu}# Bağlantılar (montaj bunlara göre kurulacak, bu noktalarda malzeme tam olmalı)
{ports}
Bağlantı vidalarının ve geçen milin deliklerini ÇİZME, program açar. Öteki parçaları çizme.

# Yazım
Yalnız parca() fonksiyonunu tek ```python``` bloğunda yaz. cq, nf ve math hazır; import, yardımcı fonksiyon tanımı, dosya kaydı ve
yorum satırı yazma, kod kısa olsun:
def parca():
    g = nf.blok(-20, 20, -15, 15, 0, 5)              # x0, x1, y0, y1, z0, z1
    g = g.union(nf.silindir(16, 5, 25))              # çap, z0, z1 (ekseni Z)
    g = g.union(nf.silindir(6, -20, 20, yer=(0, 15), eksen="X"))   # yatay silindir: yer = (y, z)
    g = g.cut(nf.blok(7, 17, -5, 5, 0, 5))
    return g
Hazır yardımcılar: nf.blok, nf.silindir, nf.cevrede(sekil, n) = Z çevresinde n kopya, nf.pervane(cap, boy, gobek, n, aci) = eğik kanatlı
pervane, nf.u_braket(x, y, z, t), nf.l_braket(x, y, z, t), nf.acik_kutu(x, y, z, t), nf.disli(modul, dis, boy), nf.guvenli_pah(g, "|Z", 1). Serbest şekil için düz cadquery de yazabilirsin. Sonuç tek katı olsun.
{feedback}"""

PART_FIX = """
# Önceki kodun
```python
{code}
```
# Program çizdi ve ölçtü, bulduğu hatalar
{issues}
Hataları gider, iyi kısımları koru."""

READY = {"nema_motor": "nf.nema_motor(17, 40, 24)", "rulman": "nf.rulman(kod=\"608\")", "disli": "nf.disli(1, 20, 8)",
         "gt2_kasnak": "nf.gt2_kasnak(20, 6)", "sigma_profil": "nf.sigma_profil(20, 200)", "kutu_profil": "nf.kutu_profil(40, 40, 2, 500)",
         "boru": "nf.boru(30, 2, 100)", "pervane": "nf.pervane(cap=100, boy=15, gobek=20, n=5, aci=30)"}
TYPES = {"vida": "vidali", "civata": "vidali", "bolt": "vidali", "screw": "vidali", "gec": "gecme", "mil": "gecme", "shaft": "gecme",
         "press": "gecme", "fit": "gecme"}
COLORS = ("govde_acik", "alu", "celik", "mavi", "vurgu", "sari", "yesil", "pirinc", "ahsap", "beyaz", "siyah", "govde")
TIP_AD = {"vidali": "vidalanır", "gecme": "geçirilir", "oturma": "oturtulur"}


def _ascii(s: str) -> str:
    s = str(s).replace("ı", "i").replace("İ", "I")
    s = unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode()
    return re.sub(r"\W+", "_", s).strip("_")


def json_from(text: str) -> dict:
    t = re.sub(r"<think>.*?</think>", "", text or "", flags=re.S)
    m = re.search(r"\{.*\}", t, re.S)
    if not m:
        return {}
    ham = re.sub(r"(?m)(?<![:\"])//[^\n\"]*$", "", m.group(0))
    ham = re.sub(r'"\w+"\s*:\s*("\w+"\s*:)', r"\1", ham)  # küçük model: "olcu": "kutu": [..]
    for cand in (m.group(0), re.sub(r",\s*([}\]])", r"\1", ham)):
        try:
            d = json.loads(cand)
            return d if isinstance(d, dict) else {}
        except ValueError:
            continue
    return {}


def _uc(s) -> str:
    """'Üst Braket#2.Ön Yüz' -> 'Ust_Braket#2.On_Yuz'; kapı yazılmamışsa boş kalır, program söyler."""
    p, _, k = re.sub(r"\.kapi(?:lar)?[#\[.](\d+)\]?$", r".kapi_\1", str(s or "")).partition(".")
    pid, _, no = p.partition("#")
    return _ascii(pid) + (f"#{int(no)}" if no.strip().isdigit() else "") + "." + _ascii(k)


def structure_from(text: str) -> dict:
    """Kurucu ajanın JSON'u -> temiz iskelet. Parça ya da bağlantı yoksa {}."""
    d = json_from(text)
    parts, seen = [], set()
    for p in d.get("parcalar") or []:
        if not isinstance(p, dict) or not (pid := _ascii(p.get("id") or "")) or pid in seen:
            continue
        seen.add(pid)
        if tur := M.tur(p.get("mek")):
            o = p.get("olcu")
            parts.append({"id": pid, "adet": 1, "gorev": str(p.get("gorev") or ""), "kutu": None, "kapi": {}, "malzeme": "", "renk": "", "uretim": "",
                          "kademe": [], "hazir": "", "mek": tur, "olcu_mek": {_ascii(k).lower(): v for k, v in o.items()} if isinstance(o, dict) else {}})
            continue
        try:
            kutu = [abs(float(v)) for v in p.get("kutu") or []]
        except (TypeError, ValueError):
            kutu = []
        kad = p.get("kademe")
        try:
            kad = [[abs(float(c)), abs(float(b))] for c, b in kad] if kad else []
            kad = kad if all(c > 0 and b > 0 for c, b in kad) else []
        except (TypeError, ValueError):
            kad = []
        if kad:
            cap = max(c for c, _b in kad)
            kutu = [cap, cap, round(sum(b for _c, b in kad), 3)]
        ham = p.get("kapi") or p.get("kapilar") or {}
        if isinstance(ham, list):  # adsız liste: kapi_0, kapi_1 ... (bağlantıda da böyle yazıyorlar)
            ham = {str(k.get("ad") or k.get("id") or f"kapi_{i}"): k for i, k in enumerate(ham) if isinstance(k, dict)}
        p = {**p, "kapi": ham}
        kapi = {_ascii(k): v for k, v in (p.get("kapi") or {}).items() if isinstance(v, dict)} if isinstance(p.get("kapi"), dict) else {}
        hazir = str(p.get("hazir") or "").strip()
        if not hazir and str(p.get("uretim") or "").strip().startswith("nf."):  # hazır parçayı "uretim" alanına yazmış
            hazir, p["uretim"] = str(p["uretim"]).strip(), ""
        if kad and re.search(r"pervane|impeller|fan_kanad", f"{pid} {hazir}".lower()):  # kanatlı parça düz disk olmaz: kademe yalnız ölçü verir
            kutu, kad = [kutu[0], kutu[0], kad[0][1]], []
        m = re.fullmatch(r"(?:nf\.)?(\w+)\(([\w\s.,=\"'-]*)\)", hazir)
        ad = re.search(r"\d+", str(p.get("adet") or ""))
        dosya = Path(str(p.get("dosya") or "")).name
        parts.append({"dosya": dosya} if dosya else {})
        parts[-1].update({"id": pid, "adet": max(1, min(24, int(ad.group(0)))) if ad else 1, "gorev": str(p.get("gorev") or ""), "kutu": kutu if len(kutu) == 3 and min(kutu) > 0 else None,
                      "kapi": kapi, "malzeme": str(p.get("malzeme") or ""), "renk": str(p.get("renk") or "govde"),
                      "uretim": str(p.get("uretim") or ""),
                      "kademe": kad,
                      "hazir": f"nf.kademeli({kad!r})" if kad else f"nf.{m.group(1)}({m.group(2)})" if m and m.group(1) in READY else ""})
    cons = []
    for c in d.get("baglantilar") or []:
        if isinstance(c, dict) and c.get("mil") and c.get("delik"):
            c = {**c, "a": c["mil"], "b": c["delik"], "tip": "gecme"}
        if not isinstance(c, dict) or not c.get("a") or not c.get("b"):
            continue
        tip = _ascii(c.get("tip") or "").lower()
        tip = tip if tip in TIP_AD else next((v for k, v in TYPES.items() if k in tip), "oturma")
        rec = {"a": _uc(c["a"]), "b": _uc(c["b"]), "tip": tip}
        turler = {p["id"]: p.get("mek") for p in parts}
        if all(q["b" if me == "a" else "a"].split(".")[0].split("#")[0] in turler for q in (rec,) for me in ("a", "b")):
            for me, o in (("a", "b"), ("b", "a")):  # kapı adı yazılmamış: a parçası b'nin üstüne oturur, mekanizma hep altından bağlanır
                if rec[me].endswith("."):
                    m, mo = turler[rec[me].split(".")[0].split("#")[0]], turler[rec[o].split(".")[0].split("#")[0]]
                    rec[me] += "mil_ucu" if m and tip == "gecme" else "alt" if m or (me == "a" and not mo) else "ust"
        for k in ("M", "adet", "cap", "gir", "don", "daire"):
            m = re.search(r"-?\d+(?:\.\d+)?", str(c.get(k) if c.get(k) is not None else ""))
            if m:
                rec[k] = float(m.group(0))
        ar = c.get("aralik")
        ar = ar if isinstance(ar, list) else [ar, ar]
        if all(isinstance(v, (int, float)) for v in ar) and len(ar) == 2:
            rec["aralik"] = [float(v) for v in ar]
        cons.append(rec)
    ek = {_ascii(k): {_ascii(a): v for a, v in kk.items() if isinstance(v, dict)} for k, kk in (d.get("kapi_ekle") or {}).items()
          if isinstance(kk, dict)} if isinstance(d.get("kapi_ekle"), dict) else {}
    return {"parcalar": parts, "baglantilar": cons, **({"kapi_ekle": ek} if ek else {})} if parts and (cons or len(parts) == 1) else {}


STD = ("alt", "ust", "sag", "sol", "on", "arka")


def normalize(p: dict) -> dict:
    """Küçük modelin sık koordinat kaymalarını düzeltir: ortalı Z, eksen Z yerine Y/X, hazır kapıyı yeniden tanımlama."""
    if p.get("mek"):
        return p
    kapi = {}
    for ad, k in p["kapi"].items():
        try:
            yer = [float(v) for v in k["yer"]]
            yon = str(k["yon"]).strip().upper()
            yon = yon if yon[:1] in "+-" else "+" + yon
            if len(yer) == 3 and yon in ("+X", "-X", "+Y", "-Y", "+Z", "-Z"):
                kapi[ad] = {"yer": yer, "yon": yon}
        except (KeyError, TypeError, ValueError):
            continue
    kutu = p["kutu"]
    if kutu and p.get("eksen") and abs(kutu[0] - kutu[1]) > 0.5:  # dönel parça: eşit iki ölçü çap, kalan boy
        k = 1 if abs(kutu[0] - kutu[2]) <= 0.5 else (0 if abs(kutu[1] - kutu[2]) <= 0.5 else None)
        if k is not None:
            eski, cap = kutu, kutu[2]
            kutu = [cap, cap, eski[k]]
            for q in kapi.values():
                y = q["yer"]
                ofs = eski[k] / 2 if min(v["yer"][k] for v in kapi.values()) < -0.1 or abs(y[k]) <= eski[k] / 2 else 0.0
                y[k], y[2] = 0.0, y[k] + ofs
                q["yon"] = q["yon"][0] + "Z" if q["yon"][1] == "XY"[k] else ("+X" if q["yon"][1] == "Z" else q["yon"])
    if kutu and any(q["yer"][2] < -0.5 for q in kapi.values()):  # Z'yi ortalı düşünmüş
        for q in kapi.values():
            q["yer"][2] += kutu[2] / 2
    for q in kapi.values():  # dış yüzde ama içe bakıyor: yön ters yazılmış
        e = "XYZ".index(q["yon"][1])
        if kutu and e < 2 and abs(abs(q["yer"][e]) - kutu[e] / 2) < 0.5:
            q["yon"] = ("+" if q["yer"][e] > 0 else "-") + q["yon"][1]
        ince = min(range(3), key=lambda i: kutu[i]) if kutu else 0
        if kutu and e == ince and kutu[e] < 0.25 * sorted(kutu)[1]:  # plakanın içinde kalmış kapı geniş yüzün kendisine alınır
            q["yer"][e] = (kutu[2] if q["yon"][0] == "+" else 0.0) if e == 2 else (1 if q["yon"][0] == "+" else -1) * kutu[e] / 2
        for t in (0, 1):  # kapı tam köşe çizgisinde: vida ve temas için yüzün ortasına alınır
            if kutu and t != e and abs(q["yer"][t]) > kutu[t] / 2 - 2:
                q["yer"][t] = 0.0
    # hazır adla yeniden tanımlanan kapı: yönü aynıysa kutudan doğan kapı geçerlidir
    yonler = dict(zip(STD, ("-Z", "+Z", "+X", "-X", "-Y", "+Y")))
    kapi = {a: q for a, q in kapi.items() if not (a in yonler and q["yon"][1] == yonler[a][1] and q["yon"] != yonler[a])}  # "ust" ama aşağı bakıyor
    kapi = {a: q for a, q in kapi.items() if not (a in yonler and q["yon"] == yonler[a] and
            (p.get("eksen") or sum(abs(v) for v in q["yer"][:2]) < 0.5))}
    return {**p, "kutu": kutu, "kapi": kapi}


def settle(st: dict) -> dict:
    """Dönel parçada yalnız iki uç vardır (mil ucu üstte); zemindeki parçaya alttan bağlanılmaz: kapılar buna göre eşlenir."""
    by = {p["id"]: p for p in st["parcalar"]}
    ilk = st["parcalar"][0]["id"]
    for p in st["parcalar"][1:]:  # "dik plaka 200x120x10": ölçüsü yatık yazılmış, ayağa kaldırılır
        if p["kutu"] and not p.get("eksen") and p["kutu"][2] < 0.25 * min(p["kutu"][:2]) and not p["kapi"] and not p.get("dosya") \
                and re.search(r"(?:^|[\W_])dik(?:ey)?(?:$|[\W_])", f"{p['id']} {p.get('olcu', '')}".lower()) \
                and any(x == f"{p['id']}.alt" for c in st["baglantilar"] for x in (c["a"], c["b"])):
            p["kutu"] = [p["kutu"][0], p["kutu"][2], p["kutu"][1]]
    alttan = {f"{p['id']}." for p in st["parcalar"] if p.get("mek") == "teker_aks"}  # aks şasinin altına bağlanır
    for p in st["parcalar"][1:]:  # zemine dikilen eş parçalar: iki duvar karşılıklı, dört ayak köşelere
        kopya = [(c, "a" if c["a"].startswith(p["id"] + "#") else "b") for c in st["baglantilar"] if c["tip"] != "gecme"
                 and {c["a"].split(".")[0].split("#")[0], c["b"].split(".")[0].split("#")[0]} == {p["id"], ilk}]
        yerler = {c["b" if me == "a" else "a"] for c, me in kopya}
        if p.get("eksen") or not p["kutu"] or not by[ilk]["kutu"] or len(kopya) != p.get("adet", 1) or len(kopya) not in (2, 4):
            continue
        delik = {x.split(".")[1] for c in st["baglantilar"] if c["tip"] == "gecme" for x in (c["a"], c["b"])
                 if x.split(".")[0].split("#")[0] == p["id"]}
        if len(kopya) == 2:
            x_boyu = not delik & {"on", "arka"} if delik & {"on", "arka", "sag", "sol"} else p["kutu"][0] <= p["kutu"][1]
            istenen = ("sol", "sag") if x_boyu else ("on", "arka")
            if len(yerler) == 2 and not delik:
                continue
            for (c, me), yer in zip(kopya, istenen):
                c["b" if me == "a" else "a"] = f"{ilk}.{yer}"
        elif len(yerler) < 4:
            X, Y, Z = by[ilk]["kutu"]
            for k, ((c, me), (i, j)) in enumerate(zip(kopya, ((-1, -1), (1, -1), (1, 1), (-1, 1))), 1):
                by[ilk]["kapi"][f"kose_{k}"] = {"yer": [i * (X - p["kutu"][0]) / 2, j * (Y - p["kutu"][1]) / 2, Z], "yon": "+Z"}
                c["b" if me == "a" else "a"] = f"{ilk}.kose_{k}"
    for c in st["baglantilar"]:  # vida ince plakanın kenarına değil geniş yüzüne girer (kulp kapağın, motor dik plakanın kenarına yazılmış)
        for me, o in (("a", "b"), ("b", "a")):
            uc, _, kapi = c[me].partition(".")
            p = by.get(uc.split("#")[0])
            if c["tip"] != "vidali" or not p or not p["kutu"] or p.get("eksen") or p.get("mek"):
                continue
            mekli = bool(by.get(c[o].split(".")[0].split("#")[0], {}).get("mek"))
            ince = min(range(3), key=lambda i: p["kutu"][i])
            yuz = {"sag": 0, "sol": 0, "on": 1, "arka": 1, **({"ust": 2} if mekli else {})}.get(kapi)
            if kapi in p["kapi"] and not mekli:
                yuz = "XYZ".index(p["kapi"][kapi]["yon"][1])
            if yuz is not None and yuz != ince and p["kutu"][ince] < min(2.2 * c.get("M", 4), 0.2 * sorted(p["kutu"])[1]) + (8 if mekli else 0) \
                    and p["kutu"][ince] < 0.2 * sorted(p["kutu"])[1]:
                c[me] = f"{uc}.{('sag', 'on', 'ust')[ince]}"
    for c in st["baglantilar"]:
        for me in ("a", "b"):
            uc, _, kapi = c[me].partition(".")
            p = by.get(uc.split("#")[0])
            if not p or p.get("mek"):
                continue
            q = p["kapi"].get(kapi)
            if p.get("eksen"):
                omuz = [sum(b for _c, b in p["kademe"][:k + 1]) for k in range(len(p["kademe"]) - 1)] if p.get("kademe") else []
                if c["tip"] == "gecme":
                    dolu = any(o["tip"] != "gecme" and uc in (o["a"].split(".")[0], o["b"].split(".")[0]) for o in st["baglantilar"])
                    altta = kapi == "alt" or bool(q and q["yon"] == "-Z")  # milin iki ucu da kullanılabilir; motorun altı bağlıysa mil üsttedir
                    kapi = "alt" if me == "b" or (altta and not dolu) else "ust"
                elif not (q and q["yon"] == "+Z" and any(abs(q["yer"][2] - z) < 0.6 for z in omuz)):
                    mil_ustte = any(o["tip"] == "gecme" and o["a"].split(".")[0] == uc for o in st["baglantilar"])
                    kapi = "alt" if kapi != "ust" or mil_ustte else "ust"
            elif p["id"] == ilk and kapi in ("sol", "sag", "on", "arka") and p["kutu"]:
                # "tabanın soluna dikilen duvar": yan yüze yapışmaz, üst yüzün o kenarında durur
                oteki, _, ok = c["b" if me == "a" else "a"].partition(".")
                o = by.get(oteki.split("#")[0])
                if o and not o.get("eksen") and o["kutu"] and (ok == "alt" or o["kapi"].get(ok, {}).get("yon") == "-Z"):
                    e = 0 if kapi in ("sol", "sag") else 1
                    yer = [0.0, 0.0, p["kutu"][2]]
                    yer[e] = (1 if kapi in ("sag", "arka") else -1) * (p["kutu"][e] - o["kutu"][e]) / 2
                    p["kapi"][f"ust_{kapi}"] = {"yer": yer, "yon": "+Z"}
                    kapi = f"ust_{kapi}"
            elif p["id"] == ilk and (kapi == "alt" or (q and q["yon"] == "-Z")) and not any(
                    c["b" if me == "a" else "a"].startswith(x) for x in alttan):
                kapi = "ust"
            c[me] = f"{uc}.{kapi}"
    for c in st["baglantilar"]:  # deliğe milin ince ucu girer: model kalın ucu (düğmenin başını) yazmışsa çevrilir
        uc, _, kapi = c["a"].partition(".")
        kad = (by.get(uc.split("#")[0]) or {}).get("kademe") or []
        if c["tip"] == "gecme" and len(kad) > 1 and kapi in ("alt", "ust") and c.get("cap"):
            bu, oteki = (kad[0][0], kad[-1][0]) if kapi == "alt" else (kad[-1][0], kad[0][0])
            diger = f"{uc}.{'ust' if kapi == 'alt' else 'alt'}"
            if bu > c["cap"] * 1.3 and abs(oteki - c["cap"]) < 0.5 and not any(diger in (q["a"], q["b"]) for q in st["baglantilar"]):
                c["a"] = diger
    return st


def span(st: dict, oneri: list[dict]) -> bool:
    """İki yandan yataklanan düz mil: boyunu duvar aralığına, üstündeki tek parçayı ortaya program ayarlar."""
    by, degisti = {p["id"]: p for p in st["parcalar"]}, False
    for p in st["parcalar"]:
        if not (p.get("eksen") and len(p.get("kademe") or []) == 1):
            continue
        bag = [c for c in st["baglantilar"] if c["tip"] == "gecme" and c["a"].split(".")[0] == p["id"]]
        yatak = {c["a"].split(".")[1] for c in bag if not by.get(c["b"].split(".")[0].split("#")[0], {}).get("eksen")}
        if yatak != {"alt", "ust"}:
            continue
        fark = next((o["boy"] for o in oneri if o["parca"] == p["id"]), 0)
        if fark and p["kademe"][0][1] + fark > 5:
            p["kademe"][0][1] = round(p["kademe"][0][1] + fark, 2)
            p["kutu"][2], p["hazir"], degisti = p["kademe"][0][1], f"nf.kademeli({p['kademe']!r})", True
        ustte = [c for c in bag if by.get(c["b"].split(".")[0], {}).get("eksen")]
        if len(ustte) == 1 and (o := by[ustte[0]["b"].split(".")[0]])["kutu"]:
            gir = round((p["kutu"][2] + o["kutu"][2]) / 2, 2)
            degisti = degisti or abs(gir - ustte[0].get("gir", 0)) > 0.01
            ustte[0]["gir"] = gir
    return degisti


def shown(st: dict) -> dict:
    """İskeleti kurucu ajanın yazdığı biçimde gösterir (gecme: mil/delik; mekanizmalar açılmamış)."""
    st = st.get("ham") or st
    cons = [{"mil": c["a"], "delik": c["b"], **{k: v for k, v in c.items() if k not in ("a", "b")}}
            if c["tip"] == "gecme" else c for c in st["baglantilar"]]
    par = [{"id": p["id"], "mek": p["mek"], "olcu": p["olcu_mek"]} if p.get("mek") else
           {k: v for k, v in p.items() if v and k != "olcu" and not (p.get("kademe") and k in ("kutu", "hazir"))
            and not (p.get("dosya") and k in ("kutu", "hazir"))} for p in st["parcalar"]]
    return {"parcalar": par, "baglantilar": cons}


def program(st: dict, codes: dict[str, str], name: str, kaba: bool = False) -> str:
    """İskelet + parça kodları -> çalıştırılacak program. Kodu olmayan parçanın yerine kutusu durur."""
    out = ["import math", "import cadquery as cq", "import nf_cad as nf", "", f"montaj = nf.Montaj({json.dumps(name, ensure_ascii=False)})"]
    kullanilan: set[str] = {p["renk"].lower() for p in st["parcalar"] if p.get("mek")}
    kullanilan |= {"govde_acik"} if "govde" in kullanilan else set()  # ikisi yan yana ayırt edilmiyor
    for p in st["parcalar"]:
        renk = p["renk"].lower()
        if not p.get("mek") and (renk not in COLORS or renk in kullanilan):  # komşu parçalar ayırt edilsin
            renk = next((r for r in COLORS if r not in kullanilan), renk)
        kullanilan |= set() if p.get("mek") else {renk}
        fn = "None"
        if p["hazir"]:
            fn = f"lambda: {p['hazir']}"
        elif p["id"] in codes and not kaba:
            fn = f"uret_{p['id']}"
            out += ["", "", f"def {fn}():"] + ["    " + ln if ln.strip() else "" for ln in codes[p["id"]].rstrip().splitlines()]
            out += ["    return parca()", "", ""]
        else:
            x, y, z = p["kutu"] or [20, 20, 20]
            fn = (f"lambda: {h}" if p["kutu"] and (h := hint(p)).startswith("nf.acik_kutu") else  # içi boş gövde dolu blok sayılmaz
                  f"lambda: nf.silindir({min(x, y):g}, 0, {z:g})" if p.get("eksen") else
                  f"lambda: cq.Workplane('XY').box({x:g}, {y:g}, {z:g}, centered=(True, True, False))")
        out.append(f"montaj.parca({p['id']!r}, {fn}, kutu={p['kutu']!r}, kapi={p['kapi']!r}, "
                   f"renk={renk!r}, malzeme={p['malzeme']!r}, eksen={p.get('eksen', '')!r}, adet={p.get('adet', 1)}"
                   + (", dokunma=True)" if p.get("dosya") else ")"))
    for c in st["baglantilar"]:
        ek = ", ".join(f"{k}={v!r}" for k, v in c.items() if k not in ("a", "b", "ad"))
        out.append(f"montaj.birlestir({c['a']!r}, {c['b']!r}, {ek})")
    if st.get("asili"):
        out.append("montaj.asili = True")
    if kaba:
        out.append("montaj.kaba = True")
    else:
        out += [f"montaj.yuva({a!r}, {b!r})" for a, b in st.get("yuva") or []]
    return "\n".join(out) + "\n"


def part_ports(st: dict, p: dict) -> str:
    """Bu parçanın kapılarında ne bağlanacağı, kendi koordinatında (öteki parçayı bilmesi gerekmez)."""
    x, y, z = p["kutu"] or [20, 20, 20]
    std = {"alt": ([0, 0, 0], "-Z"), "ust": ([0, 0, z], "+Z"), "sag": ([x / 2, 0, z / 2], "+X"), "sol": ([-x / 2, 0, z / 2], "-X"),
           "on": ([0, -y / 2, z / 2], "-Y"), "arka": ([0, y / 2, z / 2], "+Y")}
    rows = []
    for c in st["baglantilar"]:
        for me, other, ilk in ((c["a"], c["b"], True), (c["b"], c["a"], False)):
            pid, _, kapi = me.partition(".")
            if pid.split("#")[0] != p["id"]:
                continue
            k = p["kapi"].get(kapi)
            yer, yon = (k.get("yer"), k.get("yon")) if k else std.get(kapi, (None, None))
            if not yer:
                continue
            o = other.split(".")[0]
            nokta = "(" + ", ".join(f"{float(v):g}" for v in yer) + ")"
            if c["tip"] == "gecme":
                cap, gir = c.get("cap", 0), c.get("gir", 0)
                ne = (f"Ø{cap:g} mil ucu burada biter, en az {gir:g} mm boyunca tam Ø{cap:g} silindir; {o} buna geçer" if ilk else
                      f"{o} milinin (Ø{cap:g}) girdiği göbek: çevresinde en az Ø{max(cap * 1.6, cap + 4):.0f} dolu malzeme, "
                      + ("boydan boya" if gir >= z else f"{gir:g} mm derin"))
            else:
                ne = f"düz yüz, {o} buraya " + ("vidalanır" if c["tip"] == "vidali" else "oturur")
                if c["tip"] == "vidali" and c.get("aralik"):
                    ne += f"; vidalar merkezden ±{c['aralik'][0] / 2:g} ve ±{c['aralik'][1] / 2:g} mm, orada da malzeme olmalı"
            row = f"- nokta {nokta}, dışa bakan yön {yon}: {ne}"
            if row not in rows:
                rows.append(row)
    return "\n".join(rows) or "- yok"


def hint(p: dict) -> str:
    """Bilinen biçimler için hazır yardımcı önerisi; model isterse kullanmaz."""
    t = f"{p['id']} {p['gorev']} {p.get('olcu', '')}".lower()
    x, y, z = p["kutu"] or [20, 20, 20]
    if p.get("eksen") and re.search(r"pervane|impeller|kanat|bıçak|fan", t):
        n = re.search(r"(\d+)\s*(?:x|adet|tane)?\s*(?:bıçak|kanat|blade)", t)
        return f"nf.pervane(cap={x:g}, boy={z:g}, gobek={max(12, x * 0.2):g}, n={n.group(1) if n else 5}, aci=30)"
    if p.get("adet", 1) == 1 and re.search(r"\bu[\s_-]*(braket|bracket|profil|parça)|iki\s+(dik|yan)\s+(kol|duvar)", t):
        return f"nf.u_braket({x:g}, {y:g}, {z:g}, 5)"
    if p.get("eksen") and re.search(r"makara|bobin|ip tambur", t):
        f, g = min(5, z * 0.12), x * 0.65
        return f"nf.kademeli([[{x:g}, {f:g}], [{g:g}, {z - 2 * f:g}], [{x:g}, {f:g}]])"
    if not p.get("eksen") and re.search(r"kulp|tutamak|tutamaç", p["id"].lower()):
        return f"nf.plakali_kulp({x:g}, {y:g}, {z:g})"
    if re.search(r"üstü açık|et kalınlı|muhafaza|içi boş", t) and "kapak" not in p["id"].lower():
        et = re.search(r"(\d+(?:[.,]\d+)?)\s*mm\s*et", t)
        return f"nf.acik_kutu({x:g}, {y:g}, {z:g}, {et.group(1).replace(',', '.') if et else 3})"
    if re.search(r"\bl[\s_-]*(braket|bracket|profil|parça)", t):
        return f"nf.l_braket({x:g}, {y:g}, {z:g}, 5)"
    return ""


def shape_issues(p: dict, res: dict) -> list[str]:
    """Kutu ölçüsü tutsa da biçim görevini karşılamıyor mu: kare çıkan dönel parça, dolu blok çıkan kollu/kanatlı parça."""
    r = next((q for q in res.get("parts") or [] if q["ad"] == p["id"]), None)
    if not r or not r.get("kutu_mm") or min(r["kutu_mm"]) <= 0:
        return []
    dolu = r["hacim_mm3"] / (r["kutu_mm"][0] * r["kutu_mm"][1] * r["kutu_mm"][2])
    t = f"{p['id']} {p['gorev']} {p.get('olcu', '')}".lower()
    if p.get("eksen") and dolu > 0.86:
        return ["dönel parça köşeli blok çıktı: yuvarlak olmalı (nf.silindir, kanat varsa nf.cevrede)"]
    if dolu > (0.6 if p.get("eksen") else 0.9) and re.search(r"\bu[\s_-]*(braket|bracket|profil)|kol(lar|lu)?\b|kanat|bıçak|çatal|boşluk|içi boş", t):
        return ["parça dolu blok çıktı: görevinde yazan kolları, kanatları ya da boşluğu gerçekten çiz"]
    return []


def part_code(text: str) -> str:
    """Cevaptan parca() fonksiyonu: import, dosya kaydı ve deneme çağrıları atılır."""
    code = FD.code_from(text)
    try:
        agac = ast.parse(code)
        lines = code.splitlines()
        blok = [n for n in agac.body if isinstance(n, (ast.FunctionDef, ast.Assign, ast.For, ast.If))
                and not re.search(r"\b(export\w*|exporters|__name__|open)\b", ast.get_source_segment(code, n) or "")]
        if any(isinstance(n, ast.FunctionDef) for n in blok):
            code = "\n\n".join("\n".join(lines[n.lineno - 1:n.end_lineno]) for n in blok) + "\n"
    except SyntaxError:
        pass
    code = "\n".join(ln for ln in code.splitlines() if not re.match(r"\s*(import |from \w[\w.]* import)", ln))
    defs = re.findall(r"^def\s+(\w+)\s*\(\s*\)", code, re.M)
    if not defs:
        son = re.findall(r"^(\w+)\s*=", code, re.M)
        return "def parca():\n" + "\n".join("    " + ln for ln in code.splitlines()) + (
            "" if re.search(r"^return", code, re.M) else f"\n    return {son[-1] if son else 'None'}") + "\n"
    return code.strip() + ("\n" if "parca" in defs else f"\nparca = {defs[-1]}\n")


def assembly_steps(st: dict) -> list[str]:
    """Bağlantılardan kurulum sırası (program üretir, model değil)."""
    out = [f"{st['parcalar'][0]['id']} yere konur"]
    for c in st["baglantilar"]:
        a, b = c["a"].split(".")[0], c["b"].split(".")[0]
        if c["tip"] == "temas":
            continue
        if c["tip"] == "es":
            out.append(f"{b} → {a}: {c.get('ad') or 'takılır'}")
            continue
        ek = f" ({int(c.get('adet', 4))} adet M{c.get('M', 4):g})" if c["tip"] == "vidali" else (
            f" (Ø{c.get('cap', 0):g}, {c.get('gir', 0):g} mm)" if c["tip"] == "gecme" else "")
        out.append(f"{b} → {a}: {TIP_AD[c['tip']]}{ek}")
    return out


def tek_kopya(st: dict, sablon: set[str] = frozenset()) -> list[str]:
    """Model mekanizmayı seçip içindeki parçayı (aks, motor...) ayrıca da yazmışsa fazlası atılır, ona bağlı parça mekanizmaya bağlanır."""
    out = []
    for mp in [p for p in st["parcalar"] if p.get("mek")]:
        pat = M.KATALOG[mp["mek"]][3]
        komsu = {x.split(".")[0].split("#")[0] for c in st["baglantilar"] for x in (c["a"], c["b"])
                 if mp["id"] in (c["a"].split(".")[0].split("#")[0], c["b"].split(".")[0].split("#")[0])}
        for p in [q for q in st["parcalar"][1:] if not q.get("mek") and not q.get("dosya")]:
            ad = M._tr(p["id"])
            if not re.search(pat, ad) or not (sablon and p["id"].lower() not in sablon or p.get("eksen") or re.search("rulman|braket|yatak|cene|somun|bant|kayis", ad)):
                continue
            if (not sablon or p["id"].lower() in sablon) and p["id"] in komsu and any(c["tip"] == "gecme" and p["id"] == c["b"].split(".")[0] for c in st["baglantilar"]):
                continue  # mekanizmanın miline bilerek geçirilen parça (ör. ikinci bir kasnak)
            st["parcalar"].remove(p)
            yeni, gor = [], set()
            for c in st["baglantilar"]:
                uc = {me: c[me].split(".")[0].split("#")[0] for me in ("a", "b")}
                if p["id"] in uc.values():
                    o = uc["b"] if uc["a"] == p["id"] else uc["a"]
                    if o in (p["id"], mp["id"]) or c["tip"] != "gecme" and o in komsu:
                        continue
                    me = "a" if uc["a"] == p["id"] else "b"
                    c = {**c, me: f"{mp['id']}.{'mil_ucu' if c['tip'] == 'gecme' else 'alt'}"}
                k = (c["a"], c["b"])
                if k not in gor:
                    gor.add(k)
                    yeni.append(c)
            st["baglantilar"] = yeni
            out.append(p["id"])
    return out


def mek_tamamla(st: dict, sablon: list, bag: list) -> None:
    """Şablondaki mekanizma iskelette yoksa (model onu parçalarına ayırmış) geri konur; taşıyan parçaya bağlantısı yoksa eklenir."""
    var = {p["id"].lower(): p["id"] for p in st["parcalar"]}
    for q in sablon:
        t, pid = M.tur(q.get("mek")) if isinstance(q, dict) else "", _ascii(q.get("id")) if isinstance(q, dict) else ""
        if t and pid.lower() not in var:
            st["parcalar"] = [p for p in st["parcalar"] if not p["id"].lower().startswith(pid.lower() + "_")]
            st["parcalar"].append({"id": pid, "adet": 1, "gorev": str(q.get("gorev") or ""), "kutu": None, "kapi": {}, "malzeme": "", "renk": "", "uretim": "",
                                   "kademe": [], "hazir": "", "mek": t, "olcu_mek": M.olcu_oku(q.get("olcu"))})
    var = {p["id"].lower(): p["id"] for p in st["parcalar"]}
    uc = lambda x: str(x).split(".")[0].split("#")[0]  # noqa: E731
    st["baglantilar"] = [c for c in st["baglantilar"] if uc(c["a"]).lower() in var and uc(c["b"]).lower() in var]
    for p in st["parcalar"][1:]:
        if not p.get("mek") or p["mek"] == "mentese":
            continue
        komsu = [(c[me].partition(".")[2], uc(c["b" if me == "a" else "a"])) for c in st["baglantilar"] for me in ("a", "b") if uc(c[me]) == p["id"]]
        if any(k not in M.DIS for k, _o in komsu):
            continue
        aday = [var.get(_ascii(uc(c.get("b" if me == "a" else "a"))).lower()) for c in bag if isinstance(c, dict) for me in ("a", "b")
                if _ascii(uc(c.get(me))).lower() == p["id"].lower()]
        by = {q["id"]: q for q in st["parcalar"]}
        tas = next((a for a in aday if a and not by[a].get("mek") and not by[a].get("eksen")), st["parcalar"][0]["id"])
        if not by[tas].get("mek"):
            st["baglantilar"].append({"a": f"{tas}.{'alt' if p['mek'] == 'teker_aks' else 'ust'}", "b": f"{p['id']}.alt", "tip": "vidali"})


def birlestir(st: dict, ek: dict) -> dict:
    """Adım adım kuruluşta yeni parçaları kurulu iskelete ekler."""
    var = {p["id"]: {**p, "kapi": dict(p["kapi"])} for p in st["parcalar"]}
    for p in ek["parcalar"]:
        if p["id"] in var:
            var[p["id"]]["kapi"].update(p["kapi"])
        else:
            var[p["id"]] = p
    for pid, kk in (ek.get("kapi_ekle") or {}).items():
        if pid in var:
            var[pid]["kapi"].update(kk)
    cift = {(c["a"], c["b"]) for c in st["baglantilar"]}
    return {"parcalar": list(var.values()), "baglantilar": st["baglantilar"] + [c for c in ek["baglantilar"] if (c["a"], c["b"]) not in cift]}


def gruplar(tpl: dict, en_cok: int = 7, dilim: int = 4) -> list[list[str]]:
    """Şablon büyükse zeminden başlayıp bağlantı sırasıyla 4'er parçalık adımlar; küçükse tek adım."""
    ids = [str(p.get("id")) for p in tpl["parcalar"] if isinstance(p, dict) and p.get("id")]
    if len(ids) <= en_cok:
        return [ids]
    kom: dict[str, set] = {i: set() for i in ids}
    for c in tpl["baglantilar"]:
        a, b = (str(c.get(k) or "").split(".")[0].split("#")[0] for k in ("a", "b")) if isinstance(c, dict) else ("", "")
        if a in kom and b in kom:
            kom[a].add(b)
            kom[b].add(a)
    sira, kuy = [], [ids[0]]
    while kuy or len(sira) < len(ids):
        x = kuy.pop(0) if kuy else next(i for i in ids if i not in sira)
        if x not in sira:
            sira.append(x)
            kuy += [i for i in ids if i in kom[x] and i not in sira]
    return [sira[i:i + dilim] for i in range(0, len(sira), dilim)]


KENAR = """
_kose = parca


def parca():
    g = _kose()
    b = g.val().BoundingBox()
    return nf.kose_yuvarla(g, max(0.8, min(5.0, 0.06 * sorted((b.xlen, b.ylen, b.zlen))[1])))
"""


def bakis(prompt: str, cizilen: list[dict], codes: dict, res: dict, llm: LLM, python: Path, worker: Path, proj: Path, log) -> list[tuple[dict, str]]:
    """Montajın resmini modele gösterir -> [(parça, istek)]. Model resim okuyamıyorsa boş döner."""
    png = proj / "cikti" / "onizleme.png"
    try:
        png.unlink(missing_ok=True)
        subprocess.run([str(python), "-I", str(worker.with_name("onizle.py")), str(res["assembly_step"]), str(png)], capture_output=True, timeout=120,
                       creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        log("👁 Denetçi ajan montajın resmine bakıyor")
        parts = "\n".join(f"- {p['id']}: {p['gorev'][:120]}; kutu {p['kutu']}" for p in cizilen)
        js = json_from(llm([{"role": "user", "content": [
            {"type": "text", "text": LOOK.format(prompt=prompt, parts=parts)},
            {"type": "image_url", "image_url": {"url": "data:image/png;base64," + base64.b64encode(png.read_bytes()).decode()}}]}], 900))
    except Exception as e:  # noqa: BLE001
        log(f"Resim denetimi atlandı ({str(e)[:120]})")
        return []
    by = {p["id"].lower(): p for p in cizilen}
    out = [(by[k], str(x["ne"])[:400]) for x in js.get("duzelt") or [] if isinstance(x, dict) and x.get("ne") and (k := _ascii(x.get("parca")).lower()) in by]
    log(f"👁 {len(out)} parça iyileştirilecek" if out else "👁 Resimde düzeltilecek kaba parça görülmedi")
    return out[:3]


def _web(prompt: str, llm: LLM, log: Callable[[str], None]) -> tuple[str, list[str]]:
    from .. import research
    if not research.enabled():
        return "", []
    qs = [str(q) for q in json_from(llm([{"role": "user", "content": QUERY.format(prompt=prompt[:1500])}], 400)).get("sorgu") or []][:3]
    rows, src = [], []
    for q in qs:
        log(f"🌐 Araştırılıyor: {q}")
        for r in research.search(q, 3):
            if r["snippet"]:
                rows.append(f"- {r['snippet'][:260]}")
                src.append(r["url"])
    return ("\n# İnternetten notlar\n" + "\n".join(rows[:8]) + "\n") if rows else "", src[:8]


def design(proj: Path, prompt: str, llm: LLM, python: Path, worker: Path, log: Callable[[str], None],
           name: str = "", rounds: int = 3, research_llm: LLM | None = None, use_research: bool = True,
           engine: str = "cadquery", should_stop: Callable[[], bool] | None = None) -> dict:
    proj.mkdir(parents=True, exist_ok=True)
    tp = proj / "project_tree.json"
    om = (T.load(tp).get("project_meta") or {}) if tp.exists() else {}
    meta = {**om, "name": name or om.get("name") or prompt[:40], "slug": proj.name, "prompt": prompt, "mode": "staged",
            "engine": engine, "status": "planning", "created": om.get("created") or T.now()}
    FD.write_tree(proj, meta, {"parts": []}) if not om else T.save({**T.load(tp), "project_meta": meta}, tp)
    cots = proj / "cots_step"
    kod_dir, out_dir = proj / "parcalar_kod", proj / "cikti"
    stop = should_stop or (lambda: False)

    def ask(text: str, n: int) -> str:
        return llm([{"role": "user", "content": text}], n)

    def run(st: dict, codes: dict, kaba: bool = False) -> dict:
        f = proj / ("iskelet.py" if kaba else "model.py")
        f.write_text(program(st, codes, meta["name"], kaba), encoding="utf-8")
        return FD.run_code(python, worker, f, out_dir, cots if cots.exists() else None)

    # ---- 1) araştırma ajanı -> sablon.json
    sp = proj / "sablon.json"
    tpl = json.loads(sp.read_text(encoding="utf-8")) if sp.exists() else {}
    if not tpl:
        log("🔎 1. ajan: parçaların neye, nasıl bağlandığı araştırılıyor")
        web, src = "", []
        if use_research:
            try:
                web, src = _web(prompt, research_llm or llm, log)
            except Exception as e:  # noqa: BLE001
                log(f"İnternet araştırması atlandı: {e}")
        for _ in range(2):
            kat = M.catalog_for(prompt)
            tpl = json_from(ask(RESEARCH.format(prompt=prompt, user_parts=FD.user_parts_text(proj)[:1500],
                                                known=K.mechanisms_for(prompt), web=web,
                                                mek=MEK.format(katalog=kat) if kat else "",
                                                mekalan='"mek": "", ' if kat else ""), 2000))
            M.tani(tpl, prompt)
            if tpl.get("parcalar") and (tpl.get("baglantilar") or any(isinstance(p, dict) and M.tur(p.get("mek")) for p in tpl["parcalar"])):
                tpl.setdefault("baglantilar", [])
                break
        else:
            raise RuntimeError("Araştırma ajanı geçerli bir bağlantı şablonu üretemedi")
        sp.write_text(json.dumps(tpl, ensure_ascii=False, indent=1), encoding="utf-8")
        meta["research_sources"] = src
    log(f"Şablon: {len(tpl['parcalar'])} parça, {len(tpl['baglantilar'])} bağlantı")

    # ---- 2) kurucu ajan -> yapi.json (konumu program hesaplar, hatayı ölçüyle söyler)
    yp = proj / "yapi.json"
    eksen = {_ascii(p.get("id")).lower(): e for p in tpl["parcalar"] if isinstance(p, dict)
             and (e := str(p.get("eksen") or "").strip().lower()) in ("yatay", "dikey")}
    adet = {_ascii(p.get("id")).lower(): int(p["adet"]) for p in tpl["parcalar"] if isinstance(p, dict)
            and str(p.get("adet") or "").isdigit() and 0 < int(p["adet"]) < 25}
    olcu = {_ascii(p.get("id")).lower(): str(p.get("olcu") or "") for p in tpl["parcalar"] if isinstance(p, dict)}

    mekler = {_ascii(p.get("id")).lower(): t for p in tpl["parcalar"] if isinstance(p, dict) and (t := M.tur(p.get("mek")))}
    ekli = {p["file"]: p for p in json.loads((cots / "parcalar.json").read_text(encoding="utf-8"))} if (cots / "parcalar.json").exists() else {}

    sab_ids = {_ascii(p.get("id")).lower() for p in tpl["parcalar"] if isinstance(p, dict)}

    def structure(old: dict | None, issues: list[str], turns: int, taban: dict | None = None, yeni: list[str] | None = None) -> dict:
        """taban/yeni: büyük üründe kurulu iskelet ve bu adımda eklenecek parçalar."""
        best = None
        sab = tpl if not yeni else {"parcalar": [p for p in tpl["parcalar"] if p.get("id") in yeni], "baglantilar": [
            c for c in tpl["baglantilar"] if any(str(c.get(k) or "").split(".")[0].split("#")[0] in yeni for k in ("a", "b"))]}
        turler = {mekler[_ascii(p.get("id")).lower()] for p in sab["parcalar"] if _ascii(p.get("id")).lower() in mekler}
        ekler = {"mek": MEK_STRUCT.format(katalog="\n".join(f'- "{k}": {M.KATALOG[k][2]}' for k in sorted(turler))) if turler else "",
                 "user_parts": STEP_NOT.format(liste="\n".join(
                     "- {}: X {:g} Y {:g} Z {:g} mm".format(f, *(q["kutu"][i + 3] - q["kutu"][i] for i in range(3))) for f, q in ekli.items())) if ekli else ""}
        for k in range(turns):
            fb = (FEEDBACK.format(old=json.dumps(shown(old), ensure_ascii=False), issues="\n".join(f"- {x}" for x in issues)[:2500]) if old
                  else "\n" + "\n".join(issues) if issues else "")
            log("🧩 2. ajan: iskelet kuruluyor" if not old else f"🔧 2. ajan: iskelet düzeltiliyor ({len(issues)} ölçülen hata)")
            if yeni:
                kur = [{"id": p["id"], "mek": p["mek"]} if p.get("mek") else {k: p[k] for k in ("id", "kutu", "kapi") if p.get(k)} for p in (taban or {}).get("parcalar", [])]
                fb = (EK_ADIM.format(kurulu=json.dumps(kur, ensure_ascii=False), yeni=", ".join(yeni)) if taban else
                      f"\nÜrün büyük, adım adım kuruluyor. Bu adımda YALNIZ şu parçaları ve aralarındaki bağlantıları yaz: {', '.join(yeni)}") + fb
            new = structure_from(ask(STRUCT.format(prompt=prompt, template=json.dumps(sab, ensure_ascii=False)[:3500], ports=PORTS,
                                                   ready=", ".join(READY.values()), feedback=fb, **ekler), 3000))
            if not new:
                bozuk = "Önceki yanıtın geçerli JSON değildi ya da \"baglantilar\" boştu. Yalnız eksiksiz, geçerli JSON yaz."
                issues = issues if bozuk in issues else [*issues, bozuk]
                continue
            if taban:
                new = birlestir(taban, new)
            for p in new["parcalar"]:
                p["eksen"] = eksen.get(p["id"].lower(), "")
                if p.get("dosya") in ekli:
                    q = ekli[p["dosya"]]["kutu"]
                    p.update(kutu=[round(q[i + 3] - q[i], 3) for i in range(3)], hazir=f"nf.eklenen({p['dosya']!r})", kademe=[], uretim="kullanıcının parçası")
                else:
                    p.pop("dosya", None)
                if not p.get("mek") and (t := mekler.get(p["id"].lower())):  # şablonda mekanizmaydı, kurucu düz parça yazmış
                    p.update(mek=t, olcu_mek={}, kutu=None, kademe=[], hazir="", eksen="")
            mek_tamamla(new, [p for p in sab["parcalar"] if isinstance(p, dict)] if yeni else tpl["parcalar"], tpl["baglantilar"])
            new["parcalar"] = [normalize({**p, "olcu": olcu.get(p["id"].lower(), ""),
                                          "adet": max(p["adet"], adet.get(p["id"].lower(), 1))}) for p in new["parcalar"]]
            if fazla := tek_kopya(new, sab_ids):
                log(f"♻ Mekanizmanın içinde zaten var, ayrıca çizilmeyecek: {', '.join(fazla)}")
            if eksik := [f"{p['id']}: \"kutu\" (dış ölçü, [X, Y, Z] mm) yazılmamış" for p in new["parcalar"]
                         if not p["kutu"] and not p["hazir"] and not p.get("mek")]:  # ölçüsüz parçayla ölçüm yapılmaz, tek hata bu bildirilir
                if best is None:
                    best = (99, M.ac(settle(json.loads(json.dumps(new)))))
                old, issues = new, eksik
                continue
            new = M.ac(settle(new))
            r = run(new, {}, kaba=True)
            if r.get("ok") and span(new, r.get("oneri") or []):
                r = run(new, {}, kaba=True)
            tutmaz = {x["kim"] for x in r.get("kur") or [] if x["kim"] != "yapi"}
            if any(p["hazir"] and p["id"] in tutmaz for p in new["parcalar"]):  # standart parça iskeletteki ölçüye uymuyor: modellenir
                new["parcalar"] = [{**p, "hazir": ""} if p["id"] in tutmaz else p for p in new["parcalar"]]
                r = run(new, {}, kaba=True)
            iss = (new.get("mek_sorun") or []) + ([x["msg"] for x in r.get("kur") or []] if r.get("ok") else [FD.issues_text(r)])
            iss += [f"{p['id']}: dönel parça, kutusunda X ve Y çap olmalı ama {p['kutu']} yazılmış; \"kademe\": [[çap, boy]] yaz"
                    for p in new["parcalar"] if p["eksen"] and p["kutu"] and abs(p["kutu"][0] - p["kutu"][1]) > 0.5]
            iss += [f"{p['id']}: kutu (dış ölçü) yazılmamış" for p in new["parcalar"] if not p["kutu"] and not p["hazir"]]
            if best is None or len(iss) < best[0]:
                best = (len(iss), new)
            if not iss or stop():
                break
            old, issues = new, iss
        if best is None:
            if old:
                return old
            raise RuntimeError("Kurucu ajan geçerli bir iskelet üretemedi")
        yp.write_text(json.dumps(best[1], ensure_ascii=False, indent=1), encoding="utf-8")
        return best[1]

    if yp.exists():
        st = json.loads(yp.read_text(encoding="utf-8"))
    else:
        adimlar = gruplar(tpl)
        if len(adimlar) == 1:
            st = structure(None, [], rounds + 1)
        else:
            log(f"Ürün büyük: iskelet {len(adimlar)} adımda kurulacak")
            st = None
            for k, g in enumerate(adimlar, 1):
                log(f"Adım {k}/{len(adimlar)}: {', '.join(g)}")
                st = structure(None, [], rounds, (st.get("ham") or st) if st else None, g)
    log("İskelet: " + " · ".join(p["id"] for p in st["parcalar"]))
    meta["status"] = "building"
    T.save({**T.load(tp), "project_meta": meta}, tp)

    # ---- 3) modelleme ajanı: her parça ayrı ve temiz çağrı
    kod_dir.mkdir(exist_ok=True)

    def base_prompt(p: dict, fb: str = "") -> str:
        x, y, z = p["kutu"] or [20, 20, 20]
        return PART.format(pid=p["id"], gorev=p["gorev"], malzeme=p["malzeme"] or "serbest", x=x, y=y, z=z,
                           x0=-x / 2, x1=x / 2, y0=-y / 2, y1=y / 2,
                           ipucu=f"İpucu: g = {h} bu biçimi tam ölçüsünde çizer (cap = çap); yalnız gerekiyorsa ayrıntı ekle.\n" if (h := hint(p)) else "", olcu=f"Kullanıcının istediği: {p['olcu']}\n" if p.get("olcu") else "",
                           ports=part_ports(st, p), feedback=fb)

    def key(p: dict) -> str:
        return hashlib.sha1(base_prompt(p).encode("utf-8")).hexdigest()[:12]

    def load_codes() -> dict[str, str]:
        out = {}
        for p in st["parcalar"]:
            f = kod_dir / f"{p['id']}.py"
            if f.exists() and (txt := f.read_text(encoding="utf-8")).startswith(f"# {key(p)}\n"):
                out[p["id"]] = txt.split("\n", 1)[1]
        return out

    def model_part(p: dict, codes: dict, issues: list[str], turns: int) -> None:
        """Parçayı çizdirir/düzelttirir; en az hatalı sürümü codes'a ve diske yazar."""
        code, best, prev = codes.get(p["id"], ""), None, ""

        def measure(kod: str) -> tuple[int, list[str]]:
            r = run(st, {**codes, p["id"]: kod})
            if not r.get("ok"):
                return 1000, [FD.issues_text(r)]
            out = [x["msg"] for x in r.get("kur") or [] if x["kim"] == p["id"]] + shape_issues(p, r)
            out += [x for x in r.get("critical") or [] if x.startswith(f"{p['id']}: ") and x[len(p["id"]) + 2:] not in out
                    and "havada" not in x]
            return len(out), out
        f = kod_dir / f"{p['id']}.py"
        if not issues and not code and f.exists():  # iskelet biraz değişti: eski kod hâlâ uyuyorsa yeniden çizdirme
            eski = f.read_text(encoding="utf-8").split("\n", 1)[-1]
            if measure(eski)[0] == 0:
                codes[p["id"]] = eski
                f.write_text(f"# {key(p)}\n{eski}", encoding="utf-8")
                log(f"✔ {p['id']}: önceki çizim yeni iskelete de uyuyor")
                return
        for _ in range(turns):
            fb = PART_FIX.format(code=code, issues="\n".join(f"- {x}" for x in issues)[:2000]) if code and issues else ""
            if prev and prev == "".join(issues):
                fb += FD.SAME
            prev = "".join(issues)
            code = part_code(FD.ask_code(llm, base_prompt(p, fb), 2500))
            puan, issues = measure(code)
            if best is None or puan < best[0]:
                best = (puan, code)
            log(f"{'✔' if not issues else '✖'} {p['id']}: " + ("ölçüler ve bağlantı yüzleri tamam" if not issues else issues[0][:160]))
            if not issues or stop():
                break
        sade = f"nf.silindir({p['kutu'][0]:g}, 0, {p['kutu'][2]:g})" if p.get("eksen") and p["kutu"] else ""
        if not sade and p["kutu"] and re.search(r"duvar|plaka|levha|taban|kapak|ayak", p["id"].lower()):
            x, y, z = p["kutu"]
            sade = f"nf.blok({-x / 2:g}, {x / 2:g}, {-y / 2:g}, {y / 2:g}, 0, {z:g})"
        if best[0] and (h := hint(p) or sade):  # model tutturamadı: bilinen biçimin yardımcısı daha az hatalıysa o kullanılır
            hazir = f"def parca():\n    return {h}\n"
            n = measure(hazir)[0]
            if n < best[0]:
                best = (n, hazir)
                log(f"🔩 {p['id']}: hazır biçim kullanıldı ({h})")
        if 0 < best[0] < 1000 and p["kutu"] and any("dış ölçü" in x for x in measure(best[1])[1]):  # taşan yerleri program keser
            kirpik = best[1] + "\n_ham = parca\n\n\ndef parca():\n    return nf.kirp(_ham(), {:g}, {:g}, {:g})\n".format(*p["kutu"])
            n = measure(kirpik)[0]
            if n < best[0]:
                best = (n, kirpik)
                log(f"🔩 {p['id']}: dış ölçüden taşan yerler kesildi")
        if best[0] >= 1000:  # program hiç çalışmıyor: ötekileri bozmasın, yerinde kutusu kalır ve sorun sayılır
            codes.pop(p["id"], None)
            return
        codes[p["id"]] = best[1]
        (kod_dir / f"{p['id']}.py").write_text(f"# {key(p)}\n{best[1]}", encoding="utf-8")

    def model_missing(codes: dict) -> None:
        todo = [p for p in st["parcalar"] if not p["hazir"] and p["id"] not in codes]
        for i, p in enumerate(todo, 1):
            if stop():
                return
            log(f"✏ 3. ajan: {p['id']} modelleniyor ({i}/{len(todo)})")
            model_part(p, codes, [], rounds)

    # ---- 4) bütün montaj: ölçülen hata ilgili ajana döner
    best = None
    oyulan: set[tuple[str, str]] = set()
    denenen: set[tuple[str, str]] = set()
    for rnd in range(rounds + 1):
        codes = load_codes()
        model_missing(codes)
        res = run(st, codes)
        kur = res.get("kur") or []
        crit = res["critical"] = (res.get("critical") or []) + [
            f"{p['id']}: modellenemedi, yerinde yalnız kutusu var" for p in st["parcalar"] if not p["hazir"] and p["id"] not in codes]
        bicim = {p["id"]: iss for p in st["parcalar"] if not p["hazir"] and (iss := shape_issues(p, res))}
        crit += [f"{k}: {x}" for k, v in bicim.items() for x in v]
        n = 10_000 if not res.get("ok") else len(crit)
        if best is None or n < best[0]:
            best = (n, st, dict(codes))
        log(f"📐 Montaj ölçüldü: {len(res.get('parts') or [])} parça, {n if res.get('ok') else 'çalışmadı'} sorun")
        if not n or rnd == rounds or stop():
            break
        yapi = [x["msg"] for x in kur if x["kim"] == "yapi"]
        by_part: dict[str, list[str]] = {}
        by_part.update({k: list(v) for k, v in bicim.items()})
        meklik = {p["id"] for p in st["parcalar"] if p.get("mek")}
        for x in kur:
            if x["kim"] in meklik:
                yapi.append(f"{x['kim']}: {x['msg']}")
            elif x["kim"] != "yapi" and "yüz yok" in x["msg"]:  # modelleme ajanı denedi, orada yüz olamıyor: kapının yeri yanlış
                yapi.append(f"{x['kim']}: {x['msg']}. Kapıyı parçanın gerçek bir yüzüne taşı")
            elif x["kim"] != "yapi" and "vida yer" in x["msg"] and (x["kim"], "vida") in denenen:
                yapi.append(f"{x['kim']}: {x['msg']}. Kapıyı bu yüzlerden birine taşı ya da aralik değerini küçült")
            elif x["kim"] != "yapi":
                denenen |= {(x["kim"], "vida")} if "vida yer" in x["msg"] else set()
                by_part.setdefault(x["kim"], []).append(x["msg"])
        hazir = {p["id"] for p in st["parcalar"] if p["hazir"]}
        for c in res.get("kesisim") or []:
            ab = sorted((q for q in (c["a"], c["b"]) if q["ad"] in codes and q["ad"] not in hazir), key=lambda q: q["oran"])
            bagli = any({c["a"]["ad"], c["b"]["ad"]} == {x["a"].split(".")[0].split("#")[0], x["b"].split(".")[0].split("#")[0]}
                        for x in st["baglantilar"])
            if not bagli and any(q.get("eksen") or q.get("mek") for q in st["parcalar"] if q["id"] in (c["a"]["ad"], c["b"]["ad"])):
                yapi.append(f"{c['a']['ad']} ile {c['b']['ad']} çarpışıyor: aralarını aç (kapının yerini, boyu ya da çapı değiştir)")
                continue
            if not ab:
                yapi.append(f"{c['a']['ad']} ile {c['b']['ad']} iç içe ({c['v']} mm³)")
                continue
            q, o = ab[0], c["b"] if ab[0] is c["a"] else c["a"]
            k = q["kutu"]
            if bagli and q["oran"] < 0.12 and (q["ad"], o["ad"]) in oyulan:  # model bir kez denedi: kalan küçük girişimi program oyar
                st.setdefault("yuva", []).append([q["ad"], o["ad"]])
                log(f"🔩 {q['ad']}: {o['ad']} için yuvayı program açıyor")
                continue
            oyulan.add((q["ad"], o["ad"]))
            by_part.setdefault(q["ad"], []).append(
                f"{o['ad']} ile {c['v']} mm³ iç içe: şu bölge boş olmalı X {k[0]:g}..{k[3]:g}, Y {k[1]:g}..{k[4]:g}, Z {k[2]:g}..{k[5]:g}")
        if yapi or (not by_part and res.get("ok") and not st.get("yuva")):
            st = structure(st, yapi or crit[:8], 2)
        else:
            for pid, iss in by_part.items():
                p = next((q for q in st["parcalar"] if q["id"] == pid), None)
                if p and not p["hazir"] and not stop():
                    log(f"🔧 3. ajan: {pid} düzeltiliyor ({len(iss)} ölçülen hata)")
                    model_part(p, codes, iss, 2)
            if not by_part and not st.get("yuva"):
                break
    if best[0] != n:
        _, st, codes = best
        yp.write_text(json.dumps(st, ensure_ascii=False, indent=1), encoding="utf-8")
        for p in st["parcalar"]:
            if p["id"] in codes:
                (kod_dir / f"{p['id']}.py").write_text(f"# {key(p)}\n{codes[p['id']]}", encoding="utf-8")
        res = run(st, codes)
        res["critical"] = (res.get("critical") or []) + [
            f"{p['id']}: modellenemedi, yerinde yalnız kutusu var" for p in st["parcalar"] if not p["hazir"] and p["id"] not in codes]

    # ---- 5) temiz montajda bitiriş: köşeler kırılır, resme bakılıp kaba kalan parçalar ayrıntılandırılır
    def temiz(yeni: dict) -> dict | None:
        """Değişen kodlarla montaj hâlâ sorunsuzsa sonucu, değilse None."""
        r = run(st, yeni)
        ok = r.get("ok") and not r.get("critical") and not any(shape_issues(p, r) for p in st["parcalar"] if not p["hazir"])
        return r if ok else None

    def kaydet(yeni: dict) -> None:
        for p in st["parcalar"]:
            if p["id"] in yeni:
                (kod_dir / f"{p['id']}.py").write_text(f"# {key(p)}\n{yeni[p['id']]}", encoding="utf-8")

    iz = hashlib.sha1(json.dumps(codes, sort_keys=True).encode()).hexdigest()[:12]
    if res.get("ok") and not res.get("critical") and not stop() and om.get("bitis") != iz:
        cizilen = [p for p in st["parcalar"] if not p["hazir"] and p["id"] in codes]
        for p in (bakis(prompt, cizilen, codes, res, llm, python, worker, proj, log) if cizilen else []):
            q, ne = p
            if stop():
                break
            try:
                kod = part_code(FD.ask_code(llm, base_prompt(q, PART_FIX.format(code=codes[q["id"]], issues=f"- {ne}")
                                                             + "\nDış ölçü ve bağlantı yüzleri aynı kalsın."), 2500))
            except Exception as e:  # noqa: BLE001
                log(f"{q['id']}: iyileştirme atlandı ({str(e)[:100]})")
                continue
            r = temiz({**codes, q["id"]: kod}) if kod and kod != codes[q["id"]] else None
            log(f"{'✔' if r else '↩'} {q['id']}: " + (f"iyileştirildi ({ne[:90]})" if r else "yeni hali ölçümden geçmedi, eskisi kaldı"))
            if r:
                codes, res = {**codes, q["id"]: kod}, r
                kaydet(codes)
        kirik = {p["id"]: codes[p["id"]] + KENAR for p in cizilen if not p.get("eksen") and "_kose" not in codes[p["id"]]}
        if kirik and not stop():
            r = temiz({**codes, **kirik})
            if not r:  # biri bozuyor: parça parça denenir
                iyi: dict[str, str] = {}
                for k, v in list(kirik.items())[:6]:
                    iyi |= {k: v} if temiz({**codes, **iyi, k: v}) else {}
                kirik, r = iyi, temiz({**codes, **iyi})
            if r:
                codes, res = {**codes, **kirik}, r
                kaydet(codes)
                log(f"🔩 Köşeler yuvarlatıldı: {len(kirik)} parça")
            else:
                res = run(st, codes)
        meta["bitis"] = hashlib.sha1(json.dumps(codes, sort_keys=True).encode()).hexdigest()[:12]

    meta = {**T.load(tp)["project_meta"], **meta, "placed": True}
    if res.get("ok"):
        crit = res.get("critical") or []
        adet = {p["ad"]: len(p.get("konumlar") or []) for p in res.get("parts") or []}
        ure = {p["id"]: p for p in st["parcalar"]}
        for p in ure.values():  # model metal parçaya da "3B baskı" yazabiliyor
            if "3B" in str(p.get("uretim")) and any(k in str(p.get("malzeme")).lower() for k in ("çelik", "alüminyum", "pirinç", "metal")):
                p["uretim"] = "CNC"
        meta.update({"status": "completed" if not crit else "failed", "assembly_step": res.get("assembly_step"),
                     "size_mm": res.get("size_mm"), "free_report": {"critical": crit, "warnings": res.get("warnings")},
                     "last_error": "Denetimde kalan sorunlar: " + "; ".join(crit[:3]) if crit else "",
                     "parts_list": [{"ad": a, "adet": n, "malzeme": ure.get(a, {}).get("malzeme", "") or "Çelik",
                                     "uretim": ure.get(a, {}).get("uretim", "") or ("standart" if a not in ure else "")}
                                    for a, n in adet.items()],
                     "assembly_steps": assembly_steps(st)})
        log(f"✔ Montaj: {len(adet)} parça, {res.get('instances')} adet · {len(crit)} kritik sorun")
    else:
        meta.update({"status": "failed", "last_error": f"Program çalışmadı: {str(res.get('error'))[:240]}"})
    tree = FD.write_tree(proj, meta, res if res.get("ok") else {"parts": []})
    FD._report(proj, meta, res)
    return {"ok": bool(res.get("ok")), "tree": tree, "result": res}
