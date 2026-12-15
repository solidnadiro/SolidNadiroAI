"""SolidWorks COM araç katmanı (pywin32, süreç dışı).

Tüm COM çağrıları tek bir işçi iş parçacığında (STA) yapılır. Birimler kullanıcıya mm, API'ye metre gider.
Her araç {"ok": bool, ...} döndürür; hatalar yakalanır ve ajana okunabilir mesaj olarak verilir.
Başarılı her işlem eşdeğer VBA/C# satırları olarak `MacroRecorder`'a yazılır (Makroyu Kaydet).
"""
from __future__ import annotations

import base64
import contextlib
import io
import json
import logging
import math
import os
import queue
import re
import threading
import time
import traceback
from concurrent.futures import Future
from typing import Any, Callable

from .. import config, paths

log = logging.getLogger("nadiroforge.sw")

try:  # Windows dışında (CI) import edilebilsin
    import pythoncom
    import win32com.client
    from win32com.client import VARIANT
    HAS_COM = True
except Exception:  # pragma: no cover
    pythoncom = None
    win32com = None
    VARIANT = None
    HAS_COM = False

MM = 0.001
IID = {
    "IPartDoc": "{83A33D32-27C5-11CE-BFD4-00400513BB57}",
    "IEntity": "{83A33D65-27C5-11CE-BFD4-00400513BB57}",
    "IEdge": "{83A33D42-27C5-11CE-BFD4-00400513BB57}",
    "IFace2": "{4A8BA4D8-DA25-4B75-8E2D-4922B74D81ED}",
    "IBody2": "{3A075BFD-9962-4431-8321-7AF4903C55AD}",
    "IFeature": "{83A33D38-27C5-11CE-BFD4-00400513BB57}",
}
SW_DOC_TYPES = {1: "part", 2: "assembly", 3: "drawing"}
SW_DEFAULT_TEMPLATE_PART = 8      # swUserPreferenceStringValue_e.swDefaultTemplatePart
SW_END_BLIND, SW_END_THROUGH_ALL, SW_END_MIDPLANE = 0, 1, 6
SW_SAVEAS_COPY = 2


class SwError(RuntimeError):
    pass


# --------------------------------------------------------------------------- COM yardımcıları
SW_TLB_GUID = "{83A33D31-27C5-11CE-BFD4-00400513BB57}"
_MOD = None


def _tlb_path() -> str | None:
    import winreg
    try:
        with winreg.OpenKey(winreg.HKEY_CLASSES_ROOT, rf"TypeLib\{SW_TLB_GUID}") as k:
            ver = winreg.EnumKey(k, 0)
        for plat in ("win64", "win32"):
            for lcid in ("409", "0"):
                try:
                    p = winreg.QueryValue(winreg.HKEY_CLASSES_ROOT, rf"TypeLib\{SW_TLB_GUID}\{ver}\{lcid}\{plat}")
                    if p and os.path.exists(p):
                        return p
                except OSError:
                    pass
    except OSError:
        pass
    return None


def sw_module():
    """SolidWorks tip kütüphanesinden makepy (erken bağlama) modülü. Geç bağlama SW'de güvenilmez."""
    global _MOD
    if _MOD is not None:
        return _MOD
    from win32com.client import gencache, makepy
    path = config.get("solidworks.tlb_path") or _tlb_path()
    if not path:
        raise SwError("sldworks.tlb bulunamadı (config.json -> solidworks.tlb_path)")
    tlb = pythoncom.LoadTypeLib(path)
    a = tlb.GetLibAttr()
    try:
        _MOD = gencache.GetModuleForTypelib(a[0], a[1], a[3], a[4])
    except ImportError:
        makepy.GenerateFromTypeLibSpec(path, bForDemand=False)
        _MOD = gencache.GetModuleForTypelib(a[0], a[1], a[3], a[4])
    return _MOD


def qi(obj, name: str):
    """Tipli arayüze geçiş (VBA'daki `Set x = y`). None -> None."""
    if obj is None:
        return None
    raw = obj
    while hasattr(raw, "_oleobj_"):
        raw = raw._oleobj_
    cls = getattr(sw_module(), name)
    return cls(raw.QueryInterface(cls.CLSID, pythoncom.IID_IDispatch))


def m(obj, name: str, *args):
    """Argümansız metod/özellik farkını tolere eden çağrı."""
    attr = getattr(obj, name)
    return attr(*args) if callable(attr) else attr


def nothing():
    """Tipli (makepy) çağrılarda boş Callout/nesne argümanı."""
    return None


def r3(v) -> list[float]:
    return [round(float(x) / MM, 3) for x in v[:3]]


# --------------------------------------------------------------------------- makro kaydedici
class MacroRecorder:
    VBA_HEAD = (
        "' NadiroForge AI tarafindan uretildi\n"
        "Dim swApp As Object\nDim swModel As Object\nDim swSkMgr As Object\nDim swFeatMgr As Object\n\n"
        "Function RefPlane(idx As Integer) As Object\n"
        "    Dim f As Object: Dim n As Integer\n"
        "    Set f = swModel.FirstFeature\n"
        "    Do While Not f Is Nothing\n"
        "        If f.GetTypeName2 = \"RefPlane\" Then\n"
        "            If n = idx Then Set RefPlane = f: Exit Function\n"
        "            n = n + 1\n"
        "        End If\n"
        "        Set f = f.GetNextFeature\n"
        "    Loop\n"
        "End Function\n\n"
        "Sub main()\n"
        "    Set swApp = Application.SldWorks\n"
        "    Set swModel = swApp.ActiveDoc\n"
        "    If Not swModel Is Nothing Then Set swSkMgr = swModel.SketchManager: Set swFeatMgr = swModel.FeatureManager\n"
    )
    CS_HEAD = (
        "// NadiroForge AI tarafindan uretildi (SolidWorks VSTA C# makrosu govdesi)\n"
        "using SolidWorks.Interop.sldworks;\nusing SolidWorks.Interop.swconst;\n\n"
        "public partial class SolidWorksMacro\n{\n"
        "    public SldWorks swApp;\n\n"
        "    static Feature RefPlane(ModelDoc2 m, int idx)\n    {\n"
        "        int n = 0; var f = (Feature)m.FirstFeature();\n"
        "        while (f != null) { if (f.GetTypeName2() == \"RefPlane\") { if (n == idx) return f; n++; } f = (Feature)f.GetNextFeature(); }\n"
        "        return null;\n    }\n\n"
        "    public void Main()\n    {\n"
        "        var swModel = (ModelDoc2)swApp.ActiveDoc;\n"
        "        SketchManager swSkMgr = swModel?.SketchManager; FeatureManager swFeatMgr = swModel?.FeatureManager;\n"
    )

    def __init__(self):
        self.vba: list[str] = []
        self.cs: list[str] = []
        self.prev: tuple[list[str], list[str]] = ([], [])

    def clear(self):
        if self.vba:  # "bunu makro olarak kaydet" bir sonraki istekte gelir: son işi sakla
            self.prev = (list(self.vba), list(self.cs))
        self.vba.clear(); self.cs.clear()

    def add(self, vba: str, cs: str):
        self.vba.append(vba); self.cs.append(cs)

    def render(self, prefer_previous: bool = False) -> dict[str, str]:
        vb_, cs_ = (self.vba, self.cs)
        if prefer_previous and not vb_:
            vb_, cs_ = self.prev
            if not vb_:
                return {}
        vba = self.VBA_HEAD + "".join("    " + l + "\n" for b in vb_ for l in b.splitlines()) + "End Sub\n"
        cs = self.CS_HEAD + "".join("        " + l + "\n" for b in cs_ for l in b.splitlines()) + "    }\n}\n"
        return {"vba": vba, "cs": cs, "py": self._py(vb_)}

    PY_HEAD = (
        '"""SolidNadiro AI tarafından üretilen bağımsız SolidWorks makrosu (Python + pywin32).\n'
        'Çalıştırma: SolidWorks açıkken  python bu_dosya.py"""\n'
        "import pythoncom\nimport win32com.client\nfrom win32com.client import VARIANT\n\n"
        "swApp = win32com.client.Dispatch(\"SldWorks.Application\")\n"
        "swModel = swApp.ActiveDoc\nswSkMgr = swModel.SketchManager\nswFeatMgr = swModel.FeatureManager\n\n\n"
        "def nothing():\n    return VARIANT(pythoncom.VT_DISPATCH, None)\n\n\n"
        "def RefPlane(idx):\n    f, n = swModel.FirstFeature(), 0\n    while f is not None:\n"
        "        if f.GetTypeName2() == \"RefPlane\":\n            if n == idx:\n                return f\n"
        "            n += 1\n        f = f.GetNextFeature()\n\n\n")

    def _py(self, vb_: list[str]) -> str:
        from ..code_sanitizer import sanitize
        out = []
        for block in vb_:
            for ln in block.splitlines():
                s = sanitize(ln.strip())
                out.append(s["code"] if s["ok"] else "# (VBA, elle çevir) " + ln.strip())
        return self.PY_HEAD + "\n".join(out) + "\nswModel.ViewZoomtofit2()\n"


# --------------------------------------------------------------------------- köprü
class SwBridge:
    PLANES = {"front": 0, "top": 1, "right": 2, "ön": 0, "üst": 1, "sağ": 2}

    def __init__(self):
        self._q: "queue.Queue[tuple[Callable, tuple, dict, Future]]" = queue.Queue()
        self._thread = threading.Thread(target=self._loop, name="sw-com", daemon=True)
        self._thread.start()
        self.sw = None
        self.geom: dict[str, dict] = {"faces": {}, "edges": {}}
        self.recorder = MacroRecorder()
        self.on_log: Callable[[str], None] = lambda s: None
        self.on_event: Callable[[dict], None] = lambda ev: None
        self._undo_open = False

    # ---- iş parçacığı
    def _loop(self):
        if HAS_COM:
            pythoncom.CoInitialize()
        while True:
            fn, a, kw, fut = self._q.get()
            try:
                fut.set_result(fn(*a, **kw))
            except Exception as e:  # noqa: BLE001
                fut.set_exception(e)

    def call(self, fn: Callable, *a, timeout: float = 120, **kw):
        fut: Future = Future()
        self._q.put((fn, a, kw, fut))
        return fut.result(timeout=timeout)

    # ---- bağlantı
    def _app(self, launch: bool = False):
        if not HAS_COM:
            raise SwError("pywin32 yok / Windows değil")
        if self.sw is not None:
            try:
                self.sw.RevisionNumber()
                return self.sw
            except Exception:
                self.sw = None
        try:
            self.sw = qi(pythoncom.GetActiveObject(pythoncom.pywintypes.IID("SldWorks.Application") if hasattr(pythoncom, "pywintypes") else __import__("pywintypes").IID("SldWorks.Application")), "ISldWorks")
        except SwError:
            raise
        except Exception:
            if not launch:
                raise SwError("SolidWorks çalışmıyor. SolidWorks'ü açıp tekrar deneyin.")
            try:
                self.sw = qi(win32com.client.Dispatch("SldWorks.Application"), "ISldWorks")
                self.sw.Visible = True
            except Exception as e:  # 3DEXPERIENCE sürümleri COM ile başlatılamaz
                raise SwError("SolidWorks COM ile başlatılamadı. SolidWorks'ü (3DEXPERIENCE Launcher ile) "
                              f"açıp tekrar deneyin. ({e})")
        return self.sw

    def _active(self):
        return qi(self._app().ActiveDoc, "IModelDoc2")

    def _keep_run_doc(self, before: bool):
        """Ajan çalışırken araç çağrıları ARASINDA kullanıcı (ya da başka bir iş) çalışma başlamadan açık olan
        başka bir belgeye geçerse, sonraki araç ajanın belgesinde çalışsın. Aracın kendi geçişlerine dokunmaz."""
        run = getattr(self, "_run", None)
        if run is None:
            return
        try:
            sw = self._app()
            doc = qi(sw.ActiveDoc, "IModelDoc2")
            t = doc.GetTitle() if doc is not None else None
            if not before:
                run["last"] = t
                return
            last = run.get("last")
            if t and last and t != last and t in run["before"] and sw.GetOpenDocumentByName(last) is not None:
                sw.ActivateDoc3(last, False, 0, 0)
                log.info("etkin belge %s idi; ajanın belgesine (%s) dönüldü", t, last)
        except Exception:  # noqa: BLE001
            pass

    def _doc(self, required_type: int | None = 1):
        doc = self._active()
        if doc is None:
            raise SwError("Açık belge yok. Önce new_part() çağırın.")
        if required_type and m(doc, "GetType") != required_type:
            raise SwError("Bu işlem bir parça (part) belgesi gerektirir.")
        return doc

    def status(self) -> dict:
        try:
            sw = self.call(self._app)
            doc = self.call(self._active)
            return {"connected": True, "revision": self.call(lambda: m(sw, "RevisionNumber")),
                    "active_doc": self.call(lambda: m(doc, "GetTitle")) if doc is not None else None}
        except Exception as e:  # noqa: BLE001
            return {"connected": False, "error": str(e)}

    # ---- undo grubu
    # İki katman: (1) SolidWorks undo nesnesi (Ctrl+Z tek adım, SW bazı yüz seçimlerinde grubu bölebiliyor),
    # (2) özellik ağacı anlık görüntüsü: arayüzdeki Geri Al, ajan çalışmasında eklenen TÜM özellikleri siler.
    def _feature_names(self, doc) -> list[str]:
        out, f = [], qi(doc.FirstFeature(), "IFeature")
        while f is not None:
            out.append(f.Name)
            f = qi(f.GetNextFeature(), "IFeature")
        return out

    def begin_undo(self):
        def f():
            self._run = None
            try:
                docs = [qi(d, "IModelDoc2") for d in (self._app().GetDocuments() or ())]
                act = qi(self._app().ActiveDoc, "IModelDoc2")
                home = act.GetTitle() if act is not None else None
                self._run = {"before": {d.GetTitle() for d in docs if d is not None}, "home": home, "last": home}
            except Exception:  # noqa: BLE001
                pass
            try:
                doc = self._active()
                self._snap = {"title": doc.GetTitle() if doc is not None else None,
                              "names": set(self._feature_names(doc)) if doc is not None else set()}
                self._group_pending = doc is None
                if doc is not None and not self._undo_open:
                    doc.Extension.StartRecordingUndoObject()
                    self._undo_open = True
            except Exception as e:  # noqa: BLE001
                log.warning("undo başlatılamadı: %s", e)
        self.call(f)

    def end_undo(self, name: str = "NadiroForge AI"):
        def f():
            self._group_pending = False
            self._run = None
            if not self._undo_open:
                return
            self._undo_open = False
            doc = self._active()
            if doc is not None:
                doc.Extension.FinishRecordingUndoObject2(name[:60], False)
        try:
            self.call(f)
        except Exception as e:  # noqa: BLE001
            log.warning("undo kapatılamadı: %s", e)

    @contextlib.contextmanager
    def undo_group(self, name: str):
        self.begin_undo()
        try:
            yield
        finally:
            self.end_undo(name)

    def _rollback(self, doc) -> list[str]:
        snap = getattr(self, "_snap", None)
        if not snap:
            return []
        base = snap["names"] if snap["title"] == doc.GetTitle() else set()
        added: list[str] = []
        for _ in range(4):  # emilmiş (absorbed) çizimler bazen ikinci geçişte silinir
            removed = self._delete_new(doc, base)
            if not removed:
                break
            added += removed
        self._snap = None
        return added

    def _delete_new(self, doc, base: set) -> list[str]:
        names = [n for n in self._feature_names(doc) if n not in base]
        f = qi(doc.FirstFeature(), "IFeature")
        doc.ClearSelection2(True)
        added = []
        while f is not None:
            if f.Name in names and f.GetTypeName2() not in ("OriginProfileFeature", "RefPlane", "MaterialFolder")                     and not f.GetTypeName2().endswith("Folder") and f.GetTypeName2() not in (
                    "AmbientLight", "DirectionLight", "DetailCabinet"):
                if f.Select2(True, 0):
                    added.append(f.Name)
            f = qi(f.GetNextFeature(), "IFeature")
        if added:
            doc.Extension.DeleteSelection2(3)  # swDelete_Absorbed | swDelete_Children
            doc.ForceRebuild3(False)
        return added

    def undo(self, steps: int = 1) -> dict:
        def f():
            doc = self._doc(None)
            removed = self._rollback(doc)
            if removed:
                return {"ok": True, "message": f"Ajan işlemi geri alındı ({len(removed)} özellik silindi)",
                        "removed": removed}
            doc.EditUndo2(int(steps))
            return {"ok": True, "message": f"{steps} adım geri alındı"}
        return self.call(f)

    # =================================================================== ARAÇLAR (COM thread içinde)
    def _ref_plane(self, doc, idx: int):
        f = qi(doc.FirstFeature(), "IFeature")
        n = 0
        while f is not None:
            if f.GetTypeName2() == "RefPlane":
                if n == idx:
                    return f
                n += 1
            f = qi(f.GetNextFeature(), "IFeature")
        raise SwError("Referans düzlemi bulunamadı")

    def _last_feature(self, doc, type_name: str | None = None):
        i = 0
        while True:
            f = qi(doc.FeatureByPositionReverse(i), "IFeature")
            if f is None:
                return None
            if type_name is None or m(f, "GetTypeName2") == type_name:
                return f
            i += 1

    def _sketch_active(self, doc) -> bool:
        try:
            return doc.SketchManager.ActiveSketch is not None
        except Exception:
            return False

    def _close_sketch_and_select(self, doc):
        if self._sketch_active(doc):
            doc.SketchManager.InsertSketch(True)
        doc.ClearSelection2(True)
        sk = self._last_feature(doc, "ProfileFeature")
        if sk is None:
            raise SwError("Seçilecek çizim (sketch) yok. Önce create_sketch + çizim yapın.")
        sk.Select2(False, 0)
        return sk

    # ---- 1
    MAX_SCRATCH_DOCS = 8

    def _trim_scratch_docs(self, sw) -> None:
        """Ajanın açtığı ve kaydedilmemiş (adsız) parça belgeleri birikip SolidWorks belleğini doldurmasın:
        en yeni MAX_SCRATCH_DOCS tanesi dışındakileri kaydetmeden kapatır. Kullanıcının kendi belgelerine dokunmaz."""
        made = getattr(self, "_scratch_docs", [])
        if len(made) <= self.MAX_SCRATCH_DOCS:
            return
        old, self._scratch_docs = made[:-self.MAX_SCRATCH_DOCS], made[-self.MAX_SCRATCH_DOCS:]
        for title in old:
            with contextlib.suppress(Exception):
                d = sw.GetOpenDocumentByName(title)
                if d is not None and not (m(qi(d, "IModelDoc2"), "GetPathName") or ""):
                    sw.CloseDoc(title)

    def t_new_part(self) -> dict:
        sw = self._app(launch=True)
        tpl = config.get("solidworks.part_template") or m(sw, "GetUserPreferenceStringValue", SW_DEFAULT_TEMPLATE_PART)
        doc = qi(sw.NewDocument(tpl, 0, 0, 0), "IModelDoc2")
        if doc is None:
            raise SwError(f"Yeni parça oluşturulamadı (şablon: {tpl})")
        self.geom = {"faces": {}, "edges": {}}
        with contextlib.suppress(Exception):
            self._scratch_docs = getattr(self, "_scratch_docs", []) + [m(doc, "GetTitle")]
            self._trim_scratch_docs(sw)
        if getattr(self, "_group_pending", False) and not self._undo_open:
            doc.Extension.StartRecordingUndoObject()
            self._undo_open = True
        self.recorder.add(
            'Set swModel = swApp.NewDocument(swApp.GetUserPreferenceStringValue(8), 0, 0, 0)\n'
            'Set swSkMgr = swModel.SketchManager: Set swFeatMgr = swModel.FeatureManager',
            'swModel = (ModelDoc2)swApp.NewDocument(swApp.GetUserPreferenceStringValue(8), 0, 0, 0);\n'
            'swSkMgr = swModel.SketchManager; swFeatMgr = swModel.FeatureManager;')
        return {"ok": True, "title": m(doc, "GetTitle"), "template": tpl}

    def t_get_active_doc_info(self) -> dict:
        doc = self._active()
        if doc is None:
            return {"ok": True, "active_doc": None}
        info: dict[str, Any] = {"ok": True, "title": m(doc, "GetTitle"), "path": m(doc, "GetPathName"),
                                "type": SW_DOC_TYPES.get(m(doc, "GetType"), "?"),
                                "in_sketch": self._sketch_active(doc)}
        feats = []
        f = qi(doc.FirstFeature(), "IFeature")
        while f is not None and len(feats) < 200:
            t = m(f, "GetTypeName2")
            if t not in ("RefPlane", "OriginProfileFeature", "MaterialFolder", "HistoryFolder", "SensorFolder",
                         "DocsFolder", "DetailCabinet", "SurfaceBodyFolder", "SolidBodyFolder", "EnvFolder",
                         "InkMarkupFolder", "EqnFolder", "CommentsFolder", "FavoriteFolder", "SelectionSetFolder",
                         "MateReferenceGroupFolder", "AmbientLight", "DirectionLight", "CameraFolder", "SpotLight"):
                feats.append({"name": m(f, "Name"), "type": t})
            f = qi(f.GetNextFeature(), "IFeature")
        info["features"] = feats
        if m(doc, "GetType") == 1:
            try:
                part = qi(doc, "IPartDoc")
                bodies = part.GetBodies2(0, False) or ()
                info["solid_bodies"] = len(bodies)
                box = part.GetPartBox(True)
                if box:
                    mn, mx = r3(box[:3]), r3(box[3:6])
                    info["bbox_mm"] = {"min": mn, "max": mx, "size": [round(b - a, 3) for a, b in zip(mn, mx)]}
            except Exception as e:  # noqa: BLE001
                info["body_error"] = str(e)
        return info

    def t_get_model_state(self) -> dict:
        """Canlı sahne durumu: unsur ağacı (hata/uyarı), katı gövde, dış ölçü, yüz/kenar sayısı."""
        doc = self._active()
        if doc is None:
            return {"ok": True, "active_doc": None}
        st: dict[str, Any] = {"ok": True, "title": m(doc, "GetTitle"), "type": SW_DOC_TYPES.get(m(doc, "GetType"), "?")}
        feats, errors = [], []
        skip = ("RefPlane", "OriginProfileFeature", "MaterialFolder", "HistoryFolder", "SensorFolder", "DocsFolder",
                "DetailCabinet", "SurfaceBodyFolder", "SolidBodyFolder", "EnvFolder", "InkMarkupFolder", "EqnFolder",
                "CommentsFolder", "FavoriteFolder", "SelectionSetFolder", "MateReferenceGroupFolder", "AmbientLight",
                "DirectionLight", "CameraFolder", "SpotLight", "ProfileFeature")
        f = qi(doc.FirstFeature(), "IFeature")
        while f is not None and len(feats) < 200:
            t = m(f, "GetTypeName2")
            if t not in skip:
                name = m(f, "Name")
                code, warn = 0, False
                try:
                    r = f.GetErrorCode2()
                    code, warn = (r if isinstance(r, tuple) else (r, False))
                except Exception:  # noqa: BLE001
                    pass
                feats.append(name)
                if code:
                    errors.append({"feature": name, "type": t, "code": int(code), "warning": bool(warn)})
            f = qi(f.GetNextFeature(), "IFeature")
        st["features"] = feats
        st["feature_errors"] = errors
        if m(doc, "GetType") == 1:
            part = qi(doc, "IPartDoc")
            bodies = part.GetBodies2(0, True) or ()
            st["solid_bodies"] = len(bodies)
            nf = ne = 0
            for b in bodies:
                b = qi(b, "IBody2")
                try:
                    nf += int(b.GetFaceCount()); ne += int(b.GetEdgeCount())
                except Exception:  # noqa: BLE001
                    pass
            st["faces"], st["edges"] = nf, ne
            box = part.GetPartBox(True) if bodies else None
            if box:
                mn, mx = r3(box[:3]), r3(box[3:6])
                st["bbox_mm"] = [round(b - a, 2) for a, b in zip(mn, mx)]
        return st

    # ---- 2
    def t_create_sketch(self, plane: str = "Front", face_id: str | None = None) -> dict:
        doc = self._doc()
        if self._sketch_active(doc):
            doc.SketchManager.InsertSketch(True)
        doc.ClearSelection2(True)
        target = face_id or plane
        if isinstance(target, str) and target.upper().startswith("F") and target[1:].isdigit():
            face = self.geom["faces"].get(target.upper())
            if not face:
                raise SwError(f"{target} bilinmiyor; önce list_faces_and_edges() çağırın.")
            x, y, z = face["_pt"]
            if not doc.Extension.SelectByID2("", "FACE", x, y, z, False, 0, nothing(), 0):
                # nokta başka bir yüze/kenara denk gelebilir: yüz nesnesini doğrudan seç
                ok = False
                with contextlib.suppress(Exception):
                    ok = bool(qi(face["_obj"], "IEntity").Select4(False, nothing()))
                if not ok:
                    raise SwError(f"{target} yüzü seçilemedi")
            vba = f'swModel.Extension.SelectByID2 "", "FACE", {x!r}, {y!r}, {z!r}, False, 0, Nothing, 0'
            cs = f'swModel.Extension.SelectByID2("", "FACE", {x!r}, {y!r}, {z!r}, false, 0, null, 0);'
        else:
            idx = self.PLANES.get(str(target).strip().lower().replace(" plane", "").replace(" düzlem", ""))
            if idx is None:
                raise SwError("plane 'Front' | 'Top' | 'Right' ya da face_id 'F3' olmalı")
            self._ref_plane(doc, idx).Select2(False, 0)
            vba = f"RefPlane({idx}).Select2 False, 0"
            cs = f"RefPlane(swModel, {idx}).Select2(false, 0);"
        doc.SketchManager.InsertSketch(True)
        doc.SketchManager.AddToDB = True
        self.recorder.add(vba + "\nswSkMgr.InsertSketch True\nswSkMgr.AddToDB = True",
                          cs + "\nswSkMgr.InsertSketch(true);\nswSkMgr.AddToDB = true;")
        return {"ok": True, "sketch_on": target}

    def _need_sketch(self, doc):
        if not self._sketch_active(doc):
            raise SwError("Aktif çizim yok; önce create_sketch() çağırın.")

    # ---- 3
    def t_draw_rectangle(self, x1: float, y1: float, x2: float, y2: float) -> dict:
        doc = self._doc(); self._need_sketch(doc)
        a = [v * MM for v in (x1, y1, x2, y2)]
        r = doc.SketchManager.CreateCornerRectangle(a[0], a[1], 0, a[2], a[3], 0)
        if r is None:
            raise SwError("Dikdörtgen çizilemedi")
        self._last_segs = list(r) if isinstance(r, (list, tuple)) else [r]
        self.recorder.add(f"swSkMgr.CreateCornerRectangle {a[0]!r}, {a[1]!r}, 0, {a[2]!r}, {a[3]!r}, 0",
                          f"swSkMgr.CreateCornerRectangle({a[0]!r}, {a[1]!r}, 0, {a[2]!r}, {a[3]!r}, 0);")
        return {"ok": True, "width_mm": abs(x2 - x1), "height_mm": abs(y2 - y1)}

    def t_draw_circle(self, x: float, y: float, radius: float) -> dict:
        doc = self._doc(); self._need_sketch(doc)
        if radius <= 0:
            raise SwError("radius > 0 olmalı")
        r = doc.SketchManager.CreateCircleByRadius(x * MM, y * MM, 0, radius * MM)
        if r is None:
            raise SwError("Daire çizilemedi")
        self._last_segs = [r]
        self.recorder.add(f"swSkMgr.CreateCircleByRadius {x * MM!r}, {y * MM!r}, 0, {radius * MM!r}",
                          f"swSkMgr.CreateCircleByRadius({x * MM!r}, {y * MM!r}, 0, {radius * MM!r});")
        return {"ok": True}

    def t_draw_line(self, x1: float, y1: float, x2: float, y2: float) -> dict:
        doc = self._doc(); self._need_sketch(doc)
        a = [v * MM for v in (x1, y1, x2, y2)]
        if doc.SketchManager.CreateLine(a[0], a[1], 0, a[2], a[3], 0) is None:
            raise SwError("Çizgi çizilemedi")
        self.recorder.add(f"swSkMgr.CreateLine {a[0]!r}, {a[1]!r}, 0, {a[2]!r}, {a[3]!r}, 0",
                          f"swSkMgr.CreateLine({a[0]!r}, {a[1]!r}, 0, {a[2]!r}, {a[3]!r}, 0);")
        return {"ok": True}

    def t_draw_polygon(self, cx: float, cy: float, radius: float, sides: int = 6, inscribed: bool = True,
                       points: list | None = None) -> dict:
        """Düzgün çokgen (cx, cy, radius, sides) ya da `points` [[x,y],...] ile kapalı polyline."""
        doc = self._doc(); self._need_sketch(doc)
        if points:
            pts = [(float(p[0]) * MM, float(p[1]) * MM) for p in points]
            if len(pts) < 3:
                raise SwError("En az 3 nokta gerekli")
            vba, cs = [], []
            for (ax, ay), (bx, by) in zip(pts, pts[1:] + pts[:1]):
                doc.SketchManager.CreateLine(ax, ay, 0, bx, by, 0)
                vba.append(f"swSkMgr.CreateLine {ax!r}, {ay!r}, 0, {bx!r}, {by!r}, 0")
                cs.append(f"swSkMgr.CreateLine({ax!r}, {ay!r}, 0, {bx!r}, {by!r}, 0);")
            self.recorder.add("\n".join(vba), "\n".join(cs))
            return {"ok": True, "segments": len(pts)}
        if sides < 3:
            raise SwError("sides >= 3 olmalı")
        c = (cx * MM, cy * MM, (cx + radius) * MM, cy * MM)
        r = doc.SketchManager.CreatePolygon(c[0], c[1], 0, c[2], c[3], 0, int(sides), bool(inscribed))
        if r is None:
            raise SwError("Çokgen çizilemedi")
        self.recorder.add(f"swSkMgr.CreatePolygon {c[0]!r}, {c[1]!r}, 0, {c[2]!r}, {c[3]!r}, 0, {sides}, {inscribed}",
                          f"swSkMgr.CreatePolygon({c[0]!r}, {c[1]!r}, 0, {c[2]!r}, {c[3]!r}, 0, {sides}, {str(inscribed).lower()});")
        return {"ok": True}

    # ---- 4
    def t_extrude_boss(self, depth_mm: float, mid_plane: bool = False, reverse: bool = False) -> dict:
        doc = self._doc()
        self._close_sketch_and_select(doc)
        t1 = SW_END_MIDPLANE if mid_plane else SW_END_BLIND
        d = float(depth_mm) * MM
        feat = doc.FeatureManager.FeatureExtrusion3(True, bool(reverse), False, t1, 0, d, 0, False, False, False,
                                                    False, 0, 0, False, False, False, False, True, True, True, 0, 0,
                                                    False)
        if feat is None:
            raise SwError("Ekstrüzyon başarısız (kapalı profil olduğundan emin olun)")
        args = f"True, {reverse}, False, {t1}, 0, {d!r}, 0, False, False, False, False, 0, 0, False, False, False, False, True, True, True, 0, 0, False"
        self.recorder.add("swSkMgr.InsertSketch True\nswModel.ClearSelection2 True\n"
                          "swModel.FeatureByPositionReverse(0).Select2 False, 0\n"
                          f"swFeatMgr.FeatureExtrusion3 {args}",
                          "swSkMgr.InsertSketch(true); swModel.ClearSelection2(true);\n"
                          "((Feature)swModel.FeatureByPositionReverse(0)).Select2(false, 0);\n"
                          f"swFeatMgr.FeatureExtrusion3({args.replace('True', 'true').replace('False', 'false')});")
        return {"ok": True, "feature": m(feat, "Name")}

    def t_extrude_cut(self, depth_mm: float = 10, through_all: bool = False, reverse: bool = False) -> dict:
        doc = self._doc()
        self._close_sketch_and_select(doc)
        t1 = SW_END_THROUGH_ALL if through_all else SW_END_BLIND
        d = float(depth_mm) * MM
        feat = doc.FeatureManager.FeatureCut4(True, bool(reverse), False, t1, 0, d, 0, False, False, False, False,
                                              0, 0, False, False, False, False, False, False, True, False, False,
                                              False, 0, 0, False, False)
        if feat is None:
            # sketch yüzeyden dışarı bakıyorsa yön çevirerek tekrar dene
            feat = doc.FeatureManager.FeatureCut4(True, bool(reverse), True, t1, 0, d, 0, False, False, False,
                                                  False, 0, 0, False, False, False, False, False, False, True,
                                                  False, False, False, 0, 0, False, False)
        if feat is None:
            raise SwError("Kesme başarısız (profil gövdeyle kesişmiyor olabilir)")
        args = f"True, {reverse}, False, {t1}, 0, {d!r}, 0, False, False, False, False, 0, 0, False, False, False, False, False, False, True, False, False, False, 0, 0, False, False"
        self.recorder.add("swSkMgr.InsertSketch True\nswModel.ClearSelection2 True\n"
                          "swModel.FeatureByPositionReverse(0).Select2 False, 0\n"
                          f"swFeatMgr.FeatureCut4 {args}",
                          "swSkMgr.InsertSketch(true); swModel.ClearSelection2(true);\n"
                          "((Feature)swModel.FeatureByPositionReverse(0)).Select2(false, 0);\n"
                          f"swFeatMgr.FeatureCut4({args.replace('True', 'true').replace('False', 'false')});")
        return {"ok": True, "feature": m(feat, "Name")}

    # ---- 6 (fillet/chamfer bunu kullanır)
    def _scan(self, doc) -> dict:
        part = qi(doc, "IPartDoc")
        bodies = part.GetBodies2(0, True) or ()
        faces, edges = {}, {}
        for body in (qi(b, "IBody2") for b in bodies):
            for face in (qi(x, "IFace2") for x in (body.GetFaces() or ())):
                fid = f"F{len(faces) + 1}"
                surf = qi(face.GetSurface(), "ISurface")
                tri = face.GetTessTriangles(True) or ()
                pt = [sum(tri[i] for i in (0, 3, 6)) / 3, sum(tri[i] for i in (1, 4, 7)) / 3,
                      sum(tri[i] for i in (2, 5, 8)) / 3] if len(tri) >= 9 else [0, 0, 0]
                kind = "plane" if surf.IsPlane() else "cylinder" if surf.IsCylinder() else "other"
                faces[fid] = {"id": fid, "type": kind, "area_mm2": round(face.GetArea() / MM / MM, 2),
                              "normal": [round(n, 3) for n in face.Normal] if kind == "plane" else None,
                              "point_mm": r3(pt), "_pt": pt, "_obj": face}
            for edge in (qi(x, "IEdge") for x in (body.GetEdges() or ())):
                eid = f"E{len(edges) + 1}"
                curve = qi(edge.GetCurve(), "ICurve")
                p = edge.GetCurveParams2()
                tmid = (p[6] + p[7]) / 2
                mid = curve.Evaluate2(tmid, 0)[:3]
                s, e = list(p[0:3]), list(p[3:6])
                kind = "line" if curve.IsLine() else "circle" if curve.IsCircle() else "other"
                length = curve.GetLength3(p[6], p[7]) if hasattr(curve, "GetLength3") else math.dist(s, e)
                d = [b - a for a, b in zip(s, e)]
                dn = math.sqrt(sum(x * x for x in d)) or 1
                edges[eid] = {"id": eid, "type": kind, "length_mm": round(length / MM, 3), "mid_mm": r3(mid),
                              "dir": [round(x / dn, 3) for x in d] if kind == "line" else None, "_pt": list(mid),
                              "_obj": edge}
        self.geom = {"faces": faces, "edges": edges}
        return self.geom

    def t_list_faces_and_edges(self) -> dict:
        doc = self._doc()
        g = self._scan(doc)
        clean = lambda d: {k: v for k, v in d.items() if not k.startswith("_")}  # noqa: E731
        faces = [clean(f) for f in g["faces"].values()]
        edges = [clean(e) for e in g["edges"].values()]
        return {"ok": True, "face_count": len(faces), "edge_count": len(edges),
                "faces": faces[:80], "edges": edges[:120],
                "hint": "SolidWorks'te Y yukarıdır. Seçici anahtarlar: all, all_linear, all_circular, top, bottom, vertical, horizontal"}

    def _select_edges(self, doc, selection) -> list[str]:
        g = self._scan(doc)
        edges = list(g["edges"].values())
        if not edges:
            raise SwError("Gövdede kenar yok")
        if isinstance(selection, str):
            sel = selection.strip().lower().replace("-", "_").replace(" ", "_")
            sel = {"all_vertical": "vertical", "vertical_edges": "vertical", "all_horizontal": "horizontal",
                   "all_edges": "all", "outer": "all", "all_internal": "all", "edges": "all",
                   "top_edges": "top", "bottom_edges": "bottom", "all_lines": "all_linear",
                   "all_circles": "all_circular", "circular": "all_circular"}.get(sel, sel)
            ys = [e["_pt"][1] for e in edges]
            tol = 1e-6
            pick = {
                "all": lambda e: True,
                "all_linear": lambda e: e["type"] == "line",
                "all_circular": lambda e: e["type"] == "circle",
                "top": lambda e: abs(e["_pt"][1] - max(ys)) < tol and (e["dir"] is None or abs(e["dir"][1]) < 0.01),
                "bottom": lambda e: abs(e["_pt"][1] - min(ys)) < tol and (e["dir"] is None or abs(e["dir"][1]) < 0.01),
                "vertical": lambda e: e["dir"] is not None and abs(abs(e["dir"][1]) - 1) < 0.01,
                "horizontal": lambda e: e["dir"] is not None and abs(e["dir"][1]) < 0.01,
            }.get(sel)
            if pick is None:
                ids = [s.strip().upper() for s in selection.replace(";", ",").split(",") if s.strip()]
            else:
                ids = [e["id"] for e in edges if pick(e)]
        elif isinstance(selection, dict):
            from .selection_engine import snap_selector
            try:
                ids, warn = snap_selector(edges, selection)
            except ValueError as e:
                raise SwError(str(e)) from e
            if warn:
                log.warning("kenar seçimi: %s", warn)
        else:
            ids = [str(s).upper() for s in selection]
        doc.ClearSelection2(True)
        ok = []
        for eid in ids:
            e = g["edges"].get(eid)
            if not e:
                continue
            sd = qi(qi(doc.SelectionManager, "ISelectionMgr").CreateSelectData(), "ISelectData")
            sd.Mark = 1
            if qi(e["_obj"], "IEntity").Select4(True, sd):
                ok.append(eid)
        if not ok:
            raise SwError(f"Kenar seçilemedi: {selection}")
        return ok

    def _reselect_edges(self, doc, pts) -> int:
        """Kenarları orta noktalarından yeniden seçer (geri almadan sonra eski COM nesneleri geçersiz olur)."""
        g = self._scan(doc)
        doc.ClearSelection2(True)
        n = 0
        for pt in pts:
            best = min(g["edges"].values(), key=lambda e: sum((a - b) ** 2 for a, b in zip(e["_pt"], pt)), default=None)
            if best is None or sum((a - b) ** 2 for a, b in zip(best["_pt"], pt)) > 1e-10:
                continue
            sd = qi(qi(doc.SelectionManager, "ISelectionMgr").CreateSelectData(), "ISelectData")
            sd.Mark = 1
            if qi(best["_obj"], "IEntity").Select4(True, sd):
                n += 1
        return n

    def _edge_feature(self, doc, ids, make):
        """Kenar özelliği (radyus/pah). Hepsi birden olmazsa (komşu pahlar çakışır, ince et vb.) kenarları
        tek tek dener: olabilenleri tek özellikte toplar. -> (feature, kullanılan kenarlar, atlananlar)"""
        feat = make()
        if feat is not None or len(ids) < 2:
            return feat, ids, []
        pts = {eid: list(self.geom["edges"][eid]["_pt"]) for eid in ids if eid in self.geom["edges"]}
        self.geom = {"faces": {}, "edges": {}}  # geri almalar eski kenar nesnelerini geçersiz kılar
        good = []
        for eid in list(pts)[:60]:
            if self._reselect_edges(doc, [pts[e] for e in good + [eid]]) < len(good) + 1:
                continue
            f = make()
            if f is not None:
                good.append(eid)
                doc.EditUndo2(1)
        if not good:
            self._scan(doc)
            return None, [], ids
        self._reselect_edges(doc, [pts[e] for e in good])
        feat = make()
        self._scan(doc)
        return feat, (good if feat is not None else []), [e for e in ids if e not in good]

    def _record_edge_select(self, doc, ids):
        vba, cs = ["swModel.ClearSelection2 True"], ["swModel.ClearSelection2(true);"]
        for eid in ids:
            e = self.geom["edges"].get(eid)
            if not e:
                continue
            x, y, z = e["_pt"]
            vba.append(f'swModel.Extension.SelectByID2 "", "EDGE", {x!r}, {y!r}, {z!r}, True, 1, Nothing, 0')
            cs.append(f'swModel.Extension.SelectByID2("", "EDGE", {x!r}, {y!r}, {z!r}, true, 1, null, 0);')
        return vba, cs

    # ---- 5
    def t_add_fillet(self, radius_mm: float, edge_selection: Any = "all") -> dict:
        doc = self._doc()
        if self._sketch_active(doc):
            doc.SketchManager.InsertSketch(True)
        ids = self._select_edges(doc, edge_selection)
        r = float(radius_mm) * MM
        E = pythoncom.Empty
        feat, ids, skipped = self._edge_feature(
            doc, ids, lambda: doc.FeatureManager.FeatureFillet3(195, r, 0, 0, 0, 0, 0, E, E, E, E, E, E, E))
        if feat is None:
            raise SwError(f"Radyus R{radius_mm:g} hiçbir kenara uygulanamadı (yarıçap et kalınlığına göre büyük olabilir)")
        vba, cs = self._record_edge_select(doc, ids)
        vba.append(f"swFeatMgr.FeatureFillet3 195, {r!r}, 0, 0, 0, 0, 0, Empty, Empty, Empty, Empty, Empty, Empty, Empty")
        cs.append(f"swFeatMgr.FeatureFillet3(195, {r!r}, 0, 0, 0, 0, 0, null, null, null, null, null, null, null);")
        self.recorder.add("\n".join(vba), "\n".join(cs))
        name = "Radyus"
        self._name_feature_dim(doc, m(feat, "Name"), name, ["Radyus"])
        return {"ok": True, "edges": ids, "feature": name, "dimensions": ["Radyus"],
                **({"note": f"{len(skipped)} kenara sığmadığı için uygulanmadı"} if skipped else {})}

    def t_add_chamfer(self, distance_mm: float, edge_selection: Any = "all", angle_deg: float = 45) -> dict:
        doc = self._doc()
        if self._sketch_active(doc):
            doc.SketchManager.InsertSketch(True)
        ids = self._select_edges(doc, edge_selection)
        d = float(distance_mm) * MM
        a = math.radians(angle_deg)
        feat, ids, skipped = self._edge_feature(
            doc, ids, lambda: doc.FeatureManager.InsertFeatureChamfer(4, 1, d, a, 0, 0, 0, 0))
        if feat is None:
            raise SwError(f"Pah {distance_mm:g} mm hiçbir kenara uygulanamadı (et kalınlığına göre büyük olabilir)")
        vba, cs = self._record_edge_select(doc, ids)
        vba.append(f"swFeatMgr.InsertFeatureChamfer 4, 1, {d!r}, {a!r}, 0, 0, 0, 0")
        cs.append(f"swFeatMgr.InsertFeatureChamfer(4, 1, {d!r}, {a!r}, 0, 0, 0, 0);")
        self.recorder.add("\n".join(vba), "\n".join(cs))
        name = "Pah"
        self._name_feature_dim(doc, m(feat, "Name"), name, ["Pah"])
        return {"ok": True, "edges": ids, "feature": name, "dimensions": ["Pah"],
                **({"note": f"{len(skipped)} kenara sığmadığı için uygulanmadı"} if skipped else {})}

    # ---- üst seviye (küçük modeller için tek adımlı) araçlar
    def t_create_box(self, width_mm: float, depth_mm: float, height_mm: float, in_current_part: bool = False) -> dict:
        """Top düzleminde orijine ortalı kutu: X=width, Z=depth, Y(yukarı)=height. Varsayılan: yeni parça."""
        if not in_current_part or self._active() is None:
            self.t_new_part()
        self.t_create_sketch(plane="Top")
        self.t_draw_rectangle(-width_mm / 2, -depth_mm / 2, width_mm / 2, depth_mm / 2)
        doc = self._doc()
        hz = vt = None
        for s in getattr(self, "_last_segs", []):
            with contextlib.suppress(Exception):
                ln = qi(s, "ISketchLine")
                p0, p1 = qi(ln.GetStartPoint2(), "ISketchPoint"), qi(ln.GetEndPoint2(), "ISketchPoint")
                if abs(p0.Y - p1.Y) < 1e-9 and hz is None:
                    hz = s
                elif abs(p0.X - p1.X) < 1e-9 and vt is None:
                    vt = s
        w, d = width_mm * MM, depth_mm * MM
        self._named_dims(doc, [x for x in ((hz, "Genislik", (0.0, 0.0, d / 2 + 0.012)),
                                           (vt, "Derinlik", (w / 2 + 0.012, 0.0, 0.0))) if x[0] is not None])
        r = self.t_extrude_boss(height_mm)
        self._name_feature_dim(doc, r["feature"], "Blok", ["Yukseklik"])
        return {"ok": True, "feature": "Blok", "size_mm": [width_mm, height_mm, depth_mm],
                "dimensions": ["Genislik", "Derinlik", "Yukseklik"]}

    def t_create_cylinder(self, diameter_mm: float, height_mm: float, in_current_part: bool = False) -> dict:
        if not in_current_part or self._active() is None:
            self.t_new_part()
        self.t_create_sketch(plane="Top")
        self.t_draw_circle(0, 0, diameter_mm / 2)
        doc = self._doc()
        self._named_dims(doc, [(self._last_segs[0], "Cap", (diameter_mm * MM / 2 + 0.012, 0.0, 0.012))])
        r = self.t_extrude_boss(height_mm)
        self._name_feature_dim(doc, r["feature"], "Silindir", ["Yukseklik"])
        return {"ok": True, "feature": "Silindir", "dimensions": ["Cap", "Yukseklik"]}

    def _name_feature_dim(self, doc, feat_name: str, new_name: str, dim_names: list[str]) -> None:
        """Özelliği okunur adla yeniden adlandırır, ilk ölçülerine ad verir (hata ölümcül değil)."""
        with contextlib.suppress(Exception):
            f = self._feat_by_name(doc, feat_name)
            dd, i = f.GetFirstDisplayDimension(), 0
            while dd is not None and i < len(dim_names):
                with contextlib.suppress(Exception):
                    qi(qi(dd, "IDisplayDimension").GetDimension2(0), "IDimension").Name = dim_names[i]
                i += 1
                dd = f.GetNextDisplayDimension(dd)
            base, n = new_name, 1
            while self._feat_by_name(doc, new_name) is not None and n < 50:
                n += 1
                new_name = f"{base} {n}"
            f.Name = new_name

    FACE_DIRS = {"top": (1, 1), "bottom": (1, -1), "front": (2, 1), "back": (2, -1), "right": (0, 1), "left": (0, -1)}

    def _face_by_side(self, doc, side: str):
        side = side.lower()
        axis, sign = self.FACE_DIRS.get(side, (None, None))
        if axis is None:
            raise SwError("face: top|bottom|front|back|right|left")
        g = self._scan(doc)
        cands = [f for f in g["faces"].values() if f["type"] == "plane" and f["normal"]
                 and abs(f["normal"][axis] - sign) < 0.01]
        if not cands:
            # Parça başka düzlemde çizilmiş olabilir (ör. Ön düzlemde çizilen flanşın "üst" yüzü +Z'ye bakar).
            # O zaman en büyük düz yüzü al (top/front/right: artı yöne, bottom/back/left: eksi yöne bakanı).
            flat = [f for f in g["faces"].values() if f["type"] == "plane" and f["normal"]]
            if not flat:
                raise SwError(f"'{side}' yönüne bakan düzlemsel yüz yok")
            big = max(f["area_mm2"] for f in flat)
            big_faces = [f for f in flat if f["area_mm2"] >= 0.98 * big]
            pos = [f for f in big_faces if max(f["normal"], key=abs) * sign > 0]
            fc = max(pos or big_faces, key=lambda f: max(f["normal"], key=abs) * sign)
            log.info("'%s' yönünde yüz yok; en büyük düz yüz kullanıldı (normal %s)", side, fc["normal"])
            return fc
        # o yöndeki en dış yüz, eşitse en büyük alan
        return max(cands, key=lambda f: (round(f["_pt"][axis] * sign, 6), f["area_mm2"]))

    def t_add_hole(self, diameter_mm: float, offset_from_center_x_mm: float = 0,
                   offset_from_center_y_mm: float = 0, face: str = "top", depth_mm: float = 0) -> dict:
        """Seçilen dış yüzün merkezine göre (x_mm, y_mm) ofsetli delik. depth_mm=0 -> tamamen geçer."""
        x_mm, y_mm = float(offset_from_center_x_mm or 0), float(offset_from_center_y_mm or 0)
        doc = self._doc()
        if self._sketch_active(doc):
            doc.SketchManager.InsertSketch(True)
        fc = self._face_by_side(doc, face)
        fobj = fc["_obj"]
        box = fobj.GetBox()
        c = [(box[i] + box[i + 3]) / 2 for i in range(3)]
        axis = self.FACE_DIRS[face.lower()][0]
        c[axis] = fc["_pt"][axis]
        u, v = {1: (0, 2), 2: (0, 1), 0: (2, 1)}[axis]
        half_u, half_v = abs(box[u + 3] - box[u]) / 2, abs(box[v + 3] - box[v]) / 2
        if abs(x_mm * MM) + diameter_mm * MM / 2 > half_u + 1e-9 or abs(y_mm * MM) + diameter_mm * MM / 2 > half_v + 1e-9:
            raise SwError(f"Delik yüzün dışına taşıyor. offset_from_center_x_mm/_y_mm yüz MERKEZİNDEN kaydırmadır; yüz yarı ölçüleri "
                          f"±{half_u / MM:.1f} x ±{half_v / MM:.1f} mm. Ortadaki delik için bu parametreleri verme.")
        # Ekrandaki standart görünüşle aynı yön: Top görünüşte +y = arka (-Z), Right görünüşte +x = -Z
        su, sv = {1: (1, -1), 2: (1, 1), 0: (-1, 1)}[axis]
        c[u] += su * x_mm * MM
        c[v] += sv * y_mm * MM
        self.t_create_sketch(face_id=fc["id"])
        sk = qi(doc.SketchManager.ActiveSketch, "ISketch")
        # MathTransform.ArrayData: [R (3x3, satır), T (3), ölçek, ...]  ->  p' = (p·R + T) * s
        t = qi(sk.ModelToSketchTransform, "IMathTransform").ArrayData
        sp = [(c[0] * t[j] + c[1] * t[3 + j] + c[2] * t[6 + j] + t[9 + j]) * (t[12] or 1) for j in range(3)]
        self.t_draw_circle(sp[0] / MM, sp[1] / MM, diameter_mm / 2)
        at = list(c)
        at[u] += diameter_mm * MM / 2 + 0.008
        at[v] += 0.008
        self._named_dims(doc, [(self._last_segs[0], "DelikCap", tuple(at))])
        r = self.t_extrude_cut(depth_mm=depth_mm or 10, through_all=not depth_mm)
        name = "Delik"
        self._name_feature_dim(doc, r["feature"], name, ["DelikDerinlik"] if depth_mm else [])
        feat = self._feat_by_name(doc, name)
        return {"ok": True, "face": fc["id"], "feature": feat.Name if feat else r["feature"],
                "dimensions": ["DelikCap"] + (["DelikDerinlik"] if depth_mm else [])}

    # ---- parametrik modelleme: global değişkenler + denklemler + standart parçalar
    SW_INPUT_DIM_ON_CREATE = 10  # swUserPreferenceToggle_e.swInputDimValOnCreate

    @staticmethod
    def _fmt(v) -> str:
        if isinstance(v, str):
            return v
        v = float(v)
        return str(int(v)) if v.is_integer() else repr(round(v, 6))

    def _eqm(self, doc):
        return qi(doc.GetEquationMgr(), "IEquationMgr")

    def _set_eq(self, doc, lhs: str, rhs) -> int:
        """`"lhs" = rhs` denklemini ekler; aynı sol taraf varsa günceller. rhs sayı ya da ifade (ör. "Cap_d"*2)."""
        em = self._eqm(doc)
        key = f'"{lhs.strip(chr(34))}"'
        text = f"{key} = {self._fmt(rhs)}"
        for i in range(em.GetCount()):
            cur = em.Equation(i)
            if cur.split("=")[0].strip().lower() == key.lower():
                try:
                    em.SetEquation(i, text)
                except Exception:
                    em.Delete(i)
                    em.Add2(i, text, True)
                return i
        idx = em.Add2(-1, text, True)
        if idx < 0:
            with contextlib.suppress(Exception):
                idx = em.Add3(-1, text, True, 2, None)
        if idx < 0:
            raise SwError(f"Denklem eklenemedi: {text} (değişken adı/ifade hatalı olabilir)")
        self.recorder.add(f'swModel.GetEquationMgr.Add2 -1, "{text.replace(chr(34), chr(34) * 2)}", True',
                          f'swModel.GetEquationMgr().Add2(-1, "{text.replace(chr(34), chr(92) + chr(34))}", true);')
        return idx

    @staticmethod
    def _dim_name(dim) -> str:
        return "@".join(qi(dim, "IDimension").FullName.split("@")[:2])

    def _dim_seg(self, doc, seg, at=(0.0, 0.0, 0.0)) -> str:
        """Çizim segmentine ölçü ekler (daire -> çap, çizgi -> boy), 'D1@Sketch1' adını döndürür."""
        doc.ClearSelection2(True)
        qi(seg, "ISketchSegment").Select4(False, nothing())
        dd = doc.AddDimension2(*at)
        doc.ClearSelection2(True)
        if dd is None:
            raise SwError("Çizime ölçü eklenemedi")
        return self._dim_name(qi(dd, "IDisplayDimension").GetDimension2(0))

    def _feat_dims(self, feat) -> list[dict]:
        f = qi(feat, "IFeature")
        out, dd = [], f.GetFirstDisplayDimension()
        while dd is not None:
            dim = qi(qi(dd, "IDisplayDimension").GetDimension2(0), "IDimension")
            out.append({"name": "@".join(dim.FullName.split("@")[:2]), "value": round(dim.Value, 6)})
            dd = f.GetNextDisplayDimension(dd)
        return out

    def _depth_dim(self, feat) -> str:
        d = self._feat_dims(feat)
        if not d:
            raise SwError("Özellik ölçüsü bulunamadı")
        return d[0]["name"]

    def _sketch(self, doc, plane: str = "Top"):
        self.t_create_sketch(plane=plane)
        return doc.SketchManager

    def _circle(self, sm, x, y, r):
        seg = sm.CreateCircleByRadius(x * MM, y * MM, 0, r * MM)
        if seg is None:
            raise SwError("Daire çizilemedi")
        return seg

    def _hexagon(self, sm, across_flats):
        segs = sm.CreatePolygon(0, 0, 0, across_flats / 2 * MM, 0, 0, 6, True) or ()
        circ = [s for s in (qi(x, "ISketchSegment") for x in segs) if s.GetType() == 1]
        if not circ:
            raise SwError("Altıgen çizilemedi")
        return circ[0]

    def _extrude(self, doc, depth, reverse=False):
        doc.SketchManager.InsertSketch(True)
        self._close_sketch_and_select(doc)
        feat = doc.FeatureManager.FeatureExtrusion3(True, bool(reverse), False, SW_END_BLIND, 0, depth * MM, 0,
                                                    False, False, False, False, 0, 0, False, False, False, False,
                                                    True, True, True, 0, 0, False)
        if feat is None:
            raise SwError("Ekstrüzyon başarısız")
        return feat

    def t_create_standard_part(self, part_type: str, size: str = "", length_mm: float = 0,
                               params: dict | None = None) -> dict:
        """Standart parçayı YENİ parçada, global değişkenlere bağlı (parametrik) olarak oluşturur."""
        from .. import standard_parts
        try:
            spec = standard_parts.resolve(part_type, size, length_mm, params)
        except ValueError as e:
            raise SwError(str(e)) from None
        t, v = spec["type"], spec["values"]
        sw = self._app()
        prev = sw.GetUserPreferenceToggle(self.SW_INPUT_DIM_ON_CREATE)
        sw.SetUserPreferenceToggle(self.SW_INPUT_DIM_ON_CREATE, False)
        try:
            self.t_new_part()
            doc = self._doc()
            links: list[tuple[str, str]] = []
            getattr(self, f"_build_{t}")(doc, v, links)
            em_vars = [(k, v[k]) for k in v]
            for k, val in em_vars:
                self._set_eq(doc, k, val)
            for dim, expr in links:
                self._set_eq(doc, dim, expr)
            doc.EditRebuild3()
            doc.ShowNamedView2("*Isometric", 7)
            doc.ViewZoomtofit2()
        finally:
            sw.SetUserPreferenceToggle(self.SW_INPUT_DIM_ON_CREATE, bool(prev))
        title = f"{spec['name']} {spec['size']}".strip()
        try:
            doc.SummaryInfo(2, title)  # swSumInfoSubject  # noqa
        except Exception:
            pass
        return {"ok": True, "part": title, "global_variables": v, "linked_dimensions": dict(links),
                "hint": "Ölçüyü değiştirmek için set_global_variables({...}) kullan; SolidWorks'te Araçlar > Denklemler."}

    def _build_washer(self, doc, v, links):
        sm = self._sketch(doc)
        a = self._circle(sm, 0, 0, v["DisCap_d2"] / 2)
        b = self._circle(sm, 0, 0, v["IcCap_d1"] / 2)
        links += [(self._dim_seg(doc, a), '"DisCap_d2"'), (self._dim_seg(doc, b), '"IcCap_d1"')]
        links.append((self._depth_dim(self._extrude(doc, v["Kalinlik_h"])), '"Kalinlik_h"'))

    def _build_nut(self, doc, v, links):
        sm = self._sketch(doc)
        hx = self._hexagon(sm, v["AnahtarAgzi_s"])
        c = self._circle(sm, 0, 0, v["Cap_d"] / 2)
        links += [(self._dim_seg(doc, hx), '"AnahtarAgzi_s"'), (self._dim_seg(doc, c), '"Cap_d"')]
        links.append((self._depth_dim(self._extrude(doc, v["Yukseklik_m"])), '"Yukseklik_m"'))

    def _build_bolt(self, doc, v, links):
        sm = self._sketch(doc)
        hx = self._hexagon(sm, v["AnahtarAgzi_s"])
        links.append((self._dim_seg(doc, hx), '"AnahtarAgzi_s"'))
        links.append((self._depth_dim(self._extrude(doc, v["BasYukseklik_k"])), '"BasYukseklik_k"'))
        sm = self._sketch(doc)
        c = self._circle(sm, 0, 0, v["Cap_d"] / 2)
        links.append((self._dim_seg(doc, c), '"Cap_d"'))
        links.append((self._depth_dim(self._extrude(doc, v["Boy_L"], reverse=True)), '"Boy_L"'))

    def _build_bearing(self, doc, v, links):
        d, D = v["IcCap_d"], v["DisCap_D"]
        ring = 0.35 * (D - d)
        exprs = {D: '"DisCap_D"', D - ring: '"DisCap_D" - ("DisCap_D" - "IcCap_d") * 0.35',
                 d + ring: '"IcCap_d" + ("DisCap_D" - "IcCap_d") * 0.35', d: '"IcCap_d"'}
        for outer, inner in ((D, D - ring), (d + ring, d)):  # dış bilezik, iç bilezik (iki gövde)
            sm = self._sketch(doc)
            segs = [self._circle(sm, 0, 0, outer / 2), self._circle(sm, 0, 0, inner / 2)]
            links += [(self._dim_seg(doc, s), exprs[r]) for s, r in zip(segs, (outer, inner))]
            links.append((self._depth_dim(self._extrude(doc, v["Genislik_B"])), '"Genislik_B"'))

    def _build_flange(self, doc, v, links):
        sm = self._sketch(doc)
        a = self._circle(sm, 0, 0, v["DisCap_D"] / 2)
        b = self._circle(sm, 0, 0, v["IcCap_B1"] / 2)
        links += [(self._dim_seg(doc, a), '"DisCap_D"'), (self._dim_seg(doc, b), '"IcCap_B1"')]
        links.append((self._depth_dim(self._extrude(doc, v["Kalinlik_b"])), '"Kalinlik_b"'))
        # tek bağlantı deliği: sabit merkezden yatay yapı çizgisi (K/2) + uca çakışık daire
        sm = self._sketch(doc)
        k2 = v["DelikCember_K"] / 2
        ln = qi(sm.CreateLine(0, 0, 0, k2 * MM, 0, 0), "ISketchSegment")
        ln.ConstructionGeometry = True
        hole = qi(self._circle(sm, k2, 0, v["DelikCap_d2"] / 2), "ISketchSegment")
        line = qi(ln, "ISketchLine")
        doc.ClearSelection2(True)
        qi(line.GetStartPoint2(), "ISketchPoint").Select4(False, nothing())
        doc.SketchAddConstraints("sgFIXED")
        doc.ClearSelection2(True)
        ln.Select4(False, nothing())
        doc.SketchAddConstraints("sgHORIZONTAL2D")
        doc.ClearSelection2(True)
        qi(line.GetEndPoint2(), "ISketchPoint").Select4(False, nothing())
        qi(qi(hole, "ISketchArc").GetCenterPoint2(), "ISketchPoint").Select4(True, nothing())
        doc.SketchAddConstraints("sgCOINCIDENT")
        doc.ClearSelection2(True)
        links += [(self._dim_seg(doc, ln), '"DelikCember_K" / 2'), (self._dim_seg(doc, hole), '"DelikCap_d2"')]
        cut = self.t_extrude_cut(through_all=True)
        cut_feat = self._last_feature(doc)
        # dairesel çoğaltma: eksen = iç çap silindirik yüzü
        g = self._scan(doc)
        r_in = v["IcCap_B1"] / 2 * MM
        bore = [f for f in g["faces"].values() if f["type"] == "cylinder"
                and abs(math.hypot(f["_pt"][0], f["_pt"][2]) - r_in) < 2e-4]
        if not bore:
            raise SwError("Flanş iç çap yüzü bulunamadı (çoğaltma ekseni)")
        doc.ClearSelection2(True)
        sd = qi(qi(doc.SelectionManager, "ISelectionMgr").CreateSelectData(), "ISelectData")
        sd.Mark = 1
        qi(bore[0]["_obj"], "IEntity").Select4(True, sd)
        qi(cut_feat, "IFeature").Select2(True, 4)
        n = int(v["DelikSayisi_n"])
        pat = doc.FeatureManager.FeatureCircularPattern5(n, 2 * math.pi, False, "NULL", False, True, False, False,
                                                         False, False, 1, 0, "NULL", False)
        doc.ClearSelection2(True)
        if pat is None:
            raise SwError(f"Dairesel çoğaltma başarısız (kesim: {cut.get('feature')})")
        cnt = [d for d in self._feat_dims(pat) if abs(d["value"] - n) < 1e-6]
        if cnt:
            links.append((cnt[0]["name"], '"DelikSayisi_n"'))

    def t_set_global_variables(self, variables: dict) -> dict:
        """Global değişken ekler/günceller (sayı ya da ifade) ve modeli yeniden oluşturur."""
        doc = self._doc()
        if not isinstance(variables, dict) or not variables:
            raise SwError('variables: {"Ad": değer} biçiminde olmalı')
        for k, val in variables.items():
            self._set_eq(doc, str(k), val)
        doc.EditRebuild3()
        return {"ok": True, "updated": list(variables), "equations": self.t_list_equations()["equations"]}

    def t_link_dimension(self, dimension: str, expression: str) -> dict:
        """Bir ölçüyü ('D1@Sketch1') global değişkene/ifadeye bağlar: "D1@Sketch1" = "Cap_d" * 2."""
        doc = self._doc()
        self._set_eq(doc, dimension, expression)
        doc.EditRebuild3()
        return {"ok": True, "equation": f'"{dimension}" = {expression}'}

    def t_list_equations(self) -> dict:
        doc = self._doc()
        em = self._eqm(doc)
        out = []
        for i in range(em.GetCount()):
            e = {"index": i, "equation": em.Equation(i)}
            with contextlib.suppress(Exception):
                e["value"] = round(em.Value(i), 6)
            with contextlib.suppress(Exception):
                e["global_variable"] = bool(em.GlobalVariable(i))
            out.append(e)
        return {"ok": True, "equations": out}

    def t_list_dimensions(self) -> dict:
        """Özellik ve çizimlerdeki ölçüleri adlarıyla ('D1@Sketch1') listeler; link_dimension için."""
        doc = self._doc()
        out = []
        f = qi(doc.FirstFeature(), "IFeature")
        while f is not None and len(out) < 300:
            for d in self._feat_dims(f):
                d["feature"] = f.Name
                out.append(d)
            sub = qi(f.GetFirstSubFeature(), "IFeature")
            while sub is not None:
                for d in self._feat_dims(sub):
                    d["feature"] = sub.Name
                    out.append(d)
                sub = qi(sub.GetNextSubFeature(), "IFeature")
            f = qi(f.GetNextFeature(), "IFeature")
        seen, uniq = set(), []
        for d in out:
            if d["name"] not in seen:
                seen.add(d["name"]); uniq.append(d)
        return {"ok": True, "dimensions": uniq}

    # ---- 7
    def t_capture_viewport_screenshot(self, view: str = "isometric") -> dict:
        doc = self._doc(None)
        views = {"isometric": ("*Isometric", 7), "front": ("*Front", 1), "top": ("*Top", 5), "right": ("*Right", 4),
                 "current": None}
        v = views.get(view.lower(), views["isometric"])
        if v:
            doc.ShowNamedView2(v[0], v[1])
        doc.ViewZoomtofit2()
        w, h = config.get("solidworks.screenshot_size", [1024, 768])
        out = paths.OUTPUT_DIR() / "screens"
        out.mkdir(exist_ok=True)
        bmp = out / f"view_{int(time.time() * 1000)}.bmp"
        if not doc.SaveBMP(str(bmp), int(w), int(h)) or not bmp.exists():
            raise SwError("Ekran görüntüsü alınamadı")
        from PIL import Image
        png = bmp.with_suffix(".png")
        with Image.open(bmp) as im:
            im.convert("RGB").save(png, optimize=True)
        bmp.unlink(missing_ok=True)
        b64 = base64.b64encode(png.read_bytes()).decode()
        return {"ok": True, "path": str(png), "png_base64": b64}

    # ---- 8
    def t_execute_dynamic_api_code(self, code: str, language: str = "python") -> dict:
        language = (language or "python").lower()
        if language in ("vba", "vb", "swb"):
            return self._run_vba(code)
        from ..code_sanitizer import sanitize
        san = sanitize(code)
        if not san["ok"]:
            if _looks_vba(code):
                return self._run_vba(code)  # Python'a çevrilemeyen VBA: VBA olarak çalıştır
            return {"ok": False, "error": "SyntaxError " + san.get("error", ""), "stage": "sanitize"}
        fixes = san["fixes"]
        code = san["code"]
        from ..code_guard import check
        bad = check(code, [str(paths.OUTPUT_DIR())])
        if bad:
            return {"ok": False, "stage": "guard", "error": "Güvenlik kontrolü kodu engelledi: " + "; ".join(bad[:5])}
        log.info("dinamik kod çalıştırılıyor:\n%s", code)
        sw = self._app()
        doc = self._active()
        buf = io.StringIO()
        ns: dict[str, Any] = {"sw": sw, "swApp": sw, "doc": doc, "swModel": doc, "MM": MM, "qi": qi, "m": m,
                              "VARIANT": VARIANT, "pythoncom": pythoncom, "nothing": nothing, "math": math,
                              "result": None, "print": lambda *a: print(*a, file=buf)}
        try:
            exec(compile(code, "<dynamic>", "exec"), ns)  # noqa: S102 - kullanıcı onaylı, lokal
        except Exception:
            return {"ok": False, "error": traceback.format_exc(limit=3), "stdout": buf.getvalue()}
        self.recorder.add("' (dinamik python kodu calistirildi - VBA karsiligi yok)\n' " +
                          code.replace("\n", "\n' "), "// (dinamik python kodu)\n// " + code.replace("\n", "\n// "))
        res = ns.get("result")
        try:
            json.dumps(res)
        except TypeError:
            res = str(res)
        return {"ok": True, "stdout": buf.getvalue()[-4000:], "result": res,
                **({"sanitized": fixes[:10]} if fixes else {})}

    def _run_vba(self, code: str) -> dict:
        sw = self._app()
        if "sub main" not in code.lower():
            code = "Sub main()\n" + code + "\nEnd Sub\n"
        mdir = paths.OUTPUT_DIR() / "macros"
        mdir.mkdir(exist_ok=True)
        f = mdir / f"dyn_{int(time.time() * 1000)}.swb"
        f.write_text(code, encoding="cp1254", errors="replace")
        last = None
        for module in (f.stem, "", "Module1"):
            res = sw.RunMacro2(str(f), module, "main", 1, 0)
            ok, err = (res if isinstance(res, tuple) else (res, 0))
            if ok:
                self.recorder.add(code.replace("Sub main()", "' --- dinamik VBA ---").replace("End Sub", "' ---"),
                                  "// dinamik VBA calistirildi: " + f.name)
                return {"ok": True, "macro": str(f)}
            last = err
        return {"ok": False, "error": f"RunMacro2 hata kodu {last} (swRunMacroError_e)", "macro": str(f)}

    # ---- 9
    def t_export_bodies_step_dxf(self, output_dir: str | None = None, formats: list | None = None) -> dict:
        doc = self._doc()
        formats = [f.lower() for f in (formats or ["step", "dxf"])]
        out = os.path.abspath(output_dir) if output_dir else str(paths.OUTPUT_DIR() / "export")
        os.makedirs(out, exist_ok=True)
        title = os.path.splitext(m(doc, "GetTitle"))[0].replace(" ", "_") or "part"
        stamp = time.strftime("%Y%m%d_%H%M%S")
        files, errors = [], []
        if "step" in formats:
            p = os.path.join(out, f"{title}_{stamp}.step")
            err = doc.SaveAs3(p, 0, SW_SAVEAS_COPY)
            (files if err == 0 and os.path.exists(p) else errors).append(p if err == 0 else f"STEP hata kodu {err}")
        if "dxf" in formats:
            model_path = m(doc, "GetPathName")
            if not model_path:
                errors.append("DXF için parçanın önce kaydedilmesi gerekir (Dosya > Kaydet)")
            else:
                g = self._scan(doc)
                planar = [f for f in g["faces"].values() if f["type"] == "plane"]
                if not planar:
                    errors.append("DXF: düzlemsel yüz yok")
                else:
                    big = max(planar, key=lambda f: f["area_mm2"])
                    doc.ClearSelection2(True)
                    x, y, z = big["_pt"]
                    doc.Extension.SelectByID2("", "FACE", x, y, z, False, 0, nothing(), 0)
                    p = os.path.join(out, f"{title}_{stamp}_{big['id']}.dxf")
                    part = qi(doc, "IPartDoc")
                    ok = part.ExportToDWG2(p, model_path, 2, True, pythoncom.Empty, False, False, 0, pythoncom.Empty)
                    (files if ok else errors).append(p if ok else "DXF dışa aktarma başarısız")
        return {"ok": bool(files), "files": files, "errors": errors, "output_dir": out}

    # ------------------------------------------------------------------- dışa açık sarmalayıcı
    def run_tool(self, name: str, args: dict | None = None) -> dict:
        fn = getattr(self, f"t_{name}", None)
        if fn is None:
            return {"ok": False, "error": f"Bilinmeyen araç: {name}"}
        args = dict(args or {})
        t = time.time()
        try:
            # yerel model çağıran araçlar dakikalar sürebilir (büyük model + düzeltme turları)
            slow = name in ("text_to_cad", "photo_to_cad", "cadquery_revise", "cadquery_set_params", "cadquery_build",
                            "convert_file", "export_files") or name.endswith("_file")  # büyük montajın STEP'i dakikalar sürebilir
            long = name in ("run_batch", "run_skill", "export_cutlist_step", "rebuild_from_step", "rebuild_assembly",
                            "rebuild_open_part")  # montaj STEP'i yüzlerce parça olabilir
            log.info("araç çağrısı %s %s", name, json.dumps(args, ensure_ascii=False, default=str)[:2000])
            with contextlib.suppress(Exception):
                self.call(self._keep_run_doc, True)
            res = self.call(fn, timeout=6 * 3600 if long else 1800 if slow else 120, **args)
        except TypeError as e:
            res = {"ok": False, "error": f"Argüman hatası: {e}"}
        except SwError as e:
            res = {"ok": False, "error": str(e)}
        except Exception as e:  # noqa: BLE001
            msg = getattr(e, "excepinfo", None) or str(e)
            res = {"ok": False, "error": f"COM hatası: {msg}"}
        res.setdefault("ok", True)
        with contextlib.suppress(Exception):
            self.call(self._keep_run_doc, False)
        short = {k: v for k, v in res.items() if k != "png_base64"}
        if not res.get("ok"):
            log.warning("araç hatası %s: %s", name, str(res.get("error"))[:2000])
        self.on_log(f"🔧 {name}({json.dumps(args, ensure_ascii=False)[:200]}) → "
                    f"{json.dumps(short, ensure_ascii=False)[:300]} [{time.time() - t:.1f}s]")
        return res


def _looks_vba(code: str) -> bool:
    """Python derlenemiyorsa ve VBA kalıpları varsa True (ör. 'swModel.ClearSelection2 True', 'Set x = ', 'Dim ')."""
    try:
        compile(code, "<dyn>", "exec")
        return False
    except SyntaxError:
        return bool(re.search(r"^\s*(Set\s+\w+\s*=|Dim\s|Sub\s|End\s+Sub|\w+(\.\w+)+\s+(True|False|\"|\d|-))",
                              code, re.M | re.I))


BRIDGE = SwBridge()

# --------------------------------------------------------------------------- araç şemaları (LLM + MCP)
_num = {"type": "number"}
TOOL_SPECS: list[dict] = [
    {"name": "create_box", "description": "TERCİH EDİLEN: YENİ parçada tek adımda orijine ortalı dikdörtgen blok. width=X, depth=Z, height=Y(yukarı). Mevcut parçaya eklemek için in_current_part=true.",
     "parameters": {"type": "object", "properties": {"width_mm": _num, "depth_mm": _num, "height_mm": _num,
                                                     "in_current_part": {"type": "boolean"}},
                    "required": ["width_mm", "depth_mm", "height_mm"]}},
    {"name": "create_cylinder", "description": "TERCİH EDİLEN: YENİ parçada tek adımda dik silindir/disk (Top düzlemi, Y yukarı). Mevcut parçaya eklemek için in_current_part=true.",
     "parameters": {"type": "object", "properties": {"diameter_mm": _num, "height_mm": _num,
                                                     "in_current_part": {"type": "boolean"}},
                    "required": ["diameter_mm", "height_mm"]}},
    {"name": "add_hole", "description": "TERCİH EDİLEN: mevcut gövdenin bir dış yüzüne delik. offset_from_center_* yüz merkezinden kaydırmadır; ortadaki delik için VERME (0). depth_mm=0 ise tamamen geçer.",
     "parameters": {"type": "object", "properties": {
         "diameter_mm": _num, "offset_from_center_x_mm": _num, "offset_from_center_y_mm": _num, "depth_mm": _num,
         "face": {"type": "string", "enum": ["top", "bottom", "front", "back", "right", "left"]}},
         "required": ["diameter_mm"]}},
    {"name": "create_standard_part", "description": "TERCİH EDİLEN (standart parça): YENİ parçada parametrik cıvata/somun/pul/rulman/flanş. Ölçüler SolidWorks global değişkenlerine bağlanır. size örn. 'M8x40' (cıvata), 'M10' (somun/pul), '6204' (rulman), 'DN50' (PN16 flanş). params ile değer ezilebilir.",
     "parameters": {"type": "object", "properties": {
         "part_type": {"type": "string", "enum": ["bolt", "nut", "washer", "bearing", "flange"]},
         "size": {"type": "string"}, "length_mm": _num,
         "params": {"type": "object", "description": "Ör. {\"Boy_L\": 55}. Adlar: bolt Cap_d/AnahtarAgzi_s/BasYukseklik_k/Boy_L; nut Cap_d/AnahtarAgzi_s/Yukseklik_m; washer IcCap_d1/DisCap_d2/Kalinlik_h; bearing IcCap_d/DisCap_D/Genislik_B; flange DisCap_D/IcCap_B1/Kalinlik_b/DelikCap_d2/DelikCember_K/DelikSayisi_n"}},
         "required": ["part_type"]}},
    {"name": "set_global_variables", "description": "Aktif parçada global değişken ekler/günceller ve yeniden oluşturur (parametrik değişiklik). Ör. {\"Boy_L\": 60} ya da {\"Et\": \"\\\"Cap_d\\\" * 0.2\"}.",
     "parameters": {"type": "object", "properties": {"variables": {"type": "object"}}, "required": ["variables"]}},
    {"name": "link_dimension", "description": "Bir ölçüyü ('D1@Sketch1', list_dimensions'tan) denkleme bağlar. expression örn. '\"Cap_d\" * 2'.",
     "parameters": {"type": "object", "properties": {"dimension": {"type": "string"}, "expression": {"type": "string"}},
                    "required": ["dimension", "expression"]}},
    {"name": "list_equations", "description": "Aktif parçadaki global değişkenleri ve denklemleri değerleriyle listeler.",
     "parameters": {"type": "object", "properties": {}}},
    {"name": "list_dimensions", "description": "Aktif parçadaki tüm ölçülerin adlarını ('D1@Sketch1') ve değerlerini listeler.",
     "parameters": {"type": "object", "properties": {}}},
    {"name": "new_part", "description": "Varsayılan şablonla yeni bir SolidWorks parça belgesi oluşturur.",
     "parameters": {"type": "object", "properties": {}}},
    {"name": "get_model_state", "description": "Canlı model durumu: unsur ağacı, hatalı/uyarılı unsurlar, katı gövde sayısı, dış ölçü (bbox_mm X,Y,Z), yüz ve kenar sayısı. Sonucu doğrulamak için kullan.",
     "parameters": {"type": "object", "properties": {}}},
    {"name": "get_active_doc_info", "description": "Aktif belgenin adı, tipi, özellik ağacı, gövde sayısı ve sınır kutusu (mm).",
     "parameters": {"type": "object", "properties": {}}},
    {"name": "create_sketch", "description": "Front/Top/Right düzleminde ya da bir yüzde (face_id, ör. 'F3') çizim başlatır.",
     "parameters": {"type": "object", "properties": {
         "plane": {"type": "string", "enum": ["Front", "Top", "Right"]},
         "face_id": {"type": "string", "description": "list_faces_and_edges çıktısındaki yüz kimliği"}}}},
    {"name": "draw_rectangle", "description": "Aktif çizimde köşe dikdörtgeni (mm, çizim koordinatları).",
     "parameters": {"type": "object", "properties": {"x1": _num, "y1": _num, "x2": _num, "y2": _num},
                    "required": ["x1", "y1", "x2", "y2"]}},
    {"name": "draw_circle", "description": "Aktif çizimde merkez+yarıçap ile daire (mm).",
     "parameters": {"type": "object", "properties": {"x": _num, "y": _num, "radius": _num},
                    "required": ["x", "y", "radius"]}},
    {"name": "draw_line", "description": "Aktif çizimde çizgi (mm).",
     "parameters": {"type": "object", "properties": {"x1": _num, "y1": _num, "x2": _num, "y2": _num},
                    "required": ["x1", "y1", "x2", "y2"]}},
    {"name": "draw_polygon", "description": "Düzgün çokgen (cx, cy, radius, sides) ya da points=[[x,y],...] kapalı profil (mm).",
     "parameters": {"type": "object", "properties": {
         "cx": _num, "cy": _num, "radius": _num, "sides": {"type": "integer"}, "inscribed": {"type": "boolean"},
         "points": {"type": "array", "items": {"type": "array", "items": _num}}}}},
    {"name": "extrude_boss", "description": "Son çizimi katı olarak ekstrüde eder (mm).",
     "parameters": {"type": "object", "properties": {"depth_mm": _num, "mid_plane": {"type": "boolean"},
                                                     "reverse": {"type": "boolean"}}, "required": ["depth_mm"]}},
    {"name": "extrude_cut", "description": "Son çizimle malzeme keser (mm ya da through_all).",
     "parameters": {"type": "object", "properties": {"depth_mm": _num, "through_all": {"type": "boolean"},
                                                     "reverse": {"type": "boolean"}}}},
    {"name": "add_fillet", "description": "Kenarlara sabit yarıçaplı fillet. edge_selection: 'all','top','bottom','vertical','horizontal','all_linear','all_circular' veya 'E1,E4'.",
     "parameters": {"type": "object", "properties": {"radius_mm": _num, "edge_selection": {"type": "string"}},
                    "required": ["radius_mm"]}},
    {"name": "add_chamfer", "description": "Kenarlara mesafe-açı pah. edge_selection add_fillet ile aynı.",
     "parameters": {"type": "object", "properties": {"distance_mm": _num, "edge_selection": {"type": "string"},
                                                     "angle_deg": _num}, "required": ["distance_mm"]}},
    {"name": "list_faces_and_edges", "description": "Gövdedeki yüz (F#) ve kenarları (E#) tip, normal, orta nokta (mm) ile listeler.",
     "parameters": {"type": "object", "properties": {}}},
    {"name": "capture_viewport_screenshot", "description": "Görünümü sığdırıp PNG ekran görüntüsü alır (görsel doğrulama).",
     "parameters": {"type": "object", "properties": {"view": {"type": "string",
                                                              "enum": ["isometric", "front", "top", "right", "current"]}}}},
    {"name": "execute_dynamic_api_code", "description": "Gelişmiş işlemler için SolidWorks API kodu çalıştırır. language='python' (değişkenler: sw, doc, MM=0.001, qi, nothing, VARIANT; sonucu `result`a ata) veya 'vba' (Sub main).",
     "parameters": {"type": "object", "properties": {"code": {"type": "string"},
                                                     "language": {"type": "string", "enum": ["python", "vba"]}},
                    "required": ["code"]}},
    {"name": "export_bodies_step_dxf", "description": "Parçayı STEP ve en büyük düzlemsel yüzü DXF olarak dışa aktarır.",
     "parameters": {"type": "object", "properties": {"output_dir": {"type": "string"},
                                                     "formats": {"type": "array", "items": {"type": "string"}}}}},
]

from .. import sw_extra  # noqa: E402  (montaj, STEP, BOM, teknik resim araçları)
sw_extra.install(SwBridge, TOOL_SPECS)


def openai_tools() -> list[dict]:
    return [{"type": "function", "function": s} for s in TOOL_SPECS]
from .. import sw_batch  # noqa: E402
sw_batch.install(SwBridge, TOOL_SPECS)
from .. import sw_xbatch  # noqa: E402  (pencereli toplu araçların dosya başına işleri)
sw_xbatch.install(SwBridge, TOOL_SPECS)
from .. import sw_views  # noqa: E402
sw_views.install(SwBridge, TOOL_SPECS)
from .. import sw_macro  # noqa: E402
sw_macro.install(SwBridge, TOOL_SPECS)
from .. import sw_edit  # noqa: E402
sw_edit.install(SwBridge, TOOL_SPECS)
from .. import sw_csg  # noqa: E402
sw_csg.install(SwBridge, TOOL_SPECS)
from .. import sw_step  # noqa: E402  (STEP'ten türüne göre parametrik model)
sw_step.install(SwBridge, TOOL_SPECS)
from .. import sw_web  # noqa: E402
sw_web.install(SwBridge, TOOL_SPECS)

from .. import sw_inspect  # noqa: E402  (salt-okunur inceleme araçları)
sw_inspect.install(SwBridge, TOOL_SPECS)
from .. import sw_skilltools  # noqa: E402  (beceri kütüphanesi, toplu işleyici)
sw_skilltools.install(SwBridge, TOOL_SPECS)

from . import engines  # noqa: E402  (eskiz/seçim motoru, CAD-IR yürütücü)
engines.install(SwBridge, TOOL_SPECS)

from .. import tool_cards  # noqa: E402  (araç kartları + otomasyon araçları)
tool_cards.install(SwBridge, TOOL_SPECS)
