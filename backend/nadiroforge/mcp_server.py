"""NadiroForge SolidWorks araçlarını MCP (Model Context Protocol) sunucusu olarak yayınlar.

stdio (LM Studio / Claude Desktop mcp.json için):
    .venv\\Scripts\\python.exe -m nadiroforge.mcp_server
streamable-http (localhost:8766/mcp):
    .venv\\Scripts\\python.exe -m nadiroforge.mcp_server --http
"""
from __future__ import annotations

import argparse
import inspect
import json

from mcp.server.mcpserver import MCPServer

from .sw_tools import BRIDGE, TOOL_SPECS

INSTRUCTIONS = ("SolidWorks CAD araçları. Ölçüler mm. Akış: new_part -> create_sketch -> draw_* -> extrude_* -> "
                "add_fillet/add_chamfer. Yüz/kenar kimlikleri için list_faces_and_edges.")


def _make(name: str, desc: str):
    method = getattr(BRIDGE, f"t_{name}")
    sig = inspect.signature(method)

    def tool(**kwargs):
        res = BRIDGE.run_tool(name, kwargs)
        res.pop("png_base64", None) if name != "capture_viewport_screenshot" else None
        return json.dumps(res, ensure_ascii=False)

    tool.__name__ = name
    tool.__doc__ = desc
    tool.__signature__ = sig.replace(return_annotation=str)  # type: ignore[attr-defined]
    tool.__annotations__ = {p.name: p.annotation for p in sig.parameters.values()} | {"return": str}
    return tool


def build() -> MCPServer:
    srv = MCPServer("NadiroForge SolidWorks", instructions=INSTRUCTIONS)
    for spec in TOOL_SPECS:
        srv.add_tool(_make(spec["name"], spec["description"]), name=spec["name"], description=spec["description"])

    @srv.tool(description="SolidWorks API başvurusunda ve SolidNadiro örneklerinde anlamsal arama (RAG).")
    def search_api(query: str, k: int = 4) -> str:
        from .rag import RagEngine
        return json.dumps(RagEngine.instance().query(query, k), ensure_ascii=False)

    return srv


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--http", action="store_true")
    ap.add_argument("--port", type=int, default=8766)
    a = ap.parse_args()
    srv = build()
    if a.http:
        srv.run("streamable-http", host="127.0.0.1", port=a.port)
    else:
        srv.run("stdio")


if __name__ == "__main__":
    main()
