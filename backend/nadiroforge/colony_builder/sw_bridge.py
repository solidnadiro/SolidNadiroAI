"""SOLIDWORKS içe aktarım köprüsü (isteğe bağlı): project_tree.json hiyerarşisinden .SLDPRT / .SLDASM kurar.

Her benzersiz parçanın STEP'i bir kez açılıp SLDPRT olarak kaydedilir; alt montajlar en alttan başlanarak
kurulur, her bileşen JSON'daki konum ve dönüşle yerleştirilip sabitlenir. Çıktı: <proje>/solidworks/.
"""
from __future__ import annotations

import contextlib
import math
from pathlib import Path

from . import tree as T

SW_DEFAULT_TEMPLATE_ASSEMBLY = 9


def rot_matrix(rx: float, ry: float, rz: float) -> list[list[float]]:
    """R = Rz * Ry * Rx (önce X, sonra Y, sonra Z; sabit eksenler). Sütun vektör kuralı."""
    cx, sx = math.cos(math.radians(rx)), math.sin(math.radians(rx))
    cy, sy = math.cos(math.radians(ry)), math.sin(math.radians(ry))
    cz, sz = math.cos(math.radians(rz)), math.sin(math.radians(rz))
    rxm = [[1, 0, 0], [0, cx, -sx], [0, sx, cx]]
    rym = [[cy, 0, sy], [0, 1, 0], [-sy, 0, cy]]
    rzm = [[cz, -sz, 0], [sz, cz, 0], [0, 0, 1]]

    def mul(a, b):
        return [[sum(a[i][k] * b[k][j] for k in range(3)) for j in range(3)] for i in range(3)]
    return mul(rzm, mul(rym, rxm))


# Proje ağacı Z-yukarı (zemin Z=0); SolidWorks Y-yukarı. Ana montajda (x, y, z) -> (x, z, -y): ürün ayakta durur.
Z_UP_TO_Y_UP = [[1, 0, 0], [0, 0, 1], [0, -1, 0]]


def sw_transform_data(v: list[float], world: list[list[float]] | None = None) -> list[float]:
    """SolidWorks MathTransform dizisi: satır vektör kuralı (p' = p·M + t) için R'nin devriği, öteleme metre.
    world: ana montajda uygulanacak eksen dönüşümü (Z-yukarı -> Y-yukarı)."""
    x, y, z, rx, ry, rz = (list(v) + [0] * 6)[:6]
    r = rot_matrix(rx, ry, rz)
    if world is not None:
        r = [[sum(world[i][k] * r[k][j] for k in range(3)) for j in range(3)] for i in range(3)]
        x, y, z = (sum(world[i][k] * q for k, q in enumerate((x, y, z))) for i in range(3))
    m = [r[j][i] for i in range(3) for j in range(3)]  # devrik, satır sırasıyla
    return [*m, x / 1000, y / 1000, z / 1000, 1.0, 0.0, 0.0, 0.0]


def build_in_solidworks(bridge, tree_path: str | Path, keep_open: bool = True, parasolid: bool = False) -> dict:
    """bridge: sw_tools.BRIDGE. COM iş parçacığında çalışır."""
    tree_path = Path(tree_path)
    proj = tree_path.parent
    out = proj / "solidworks"
    out.mkdir(parents=True, exist_ok=True)

    def work() -> dict:
        import pythoncom
        from win32com.client import VARIANT
        from ..sw_tools import m, qi
        tree = T.load(tree_path)
        pre = T.slug(tree["project_meta"].get("slug") or "")[:24]
        pre = f"{pre}_" if pre else ""
        sw = bridge._app()
        mu = qi(sw.GetMathUtility(), "IMathUtility")
        parts: dict[str, str] = {}
        errors: list[str] = []
        for n in tree["nodes"]:
            if not T.is_leaf(n) or not n.get("is_unique"):
                continue
            step = (n.get("artifacts") or {}).get("step_path", "")
            if not step or not Path(step).exists():
                errors.append(f"{n['id']}: STEP yok")
                continue
            # proje adı + kod + okunur ad: SolidWorks aynı adlı iki dosyayı (başka projeden) aynı anda açamaz
            target = out / "parts" / f"{pre}{n['id']}_{T.slug(n.get('name') or '')}.SLDPRT"
            target.parent.mkdir(parents=True, exist_ok=True)
            if not target.exists():
                imp = sw.GetImportFileData(step)
                doc = sw.LoadFile4(step, "r", imp, 0)
                doc = doc[0] if isinstance(doc, tuple) else doc
                if doc is None:
                    errors.append(f"{n['id']}: STEP açılamadı")
                    continue
                doc = qi(doc, "IModelDoc2")
                with contextlib.suppress(Exception):
                    doc.Extension.CustomPropertyManager("").Add3("Tanim", 30, str(n.get("name") or ""), 2)
                    if (n.get("spec") or {}).get("material"):
                        doc.Extension.CustomPropertyManager("").Add3("Malzeme", 30, str(n["spec"]["material"]), 2)
                with contextlib.suppress(Exception):  # türüne göre renk (montaj STEP'iyle aynı; 2027'de DSPBR görünüm)
                    from ..sw_extra import _apply_color
                    r, g, b = n.get("color") or T.color_of(n)
                    _apply_color(doc, "#%02x%02x%02x" % (int(r * 255), int(g * 255), int(b * 255)), sw)
                err = doc.SaveAs3(str(target), 0, 1)
                bridge._close(doc)
                if err != 0 or not target.exists():
                    errors.append(f"{n['id']}: SLDPRT kaydedilemedi ({err})")
                    continue
            parts[n["id"]] = str(target)

        # önceki aktarımdan açık kalan bu projenin montajları yeni kaydı engeller: önce kapat (üst montajlar önce)
        for _ in range(3):
            with contextlib.suppress(Exception):
                for d in list(sw.GetDocuments() or ()):
                    d = qi(d, "IModelDoc2")
                    pth = str(m(d, "GetPathName") or "")
                    if pth.lower().startswith(str(out).lower()) and pth.lower().endswith(".sldasm"):
                        sw.CloseDoc(m(d, "GetTitle"))
        tpl = m(sw, "GetUserPreferenceStringValue", SW_DEFAULT_TEMPLATE_ASSEMBLY)
        made: dict[str, str] = {}

        def build(a: dict) -> str:
            kids = T.children(tree, a["id"])
            for c in kids:  # önce alt montajlar
                if T.is_asm(c) and c["id"] not in made:
                    made[c["id"]] = build(c)
            opened = []  # AddComponent5 bileşen dosyasının bellekte açık olmasını ister
            for c in kids:
                src = made.get(c["id"]) if T.is_asm(c) else parts.get(c["id"] if c.get("is_unique") else c.get("ref_id"))
                if src and src not in [o[0] for o in opened]:
                    with contextlib.suppress(Exception):
                        d, was = bridge._open_file(src)
                        opened.append((src, d, was))
            doc = qi(sw.NewDocument(tpl, 0, 0, 0), "IModelDoc2")
            asm = qi(doc, "IAssemblyDoc")
            count = 0
            for c in kids:
                src = made.get(c["id"]) if T.is_asm(c) else parts.get(c["id"] if c.get("is_unique") else c.get("ref_id"))
                if not src:
                    continue
                for v in c.get("instances") or [T.IDENT]:
                    comp = asm.AddComponent5(src, 0, "", False, "", 0, 0, 0)
                    if comp is None:
                        errors.append(f"{c['id']}: bileşen eklenemedi")
                        continue
                    comp = qi(comp, "IComponent2")
                    data = sw_transform_data(v, None if a.get("parent_id") else Z_UP_TO_Y_UP)
                    tr = mu.CreateTransform(VARIANT(pythoncom.VT_ARRAY | pythoncom.VT_R8, data))
                    comp.Transform2 = tr
                    with contextlib.suppress(Exception):
                        comp.Select4(False, None, False)
                        asm.FixComponent()  # JSON konumu esas: bileşen sabitlenir
                    count += 1
            doc.ClearSelection2(True)
            doc.EditRebuild3()
            target = out / f"{pre}{a['id']}_{T.slug(a.get('name') or '')}.SLDASM" if a.get("parent_id") else out / f"{tree['project_meta'].get('slug') or 'Montaj'}.SLDASM"
            with contextlib.suppress(Exception):  # önceki aktarımdan açık kalan aynı dosya kaydı engeller
                old = sw.GetOpenDocumentByName(str(target))
                if old is not None:
                    bridge._close(qi(old, "IModelDoc2"))
            err = doc.SaveAs3(str(target), 0, 1)
            if err != 0:
                errors.append(f"{a['id']}: montaj kaydedilemedi ({err})")
            if parasolid and not a.get("parent_id"):  # SolidWorks'ün kendi çekirdeğinden Parasolid (.x_t) kopyası
                xt = target.with_suffix(".x_t")
                with contextlib.suppress(Exception):
                    if doc.SaveAs3(str(xt), 0, 2) == 0 and xt.exists():
                        made["__parasolid__"] = str(xt)
            for _, d, was in opened:
                if was:
                    bridge._close(d)
            if a.get("parent_id") or not keep_open:
                bridge._close(doc)
            else:
                doc.ViewZoomtofit2()
            return str(target)

        top = build(T.root(tree))
        for path in parts.values():  # içe aktarımda açık kalan parça pencerelerini kapat
            with contextlib.suppress(Exception):
                d = sw.GetOpenDocumentByName(path)
                if d is not None and qi(d, "IModelDoc2").Visible:
                    bridge._close(qi(d, "IModelDoc2"))
        if keep_open:  # parça pencereleri kapanınca başka belge öne geçebilir: montaj önde kalsın
            with contextlib.suppress(Exception):
                d = sw.GetOpenDocumentByName(top)
                if d is not None:
                    sw.ActivateDoc3(m(qi(d, "IModelDoc2"), "GetTitle"), False, 2, 0)
        xt = made.pop("__parasolid__", "")
        return {"ok": not errors, "assembly": top, "parts": len(parts), "sub_assemblies": len(made), "errors": errors[:30],
                "parasolid": xt}

    return bridge.call(work, timeout=3600)
