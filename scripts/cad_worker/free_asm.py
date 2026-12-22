"""Serbest montaj çalıştırıcı (ayrı ortam: .venv_cad). Girdi: model kodu (.py), çıktı klasörü.

Model kodu güvenilmez: yalnız CAD kütüphaneleri içe aktarılabilir, dosya/ağ erişimi yoktur. Kod bir `nf.Montaj`
(adı `montaj` ya da herhangi bir değişken), bir `cq.Assembly` ya da tek katı (`result`) bırakır.
Denetimler: geçerli katı, hacim > 0, parçalar arası hacimsel çakışma, havada kalan (bağlantısız) parça.
Çıktı: parcalar/*.step (yerel koordinat), <ad>_montaj.step (renkli, SolidWorks için Y yukarı), stdout @@JSON.
"""
import json
import math
import re
import sys
import time
import traceback
import unicodedata
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
code_path, out_dir = Path(sys.argv[1]), Path(sys.argv[2])
CRIT = float(sys.argv[3]) if len(sys.argv) > 3 else 100.0  # mm³: bu hacmin üstündeki çakışma kritik
TOUCH = 0.5  # mm: bu kadar yakın parçalar bağlı sayılır
ALLOWED = {"cadquery", "math", "numpy", "nf_cad", "typing", "dataclasses", "itertools", "functools"}
BAD_NAMES = {"open", "eval", "exec", "compile", "__import__", "globals", "locals", "getattr", "setattr", "delattr",
             "input", "vars", "breakpoint", "memoryview"}
out = {"ok": False}


def ascii_name(s: str) -> str:
    s = unicodedata.normalize("NFKD", str(s).translate(str.maketrans("çğıöşüÇĞİÖŞÜ", "cgiosuCGIOSU")))
    s = re.sub(r"[^A-Za-z0-9_\-]+", "_", s.encode("ascii", "ignore").decode()).strip("_")
    return s[:60] or "parca"


def check_source(src: str) -> None:
    import ast
    for node in ast.walk(ast.parse(src)):
        if isinstance(node, (ast.Import, ast.ImportFrom)):
            mods = [a.name for a in node.names] if isinstance(node, ast.Import) else [node.module or ""]
            if any(m.split(".")[0] not in ALLOWED for m in mods):
                raise ValueError("İzin verilmeyen import: " + ", ".join(mods) + " (yalnız cadquery, math, numpy, nf_cad)")
        if isinstance(node, ast.Name) and node.id in BAD_NAMES:
            raise ValueError("İzin verilmeyen çağrı: " + node.id)
        if isinstance(node, ast.Attribute) and node.attr.startswith("__"):
            raise ValueError("İzin verilmeyen öznitelik: " + node.attr)
        if isinstance(node, ast.Attribute) and node.attr in ("export", "exportStep", "exportStl", "save"):
            raise ValueError("Kod dosya yazmamalı; dışa aktarımı program yapar (" + node.attr + ")")


def ipucu(e: Exception) -> str:
    """Yardımcı kütüphane yanlış kullanıldıysa doğru yazımı söyler (model aynı hatayı tekrarlamasın)."""
    import inspect
    msg = str(e)
    pub = {n: f for n, f in vars(nf).items() if inspect.isfunction(f) and not n.startswith("_")}
    met = {n: f for n, f in vars(nf.Montaj).items() if inspect.isfunction(f) and not n.startswith("_")}

    def yaz(n, f, on):
        return on + n + str(inspect.signature(f)).replace("(self, ", "(").replace("(self)", "()")
    if isinstance(e, TypeError) or isinstance(e, ValueError):
        for n, f in met.items():
            if f"{n}()" in msg:
                return "Doğru yazım: " + yaz(n, f, "montaj.")
        for n, f in pub.items():
            if f"{n}()" in msg:
                return "Doğru yazım: " + yaz(n, f, "nf.")
        if "'Montaj' object is not" in msg:
            return "montaj bir sözlük/liste değildir; başka alt montajın parçasına erişme, konumu P ölçülerinden hesapla"
    if isinstance(e, AttributeError):
        if "'Montaj'" in msg:
            return "Montaj'ın yalnız şu işlevleri var: " + "; ".join(yaz(n, f, "montaj.") for n, f in met.items())
        if "nf_cad" in msg:
            return "nf_cad işlevleri: " + ", ".join(sorted(pub)) + ". Olmayanı cadquery ile kendin yaz"
        if "'Location'" in msg:
            return "nf.konum yalnız konum (cq.Location) döndürür; geometri için cq.Workplane kullan"
    return ""


def euler(loc):
    """cq.Location -> [x, y, z, rx, ry, rz] (R = Rz*Ry*Rx, derece)."""
    t = loc.wrapped.Transformation()
    R = [[t.Value(i, j) for j in (1, 2, 3)] for i in (1, 2, 3)]
    tr = t.TranslationPart()
    ry = math.degrees(math.asin(max(-1.0, min(1.0, -R[2][0]))))
    if abs(R[2][0]) < 0.999999:
        rx = math.degrees(math.atan2(R[2][1], R[2][2]))
        rz = math.degrees(math.atan2(R[1][0], R[0][0]))
    else:  # gimbal kilidi
        rx = math.degrees(math.atan2(-R[1][2], R[1][1]))
        rz = 0.0
    return [round(tr.X(), 4), round(tr.Y(), 4), round(tr.Z(), 4), round(rx, 4), round(ry, 4), round(rz, 4)]


try:
    import cadquery as cq
    import nf_cad as nf
    from OCP.BRepAlgoAPI import BRepAlgoAPI_Common
    from OCP.BRepExtrema import BRepExtrema_DistShapeShape
    from OCP.GProp import GProp_GProps
    from OCP.BRepGProp import BRepGProp

    if len(sys.argv) > 4 and Path(sys.argv[4]).is_dir():
        nf.COTS_DIR = sys.argv[4]
    atlanan: list[str] = []

    def hosgor(ad):
        """Süs radyüsü/pahı uygulanamazsa program düşmesin: atlanır ve uyarı olur (yoksa bir model turuna mal oluyordu)."""
        asil = getattr(cq.Workplane, ad)

        def f(self, *a, **k):
            try:
                return asil(self, *a, **k)
            except TypeError:
                raise
            except Exception as e:  # noqa: BLE001
                fr = sys._getframe(1)
                if fr.f_globals.get("__name__") != "__nf_model__":  # nf kütüphanesi kendi denemesini yapar
                    raise
                atlanan.append(f"satır {fr.f_lineno}: {ad} uygulanamadı, atlandı ({str(e)[:80]})")
                return self.newObject([self.findSolid()])
        setattr(cq.Workplane, ad, f)
    hosgor("fillet")
    hosgor("chamfer")
    src = code_path.read_text(encoding="utf-8")
    check_source(src)
    nf.Montaj.kaynak = src
    ns = {"cq": cq, "nf": nf, "math": math, "__name__": "__nf_model__"}
    t0 = time.time()
    exec(compile(src, "model.py", "exec"), ns)
    m = ns.get("montaj")
    if not isinstance(m, nf.Montaj):
        m = next((v for v in ns.values() if isinstance(v, nf.Montaj)), None)
    if m is None:  # cq.Assembly ya da tek katı -> Montaj
        asm = next((v for v in ns.values() if isinstance(v, cq.Assembly)), None)
        m = nf.Montaj(ns.get("PROJE_ADI", "Montaj"))
        if asm is not None:
            for name, child in asm.traverse():
                if child.obj is None:
                    continue
                col = child.color.toTuple() if child.color is not None else (0.6, 0.63, 0.67, 1.0)
                # traverse yerel konum verir; dünya konumu üst zincirin çarpımı
                loc, p = child.loc, child.parent
                while p is not None:
                    loc = p.loc * loc
                    p = p.parent
                m.ekle(name, child.obj, renk=col, loc=loc)
        else:
            obj = next((ns[k] for k in ("result", "r", "part", "shape", "model") if k in ns), None)
            if obj is None:
                raise ValueError("Kod bir montaj bırakmadı: sonunda `montaj = nf.Montaj(...)` ile parçaları ekleyin")
            m.ekle("parca", obj)
    if getattr(m, "kp", None):  # bağlantıyla kurulan montaj: konumu, deliği, vidayı program hesaplar
        m.yerlestir()
    if not m.parcalar:
        raise ValueError("Montajda parça yok")

    def to_shape(obj):
        if isinstance(obj, cq.Workplane):
            vals = [v for v in obj.vals() if isinstance(v, cq.Shape)]
            if not vals:
                raise ValueError("boş Workplane")
            return vals[0] if len(vals) == 1 else cq.Compound.makeCompound(vals)
        if isinstance(obj, cq.Assembly):
            return obj.toCompound()
        if isinstance(obj, cq.Shape):
            return obj
        raise ValueError(f"desteklenmeyen tür: {type(obj).__name__}")

    pdir = out_dir / "parcalar"
    pdir.mkdir(parents=True, exist_ok=True)
    parts, inst, crit, warn = [], [], [], []
    kur = [{"kim": k, "msg": s} for k, s in getattr(m, "sorunlar", [])]
    crit += [f"{x['kim']}: {x['msg']}" for x in kur]
    used_names = set()
    for ad in m.sira:
        p = m.parcalar[ad]
        try:
            shp = to_shape(p["sekil"])
        except Exception as e:  # noqa: BLE001
            crit.append(f"{ad}: geometri üretilemedi ({e})")
            continue
        valid = bool(shp.isValid())
        vol = float(shp.Volume()) if valid else 0.0
        if not valid:
            crit.append(f"{ad}: geçersiz katı (isValid=False) — kesişen/sıfır kalınlıklı geometri")
        elif vol <= 1e-6:
            crit.append(f"{ad}: hacmi sıfır")
        bb = shp.BoundingBox()
        fn = ascii_name(ad)
        while fn in used_names:
            fn += "_b"
        used_names.add(fn)
        step = pdir / f"{fn}.step"
        try:
            cq.exporters.export(cq.Workplane().add(shp), str(step))
        except Exception as e:  # noqa: BLE001
            crit.append(f"{ad}: STEP yazılamadı ({e})")
        rec = {"ad": ad, "dosya_adi": fn, "step": str(step), "renk": list(p["renk"]), "malzeme": p["malzeme"],
               "kategori": p["kategori"], "not": p.get("not", ""), "gecerli": valid, "hacim_mm3": round(vol, 2),
               "kutu_mm": [round(bb.xlen, 2), round(bb.ylen, 2), round(bb.zlen, 2)],
               "konumlar": [euler(L) for L in p["konumlar"]], "dunya_kutulari": []}
        parts.append(rec)
        for k, L in enumerate(p["konumlar"]):
            w = shp.moved(L)
            inst.append({"ad": ad, "i": k, "shape": w, "bb": w.BoundingBox(), "vol": vol, "kat": p["kategori"]})
            wb = inst[-1]["bb"]
            rec["dunya_kutulari"].append([round(v, 1) for v in (wb.xmin, wb.ymin, wb.zmin, wb.xmax, wb.ymax, wb.zmax)])

    # ---- çakışma: kutular kesişen çiftlerde gerçek ortak hacim
    def overlap(a, b):
        return (min(a.xmax, b.xmax) - max(a.xmin, b.xmin) > 1e-6 and min(a.ymax, b.ymax) - max(a.ymin, b.ymin) > 1e-6
                and min(a.zmax, b.zmax) - max(a.zmin, b.zmin) > 1e-6)

    def gap(a, b):
        gx = max(0.0, a.xmin - b.xmax, b.xmin - a.xmax)
        gy = max(0.0, a.ymin - b.ymax, b.ymin - a.ymax)
        gz = max(0.0, a.zmin - b.zmax, b.zmin - a.zmax)
        return math.sqrt(gx * gx + gy * gy + gz * gz)

    fast_kinds = {"baglanti", "cıvata", "civata", "fastener"}
    budget = 900
    n = len(inst)
    links = {i: set() for i in range(n)}
    clashes = []
    kesisim, kur_modu = [], bool(getattr(m, "kp", None))
    donel = {k for k, q in getattr(m, "kp", {}).items() if q["eksen"]}

    def esik(a, b):  # dönen parçanın bağlı olmadığı parçaya az da olsa sürtmesi kritiktir
        return 1.0 if {a["ad"], b["ad"]} & donel and frozenset((a["ad"], b["ad"])) not in m.kb_cift else CRIT
    for i in range(n):
        for j in range(i + 1, n):
            a, b = inst[i], inst[j]
            if a["ad"] == b["ad"] and a["i"] == b["i"]:
                continue
            g = gap(a["bb"], b["bb"])
            pair = frozenset((a["ad"], b["ad"]))
            if pair in m.baglar:
                links[i].add(j)
                links[j].add(i)
            if g > TOUCH:
                continue
            if g <= TOUCH and not overlap(a["bb"], b["bb"]):
                links[i].add(j)
                links[j].add(i)
                continue
            if pair in m.izinler or (a["kat"] in fast_kinds and b["kat"] in fast_kinds):
                links[i].add(j)
                links[j].add(i)
                continue
            if budget <= 0:
                links[i].add(j)
                links[j].add(i)
                continue
            budget -= 1
            try:
                com = BRepAlgoAPI_Common(a["shape"].wrapped, b["shape"].wrapped)
                props = GProp_GProps()
                BRepGProp.VolumeProperties_s(com.Shape(), props)
                v = abs(props.Mass())
            except Exception:  # noqa: BLE001
                v = 0.0
            if v > 1e-3:
                clashes.append((v, a, b))
                if kur_modu and v > esik(a, b) and len(kesisim) < 12:  # çakışan bölge, iki parçanın kendi koordinatında
                    ort = cq.Shape.cast(com.Shape())
                    kesisim.append({"v": round(v, 1), **{k: {
                        "ad": q["ad"], "oran": v / max(q["vol"], 1e-6),
                        "kutu": [round(x, 1) for e in (ort.moved(m.parcalar[q["ad"]]["konumlar"][q["i"]].inverse).BoundingBox(),)
                                 for x in (e.xmin, e.ymin, e.zmin, e.xmax, e.ymax, e.zmax)]} for k, q in (("a", a), ("b", b))}})
                links[i].add(j)
                links[j].add(i)
                continue
            try:  # kutular kesişiyor ama ortak hacim yok: gerçekten değiyor mu
                d = BRepExtrema_DistShapeShape(a["shape"].wrapped, b["shape"].wrapped)
                if d.IsDone() and d.Value() <= TOUCH:
                    links[i].add(j)
                    links[j].add(i)
            except Exception:  # noqa: BLE001
                links[i].add(j)
                links[j].add(i)
    clashes.sort(key=lambda c: -c[0])
    for v, a, b in clashes[:40]:
        lab = f"{a['ad']}#{a['i'] + 1} ↔ {b['ad']}#{b['i'] + 1}: {v:.1f} mm³ iç içe"
        (crit if v > esik(a, b) else warn).append(lab)

    # ---- bağlantı grafiği: havada kalan parçalar
    seen, comps = set(), []
    for s in range(n):
        if s in seen:
            continue
        stack, comp = [s], []
        seen.add(s)
        while stack:
            k = stack.pop()
            comp.append(k)
            for q in links[k]:
                if q not in seen:
                    seen.add(q)
                    stack.append(q)
        comps.append(comp)
    floating = []
    if len(comps) > 1:
        main = max(comps, key=lambda c: sum(inst[k]["vol"] for k in c))
        for c in comps:
            if c is not main:
                floating += [f"{inst[k]['ad']}#{inst[k]['i'] + 1}" for k in c]
    for f in floating[:40]:
        crit.append(f"{f}: hiçbir parçaya değmiyor (havada)")

    # ---- renkli montaj STEP'i (SolidWorks için Y yukarı)
    asm_step = out_dir / f"{ascii_name(m.ad)}_montaj.step"
    root = cq.Assembly(name=ascii_name(m.ad), loc=cq.Location(cq.Vector(0, 0, 0), cq.Vector(1, 0, 0), -90))
    for rec in parts:
        p = m.parcalar[rec["ad"]]
        try:
            shp = to_shape(p["sekil"])
        except Exception:  # noqa: BLE001
            continue
        for k, L in enumerate(p["konumlar"]):
            root.add(shp, name=f"{rec['dosya_adi']}_{k + 1}", loc=L, color=cq.Color(*p["renk"]))
    try:
        root.save(str(asm_step), exportType="STEP")
    except TypeError:
        root.save(str(asm_step))
    allbb = None
    for it in inst:
        allbb = it["bb"] if allbb is None else allbb.add(it["bb"])
    out = {"ok": True, "assembly_step": str(asm_step), "name": m.ad, "parts": parts,
           "instances": len(inst), "critical": crit, "warnings": warn + atlanan[:10] + getattr(m, "notlar", []), "floating": floating[:40], "kur": kur, "kesisim": kesisim, "oneri": getattr(m, "oneri", []),
           "size_mm": [round(allbb.xlen, 1), round(allbb.ylen, 1), round(allbb.zlen, 1)] if allbb else [0, 0, 0],
           "seconds": round(time.time() - t0, 1)}
except Exception as e:  # noqa: BLE001
    tb = traceback.format_exc().strip().splitlines()
    line = next((ln for ln in reversed(tb) if 'File "model.py"' in ln), "")
    no = re.search(r"line (\d+)", line) or re.search(r"line (\d+)", str(e))
    kaynak = ""
    try:  # hatalı satırın kendisi: model numaradan bulmak zorunda kalmasın
        kaynak = src.splitlines()[int(no.group(1)) - 1].strip() if no else ""
    except (NameError, IndexError):
        pass
    try:
        tip = ipucu(e)
    except Exception:  # noqa: BLE001
        tip = ""
    out = {"ok": False, "error": f"{type(e).__name__}: {e}", "trace": "\n".join(tb[-5:]), "line": line.strip(),
           "source": kaynak, "hint": tip}
print("@@JSON" + json.dumps(out, ensure_ascii=False))
