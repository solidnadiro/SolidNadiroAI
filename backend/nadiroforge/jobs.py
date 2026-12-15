"""Arayüzden başlatılan araç işleri: arka planda çalışır, durum `/ws` üzerinden `job` olayıyla yayınlanır.

Ajan kilidinden bağımsızdır; SolidWorks çağrıları yine tek COM işçisinden sırayla geçer.
"""
from __future__ import annotations

import itertools
import threading
import time
from typing import Callable

_ids = itertools.count(1)


class Jobs:
    def __init__(self, emit: Callable[[dict], None]):
        self.emit = emit
        self.jobs: dict[str, dict] = {}
        self._lock = threading.Lock()

    def start(self, title: str, fn: Callable[..., dict], source: str = "", progress: bool = False,
              rerun: dict | None = None) -> dict:
        """progress=True: fn(progress) çağrılır; progress(0..1, metin) `job_progress` olayı yayınlar."""
        jid = f"j{next(_ids)}"
        job = {"id": jid, "title": title, "source": source, "status": "running", "started": time.time(), "result": None}
        if rerun:
            job["rerun"] = rerun
        with self._lock:
            self.jobs[jid] = job
            for old in sorted(self.jobs, key=lambda k: self.jobs[k]["started"])[:-50]:
                self.jobs.pop(old, None)  # son 50 iş tutulur
        self.emit({"type": "job", **job})

        def report(frac: float, text: str = "", **extra) -> None:
            job["progress"], job["text"] = round(float(frac), 3), text
            self.emit({"type": "job_progress", "id": jid, "progress": job["progress"], "text": text, **extra})

        def run():
            try:
                res = fn(report) if progress else fn()
            except Exception as e:  # noqa: BLE001
                res = {"ok": False, "error": str(e)}
            job["result"] = res
            job["status"] = "done" if res.get("ok", True) else "failed"
            job["seconds"] = round(time.time() - job["started"], 1)
            self.emit({"type": "job", **job})
            self._remember(job)
        threading.Thread(target=run, daemon=True).start()
        return job

    # ------------------------------------------------------------ kalıcı geçmiş (toplu işlem merkezi)
    history_file = None  # Path: sunucu ayarlar; None ise geçmiş tutulmaz

    def _remember(self, job: dict) -> None:
        if self.history_file is None:
            return
        import json
        r = job.get("result") or {}
        rec = {k: job.get(k) for k in ("id", "title", "source", "status", "started", "seconds", "rerun")}
        rec.update({"report": r.get("report") or r.get("output") or r.get("file") or "",
                    "out_dir": r.get("out_dir") or r.get("output_dir") or "",
                    "error": r.get("error", ""), "counts": r.get("counts") if isinstance(r.get("counts"), dict) else None})
        with self._lock:
            try:
                hist = json.loads(self.history_file.read_text(encoding="utf-8")) if self.history_file.exists() else []
            except ValueError:
                hist = []
            hist = [h for h in hist if not (h.get("id") == rec["id"] and h.get("started") == rec["started"])]
            hist.insert(0, rec)
            self.history_file.write_text(json.dumps(hist[:200], ensure_ascii=False), encoding="utf-8")

    def history(self) -> list[dict]:
        import json
        if self.history_file is None or not self.history_file.exists():
            return []
        try:
            return json.loads(self.history_file.read_text(encoding="utf-8"))
        except ValueError:
            return []

    def get(self, jid: str) -> dict | None:
        return self.jobs.get(jid)

    def list(self) -> list[dict]:
        return sorted(self.jobs.values(), key=lambda j: -j["started"])
