// Parametreler sekmesi: etkin belgenin ölçüleri, global değişkenleri, konfigürasyonları ve özel özellikleri.
// Ölçüler global değişkenlere bağlanabilir (elle ad yazarak ya da otomatik: yapay zekâ / harf / unsur adı).
// Özel özellik değeri: elle metin ya da listeden model bilgisi (kütle, malzeme, ölçü); ifade yazdırılmaz. Konfigürasyon tablosu (Design Table) en altta.
let PR = null;

TAB_INIT.params = () => { if (!PR) loadParams(); };
$("#pr-refresh").onclick = () => loadParams();

const unq = (s) => String(s || "").trim().replace(/^"|"$/g, "");
function docFile(doc) {
  const p = doc.path ? doc.path.split(/[\\/]/).pop() : doc.title || "";
  if (/\.(sldprt|sldasm|slddrw)$/i.test(p)) return p;
  return p + ({ part: ".SLDPRT", assembly: ".SLDASM", drawing: ".SLDDRW" }[doc.type] || ".SLDPRT");
}
// Özel özellik kaynakları: kullanıcı ifade yazmaz, listeden seçer ("Metin" seçilirse değeri elle yazar)
const PROP_SRC = [["text", "Metin (elle yaz)"], ["SW-Mass", "Kütle"], ["SW-Material", "Malzeme"], ["SW-Volume", "Hacim"],
  ["SW-SurfaceArea", "Yüzey alanı"], ["SW-Density", "Yoğunluk"], ["SW-File Name", "Dosya adı"], ["SW-Configuration Name", "Konfigürasyon adı"]];
function propSource(value) {  // kayıtlı değer -> {src, text}
  const v = unq(value);
  const m = /^(SW-[A-Za-z ]+?)(?:\(.*\))?@/.exec(v);
  if (m) {
    const k = PROP_SRC.find(([id]) => id.replace(/ /g, "").toLowerCase() === m[1].replace(/ /g, "").toLowerCase());
    if (k) return { src: k[0] };
  }
  const d = /^([^@"]+@[^@"]+)@[^@"]+$/.exec(v);
  if (d) return { src: "dim:" + d[1] };
  return { src: "text", text: value };
}
function propValue(src, text) {  // seçim -> SOLIDWORKS'e yazılacak değer
  if (src === "text") return text;
  if (src.startsWith("dim:")) return `"${src.slice(4)}@${PR.file}"`;
  return `"${src}@${PR.file}"`;
}
function srcOptions(sel) {
  const dimOpts = PR.dims.map((d) => {
    const ln = PR.links[d.name.toLowerCase()];
    return [`dim:${d.name}`, `Ölçü: ${d.name}${ln ? " (= " + unq(ln) + ")" : ""}`];
  });
  const opt = ([v, l]) => `<option value="${esc(v)}" ${v === sel ? "selected" : ""}>${esc(l)}</option>`;
  return PROP_SRC.map(opt).join("") + (dimOpts.length ? `<optgroup label="Ölçüler">${dimOpts.map(opt).join("")}</optgroup>` : "");
}
function propRow(name, value, resolved, isNew) {
  const s = isNew ? { src: "text", text: "" } : propSource(value);
  return `<tr ${isNew ? 'class="new"' : `data-n="${esc(name)}"`} data-src="${esc(s.src)}" data-text="${esc(s.text ?? "")}">
    <td>${isNew ? `<input class="pname" placeholder="yeni özellik">` : esc(name)}</td>
    <td><select class="psrc">${srcOptions(s.src)}</select>
      <input class="ptext ${s.src === "text" ? "" : "hidden"}" value="${esc(s.text ?? "")}" placeholder="değer"></td>
    <td class="muted pres">${esc(resolved ?? "")}</td>
    <td>${isNew ? "" : `<button class="icon del" title="Sil">×</button>`}</td></tr>`;
}

async function loadParams() {
  $("#pr-body").innerHTML = `<p class="muted">Okunuyor…</p>`;
  const r = await api("/api/params").catch(failed);
  if (!r.ok) { PR = null; $("#pr-body").innerHTML = `<p class="muted">${esc(r.error || "Etkin belge yok")}</p>`; return; }
  const doc = r.doc || {};
  if (!doc.title) { PR = null; $("#pr-doc").textContent = ""; $("#pr-body").innerHTML = `<p class="muted">SolidWorks'te açık belge yok.</p>`; return; }
  const dims = Array.isArray(r.dimensions) ? r.dimensions : [];
  const eqs = Array.isArray(r.equations) ? r.equations : [];
  const gvars = [], links = {};
  eqs.forEach((e) => {
    const m = /^\s*"([^"]+)"\s*=\s*(.*)$/.exec(e.equation || "");
    if (!m) return;
    if (e.global_variable) gvars.push({ name: m[1], expr: m[2].trim(), value: e.value });
    else links[m[1].toLowerCase()] = m[2].trim();
  });
  PR = { doc, dims, gvars, links, file: docFile(doc), features: (doc.features || []).map((f) => `${f.name} (${f.type})`) };
  const cfg = r.configurations || {};
  const props = (r.properties || {}).file || {};
  $("#pr-doc").textContent = doc.title;
  const linkedCount = dims.filter((d) => links[d.name.toLowerCase()]).length;

  $("#pr-body").innerHTML = `
    <details open><summary>Ölçüler <span class="muted">${dims.length} · ${linkedCount} bağlı</span></summary>
      <input class="pr-filter" placeholder="Ölçü ara (ad, unsur ya da değişken)">
      <table class="grid" id="pr-dims"><tr><th>Ölçü</th><th>Değer</th><th>Değişken</th></tr>${dims.map((d) => {
        const ln = links[d.name.toLowerCase()];
        return `<tr data-n="${esc(d.name)}"><td>${esc(d.name)}<div class="muted">${esc(d.feature || "")}</div></td>
          <td><input type="number" step="any" data-old="${d.value}" value="${d.value}" ${ln ? "disabled title=\"Değişkene bağlı: değeri değişkenden değiştirin\"" : ""}></td>
          <td>${ln ? `<span class="link">= ${esc(ln)}</span>` : `<input class="var" data-old="" placeholder="ad yaz">`}</td></tr>`;
      }).join("")}</table></details>

    <details open><summary>Global değişkenler <span class="muted">${gvars.length}</span></summary>
      <div class="auto-link">
        <label class="field">Bağlı olmayan ölçüleri değişkene bağla
          <select id="pr-naming"><option value="ai">Yapay zekâ anlamlı ad önersin (Boy, En, Et…)</option>
            <option value="letters">Harfle: A, B, C…</option><option value="descriptive">Unsur adıyla: Cizim1_D1…</option></select></label>
        <label class="chk"><input type="checkbox" id="pr-merge"> Aynı değerdeki ölçüler tek değişkeni paylaşsın</label>
        <div class="row left"><button class="ghost" id="pr-auto">Öner</button>
          <span class="muted">Öneriler Ölçüler tablosuna yazılır; kontrol edip <b>Uygula</b>'ya basın.</span></div>
      </div>
      <table class="grid" id="pr-vars"><tr><th>Ad</th><th>İfade / değer</th><th>Sonuç</th></tr>${gvars.map((g) =>
        `<tr data-n="${esc(g.name)}"><td>${esc(g.name)}</td><td><input data-old="${esc(g.expr)}" value="${esc(g.expr)}"></td>
         <td class="muted">${g.value ?? ""}</td></tr>`).join("")}
        <tr class="new"><td><input placeholder="yeni değişken"></td><td><input placeholder="değer ya da ifade"></td><td></td></tr></table></details>

    <details id="pr-ct-det" ${(cfg.configurations || []).length > 1 ? "open" : ""}><summary>Konfigürasyon tablosu <span class="muted">${(cfg.configurations || []).length} konfigürasyon</span></summary>
      <div id="pr-ct"></div></details>

    <details open><summary>Özel özellikler <span class="muted">${Object.keys(props).length}</span></summary>
      <p class="muted">Her özelliğin değeri ya elle yazılan bir metindir ya da listeden seçilen bir model bilgisidir (kütle, malzeme, bir ölçü…). Listeden seçilen değer model değişince kendiliğinden güncellenir; teknik resim antedi ve malzeme listesi bu değerleri okur.</p>
      <table class="grid" id="pr-props"><tr><th>Ad</th><th>Kaynak / değer</th><th>Sonuç</th><th></th></tr>
        ${Object.entries(props).map(([k, v]) => propRow(k, v.value, v.resolved)).join("")}${propRow("", "", "", true)}</table>
      <div class="row left quick">
        <span class="muted">Hızlı ekle:</span>
        <button class="ghost sm" data-q="Kütle|SW-Mass">Kütle</button><button class="ghost sm" data-q="Malzeme|SW-Material">Malzeme</button>
        <button class="ghost sm" data-q="Açıklama|text">Açıklama</button><button class="ghost sm" data-q="Parça No|text">Parça No</button>
      </div></details>`;

  $(".pr-filter").oninput = (e) => {
    const q = e.target.value.toLocaleLowerCase("tr");
    $$("#pr-dims tr[data-n]").forEach((tr) => tr.classList.toggle("hidden", !!q && !tr.textContent.toLocaleLowerCase("tr").includes(q)
      && !($(".var", tr)?.value || "").toLocaleLowerCase("tr").includes(q)));
  };
  CT.data = null;
  const ctd = $("#pr-ct-det");
  if (ctd.open) loadCfgTable();
  ctd.ontoggle = () => { if (ctd.open && !CT.data) loadCfgTable(); };
  $$("#pr-body input[data-old]").forEach((i) => i.oninput = () => i.classList.toggle("changed", i.value !== i.dataset.old));
  $$("#pr-props .del").forEach((b) => b.onclick = () => {
    const tr = b.closest("tr"); tr.classList.toggle("deleted");
  });
  $$("#pr-props tr").forEach((tr) => {
    const sel = $(".psrc", tr); if (!sel) return;
    const txt = $(".ptext", tr);
    const mark = () => tr.classList.toggle("changed-row", sel.value !== tr.dataset.src || (sel.value === "text" && txt.value !== tr.dataset.text));
    sel.onchange = () => { txt.classList.toggle("hidden", sel.value !== "text"); if (sel.value === "text") txt.focus(); mark(); };
    txt.oninput = mark;
  });
  $$(".quick [data-q]").forEach((b) => b.onclick = () => {
    const [name, src] = b.dataset.q.split("|"), tr = $("#pr-props tr.new");
    $(".pname", tr).value = name; $(".psrc", tr).value = src; $(".psrc", tr).onchange();
  });
  $("#pr-auto").onclick = autoLink;
}
// ---------------------------------------------------------------- otomatik değişken bağlama
async function autoLink() {
  const free = PR.dims.filter((d) => !PR.links[d.name.toLowerCase()]);
  if (!free.length) return toast("Bütün ölçüler zaten bir değişkene bağlı");
  const mode = $("#pr-naming").value, merge = $("#pr-merge").checked;
  const btn = $("#pr-auto"); btn.disabled = true; btn.textContent = "Öneriliyor…";
  try {
    let names = {};
    if (mode === "ai") {
      const r = await post("/api/params/suggest_names", { dimensions: free, features: PR.features, taken: PR.gvars.map((g) => g.name) });
      if (!r.ok) return toast(esc(r.error), "err");
      names = r.names;
    } else {  // harf / unsur adı: aynı kuralları burada uygula (modele yazmadan göster)
      const used = new Set(PR.gvars.map((g) => g.name.toLowerCase())), byVal = {};
      let n = 0;
      const letter = () => { let s, i; do { i = n++; s = ""; do { s = String.fromCharCode(65 + (i % 26)) + s; i = Math.floor(i / 26) - 1; } while (i >= 0); } while (used.has(s.toLowerCase())); return s; };
      free.forEach((d) => {
        if (merge && byVal[d.value]) { names[d.name] = byVal[d.value]; return; }
        const v = mode === "letters" ? letter() : `${d.feature}_${d.name.split("@")[0]}`.normalize("NFD").replace(/[̀-ͯ]/g, "")
          .replace(/ı/g, "i").replace(/İ/g, "I").replace(/[^0-9A-Za-z_]/g, "_").replace(/_+/g, "_");
        names[d.name] = v; byVal[d.value] = v; used.add(v.toLowerCase());
      });
    }
    if (merge && mode === "ai") {  // aynı değerli ölçülere ilk önerilen adı ver
      const byVal = {};
      free.forEach((d) => { if (!names[d.name]) return; if (byVal[d.value]) names[d.name] = byVal[d.value]; else byVal[d.value] = names[d.name]; });
    }
    let filled = 0;
    $$("#pr-dims tr[data-n]").forEach((tr) => {
      const inp = $(".var", tr), v = names[tr.dataset.n];
      if (inp && v) { inp.value = v; inp.classList.add("changed"); filled++; }
    });
    $("#pr-dims").closest("details").open = true;
    toast(filled ? `${filled} ölçüye ad önerildi. Kontrol edip "Uygula ve yeniden oluştur"a basın.` : "Öneri çıkmadı", filled ? "" : "err");
  } finally { btn.disabled = false; btn.textContent = "Öner"; }
}

// ---------------------------------------------------------------- uygula
function paramChanges() {
  const dims = {}, link = {}, vars = {}, props = {}, del = [];
  $$("#pr-dims tr[data-n]").forEach((tr) => {
    const i = $('input[type="number"]', tr), v = $(".var", tr);
    if (!i.disabled && i.value !== i.dataset.old && i.value !== "") dims[tr.dataset.n] = Number(i.value);
    if (v && v.value.trim()) link[tr.dataset.n] = v.value.trim();
  });
  $$("#pr-vars tr[data-n]").forEach((tr) => { const i = $("input", tr); if (i.value !== i.dataset.old && i.value !== "") vars[tr.dataset.n] = i.value; });
  const nv = $$("#pr-vars tr.new input");
  if (nv[0].value.trim() && nv[1].value.trim()) vars[nv[0].value.trim()] = nv[1].value.trim();
  $$("#pr-props tr[data-n]").forEach((tr) => {
    if (tr.classList.contains("deleted")) return del.push(tr.dataset.n);
    const src = $(".psrc", tr).value, text = $(".ptext", tr).value;
    if (src !== tr.dataset.src || (src === "text" && text !== tr.dataset.text)) props[tr.dataset.n] = propValue(src, text);
  });
  const nr = $("#pr-props tr.new"), nn = $(".pname", nr).value.trim();
  if (nn) props[nn] = propValue($(".psrc", nr).value, $(".ptext", nr).value);
  return { dims, link, vars, props, del };
}

$("#pr-apply").onclick = async () => {
  if (!PR) return;
  const { dims, link, vars, props, del } = paramChanges();
  if (![dims, link, vars, props].some((o) => Object.keys(o).length) && !del.length) return toast("Değişiklik yok");
  const errs = [], call = async (tool, args) => { const r = await post("/api/tool/" + tool, { args }); if (!r.ok) errs.push(r.error); return r; };
  for (const [name, v] of Object.entries(dims)) await call("set_dimension", { name, value_mm: v });
  if (Object.keys(link).length) {
    // var olan değişkene bağlanan ölçü: yalnız bağla (değişkenin değeri değişmez); yeni ad: değişkeni oluştur + bağla
    const existing = new Set(PR.gvars.map((g) => g.name.toLowerCase())), fresh = {};
    for (const [dim, v] of Object.entries(link)) {
      const name = v.replace(/^"|"$/g, "");
      if (existing.has(name.toLowerCase())) await call("link_dimension", { dimension: dim, expression: `"${name}"` });
      else fresh[dim] = name;
    }
    if (Object.keys(fresh).length) await call("parametrize_dimensions", { names: fresh });
  }
  if (Object.keys(vars).length) await call("set_global_variables", { variables: vars });
  if (Object.keys(props).length || del.length) await call("set_custom_properties", { properties: props, delete: del });
  toast(errs.length ? esc(errs.join(" · ")) : "Uygulandı, model yeniden oluşturuldu", errs.length ? "err" : "");
  loadParams();
};

$("#pr-newcfg").onclick = async () => {
  if (!PR) return;
  const { dims } = paramChanges();
  const name = prompt("Yeni konfigürasyon adı" + (Object.keys(dims).length ? " (değiştirdiğiniz ölçüler yalnız bu konfigürasyonda geçerli olur)" : ""));
  if (!name) return;
  const r = await post("/api/tool/add_configuration", { args: { name, values: dims } });
  toast(r.ok ? "Konfigürasyon eklendi: " + esc(name) : esc(r.error), r.ok ? "" : "err");
  loadParams();
};

// ---------------------------------------------------------------- konfigürasyon tablosu (Design Table)
// Satır = konfigürasyon, sütun = ölçü ya da unsur durumu ($DURUM@Unsur: B bastırılmış / Ç çözülmüş).
// Excel açmadan okunur/yazılır; Excel'e SolidWorks tasarım tablosu düzeniyle aktarılır, istenirse belgeye eklenir.
const CT = { data: null, all: false, extra: [] };
const ctLabel = (c) => {
  if (c.startsWith("$DURUM@")) return { top: c.slice(7), sub: "durum" };
  const ln = PR && PR.links[c.toLowerCase()];
  const [d, f] = c.split("@");
  return { top: ln ? unq(ln) : d, sub: f || "" };
};
async function loadCfgTable() {
  const box = $("#pr-ct");
  if (!box) return;
  box.innerHTML = `<p class="muted">Konfigürasyonlar okunuyor…</p>`;
  const cols = CT.extra.length && CT.data ? [...CT.data.columns, ...CT.extra.filter((c) => !CT.data.columns.includes(c))] : null;
  const r = await post("/api/tool/config_table_read", { args: cols ? { columns: cols } : {} }).catch(failed);
  if (!r.ok) { box.innerHTML = `<p class="muted">${esc(r.error)}</p>`; return; }
  CT.data = r; CT.extra = [];
  renderCfgTable();
}
function ctVisible() {
  const d = CT.data;
  if (CT.all || d.columns.length <= 8) return d.columns;
  // farklı değer alan sütunlar + değişkene bağlı (okunur adlı) ölçüler + durum sütunları; en az 6
  const differs = (c) => new Set(d.rows.map((r) => String(r.values[c]))).size > 1;
  let v = d.columns.filter((c) => c.startsWith("$") || differs(c) || (PR && PR.links[c.toLowerCase()]));
  if (v.length < 6) v = [...new Set([...v, ...d.columns.slice(0, 6)])];
  return v;
}
function renderCfgTable() {
  const d = CT.data, cols = ctVisible(), box = $("#pr-ct");
  const head = cols.map((c) => {
    const l = ctLabel(c);
    return `<th title="${esc(c)}${d.driven[c] ? " = " + esc(d.driven[c]) : ""}">${esc(l.top)}<div class="muted">${esc(l.sub)}</div></th>`;
  }).join("");
  const cell = (cfg, c, v) => {
    if (c.startsWith("$DURUM@")) return `<td><select data-c="${esc(c)}" data-old="${esc(v ?? "Ç")}">
      <option value="Ç" ${v !== "B" ? "selected" : ""}>Çözülmüş</option><option value="B" ${v === "B" ? "selected" : ""}>Bastırılmış</option></select></td>`;
    const drv = d.driven[c];
    return `<td><input type="text" inputmode="decimal" data-c="${esc(c)}" data-old="${v ?? ""}" value="${v ?? ""}"
      ${drv ? `disabled title="Değişkene bağlı (= ${esc(drv)}): Global değişkenlerden değiştirin"` : ""}></td>`;
  };
  const row = (r, isNew) => `<tr data-cfg="${esc(r.config)}" ${isNew ? 'class="new"' : ""}>
    <td class="cfgname">${isNew ? `<input class="cfg-in" value="${esc(r.config)}" placeholder="konfigürasyon adı">` :
      `<b>${esc(r.config)}</b>${r.config === d.active ? ` <span class="pill">etkin</span>` : ""}`}</td>
    ${cols.map((c) => cell(r.config, c, r.values[c])).join("")}
    <td class="acts">${isNew ? `<button class="icon ct-drop" title="Satırı kaldır">×</button>` :
      `${r.config === d.active ? "" : `<button class="ghost sm ct-act" title="Etkinleştir">Aç</button><button class="icon ct-del" title="Konfigürasyonu sil">×</button>`}`}</td></tr>`;
  const hidden = d.columns.length - cols.length;
  const featOpts = (PR ? PR.doc.features || [] : []).map((f) => f.name).filter((n) => !d.columns.includes("$DURUM@" + n));
  box.innerHTML = `
    ${d.sw_table && d.sw_table.exists ? `<p class="warn">Bu belgede bir SolidWorks tasarım tablosu var. Tablo güncellendiğinde buradan yazılan değerlerin üzerine yazabilir; kalıcı değişikliği Excel tablosunda yapın.</p>` : ""}
    <div class="ct-wrap"><table class="grid ct" id="pr-ctab"><tr><th>Konfigürasyon</th>${head}<th></th></tr>
      ${d.rows.map((r) => row(r)).join("")}</table></div>
    <div class="row left ct-tools">
      <button class="ghost sm" id="ct-add">+ Konfigürasyon</button>
      ${hidden > 0 || CT.all ? `<button class="ghost sm" id="ct-all">${CT.all ? "Yalnız önemli ölçüler" : `Tüm ölçüler (+${hidden})`}</button>` : ""}
      ${featOpts.length ? `<select id="ct-feat"><option value="">+ Unsur durumu sütunu…</option>${featOpts.map((n) => `<option>${esc(n)}</option>`).join("")}</select>` : ""}
    </div>
    <div class="row left ct-tools">
      <button class="primary sm" id="ct-apply">Tabloyu uygula</button>
      <button class="ghost sm" id="ct-xls" title="SolidWorks tasarım tablosu düzeninde Excel dosyası">Excel'e aktar</button>
      <button class="ghost sm" id="ct-imp" title="Excel tasarım tablosunu okuyup bu tabloya doldurur">Excel'den al</button>
      ${d.sw_table && d.sw_table.exists ? "" : `<button class="ghost sm" id="ct-ins" title="Tabloyu belgeye SolidWorks tasarım tablosu olarak ekler (Excel gerekir)">Tasarım tablosu olarak ekle</button>`}
    </div>
    <p class="muted">Değer yalnız o satırdaki konfigürasyonda değişir. Yeni satır yeni konfigürasyon olur; uygulamadan sonra her konfigürasyon yeniden oluşturulup hata denetlenir.</p>`;
  const mark = (el) => el.classList.toggle("changed", el.value !== el.dataset.old);
  $$("#pr-ctab input[data-c], #pr-ctab select[data-c]").forEach((el) => { el.oninput = el.onchange = () => mark(el); });
  $$("#pr-ctab .ct-del").forEach((b) => b.onclick = () => b.closest("tr").classList.toggle("deleted"));
  $$("#pr-ctab .ct-drop").forEach((b) => b.onclick = () => b.closest("tr").remove());
  $$("#pr-ctab .ct-act").forEach((b) => b.onclick = async () => {
    const res = await post("/api/tool/activate_configuration", { args: { name: b.closest("tr").dataset.cfg } }).catch(failed);
    toast(res.ok ? "Konfigürasyon etkin: " + esc(res.active) : esc(res.error), res.ok ? "" : "err");
    loadParams();
  });
  $("#ct-add").onclick = () => {
    const base = d.rows.find((r) => r.config === d.active) || d.rows[0];
    let n = d.rows.length + $$("#pr-ctab tr.new").length + 1, name;
    do { name = "Konf" + n++; } while (d.rows.some((r) => r.config === name));
    $("#pr-ctab tbody").insertAdjacentHTML("beforeend", row({ config: name, values: { ...base.values } }, true));
    const tr = $("#pr-ctab tr:last-child");
    $$("input[data-c], select[data-c]", tr).forEach((el) => { el.dataset.old = ""; el.classList.add("changed"); el.oninput = el.onchange = () => {}; });
    $(".ct-drop", tr).onclick = () => tr.remove();
    $(".cfg-in", tr).select();
  };
  $("#ct-all") && ($("#ct-all").onclick = () => { CT.all = !CT.all; renderCfgTable(); });
  $("#ct-feat") && ($("#ct-feat").onchange = (e) => { if (e.target.value) { CT.extra = ["$DURUM@" + e.target.value]; loadCfgTable(); } });
  $("#ct-apply").onclick = applyCfgTable;
  $("#ct-xls").onclick = () => exportCfgTable(false);
  $("#ct-ins") && ($("#ct-ins").onclick = () => exportCfgTable(true));
  $("#ct-imp").onclick = importCfgTable;
}
function ctCollect() {
  const d = CT.data, cols = ctVisible(), rows = [], del = [];
  $$("#pr-ctab tr[data-cfg]").forEach((tr) => {
    if (tr.classList.contains("deleted")) return del.push(tr.dataset.cfg);
    const isNew = tr.classList.contains("new");
    const name = isNew ? $(".cfg-in", tr).value.trim() : tr.dataset.cfg;
    const values = {};
    $$("[data-c]", tr).forEach((el) => { if (!el.disabled && (isNew || el.value !== el.dataset.old)) values[el.dataset.c] = el.value; });
    if (isNew || Object.keys(values).length) rows.push({ config: name, values });
  });
  return { columns: [...new Set([...cols, ...d.columns])], rows, delete: del };
}
async function applyCfgTable() {
  const t = ctCollect();
  if (!t.rows.length && !t.delete.length) return toast("Değişiklik yok");
  if (t.delete.length && !confirm(`${t.delete.join(", ")} konfigürasyonu silinsin mi? (Geri al ile geri alınabilir, belge kaydedilmeden kalıcı olmaz)`)) return;
  const b = $("#ct-apply"); b.disabled = true; b.textContent = "Uygulanıyor…";
  const r = await post("/api/tool/config_table_write", { args: t }).catch(failed);
  b.disabled = false; b.textContent = "Tabloyu uygula";
  if (!r.ok && !r.rebuilt) return toast(esc(r.error), "err");
  const msg = [r.created?.length ? `${r.created.length} yeni konfigürasyon` : "", `${r.cells_set ?? 0} hücre`,
    r.deleted?.length ? `${r.deleted.length} silindi` : "", r.note || "", ...(r.errors || []).map((e) => `${e.config}: ${e.note}`)].filter(Boolean).join(" · ");
  toast(esc(msg), r.ok ? "" : "err");
  loadParams();
}
async function exportCfgTable(insert) {
  if (insert && !confirm("Tablo belgeye SolidWorks tasarım tablosu olarak eklenecek (Excel arka planda açılır). Devam edilsin mi?")) return;
  const r = await post("/api/params/table/export", { columns: ctVisible(), insert }).catch(failed);
  if (!r.ok) return toast(esc(r.error), "err");
  toast(`${insert ? "Tasarım tablosu eklendi" : "Excel'e aktarıldı"}: ${fileLink(r.file)}`);
  if (insert) loadParams();
}
async function importCfgTable() {
  const p = await post("/api/pick", { kind: "file", ext: ".xlsx", title: "Tasarım tablosu (Excel)" }).catch(failed);
  const path = (p.paths || [])[0];
  if (!path) return;
  const r = await post("/api/tool/config_table_import", { args: { path } }).catch(failed);
  if (!r.ok) return toast(esc(r.error), "err");
  const d = CT.data;
  const unknown = r.columns.filter((c) => !c.startsWith("$") && !d.columns.includes(c));
  CT.all = true;
  d.columns = [...new Set([...d.columns, ...r.columns.filter((c) => c.startsWith("$"))])];
  renderCfgTable();
  let added = 0;
  r.rows.forEach((row) => {
    let tr = $$("#pr-ctab tr[data-cfg]").find((x) => x.dataset.cfg === row.config);
    if (!tr) { $("#ct-add").click(); tr = $("#pr-ctab tr:last-child"); $(".cfg-in", tr).value = row.config; added++; }
    Object.entries(row.values).forEach(([c, v]) => {
      const el = $$("[data-c]", tr).find((x) => x.dataset.c === c);
      if (!el || el.disabled) return;
      el.value = c.startsWith("$") ? (String(v).toUpperCase().startsWith("B") ? "B" : "Ç") : String(v);
      el.classList.toggle("changed", el.value !== el.dataset.old);
    });
  });
  toast(`Excel'den ${r.rows.length} satır okundu${added ? `, ${added} yeni konfigürasyon` : ""}${unknown.length ? ` · modelde olmayan sütunlar atlandı: ${esc(unknown.join(", "))}` : ""}. Kontrol edip "Tabloyu uygula"ya basın.`);
}
