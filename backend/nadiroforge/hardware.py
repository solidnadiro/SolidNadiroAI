"""Donanım tespiti ve minimum gereksinim kontrolü (8 GB VRAM + 32 GB RAM).

Windows'ta Win32_VideoController.AdapterRAM 4 GB'ta takılı kalır (uint32); bu yüzden VRAM sürücü
kayıt defterindeki HardwareInformation.qwMemorySize değerinden okunur.
"""
from __future__ import annotations

import ctypes
import os

MIN_VRAM_GB = 8.0
MIN_RAM_GB = 32.0
_TOL = 0.9  # 32 GB kart çoğu zaman 31.x GB görünür


def gpus() -> list[dict]:
    out: list[dict] = []
    if os.name != "nt":
        return out
    import winreg
    base = r"SYSTEM\CurrentControlSet\Control\Class\{4d36e968-e325-11ce-bfc1-08002be10318}"
    try:
        with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, base) as k:
            i = 0
            while True:
                try:
                    sub = winreg.EnumKey(k, i)
                except OSError:
                    break
                i += 1
                try:
                    with winreg.OpenKey(k, sub) as s:
                        mem = winreg.QueryValueEx(s, "HardwareInformation.qwMemorySize")[0]
                        name = winreg.QueryValueEx(s, "DriverDesc")[0]
                        out.append({"name": name, "vram_gb": round(int(mem) / 2**30, 1)})
                except OSError:
                    continue
    except OSError:
        pass
    return out


def ram_gb() -> float:
    if os.name != "nt":
        return 0.0

    class MEMSTAT(ctypes.Structure):
        _fields_ = [("dwLength", ctypes.c_ulong), ("dwMemoryLoad", ctypes.c_ulong),
                    ("ullTotalPhys", ctypes.c_ulonglong), ("ullAvailPhys", ctypes.c_ulonglong),
                    ("ullTotalPageFile", ctypes.c_ulonglong), ("ullAvailPageFile", ctypes.c_ulonglong),
                    ("ullTotalVirtual", ctypes.c_ulonglong), ("ullAvailVirtual", ctypes.c_ulonglong),
                    ("ullAvailExtendedVirtual", ctypes.c_ulonglong)]
    st = MEMSTAT()
    st.dwLength = ctypes.sizeof(MEMSTAT)
    ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(st))
    return round(st.ullTotalPhys / 2**30, 1)


def check() -> dict:
    g = gpus()
    best = max(g, key=lambda x: x["vram_gb"]) if g else None
    vram = best["vram_gb"] if best else 0.0
    ram = ram_gb()
    warnings = []
    if vram < MIN_VRAM_GB * _TOL:
        warnings.append(f"GPU VRAM {vram} GB < minimum {MIN_VRAM_GB:.0f} GB: modeller kısmen CPU'da çalışır, yavaşlar.")
    if ram < MIN_RAM_GB * _TOL:
        warnings.append(f"Sistem RAM {ram} GB < minimum {MIN_RAM_GB:.0f} GB: büyük modeller ve SolidWorks birlikte zorlanabilir.")
    return {"gpu": best, "gpus": g, "vram_gb": vram, "ram_gb": ram,
            "minimum": {"vram_gb": MIN_VRAM_GB, "ram_gb": MIN_RAM_GB},
            "meets_minimum": not warnings, "warnings": warnings}


if __name__ == "__main__":
    import json
    print(json.dumps(check(), indent=2, ensure_ascii=False))
