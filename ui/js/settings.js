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
    const showUrl = () => $("#cl-url-row").classList.toggle("hidden", sel.value !== "custom");
    sel.onchange = showUrl; showUrl();
    $("#cl-key").placeholder = c.has_key ? "kayıtlı (değiştirmek için yenisini yaz)" : "API anahtarı";
    const u = c.usage || {};
    $("#cl-usage").textContent = (u.calls ? `Bulut kullanımı: ${u.calls} çağrı, ${u.input_tokens} giriş + ${u.output_tokens} çıkış token` : "")
      + ((c.exhausted || []).length ? ` · Kotası dolu: ${c.exhausted.join(", ")}` : "");
    modeHint(c.mode, c.has_key);
    if (c.has_key) loadCloudModels();
  }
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
