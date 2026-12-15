"""project_tree.json: tek gerçek kaynak (ürün ağacı + ana iskelet + kaldığı yer).

Şema (özet):
{
  "schema": 1,
  "project_meta": {"name", "prompt", "target_dims_mm": [x, y, z], "unit": "mm",
                   "status": "planning|building|assembling|completed|paused|failed", "created", "updated"},
  "master_skeleton": {"shaft_diameter": 20, "axis_z": 60, ...},     # tüm parçaların uyduğu ortak ölçüler
  "nodes": [
    {"id": "ROOT", "parent_id": null, "name": "...", "type": "assembly", "instances": [[0,0,0,0,0,0]]},
    {"id": "SUB01", "parent_id": "ROOT", "type": "sub_assembly", "instances": [[x,y,z,rx,ry,rz]], ...},
    {"id": "SUB01_PRT001", "parent_id": "SUB01", "type": "part" | "standard_part",
     "is_unique": true,                 # yalnız bir kez modellenir
     "ref_id": null,                    # is_unique false ise: STEP'i kullanılan benzersiz parçanın kimliği
     "instances": [[x,y,z,rx,ry,rz], ...],   # üst montaja göre konum (mm) ve dönüş (derece, X->Y->Z)
     "spec": {"description", "bbox_mm": [x,y,z], "material", "skeleton_refs": [...], "mate_points": {...},
              "contacts": [komşu id], "template": {"kind": "bolt", ...}},
     "status": "pending|in_progress|validating|done|failed",
     "artifacts": {"script_path", "step_path", "actual_bbox_mm", "volume_mm3"},
     "retry_count": 0, "last_error": ""}
  ]
}
"""
from __future__ import annotations

import copy
import datetime as dt
import json
import os
import re
import tempfile
import threading
from pathlib import Path

SCHEMA = 1
NODE_TYPES = ("assembly", "sub_assembly", "part", "standard_part")
STATUSES = ("pending", "in_progress", "validating", "done", "failed")
MAX_RETRY = 3
IDENT = [0.0, 0.0, 0.0, 0.0, 0.0, 0.0]
_LOCK = threading.RLock()


def now() -> str:
    return dt.datetime.now().isoformat(timespec="seconds")


def slug(name: str) -> str:
    s = re.sub(r"[^\w\-]+", "_", str(name or "proje"), flags=re.U).strip("_")
    return s[:60] or "proje"


def is_leaf(n: dict) -> bool:
    return n.get("type") in ("part", "standard_part")


def is_asm(n: dict) -> bool:
    return n.get("type") in ("assembly", "sub_assembly")


# ---------------------------------------------------------------- okuma / yazma
def load(path: str | Path) -> dict:
    with _LOCK, open(path, encoding="utf-8") as f:
        return json.load(f)


def save(tree: dict, path: str | Path) -> None:
    """Atomik yazım: geçici dosya + os.replace. Elektrik giderse ya eski ya yeni dosya kalır, yarım dosya kalmaz."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    tree.setdefault("project_meta", {})["updated"] = now()
    data = json.dumps(tree, ensure_ascii=False, indent=2)
    with _LOCK:
        fd, tmp = tempfile.mkstemp(prefix=".tree_", suffix=".json", dir=str(path.parent))
        try:
            with os.fdopen(fd, "w", encoding="utf-8") as f:
                f.write(data)
                f.flush()
                os.fsync(f.fileno())
            os.replace(tmp, path)
        except BaseException:
            if os.path.exists(tmp):
                os.unlink(tmp)
            raise


# ---------------------------------------------------------------- doğrulama / normalleştirme
def _vec6(v) -> list[float]:
    try:
        vals = [float(x) for x in (v or [])][:6]
    except (TypeError, ValueError):
        vals = []
    return vals + [0.0] * (6 - len(vals))


def _vec3(v) -> list[float] | None:
    try:
        vals = [abs(float(x)) for x in v][:3]
        return vals if len(vals) == 3 and all(x > 0 for x in vals) else None
    except (TypeError, ValueError):
        return None


def normalize(tree: dict) -> tuple[dict, list[str]]:
    """Model çıktısını onarır: eksik alanlar, yinelenen id, kayıp üst montaj, kökü olmayan ağaç.
    Dönüş: (ağaç, uyarılar). Var olan durum ve çıktılara dokunmaz (devam etmede güvenli)."""
    t = copy.deepcopy(tree or {})
    notes: list[str] = []
    meta = t.setdefault("project_meta", {})
    meta.setdefault("name", "Proje")
    meta.setdefault("unit", "mm")
    meta.setdefault("status", "planning")
    meta.setdefault("created", now())
    t["schema"] = SCHEMA
    if not isinstance(t.get("master_skeleton"), dict):
        t["master_skeleton"] = {}
    nodes = [n for n in (t.get("nodes") or []) if isinstance(n, dict)]
    seen: set[str] = set()
    for i, n in enumerate(nodes):
        nid = re.sub(r"[^\w\-]+", "_", str(n.get("id") or f"N{i + 1:03d}"))
        while nid in seen:
            nid += "_b"
            notes.append(f"yinelenen kimlik yeniden adlandırıldı: {nid}")
        seen.add(nid)
        n["id"] = nid
        if n.get("type") not in NODE_TYPES:
            n["type"] = "part"
        n.setdefault("name", nid)
        inst = n.get("instances")
        if not isinstance(inst, list) or not inst:
            inst = [IDENT]
        elif not isinstance(inst[0], (list, tuple)):  # tek konum düz liste verilmiş
            inst = [inst]
        n["instances"] = [_vec6(v) for v in inst]
        if is_leaf(n):
            n.setdefault("is_unique", True)
            n.setdefault("ref_id", None)
            n.setdefault("spec", {})
            n.setdefault("status", "pending")
            if n["status"] not in STATUSES:
                n["status"] = "pending"
            n.setdefault("artifacts", {})
            n.setdefault("retry_count", 0)
            n.setdefault("last_error", "")
            bb = _vec3(n["spec"].get("bbox_mm"))
            if bb:
                n["spec"]["bbox_mm"] = bb
            elif n["spec"].get("bbox_mm") is not None:
                notes.append(f"{nid}: geçersiz bbox_mm kaldırıldı")
                n["spec"].pop("bbox_mm")
    ids = {n["id"] for n in nodes}
    roots = [n for n in nodes if is_asm(n) and not n.get("parent_id")]
    if not roots:
        root = {"id": "ROOT", "parent_id": None, "name": meta["name"], "type": "assembly", "instances": [IDENT]}
        nodes.insert(0, root)
        ids.add("ROOT")
        roots = [root]
        notes.append("kök montaj eklendi")
    root = roots[0]
    root["type"] = "assembly"
    for r in roots[1:]:
        r["parent_id"] = root["id"]
        r["type"] = "sub_assembly"
    for n in nodes:
        if n is root:
            n["parent_id"] = None
            continue
        if n.get("parent_id") not in ids or n.get("parent_id") == n["id"]:
            n["parent_id"] = root["id"]
            notes.append(f"{n['id']}: üst montaj bulunamadı, köke bağlandı")
        par = next(p for p in nodes if p["id"] == n["parent_id"])
        if is_leaf(par):  # parçanın altına parça konmuş: üstünü köke al
            n["parent_id"] = root["id"]
            notes.append(f"{n['id']}: parça altına bağlanamaz, köke bağlandı")
        if is_asm(n) and n is not root and n["type"] == "assembly":
            n["type"] = "sub_assembly"
    for n in nodes:  # yinelenen parça başka benzersiz parçayı gösteriyorsa onu modelleme
        if is_leaf(n) and not n.get("is_unique"):
            ref = next((x for x in nodes if x["id"] == n.get("ref_id") and is_leaf(x) and x.get("is_unique")), None)
            if ref is None:
                n["is_unique"] = True
                n["ref_id"] = None
                notes.append(f"{n['id']}: başvurduğu parça yok, ayrıca modellenecek")
    t["nodes"] = nodes
    return t, notes


# ---------------------------------------------------------------- sorgular
def node(tree: dict, nid: str) -> dict | None:
    return next((n for n in tree["nodes"] if n["id"] == nid), None)


def children(tree: dict, nid: str) -> list[dict]:
    return [n for n in tree["nodes"] if n.get("parent_id") == nid]


def root(tree: dict) -> dict:
    return next(n for n in tree["nodes"] if not n.get("parent_id"))


def work_queue(tree: dict) -> list[dict]:
    """Modellenecek benzersiz yaprak parçalar: bekleyenler ve 3 denemeden azı başarısız olanlar.
    Yarıda kalmış ('in_progress' / 'validating') parça da yeniden işlenir."""
    out = []
    for n in tree["nodes"]:
        if not is_leaf(n) or not n.get("is_unique"):
            continue
        st = n.get("status")
        if st in ("pending", "in_progress", "validating") or (st == "failed" and n.get("retry_count", 0) < MAX_RETRY):
            out.append(n)
    return out


def step_of(tree: dict, n: dict) -> str:
    src = n if n.get("is_unique") else node(tree, n.get("ref_id") or "") or n
    return (src.get("artifacts") or {}).get("step_path", "")


def counts(tree: dict) -> dict:
    leaves = [n for n in tree["nodes"] if is_leaf(n)]
    uniq = [n for n in leaves if n.get("is_unique")]
    c = {s: 0 for s in STATUSES}
    for n in uniq:
        c[n.get("status", "pending")] = c.get(n.get("status", "pending"), 0) + 1
    total_inst = 0
    for n in leaves:
        total_inst += len(n["instances"]) * _multiplier(tree, n)
    return {"unique_parts": len(uniq), "part_nodes": len(leaves), "part_instances": total_inst,
            "assemblies": sum(1 for n in tree["nodes"] if is_asm(n)), **c}


def _multiplier(tree: dict, n: dict) -> int:
    """Parçanın toplam adedi için üst montajların konum sayılarının çarpımı."""
    k, p = 1, node(tree, n.get("parent_id") or "")
    while p is not None and p.get("parent_id"):
        k *= max(1, len(p.get("instances") or [IDENT]))
        p = node(tree, p["parent_id"])
    return k


def neighbours(tree: dict, n: dict) -> list[dict]:
    """Bitmiş komşu parçaların özeti (işçiye verilir): bbox ve bağlantı noktaları."""
    out = []
    for cid in (n.get("spec") or {}).get("contacts") or []:
        c = node(tree, cid)
        if c is not None and is_leaf(c) and c.get("status") == "done":
            out.append({"id": c["id"], "name": c.get("name"), "actual_bbox_mm": c["artifacts"].get("actual_bbox_mm"),
                        "mate_points": (c.get("spec") or {}).get("mate_points", {})})
    return out


def skeleton_for(tree: dict, n: dict) -> dict:
    sk = tree.get("master_skeleton") or {}
    refs = (n.get("spec") or {}).get("skeleton_refs")
    if refs:
        return {k: sk[k] for k in refs if k in sk}
    return sk if len(json.dumps(sk)) < 1500 else {}


def outline(tree: dict) -> list[dict]:
    """Arayüz için düz liste (derinlikle)."""
    out: list[dict] = []

    def walk(nid: str, depth: int) -> None:
        for c in children(tree, nid):
            out.append({"id": c["id"], "name": c.get("name"), "type": c["type"], "depth": depth,
                        "status": c.get("status", ""), "qty": len(c.get("instances") or []),
                        "is_unique": c.get("is_unique", True), "ref_id": c.get("ref_id"),
                        "retry_count": c.get("retry_count", 0), "last_error": c.get("last_error", ""),
                        "bbox": (c.get("spec") or {}).get("bbox_mm"),
                        "actual": (c.get("artifacts") or {}).get("actual_bbox_mm"),
                        "template": ((c.get("spec") or {}).get("template") or {}).get("kind")})
            walk(c["id"], depth + 1)
    r = root(tree)
    out.append({"id": r["id"], "name": r.get("name"), "type": r["type"], "depth": 0, "status": "", "qty": 1})
    walk(r["id"], 1)
    return out


# Otomatik renk: parça türüne göre (montajda profiller, saclar, bağlantı elemanları ayrı ayrı okunur)
CATEGORY_COLORS = {
    "profil": (0.16, 0.36, 0.62),      # lacivert: kiriş, profil, boru, ayak
    "sac": (0.80, 0.80, 0.82),         # açık gri: plaka, levha, sac
    "baglanti": (0.85, 0.65, 0.13),    # sarı (galvaniz): cıvata, somun, pul, pim
    "rulman": (0.10, 0.10, 0.12),      # siyah: rulman, yatak
    "mil": (0.62, 0.64, 0.68),         # çelik: mil, şaft
    "govde": (0.84, 0.33, 0.12),       # turuncu: gövde, blok, braket, diğer işlenmiş parçalar
}
CATEGORY_TR = {"profil": "profil", "sac": "sac/levha", "baglanti": "bağlantı elemanı", "rulman": "rulman",
               "mil": "mil", "govde": "gövde/diğer"}
_WORDS = (
    ("baglanti", ("bolt", "screw", "nut", "washer", "pin", "rivet", "cıvata", "civata", "vida", "somun", "pul", "perçin", "pim", "nyloc")),
    ("rulman", ("bearing", "rulman", "yatak")),
    ("mil", ("shaft", "axle", "mil", "şaft")),
    ("profil", ("beam", "profile", "profil", "tube", "pipe", "boru", "kutu", "leg", "ayak", "rail", "ray", "kiriş", "channel", "angle", "köşebent", "lama")),
    ("sac", ("plate", "sheet", "panel", "levha", "sac", "plaka", "kapak", "cover")),
)
_KIND = {"bolt": "baglanti", "nut": "baglanti", "washer": "baglanti", "pin": "baglanti", "bearing": "rulman",
         "shaft": "mil", "tube": "profil", "rect_tube": "profil", "plate": "sac", "disc": "govde", "block": "govde"}


def category(n: dict) -> str:
    """Parçanın sınıfı: şablon türü, adı, sonra dış ölçü oranları (ince = sac, uzun = profil)."""
    spec = n.get("spec") or {}
    kind = str((spec.get("template") or {}).get("kind", "")).lower()
    if kind in ("bolt", "nut", "washer", "pin", "bearing", "shaft", "plate", "tube", "rect_tube"):
        return _KIND[kind]
    name = (str(n.get("name") or "") + " " + str(spec.get("description") or "")).lower()
    for cat, words in _WORDS:
        if any(w in name for w in words):
            return cat
    bb = sorted(float(x) for x in ((n.get("artifacts") or {}).get("actual_bbox_mm") or spec.get("bbox_mm") or [0, 0, 0]))
    if bb[2] > 0:
        if bb[0] <= 0.08 * bb[2] and bb[1] > 4 * bb[0]:
            return "sac"
        if bb[2] >= 5 * bb[1]:
            return "profil"
    return _KIND.get(kind, "govde")


def color_of(n: dict) -> list[float]:
    return list(CATEGORY_COLORS[category(n)])
