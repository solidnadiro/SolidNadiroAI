"""Render malzeme kütüphanesi (Blender tarafındaki düğüm ağaçları scene_blender.py'de, aynı kimliklerle).

Her parça/bileşen bir hazır malzemeyle render edilir. Seçim sırası:
1. Kullanıcının Render sekmesinde seçtiği malzeme ve renk,
2. SolidWorks'teki görünüm (adı ve DSPBR değerleri: parlak çelik, kauçuk, cam...),
3. SolidWorks'te düz renk verilmişse boya,
4. SolidWorks malzemesi (AISI 304 -> fırçalı paslanmaz, 6061 -> alüminyum, ABS -> plastik...),
5. Hiçbiri yoksa işlenmiş çelik.
"""
from __future__ import annotations

import re

# kimlik: (başlık, grup, varsayılan renk sRGB 0..1, renk seçilebilir mi)
PRESETS: dict[str, tuple[str, str, tuple[float, float, float], bool]] = {
    "steel_machined": ("İşlenmiş çelik", "metal", (0.62, 0.63, 0.64), False),
    "steel_brushed": ("Fırçalı paslanmaz", "metal", (0.66, 0.67, 0.68), False),
    "steel_polished": ("Parlak krom", "metal", (0.80, 0.81, 0.82), False),
    "aluminum_blasted": ("Kumlanmış alüminyum", "metal", (0.86, 0.87, 0.88), False),
    "aluminum_brushed": ("Fırçalı alüminyum", "metal", (0.88, 0.89, 0.90), False),
    "anodized": ("Eloksal", "metal", (0.12, 0.30, 0.62), True),
    "galvanized": ("Galvaniz", "metal", (0.70, 0.72, 0.74), False),
    "cast_iron": ("Döküm", "metal", (0.32, 0.32, 0.33), False),
    "black_oxide": ("Siyah oksit / karartma", "metal", (0.06, 0.06, 0.065), False),
    "brass": ("Pirinç", "metal", (0.89, 0.73, 0.42), False),
    "copper": ("Bakır", "metal", (0.93, 0.58, 0.45), False),
    "gold": ("Altın", "metal", (1.0, 0.80, 0.42), False),
    "paint_gloss": ("Parlak boya", "boya", (0.75, 0.08, 0.06), True),
    "powder": ("Elektrostatik boya", "boya", (0.10, 0.11, 0.12), True),
    "paint_metallic": ("Metalik boya", "boya", (0.20, 0.32, 0.55), True),
    "plastic_gloss": ("Parlak plastik", "plastik", (0.92, 0.92, 0.92), True),
    "plastic_matte": ("Mat plastik", "plastik", (0.15, 0.15, 0.16), True),
    "plastic_textured": ("Dokulu plastik", "plastik", (0.12, 0.12, 0.13), True),
    "rubber": ("Kauçuk", "plastik", (0.04, 0.04, 0.04), True),
    "glass": ("Cam", "diğer", (0.92, 0.95, 0.96), True),
    "acrylic": ("Renkli şeffaf", "diğer", (0.9, 0.35, 0.1), True),
    "wood": ("Ahşap", "diğer", (0.55, 0.36, 0.20), True),
    "concrete": ("Beton", "diğer", (0.55, 0.54, 0.52), False),
}
# Yüzey dokuları: hazır malzemenin üstüne eklenir (yordamsal, indirme gerektirmez). "image": kullanıcının resmi.
TEXTURES: dict[str, tuple[str, str]] = {
    "none": ("Yok", "Malzemenin kendi yüzeyi"),
    "brushed": ("Fırçalanmış", "Tek yönde ince çizgiler"),
    "blasted": ("Kumlanmış", "İnce, mat pürüzlü yüzey"),
    "knurl": ("Tırtıl", "Elmas desenli tutma yüzeyi"),
    "diamond": ("Baklava sac", "Kabartma desenli zemin sacı"),
    "leather": ("Deri / VDI doku", "Kalıp plastiklerinde görülen ince doku"),
    "hammer": ("Çekiçlenmiş boya", "Dalgalı, çekiç vuruşu görünümlü boya"),
    "carbon": ("Karbon fiber", "Örgülü karbon görünümü"),
    "wood_grain": ("Ahşap damarı", "Düz damarlı ahşap"),
    "image": ("Kendi resmim", "Seçtiğiniz resim yüzeye kaplanır"),
}
GROUPS = {"metal": "Metaller", "boya": "Boyalar", "plastik": "Plastik ve kauçuk", "diğer": "Diğer"}
DEFAULT = "steel_machined"

# SolidWorks görünüm dosyası adı (p2m) -> hazır malzeme. Sıra önemli: özelden genele.
_APPEARANCE = [
    (r"chrome|krom|mirror|ayna", "steel_polished"),
    (r"polished (steel|stainless)|parlak (çelik|paslanmaz)", "steel_polished"),
    (r"polished alumin", "steel_polished"),
    (r"anodi[sz]|eloksal", "anodized"),
    (r"galvani", "galvanized"),
    (r"black oxide|karart|blackened", "black_oxide"),
    (r"brushed alumin|satin alumin|fırçalı alüm", "aluminum_brushed"),
    (r"alumin|alüm", "aluminum_blasted"),
    (r"brushed|satin|fırçalı|stainless|paslanmaz", "steel_brushed"),
    (r"cast iron|döküm|dökme|wrought iron", "cast_iron"),
    (r"brass|pirinç", "brass"),
    (r"copper|bakır|bronze|bronz", "copper"),
    (r"gold|altın", "gold"),
    (r"metallic paint|car paint|metalik", "paint_metallic"),
    (r"powder|toz boya|textured paint|matte paint|mat boya", "powder"),
    (r"paint|boya|enamel|lacquer", "paint_gloss"),
    (r"rubber|kauçuk|lastik|silicone|silikon", "rubber"),
    (r"textured plastic|dokulu|vdi|mt-?\d", "plastic_textured"),
    (r"(glossy|high gloss|polished) plastic|parlak plastik", "plastic_gloss"),
    (r"plastic|plastik|abs|nylon|naylon|polyprop|polyeth", "plastic_matte"),
    (r"glass|cam\b|crystal", "glass"),
    (r"acrylic|akrilik|pmma|polycarb|lexan", "acrylic"),
    (r"wood|ahşap|oak|meşe|ceviz|walnut|maple|pine|kontrplak|mdf", "wood"),
    (r"concrete|beton", "concrete"),
    (r"steel|çelik|iron|metal", "steel_machined"),
]
# SolidWorks malzeme adı -> hazır malzeme (görünüm verilmemişse)
_MATERIAL = [
    (r"aisi ?3\d\d|aisi ?4\d\d|stainless|paslanmaz|inox|1\.43\d\d", "steel_brushed"),
    (r"gray cast|grey cast|ductile|malleable|cast iron|dökme demir|pik|gg-?\d|ggg", "cast_iron"),
    (r"\b[1-7]0\d\d\b.*(alloy|alaşım)|alumin|alüm|6061|6063|6082|7075|5754|2024|almg|alsi", "aluminum_blasted"),
    (r"brass|pirinç|cuzn", "brass"),
    (r"copper|bakır|bronze|bronz|cusn", "copper"),
    (r"abs|pc\b|polycarb|nylon|naylon|pa ?6|pa66|pom|delrin|acetal|pvc|polyprop|pp\b|pe\b|hdpe|ptfe|teflon|peek|plastic|plastik",
     "plastic_matte"),
    (r"rubber|kauçuk|elastomer|neopren|epdm|nbr|silicone|silikon", "rubber"),
    (r"glass|cam\b", "glass"),
    (r"acrylic|akrilik|pmma", "acrylic"),
    (r"wood|ahşap|oak|meşe|pine|çam ağacı|balsa|mdf|plywood|kontrplak", "wood"),
    (r"concrete|beton", "concrete"),
    (r"steel|çelik|st ?37|st ?52|s235|s275|s355|c45|ck45|1020|1023|1045|4140|4340|42crmo|iron|demir", "steel_machined"),
]


def _match(rules, text: str) -> str | None:
    t = (text or "").lower()
    for pat, pid in rules:
        if re.search(pat, t):
            return pid
    return None


def is_plain_color(look: dict) -> bool:
    """SolidWorks'te yalnız renk verilmiş (color.p2m) ya da varsayılan görünüm."""
    return (look.get("name") or "").lower() in ("color", "renk", "") or (look.get("subtype") or "").lower() == "basic"


def auto_preset(look: dict, material: str = "") -> tuple[str, list[float] | None, str]:
    """(hazır malzeme, renk ya da None = hazırın kendi rengi, neden)."""
    name = look.get("name") or ""
    color = list(look.get("color") or (0.7, 0.7, 0.7))
    if look.get("source") != "default" and not is_plain_color(look):
        pid = _match(_APPEARANCE, name)
        if pid:
            return pid, (color if PRESETS[pid][3] else None), "SolidWorks görünümü"
        if float(look.get("transparency") or 0) > 0.3:
            return "glass", color, "SolidWorks görünümü (saydam)"
        if float(look.get("metallic") or 0) > 0.5:
            pid = "steel_polished" if float(look.get("roughness") or 0) < 0.15 else "steel_brushed"
            return pid, None, "SolidWorks görünümü (metal)"
        return "plastic_gloss" if float(look.get("roughness") or 0.5) < 0.3 else "plastic_matte", color, "SolidWorks görünümü"
    if look.get("source") != "default" and is_plain_color(look):
        pid = _match(_MATERIAL, material)
        if pid in ("plastic_matte", "rubber", "acrylic", "glass", "wood"):
            return pid, color, "SolidWorks rengi + malzeme"
        return "paint_gloss", color, "SolidWorks rengi (boya)"
    pid = _match(_MATERIAL, material)
    if pid:
        return pid, None, f"SolidWorks malzemesi: {material}"
    return DEFAULT, None, "varsayılan"


def catalog() -> dict:
    return {"see_styles": {k: {"title": t, "desc": d} for k, (t, d) in SEE_STYLES.items()},
            "textures": {k: {"title": t, "desc": d} for k, (t, d) in TEXTURES.items()}, "groups": GROUPS, "presets": {k: {"title": t, "group": g, "color": list(c), "colorable": cc}
                                         for k, (t, g, c, cc) in PRESETS.items()}}


def resolve(auto: dict, override: dict | None) -> dict:
    """Kullanıcının seçimi + otomatik seçim -> {preset, color}. Renk verilmezse hazırın rengi."""
    o = dict(override or {})
    if isinstance(o.get("color"), str):
        try:
            o["color"] = hex_to_rgb(o["color"])
        except ValueError:
            o["color"] = None
    pid = o.get("preset") if o.get("preset") in PRESETS else auto.get("preset", DEFAULT)
    if pid not in PRESETS:
        pid = DEFAULT
    if o.get("color") and PRESETS[pid][3]:
        color = [float(x) for x in o["color"]][:3]
    elif o.get("preset") and o.get("preset") != auto.get("preset"):
        color = list(PRESETS[pid][2])  # başka malzeme seçildi: o malzemenin rengi
    else:
        color = auto.get("color") or list(PRESETS[pid][2])
    if not PRESETS[pid][3]:
        color = list(PRESETS[pid][2])
    out = {"preset": pid, "color": [round(float(x), 4) for x in color]}
    see = see_through(o)
    if see:
        out.update(see)
    tex = o.get("texture")
    if tex in TEXTURES and tex != "none":
        if tex == "image" and not str(o.get("image") or "").strip():
            return out
        out["texture"] = tex
        try:
            out["tex_scale"] = min(20.0, max(0.05, float(o.get("tex_scale") or 1.0)))
        except (TypeError, ValueError):
            out["tex_scale"] = 1.0
        if tex == "image":
            out["image"] = str(o["image"])
    return out


# Parça saydamlığı: herhangi bir malzemenin üstüne eklenir. transp 0 = opak, 0.95 = neredeyse görünmez.
SEE_STYLES = {
    "ghost": ("Hayalet (X-ray)", "Kenarlar belirgin kalır, içindeki parçalar görünür"),
    "glass": ("Cam gibi", "Rengini koruyan berrak, kırılmalı saydamlık"),
    "frosted": ("Buzlu cam", "Yumuşak dağıtan, mat saydamlık"),
}


def see_through(o: dict) -> dict:
    """Kullanıcı seçiminden {transp, see} (saydamlık yoksa boş)."""
    try:
        t = float(o.get("transp") or 0)
    except (TypeError, ValueError):
        t = 0.0
    if t <= 0.01:
        return {}
    style = o.get("see") if o.get("see") in SEE_STYLES else "ghost"
    return {"transp": round(min(0.95, max(0.05, t)), 3), "see": style}


def hex_to_rgb(h: str) -> list[float]:
    h = h.lstrip("#")
    return [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
