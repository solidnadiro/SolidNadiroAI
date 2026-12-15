"""Konfigürasyon tablosu (Design Table): konfigürasyon × parametre ızgarası.

Satır = konfigürasyon, sütun = ölçü ('D1@Çizim1') ya da unsur durumu ('$DURUM@Kesme1').
Okuma/yazma SolidWorks API ile yapılır (Excel gerekmez); Excel'e SolidWorks tasarım tablosu düzeniyle
(A1 başlık, 2. satır parametre adları, A sütunu konfigürasyon adları) aktarılır ve geri okunur.
Saf yardımcılar burada (birim testli); COM kısmı sw_batch.BatchTools.t_config_table_*.
"""
from __future__ import annotations

import re
from pathlib import Path

STATE_PREFIX = "$DURUM@"
STATE_ALIASES = ("$DURUM@", "$STATE@")
SUPPRESSED = {"b", "s", "bastırılmış", "bastirilmis", "suppressed", "1", "evet"}
UNSUPPRESSED = {"", "ç", "c", "u", "çözülmüş", "cozulmus", "unsuppressed", "0", "hayır", "hayir"}
CFG_BAD = re.compile(r'[\\/:*?"<>|@]')


def is_state(col: str) -> bool:
    return any(col.upper().startswith(p.upper()) for p in STATE_ALIASES)


def state_feature(col: str) -> str:
    return col.split("@", 1)[1]


def parse_state(v) -> bool | None:
    """True = bastırılmış, False = çözülmüş, None = anlaşılamadı."""
    s = str(v if v is not None else "").strip().casefold()
    if s in SUPPRESSED:
        return True
    if s in UNSUPPRESSED:
        return False
    return None


def parse_number(v) -> float | None:
    if isinstance(v, (int, float)) and not isinstance(v, bool):
        return float(v)
    s = str(v if v is not None else "").strip().replace(" ", "")
    if not s:
        return None
    if s.count(",") == 1 and "." not in s:
        s = s.replace(",", ".")  # Türkçe ondalık virgül
    try:
        return float(s)
    except ValueError:
        return None


def validate(columns: list[str], rows: list[dict], angular: set[str] | None = None) -> list[str]:
    """Yazmadan önce denetim: konfigürasyon adı, sayı, sıfır/negatif ölçü (açı hariç), durum değeri."""
    angular = {a.lower() for a in (angular or set())}
    errs, seen = [], set()
    for i, r in enumerate(rows, 1):
        name = str(r.get("config") or "").strip()
        if not name:
            errs.append(f"{i}. satır: konfigürasyon adı boş")
            continue
        if CFG_BAD.search(name):
            errs.append(f"{name}: adda \\ / : * ? \" < > | @ olamaz")
        if name.casefold() in seen:
            errs.append(f"{name}: iki kez yazılmış")
        seen.add(name.casefold())
        vals = r.get("values") or {}
        for c in columns:
            if c not in vals or vals[c] in (None, ""):
                continue
            if is_state(c):
                if parse_state(vals[c]) is None:
                    errs.append(f"{name} / {c}: '{vals[c]}' anlaşılamadı (B = bastırılmış, Ç = çözülmüş)")
                continue
            n = parse_number(vals[c])
            if n is None:
                errs.append(f"{name} / {c}: '{vals[c]}' sayı değil")
            elif n <= 0 and c.lower() not in angular:
                errs.append(f"{name} / {c}: ölçü sıfır ya da negatif olamaz ({n:g})")
    return errs


def diff(old: dict, new: dict) -> dict:
    """Değişen hücreler: {config: {col: yeni}}; yeni konfigürasyonlar tümüyle döner."""
    out = {}
    for cfg, vals in new.items():
        prev = old.get(cfg)
        if prev is None:
            out[cfg] = dict(vals)
            continue
        ch = {}
        for c, v in vals.items():
            if v in (None, ""):
                continue
            a, b = prev.get(c), v
            if is_state(c):
                if parse_state(a) != parse_state(b):
                    ch[c] = b
            else:
                na, nb = parse_number(a), parse_number(b)
                if na is None or nb is None or abs(na - nb) > 1e-9:
                    ch[c] = b
        if ch:
            out[cfg] = ch
    return out


def to_xlsx(path: str | Path, doc_title: str, columns: list[str], rows: list[dict], labels: dict | None = None) -> Path:
    """SolidWorks tasarım tablosu düzeni: A1 başlık, B2.. parametre adları, A3.. konfigürasyonlar."""
    from openpyxl import Workbook
    from openpyxl.styles import Font, PatternFill
    wb = Workbook()
    ws = wb.active
    ws.title = "Sayfa1"
    ws.cell(1, 1, f"Tasarım Tablosu: {doc_title}").font = Font(bold=True)
    head = PatternFill("solid", fgColor="E8ECF2")
    for j, c in enumerate(columns, 2):
        cell = ws.cell(2, j, c)
        cell.font, cell.fill = Font(bold=True), head
        ws.column_dimensions[cell.column_letter].width = max(12, min(30, len(c) + 2))
    ws.column_dimensions["A"].width = 22
    for i, r in enumerate(rows, 3):
        ws.cell(i, 1, r["config"]).font = Font(bold=True)
        for j, c in enumerate(columns, 2):
            v = (r.get("values") or {}).get(c)
            if is_state(c):
                v = "B" if parse_state(v) else "Ç"
            ws.cell(i, j, v)
    if labels:  # okunur adlar ayrı sayfada (SolidWorks yalnız ilk sayfayı okur)
        ws2 = wb.create_sheet("Açıklama")
        ws2.append(["Parametre", "Anlamı"])
        for c in columns:
            ws2.append([c, labels.get(c, "")])
    p = Path(path)
    p.parent.mkdir(parents=True, exist_ok=True)
    wb.save(p)
    return p


def from_xlsx(path: str | Path) -> dict:
    """to_xlsx düzenindeki (ya da SolidWorks'ün kaydettiği) tabloyu okur: {columns, rows}."""
    from openpyxl import load_workbook
    wb = load_workbook(path, data_only=True, read_only=True)
    ws = wb.worksheets[0]
    grid = [list(r) for r in ws.iter_rows(values_only=True)]
    wb.close()
    hdr_i = next((i for i, r in enumerate(grid[:6]) if sum(1 for v in r[1:] if isinstance(v, str) and "@" in v) >= 1), None)
    if hdr_i is None:
        raise ValueError("Parametre başlık satırı bulunamadı (ör. D1@Çizim1 ya da $DURUM@Kesme1)")
    hdr = grid[hdr_i]
    cols = [(j, str(v).strip()) for j, v in enumerate(hdr) if j > 0 and isinstance(v, str) and v.strip()]
    rows = []
    for r in grid[hdr_i + 1:]:
        if not r or r[0] in (None, ""):
            continue
        name = str(r[0]).strip()
        vals = {c: r[j] for j, c in cols if j < len(r) and r[j] not in (None, "")}
        rows.append({"config": name, "values": vals})
    return {"columns": [c for _, c in cols], "rows": rows}
