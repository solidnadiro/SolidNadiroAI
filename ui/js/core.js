// SolidNadiro AI - ortak çekirdek: API, WebSocket olay yolu, sekmeler, modal, bildirim
const $ = (s, root = document) => root.querySelector(s);
const $$ = (s, root = document) => [...root.querySelectorAll(s)];
const API = location.origin.startsWith("http") ? location.origin : "http://127.0.0.1:8765";
const esc = (s) => String(s ?? "").replace(/[&<>"]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]));

async function api(path, opts = {}) {
  const json = opts.body && !(opts.body instanceof FormData);
  const r = await fetch(API + path, {
    ...opts,
    headers: json ? { "Content-Type": "application/json" } : {},
    body: json ? JSON.stringify(opts.body) : opts.body,
  });
  return r.json();
}
const post = (path, body) => api(path, { method: "POST", body: body ?? {} });
const failed = (e) => ({ ok: false, error: String(e) });

// ---------------------------------------------------------------- olay yolu
const NF = { listeners: {}, busy: false, photoActive: false, logLines: [] };
NF.on = (type, fn) => (NF.listeners[type] ||= []).push(fn);
NF.dispatch = (ev) => {
  (NF.listeners[ev.type] || []).forEach((fn) => fn(ev));
  (NF.listeners["*"] || []).forEach((fn) => fn(ev));
};
NF.log = (text) => {
  NF.logLines.push(new Date().toLocaleTimeString() + "  " + text);
  if (NF.logLines.length > 500) NF.logLines.shift();
};

let ws;
function connect() {
  ws = new WebSocket(API.replace(/^http/, "ws") + "/ws");
  const dot = (c) => { const d = $("#st-ws"); if (d) d.className = "dot " + c; };
  ws.onopen = () => { dot("ok"); NF.dispatch({ type: "ws_open" }); };
  ws.onclose = () => { dot("err"); setTimeout(connect, 2000); };
  ws.onmessage = (m) => { try { NF.dispatch(JSON.parse(m.data)); } catch (e) { /* pong */ } };
}
setInterval(() => ws && ws.readyState === 1 && ws.send("ping"), 20000);

// ---------------------------------------------------------------- dosya bağlantıları (Gezgin'de aç)
const fileOf = (r) => r && (r.merged_pdf || r.file || r.output_dir || r.path || r.report || (r.files && r.files[0]));
const fileLink = (f) => `<a href="#" data-open="${esc(f)}">${esc(String(f).split(/[\\/]/).pop() || f)}</a>`;
document.addEventListener("click", async (e) => {
  const a = e.target.closest("[data-open],[data-open-file]");
  if (!a) return;
  e.preventDefault();
  const file = a.dataset.openFile;
  const r = await post("/api/open", file ? { path: file, mode: "file" } : { path: a.dataset.open }).catch(() => null);
  if (r && !r.ok && typeof toast === "function") toast(esc(r.error || "Açılamadı"), "err");
});

// Araç sonucundaki kayıt yolları: tam yol + "Dosyayı aç" / "Klasörü aç". Girdi dosyaları (kaynak model) gösterilmez.
const OUT_SKIP = new Set(["source", "input", "doc", "model", "src", "template", "folder", "files_in", "inputs", "image", "images"]);
const OUT_FIRST = ["merged_pdf", "pdf", "file", "drawing", "report", "step", "dxf", "xlsx", "out", "output", "path", "files", "out_dir", "output_dir"];
function outPaths(r) {
  const seen = new Set(), out = [];
  const isPath = (s) => typeof s === "string" && /^[A-Za-z]:[\\/]|^\\\\/.test(s) && s.length < 400 && !/\n/.test(s);
  const walk = (v, depth) => {
    if (out.length >= 30 || depth > 3 || v == null) return;
    if (isPath(v)) { const k = v.toLowerCase(); if (!seen.has(k)) { seen.add(k); out.push(v); } return; }
    if (Array.isArray(v)) { v.forEach((x) => walk(x, depth + 1)); return; }
    if (typeof v === "object") {
      const keys = Object.keys(v).filter((k) => !OUT_SKIP.has(k));
      keys.sort((a, b) => (OUT_FIRST.indexOf(a) + 1 || 99) - (OUT_FIRST.indexOf(b) + 1 || 99));
      keys.forEach((k) => walk(v[k], depth + 1));
    }
  };
  walk(r, 0);
  return out;
}
function outBox(r, max = 4) {
  const ps = outPaths(r);
  if (!ps.length) return "";
  const row = (p) => {
    const isFile = /\.[A-Za-z0-9_]{1,5}$/.test(p);
    return `<div class="outp"><code title="${esc(p)}">${esc(p)}</code>`
      + (isFile ? `<button class="ghost xs" data-open-file="${esc(p)}">Dosyayı aç</button>` : "")
      + `<button class="ghost xs" data-open="${esc(p)}">Klasörü aç</button></div>`;
  };
  return `<div class="outbox">${ps.slice(0, max).map(row).join("")}`
    + (ps.length > max ? `<small class="muted">+${ps.length - max} dosya daha, aynı yerde</small>` : "") + `</div>`;
}

// ---------------------------------------------------------------- araç pencereleri (ui/tool.html)
// Eklenti (yeni sürüm) window.open'ı SolidWorks'ün üstünde ayrı pencere yapar; tarayıcıda açılır pencere olur.
// Eski eklentide ayrı pencere yoksa araç panelin içinde tam boy açılır.
function openToolWindow(id) {
  const url = API + "/ui/tool.html?t=" + encodeURIComponent(id);
  if ((window.NF_HOST && window.NF_HOST.toolWindows) || !(window.chrome && window.chrome.webview)) {
    window.open(url, "nf_" + id, "width=1040,height=760");
    return;
  }
  let ov = $("#tool-overlay");
  if (!ov) {
    ov = document.createElement("div");
    ov.id = "tool-overlay";
    ov.innerHTML = `<iframe title="Araç"></iframe>`;
    document.body.appendChild(ov);
    window.addEventListener("message", (e) => { if (e.data === "nf-close-tool") ov.classList.add("hidden"); });
  }
  $("iframe", ov).src = url + "&embedded=1";
  ov.classList.remove("hidden");
}

// ---------------------------------------------------------------- sekmeler
const TAB_INIT = {};
function showTab(t) {
  $$(".tab").forEach((b) => b.classList.toggle("on", b.dataset.tab === t));
  $$(".view").forEach((v) => v.classList.toggle("hidden", v.id !== "view-" + t));
  if (TAB_INIT[t]) TAB_INIT[t]();
  localStorage.setItem("nf.tab", t);
}
$$(".tab").forEach((b) => b.onclick = () => showTab(b.dataset.tab));

// ---------------------------------------------------------------- modal + bildirim
function modal(title, html, actions = []) {
  $("#modal-title").textContent = title;
  $("#modal-content").innerHTML = html; $("#modal-content").classList.remove("wide");
  const box = $("#modal-actions"); box.innerHTML = "";
  actions.forEach(([label, fn]) => {
    const b = document.createElement("button"); b.className = "primary"; b.textContent = label;
    b.onclick = () => { $("#modal").classList.add("hidden"); fn(); };
    box.appendChild(b);
  });
  const close = document.createElement("button"); close.className = "ghost"; close.textContent = "Kapat";
  close.onclick = () => $("#modal").classList.add("hidden");
  box.appendChild(close);
  $("#modal").classList.remove("hidden");
}
function toast(html, kind = "") {
  const t = document.createElement("div");
  t.className = "toast " + kind; t.innerHTML = html;
  $("#toasts").appendChild(t);
  setTimeout(() => t.classList.add("out"), 5000);
  setTimeout(() => t.remove(), 5600);
}

// ---------------------------------------------------------------- durum noktaları
NF.status = null;
async function refreshStatus() {
  try {
    const s = await api("/api/status");
    NF.status = s;
    $("#st-lm").className = "dot " + (s.lmstudio.server ? "ok" : "err");
    $("#st-sw").className = "dot " + (s.solidworks.connected ? "ok" : "warn");
    $("#st-sw").title = "SolidWorks: " + (s.solidworks.connected ? (s.solidworks.active_doc || "bağlı") : s.solidworks.error);
    $("#st-lm").title = "LM Studio: " + ((s.lmstudio.loaded || []).join(", ") || (s.lmstudio.server ? "hazır" : "kapalı"));
    NF.dispatch({ type: "status", status: s });
  } catch (e) { $("#st-lm").className = "dot err"; }
}

// ---------------------------------------------------------------- JSON şemadan form (araç kartları, beceriler)
const FIELD_TR = {
  scope: "Kapsam", folder: "Klasör", recursive: "Alt klasörler dahil", output_dir: "Çıktı klasörü",
  name_pattern: "Dosya adı şablonu", naming_pattern: "Dosya adı şablonu", formats: "Biçimler", sheet: "Kâğıt",
  export_pdf: "PDF de al", merge_pdf: "PDF'leri tek dosyada birleştir", skip_existing: "Var olanları atla",
  properties: "Özellikler (her satır Ad=Değer)", material: "Malzeme", prefix: "Ön ek", suffix: "Son ek",
  include_drawings: "Teknik resimleri de kopyala", flat: "Düz aç", action: "İşlem", file: "Excel dosyası",
  config_name: "Konfigürasyon", color: "Renk", component: "Bileşen", database: "Malzeme veritabanı",
  path: "Dosya", folders: "Aranacak klasörler", files: "Eklenecek dosyalar", qty: "Adet", spacing_mm: "Aralık (mm)",
  config: "Konfigürasyon", skill_id: "Görev", params: "Görev ayarları", save: "Kaydet",
};
const ENUM_TR = { active: "Etkin belge", assembly: "Etkin montaj + parçaları", folder: "Klasör",
  export: "Excel'e aktar", import: "Excel'den geri yaz" };
// Alanın ne işe yaradığı (formda altında küçük yazı)
const FIELD_HELP = {
  scope: "Hangi dosyalar işlensin: SolidWorks'te açık belge, açık montaj ve tüm parçaları ya da bir klasördeki dosyalar.",
  folder: "İşlenecek SolidWorks dosyalarının bulunduğu klasör.",
  output_dir: "Oluşan dosyaların kaydedileceği klasör. Boş bırakırsanız SolidNadiro'nun output klasörüne kaydedilir.",
  name_pattern: "Dosya adları: {name} dosya adı, {config} konfigürasyon, {material} malzeme, {thickness} sac kalınlığı, {qty} adet.",
  naming_pattern: "Dosya adları: {name} dosya adı, {config} konfigürasyon, {material} malzeme, {length} boy, {qty} adet.",
  formats: "Örn. step, iges, stl, pdf, dxf, dwg, x_t (virgülle ayırın).",
  skip_existing: "Aynı adlı çıktı zaten varsa yeniden üretilmez.",
  material: "SOLIDWORKS malzeme kütüphanesindeki ad (listeden seçin ya da yazın).",
  prefix: "Kopyalanan dosya adlarının başına eklenir.", suffix: "Kopyalanan dosya adlarının sonuna eklenir.",
  file: "Excel'den geri yazarken: daha önce aktarıp düzenlediğiniz Excel dosyası.",
  config_name: "Boş: etkin konfigürasyon.", config: "Boş: varsayılan konfigürasyon.",
  path: "Boş bırakırsanız SolidWorks'te açık olan belge kullanılır.",
  folders: "Bu dosyayı kullanan montaj ve resimler bu klasörlerde aranır.",
  files: "Montaja eklenecek parça/montaj dosyaları; yanlarında adet ve aralıkla yan yana dizilir.",
  sheet: "Teknik resim kâğıt boyutu (A4, A3, A2...).",
};
const FOLDER_KEYS = new Set(["output_dir", "folder", "out_dir", "target_dir"]);
const FILE_KEYS = new Set(["file", "path", "file_path", "excel", "template"]);
const MULTI_KEYS = { folders: "folder", files: "files" };  // liste alanı: seçilen her yol eklenir
const MATERIALS = ["AISI 304", "AISI 316", "AISI 1020", "AISI 1045", "S235JR", "S355JR", "6061 Alaşımı", "6063-T6",
  "Pirinç", "Bakır", "Dökme Demir", "ABS", "Naylon 6/10", "PE Yüksek Yoğunluk"];
// "Seç..." düğmesi: Windows klasör/dosya penceresi, seçilen yol alana yazılır
document.addEventListener("click", async (e) => {
  const b = e.target.closest(".pick-btn");
  if (!b) return;
  e.preventDefault();
  const inp = b.parentElement.querySelector("input");
  const kind = b.dataset.kind, multi = b.dataset.multi === "1";
  b.disabled = true;
  const r = await post("/api/pick", { kind, ext: b.dataset.ext || "", title: kind === "folder" ? "Klasör seç" : "Dosya seç",
    initial: multi ? "" : inp.value || "" }).catch(() => null);
  b.disabled = false;
  const list = r && r.ok ? [].concat(r.paths || []).filter(Boolean) : [];
  if (list.length) {
    inp.value = multi ? [...inp.value.split(";").map((x) => x.trim()).filter(Boolean), ...list].join("; ") : list[0];
    inp.dispatchEvent(new Event("change"));
  }
  else if (r && !r.ok) toast(esc(r.error || "Seçilemedi"), "err");
});

function formHtml(params, values = {}) {
  return Object.entries(params).map(([k, s]) => {
    const v = values[k] ?? s.default ?? "";
    const help = FIELD_HELP[k] ? `<span class="field-help">${esc(FIELD_HELP[k])}</span>` : "";
    return fieldHtml(k, s, v).replace(/<\/label>$/, help + "</label>");
  }).join("");
}
function fieldHtml(k, s, v) {
  {
    const label = esc(FIELD_TR[k] || k);
    if (MULTI_KEYS[k]) {
      return `<label>${label}<span class="pick-row"><input data-f="${k}" value="${esc(Array.isArray(v) ? v.join("; ") : v)}"
        placeholder="Seç… ile ekleyin"><button type="button" class="ghost pick-btn" data-kind="${MULTI_KEYS[k]}" data-multi="1">Ekle…</button></span></label>`;
    }
    if ((FOLDER_KEYS.has(k) || FILE_KEYS.has(k)) && s.type !== "boolean" && !s.enum) {
      const kind = FOLDER_KEYS.has(k) ? "folder" : "file";
      const ph = k === "output_dir" ? "Boş: SolidNadiro output klasörü" : k === "path" ? "Boş: SolidWorks'te açık belge"
        : k === "file" ? "Excel dosyası seçin" : kind === "folder" ? "Klasör seçin" : "Dosya seçin";
      const ext = k === "file" ? ' data-ext=".xlsx"' : "";
      return `<label>${label}<span class="pick-row"><input data-f="${k}" value="${esc(v)}" placeholder="${ph}">
        <button type="button" class="ghost pick-btn" data-kind="${kind}"${ext}>Seç…</button></span></label>`;
    }
    if (k === "material" && !s.enum) return `<label>${label}<input data-f="${k}" list="mat-list" value="${esc(v)}">
      <datalist id="mat-list">${MATERIALS.map((x) => `<option value="${esc(x)}">`).join("")}</datalist></label>`;
    if (s.type === "boolean") return `<label class="chk"><input type="checkbox" data-f="${k}" ${v ? "checked" : ""}> ${label}</label>`;
    if (s.enum) return `<label>${label}<select data-f="${k}">${s.enum.map((o) =>
      `<option value="${esc(o)}" ${o === v ? "selected" : ""}>${esc(ENUM_TR[o] || o)}</option>`).join("")}</select></label>`;
    if (s.type === "object") {
      const txt = typeof v === "object" ? Object.entries(v).map(([a, b]) => `${a}=${b}`).join("\n") : v;
      return `<label>${label}<textarea data-f="${k}" data-t="object" rows="3">${esc(txt)}</textarea></label>`;
    }
    if (s.type === "array") return `<label>${label} <span class="hint">virgülle ayır</span>
      <input data-f="${k}" value="${esc(Array.isArray(v) ? v.join("; ") : v)}"></label>`;
    const num = s.type === "number" || s.type === "integer";
    return `<label>${label}<input data-f="${k}" ${num ? 'type="number" step="any" data-t="number"' : ""} value="${esc(v)}"></label>`;
  }
}
// Kapsam "klasör" değilse klasör alanlarını gizle (form sade kalsın)
function syncScope(root) {
  const scope = $('[data-f="scope"]', root);
  if (!scope) return;
  const show = () => ["folder", "recursive"].forEach((k) => {
    const el = $(`[data-f="${k}"]`, root);
    if (el) el.closest("label").classList.toggle("hidden", scope.value !== "folder");
  });
  scope.addEventListener("change", show); show();
  const act = $('[data-f="action"]', root), file = $('[data-f="file"]', root);
  if (act && file) {  // Excel dosyası yalnız "geri yaz" işleminde gerekir
    const sync = () => file.closest("label").classList.toggle("hidden", act.value !== "import");
    act.addEventListener("change", sync); sync();
  }
}
function formValues(root) {
  const out = {};
  $$("[data-f]", root).forEach((el) => {
    const k = el.dataset.f, t = el.dataset.t;
    if (el.type === "checkbox") out[k] = el.checked;
    else if (t === "array") out[k] = el.value.split(",").map((x) => x.trim()).filter(Boolean);
    else if (t === "object") out[k] = Object.fromEntries(el.value.split("\n").map((l) => l.split("="))
      .filter((p) => p.length >= 2 && p[0].trim()).map(([a, ...b]) => [a.trim(), b.join("=").trim()]));
    else if (t === "number") { if (el.value !== "") out[k] = Number(el.value); }
    else if (el.value !== "") out[k] = el.value;
  });
  return out;
}

// ---------------------------------------------------------------- klavye kısayolları
// Ctrl+K: araç/dosya ara · Ctrl+1..5: sekmeler · Ctrl+J: toplu işlem merkezi · Esc: açık pencereyi kapat
(() => {
  const TABS = ["agent", "photo", "tools", "params", "render"];
  document.addEventListener("keydown", (e) => {
    if (e.key === "Escape") {
      const m = document.querySelector(".modal:not(.hidden) .modal-close, .modal:not(.hidden) [data-close]");
      if (m) { m.click(); return; }
    }
    if (!(e.ctrlKey || e.metaKey) || e.altKey) return;
    const k = e.key.toLowerCase();
    if (k === "k" || k === "j") {
      e.preventDefault();
      showTab("tools");
      setTimeout(() => {
        if (k === "k") { const s = document.getElementById("xp-search"); s && (s.focus(), s.select()); }
        else { const b = document.getElementById("xp-center-btn"); const c = document.getElementById("xp-center"); if (b && c && c.classList.contains("hidden")) b.click(); }
      }, 50);
      return;
    }
    const n = parseInt(e.key, 10);
    if (n >= 1 && n <= TABS.length) { e.preventDefault(); showTab(TABS[n - 1]); }
  });
})();
