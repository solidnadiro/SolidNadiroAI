"""Ölçü tablolu teknik resimler: vision çıktısını doğrulayıp parametrik parça tanımına çevirir (saf Python).

Akış: (1) vision -> {"object", "table": {columns, rows}}  (2) vision -> harf/geometri eşlemesi
(3) `build_spec()` eşlemeyi tablo değerleriyle doğrular, hatalıysa kurallarla onarır ve
`create_parametric_part` aracının beklediği tanımı üretir (global değişkenler + her satır için konfigürasyon).
"""
from __future__ import annotations

import json
import re
from fractions import Fraction

# ISO 228 (G / BSP) boru dişi -> diş dibi matkap çapı (mm). Diş modellenmez, delik bu çapta açılır.
PIPE_THREAD_DRILL = {"1/8": 8.8, "1/4": 11.8, "3/8": 15.25, "1/2": 19.0, "3/4": 24.5, "1": 30.75,
                     "1 1/4": 39.5, "1 1/2": 45.25, "2": 57.0}

TABLE_PROMPT = (
    "This image may be a technical drawing with a dimension table (one row per model/size). "
    "Reply ONLY with JSON, no prose:\n"
    '{"object": "short part name", "has_table": true, '
    '"table": {"columns": ["MODEL", "..."], "rows": [["...", "..."]]}}\n'
    "Copy table values exactly (fractions like 3/8 stay strings, use a dot for decimals). "
    'If there is no dimension table, reply {"object": "...", "has_table": false}.'
)

MAPPING_PROMPT = (
    "Technical drawing of a part whose dimensions are letters defined in this table: {cols}. {hint}\n"
    "Map the letters to geometry. A letter between arrows along the long horizontal axis is a length or a "
    "spacing along X; a letter in the end view is a cross-section size; a letter with a leader to a small "
    "circle is that hole's diameter; fractions like 3/8 or 1/4 are pipe-thread hole sizes. A hole drawn as a "
    "circle in the front view is on the front face; a hole drawn as a rectangular section going down from the "
    "edge is on the bottom (or top) face.\n"
    "Reply ONLY JSON:\n"
    '{{"body": {{"length": "<letter>", "width": "<letter>", "height": "<letter>"}}, '
    '"hole_groups": [{{"what": "short description", "face": "left_end|right_end|top|bottom|front|back", '
    '"diameter": "<letter>", "depth": "<letter|number|through|half_height|half_width>", '
    '"count": "<number|N|N-1> (N = number in MODEL name)", "first_offset": "<expression: first hole center from left end>", '
    '"spacing": "<letter or expression>"}}]}}\n'
    "Use only table letters, numbers and + - * /."
)


# --------------------------------------------------------------------------- JSON ayıklama
def extract_json(text: str | None):
    """Model çıktısından JSON nesnesini çıkarır: kod blokları, ön/arka metin, sondaki virgüller ve
    eksik kapanış parantezleri (model sonu kesmişse) tolere edilir."""
    if not text:
        return None
    t = re.sub(r"<think>.*?</think>", "", text, flags=re.S)
    cands = re.findall(r"```(?:json)?\s*(.*?)```", t, re.S) + [t]
    for c in cands:
        start = c.find("{")
        while start != -1:
            stack, instr, esc, end = [], False, False, None
            for i in range(start, len(c)):
                ch = c[i]
                if instr:
                    if esc:
                        esc = False
                    elif ch == "\\":
                        esc = True
                    elif ch == '"':
                        instr = False
                    continue
                if ch == '"':
                    instr = True
                elif ch in "{[":
                    stack.append("}" if ch == "{" else "]")
                elif ch in "}]":
                    if stack:
                        stack.pop()
                    if not stack:
                        end = i
                        break
            blob = c[start:end + 1] if end is not None else c[start:].rstrip().rstrip("`").rstrip() + "".join(reversed(stack))
            for fix in (blob, re.sub(r",\s*([}\]])", r"\1", blob)):
                try:
                    return json.loads(fix)
                except json.JSONDecodeError:
                    pass
            start = c.find("{", start + 1)
    return None


# --------------------------------------------------------------------------- tablo
def parse_value(v) -> tuple[float | None, str | None]:
    """'29,75' -> 29.75; '3/8' -> (15.25, '3/8' boru dişi); '1 1/4' -> (39.5, '1 1/4')."""
    s = str(v).strip().replace('"', "").replace("”", "").replace("″", "").replace("G", "").strip()
    if re.fullmatch(r"\d+(\s+\d+)?/\d+|\d+\s+\d+/\d+", s) or (re.fullmatch(r"\d+/\d+", s)):
        key = re.sub(r"\s+", " ", s)
        if key in PIPE_THREAD_DRILL:
            return PIPE_THREAD_DRILL[key], key
        try:
            inch = float(sum(Fraction(p) for p in key.split()))
            return round(inch * 25.4 * 0.8, 2), key  # bilinmeyen kesir: yaklaşık diş dibi
        except (ValueError, ZeroDivisionError):
            return None, None
    s2 = s.replace(",", ".")
    try:
        return float(s2), None
    except ValueError:
        return None, None


def var_names(columns: list[str]) -> dict[str, str]:
    """Tablo harflerini SolidWorks global değişken adlarına çevirir. SW adları büyük/küçük harf ayırmaz:
    'D' ve 'd' çakışırsa küçük harfli olana '_k' eklenir."""
    out, used = {}, set()
    for c in columns:
        base = re.sub(r"[^0-9A-Za-z_]", "_", c.translate(str.maketrans("çğıöşüÇĞİÖŞÜ", "cgiosuCGIOSU"))) or "X"
        if base[0].isdigit():
            base = "P" + base
        name = base
        if name.lower() in used:
            name = base + ("_k" if base.islower() else "_2")
        used.add(name.lower())
        out[c] = name
    return out


def normalize_table(table: dict) -> dict:
    cols = [str(c).strip() for c in (table or {}).get("columns") or []]
    rows = [[str(x).strip() for x in r] for r in (table or {}).get("rows") or [] if r]
    rows = [r for r in rows if len(r) == len(cols)]
    if len(cols) < 2 or not rows:
        raise ValueError("Tablo okunamadı")
    name_col = cols[0]
    values: dict[str, list] = {c: [] for c in cols[1:]}
    threads: dict[str, str] = {}
    for r in rows:
        for c, v in zip(cols[1:], r[1:]):
            num, thr = parse_value(v)
            values[c].append(num)
            if thr:
                threads[c] = thr
    numeric = {c: v for c, v in values.items() if all(x is not None for x in v)}
    models = [r[0] for r in rows]
    n = []
    for mname in models:
        mm = re.findall(r"\d+", mname)
        n.append(int(mm[-1]) if mm else None)
    return {"name_col": name_col, "columns": list(numeric), "values": numeric, "threads": threads,
            "models": models, "N": n if all(x is not None for x in n) else None}


# --------------------------------------------------------------------------- eşleme doğrulama/onarım
_TOK = re.compile(r"[A-Za-z_][A-Za-z0-9_]*")


def _letters(expr) -> list[str]:
    return _TOK.findall(str(expr or ""))


def _eval(expr, env: dict) -> float | None:
    s = str(expr).strip().lower()
    if s in ("", "n/a", "none", "null"):
        return None
    try:
        e = str(expr)
        for k in sorted(env, key=len, reverse=True):
            e = re.sub(rf"\b{re.escape(k)}\b", repr(env[k]), e)
        if re.search(r"[A-Za-z_]", e):
            return None
        return float(eval(e, {"__builtins__": {}}, {}))  # noqa: S307 - yalnız sayı ve + - * /
    except Exception:
        return None


def build_spec(tbl: dict, mapping: dict | None, obj: str = "parca", hint: str = "") -> tuple[dict, list[str]]:
    """Eşlemeyi doğrular ve onarır. Dönüş: (create_parametric_part spec, kullanıcıya gösterilecek notlar)."""
    notes: list[str] = []
    vals = tbl["values"]
    first = {c: v[0] for c, v in vals.items()}
    threads = tbl["threads"]
    plain = [c for c in vals if c not in threads]
    body = dict((mapping or {}).get("body") or {})
    used: set[str] = set()

    def ok_dim(c):
        return c in plain

    # gövde boyu: tablodaki en büyük ölçü (genelde modelden modele değişen)
    if not ok_dim(body.get("length")) or first[body["length"]] < max(first[c] for c in plain):
        body["length"] = max(plain, key=lambda c: max(vals[c]))
        notes.append(f"Boy = {body['length']} (tablodaki en büyük ölçü)")
    used.add(body["length"])
    groups = [dict(g) for g in ((mapping or {}).get("hole_groups") or []) if isinstance(g, dict)]
    spacing_letters = {x for g in groups for x in _letters(g.get("spacing")) + _letters(g.get("first_offset"))}
    for key in ("height", "width"):
        if not ok_dim(body.get(key)) or body.get(key) in used or body.get(key) in spacing_letters:
            cands = [c for c in plain if c not in used and c not in spacing_letters]
            if not cands:
                raise ValueError("Gövde kesit ölçüleri tabloda bulunamadı")
            body[key] = max(cands, key=lambda c: first[c])
            notes.append(f"{'Yükseklik' if key == 'height' else 'Genişlik'} = {body[key]} (onarıldı)")
        used.add(body[key])
    if first[body["width"]] > first[body["height"]]:
        body["width"], body["height"] = body["height"], body["width"]
    section_min = min(first[body["width"]], first[body["height"]])

    # delik grupları: çap tablo harfi olmalı ve kesitten küçük olmalı
    clean, used_d = [], set()
    for g in groups:
        d = g.get("diameter")
        if d not in vals or first[d] >= section_min or d in used:
            alt = [c for c in vals if c not in used and c not in used_d and first[c] < section_min
                   and (c in threads or c not in spacing_letters)]
            pref = [c for c in alt if c in threads] or alt
            if not pref:
                continue
            nd = max(pref, key=lambda c: first[c]) if g.get("face") in ("left_end", "right_end") else min(pref, key=lambda c: first[c])
            notes.append(f"'{g.get('what', 'delik')}' çapı {d} -> {nd} (onarıldı)")
            g["diameter"] = nd
        used_d.add(g["diameter"])
        clean.append(g)
    # kullanılmamış diş ölçüleri: uçtaki ana kanal (en büyük) ve alt yüzde çıkış sırası
    for c in sorted([c for c in threads if c not in used_d], key=lambda c: -first[c]):
        if not any(g.get("face") in ("left_end", "right_end") for g in clean):
            clean.append({"what": f"ana kanal ({threads[c]}\")", "face": "left_end", "diameter": c,
                          "depth": "through", "count": "1"})
        else:
            sp_c = [x for g in groups for x in _letters(g.get("spacing"))] + sorted(spacing_letters)
            sp = next((x for x in sp_c if x in plain and x != body["length"] and x not in used), None)
            offs = [x for x in plain if x not in used and x not in used_d and x != sp
                    and first[x] < first[body["length"]] / 2]
            clean.append({"what": f"çıkışlar ({threads[c]}\")", "face": "bottom", "diameter": c,
                          "depth": "half_height", "count": "N" if tbl.get("N") else "1",
                          "first_offset": min(offs, key=lambda x: first[x]) if offs else "0", "spacing": sp or "0"})
        used_d.add(c)
        notes.append(f"{c} ({threads[c]}\" diş) için delik grubu eklendi")

    # kullanılmamış küçük düz ölçü (ör. d=5,5): çıkışların arasında ön yüzden geçen bağlantı delikleri
    taken = used | used_d | {x for g in clean for x in _letters(g.get("spacing")) + _letters(g.get("first_offset"))}
    row_g = next((g for g in clean if g.get("diameter") in threads and g.get("face") not in ("left_end", "right_end")
                  and _letters(g.get("spacing"))), None)
    if row_g is not None:
        for c in [c for c in plain if c not in taken and first[c] < section_min / 2]:
            clean.append({"what": f"delikler (Ø{first[c]:g})", "face": "front", "diameter": c, "depth": "through",
                          "count": "1", "spacing": row_g["spacing"]})
            used_d.add(c)
            notes.append(f"{c} bağlantı deliği olarak eklendi (çıkışların arasında, ön yüzden geçer)")

    # sıra (çoğaltma) gruplarını tutarlı yap: aynı aralıkla dizilen diş çıkışları N, aradaki diğer delikler N-1
    out_groups = []
    rows_env = []
    for i in range(len(tbl["models"])):
        env = {c: v[i] for c, v in vals.items()}
        if tbl.get("N"):
            env["N"] = tbl["N"][i]
        rows_env.append(env)
    outlet = next((g for g in clean if g.get("diameter") in threads and g.get("face") not in ("left_end", "right_end")
                   and _letters(g.get("spacing"))), None)
    end_g = next((g for g in clean if g.get("face") in ("left_end", "right_end")), None)
    # dağıtıcı (manifold) kuralı: büyük diş uçlardaki ana kanal, küçük diş çıkış sırası
    if (end_g is not None and outlet is not None and end_g.get("diameter") in threads
            and first[end_g["diameter"]] < first[outlet["diameter"]]):
        end_g["diameter"], outlet["diameter"] = outlet["diameter"], end_g["diameter"]
        notes.append(f"Ana kanal {end_g['diameter']} ({threads[end_g['diameter']]}\"), çıkışlar {outlet['diameter']} "
                     f"({threads[outlet['diameter']]}\") olarak düzeltildi (büyük diş = ana kanal)")
    manifold = end_g is not None and outlet is not None
    for g in clean:
        face = g.get("face") if g.get("face") in ("left_end", "right_end", "top", "bottom", "front", "back") else "top"
        y_frac = None
        cnt = str(g.get("count") or "1").strip()
        sp = str(g.get("spacing") or "0")
        off = str(g.get("first_offset") or "0")
        if face in ("left_end", "right_end"):
            cnt, sp, off = "1", "0", "0"
            if manifold:
                y_frac = 0.6  # ana kanal üst tarafta (çizimdeki kesit), bağlantı delikleri altta kalır
        elif outlet is not None and g is not outlet and _letters(outlet.get("spacing")) == _letters(sp) and tbl.get("N"):
            cnt, off = "N-1", f"{outlet.get('first_offset', '0')} + {outlet['spacing']} / 2"
            if manifold and face in ("top", "bottom") and g.get("diameter") not in threads:
                face = "front"  # bağlantı delikleri çıkışlarla aynı yüzden ana kanalı delmesin: ön yüzden, altta
                notes.append(f"'{g.get('what')}' ön yüze alındı (ana kanalı kesmesin)")
            if manifold and face in ("front", "back"):
                y_frac = 0.25
        elif g is outlet and tbl.get("N"):
            cnt = "N"  # diş çıkış sırası: model numarası = çıkış adedi (ör. X2 -> 2 çıkış)
            if face in ("front", "back") and not hint:
                face = "bottom"
                notes.append(f"'{g.get('what')}' diş çıkışları alt yüze alındı (kesitte görünen delikler)")
            if str(g.get("depth") or "").lower() in ("", "through"):
                g = dict(g, depth="half_height" if face in ("top", "bottom") else "half_width")
            if manifold and face == "bottom":
                g = dict(g, depth="channel")  # alttan ana kanal eksenine kadar
        depth = str(g.get("depth") or "through").lower()
        if depth not in ("through", "half_height", "half_width", "channel") and _eval(depth, rows_env[0]) is None:
            depth = "through"
        # sığma kontrolü: her satırda son delik gövdenin içinde olmalı
        for env in rows_env:
            c_, s_, o_ = _eval(cnt, env) or 1, _eval(sp, env) or 0, _eval(off, env) or 0
            if o_ + (c_ - 1) * s_ > env[body["length"]]:
                notes.append(f"'{g.get('what')}' bazı modellerde boya sığmıyor; kontrol edin")
                break
        dlt = g["diameter"]
        label = (f"ana kanal ({threads[dlt]}\")" if face in ("left_end", "right_end") else f"çıkışlar ({threads[dlt]}\")")             if dlt in threads else f"delikler (Ø{first[dlt]:g})"
        out_groups.append({"what": label, "face": face, "diameter": g["diameter"],
                           "depth": depth, "count": cnt, "first_offset": off, "spacing": sp,
                           **({"y_frac": y_frac} if y_frac is not None else {})})

    names = var_names(list(vals) + (["N"] if tbl.get("N") else []))
    variables = {names[c]: first[c] for c in vals}
    if tbl.get("N"):
        variables[names["N"]] = tbl["N"][0]
    configs = []
    for i, mname in enumerate(tbl["models"]):
        v = {names[c]: vals[c][i] for c in vals}
        if tbl.get("N"):
            v[names["N"]] = tbl["N"][i]
        configs.append({"name": mname, "values": v})

    def ren(expr):
        return re.sub(_TOK, lambda m_: names.get(m_.group(0), m_.group(0)), str(expr))

    spec = {"name": obj, "variables": variables,
            "thread_notes": {names[c]: f'{t}" boru dişi (G/BSP), diş dibi Ø{first[c]}' for c, t in threads.items()},
            "body": {k: names[v] for k, v in body.items() if k in ("length", "width", "height")},
            "hole_groups": [dict(g, diameter=names[g["diameter"]], count=ren(g["count"]), spacing=ren(g["spacing"]),
                                 first_offset=ren(g["first_offset"]),
                                 depth=g["depth"] if g["depth"] in ("through", "half_height", "half_width", "channel") else ren(g["depth"]))
                            for g in out_groups],
            "configurations": configs}
    return spec, notes


def describe(spec: dict) -> str:
    b = spec["body"]
    lines = [f"Gövde: boy {b['length']}, yükseklik {b['height']}, genişlik {b['width']}"]
    face_tr = {"left_end": "sol uç", "right_end": "sağ uç", "top": "üst", "bottom": "alt", "front": "ön", "back": "arka"}
    for g in spec["hole_groups"]:
        s = f"{g['what']}: Ø{g['diameter']}, {face_tr.get(g['face'], g['face'])} yüz"
        if g["count"] not in ("1", "1.0"):
            s += f", adet {g['count']}, ilk {g['first_offset']}, aralık {g['spacing']}"
        dep = {"through": "boydan boya", "half_height": "yarı yükseklik", "half_width": "yarı genişlik",
               "channel": "ana kanala kadar"}.get(g["depth"], g["depth"])
        s += f", derinlik {dep}"
        lines.append(s)
    lines.append(f"Modeller (tablo satırları): {', '.join(c['name'] for c in spec['configurations'])}")
    return "\n".join("• " + x for x in lines)
