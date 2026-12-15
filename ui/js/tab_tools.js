// Araçlar sekmesi: kategorili, aranabilir kartlar + favoriler + becerilerim + iş listesi.
// Her kart, ajanın sohbetten çağırdığı aracın aynısını çalıştırır (/api/cards/run/{kart}).
let XP = null;
const favs = new Set(JSON.parse(localStorage.getItem("nf.favs") || "[]"));
const saveFavs = () => localStorage.setItem("nf.favs", JSON.stringify([...favs]));

TAB_INIT.tools = async () => {
  if (!XP) {
    const r = await api("/api/cards/catalog").catch(failed);
    if (!r.ok) { $("#xp-list").innerHTML = `<p class="muted">Araçlar yüklenemedi: ${esc(r.error)}</p>`; return; }
    XP = r;
  }
  renderCards();
  loadSkills();
};

const WIN_ICON = `<svg viewBox="0 0 24 24"><rect x="3" y="5" width="18" height="14" rx="2"/><path d="M3 9h18M14 13h4M14 16h2"/></svg>`;
function cardHtml(c) {
  if (c.window) return `<div class="card window" data-id="${esc(c.id)}">
    <div class="card-head"><div><b>${esc(c.title)}</b><p class="muted">${esc(c.desc)}</p>
      <span class="open-win">${WIN_ICON} Pencerede açılır</span></div>
      <button class="star ${favs.has(c.id) ? "on" : ""}" title="Favori">★</button></div></div>`;
  return `<div class="card" data-id="${esc(c.id)}">
    <div class="card-head"><div><b>${esc(c.title)}</b><p class="muted">${esc(c.desc)}</p></div>
      <button class="star ${favs.has(c.id) ? "on" : ""}" title="Favori">★</button></div>
    <div class="card-body hidden">${formHtml(c.params, c.defaults)}
      <div class="row left"><button class="primary run">Çalıştır</button></div></div></div>`;
}
function renderCards() {
  const q = $("#xp-search").value.trim().toLocaleLowerCase("tr");
  const match = (c) => !q || (c.title + " " + c.desc + " " + c.keywords).toLocaleLowerCase("tr").includes(q);
  const cards = XP.cards.filter(match);
  let html = "";
  const fav = cards.filter((c) => favs.has(c.id));
  if (fav.length) html += `<section><h4>Favoriler</h4>${fav.map(cardHtml).join("")}</section>`;
  XP.categories.forEach((cat) => {
    const list = cards.filter((c) => c.category === cat.id && !favs.has(c.id));
    if (list.length) html += `<section><h4>${esc(cat.title)}</h4>${list.map(cardHtml).join("")}</section>`;
  });
  $("#xp-list").innerHTML = html || `<p class="muted">"${esc(q)}" için araç yok.</p>`;
  $$("#xp-list .card").forEach(wireCard);
  $$("#xp-skills .card").forEach((el) => el.classList.toggle("hidden", !!q && !el.textContent.toLocaleLowerCase("tr").includes(q)));
}
function wireCard(el) {
  const c = XP.cards.find((x) => x.id === el.dataset.id);
  $(".star", el).onclick = () => { favs.has(c.id) ? favs.delete(c.id) : favs.add(c.id); saveFavs(); renderCards(); };
  if (c.window) {
    $(".card-head", el).onclick = (e) => { if (!e.target.closest(".star")) openToolWindow(c.window); };
    return;
  }
  syncScope($(".card-body", el));
  $(".card-head", el).onclick = (e) => {
    if (e.target.closest(".star")) return;
    $(".card-body", el).classList.toggle("hidden");
  };
  $(".run", el).onclick = async () => {
    const args = formValues($(".card-body", el));
    const r = await post("/api/cards/run/" + encodeURIComponent(c.id), { args }).catch(failed);
    if (!r.ok) toast(esc(r.error), "err");
  };
}
$("#xp-search").oninput = () => XP && renderCards();

// ---------------------------------------------------------------- iş listesi
const jobsSeen = {};
NF.on("job", (j) => {
  if (["render", "blender", "convert_window"].includes(j.source)) return;  // kendi ekranları gösterir
  jobsSeen[j.id] = j;
  const list = Object.values(jobsSeen).sort((a, b) => b.started - a.started).slice(0, 8);
  $("#xp-jobs").classList.toggle("hidden", !list.length);
  $("#xp-jobs-list").innerHTML = list.map((x) => {
    const r = x.result || {}, f = fileOf(r);
    const st = x.status === "running" ? `<span class="spin"></span>` : x.status === "done" ? `<span class="ok">✓</span>` : `<span class="bad">✕</span>`;
    const box = x.status === "done" ? outBox(r) : "";
    const detail = x.status === "failed" ? esc(r.error || "hata") : box ? "Kaydedildi" : typeof f === "string" ? fileLink(f) : x.status === "done" ? summarize(r) : "çalışıyor…";
    return `<li>${st}<div><b>${esc(x.title)}</b><span class="muted">${detail}${x.seconds ? " · " + x.seconds + " sn" : ""}</span>${box}</div></li>`;
  }).join("");
  if (j.status === "done") toast(`${esc(j.title)} bitti`);
  if (j.status === "failed") toast(`${esc(j.title)}: ${esc((j.result || {}).error || "hata")}`, "err");
});
function summarize(r) {
  const skip = new Set(["ok", "png_base64"]);
  const parts = Object.entries(r).filter(([k, v]) => !skip.has(k) && (typeof v !== "object" || v === null)).slice(0, 4);
  const lists = Object.entries(r).filter(([, v]) => Array.isArray(v)).map(([k, v]) => `${k}: ${v.length}`);
  return esc([...parts.map(([k, v]) => `${k}: ${v}`), ...lists].join(" · ") || "tamam");
}

// ---------------------------------------------------------------- becerilerim (kaydedilen iş akışları + klasöre toplu uygulama)
async function loadSkills() {
  const r = await api("/api/skills").catch(() => null);
  const box = $("#xp-skills");
  if (!r || !r.ok) { box.innerHTML = ""; return; }
  box.innerHTML = `<h4>Becerilerim <span class="muted">(sohbette başarıyla çalışan ve kaydettiğiniz akışlar)</span></h4>` +
    r.skills.map((s) => `<div class="card" data-id="${esc(s.id)}">
      <div class="card-head"><div><b>${esc(s.name)}</b><p class="muted">${esc(s.description || "")}${s.success_count ? ` · ${s.success_count}× kullanıldı` : ""}</p></div></div>
      <div class="card-body hidden">${formHtml((s.parameters || {}).properties || {})}
        <label>Klasöre toplu uygula <input data-b="folder" placeholder="D:\\Projeler\\..."></label>
        <label class="chk"><input type="checkbox" data-b="recursive"> alt klasörler dahil</label>
        <label class="chk"><input type="checkbox" data-b="save"> değişiklikleri kaydet</label>
        <div class="row left"><button class="primary" data-a="run">Etkin belgede çalıştır</button>
          <button class="ghost" data-a="batch">Klasöre uygula</button>
          <a class="ghost btnlink" href="${API}/api/skills/${encodeURIComponent(s.id)}/export">.py</a>
          ${s.seed ? "" : `<button class="ghost" data-a="del">Sil</button>`}</div></div></div>`).join("") +
    `<p class="muted">Klasör: ${esc(r.dir)}</p>`;
  $$(".card", box).forEach((el) => {
    $(".card-head", el).onclick = () => $(".card-body", el).classList.toggle("hidden");
    $$("button[data-a]", el).forEach((b) => b.onclick = async () => {
      const id = el.dataset.id, params = formValues($(".card-body", el));
      if (b.dataset.a === "run") {
        await post(`/api/skills/${encodeURIComponent(id)}/run`, { params });
        toast("Beceri çalışıyor, sonuç AI Ajan sekmesinde");
      } else if (b.dataset.a === "batch") {
        const folder = $('[data-b="folder"]', el).value.trim();
        if (!folder) return $('[data-b="folder"]', el).focus();
        if (!confirm(`"${folder}" klasöründeki dosyalarda bu beceri çalıştırılsın mı?`)) return;
        batchProgress({ index: 0, total: 1, file: "başlıyor…" });
        await post(`/api/skills/${encodeURIComponent(id)}/batch`, { params, folder,
          recursive: $('[data-b="recursive"]', el).checked, save: $('[data-b="save"]', el).checked });
      } else if (b.dataset.a === "del") {
        if (confirm("Beceri silinsin mi?")) { await api("/api/skills/" + encodeURIComponent(id), { method: "DELETE" }); loadSkills(); }
      }
    });
  });
}
function batchProgress(ev) {
  $("#batch-bar").classList.remove("hidden");
  $("#batch-fill").style.width = Math.round(100 * (ev.index || 0) / Math.max(1, ev.total)) + "%";
  $("#batch-text").textContent = `${ev.index}/${ev.total} ${ev.file || ""}`;
}
NF.on("batch_progress", batchProgress);
NF.on("batch_done", (ev) => {
  $("#batch-fill").style.width = "100%";
  $("#batch-text").innerHTML = `Bitti: ${ev.ok} başarılı, ${ev.failed} hatalı · ${fileLink(ev.report)}`;
});
$("#batch-stop").onclick = () => post("/api/cancel");

// ---------------------------------------------------------------- dosya arama (dizin)
const KIND_TR = { part: "Parça", assembly: "Montaj", drawing: "Resim", step: "STEP", dxf: "DXF", dwg: "DWG", pdf: "PDF" };
let fileTimer = null, fileSeq = 0;
function fileSearch() {
  clearTimeout(fileTimer);
  const q = $("#xp-search").value.trim();
  const box = $("#xp-files");
  if (q.length < 2) { box.innerHTML = ""; return; }
  fileTimer = setTimeout(async () => {
    const seq = ++fileSeq;
    const r = await api("/api/files/search?q=" + encodeURIComponent(q)).catch(() => null);
    if (!r || seq !== fileSeq) return;
    if (!r.indexed) {
      box.innerHTML = `<section><h4>Dosyalar</h4><p class="muted">Dosya araması için önce dizin oluşturulmalı.
        <button class="link" id="xp-idx">Dizini oluştur</button> · <button class="link" id="xp-roots">Klasörler</button></p></section>`;
    } else {
      const age = r.built ? new Date(r.built * 1000).toLocaleDateString("tr-TR") : "";
      box.innerHTML = `<section><h4>Dosyalar <span class="muted">${r.total} sonuç · dizin ${esc(age)} ·
        <button class="link" id="xp-idx">güncelle</button> · <button class="link" id="xp-idxp" title="Parça ve montajların özel özelliklerini ve malzemesini de dizinler (SolidWorks açık olmalı; yalnız değişen dosyalar okunur)">özellikleri de dizinle</button> · <button class="link" id="xp-roots">klasörler</button>
        ${r.props_indexed ? `· ${r.props_indexed} dosyanın özellikleri aranıyor (ör. <i>malzeme:aisi</i>)` : ""}</span></h4>
        ${r.items.slice(0, 12).map((f) => `<div class="file-hit" data-p="${esc(f.path)}">
          <span class="fk k-${f.kind}">${esc(KIND_TR[f.kind] || f.kind)}</span>
          <div><b>${esc(f.name)}</b><small class="muted">${esc(f.folder)}</small>${f.hit ? `<small class="fh-hit">${esc(f.hit)}</small>` : ""}</div>
          <button class="ghost sm fh-open" title="SolidWorks'te aç">Aç</button>
          <button class="ghost sm fh-show" title="Gezgin'de göster">Göster</button></div>`).join("") || `<p class="muted">Eşleşen dosya yok.</p>`}</section>`;
      $$(".file-hit", box).forEach((el) => {
        const go = (reveal) => async () => {
          const res = await post("/api/files/open", { path: el.dataset.p, reveal }).catch(failed);
          if (!res.ok) toast(esc(res.error || "açılamadı"), "err");
        };
        $(".fh-open", el).onclick = go(false);
        $(".fh-show", el).onclick = go(true);
      });
    }
    $("#xp-idx").onclick = async () => { await post("/api/files/index", {}).catch(failed); toast("Dosya dizini güncelleniyor…"); };
    if ($("#xp-idxp")) $("#xp-idxp").onclick = async () => { await post("/api/files/index", { props: true }).catch(failed); toast("Dosya dizini ve özellikler güncelleniyor… (ilk seferde uzun sürebilir)"); };
    $("#xp-roots").onclick = editRoots;
  }, 250);
}
async function editRoots() {
  const r = await api("/api/files/roots").catch(failed);
  modal("Aranacak klasörler", `<p class="muted">Bu klasörler ve alt klasörlerindeki SolidWorks, STEP, DXF ve PDF dosyaları dizine alınır. Her satıra bir klasör.</p>
    <textarea id="roots-ta" rows="6" style="width:100%">${esc((r.roots || []).join("\n"))}</textarea>`,
  [["Kaydet ve dizini güncelle", async () => {
    const roots = $("#roots-ta").value.split("\n").map((x) => x.trim()).filter(Boolean);
    const s = await post("/api/files/roots", { roots }).catch(failed);
    toast(`${(s.roots || []).length} klasör kaydedildi, dizin güncelleniyor…`);
    await post("/api/files/index", {}).catch(failed);
  }]]);
}
$("#xp-search").addEventListener("input", fileSearch);
NF.on("job", (j) => { if (j.source === "file_index" && j.status !== "running") { toast(`Dosya dizini hazır: ${(j.result || {}).files ?? 0} dosya`); fileSearch(); } });

// ---------------------------------------------------------------- toplu işlem merkezi (kalıcı geçmiş)
async function loadJobCenter() {
  const box = $("#xp-center");
  if (!box || box.classList.contains("hidden")) return;
  const r = await api("/api/jobs/history").catch(() => null);
  if (!r || !r.ok) return;
  const when = (t) => new Date(t * 1000).toLocaleString("tr-TR", { day: "2-digit", month: "2-digit", hour: "2-digit", minute: "2-digit" });
  const run = r.running.map((j) => `<li><span class="spin"></span><div><b>${esc(j.title)}</b>
      <span class="muted">${j.progress != null ? Math.round(j.progress * 100) + "% · " : ""}${esc(j.text || "çalışıyor")}</span></div>
      ${r.cancellable.includes(j.id) ? `<button class="ghost sm jc-cancel" data-id="${esc(j.id)}">Durdur</button>` : ""}</li>`).join("");
  const hist = r.history.slice(0, 40).map((h, i) => {
    const c = h.counts ? ` · ${h.counts.ok ?? 0} tamam${h.counts.error ? `, ${h.counts.error} hata` : ""}` : "";
    return `<li><span class="${h.status === "done" ? "ok" : "bad"}">${h.status === "done" ? "✓" : "✕"}</span>
      <div><b>${esc(h.title)}</b><span class="muted">${when(h.started)}${h.seconds ? " · " + h.seconds + " sn" : ""}${c}${h.error ? " · " + esc(h.error.slice(0, 80)) : ""}</span>
      ${h.report ? fileLink(h.report) : h.out_dir ? fileLink(h.out_dir) : ""}</div>
      ${h.can_rerun ? `<button class="ghost sm jc-rerun" data-i="${i}" title="Aynı dosya ve ayarlarla tekrar çalıştır">Tekrar</button>` : ""}</li>`;
  }).join("");
  box.innerHTML = `${run ? `<h4>Çalışanlar</h4><ul class="jobs-list">${run}</ul>` : ""}
    <h4>Geçmiş</h4>${hist ? `<ul class="jobs-list">${hist}</ul>` : `<p class="muted">Henüz toplu iş yok.</p>`}`;
  $$(".jc-cancel", box).forEach((b) => b.onclick = async () => { await post(`/api/jobs/${b.dataset.id}/cancel`).catch(failed); loadJobCenter(); });
  $$(".jc-rerun", box).forEach((b) => b.onclick = async () => {
    const h = r.history[+b.dataset.i];
    const res = await post("/api/jobs/rerun", { id: h.id, started: h.started }).catch(failed);
    if (!res.ok) return toast(esc(res.error), "err");
    toast(`${esc(h.title)} yeniden başladı`); loadJobCenter();
  });
}
$("#xp-center-btn").onclick = () => {
  const box = $("#xp-center");
  box.classList.toggle("hidden");
  $("#xp-center-btn").classList.toggle("on", !box.classList.contains("hidden"));
  loadJobCenter();
};
let jcTimer = null;
NF.on("job", () => { clearTimeout(jcTimer); jcTimer = setTimeout(loadJobCenter, 500); });
NF.on("job_progress", () => { if (!jcTimer) jcTimer = setTimeout(() => { jcTimer = null; loadJobCenter(); }, 1500); });
