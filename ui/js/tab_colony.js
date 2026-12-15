// Koloni / büyük montaj modu: ürün ağacı (project_tree.json) canlı izleme, duraklat/devam, tekrar dene, montaj.
(() => {
  const ST = { open: false, slug: localStorage.getItem("nf.colony.slug") || "", timer: null, data: null };
  const ICON = { done: "✅", in_progress: "⏳", validating: "🔎", failed: "❌", pending: "•" };
  const STATUS_TR = { planning: "Ağaç çıkarılıyor", building: "Parçalar modelleniyor", assembling: "Montaj bekliyor",
    completed: "Tamamlandı", paused: "Duraklatıldı", failed: "Bazı parçalar başarısız" };

  function panel() {
    let el = $("#colony");
    if (el) return el;
    el = document.createElement("div");
    el.id = "colony";
    el.className = "colony hidden";
    el.innerHTML = `
      <div class="cl-head">
        <b>Büyük montaj modu</b>
        <select id="cl-proj"><option value="">Proje seçin…</option></select>
        <button class="ghost sm" id="cl-new">+ Yeni</button>
        <button class="ghost sm" id="cl-close" title="Sohbete dön">×</button>
      </div>
      <div id="cl-env" class="cl-env hidden">
        <b>Modelleme ortamı gerekli</b>
        <p class="muted">Büyük montaj modu parçaları önce CadQuery ile çizer. Bu ortam kuruluma eklenmedi; bir kez indirilir, bilgisayarda Python kurulu olması gerekmez.</p>
        <button class="primary" id="cl-env-dl">İndir ve kur</button>
        <div class="cl-env-prog hidden"><div class="bar"><i id="cl-env-bar"></i></div><small id="cl-env-text" class="muted"></small></div>
      </div>
      <div id="cl-form" class="cl-form hidden">
        <textarea id="cl-prompt" rows="3" placeholder="Ürünü tarif edin: ör. 3 m konveyör bant sistemi, 400 mm bant, tamburlar, rulmanlı yataklar, şase"></textarea>
        <div class="row"><input id="cl-name" placeholder="Proje adı (isteğe bağlı)">
          <button class="primary" id="cl-start">Ağacı çıkar ve başla</button>
          <button class="ghost" id="cl-demo" title="Model kullanmadan örnek projeyi kurar">Örnek proje</button></div>
        <p class="muted">Önce ürün ağacı ve ortak iskelet çıkarılır. Sonra parçalar adım adım yerleştirilir: her parça yalnız bağlandığı komşularını görür, program delik hizasını ve çakışmayı denetler, sorun varsa o parça düzeltilir. Masa, tezgâh, platform gibi çerçeveler mühendislik kurallarıyla kurulur. Standart parçalar (cıvata, pul, rulman, mil) şablondan çizilir. Yarıda kalırsa kaldığı yerden devam eder.</p>
        <p class="beta-note">Deneysel özellik. Yerel modelle (LM Studio) çalışmak verimsizdir; yalnız küçük projeler için uygundur. Büyük projelerde Ayarlar'dan bulut modeli seçin.</p>
      </div>
      <div id="cl-body" class="cl-body"><p class="muted">Bir proje seçin ya da yeni bir tane başlatın.</p></div>`;
    $("#drop-zone").appendChild(el);
    $("#cl-close").onclick = () => toggle(false);
    $("#cl-env-dl").onclick = async () => {
      const r = await post("/api/cad_env/install", {}).catch(failed);
      if (!r || !r.ok) return toast(esc(r?.error || "Kurulum başlatılamadı"), "err");
      if (r.already) return envCheck();
      ST.envJob = r.job.id; envBusy(true);
    };
    $("#cl-new").onclick = () => $("#cl-form").classList.toggle("hidden");
    $("#cl-proj").onchange = (e) => { ST.slug = e.target.value; localStorage.setItem("nf.colony.slug", ST.slug); refresh(); };
    const start = async (demo) => {
      const r = await post("/api/colony/new", { prompt: $("#cl-prompt").value, name: $("#cl-name").value, demo }).catch(failed);
      if (!r.ok) { if (r.need_env) envCheck(); return toast(esc(r.error), "err"); }
      ST.slug = r.slug; localStorage.setItem("nf.colony.slug", ST.slug);
      $("#cl-form").classList.add("hidden"); $("#cl-prompt").value = "";
      await loadProjects(); refresh();
    };
    $("#cl-start").onclick = () => start(false);
    $("#cl-demo").onclick = () => start(true);
    return el;
  }

  async function loadProjects() {
    const r = await api("/api/colony/projects").catch(() => null);
    if (!r || !r.ok) return;
    const sel = $("#cl-proj");
    sel.innerHTML = `<option value="">Proje seçin…</option>` + r.projects.map((p) =>
      `<option value="${esc(p.slug)}" ${p.slug === ST.slug ? "selected" : ""}>${esc(p.name || p.slug)} · ${esc(STATUS_TR[p.status] || p.status || "")}</option>`).join("");
    if (!ST.slug && r.projects[0]) { ST.slug = r.projects[0].slug; sel.value = ST.slug; }
    if (!r.projects.length) $("#cl-form").classList.remove("hidden");
  }

  const fmt = (v) => (Array.isArray(v) ? v.map((x) => Math.round(x * 10) / 10).join("×") : "");

  function render(d) {
    const c = d.counts, total = c.unique_parts || 1, pct = Math.round(100 * (c.done || 0) / total);
    const st = d.meta.status;
    const rows = d.outline.map((n) => {
      const leaf = n.type === "part" || n.type === "standard_part";
      const icon = leaf ? (n.is_unique === false ? "↪" : ICON[n.status] || "•") : (n.depth ? "▸" : "■");
      const info = leaf ? [n.template ? "şablon" : (n.type === "standard_part" ? "standart" : ""), n.actual ? fmt(n.actual) + " mm" : (n.bbox ? "hedef " + fmt(n.bbox) : "")].filter(Boolean).join(" · ") : "";
      return `<div class="cl-row ${leaf ? "leaf" : "asm"} st-${n.status || ""}" style="padding-left:${8 + n.depth * 16}px" title="${esc(n.last_error || n.id)}">
        <span class="ic">${icon}</span><span class="nm">${esc(n.name)}</span>
        ${n.qty > 1 ? `<span class="qty">×${n.qty}</span>` : ""}
        <span class="inf">${esc(info)}${n.is_unique === false ? " · " + esc(n.ref_id) + " ile aynı" : ""}</span>
        ${leaf && n.status === "failed" ? `<span class="err">${esc((n.last_error || "").slice(0, 70))}</span><button class="ghost sm cl-retry" data-id="${esc(n.id)}">Tekrar dene</button>` : ""}
      </div>`;
    }).join("");
    const canResume = !d.running && ["building", "paused", "failed", "planning"].includes(st);
    $("#cl-body").innerHTML = `
      <div class="cl-stat">
        <div><b>${esc(d.meta.name)}</b> <span class="badge">${esc(STATUS_TR[st] || st)}</span>${d.running ? ` <span class="badge run">${d.paused ? "duraklatılıyor…" : "çalışıyor"}</span>` : ""}</div>
        <div class="bar"><span style="width:${pct}%"></span></div>
        <div class="muted">${c.done || 0}/${c.unique_parts} benzersiz parça · ${c.part_instances} adet parça · ${c.assemblies} montaj${c.failed ? ` · <span class="bad">${c.failed} hata</span>` : ""}</div>
        <div class="cl-btns">
          ${d.running ? `<button class="ghost" id="cl-pause">⏸ Duraklat</button>` : ""}
          ${canResume ? `<button class="primary" id="cl-resume">▶ Devam et</button>` : ""}
          ${!d.running && c.done ? `<button class="ghost" id="cl-asm" title="Modellenen bütün parçalar konumlarıyla, türüne göre renklendirilmiş tek bir montaj STEP dosyasında birleşir${c.done < c.unique_parts ? " (eksik parçalar atlanır)" : ""}">Montajı tek STEP olarak al</button>` : ""}
          ${!d.running && c.done && d.meta.placed ? `<button class="ghost" id="cl-place" title="Parçaların montajdaki yerleri gerçek ölçüleriyle yeniden hesaplanır, denetlenir ve montaj yeniden kurulur">Yerleşimi yeniden hesapla</button>` : ""}
          ${!d.running && (c.done === c.unique_parts) ? `<button class="ghost" id="cl-sw">SolidWorks'e aktar</button>` : ""}
          <button class="ghost" id="cl-open">${d.meta.assembly_step ? "Montaj STEP'ini aç" : "Klasörü aç"}</button>
        </div>
        ${d.meta.assembly_step ? outBox({ step: d.meta.assembly_step }) : ""}
        ${(d.meta.assembly_missing || []).length ? `<p class="muted">Montaj STEP'inde olmayan parçalar: ${esc(d.meta.assembly_missing.join(", "))}</p>` : ""}
        ${d.meta.last_error ? `<p class="bad">${esc(d.meta.last_error)}</p>` : ""}
      </div>
      <div class="cl-tree">${rows}</div>`;
    const act = (a, body) => async () => {
      const r = await post(`/api/colony/${encodeURIComponent(ST.slug)}/${a}`, body || {}).catch(failed);
      if (!r.ok) toast(esc(r.error), "err");
      refresh();
    };
    $("#cl-pause") && ($("#cl-pause").onclick = act("pause"));
    $("#cl-resume") && ($("#cl-resume").onclick = act("resume"));
    $("#cl-asm") && ($("#cl-asm").onclick = act("assemble"));
    $("#cl-place") && ($("#cl-place").onclick = act("place"));
    $("#cl-sw") && ($("#cl-sw").onclick = act("solidworks"));
    $("#cl-open").onclick = act("open");
    $$(".cl-retry").forEach((b) => b.onclick = act("retry", { node: b.dataset.id }));
  }

  async function refresh() {
    if (!ST.open) return;
    if (!ST.slug) { $("#cl-body").innerHTML = `<p class="muted">Bir proje seçin ya da yeni bir tane başlatın.</p>`; return; }
    const d = await api("/api/colony/" + encodeURIComponent(ST.slug)).catch(() => null);
    if (!d || !d.ok) return;
    ST.data = d;
    render(d);
  }

  function envBusy(on) {
    $("#cl-env-dl").disabled = on;
    $("#cl-env .cl-env-prog").classList.toggle("hidden", !on);
  }

  async function envCheck() {
    const r = await api("/api/cad_env").catch(() => null);
    if (!r || !r.ok) return;
    $("#cl-env").classList.toggle("hidden", r.installed);
    $("#cl-start").disabled = $("#cl-demo").disabled = !r.installed;
    if (!r.installed) $("#cl-env-dl").textContent = `İndir ve kur (yaklaşık ${r.download_mb} MB)`;
    if (r.job) { ST.envJob = r.job.id; envBusy(true); }
  }

  NF.on("job_progress", (ev) => {
    if (ev.id !== ST.envJob) return;
    $("#cl-env-bar").style.width = Math.round(ev.progress * 100) + "%";
    $("#cl-env-text").textContent = ev.text;
  });
  NF.on("job", (j) => {
    if (j.id !== ST.envJob || j.status === "running") return;
    ST.envJob = null; envBusy(false);
    if (j.status === "done") toast("Modelleme ortamı hazır", "ok");
    else toast("Kurulum başarısız: " + esc(j.result?.error || ""), "err");
    envCheck();
  });

  function toggle(on) {
    ST.open = on;
    panel().classList.toggle("hidden", !on);
    $("#messages").classList.toggle("hidden", on);
    $("#btn-colony")?.classList.toggle("on", on);
    clearInterval(ST.timer);
    if (on) { envCheck(); loadProjects().then(refresh); ST.timer = setInterval(() => { if (ST.data?.running) refresh(); }, 2000); }
  }

  let pending = null;
  NF.on("colony", () => { if (ST.open && !pending) pending = setTimeout(() => { pending = null; refresh(); loadProjects(); }, 400); });

  const btn = $("#btn-colony");
  if (btn) btn.onclick = () => toggle(!ST.open);
})();
