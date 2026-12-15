"""Açık tüm SolidWorks belgelerini kaydetmeden kapatır (önce çizimler)."""
import json, sys, urllib.request
PORT = sys.argv[1] if len(sys.argv) > 1 else "8770"
def tool(n, **a):
    r = urllib.request.Request(f"http://127.0.0.1:{PORT}/api/tool/{n}", json.dumps({"args": a}).encode("utf-8"),
                               {"Content-Type": "application/json; charset=utf-8"})
    return json.loads(urllib.request.urlopen(r, timeout=300).read())
docs = tool("list_open_documents").get("documents", [])
titles = [d["title"] for d in docs if d["type"] == 3] + [d["title"] for d in docs if d["type"] != 3]
r = tool("close_documents", titles=titles)
print(len(r.get("closed", [])), "kapatıldı;", len(tool("list_open_documents").get("documents", [])), "açık kaldı", r.get("error", ""))
