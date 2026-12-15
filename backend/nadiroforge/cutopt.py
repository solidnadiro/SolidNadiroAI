"""Profil kesim optimizasyonu (tek boyutlu kesim stoğu): parça boylarını stok boylara en az fireyle yerleştirir.

Yöntem: büyükten küçüğe en iyi yerleştirme (best-fit decreasing) + kalan boşlukları küçük parçalarla doldurma.
Her kesimde testere payı (kerf) düşülür; çubuk başında/sonunda kullanılamayan uç (trim) ayrılır.
"""
from __future__ import annotations

from dataclasses import dataclass, field


@dataclass
class Bar:
    stock: float
    cuts: list[tuple[float, str]] = field(default_factory=list)  # (boy, etiket)
    used: float = 0.0  # parçalar + testere payları

    def free(self, kerf: float, trim: float) -> float:
        return self.stock - 2 * trim - self.used


def optimize(pieces: list[tuple[float, str]], stock: float, kerf: float = 3.0, trim: float = 0.0) -> dict:
    """pieces: [(boy_mm, etiket)]. Dönüş: bars [{cuts, used, waste}], too_long [parçalar], özet."""
    usable = stock - 2 * trim
    too_long = [p for p in pieces if p[0] > usable + 1e-9]
    todo = sorted((p for p in pieces if p[0] <= usable + 1e-9), key=lambda p: -p[0])
    bars: list[Bar] = []
    for length, label in todo:
        best, best_free = None, None
        for b in bars:
            need = length + (kerf if b.cuts else 0)
            free = b.free(kerf, trim)
            if need <= free + 1e-9 and (best_free is None or free - need < best_free):
                best, best_free = b, free - need
        if best is None:
            best = Bar(stock)
            bars.append(best)
        best.used += length + (kerf if best.cuts else 0)
        best.cuts.append((length, label))
    total = sum(p[0] for p in todo)
    out = [{"stock": b.stock, "cuts": b.cuts, "used": round(sum(c[0] for c in b.cuts), 2),
            "waste": round(b.stock - sum(c[0] for c in b.cuts), 2)} for b in bars]
    stock_total = stock * len(bars)
    return {"bars": out, "too_long": too_long, "bar_count": len(bars), "pieces": len(todo),
            "need_mm": round(total, 2), "stock_mm": round(stock_total, 2),
            "waste_pct": round(100 * (1 - total / stock_total), 2) if stock_total else 0.0}


def plan(items: list[dict], stock: float, kerf: float, trim: float, stock_by_profile: dict | None = None) -> dict:
    """items: [{profile, material, length, qty, label}] -> profil başına optimize sonucu."""
    groups: dict[tuple[str, str], list[tuple[float, str]]] = {}
    for it in items:
        key = (str(it.get("profile") or "?"), str(it.get("material") or ""))
        for _ in range(max(0, int(it.get("qty") or 0))):
            groups.setdefault(key, []).append((float(it["length"]), str(it.get("label") or "")))
    res = {}
    for key, pieces in groups.items():
        st = float((stock_by_profile or {}).get(key[0]) or stock)
        res[key] = {"stock": st, **optimize(pieces, st, kerf, trim)}
    return res
