"""Onay kalkanı (UPGRADE_PLAN Faz 2, kullanıcı kuralı 1).

Onay bekleyen iş `pending_approval_id` ile burada durur; ajan ve COM işçi iş parçacığı BEKLEMEZ.
Kullanıcı onaylayınca iş ayrı bir arka plan iş parçacığında çalışır ve oradan COM kuyruğuna girer.
"""
from __future__ import annotations

import logging
import threading
import time
import uuid
from typing import Any, Callable

log = logging.getLogger("nadiroforge.approvals")


class Approvals:
    TTL = 3600  # sn; eski bekleyenler düşer

    def __init__(self):
        self._items: dict[str, dict] = {}
        self._lock = threading.Lock()

    def create(self, kind: str, title: str, preview: Any, payload: dict,
               run: Callable[[dict], dict], emit: Callable[[dict], None] | None = None) -> str:
        pid = uuid.uuid4().hex[:12]
        with self._lock:
            now = time.time()
            for k in [k for k, v in self._items.items() if now - v["ts"] > self.TTL]:
                self._items.pop(k, None)
            self._items[pid] = {"kind": kind, "title": title, "preview": preview, "payload": payload,
                                "run": run, "ts": now, "emit": emit}
        if emit:
            emit({"type": "approval", "pending_approval_id": pid, "kind": kind, "title": title,
                  "preview": preview, "payload": payload})
        log.info("onay bekliyor %s %s: %s", pid, kind, title)
        return pid

    def pending(self) -> list[dict]:
        with self._lock:
            return [{"pending_approval_id": k, **{x: v[x] for x in ("kind", "title", "preview", "payload")}}
                    for k, v in self._items.items()]

    def resolve(self, pid: str, approve: bool, payload: dict | None = None, wait: bool = False) -> dict:
        with self._lock:
            item = self._items.pop(pid, None)
        if item is None:
            return {"ok": False, "error": "Onay bulunamadı ya da süresi doldu"}
        if not approve:
            log.info("onay reddedildi %s", pid)
            return {"ok": True, "cancelled": True}
        data = {**item["payload"], **(payload or {})}
        out: dict = {}

        def job():
            try:
                out.update(item["run"](data) or {})
            except Exception as e:  # noqa: BLE001
                log.exception("onaylı iş hatası")
                out.update({"ok": False, "error": str(e)})
                if item.get("emit"):  # arayüz "Çalışıyor..." da takılı kalmasın
                    item["emit"]({"type": "assistant", "text": f"İşlem tamamlanamadı: {e}"})
                    item["emit"]({"type": "done", "summary": ""})
        th = threading.Thread(target=job, name=f"approval-{pid}", daemon=True)
        th.start()
        if wait:
            th.join()
            return out
        return {"ok": True, "started": True, "pending_approval_id": pid}


APPROVALS = Approvals()
