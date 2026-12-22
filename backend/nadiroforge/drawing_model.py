"""Teknik resmi modelin okuması: görsel model resmi yorumlar, SolidWorks'te özellik özellik kurulacak
CADBlueprint (cad_ir) yazar. Kullanıcının Resim sekmesinde onayladığı görünüş kutuları, ölçüler ve
değişkenler modele "kesin bilgi" olarak verilir; model bunlara uymak zorundadır.

Akış: grounding(preview) -> PROMPT (resim + kesin bilgi) -> JSON -> cad_ir ön kontrol -> (hata varsa REPAIR)
      -> ölçü tablosu (kullanıcı düzeltebilir) -> build_blueprint -> global değişkenler.
"""
from __future__ import annotations

import json
import re

from . import cad_ir

VIEW_TR = {"front": "Ön", "top": "Üst", "right": "Sağ", "left": "Sol", "bottom": "Alt", "back": "Arka", "iso": "İzometri"}

RULES = """KOORDİNATLAR (SolidWorks dünyası, mm, Y yukarı). Parçayı pozitif bölgeye yerleştir:
- X: ön görünüşte sağa doğru (genişlik), Y: ön görünüşte yukarı (yükseklik), Z: derinlik (ön yüz z = derinlik, arka yüz z = 0).
- Düzlemler: Front = ön görünüş, eskiz koordinatı (u, v) = (X, Y), uzatma +Z yönünde.
  Top = üst görünüş, (u, v) = (X, Z), uzatma +Y yönünde. Right = sağ görünüş, (u, v) = (Z, Y), uzatma +X yönünde.
- Üst görünüşte, ön görünüşe komşu olan kenar parçanın ön yüzüdür (z = derinlik); sağ görünüş için de aynı kural.
- Kesim yüzden başlayacaksa "face": {"normal":[0,1,0],"point":[x, y_üst, z]} ve depth_mm ver; boydan boya ise through_all.
YÖNTEM:
1. Önce parçanın ana gövdesini en çok bilgi veren görünüşün dış hattından tek SketchExtrudeBoss ile kur (çok noktalı
   line zinciri kapalı olmalı; yay gerekiyorsa arc_3pt). Dönel parçalarda (mil, burç, flanş) RevolveBoss kullan;
   konik bölümde z0'daki çap "d", z1'deki çap "d2". Ekseni boyunca uzanan delik ve iç boşluklar RevolveCut'tır;
   SketchExtrudeCut yalnız eksene dik ya da eksenden kaçık delik, cep ve kanallar içindir.
2. Sonra cepler, kanallar ve delikleri SketchExtrudeCut ile ekle (delik = circle; aynı düzlemdeki tüm delikler tek işlemde).
3. En son Fillet/Chamfer (yalnız resimde R/pah ölçüsü varsa).
4. Resimdeki her ölçü modelde bir yerde aynen kullanılmalı; ölçüsü olmayan şeyi uydurma. Simetri ve hizalamayı
   görünüşler arası izdüşümden çıkar (ön görünüşteki yükseklik = sağ görünüşteki yükseklik).
5. bounding_box_mm alanına parçanın dış ölçülerini {"x":..,"y":..,"z":..} yaz; views_cross_check ile en az bir
   ölçünün iki görünüşte aynı olduğunu göster."""

PROMPT = """Sen deneyimli bir makine teknik ressamısın. Ekteki teknik resimdeki TEK parçayı SolidWorks'te özellik özellik
kurulacak biçimde tarif et. Sayfada birden çok parça varsa yalnız aşağıdaki görünüş kutularının içindekini (ya da
kullanıcı notunda adı geçeni) kur; öteki parçaları, montaj ve patlatılmış resimleri yok say.

KULLANICININ ONAYLADIĞI BİLGİ (kesin doğru kabul et, bunlarla çelişme):
{grounding}

{rules}

ŞEMA (yalnız bu alanlar): {schema}

Önce en fazla 6 satırda parçayı yorumla (ana gövde, görünüşler, delikler). Sonra TEK bir ```json``` bloğunda CADBlueprint ver.{hint}"""

REPAIR = """Önceki CADBlueprint'in şu sorunları var:
{errors}

Önceki JSON:
```json
{blueprint}
```
KULLANICININ ONAYLADIĞI BİLGİ (kesin):
{grounding}

{rules}

Sorunları düzeltilmiş TAM CADBlueprint'i TEK bir ```json``` bloğunda ver. Açıklama yazma."""


def grounding(preview: dict | None, skip: list | None = None, variables: dict | None = None, hint: str = "",
              inch: bool = False) -> str:
    """inch: ölçü yazıları mm'ye çevrilmiş geldi (resim inç). Önizlemedeki görünüşler ve ölçüler (kullanıcının kapattıkları hariç) + değişken harfleri -> metin."""
    if not preview or not preview.get("views"):
        return "Görünüş kutusu yok: resmi kendin yorumla." + (f"\nKullanıcı notu: {hint}" if hint else "")
    off = {(str(s.get("text")), round(float(s.get("x", 0))), round(float(s.get("y", 0)))) for s in skip or []}
    names = {}
    for k, v in (variables or {}).items():
        names.setdefault(round(float(v), 4), []).append(k)
    lines = []
    if inch:
        lines.append("- RESİM İNÇ BİRİMİNDE. Aşağıdaki ölçüler mm'ye çevrildi (resimdeki yazı parantezde). JSON'daki bütün "
                     "değerler mm olmalı; resimden kendin okuduğun her ölçüyü 25.4 ile çarpıp sonucu yaz.")
    for i, v in enumerate(preview["views"], 1):
        lab = VIEW_TR.get(v.get("label") or "", "") or ("İzometri (3B resim)" if v.get("iso") else
                                                       f"etiketsiz görünüş ({v.get('where') or 'konum ?'})")
        dims = []
        for d in v.get("dims") or []:
            if (str(d["text"]), round(d["x"]), round(d["y"])) in off:
                continue
            tag = "dikey" if d.get("vertical") else "yatay"
            m = re.search(r"\d+(?:[.,]\d+)?", str(d["text"]))
            var = names.get(round(float(m.group(0).replace(",", ".")), 4)) if m else None
            if inch and m and not re.match(r"^M|.*°", str(d["text"])):
                tag += f", resimde {float(m.group(0)) / 25.4:.4g} inç"
            dims.append(f"{d['text']} ({tag}{', değişken ' + '/'.join(var) if var else ''})")
        x0, y0, x1, y1 = v["box"]
        lines.append(f"- Görünüş {i}: {lab}, resimde kutu [{x0}, {y0}, {x1}, {y1}] px; ölçüler: "
                     + (", ".join(dims) if dims else "okunamadı (resimden oku)"))
    if preview.get("texts"):
        lines.append("- Sayfadaki yazılar (antet ve notlar; diş, malzeme, adet bilgisi olabilir): "
                     + " | ".join(preview["texts"])[:900])
    if hint:
        lines.append(f"- Kullanıcı notu: {hint}")
    return "\n".join(lines)


def dims_of(preview: dict | None, skip: list | None = None) -> list[float]:
    """Kullanılan ölçü sayıları (çap/yarıçap işaretleriyle birlikte değer olarak)."""
    out = []
    off = {(str(s.get("text")), round(float(s.get("x", 0))), round(float(s.get("y", 0)))) for s in skip or []}
    for v in (preview or {}).get("views") or []:
        for d in v.get("dims") or []:
            if (str(d["text"]), round(d["x"]), round(d["y"])) in off:
                continue
            m = re.search(r"\d+(?:[.,]\d+)?", str(d["text"]))
            if m:
                out.append(float(m.group(0).replace(",", ".")))
    return out


def extract(text: str) -> dict | None:
    """Model yanıtındaki CADBlueprint JSON'u (```json``` bloğu, yoksa ilk { ... })."""
    blocks = re.findall(r"```(?:json)?\s*(\{.*?\})\s*```", text or "", re.S)
    cands = blocks or re.findall(r"\{.*\}", text or "", re.S)
    for c in sorted(cands, key=len, reverse=True):
        try:
            js = json.loads(c)
        except ValueError:
            continue
        if isinstance(js, dict) and js.get("operations"):
            return js
    return None


def check(bp_json: dict) -> tuple[list[str], list[str], list[float] | None]:
    """cad_ir şema + ön kontrol -> (hatalar, uyarılar, işlemlerden çıkan dış ölçü [x, y, z])."""
    try:
        bp = cad_ir.parse(bp_json)
    except Exception as e:  # noqa: BLE001
        return [f"şema hatası: {str(e)[:800]}"], [], None
    spec, _post, errs, warns = cad_ir.compile_blueprint(bp)
    size = None
    try:
        from .drawing_csg import bbox
        b = bbox(spec["features"]) if spec.get("features") else None
        size = [round(float(x), 2) for x in b] if b else None
    except Exception:  # noqa: BLE001
        size = None
    return errs, warns, size


def outer_mismatch(size: list[float] | None, dims: list[float]) -> list[float]:
    """Modelden çıkan dış ölçülerden resimdeki hiçbir ölçüyle tutmayanlar (yalnız resimde ölçü varsa)."""
    if not size or len(dims) < 2:
        return []
    return [s for s in size if s > 1 and not any(abs(s - d) <= max(0.3, 0.01 * d) for d in dims)]


_LABEL = {"depth_mm": "derinlik", "offset_mm": "düzlem ötelemesi", "radius": "yarıçap", "width": "genişlik",
          "height": "yükseklik", "radius_mm": "radyus", "distance_mm": "pah", "d": "çap", "z0": "başlangıç",
          "z1": "bitiş", "d2": "bitiş çapı", "thickness_mm": "kalınlık", "width_mm": "genişlik", "length_mm": "boy"}
_OP_TR = {"SketchExtrudeBoss": "Ekstrüzyon", "SketchExtrudeCut": "Kesim", "RevolveBoss": "Döndürme",
          "RevolveCut": "Döner kesim", "Fillet": "Radyus", "Chamfer": "Pah", "SheetMetalBaseFlange": "Sac",
          "EdgeFlange": "Kenar flanşı"}


def review_rows(bp: dict) -> list[dict]:
    """Ölçü tablosu: işlemlerin anlamlı ölçüleri (çizgi koordinatları hariç), okunur etiketle."""
    rows = []
    for i, op in enumerate(bp.get("operations") or []):
        name = f"{i + 1}. {_OP_TR.get(op.get('op'), op.get('op'))}"
        for k in ("depth_mm", "offset_mm", "radius_mm", "distance_mm", "thickness_mm", "width_mm", "length_mm"):
            if isinstance(op.get(k), (int, float)) and (k != "offset_mm" or op[k]):
                rows.append({"path": f"operations[{i}].{k}", "value": op[k], "label": f"{name} · {_LABEL[k]}"})
        for j, e in enumerate(op.get("entities") or []):
            for k in ("radius", "width", "height"):
                if isinstance(e.get(k), (int, float)):
                    lab = "Ø" if k == "radius" else _LABEL[k]
                    val = e[k] * 2 if k == "radius" else e[k]
                    rows.append({"path": f"operations[{i}].entities[{j}].{k}", "value": val,
                                 "label": f"{name} · {e.get('type')} {lab}", "scale": 0.5 if k == "radius" else 1})
        for j, s in enumerate(op.get("sections") or []):
            for k in ("d", "d2", "z0", "z1"):
                if isinstance(s.get(k), (int, float)):
                    rows.append({"path": f"operations[{i}].sections[{j}].{k}", "value": s[k],
                                 "label": f"{name} · bölüm {j + 1} {_LABEL[k]}"})
    return rows


def apply_rows(bp: dict, rows: list[dict]) -> dict:
    """Kullanıcının düzelttiği tablo değerlerini blueprint'e yazar (çap satırı yarıçapa çevrilir)."""
    import copy
    out = copy.deepcopy(bp)
    for r in rows:
        keys = re.findall(r"[^.\[\]]+|\[\d+\]", str(r.get("path", "")))
        try:
            val = float(str(r["value"]).replace(",", ".")) * float(r.get("scale", 1))
        except (KeyError, ValueError, TypeError):
            continue
        cur = out
        try:
            for k in keys[:-1]:
                cur = cur[int(k[1:-1])] if k.startswith("[") else cur[k]
            last = keys[-1]
            if last.startswith("["):
                cur[int(last[1:-1])] = val
            else:
                cur[last] = val
        except (KeyError, IndexError, ValueError, TypeError):
            continue
    return out


def describe(bp: dict) -> str:
    """Kurulacak özelliklerin kısa Türkçe listesi."""
    out = []
    for i, op in enumerate(bp.get("operations") or [], 1):
        kind = _OP_TR.get(op.get("op"), op.get("op"))
        ents = op.get("entities") or []
        holes = sum(1 for e in ents if e.get("type") == "circle")
        bits = []
        if op.get("plane"):
            bits.append({"Front": "ön", "Top": "üst", "Right": "sağ"}.get(op["plane"], op["plane"]) + " düzlem")
        if holes:
            bits.append(f"{holes} daire")
        if op.get("through_all"):
            bits.append("boydan boya")
        if op.get("depth_mm"):
            bits.append(f"{op['depth_mm']:g} mm")
        if op.get("radius_mm"):
            bits.append(f"R{op['radius_mm']:g}")
        if op.get("distance_mm"):
            bits.append(f"{op['distance_mm']:g} mm")
        out.append(f"{i}. {kind}" + (f" ({', '.join(bits)})" if bits else ""))
    return "\n".join(out)


def prompt(grounding_text: str, hint: str = "") -> str:
    return PROMPT.format(grounding=grounding_text, rules=RULES, schema=cad_ir.schema_hint(),
                         hint=(f"\nKullanıcı notu (güven): {hint}" if hint else ""))


def repair_prompt(bp: dict, errors: list[str], grounding_text: str) -> str:
    return REPAIR.format(errors="\n".join(f"- {e}" for e in errors[:12]), grounding=grounding_text, rules=RULES,
                         blueprint=json.dumps(bp, ensure_ascii=False)[:9000])
