"""Kendini düzelten kurulum döngüsü (cad_loop): COM olmadan, sahte köprüyle."""
from nadiroforge import cad_loop, drawing_csg as dc


def _plate_spec(extra=None):
    raw = {"object": "plaka", "features": [
        {"op": "box", "mode": "add", "min": [0, -30, 0], "max": [100, 30, 10]},
        {"op": "cyl", "mode": "cut", "axis": "z", "c": [20, 15, 0], "d": 8, "from": 0, "to": 10, "mirror": ["y"]},
        {"op": "box", "mode": "cut", "min": [80, -30, 5], "max": [100, 30, 10]},
    ] + (extra or [])}
    spec, _ = dc.normalize(raw)
    return spec


class FakeAgent:
    def __init__(self, failures):
        self.failures = list(failures)  # her tur için build_part 'failed' listesi
        self.events, self.builds = [], []

    def emit(self, ev):
        self.events.append(ev)

    def run_plan(self, plan, title, quiet=False, done_event=True):
        spec = plan[0][1]["spec"]
        self.builds.append(spec)
        failed = self.failures.pop(0) if self.failures else []
        n = len(spec["features"])
        return {"ok": True, "results": [{"ok": True, "steps": ["Blok"] * (n - len(failed)), "failed": failed}]}


def fake_tool(state=None, rows_ok=True):
    calls = []

    def run(name, args):
        calls.append(name)
        if name == "get_model_state":
            return {"ok": True, "bbox_mm": [100, 10, 60], "solid_bodies": 1, "feature_errors": [], **(state or {})}
        if name == "verify_part":
            rows = [{"id": c["id"], "what": c["what"], "nominal": c["nominal"], "measured": c["nominal"],
                     "result": "GEÇTİ" if rows_ok else "KALDI"} for c in args["checks"]]
            return {"ok": True, "passed": rows_ok, "rows": rows, "summary": "ok"}
        if name == "get_active_doc_info":
            return {"ok": True, "title": "Parça9"}
        return {"ok": True}
    run.calls = calls
    return run


def test_expected_checks_bbox_axes_and_holes():
    spec = _plate_spec()
    checks = {c["id"]: c for c in cad_loop.expected_checks(spec)}
    # çizim y'si (60) SW'de z ekseni, kalınlık (10) SW'de y ekseni
    assert [checks[k]["nominal"] for k in ("BX", "BY", "BZ")] == [100, 10, 60]
    assert checks["H1"]["nominal"] == 8
    assert checks["N1"]["nominal"] == 2  # simetri kopyası ayrı delik


def test_preflight_flags_outside_and_tiny():
    spec = _plate_spec([{"op": "cyl", "mode": "cut", "axis": "z", "c": [500, 500, 0], "d": 5, "from": 0, "to": 10}])
    w = " ".join(cad_loop.preflight(spec))
    assert "gövdenin dışında" in w
    assert cad_loop.preflight(_plate_spec()) == []


def test_failed_indices_parse():
    assert cad_loop.failed_indices(["Delik 3: hata", "Kesim 4: x", "denklemler: y"]) == [2, 3]


def test_heal_grows_coplanar_cut_then_drops():
    spec = _plate_spec()
    k = next(i for i, f in enumerate(spec["features"]) if f["op"] == "box" and f["mode"] == "cut")
    tried = set()
    new, notes = cad_loop.heal_patch(spec, [f"Kesim {k + 1}: hata"], tried)
    f = new["features"][k]
    assert f["max"][0] == 100.5 and f["max"][2] == 10.5 and f["min"][1] == -30.5
    assert "uzatıldı" in notes[0]
    again, notes2 = cad_loop.heal_patch(new, [f"Kesim {k + 1}: hata"], tried)
    assert len(again["features"]) == len(spec["features"]) - 1
    assert "çıkarıldı" in notes2[0]


def test_heal_none_when_only_measurement_mismatch():
    new, notes = cad_loop.heal_patch(_plate_spec(), [], set())
    assert new is None and notes == []


def test_loop_clean_first_round():
    agent, tool = FakeAgent([[]]), fake_tool()
    out = cad_loop.build_verified(agent, _plate_spec(), "t", run_tool=tool)
    assert out["clean"] and out["rounds"] == 1 and len(agent.builds) == 1
    assert "close_documents" not in tool.calls
    assert not any(e["type"] == "done" for e in agent.events)  # done, sonuç mesajından sonra gönderilir


def test_loop_heals_failed_cut_and_rebuilds():
    spec = _plate_spec()
    k = next(i for i, f in enumerate(spec["features"]) if f["op"] == "box" and f["mode"] == "cut")
    agent, tool = FakeAgent([[f"Kesim {k + 1}: hata"], []]), fake_tool()
    out = cad_loop.build_verified(agent, spec, "t", run_tool=tool)
    assert out["clean"] and out["rounds"] == 2
    assert tool.calls.count("close_documents") == 1
    assert agent.builds[1]["features"][k]["max"][0] == 100.5
    assert "Düzeltmeler" in cad_loop.report_text(out)


def test_loop_reports_mismatch_without_rebuild():
    agent, tool = FakeAgent([[]]), fake_tool(rows_ok=False)
    out = cad_loop.build_verified(agent, _plate_spec(), "t", run_tool=tool)
    assert not out["clean"] and out["rounds"] == 1 and len(agent.builds) == 1
    assert "Kalan sorunlar" in cad_loop.report_text(out)


def test_loop_stops_after_max_rounds():
    spec = _plate_spec()
    agent = FakeAgent([["Delik 2: a"], ["Delik 2: a"], ["Delik 2: a"], ["Delik 2: a"]])
    out = cad_loop.build_verified(agent, spec, "t", max_rounds=3, run_tool=fake_tool())
    assert out["rounds"] <= 3 and len(agent.builds) <= 3


def test_extent_and_bbox_agree():
    spec = _plate_spec()
    lo, hi = dc.extent(spec["features"])
    assert [round(h - l_, 2) for l_, h in zip(lo, hi)] == dc.bbox(spec["features"]) == [100, 60, 10]


def test_bbox_upper_bound_only_when_cut_can_trim():
    raw = {"object": "s", "features": [
        {"op": "box", "mode": "add", "min": [0, 0, 0], "max": [50, 40, 20]},
        {"op": "box", "mode": "cut", "min": [10, 10, 15], "max": [40, 30, 21]}]}  # üstten cep: yalnız z sınırına değer
    spec, _ = dc.normalize(raw)
    t = {c["id"]: c["tolerance"] for c in cad_loop.expected_checks(spec)}
    assert t["BY"] == "+0.5/-20" and t["BX"] == t["BZ"] == cad_loop.BBOX_TOL  # çizim z'si SW'de y
    raw["features"][1] = {"op": "box", "mode": "cut", "min": [10, 10, 5], "max": [40, 30, 15]}  # iç boşluk
    spec, _ = dc.normalize(raw)
    assert {c["tolerance"] for c in cad_loop.expected_checks(spec) if c["what"].startswith("bbox")} == {cad_loop.BBOX_TOL}


def test_preflight_profile_cut_not_flagged_as_swallowing():
    raw = {"object": "s", "features": [
        {"op": "box", "mode": "add", "min": [0, 0, 0], "max": [50, 40, 20]},
        {"op": "prism", "mode": "cut", "axis": "z", "loops": [[[-5, -5], [10, -5], [-5, 10]]], "z0": -1, "z1": 25}]}
    spec, _ = dc.normalize(raw)
    assert not any("kaplıyor" in w for w in cad_loop.preflight(spec))


def test_review_rows_readable_and_apply_back():
    from nadiroforge.agent import apply_numbers, review_rows
    spec = _plate_spec([{"op": "prism", "mode": "cut", "axis": "z", "z0": 0, "z1": 10,
                         "loops": [{"segs": [{"t": "line", "p": [[0, 0], [5, 5]]}]}, {"c": [50, 0], "d": 12}]}])
    spec, _ = dc.normalize(spec)
    rows = review_rows("csg", spec)
    labels = [r["label"] for r in rows]
    assert "Delik 2 · çap Ø" in labels and any("daire 1 çap" in x for x in labels)  # açık çizgi döngüsü atlandı
    assert not any("segs" in r["path"] or "bbox" in r["path"] for r in rows)
    hole = next(r for r in rows if r["label"] == "Delik 2 · çap Ø")
    out = apply_numbers(spec, [{"path": hole["path"], "value": "9"}])
    assert out["features"][1]["d"] == 9


def test_close_loop_snaps_bridges_and_rejects():
    sq = [{"t": "line", "p": [[0, 0], [10, 0]]}, {"t": "line", "p": [[10, 0.2], [10, 10]]},
          {"t": "line", "p": [[10, 10], [0, 10]]}, {"t": "line", "p": [[0, 10], [0, 1]]}]
    segs, note = dc.close_loop(sq)
    assert segs[1]["p"][0] == [10, 0]  # 0.2 mm uç boşluğu birleşti
    assert segs[-1]["p"] == [[0, 1], [0, 0]] and "kapatıldı" in note  # 1 mm açıklık çizgiyle kapandı
    bad, note = dc.close_loop([{"t": "line", "p": [[0, 0], [10, 0]]}, {"t": "line", "p": [[10, 0], [10, 10]]}])
    assert bad is None and "kapalı değil" in note
