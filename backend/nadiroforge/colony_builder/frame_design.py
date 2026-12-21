"""Çerçeve tipi ürünler (masa, tezgah, platform, sehpa, stand, şase) için kurallı mühendislik tasarımı.

Büyük dil modeli bu ürünlerde kiriş yerine dolu blok, havada çapraz, ayaksız tabla gibi saçma planlar
üretebiliyor. Burada model yalnız birkaç kararı verir (ölçüler, tabla kalınlığı, alt kuşak/raf, vida); geri
kalan her şey sabit mühendislik kurallarıyla hesaplanır:
  - Ayaklar ve kirişler içi boş kare kutu profil (dolu blok yok); profil ölçüsü açıklık ve yüksekliğe göre seçilir.
  - Kirişler ayakların arasına alın alına oturur (kaynaklı çerçeve), tabla üst kuşağın üstüne oturur.
  - Uzun masada orta ayak, tabla altında en çok ~600 mm arayla enine kayıt, yerden ~150 mm'de alt kuşak.
  - Ayak altında delikli taban plakası; tabla havşalı delikli, havşa başlı vidalar yüzeyle sıfır,
    vidalar profile kör perçin somunla (perçin somun) bağlanır; profilde aynı yerde delik vardır.
Konumlar kesin hesaplandığı için yapay zekâ yerleşimine gerek kalmaz (meta.placed = True).
"""
from __future__ import annotations

import json
import math
import re
from typing import Callable

from . import templates
from . import tree as T

LLM = Callable[[list[dict], int], str]

_WORDS = r"\b(masa|masas[ıi]|tezgah|tezgâh|çalışma platformu|platform|sehpa|stand|sehpas[ıi]|şase|sase|çerçeve|cerceve|" \
         r"workbench|work bench|table|desk|bench|frame|rack|raf)\b"

ASK = """Bir çerçeve ürünü (masa/tezgah/platform/stand) tasarlanacak. Kod yazma, yalnız JSON döndür.
İstek: {prompt}
JSON: {{"length": X boyu mm, "width": Y derinliği mm, "height": yerden tabla üstüne mm,
 "top": "plate" | "none", "top_thickness": mm, "top_material": "...", "frame_material": "...",
 "profile": kare kutu profil kenarı mm ya da null, "wall": et kalınlığı mm ya da null,
 "lower_frame": alt kuşak var mı (true/false), "lower_shelf": alt raf sacı var mı (true/false),
 "bolt_d": tabla vidası çapı (6/8/10) , "countersunk": havşa başlı mı (true/false)}}
İstekte verilmeyeni null bırak; uydurma ölçü verme."""

PROFILES = [(30, 2), (40, 3), (50, 3), (60, 4), (80, 4), (100, 5)]
STD_LEN = [12, 16, 20, 25, 30, 35, 40, 45, 50, 60]


_MECHANISM = (
    r"\b(teleskop\w*|telescop\w*|kademeli|3-stage|2-stage|stage|sit-stand|sit stand|"
    r"asansör\w*|asansor\w*|motor\w*|aktüatör\w*|aktuator\w*|actuator\w*|lineer|linear|"
    r"elektrik\w*|electric\w*|pnömatik|pnomatik|hidrolik|hydraulic|kayar|sürgülü|surgulu|"
    r"raylı|rayli|katlan\w*|fold\w*|hareketli|mekanizma|mechanism|eklemli|kollu|döner|doner|"
    r"konveyör|konveyor|conveyor|cnc)\b"
)


def applies(prompt: str) -> bool:
    low = (prompt or "").lower()
    if re.search(_MECHANISM, low):
        return False
    return bool(re.search(_WORDS, low))


def _num(v, lo, hi, default):
    try:
        f = float(v)
    except (TypeError, ValueError):
        return default
    return min(hi, max(lo, f)) if f > 0 else default


def _dims_from_text(prompt: str) -> list[float]:
    """'2000 mm x 1000 mm' / '2000x1000x900' -> sayılar (mm)."""
    nums = [float(x) for x in re.findall(r"(\d{3,4})(?:[.,]\d+)?\s*(?:mm)?", prompt or "")]
    return nums[:3]


def decide(prompt: str, llm: LLM | None, target: list[float] | None = None) -> dict:
    """Modelden kararlar (verirse), sonra kurallarla sınırla. Modelsiz de çalışır."""
    got: dict = {}
    if llm is not None:
        try:
            txt = llm([{"role": "user", "content": ASK.format(prompt=prompt)}], 600)
            m = re.search(r"\{.*\}", txt or "", re.S)
            got = json.loads(m.group(0)) if m else {}
        except Exception:  # noqa: BLE001
            got = {}
    nums = _dims_from_text(prompt)
    tg = list(target or []) + [None] * 3
    L = _num(got.get("length") or tg[0] or (nums[0] if len(nums) > 0 else None), 400, 6000, 1500)
    W = _num(got.get("width") or tg[1] or (nums[1] if len(nums) > 1 else None), 300, 3000, 750)
    H = _num(got.get("height") or tg[2] or (nums[2] if len(nums) > 2 else None), 300, 2500, 900)
    if W > L:
        L, W = W, L
    top = str(got.get("top") or "plate").lower()
    metal = bool(re.search(r"metal|çelik|celik|steel|sac|paslanmaz|inox", prompt.lower()))
    tt = _num(got.get("top_thickness"), 2, 40, 0)
    if not tt:
        tt = 8 if metal and L * W >= 1.5e6 else 6 if metal else 25  # çelik sac tabla / ahşap-kompozit tabla
    bays = 2 if L > 1600 else 1
    span = (L - 40) / bays
    a_rule, w_rule = next(((a, w) for a, w in PROFILES if span <= {30: 600, 40: 1000, 50: 1400, 60: 2000,
                                                                     80: 2600, 100: 9e9}[a]), PROFILES[-1])
    heavy = bool(re.search(r"endüstri|endustri|ağır|agir|heavy|industrial|atölye|atolye|kaynak", prompt.lower())) or tt >= 8
    if heavy and a_rule < 50:  # ağır hizmet / kalın çelik tabla: en az 50x50x3
        a_rule, w_rule = 50, 3
    if H > 1200 and a_rule < 60:
        a_rule, w_rule = next((a, w) for a, w in PROFILES if a > a_rule)
    a = _num(got.get("profile"), 20, 120, a_rule)
    a = max(a, a_rule - 10)  # model çok ince profil verirse kurala yaklaştır
    wall = _num(got.get("wall"), 1.5, 8, w_rule)
    wall = min(wall, a / 8)
    d = int(_num(got.get("bolt_d"), 5, 12, 8 if tt >= 6 else 6))
    d = min(templates.CSK, key=lambda k: abs(k - d))
    dk, kh, _ = templates.csk(d)
    if tt < kh + 1:  # havşa başı tablaya gömülebilsin
        d = max(k for k in templates.CSK if templates.csk(k)[1] + 1 <= tt) if tt >= 3 else 3
        dk, kh, _ = templates.csk(d)
    return {"L": L, "W": W, "H": H, "top": top != "none", "tt": tt, "a": a, "wall": round(wall, 1), "bays": bays,
            "over": 20.0, "foot_t": 10.0, "low_z": 150.0,
            "lower_frame": got.get("lower_frame") is not False,
            "lower_shelf": bool(got.get("lower_shelf")) or bool(re.search(r"alt raf|raf", prompt.lower())),
            "bolt_d": d, "csk_dk": dk, "csk": got.get("countersunk") is not False,
            "top_mat": got.get("top_material") or ("S235JR çelik sac" if metal else "Kontrplak/kompozit"),
            "frame_mat": got.get("frame_material") or "S235JR kutu profil"}


def _spaced(length: float, edge: float, gap: float) -> list[float]:
    """0..length aralığında uçlardan edge içeride, en çok gap arayla eşit konumlar."""
    usable = length - 2 * edge
    if usable <= 0:
        return [length / 2]
    n = max(2, math.ceil(usable / gap) + 1)
    return [round(edge + i * usable / (n - 1), 2) for i in range(n)]


def make_tree(prompt: str, name: str, slug: str, p: dict) -> dict:
    """Kurallı ağaç: ROOT > Çerçeve / Tabla / Bağlantı elemanları; her kopyanın dünya konumu kesin."""
    L, W, H, a, w = p["L"], p["W"], p["H"], p["a"], p["wall"]
    tt = p["tt"] if p["top"] else 0.0
    o, ft = p["over"], p["foot_t"]
    Lf, Wf = L - 2 * o, W - 2 * o          # çerçeve dış ölçüsü (tabla her yandan o kadar taşar)
    zf = H - tt                             # çerçeve üstü = tabla altı
    leg_len = zf - ft
    xs = [-Lf / 2 + a / 2] + ([0.0] if p["bays"] == 2 else []) + [Lf / 2 - a / 2]
    ys = [-Wf / 2 + a / 2, Wf / 2 - a / 2]
    d = p["bolt_d"]
    rn_len = round(w + 6, 1)                # perçin somun boyu (profil duvarı + iç kısım)
    bolt_len = next((s for s in STD_LEN if s >= tt + rn_len), STD_LEN[-1])
    hole = d + 3                            # perçin somun gövdesi için profil deliği

    nodes: list[dict] = [{"id": "ROOT", "parent_id": None, "name": name, "type": "assembly", "instances": [T.IDENT]}]
    subs = [("SUB01", "Ayaklar ve taban"), ("SUB02", "Üst kuşak ve kayıtlar"), ("SUB03", "Alt kuşak"),
            ("SUB04", "Tabla"), ("SUB05", "Bağlantı elemanları")]
    for sid, sn in subs:
        nodes.append({"id": sid, "parent_id": "ROOT", "name": sn, "type": "sub_assembly", "instances": [T.IDENT],
                      "expanded": True})

    def part(pid, parent, nm, tpl, bbox, inst, desc, mat, kind="part"):
        nodes.append({"id": pid, "parent_id": parent, "name": nm, "type": kind, "instances": inst,
                      "spec": {"description": desc, "bbox_mm": bbox, "material": mat, "template": tpl}})

    prof = f"{a:g}x{a:g}x{w:g}"
    # ---- ayaklar + taban plakaları
    fs = a + 60
    part("SUB01_PRT001", "SUB01", "Ayak", {"kind": "rect_tube", "x": a, "y": a, "wall": w, "length": leg_len},
         [a, a, leg_len], [[x, y, ft, 0, 0, 0] for x in xs for y in ys],
         f"{prof} kare kutu profil ayak, boy {leg_len:g} mm", p["frame_mat"])
    fh = [[sx * (fs / 2 - 15), sy * (fs / 2 - 15)] for sx in (-1, 1) for sy in (-1, 1)]
    part("SUB01_PRT002", "SUB01", "Ayak taban plakası", {"kind": "plate", "x": fs, "y": fs, "z": ft, "holes": fh, "hole_d": 13},
         [fs, fs, ft], [[x, y, 0, 0, 0, 0] for x in xs for y in ys],
         f"{fs:g}x{fs:g}x{ft:g} mm taban plakası, 4xØ13 zemin ankraj deliği, ayağa kaynaklı", "S235JR")

    # ---- üst kuşak: X yönünde ön/arka kirişler (ayak araları), Y yönünde yan kirişler ve enine kayıtlar
    ztop_c = zf - a / 2
    bolts: list[list[float]] = []           # tabla vida konumları (x, y)
    segs = [(xs[i] + a / 2, xs[i + 1] - a / 2) for i in range(len(xs) - 1)]
    xb_len = round(segs[0][1] - segs[0][0], 2)
    xb_holes = _spaced(xb_len, 60, 400) if p["top"] else []
    part("SUB02_PRT001", "SUB02", "Üst boyuna kiriş",
         {"kind": "rect_tube", "x": a, "y": a, "wall": w, "length": xb_len, "holes": xb_holes, "hole_face": "-x", "hole_d": hole},
         [a, a, xb_len], [[x0, y, ztop_c, 0, 90, 0] for (x0, _) in segs for y in ys],
         f"{prof} kutu profil üst boyuna kiriş, boy {xb_len:g} mm, ayaklar arasına kaynaklı", p["frame_mat"])
    for (x0, _) in segs:
        for y in ys:
            bolts += [[x0 + h, y] for h in xb_holes]
    yb_len = round(Wf - 2 * a, 2)
    y0 = -Wf / 2 + a
    yb_holes = _spaced(yb_len, 80, 400) if p["top"] else []
    cross_x = list(xs)                      # uçlarda ve orta ayakta enine kiriş
    for x0, x1 in zip(xs, xs[1:]):          # her gözde tabla altında en çok ~600 mm arayla ek kayıt
        n = math.ceil((x1 - x0) / 600) - 1
        cross_x += [round(x0 + i * (x1 - x0) / (n + 1), 2) for i in range(1, n + 1)]
    cross_x.sort()
    part("SUB02_PRT002", "SUB02", "Üst enine kiriş / kayıt",
         {"kind": "rect_tube", "x": a, "y": a, "wall": w, "length": yb_len, "holes": yb_holes, "hole_face": "-y", "hole_d": hole},
         [a, a, yb_len], [[x, y0, ztop_c, -90, 0, 0] for x in cross_x],
         f"{prof} kutu profil enine kiriş, boy {yb_len:g} mm; uçlarda ayak araları, ortada tabla kaydı", p["frame_mat"])
    for x in cross_x:
        bolts += [[x, y0 + h] for h in yb_holes]

    # ---- alt kuşak (ayaklar arası, yerden ~150 mm)
    if p["lower_frame"]:
        zl = ft + p["low_z"]
        part("SUB03_PRT001", "SUB03", "Alt boyuna kuşak", {"kind": "rect_tube", "x": a, "y": a, "wall": w, "length": xb_len},
             [a, a, xb_len], [[x0, y, zl, 0, 90, 0] for (x0, _) in segs for y in ys],
             f"{prof} kutu profil alt kuşak, boy {xb_len:g} mm", p["frame_mat"])
        part("SUB03_PRT002", "SUB03", "Alt enine kuşak", {"kind": "rect_tube", "x": a, "y": a, "wall": w, "length": yb_len},
             [a, a, yb_len], [[x, y0, zl, -90, 0, 0] for x in xs],
             f"{prof} kutu profil alt enine kuşak, boy {yb_len:g} mm", p["frame_mat"])
        if p["lower_shelf"]:
            st = 2.0
            sy = Wf - a  # boyuna kuşakların üstüne yarım profil biner; her göz için ayrı sac (orta ayak arada kalır)
            part("SUB03_PRT003", "SUB03", "Alt raf sacı", {"kind": "plate", "x": xb_len, "y": sy, "z": st},
                 [xb_len, sy, st], [[(x0 + x1) / 2, 0, zl + a / 2, 0, 0, 0] for (x0, x1) in segs],
                 f"{st:g} mm alt raf sacı, alt kuşakların üstüne oturur", "DC01 sac")

    # ---- tabla + vidalar
    if p["top"]:
        tpl = {"kind": "plate", "x": L, "y": W, "z": tt, "holes": [[round(x, 2), round(y, 2)] for x, y in bolts],
               "hole_d": d + 0.5}
        if p["csk"]:
            tpl["csk_d"] = round(p["csk_dk"] + 0.4, 1)
        part("SUB04_PRT001", "SUB04", "Tabla", tpl, [L, W, tt], [[0, 0, zf, 0, 0, 0]],
             f"{L:g}x{W:g}x{tt:g} mm tabla, {len(bolts)} adet havşalı delik (M{d})", p["top_mat"])
        part("SUB05_PRT001", "SUB05", f"M{d} perçin somun",
             {"kind": "tube", "od": hole, "wall": 1.5, "length": rn_len}, [hole, hole, rn_len],
             [[x, y, zf - rn_len, 0, 0, 0] for x, y in bolts],
             f"M{d} kör perçin somun, profilin üst duvarına takılı", "Çelik", "standard_part")
        if p["csk"]:
            part("SUB05_PRT002", "SUB05", f"M{d}x{bolt_len} havşa başlı vida",
                 {"kind": "csk_bolt", "d": d, "length": bolt_len}, [p["csk_dk"], p["csk_dk"], bolt_len],
                 [[x, y, H - bolt_len, 0, 0, 0] for x, y in bolts],
                 f"ISO 10642 M{d}x{bolt_len} havşa başlı imbus vida, başı tabla yüzeyiyle sıfır", "8.8 çelik", "standard_part")
    meta = {"name": name, "slug": slug, "prompt": prompt, "status": "building", "target_dims_mm": [L, W, H],
            "placed": True, "design": "frame",
            "design_notes": [f"Profil {prof} mm (açıklık {max(s[1] - s[0] for s in segs):.0f} mm için)",
                             f"Ayak: {len(xs) * 2} adet" + (" (orta ayaklı)" if p["bays"] == 2 else ""),
                             f"Tabla: {tt:g} mm, {len(bolts)} adet M{d} havşa başlı vida + perçin somun" if p["top"] else "Tabla yok",
                             f"Tabla altı kayıt: {len(cross_x)} adet (en çok ~600 mm ara)",
                             "Alt kuşak: yerden 150 mm" if p["lower_frame"] else "Alt kuşak yok"]}
    skel = {"length": L, "width": W, "height": H, "profile": a, "wall": w, "top_thickness": tt, "bolt_d": d}
    t, _ = T.normalize({"project_meta": meta, "master_skeleton": skel, "nodes": nodes})
    return t
