// AI Ajan sekmesi: sohbet, canlı plan listesi, hızlı komut şablonları, onay kartları
let lastRequest = "", attached = null, planBox = null;

const TOOL_TR = {
  create_box: "blok", create_cylinder: "silindir", add_hole: "delik", add_hole_pattern: "delik deseni",
  add_fillet: "radyus", add_chamfer: "pah", create_standard_part: "standart parça", create_from_views: "teknik resimden parça",
  create_parametric_part: "parametrik parça", export_files: "dışa aktarma", create_drawings: "teknik resimler",
  create_drawing: "teknik resim", build_assembly_structure: "montaj", add_mate: "ilişki", export_bom: "malzeme listesi",
  create_sheet_metal_part: "sac parça", set_dimension: "ölçü", save_macro: "makro", run_macro_file: "makro",
  delete_feature: "özellik silme", create_weldment_frame: "kaynaklı çerçeve", export_cut_list: "kesim listesi",
  copy_project: "proje kopyası", set_properties_bulk: "özellikler", properties_table: "özellik tablosu",
  import_step: "STEP içe aktarma", rebuild_from_step: "STEP'ten parametrik model",
  rebuild_assembly: "montajı parametrik kurma", rebuild_open_part: "alınmış gövdeyi parametrik kurma", set_material: "malzeme", get_mass_properties: "kütle",
};
const toolName = (n) => TOOL_TR[n] || n;

function addMsg(cls, text, html) {
  $("#welcome")?.remove();
  const d = document.createElement("div");
  d.className = "msg " + cls;
  if (html) d.innerHTML = html; else d.textContent = text;
  $("#messages").appendChild(d);
  const lv = NF.live.agent;  // çalışırken canlı kart hep en altta kalır
  if (lv && lv.active && d !== lv.el) $("#messages").appendChild(lv.el);
  $("#messages").scrollTop = 1e9;
  return d;
}
function setProgress(text) {
  if (!NF.busy || NF.photoActive) return;
  if (!NF.live.agent || !NF.live.agent.active) startLive();
  NF.live.agent.sub(text);
  $("#messages").scrollTop = 1e9;
}
function startLive() {
  NF.live.agent?.finish(true);
  const L = makeLive();
  NF.live.agent = L;
  $("#welcome")?.remove();
  $("#messages").appendChild(L.el);
  $("#messages").scrollTop = 1e9;
  return L;
}
function setBusy(v, ok = true) {
  NF.busy = v;
  $("#btn-send").classList.toggle("hidden", v);
  $("#btn-cancel").classList.toggle("hidden", !v);
  if (v && !NF.photoActive && !(NF.live.agent && NF.live.agent.active)) startLive();
  if (!v && NF.live.agent?.active) NF.live.agent.finish(ok);
}

// ---------------------------------------------------------------- olaylar
const PLAN_IC = { pending: "", running: "", done: "✓", fixing: "↻", failed: "✕" };
NF.on("hello", (ev) => {
  NF.log("Backend v" + ev.version + " bağlı");
  if (!window._restored && ev.history?.length) {
    window._restored = true;
    ev.history.forEach((h) => {
      if (h.type === "user") addMsg("user", h.text);
      else if (h.type === "assistant") addMsg("assistant", "", md(h.text));
      else if (h.type === "tool_result" && h.ok && typeof fileOf(h.result) === "string") NF.dispatch({ ...h, _restore: true });
    });
  }
});
// Asistan metni için küçük Markdown: başlık, kalın, satır içi kod, madde (önce HTML kaçışı)
function md(text) {
  return esc(text)
    .replace(/^#{1,6}\s*(.+)$/gm, "<b>$1</b>")
    .replace(/\*\*(.+?)\*\*/g, "<b>$1</b>")
    .replace(/`([^`\n]+)`/g, "<code>$1</code>")
    .replace(/^(\s*)[-*]\s+/gm, "$1• ");
}
NF.on("assistant", (ev) => addMsg("assistant", "", md(ev.text)));
NF.on("tool", (ev) => { NF.log("→ " + ev.name + " " + JSON.stringify(ev.args)); });
NF.on("tool_result", (ev) => {
  const r = ev.result || {};
  if (!ev._restore) NF.log((ev.ok ? "✓ " : "✗ ") + ev.name + " " + JSON.stringify(r).slice(0, 400));
  if (!ev.ok) addMsg("tool fail", toolName(ev.name) + ": " + (r.error || "hata"));
  else if (outPaths(r).length) addMsg("tool ok", "", `${esc(toolName(ev.name))}: kaydedildi${outBox(r)}`);
  else if (typeof fileOf(r) === "string") addMsg("tool ok", "", `${esc(toolName(ev.name))}: ${fileLink(fileOf(r))}`);
});
NF.on("plan", (ev) => {
  planBox = addMsg("plan", "", "<b>Plan</b><ol>" + ev.steps.map((s) =>
    `<li data-st="${s.status}"><span class="ic">${PLAN_IC[s.status] || ""}</span>${esc(s.text)}</li>`).join("") + "</ol>");
});
NF.on("plan_step", (ev) => {
  const li = planBox && planBox.querySelectorAll("li")[ev.index];
  if (li) { li.dataset.st = ev.status; li.querySelector(".ic").textContent = PLAN_IC[ev.status] || ""; }
});
NF.on("pending_code", (ev) => showCodeApproval(ev.code, ev.language));
NF.on("approval", (ev) => { if (!(ev.kind === "dims" && NF.photoActive)) showApproval(ev, $("#messages")); });
NF.on("screenshot", (ev) => addMsg("sys", "", `<img src="data:image/png;base64,${ev.png_base64}">`));
NF.on("geometry", (ev) => { NF.log("görsel okuma: " + JSON.stringify(ev.json).slice(0, 2000)); setProgress("Çizim okundu, parça kuruluyor…"); });
NF.on("log", (ev) => { NF.log(ev.text); });
NF.on("llm", (ev) => NF.log(`model ${ev.phase}: ${ev.role} ${ev.where} ${ev.model || ""}${ev.seconds != null ? " " + ev.seconds + " sn" : ""}`));
NF.on("error", (ev) => { addMsg("err", ev.text); NF.log("HATA: " + ev.text); setBusy(false, false); });
NF.on("done", () => setBusy(false));
NF.on("status", (ev) => {
  const s = ev.status;
  if (s.hardware?.warnings?.length && !window._hwWarned) { window._hwWarned = true; s.hardware.warnings.forEach((w) => addMsg("err", w)); }
  if (NF.busy && !s.agent_busy) setBusy(false);
});

// ---------------------------------------------------------------- ek dosya
const isCad = (f) => /\.(step|stp|igs|iges|x_t|x_b)$/i.test(f.name || "");
const isMacro = (f) => /\.(swp|swb|bas)$/i.test(f.name || "");
function attach(f) {
  if (!f) return;
  if (isPdf(f)) { showTab("photo"); $("#file").value = ""; return photoSet(f); }  // sayfa seçimi Resim sekmesinde
  attached = f;
  $("#attach-name").textContent = f.name || "görsel";
  $("#attach-chip").classList.remove("hidden");
  $("#chat-input").placeholder = isCad(f) ? "İsteğe bağlı not…" : "Not ekle (ör. kalınlık 8 mm) ya da direkt gönder";
  $("#chat-input").focus();
}
function clearAttach() {
  attached = null; $("#file").value = "";
  $("#attach-chip").classList.add("hidden");
  $("#chat-input").placeholder = "İsteğini yaz…";
}
$("#file").onchange = (e) => attach(e.target.files[0]);
$("#attach-x").onclick = clearAttach;
const dz = $("#drop-zone");
["dragover", "dragenter"].forEach((t) => dz.addEventListener(t, (e) => { e.preventDefault(); dz.classList.add("over"); }));
["dragleave", "drop"].forEach((t) => dz.addEventListener(t, (e) => { e.preventDefault(); dz.classList.remove("over"); }));
dz.addEventListener("drop", (e) => attach(e.dataTransfer.files[0]));
document.addEventListener("paste", (e) => {
  if ($("#view-agent").classList.contains("hidden")) return;
  const it = [...(e.clipboardData?.items || [])].find((i) => i.type.startsWith("image/"));
  if (it) attach(it.getAsFile());
});

// ---------------------------------------------------------------- gönder
async function sendChat(text) {
  if (NF.busy) return;
  setBusy(true);
  let r;
  if (attached) {
    const f = attached; clearAttach();
    const fd = new FormData();
    fd.append("file", f, f.name || "image.png");
    if (isMacro(f)) {
      addMsg("user", f.name + " makrosunu çalıştır");
      r = await api("/api/macro/run", { method: "POST", body: fd }).catch(failed);
    } else if (isCad(f)) {
      addMsg("user", f.name + (text ? "\n" + text : ""));
      fd.append("note", text || "");
      r = await api("/api/import", { method: "POST", body: fd }).catch(failed);
    } else {
      addMsg("user", "", `<img src="${URL.createObjectURL(f)}">` + esc(text));
      fd.append("hint", text);
      lastRequest = "Görseldeki parça " + text;
      r = await api("/api/photo", { method: "POST", body: fd }).catch(failed);
    }
  } else {
    lastRequest = text;
    addMsg("user", text);
    r = await post("/api/chat", { message: text }).catch(failed);
  }
  if (!r.ok) { addMsg("err", r.error || "Gönderilemedi"); setBusy(false, false); }
  else setProgress("Çalışıyor…");
}
$("#chat-form").onsubmit = (e) => {
  e.preventDefault();
  const text = $("#chat-input").value.trim();
  if (!text && !attached) return;
  $("#chat-input").value = ""; autoGrow();
  sendChat(text);
};
function autoGrow() { const t = $("#chat-input"); t.style.height = "auto"; t.style.height = Math.min(t.scrollHeight, 160) + "px"; }
$("#chat-input").addEventListener("input", autoGrow);
$("#chat-input").addEventListener("keydown", (e) => {
  if (e.key === "Enter" && !e.shiftKey) { e.preventDefault(); $("#chat-form").requestSubmit(); }
});
$("#btn-cancel").onclick = () => post("/api/cancel");

// ---------------------------------------------------------------- hızlı komut şablonları
async function loadTemplates() {
  const box = $("#templates"); if (!box) return;
  const data = await fetch("data/prompt_templates.json").then((r) => r.json()).catch(() => []);
  box.innerHTML = data.map((g) => `<div class="tpl-group"><h4>${esc(g.group)}</h4>` +
    g.items.map((t) => `<button class="tpl">${esc(t)}</button>`).join("") + "</div>").join("");
  $$(".tpl", box).forEach((b) => b.onclick = () => { $("#chat-input").value = b.textContent; autoGrow(); $("#chat-input").focus(); });
}

// ---------------------------------------------------------------- derin düşünme
async function loadDeep() {
  const r = await api("/api/agent/settings").catch(() => null);
  if (r) $("#btn-deep").classList.toggle("on", !!r.deep_thinking);
}
$("#btn-deep").onclick = async () => {
  const on = !$("#btn-deep").classList.contains("on");
  const r = await post("/api/agent/settings", { deep_thinking: on }).catch(() => null);
  if (r) {
    $("#btn-deep").classList.toggle("on", !!r.deep_thinking);
    addMsg("sys", r.deep_thinking ? "Derin düşünme açık: daha dikkatli, biraz daha yavaş." : "Derin düşünme kapalı: hızlı mod.");
  }
};

// ---------------------------------------------------------------- onaylar
function showCodeApproval(code, language) {
  modal("Kod onayı",
    `<p class="muted">Standart araçlarla yapılamayan bir adım için kod çalıştırılmak isteniyor. İnceleyip onaylayın.</p>
     <textarea id="dyn-code" rows="12" class="code">${esc(code)}</textarea>`,
    [["Çalıştır", async () => {
      const r = await post("/api/tool/execute_dynamic_api_code", { args: { code: $("#dyn-code").value, language } });
      addMsg(r.ok ? "tool ok" : "tool fail", (r.ok ? "Kod çalıştı " : "") + (r.stdout || r.result || r.error || ""));
    }]]);
}
const prettyPath = (p) => String(p).replace(/\[(\d+)\]/g, (_, i) => " " + (+i + 1)).replace(/\./g, " › ");
function showApproval(ev, container) {
  const id = ev.pending_approval_id, p = ev.preview || {};
  let body = "";
  if (ev.kind === "code") body = `<textarea class="code" rows="10">${esc(p)}</textarea>`;
  else if (ev.kind === "dims") body = `<table class="grid"><tr><th>Ölçü</th><th>Değer</th></tr>` +
      (p.rows || []).map((r, i) => `<tr><td>${esc(r.label || prettyPath(r.path))}</td><td><input data-i="${i}" value="${esc(r.value)}"></td></tr>`).join("") +
      `</table>` + ((p.notes || []).length ? `<p class="muted">${p.notes.map(esc).join("<br>")}</p>` : "");
  else body = `<ul class="files">${(p.files || []).map((f) => `<li>${esc(f)}</li>`).join("")}</ul>
      <p class="muted">Hedef: ${esc(p.output_dir || "")}${p.name_pattern ? " · ad şablonu: " + esc(p.name_pattern) : ""}</p>`;
  const ok = ev.kind === "dims" ? "Modeli oluştur" : ev.kind === "code" ? "Çalıştır" : "Onayla";
  const card = document.createElement("div");
  card.className = "msg approval";
  card.innerHTML = `<b>${esc(ev.title)}</b>${body}<div class="row left act"><button class="primary">${ok}</button><button class="ghost">İptal</button></div>`;
  container.appendChild(card);
  container.scrollTop = 1e9;
  const [bOk, bNo] = $$(".act button", card);
  const resolve = (approve, payload) => {
    $$("button", card).forEach((b) => b.disabled = true);
    post("/api/approval/" + id, { approve, payload }).then((r) => {
      $(".act", card).innerHTML = r.ok ? (approve ? "Çalışıyor…" : "İptal edildi") : esc(r.error || "hata");
      if (approve && r.ok) {
        if (container !== $("#messages")) {  // Resim sekmesi: kurulum için yeni canlı kart
          NF.live.photo = makeLive(); NF.live.photo.title("SolidWorks'te kuruluyor…");
          container.appendChild(NF.live.photo.el);
        }
        setBusy(true); setProgress("Onaylanan işlem çalışıyor…");
      }
    });
  };
  bOk.onclick = () => {
    let payload = null;
    if (ev.kind === "code") payload = { code: $("textarea", card).value };
    if (ev.kind === "dims") payload = { rows: $$("input[data-i]", card).map((inp) => ({ path: p.rows[+inp.dataset.i].path, value: inp.value })) };
    resolve(true, payload);
  };
  bNo.onclick = () => resolve(false);
  (container === $("#messages") ? NF.live.agent : NF.live.photo)?.finish(true, "Onayını bekliyor");
  setBusy(false);
  return card;
}

// ---------------------------------------------------------------- üst çubuk ve menü
$("#btn-undo").onclick = async () => {
  const r = await post("/api/undo");
  toast(r.ok ? "Son işlem geri alındı" : esc(r.error), r.ok ? "" : "err");
};
$("#btn-menu").onclick = (e) => { e.stopPropagation(); $("#menu").classList.toggle("hidden"); };
document.addEventListener("click", () => $("#menu").classList.add("hidden"));
$("#menu").onclick = async (e) => {
  const act = e.target.dataset.act;
  if (act === "health") {
    showTab("agent");
    const r = await api("/api/health/model");
    if (!r.ok) return addMsg("err", r.error || "Rapor alınamadı");
    if (!r.title) return addMsg("sys", "Açık belge yok.");
    addMsg("assistant", "", `<b>Sağlık raporu: ${esc(r.title)}</b><ul class="health">` +
      r.items.map((i) => `<li class="${i.level}">${esc(i.text)}</li>`).join("") + "</ul>");
  } else if (act === "verify") {
    showTab("agent");
    addMsg("sys", "Görsel doğrulama…");
    const r = await post("/api/verify", { message: lastRequest || "Model düzgün görünüyor mu?" });
    if (!r.ok) return addMsg("err", r.error || "Doğrulama başarısız");
    const v = r.verdict || {};
    addMsg("assistant", "", `<b>${v.match === false ? "Uyumsuzluk var" : "Doğrulandı"}</b> ${esc(v.description || "")}` +
      (v.issues?.length ? "<br>• " + v.issues.map(esc).join("<br>• ") : "") + `<img src="data:image/png;base64,${r.png_base64}">`);
  } else if (act === "clear") {
    if (NF.busy) return;
    const r = await api("/api/history", { method: "DELETE" }).catch(failed);
    if (!r.ok) return toast(esc(r.error || "Silinemedi"), "err");
    location.reload();
  } else if (act === "log") {
    modal("İşlem kaydı", `<pre class="code">${esc(NF.logLines.slice(-300).join("\n"))}</pre>`);
  }
};

// ---------------------------------------------------------------- hangi model çalışıyor
async function loadSource() {
  const r = await api("/api/ai_source").catch(() => null);
  const b = $("#ai-src");
  if (!r || !r.ok || !b) return;
  const short = (m) => String(m || "").split("/").pop();
  const cloudName = r.provider === "antigravity" ? "Antigravity" : (r.provider_name || "bulut").split(" (")[0];
  let t;
  if (r.mode === "local" || !r.available) t = `Yerel: ${short(r.local.coder) || "LM Studio"}`;
  else if (r.mode === "cloud") t = `${cloudName}: ${short(r.fast)} · zor işler ${short(r.smart)}`;
  else t = `Otomatik: basit işler yerel (${short(r.local.coder) || "LM Studio"}), zor işler ${cloudName} (${short(r.smart)})`;
  b.textContent = "Model · " + t;
  // Resim sekmesi: resmi hangi model okuyacak (Antigravity resim almaz, o zaman yerel görsel model)
  const w = $("#photo-who");
  if (w) {
    const cloudReads = r.available && r.mode !== "local";
    w.textContent = "Resmi okuyacak model: " + (cloudReads ? `${cloudName} · ${short(r.smart)}` : `yerel · ${short(r.local.vision) || "LM Studio görsel model"}`);
  }
}
$("#ai-src").onclick = () => $("#btn-settings")?.click();
setInterval(loadSource, 30000);
NF.on("ws_open", loadSource);
NF.on("done", loadSource);

loadTemplates();
loadDeep();
loadSource();
