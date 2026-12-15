"""Dinamik API kodu için AST + VBA/C# alışkanlığı düzeltici (çalıştırmadan önce).

Yerel modeller Python istenince de VBA (`swModel.ClearSelection2 True`, `Set x = ...`, `Dim x As ...`, `Nothing`)
ya da C# (`true;`, `null`) yazabiliyor. sanitize() bunları satır kurallarıyla Python'a çevirir ve ast.parse ile
doğrular. Düzeltilemezse ok=False döner; çağıran VBA olarak çalıştırmayı ya da modele onarım turunu seçer.
"""
from __future__ import annotations

import ast
import re

_STR = re.compile(r'"[^"\n]*"')


def _outside_strings(line: str, fn) -> str:
    """fn'i yalnızca tırnak dışındaki parçalara uygular."""
    out, last = [], 0
    for mt in _STR.finditer(line):
        out.append(fn(line[last:mt.start()]))
        out.append(mt.group(0))
        last = mt.end()
    out.append(fn(line[last:]))
    return "".join(out)


def _words(s: str) -> str:
    s = re.sub(r"\bNothing\b|\bnull\b", "nothing()", s)
    s = re.sub(r"\btrue\b", "True", s)
    s = re.sub(r"\bfalse\b", "False", s)
    s = re.sub(r"\bAndAlso\b|\bAnd\b", "and", s)
    s = re.sub(r"\bOrElse\b|\bOr\b", "or", s)
    s = re.sub(r"\bNot\b", "not", s)
    s = s.replace("<>", "!=")
    s = re.sub(r"\bApplication\.SldWorks\b", "sw", s)
    return s


_CALL = re.compile(r"^(\s*)([A-Za-z_]\w*(?:\.\w+)+)\s+(?![=(.\[+\-*/<>!%&|^,:])(.+?)\s*$")


def _fix_line(line: str) -> tuple[str, str | None]:
    raw = line.rstrip()
    s = raw.strip()
    ind = raw[: len(raw) - len(raw.lstrip())]
    if not s:
        return raw, None
    if s.startswith("'"):
        return ind + "#" + s[1:], "VBA yorum"
    if s.startswith("//"):
        return ind + "#" + s[2:], "C# yorum"
    if re.match(r"(?i)^(option\s+explicit|end\s+sub|sub\s+\w+\s*\(.*\)|end\s+function)$", s):
        return "", "VBA Sub/End Sub"
    if re.match(r"(?i)^dim\s", s):
        return "", "Dim kaldırıldı"
    new = re.sub(r"(?i)^set\s+", "", s)
    new = re.sub(r";\s*$", "", new)
    new = re.sub(r"^(var|object|dynamic|bool|int|double|string)\s+(?=\w+\s*=)", "", new)  # C# tip bildirimi
    new = _outside_strings(new, _words)
    mt = _CALL.match(new)
    if mt and " = " not in new and not new.rstrip().endswith(":"):
        new = f"{mt.group(2)}({mt.group(3)})"  # VBA parantezsiz çağrı
    new = ind + new
    return new, (None if new == raw else "sözdizimi")


def sanitize(code: str) -> dict:
    """-> {"code", "ok", "changed", "fixes": [...], "error"}"""
    try:
        ast.parse(code)
        return {"code": code, "ok": True, "changed": False, "fixes": []}
    except SyntaxError:
        pass
    lines, fixes = [], []
    for i, ln in enumerate(code.splitlines(), 1):
        new, why = _fix_line(ln)
        if why:
            fixes.append(f"satır {i}: {why}")
        lines.append(new)
    out = "\n".join(lines)
    try:
        ast.parse(out)
        return {"code": out, "ok": True, "changed": True, "fixes": fixes}
    except SyntaxError as e:
        return {"code": out, "ok": False, "changed": True, "fixes": fixes,
                "error": f"satır {e.lineno}: {e.msg}: {(e.text or '').strip()}"}


PY_RULES = """Yalnızca Python (pywin32) yaz, VBA/C# değil:
- Çağrılar parantezli: doc.ClearSelection2(True); Set/Dim yok; Nothing yerine nothing(); True/False büyük harf.
- Uzunluklar METRE: mm değerini MM ile çarp (ör. 25 * MM).
- Hazır adlar: sw (SldWorks), doc (aktif belge), MM, qi(obj, "IArayüz"), nothing(), VARIANT, pythoncom, math.
- Sonucu `result` değişkenine yaz; print çıktısı geri döner. Sadece kod bloğu döndür."""
