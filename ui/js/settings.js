// Ayarlar paneli: yapay zekâ kaynağı (yerel / otomatik / bulut), yerel modeller, bulut sağlayıcısı.
// Hiçbir mod kilitli değil; kullanıcı her an değiştirebilir. Varsayılan: yerel.
$("#btn-settings").onclick = () => { $("#settings").classList.remove("hidden"); loadSettings(); };
$("#settings-close").onclick = () => $("#settings").classList.add("hidden");

async function loadSettings() {
  const [m, c] = await Promise.all([api("/api/models").catch(() => null), api("/api/cloud").catch(() => null)]);
  if (m) {
    for (const role of ["coder", "vision", "coder_big"]) {
      const sel = $("#sel-" + role); sel.innerHTML = role === "coder_big" ? `<option value="">— yok —</option>` : "";
      m.models.forEach((x) => {
        if ((x.arch || "").toLowerCase() === "clip" || (role === "vision" && !x.vision)) return;
        const o = new Option(`${x.key} · ${x.size_gb} GB`, x.key);
        o.selected = x.key === m.config[role]; sel.add(o);
      });
      const cur = m.config[role];
      if (cur && !m.models.some((x) => x.key === cur)) {  // ayarlı ama LM Studio'da indirilmemiş: silinmesin, belli olsun
        const o = new Option(`${cur} · LM Studio'da yok`, cur); o.selected = true; sel.add(o);
      }
    }
    $("#lm-none").classList.toggle("hidden", !!m.models.length);
  }
  if (c) {
    $$("input[name=ai-mode]").forEach((r) => r.checked = r.value === c.mode);
    const sel = $("#cl-provider"); sel.innerHTML = `<option value="">— seçilmedi —</option>`;
    Object.entries(c.providers).forEach(([k, v]) => { const o = new Option(v, k); o.selected = k === c.provider; sel.add(o); });
    $("#cl-fast").value = c.model_fast || ""; $("#cl-smart").value = c.model_smart || ""; $("#cl-url").value = c.base_url || "";
    $("#cl-fallback").value = c.fallback_models || "";
    const showUrl = () => {
      const ag = sel.value === "antigravity";
      $("#cl-url-row").classList.toggle("hidden", sel.value !== "custom");
      $("#cl-key-row").classList.toggle("hidden", ag);
      $("#ag-box").classList.toggle("hidden", !ag);
      $("#cl-list").textContent = ag ? "Hesabımdaki modelleri göster" : "Kullanılabilir modelleri göster";
      $("#cl-model-list").classList.add("hidden"); $("#cl-list-info").textContent = "";
      if (ag) agStatus();
    };
    sel.onchange = showUrl; showUrl();
    $("#cl-key").placeholder = c.has_key ? "kayıtlı (değiştirmek için yenisini yaz)" : "API anahtarı";
    const u = c.usage || {};
    $("#cl-usage").textContent = (u.calls ? `Bulut kullanımı: ${u.calls} çağrı, ${u.input_tokens} giriş + ${u.output_tokens} çıkış token` : "")
      + ((c.exhausted || []).length ? ` · Kotası dolu: ${c.exhausted.join(", ")}` : "");
    modeHint(c.mode, c.has_key);
    if (c.has_key) loadCloudModels();
  }
  loadProfiles();
  api("/api/agent/settings").then((a) => { $("#rs-enabled").checked = a.web_research !== false; }).catch(() => null);
}
function modeHint(mode, hasKey) {
  const t = { local: "Her şey bu bilgisayarda, LM Studio modelleriyle çalışır.",
    auto: "Basit işler yerelde; zor işler (karmaşık resim, makine tasarımı) buluta gider.",
    cloud: "Tüm istekler bulut modeline gider." }[mode] || "";
  $("#mode-hint").textContent = t + (mode !== "local" && !hasKey ? " Bulut için aşağıya API anahtarı girin." : "");
}
async function loadCloudModels() {
  const r = await api("/api/cloud/models").catch(() => null);
  if (r?.ok) $("#cl-models").innerHTML = r.models.map((x) => `<option value="${esc(x)}">`).join("");
}
$$("input[name=ai-mode]").forEach((r) => r.onchange = async () => {
  const res = await post("/api/cloud", { mode: r.value });
  if (!res.ok) return toast(esc(res.error), "err");
  modeHint(res.mode, res.has_key);
  toast("Yapay zekâ kaynağı: " + $(`label[for=mode-${r.value}]`).textContent);
});
$("#btn-save-models").onclick = async () => {
  await post("/api/models", { coder: $("#sel-coder").value, vision: $("#sel-vision").value, coder_big: $("#sel-coder_big").value });
  toast("Yerel modeller kaydedildi");
};
$("#btn-unload").onclick = async () => { await post("/api/lmstudio/unload"); refreshStatus(); toast("Modeller bellekten boşaltıldı"); };
$("#cl-save").onclick = async () => {
  const body = { provider: $("#cl-provider").value, base_url: $("#cl-url").value,
    model_fast: $("#cl-fast").value, model_smart: $("#cl-smart").value, fallback_models: $("#cl-fallback").value };
  if ($("#cl-key").value) { body.api_key = $("#cl-key").value; body.model_fast = null; body.model_smart = null; }
  const r = await post("/api/cloud", body);
  if (!r.ok) return toast(esc(r.error), "err");
  $("#cl-key").value = "";
  toast(`Bulut ayarı kaydedildi (${esc(r.model_fast || "-")} / ${esc(r.model_smart || "-")})`);
  loadSettings();
};
$("#cl-probe").onclick = async () => {
  toast("Modeller deneniyor…");
  const r = await post("/api/cloud/probe");
  if (!r.ok) return toast("Tarama hatası: " + esc(r.error), "err");
  const st = Object.entries(r.results).map(([m, v]) => `${m}: ${v}`).join(" · ");
  toast(`Kullanılabilen: ${r.fallback_models.length} model. ${esc(st)}`);
  loadSettings();
};
$("#cl-test").onclick = async () => {
  const r = await post("/api/cloud/test");
  toast(r.ok ? `Bulut çalışıyor: ${esc(r.model)}, ${r.seconds} sn` : "Bulut hatası: " + esc(r.error), r.ok ? "" : "err");
};

// Arayüz dili: seçim kaydedilir, sayfa yeniden yüklenir
(() => {
  const r = $("#lang-" + LANG); if (r) r.checked = true;
  document.querySelectorAll('input[name="ui-lang"]').forEach((el) => el.onchange = () => {
    localStorage.setItem("nf.lang", el.value);
    post("/api/ui-lang", { lang: el.value }).catch(() => null).finally(() => location.reload());
  });
})();


// ---- Ajan başına LM Studio ayarları
const GPU_OPTS = [["", "LM Studio ayarı"], ["max", "Tamamı GPU"], ["0.75", "%75 GPU"], ["0.5", "%50 GPU"], ["off", "Yalnız CPU"]];
async function loadProfiles() {
  const [p, m] = await Promise.all([api("/api/lmstudio/profiles").catch(() => null), api("/api/models").catch(() => null)]);
  if (!p) return;
  const models = (m && m.models || []).filter((x) => (x.arch || "").toLowerCase() !== "clip");
  const loaded = p.loaded || [];
  $("#lm-profiles").innerHTML = p.agents.map((a) => {
    const o = a.own || {};
    const opts = [`<option value="">${a.model ? "Varsayılan: " + esc(a.model) : "— seçilmedi —"}</option>`]
      .concat(models.map((x) => `<option value="${esc(x.key)}"${x.key === o.model ? " selected" : ""}>${esc(x.key)} · ${x.size_gb} GB</option>`));
    const live = loaded.filter((l) => a.model && (l.key || "").split("@")[0] === a.model.split("@")[0]);
    return `<div class="lm-prof" data-role="${a.role}">
      <div class="lm-prof-h"><b>${esc(a.title)}</b>${live.length ? `<span class="muted"> · yüklü: ${live.map((l) => esc(l.identifier) + (l.context ? ` (${l.context} bağlam)` : "")).join(", ")}</span>` : ""}</div>
      <div class="lm-prof-grid">
        <label>Model <select data-k="model">${opts.join("")}</select></label>
        <label>Bağlam <input data-k="context_length" type="number" min="2048" step="1024" placeholder="LM Studio" value="${o.context_length ?? ""}"></label>
        <label>GPU <select data-k="gpu">${GPU_OPTS.map(([v, t]) => `<option value="${v}"${String(o.gpu ?? "") === v ? " selected" : ""}>${t}</option>`).join("")}</select></label>
        <label>Sıcaklık <input data-k="temperature" type="number" min="0" max="2" step="0.05" placeholder="program" value="${o.temperature ?? ""}"></label>
        <label>En fazla token <input data-k="max_tokens" type="number" min="256" step="256" placeholder="program" value="${o.max_tokens ?? ""}"></label>
        <label>Top P <input data-k="top_p" type="number" min="0" max="1" step="0.05" placeholder="LM Studio" value="${o.top_p ?? ""}"></label>
      </div>
      <div class="row left"><button class="ghost sm lm-prof-save">Bu ajanı kaydet</button></div>
    </div>`;
  }).join("") || `<p class="muted">LM Studio'ya ulaşılamadı.</p>`;
  $$("#lm-profiles .lm-prof-save").forEach((b) => b.onclick = async () => {
    const box = b.closest(".lm-prof"), body = {};
    $$("[data-k]", box).forEach((el) => { body[el.dataset.k] = el.value; });
    const r = await post("/api/lmstudio/profiles/" + box.dataset.role, body);
    toast(r.ok ? "Ajan ayarı kaydedildi" : esc(r.error), r.ok ? "" : "err");
    loadProfiles();
  });
}

// ---- Anahtarla kullanılabilir modeller (kaydetmeden)
let _clTimer = null;
async function listKeyModels(quiet = false) {
  const prov = $("#cl-provider").value;
  if (!prov) { if (!quiet) toast("Önce sağlayıcı seçin", "warn"); return; }
  $("#cl-list-info").textContent = "Modeller okunuyor…";
  const r = await post("/api/cloud/models_for_key", { provider: prov, api_key: $("#cl-key").value, base_url: $("#cl-url").value }).catch(() => null);
  if (!r || !r.ok) {
    $("#cl-list-info").textContent = r ? "Okunamadı: " + r.error : "Okunamadı";
    $("#cl-model-list").classList.add("hidden");
    return;
  }
  $("#cl-models").innerHTML = r.models.map((x) => `<option value="${esc(x.id)}">${esc(x.name || "")}</option>`).join("");
  $("#cl-list-info").textContent = `${r.models.length} model kullanılabilir. Birine tıklayıp hızlı ya da güçlü model yapın.`;
  const box = $("#cl-model-list");
  box.innerHTML = r.models.map((x) => `<div class="cl-m"><span title="${esc(x.id)}">${esc(x.name && x.name !== x.id ? x.name + " · " : "")}<code>${esc(x.id)}</code></span>
      <button class="ghost sm" data-set="fast" data-id="${esc(x.id)}">Hızlı</button><button class="ghost sm" data-set="smart" data-id="${esc(x.id)}">Güçlü</button></div>`).join("");
  box.classList.toggle("hidden", !r.models.length);
  $$("#cl-model-list button").forEach((b) => b.onclick = () => {
    $(b.dataset.set === "fast" ? "#cl-fast" : "#cl-smart").value = b.dataset.id;
    toast(`${b.dataset.set === "fast" ? "Hızlı" : "Güçlü"} model: ${esc(b.dataset.id)} (Kaydet'e basın)`);
  });
}
$("#cl-list").onclick = () => listKeyModels();
$("#cl-key").addEventListener("input", () => {
  clearTimeout(_clTimer);
  if ($("#cl-key").value.trim().length >= 20) _clTimer = setTimeout(() => listKeyModels(true), 900);
});

// ---- Google Antigravity
async function agStatus() {
  const s = await api("/api/antigravity").catch(() => null);
  if (!s) return;
  $("#ag-status").textContent = !s.installed ? s.note
    : s.signed_in ? `Bağlı · ${s.version} · ${s.models.length} model` : `Kurulu (${s.version}) ama oturum açılmamış.`;
  $("#ag-install").classList.toggle("hidden", !!s.installed);
  $("#ag-login").textContent = s.signed_in ? "Hesap değiştir" : "Oturum aç";
}
$("#ag-install").onclick = async () => { const r = await post("/api/antigravity/install"); toast(r.ok ? r.note : esc(r.error), r.ok ? "" : "err"); };
$("#ag-login").onclick = async () => { const r = await post("/api/antigravity/login"); toast(r.ok ? r.note : esc(r.error), r.ok ? "" : "err"); };
$("#ag-refresh").onclick = () => agStatus();

// ---- İnternet araştırması
$("#rs-enabled").onchange = async () => {
  await post("/api/agent/settings", { web_research: $("#rs-enabled").checked });
  toast($("#rs-enabled").checked ? "İnternet araştırması açık" : "İnternet araştırması kapalı");
};
