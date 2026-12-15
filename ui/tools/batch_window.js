// Toplu araç penceresi çatısı: 1) Dosyalar  2) Araca özel ayarlar  3) Çalıştır (ilerleme + kayıt).
// Her araç BW.register({...}) ile kendi ayar adımını ve başlatma isteğini verir; dosya listesi ve
// çalıştırma ekranı bütün toplu araçlarda aynıdır.
const BW = {
  tools: {}, tool: null, files: [], filter: "all", step: 0, job: null, rows: [], outDir: "", running: false,
  steps: ["files", "options", "run"],
};
const KIND_TR = { part: "Parça", assembly: "Montaj", drawing: "Teknik resim" };
const fmtSize = (b) => b > 1048576 ? (b / 1048576).toFixed(1) + " MB" : Math.max(1, Math.round(b / 1024)) + " KB";

BW.register = (def) => { BW.tools[def.id] = def; };

BW.boot = () => {
  const q = new URLSearchParams(location.search);
  BW.embedded = q.has("embedded");
  BW.tool = BW.tools[q.get("t")] || Object.values(BW.tools)[0];
  const t = BW.tool;
  document.title = t.title;
  $("#tw-title").textContent = t.title;
  $("#tw-sub").textContent = t.subtitle || "";
  $("#tw-steps").innerHTML = [t.stepNames?.[0] || "Dosyalar", t.stepNames?.[1] || "Ayarlar", t.stepNames?.[2] || "Çalıştır"]
    .map((n, i) => `<li data-i="${i}">${esc(n)}</li>`).join("");
  $$("#tw-steps li").forEach((li) => li.onclick = () => { const i = +li.dataset.i; if (i < BW.step && !BW.running) BW.go(i); });
  $("#tool-options").innerHTML = t.optionsHtml();
  t.bind();
  $("#opt-recursive").checked = !!BW.pref("recursive");
  $("#opt-drawings").checked = BW.pref("drawings") ?? !!t.wantsDrawings;
  $("#opt-recursive").onchange = (e) => BW.pref("recursive", e.target.checked);
  $("#opt-drawings").onchange = (e) => BW.pref("drawings", e.target.checked);
  BW.wireFiles();
  BW.wireRun();
  $("#tw-back").onclick = () => BW.back();
  $("#tw-next").onclick = () => BW.next();
  connect();
  BW.go(0);
};

// araç başına hatırlanan seçimler
BW.pref = (k, v) => {
  const key = "nf.tool." + BW.tool.id;
  const all = JSON.parse(localStorage.getItem(key) || "{}");
  if (v === undefined) return all[k];
  all[k] = v; localStorage.setItem(key, JSON.stringify(all));
  return v;
};

BW.go = (i) => {
  BW.step = i;
  $$(".tw-step").forEach((s) => s.classList.toggle("on", s.dataset.step === BW.steps[i]));
  $$("#tw-steps li").forEach((li, k) => { li.classList.toggle("on", k === i); li.classList.toggle("done", k < i); });
  BW.refreshFoot();
  if (i === 1) BW.tool.onShow?.();
};

BW.refreshFoot = () => {
  const i = BW.step, back = $("#tw-back"), next = $("#tw-next");
  back.classList.toggle("hidden", i === 0 && !BW.embedded);
  back.textContent = i === 0 ? "Kapat" : "Geri";
  back.disabled = BW.running;
  if (i === 0) {
    next.textContent = "İleri";
    next.disabled = !BW.active().length;
    const k = BW.counts();
    $("#tw-summary").textContent = BW.files.length
      ? `${BW.active().length} dosya seçili` + (BW.active().length !== BW.files.length ? ` (listede ${BW.files.length})` : "")
        + " · " + ["part", "assembly", "drawing"].filter((x) => k[x]).map((x) => `${k[x]} ${KIND_TR[x].toLocaleLowerCase("tr")}`).join(", ")
      : "Önce dosya ekleyin";
  } else if (i === 1) {
    next.textContent = BW.tool.runLabel || "Başlat";
    const err = BW.tool.validate();
    next.disabled = !!err;
    $("#tw-summary").textContent = err || BW.tool.summary(BW.active());
  } else {
    next.textContent = BW.running ? "Durdur" : "Yeni iş";
    next.disabled = false;
    back.textContent = "Ayarlara dön";
    back.classList.toggle("hidden", BW.running);
    $("#tw-summary").textContent = "";
  }
};

BW.back = () => {
  if (BW.step === 0) { BW.embedded ? parent.postMessage("nf-close-tool", "*") : window.close(); return; }
  BW.go(BW.step - 1);
};
BW.next = async () => {
  if (BW.step === 0) return BW.go(1);
  if (BW.step === 1) return BW.start();
  if (BW.running) { await post(`/api/jobs/${BW.job}/cancel`).catch(() => {}); $("#run-title").textContent = "Durduruluyor…"; return; }
  BW.files = []; BW.renderFiles(); BW.go(0);
};

// ---------------------------------------------------------------- 1) dosyalar
BW.counts = () => {
  const c = { part: 0, assembly: 0, drawing: 0 };
  BW.active().forEach((f) => c[f.kind]++);
  return c;
};
BW.active = () => BW.files.filter((f) => f.checked !== false && (BW.tool.accept || ["part", "assembly", "drawing"]).includes(f.kind));

BW.addFiles = async (list, skipped = []) => {
  // sac gibi parça araçlarında montaj eklenince parçalarına açılır (montajdaki adetleriyle)
  const asms = BW.tool.expandAssemblies ? list.filter((f) => f.kind === "assembly") : [];
  if (asms.length) {
    toast(`${asms.length} montajın parçaları okunuyor…`);
    const r = await post("/api/batch/expand", { paths: asms.map((f) => f.path) }).catch(failed);
    if (r.ok) {
      list = [...list.filter((f) => f.kind !== "assembly"), ...r.files];
      (r.errors || []).forEach((e) => toast(esc(e), "err"));
    }
  }
  const byPath = new Map(BW.files.map((f) => [f.path.toLowerCase(), f]));
  let added = 0;
  for (const f of list) {
    const old = byPath.get(f.path.toLowerCase());
    if (old) { if (f.qty && BW.tool.wantsQty) old.qty = (old.qty || 0) + f.qty; continue; }
    const nf = { ...f, checked: true };
    byPath.set(f.path.toLowerCase(), nf); BW.files.push(nf); added++;
  }
  BW.renderFiles();
  const dup = list.length - added;
  const notAccepted = list.filter((f) => !(BW.tool.accept || [f.kind]).includes(f.kind)).length;
  let msg = added ? `${added} dosya eklendi` : list.length ? "Bu dosyalar zaten listede" : "SolidWorks dosyası bulunamadı";
  if (added && dup) msg += `, ${dup} tanesi zaten listedeydi`;
  if (notAccepted) msg += ` · ${notAccepted} dosya bu araçta kullanılmaz`;
  if (skipped.length) msg += ` · ${skipped.length} yol okunamadı`;
  toast(esc(msg), added ? "ok" : "err");
};

BW.wireFiles = () => {
  $$(".src").forEach((b) => b.onclick = async () => {
    const src = b.dataset.src;
    $$(".src").forEach((x) => x.disabled = true);
    try {
      let r;
      const drawings = $("#opt-drawings").checked;
      if (src === "folder" || src === "files") {
        const p = await post("/api/pick", { kind: src, initial: BW.pref("lastDir") || "" });
        if (!p.ok) return toast(esc(p.error), "err");
        if (!p.paths.length) return;
        BW.pref("lastDir", src === "folder" ? p.paths[0] : p.paths[0].replace(/[\\/][^\\/]*$/, ""));
        r = await post("/api/batch/scan", { paths: p.paths, recursive: $("#opt-recursive").checked, drawings });
      } else {
        r = await api(`/api/batch/source/${src}?drawings=${drawings}`);
      }
      if (!r.ok) return toast(esc(r.error || "Liste alınamadı"), "err");
      BW.addFiles(r.files, r.skipped || []);
    } catch (e) { toast(esc(String(e)), "err"); } finally { $$(".src").forEach((x) => x.disabled = false); }
  });
  $("#paste-form").onsubmit = async (e) => {
    e.preventDefault();
    const v = $("#paste-path").value.trim();
    if (!v) return;
    const r = await post("/api/batch/scan", { paths: v.split(/\r?\n|;/), recursive: $("#opt-recursive").checked,
      drawings: $("#opt-drawings").checked }).catch(failed);
    if (!r.ok) return toast(esc(r.error), "err");
    $("#paste-path").value = "";
    BW.addFiles(r.files, r.skipped);
  };
  $("#check-all").onchange = (e) => { BW.visible().forEach((f) => f.checked = e.target.checked); BW.renderFiles(); };
  $("#clear-list").onclick = () => { BW.files = []; BW.renderFiles(); };
  $("#rm-selected").onclick = () => { const vis = new Set(BW.visible()); BW.files = BW.files.filter((f) => !(vis.has(f) && f.checked)); BW.renderFiles(); };
};

BW.visible = () => BW.files.filter((f) => BW.filter === "all" || f.kind === BW.filter);

BW.renderFiles = () => {
  const all = { part: 0, assembly: 0, drawing: 0 };
  BW.files.forEach((f) => all[f.kind]++);
  const accept = BW.tool.accept || ["part", "assembly", "drawing"];
  $("#kind-chips").innerHTML = [["all", "Tümü", BW.files.length], ...["part", "assembly", "drawing"].map((k) => [k, KIND_TR[k], all[k]])]
    .filter(([k, , n]) => k === "all" || n)
    .map(([k, label, n]) => `<button class="chip${BW.filter === k ? " on" : ""}" data-k="${k}">${label} <b>${n}</b>${k !== "all" && !accept.includes(k) ? " · kullanılmaz" : ""}</button>`).join("");
  $$("#kind-chips .chip").forEach((c) => c.onclick = () => { BW.filter = c.dataset.k; BW.renderFiles(); });
  const vis = BW.visible();
  $("#file-table tbody").innerHTML = vis.map((f, i) => `<tr data-i="${i}" class="${accept.includes(f.kind) ? "" : "dim"}">
    <td class="c"><input type="checkbox" ${f.checked !== false ? "checked" : ""}></td>
    <td title="${esc(f.path)}">${esc(f.name)}${BW.tool.wantsQty && f.kind === "part" ? ` <label class="qty" title="Adet">× <input type="number" min="1" value="${f.qty || 1}"></label>` : ""}</td>
    <td><span class="kind k-${f.kind}"><i></i>${KIND_TR[f.kind]}</span></td>
    <td class="dim" title="${esc(f.folder)}">${esc(f.folder)}</td>
    <td class="r dim">${fmtSize(f.size)}</td>
    <td class="c"><button class="x" title="Listeden çıkar">×</button></td></tr>`).join("");
  $$("#file-table tbody tr").forEach((tr) => {
    const f = vis[+tr.dataset.i];
    $("input[type=checkbox]", tr).onchange = (e) => { f.checked = e.target.checked; BW.renderFiles(); };
    const qi = $(".qty input", tr);
    if (qi) qi.onchange = (e) => { f.qty = Math.max(1, parseInt(e.target.value, 10) || 1); };
    $(".x", tr).onclick = () => { BW.files = BW.files.filter((x) => x !== f); BW.renderFiles(); };
  });
  $("#check-all").checked = vis.length > 0 && vis.every((f) => f.checked !== false);
  $("#file-empty").classList.toggle("hidden", BW.files.length > 0);
  $("#clear-list").disabled = !BW.files.length;
  $("#rm-selected").disabled = !vis.some((f) => f.checked !== false);
  if (BW.step === 0) BW.refreshFoot();
};

BW.qtyMap = () => Object.fromEntries(BW.active().filter((f) => f.qty).map((f) => [f.path, f.qty]));
// /api/batch/run/<araç> ile çalışan araçlar için ortak başlatma
BW.runTool = (wid, options, outputDir = "") => (files) =>
  post(`/api/batch/run/${wid}`, { files, options, qty: BW.qtyMap(), output_dir: outputDir || options.output_dir || "" });

// ---------------------------------------------------------------- 3) çalıştır
BW.start = async (files) => {
  files = files || BW.active().map((f) => f.path);
  const r = await BW.tool.start(files).catch(failed);
  if (!r.ok) return toast(esc(r.error || "Başlatılamadı"), "err");
  BW.job = r.job.id; BW.outDir = r.output_dir || ""; BW.rows = []; BW.running = true;
  $("#run-title").textContent = BW.tool.runningTitle || "Çalışıyor…";
  $("#run-text").textContent = "";
  $("#run-bar").style.width = "0";
  $("#retry-failed").classList.add("hidden");
  $("#open-out").classList.toggle("hidden", !BW.outDir);
  BW.renderRows();
  BW.go(2);
};

BW.renderRows = () => {
  const only = $("#only-problems").checked;
  const c = { ok: 0, skip: 0, error: 0 };
  BW.rows.forEach((r) => c[r.status] = (c[r.status] || 0) + 1);
  $("#run-counts").innerHTML = `<span class="st-ok"><b>${c.ok}</b>tamam</span><span class="st-skip"><b>${c.skip}</b>atlandı</span><span class="st-error"><b>${c.error}</b>hata</span>`;
  const rows = only ? BW.rows.filter((r) => r.status !== "ok") : BW.rows;
  const icon = { ok: "✓", skip: "–", error: "✕" };
  if ($("#log-col2")) $("#log-col2").textContent = BW.tool.col2 || "Biçim";
  $("#log-table tbody").innerHTML = rows.slice(-1500).reverse().map((r) => `<tr>
    <td class="c st st-${r.status}">${icon[r.status] || "?"}</td>
    <td title="${esc(r.file)}">${esc(r.name)}${r.config ? ` <span class="dim">· ${esc(r.config)}</span>` : ""}</td>
    <td>${esc(BW.tool.rowCol ? BW.tool.rowCol(r) : (r.format || "").toUpperCase())}</td>
    <td>${r.status === "ok" && r.out ? fileLink(r.out) + (r.note ? ` <span class="dim">${esc(r.note)}</span>` : "") : `<span class="${r.status === "error" ? "st-error" : "dim"}">${esc(r.note || "")}</span>`}</td></tr>`).join("");
};

BW.wireRun = () => {
  $("#only-problems").onchange = BW.renderRows;
  $("#open-out").onclick = () => post("/api/open", { path: BW.outDir });
  $("#retry-failed").onclick = () => {
    const bad = [...new Set(BW.rows.filter((r) => r.status === "error").map((r) => r.file))];
    if (bad.length) BW.start(bad);
  };
  NF.on("job_progress", (e) => {
    if (e.id !== BW.job) return;
    $("#run-bar").style.width = Math.round(e.progress * 100) + "%";
    $("#run-text").textContent = e.text || "";
    if (e.row) { BW.rows.push(e.row); BW.renderRows(); }
  });
  NF.on("job", (j) => {
    if (j.id !== BW.job || j.status === "running") return;
    BW.running = false;
    const res = j.result || {};
    if (res.rows) { BW.rows = res.rows; BW.renderRows(); }
    const c = res.counts || {};
    $("#run-bar").style.width = "100%";
    $("#run-title").textContent = res.cancelled ? "Durduruldu" : res.error ? "Başarısız" : c.error ? "Bitti, bazı dosyalarda hata var" : "Bitti";
    const firstOut = (res.rows || []).find((x) => x.status === "ok" && x.out)?.out;
    const where = { report: res.report, out_dir: res.out_dir || res.output_dir || (firstOut ? firstOut.replace(/[\\/][^\\/]*$/, "") : null) };
    $("#run-text").innerHTML = esc(res.error || `${res.files ?? ""} dosya · ${j.seconds} sn`) + (res.error ? "" : outBox(where, 2));
    if (res.report && !res.error) post("/api/open", { path: res.report }).catch(() => {});
    $("#retry-failed").classList.toggle("hidden", !c.error);
    if (!res.cancelled && !res.error) BW.tool.done?.(res);
    BW.refreshFoot();
  });
};

// ---------------------------------------------------------------- araçların ortak ayar parçaları
BW.outHtml = (p, hint = "NadiroForge çıktı klasörü") => `
  <div class="field-row"><input id="${p}-out" placeholder="Boş bırakırsanız: ${esc(hint)}"><button class="ghost" id="${p}-browse">Gözat</button></div>`;
BW.bindOut = (p, S, save, key = "output_dir") => {
  $(`#${p}-out`).value = S[key] || "";
  $(`#${p}-out`).oninput = (e) => { S[key] = e.target.value.trim(); save(); };
  $(`#${p}-browse`).onclick = async () => {
    const r = await post("/api/pick", { kind: "folder", title: "Klasör seç", initial: S[key] }).catch(failed);
    if (!r.ok) return toast(esc(r.error), "err");
    if (r.paths[0]) { S[key] = r.paths[0]; $(`#${p}-out`).value = S[key]; save(); }
  };
};
BW.pickFile = async (title, ext) => {
  const r = await post("/api/pick", { kind: "file", title, ext }).catch(failed);
  if (!r.ok) { toast(esc(r.error), "err"); return ""; }
  return r.paths[0] || "";
};
BW.nameHtml = (p, tokens) => `
  <input id="${p}-name" spellcheck="false">
  <div class="tokens" id="${p}-tokens">${tokens.map(([t, d]) => `<button class="token" data-t="${t}">${t}<small>${d}</small></button>`).join("")}
    <button class="token" id="${p}-prop">+ özel özellik</button></div>
  <div class="preview" id="${p}-preview"></div>`;
BW.bindName = (p, S, save, key = "name_template") => {
  const el = $(`#${p}-name`);
  el.value = S[key] || "{name}";
  el.oninput = () => { S[key] = el.value; save(); };
  const insert = (t) => {
    const a = el.selectionStart ?? el.value.length, b = el.selectionEnd ?? a;
    el.value = el.value.slice(0, a) + t + el.value.slice(b);
    el.focus(); el.selectionStart = el.selectionEnd = a + t.length;
    S[key] = el.value; save();
  };
  $$(`#${p}-tokens .token[data-t]`).forEach((b) => b.onclick = () => insert(b.dataset.t));
  $(`#${p}-prop`).onclick = () => {
    modal("Özel özellik ekle", `<p class="muted">Dosyadaki özel özelliğin adını yazın (ör. ParcaNo). Değeri dosya adına girer.</p>
      <input id="bw-prop-name" placeholder="Özellik adı">`, [["Ekle", () => {
      const v = $("#bw-prop-name").value.trim().replace(/[{}]/g, "");
      if (v) insert(`{${v}}`);
    }]]);
    setTimeout(() => $("#bw-prop-name")?.focus(), 50);
  };
};
BW.namePreview = (p, tmpl, values, ext) => {
  const f = BW.active()[0];
  const stem = f ? f.name.replace(/\.[^.]+$/, "") : "Parca";
  const name = (tmpl || "{name}").replace(/\{name\}|\{ad\}/gi, stem)
    .replace(/\{([^}]+)\}/g, (mm, k) => values[k.toLowerCase()] ?? `‹${k}›`);
  $(`#${p}-preview`).textContent = "Örnek: " + name + ext;
};
BW.seg = (id, S, key, save) => $$(`#${id} button`).forEach((b) => {
  b.classList.toggle("on", String(S[key]) === b.dataset.k);
  b.onclick = () => { S[key] = b.dataset.k; save(); };
});
BW.check = (id, S, key, save) => { const el = $("#" + id); el.checked = !!S[key]; el.onchange = () => { S[key] = el.checked; save(); }; };
// Basit araç tanımı: ayarlar S nesnesinde, localStorage'da hatırlanır; refresh() her değişiklikte çalışır.
BW.simple = (def) => {
  const S = { ...def.defaults };
  const save = () => { BW.pref("opts", S); def.refresh?.(S); BW.refreshFoot(); };
  BW.register({
    stepNames: ["Dosyaları seçin", "Ayarlar", def.runLabel || "Başlat"],
    runningTitle: "Çalışıyor…",
    ...def,
    optionsHtml: () => def.html(S),
    bind() { Object.assign(S, BW.pref("opts") || {}); def.bind(S, save); def.refresh?.(S); },
    onShow: () => def.refresh?.(S),
    validate: () => (def.validate ? def.validate(S) : ""),
    summary: (files) => (def.summary ? def.summary(S, files) : `${files.length} dosya`),
    start: (files) => BW.runTool(def.id, def.options ? def.options(S) : S)(files),
  });
};
