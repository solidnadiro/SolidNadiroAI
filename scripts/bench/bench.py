import sys, json, time, math, os
import httpx, fitz
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import annot
sys.path.insert(0, r"D:\NadiroForge_AI\backend")
from nadiroforge import drawing_vector as dv, drawing_csg as dc
API = "http://127.0.0.1:8770/api/tool/"
OUT = r"D:\NadiroForge_AI\output\test_inputs\bench"
os.makedirs(OUT, exist_ok=True)
def tool(name, **args):
    r = httpx.post(API + name, json={"args": args}, timeout=600).json()
    return r
B = lambda lo, hi, mode="add": {"op": "box", "mode": mode, "min": lo, "max": hi}
C = lambda c, d, a, b, mode="add", axis="z": {"op": "cyl", "mode": mode, "axis": axis, "c": c, "d": d, "from": a, "to": b}
CASES = {
 "plaka_delikli": [B([-60,-40,0],[60,40,10]), C([0,0,0],30,-1,11,"cut")] + [C([x,y,0],10,-1,11,"cut") for x in (-45,45) for y in (-25,25)],
 "l_braket": [B([-40,-30,0],[40,30,8]), B([-40,22,0],[40,30,50]), C([-20,0,0],10,-1,9,"cut"), C([20,0,0],10,-1,9,"cut")],
 "u_kanal": [B([-50,-30,0],[50,30,40]), B([-51,-20,8],[51,20,41],"cut")],
 "kanal_baglanti": [B([-45,-15,0],[45,15,10]), C([-45,0,0],30,0,10), C([45,0,0],30,0,10), C([-45,0,0],12,-1,11,"cut"), C([45,0,0],12,-1,11,"cut")],
 "kademeli_blok": [B([-50,-25,0],[50,25,20]), B([10,-25,20],[50,25,45])],
 "flans": [C([0,0,0],100,0,12), C([0,0,0],40,-1,13,"cut")] + [C([40*math.cos(a*math.pi/3),40*math.sin(a*math.pi/3),0],10,-1,13,"cut") for a in range(6)],
 "kol": [C([-45,0,0],50,0,20), C([45,0,0],36,0,20), B([-30,-10,5],[30,10,15]), C([-45,0,0],20,-1,21,"cut"), C([45,0,0],14,-1,21,"cut")],
 "cepli_plaka": [B([-60,-40,0],[60,40,20]), B([-30,-20,10],[30,20,21],"cut")],
 "capraz_delikli": [B([-30,-20,0],[30,20,40]), C([0,0,20],16,-31,31,"cut","x")],
 "mil": [C([0,0,0],40,0,20), C([0,0,0],30,20,70), C([0,0,0],20,70,100)],
 "burc": [C([0,0,0],50,0,15), C([0,0,0],35,15,45), C([0,0,0],16,-1,46,"cut")],
 "t_profil": [B([-50,-10,0],[50,10,30]), B([-50,-30,30],[50,30,40])],
}
def build(feats):
    r = tool("build_part", spec={"object": "t", "features": feats})
    m = tool("get_mass_properties")
    return r, m
def close_all():  # testin açtığı her belgeyi kaydetmeden kapat (pencere birikince SW çöküyor)
    docs = tool("list_open_documents").get("documents", [])
    tool("close_documents", titles=[d["title"] for d in docs if d["type"] == 3] + [d["title"] for d in docs if d["type"] != 3])
res = {}
close_all()
for name, feats in CASES.items():
    if len(sys.argv) > 1 and name not in sys.argv[1:]:
        continue
    t0 = time.time()
    r, m = build(feats)
    d = tool("create_drawing", export_pdf=True)
    pdf = [f for f in d.get("files", []) if f.endswith(".pdf")]
    if not pdf:
        res[name] = {"error": "drawing", "d": d}; print(name, d); close_all(); continue
    png = os.path.join(OUT, name + ".png")
    truth = {"size": sorted(r.get("size_mm") or []), "vol": m.get("volume_cm3")}
    annot.make(pdf[0], png, truth["size"], sorted({f["d"] for f in feats if f.get("op") == "cyl"}))
    try:
        a = dv.analyze(open(png, "rb").read())
    except Exception as e:
        a = None; err = str(e)
    if not a:
        res[name] = {"truth": truth, "got": None}; print(name, "NO RESULT"); close_all(); continue
    s, _ = dc.normalize(a["spec"])
    r2, m2 = build(s["features"])
    got = {"size": sorted(r2.get("size_mm") or []), "vol": m2.get("volume_cm3"), "failed": r2.get("failed")}
    res[name] = {"truth": truth, "got": got, "info": {k: a["info"][k] for k in ("profile_view", "depth_view", "scale_px_per_mm")}, "desc": dc.describe(s)}
    print(name, round(time.time()-t0), "s", json.dumps(res[name], ensure_ascii=False, default=str)[:600])
    close_all()
# Kullanıcının gönderdiği gerçek resimler (SolidWorks çizimi değil, ölçeksiz olabilir): beklenen ölçü ve hacim elle
IMAGE_CASES = {
    "kulakli_l_braket": (r"D:\NadiroForge_AI\output\test_inputs\user\braket_kulak.png", [35, 50, 75],
                         (2500 + 3.14159 * 625 / 2 - 3.14159 * 156.25) * 10 / 1000 + 25 * 10 * 50 / 1000),
}
for name, (png, size, vol) in IMAGE_CASES.items():
    if len(sys.argv) > 1 and name not in sys.argv[1:]:
        continue
    t0 = time.time()
    truth = {"size": sorted(size), "vol": round(vol, 3)}
    a = dv.analyze(open(png, "rb").read())
    if not a:
        res[name] = {"truth": truth, "got": None}; print(name, "NO RESULT"); continue
    s, _ = dc.normalize(a["spec"])
    r2, m2 = build(s["features"])
    got = {"size": sorted(r2.get("size_mm") or []), "vol": m2.get("volume_cm3"), "failed": r2.get("failed")}
    res[name] = {"truth": truth, "got": got, "info": {k: a["info"][k] for k in ("profile_view", "depth_view", "scale_px_per_mm")}, "desc": dc.describe(s)}
    print(name, round(time.time()-t0), "s", json.dumps(res[name], ensure_ascii=False, default=str)[:600])
    close_all()
json.dump(res, open(os.path.join(OUT, "bench_result.json"), "w"), ensure_ascii=False, indent=1, default=str)
