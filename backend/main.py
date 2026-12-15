"""NadiroForge backend giriş noktası (geliştirme ve PyInstaller .exe için ortak).

    python backend\\main.py            -> FastAPI + WebSocket (localhost:8765)
    python backend\\main.py --mcp      -> MCP stdio sunucusu
    python backend\\main.py --setup    -> LM Studio modellerini tara, config.json'u doldur
"""
import argparse
import json
import logging
import sys
from pathlib import Path

if not getattr(sys, "frozen", False):
    sys.path.insert(0, str(Path(__file__).resolve().parent))

from nadiroforge import config, paths  # noqa: E402


def main():
    ap = argparse.ArgumentParser("NadiroForge_Backend")
    ap.add_argument("--mcp", action="store_true", help="MCP stdio sunucusu olarak çalış")
    ap.add_argument("--mcp-http", action="store_true", help="MCP streamable-http (8766)")
    ap.add_argument("--setup", action="store_true", help="Modelleri tara ve config.json yaz")
    ap.add_argument("--port", type=int, default=None)
    a = ap.parse_args()

    if a.mcp or a.mcp_http:
        from nadiroforge.mcp_server import build
        srv = build()
        srv.run("streamable-http", host="127.0.0.1", port=8766) if a.mcp_http else srv.run("stdio")
        return

    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s",
                        handlers=[logging.StreamHandler(),
                                  logging.FileHandler(paths.LOG_DIR() / "backend.log", encoding="utf-8")])
    if not paths.CONFIG_FILE().exists():
        config.save(config.load())
    from nadiroforge import hardware, lmstudio
    hw = hardware.check()
    logging.info("Donanım: GPU %s (%.1f GB VRAM), RAM %.1f GB — minimum 8 GB VRAM + 32 GB RAM",
                 (hw["gpu"] or {}).get("name", "?"), hw["vram_gb"], hw["ram_gb"])
    for w in hw["warnings"]:
        logging.warning("DONANIM UYARISI: %s", w)
    info = lmstudio.auto_configure(save=True)
    if a.setup:
        print(json.dumps({k: info[k] for k in ("picked", "config", "missing")}, indent=2, ensure_ascii=False))
        return
    if info["missing"]:
        logging.warning("Eksik model rolleri: %s. LM Studio'dan bir model indirip Ayarlar'dan seçin.", info["missing"])

    import uvicorn
    from nadiroforge.server import app
    port = a.port or int(config.get("server.port", 8765))
    host = str(config.get("server.host", "127.0.0.1"))
    if host not in ("127.0.0.1", "localhost", "::1") and not config.get("server.allow_lan", False):
        # yalnızca bu bilgisayardan erişilir: Windows güvenlik duvarı izin penceresi açılmaz, ağdan erişilemez
        logging.warning("server.host=%s yok sayıldı; yerel ağa açmak için server.allow_lan=true gerekir", host)
        host = "127.0.0.1"
    uvicorn.run(app, host=host, port=port, log_level="info")


if __name__ == "__main__":
    main()
