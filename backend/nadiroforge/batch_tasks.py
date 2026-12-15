"""Toplu görev çalıştırıcı: her dosyada sırayla uygulanan küçük görevler (birim, görüntü kalitesi,
tüm konfigürasyonları güncelle, kesim listesi, toolbox bayrağı, sınırlayıcı kutu unsuru, kozmetik diş,
özel özellik mimarisi, makro, unsur adlarını değiştir, kaydet...).

Burada yalnız katalog ve denetim var (birim testli); COM tarafı sw_xbatch.t_tasks_file.
"""
from __future__ import annotations

from pathlib import Path

PART, ASM, DRW = "part", "assembly", "drawing"
ALL = (PART, ASM, DRW)
MODELS = (PART, ASM)

UNITS = {"mmgs": 5, "mks": 2, "cgs": 1, "ips": 3}
QUALITY = {"low": 0.005, "normal": 0.0015, "high": 0.0004}  # gölgeli görünüm sapması (m)
VIEWS = {"iso": 7, "front": 1, "top": 5, "right": 4, "trimetric": 8, "dimetric": 9}
TOOLBOX = {"none": 0, "standard": 1, "copied": 2}

# id, başlık, açıklama, uygulandığı türler, parametreler (UI için: ad -> (tür, varsayılan, seçenekler))
CATALOG: list[dict] = [
    {"id": "units", "title": "Birim sistemini değiştir", "applies": ALL,
     "desc": "Belgenin birim sistemini MMGS, MKS, CGS ya da IPS yapar.",
     "params": {"system": ("choice", "mmgs", list(UNITS))}},
    {"id": "image_quality", "title": "Görüntü kalitesini değiştir", "applies": ALL,
     "desc": "Gölgeli görüntü kalitesi: düşük (dosya küçülür, hızlı açılır), normal ya da yüksek.",
     "params": {"level": ("choice", "normal", list(QUALITY))}},
    {"id": "upgrade_props", "title": "Özel özellik yapısını güncelle", "applies": MODELS,
     "desc": "Eski sürümlerden kalan özel özellikleri güncel yapıya çevirir.", "params": {}},
    {"id": "cutlist", "title": "Kesim listesini oluştur ve güncelle", "applies": (PART,),
     "desc": "Kaynaklı ve sac parçalarda otomatik kesim listesini açar ve günceller.", "params": {}},
    {"id": "view", "title": "Görünüm yönünü ayarla", "applies": MODELS,
     "desc": "Kaydedilen görünümü (dosya önizlemesi) izometrik, ön, üst... yapar ve ekrana sığdırır.",
     "params": {"view": ("choice", "iso", list(VIEWS))}},
    {"id": "toolbox", "title": "Toolbox bayrağını değiştir", "applies": (PART,),
     "desc": "Parçayı Toolbox parçası olarak işaretler ya da işareti kaldırır.",
     "params": {"flag": ("choice", "none", list(TOOLBOX))}},
    {"id": "rebuild_all", "title": "Tüm konfigürasyonları yeniden oluştur", "applies": MODELS,
     "desc": "Bütün konfigürasyonları zorla yeniden oluşturur (Ctrl+Q) ve hata sayar.", "params": {}},
    {"id": "bbox_add", "title": "Sınırlayıcı kutu unsuru ekle", "applies": (PART,),
     "desc": "SolidWorks sınırlayıcı kutu unsurunu ekler (yoksa).", "params": {}},
    {"id": "bbox_delete", "title": "Sınırlayıcı kutu unsurlarını sil", "applies": (PART,),
     "desc": "Parçadaki sınırlayıcı kutu unsurlarını siler.", "params": {}},
    {"id": "threads", "title": "Kozmetik dişleri güncelle", "applies": MODELS,
     "desc": "Eski tip kozmetik diş unsurlarını yeni yapıya yükseltir.", "params": {}},
    {"id": "rename", "title": "Unsur adlarında bul ve değiştir", "applies": MODELS,
     "desc": "Unsur ağacındaki adlarda metni değiştirir (ör. 'Ekstrüzyon' → 'Boss').",
     "params": {"find": ("text", "", None), "replace": ("text", "", None)}},
    {"id": "macro", "title": "Makro çalıştır", "applies": ALL,
     "desc": "Seçtiğiniz .swp makrosunu her dosyada çalıştırır.",
     "params": {"path": ("file", "", ".swp"), "module": ("text", "", None), "proc": ("text", "main", None)}},
    {"id": "save", "title": "Kaydet", "applies": ALL,
     "desc": "Dosyayı kaydeder. Listede yoksa değişiklikler kaydedilmez.", "params": {}},
]
BY_ID = {t["id"]: t for t in CATALOG}


def kind_of(path: str) -> str:
    return {".sldprt": PART, ".sldasm": ASM, ".slddrw": DRW}.get(Path(path).suffix.lower(), "")


def validate(tasks: list[dict]) -> list[str]:
    errs = []
    if not tasks:
        return ["En az bir görev seçin"]
    for i, t in enumerate(tasks, 1):
        spec = BY_ID.get(str(t.get("id")))
        if spec is None:
            errs.append(f"{i}. görev bilinmiyor: {t.get('id')}")
            continue
        p = t.get("params") or {}
        for name, (typ, _default, choices) in spec["params"].items():
            v = p.get(name, _default)
            if typ == "choice" and v not in choices:
                errs.append(f"{spec['title']}: '{v}' geçersiz ({', '.join(choices)})")
        if spec["id"] == "rename" and not str(p.get("find") or "").strip():
            errs.append("Unsur adlarında bul ve değiştir: aranacak metin boş")
        if spec["id"] == "macro":
            mp = str(p.get("path") or "")
            if not mp.lower().endswith(".swp"):
                errs.append("Makro çalıştır: .swp dosyası seçin")
            elif not Path(mp).exists():
                errs.append(f"Makro bulunamadı: {mp}")
    return errs


def normalize(tasks: list[dict]) -> list[dict]:
    """Varsayılan parametreleri doldurur; 'save' en sona alınır (bir kez)."""
    out, save = [], False
    for t in tasks:
        spec = BY_ID[t["id"]]
        p = {k: (t.get("params") or {}).get(k, d) for k, (_typ, d, _c) in spec["params"].items()}
        if spec["id"] == "save":
            save = True
            continue
        out.append({"id": spec["id"], "params": p})
    if save:
        out.append({"id": "save", "params": {}})
    return out


def applies(task_id: str, path: str) -> bool:
    return kind_of(path) in BY_ID[task_id]["applies"]


def rename(name: str, find: str, replace: str) -> str:
    return name.replace(find, replace) if find else name


def catalog_for_ui() -> list[dict]:
    return [{"id": t["id"], "title": t["title"], "desc": t["desc"], "applies": list(t["applies"]),
             "params": {k: {"type": typ, "default": d, "choices": c} for k, (typ, d, c) in t["params"].items()}}
            for t in CATALOG]
