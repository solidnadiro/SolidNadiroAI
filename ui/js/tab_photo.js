// Photo-to-CAD sekmesi: görsel yükle, görünüşleri ve ölçüleri kontrol et (Gelişmiş: kutuları düzenle),
// ölçüleri a, b, c… değişkenlerine eşle, parçayı kur
let photoFile = null;
const PV_LABELS = { "": "Otomatik", front: "Ön", top: "Üst", right: "Sağ", left: "Sol", bottom: "Alt", back: "Arka", iso: "İzometri" };
const PV_WHERE = { "top-left": "sol üst", "top-center": "orta üst", "top-right": "sağ üst", "middle-left": "sol orta",
  "middle-center": "orta", "middle-right": "sağ orta", "bottom-left": "sol alt", "bottom-center": "orta alt", "bottom-right": "sağ alt" };
// görünüşler, ölçüler ve kullanıcının düzeltmeleri (koordinatlar orijinal görsel pikselinde)
const PV = { size: [1, 1], views: [], dims: [], vars: {}, skip: new Set(), add: [], edited: false, adv: false, mode: null, sel: null };
const pvKey = (d) => `${d.text}@${Math.round(d.x)},${Math.round(d.y)}`;
const pvNum = (t) => { const m = String(t).match(/\d+(?:[.,]\d+)?/); return m ? parseFloat(m[0].replace(",", ".")) : null; };

const isPdf = (f) => f?.type === "application/pdf" || /\.pdf$/i.test(f?.name || "");
// PDF: sayfalar küçük resim olarak listelenir, seçilen sayfa normal görsel gibi okunur
async function photoPdf(f) {
  const box = $("#photo-pages");
  box.classList.remove("hidden"); box.innerHTML = `<span class="muted">PDF açılıyor…</span>`;
  const fd = new FormData(); fd.append("file", f, f.name || "resim.pdf");
  const r = await api("/api/photo/pdf", { method: "POST", body: fd }).catch(() => ({ ok: false }));
  if (!r.ok) { box.classList.add("hidden"); return toast(esc(r.error || "PDF açılamadı"), "err"); }
  const pick = async (p) => {
    $$("#photo-pages .pv-page").forEach((b) => b.classList.toggle("on", +b.dataset.p === p));
    const res = await fetch(`/api/photo/pdf/${r.id}/${p}`).catch(() => null);
    if (!res || !res.ok) return toast("Sayfa açılamadı", "err");
    const name = (f.name || "resim.pdf").replace(/\.pdf$/i, "") + (r.pages > 1 ? ` s${p}` : "") + ".png";
    photoSet(new File([await res.blob()], name, { type: "image/png" }), true);
  };
  box.innerHTML = r.pages > 1 ? Array.from({ length: r.pages }, (_, i) =>
    `<button type="button" class="pv-page" data-p="${i + 1}"><img loading="lazy" src="/api/photo/pdf/${r.id}/${i + 1}?size=260" alt=""><span>Sayfa ${i + 1}</span></button>`).join("") : "";
  box.classList.toggle("hidden", r.pages < 2);
  box.onclick = (e) => { const b = e.target.closest(".pv-page"); if (b) pick(+b.dataset.p); };
  if (r.pages === 1) pick(1);
  else $("#photo-preview").innerHTML = `<b>${esc(f.name || "PDF")}</b><span class="muted">${r.pages} sayfa: aşağıdan parçanın sayfasını seçin</span>`;
}

function photoSet(f, fromPdf = false) {
  if (isPdf(f)) return photoPdf(f);
  if (!f || !f.type?.startsWith("image/")) return toast("Bir görsel ya da PDF seçin", "err");
  if (!fromPdf) $("#photo-pages").classList.add("hidden");
  PV.unitSet = false;
  photoFile = f;
  Object.assign(PV, { views: [], dims: [], vars: {}, skip: new Set(), add: [], edited: false, mode: null, sel: null });
  $("#photo-preview").innerHTML = `<b>${esc(f.name || "Yapıştırılan resim")}</b><span class="muted">Başka resim için tıklayın ya da sürükleyin</span>`;
  $("#photo-stage").innerHTML = `<div class="pv-wrap"><img src="${URL.createObjectURL(f)}" alt=""><div class="pv-ov"></div></div>`;
  $("#photo-stage").classList.remove("hidden");
  $("#photo-tools").classList.remove("hidden");
  $("#photo-drop").classList.add("has");
  $("#photo-go").disabled = false;
  photoPreview(f, true);
}

// Görünüşleri ve ölçüleri sunucuda bul (Gelişmiş modda kullanıcının kutuları ve eklediği ölçülerle)
let pvSeq = 0;
async function photoPreview(f, first = false) {
  const seq = ++pvSeq, box = $("#photo-check");
  box.className = ""; box.innerHTML = `<span class="sum">${first ? "Görünüşler aranıyor…" : "Kutular yeniden okunuyor…"}</span>`;
  const fd = new FormData();
  fd.append("file", f, f.name || "resim.png");
  const ov = {};
  if (PV.edited) ov.views = PV.views.map((v) => ({ box: v.box, label: v.label || "" }));
  if (PV.add.length) ov.add = PV.add;
  if (ov.views || ov.add) fd.append("overrides", JSON.stringify(ov));
  const r = await api("/api/photo/preview", { method: "POST", body: fd }).catch(() => ({ ok: false }));
  if (seq !== pvSeq || f !== photoFile) return;
  if (!r.ok) { box.classList.add("hidden"); return; }
  const old = PV.vars;
  PV.size = r.size;
  if (!PV.unitSet) $(r.units === "inch" ? "#pu-inch" : "#pu-mm").checked = true;
  $("#photo-unit").classList.remove("hidden"); unitNote();
  if (!PV.edited) PV.views = r.views.map((v) => ({ box: v.box, label: v.label || "", iso: v.iso, where: v.where }));
  PV.dims = [];
  r.views.forEach((v, vi) => v.dims.forEach((d) => PV.dims.push({ ...d, key: pvKey(d), view: vi })));
  // değişkenler: önce kullanıcının atadıkları, yoksa (ilk okumada) öneri; yeni ölçü aynı değerli ölçünün değişkenini alır
  PV.vars = {};
  for (const d of PV.dims) {
    if (old[d.key] !== undefined) PV.vars[d.key] = old[d.key];
    else if (first) PV.vars[d.key] = (r.groups || {})[d.id] || "";
  }
  for (const d of PV.dims) {
    if (PV.vars[d.key] !== undefined) continue;
    const twin = PV.dims.find((o) => o !== d && PV.vars[o.key] && pvNum(o.text) === pvNum(d.text) && o.text.startsWith("R") === d.text.startsWith("R"));
    PV.vars[d.key] = twin ? PV.vars[twin.key] : "";
  }
  PV.groups = r.groups || {};
  const ortho = r.views.filter((v) => !v.iso), iso = r.views.length - ortho.length;
  const used = PV.dims.filter((d) => !PV.skip.has(d.key)).length;
  box.innerHTML = `<span class="sum">${ortho.length} görünüş${iso ? " + 3B resim" : ""} · ${used} ölçü okundu</span>`
    + r.warnings.map((t) => `<div class="warn">${esc(t)}</div>`).join("");
  pvRender(); mapRender();
}

// birim: antetten bulunur, kullanıcı değiştirebilir; ekranda resimdeki sayı kalır, kurulumda mm'ye çevrilir
const pvUnit = () => $("input[name=photo-unit]:checked")?.value || "mm";
const unitNote = () => { $("#photo-unit-note").textContent = pvUnit() === "inch" ? "Ölçüler kurulumda mm'ye çevrilir (× 25,4)" : ""; };
$$("input[name=photo-unit]").forEach((i) => i.onchange = () => { PV.unitSet = true; unitNote(); });

// ---- resim üstü: kutular ve tıklanabilir ölçüler
const pvPct = (v, i) => (100 * v / PV.size[i]).toFixed(3) + "%";
function pvRender() {
  const ov = $("#photo-stage .pv-ov");
  if (!ov) return;
  $("#photo-stage .pv-wrap").classList.toggle("adv", PV.adv);
  const boxes = PV.views.map((v, i) => {
    const [x0, y0, x1, y1] = v.box, lab = v.label ? PV_LABELS[v.label] : (v.iso ? "3B resim" : PV_WHERE[v.where] || "");
    const tools = PV.adv ? `<select class="pv-lab" data-i="${i}">${Object.entries(PV_LABELS).map(([k, t]) =>
      `<option value="${k}" ${k === (v.label || "") ? "selected" : ""}>${t}</option>`).join("")}</select>
      <button class="pv-del" data-i="${i}" title="Kutuyu sil">×</button><span class="pv-rs" data-i="${i}"></span>` : `<span class="pv-tag">${esc(lab)}</span>`;
    return `<div class="pv-box ${v.iso || v.label === "iso" ? "iso" : ""}" data-i="${i}" style="left:${pvPct(x0, 0)};top:${pvPct(y0, 1)};width:${pvPct(x1 - x0, 0)};height:${pvPct(y1 - y0, 1)}">${tools}</div>`;
  }).join("");
  const chips = PV.dims.map((d) => {
    const off = PV.skip.has(d.key), v = PV.vars[d.key];
    return `<span class="pv-dim ${off ? "off" : ""} ${PV.sel === d.key ? "sel" : ""}" data-k="${esc(d.key)}" title="${off ? "Devre dışı" : "Tıkla: değişken ata"}"
      style="left:${pvPct(d.x, 0)};top:${pvPct(d.y, 1)}">${esc(d.text)}${v && !off ? `<b>${esc(v)}</b>` : ""}</span>`;
  }).join("");
  ov.innerHTML = boxes + chips;
}

function pvPoint(e) {
  const r = $("#photo-stage .pv-wrap").getBoundingClientRect();
  return [Math.max(0, Math.min(PV.size[0], (e.clientX - r.left) / r.width * PV.size[0])),
          Math.max(0, Math.min(PV.size[1], (e.clientY - r.top) / r.height * PV.size[1]))];
}

let pvTimer = 0;
const pvReread = () => { clearTimeout(pvTimer); pvTimer = setTimeout(() => photoFile && photoPreview(photoFile), 350); };

// sürükle (taşı), köşeden boyutlandır, boş yere sürükleyerek yeni kutu çiz; "Ölçü ekle" modunda tıkla
let pvDrag = null;
$("#photo-stage").addEventListener("mousedown", (e) => {
  if (!PV.adv || e.button !== 0 || e.target.closest(".pv-dim, select, button, input")) return;
  const p = pvPoint(e);
  if (PV.mode) {  // elle ölçü ekle: tıklanan yerde küçük kutuya değeri yaz, Enter
    e.preventDefault();
    const mode = PV.mode; PV.mode = null; pvModeBtns();
    $(".pv-newdim")?.remove();
    const inp = document.createElement("input");
    inp.className = "pv-newdim"; inp.placeholder = mode === "v" ? "dikey, ör. 10" : "yatay, ör. 10";
    inp.style.left = pvPct(p[0], 0); inp.style.top = pvPct(p[1], 1);
    $("#photo-stage .pv-ov").appendChild(inp);
    setTimeout(() => inp.focus(), 0);
    let done = false;
    const commit = (ok) => {
      if (done) return; done = true;
      const val = inp.value.trim(); inp.remove();
      if (!ok || !/\d/.test(val)) return;
      PV.add.push({ text: val.replace(/^[Φφ⌀]/, "Ø"), x: Math.round(p[0]), y: Math.round(p[1]), vertical: mode === "v" });
      pvReread();
    };
    inp.addEventListener("keydown", (k) => { if (k.key === "Enter") commit(true); if (k.key === "Escape") commit(false); });
    inp.addEventListener("blur", () => commit(true));
    return;
  }
  e.preventDefault();
  const bx = e.target.closest(".pv-box"), i = bx ? +bx.dataset.i : -1;
  if (e.target.classList.contains("pv-rs")) pvDrag = { kind: "size", i, p };
  else if (i >= 0) pvDrag = { kind: "move", i, p, box: [...PV.views[i].box] };
  else { PV.views.push({ box: [p[0], p[1], p[0], p[1]], label: "" }); pvDrag = { kind: "new", i: PV.views.length - 1, p }; }
});
document.addEventListener("mousemove", (e) => {
  if (!pvDrag) return;
  const p = pvPoint(e), v = PV.views[pvDrag.i];
  if (pvDrag.kind === "move") {
    const dx = p[0] - pvDrag.p[0], dy = p[1] - pvDrag.p[1], b = pvDrag.box;
    v.box = [b[0] + dx, b[1] + dy, b[2] + dx, b[3] + dy];
  } else if (pvDrag.kind === "size") {
    v.box = [v.box[0], v.box[1], Math.max(v.box[0] + 8, p[0]), Math.max(v.box[1] + 8, p[1])];
  } else {
    v.box = [Math.min(pvDrag.p[0], p[0]), Math.min(pvDrag.p[1], p[1]), Math.max(pvDrag.p[0], p[0]), Math.max(pvDrag.p[1], p[1])];
  }
  pvRender();
});
document.addEventListener("mouseup", () => {
  if (!pvDrag) return;
  const v = PV.views[pvDrag.i];
  if (pvDrag.kind === "new" && (v.box[2] - v.box[0] < 12 || v.box[3] - v.box[1] < 12)) PV.views.splice(pvDrag.i, 1);
  else { v.box = v.box.map(Math.round); PV.edited = true; pvReread(); }
  pvDrag = null; pvRender();
});
$("#photo-stage").addEventListener("change", (e) => {
  const s = e.target.closest(".pv-lab");
  if (s) { PV.views[+s.dataset.i].label = s.value; PV.edited = true; pvReread(); }
});
$("#photo-stage").addEventListener("click", (e) => {
  const del = e.target.closest(".pv-del");
  if (del) { PV.views.splice(+del.dataset.i, 1); PV.edited = true; pvRender(); return pvReread(); }
  const c = e.target.closest(".pv-dim");
  if (c) pvSelect(c.dataset.k, true);
});

function pvSelect(k, focus) {
  PV.sel = k; pvRender();
  $$("#photo-map tr[data-k]").forEach((tr) => tr.classList.toggle("sel", tr.dataset.k === k));
  const inp = $(`#photo-map tr[data-k="${CSS.escape(k)}"] input.var`);
  if (focus && inp) { inp.scrollIntoView({ block: "nearest" }); inp.focus(); inp.select(); }
}

// ---- ölçü eşleme tablosu: değer, görünüş, yön, değişken, kullan
function pvDir(d) { return d.text.startsWith("Ø") ? "çap" : d.text.startsWith("R") ? "yarıçap" : d.vertical ? "dikey" : "yatay"; }
function mapRender() {
  const box = $("#photo-map");
  if (!PV.dims.length) { box.classList.add("hidden"); return; }
  box.classList.remove("hidden");
  const vname = (i) => { const v = PV.views[i] || {}; return v.label ? PV_LABELS[v.label] : PV_WHERE[v.where] || `Görünüş ${i + 1}`; };
  $("#photo-map tbody").innerHTML = PV.dims.map((d) => {
    const off = PV.skip.has(d.key);
    return `<tr data-k="${esc(d.key)}" class="${off ? "off" : ""} ${PV.sel === d.key ? "sel" : ""}">
      <td class="val">${esc(d.text)}</td><td>${esc(vname(d.view))}</td><td>${pvDir(d)}</td>
      <td><input class="var" value="${esc(PV.vars[d.key] || "")}" maxlength="12" placeholder="—" ${off ? "disabled" : ""}></td>
      <td><input type="checkbox" class="use" ${off ? "" : "checked"} title="Kapalı ölçü modele girmez (ör. gizli/ince çizgi)"></td></tr>`;
  }).join("");
  const n = new Set(PV.dims.filter((d) => !PV.skip.has(d.key)).map((d) => PV.vars[d.key]).filter(Boolean)).size;
  $("#photo-map .cnt").textContent = n ? `${n} değişken` : "değişken yok";
}
$("#photo-map").addEventListener("input", (e) => {
  const tr = e.target.closest("tr[data-k]");
  if (!tr || !e.target.classList.contains("var")) return;
  const v = e.target.value.trim();
  e.target.classList.toggle("bad", !!v && !/^[A-Za-z_][A-Za-z0-9_]*$/.test(v));
  PV.vars[tr.dataset.k] = v; pvRender();
});
$("#photo-map").addEventListener("change", (e) => {
  const tr = e.target.closest("tr[data-k]");
  if (tr && e.target.classList.contains("use")) {
    e.target.checked ? PV.skip.delete(tr.dataset.k) : PV.skip.add(tr.dataset.k);
    pvRender(); mapRender();
  } else if (tr) mapRender();
});
$("#photo-map").addEventListener("focusin", (e) => { const tr = e.target.closest("tr[data-k]"); if (tr) pvSelect(tr.dataset.k, false); });
// kutuların içindeki ölçüleri yeniden oku (büyütülmüş kırpıntılarda); harfler ve kapatılanlar anahtarla korunur
$("#photo-refresh").onclick = async () => {
  if (!photoFile) return;
  const btn = $("#photo-refresh"); btn.disabled = true; btn.textContent = "Okunuyor…";
  const before = PV.dims.length;
  PV.edited = true;
  await photoPreview(photoFile);
  btn.disabled = false; btn.textContent = "Ölçü eşlemeyi güncelle";
  const n = PV.dims.length - before;
  toast(n > 0 ? `${n} yeni ölçü bulundu` : "Yeni ölçü bulunamadı; eksik ölçüyü + Yatay/Dikey ölçü ile ekleyebilirsiniz");
};
$("#photo-suggest").onclick = () => { for (const d of PV.dims) PV.vars[d.key] = PV.groups?.[d.id] || ""; pvRender(); mapRender(); };
$("#photo-clearvars").onclick = () => { for (const d of PV.dims) PV.vars[d.key] = ""; pvRender(); mapRender(); };

// değişkenler: {a: 25, b: 50}; aynı değişkene farklı değerler atandıysa hata
function pvVariables() {
  const out = {}, kinds = {}, bad = [];
  for (const d of PV.dims) {
    const v = PV.vars[d.key], n = pvNum(d.text);
    if (!v || PV.skip.has(d.key) || n == null) continue;
    if (!/^[A-Za-z_][A-Za-z0-9_]*$/.test(v)) { bad.push(`"${v}" geçerli bir ad değil`); continue; }
    const k = /^R/i.test(d.text) ? "R" : /^[Ø⌀]/.test(d.text) ? "Ø" : "";
    if (out[v] !== undefined && Math.abs(out[v] - n) > 1e-6) bad.push(`${v} değişkenine farklı ölçüler atandı (${out[v]} ve ${n})`);
    else if (kinds[v] !== undefined && kinds[v] !== k) bad.push(`${v} hem çap/yarıçap hem uzunluk olarak atandı; ayrı harf verin`);
    else { out[v] = n; kinds[v] = k; }
  }
  return { vars: out, kinds, bad };
}

// ---- Gelişmiş mod
function pvModeBtns() {
  $("#photo-addh").classList.toggle("on", PV.mode === "h");
  $("#photo-addv").classList.toggle("on", PV.mode === "v");
  $("#photo-stage .pv-wrap")?.classList.toggle("adding", !!PV.mode);
}
$("#photo-adv").onchange = (e) => {
  PV.adv = e.target.checked; PV.mode = null;
  $("#photo-advtools").classList.toggle("hidden", !PV.adv);
  pvModeBtns(); pvRender();
};
$("#photo-addh").onclick = () => { PV.mode = PV.mode === "h" ? null : "h"; pvModeBtns(); };
$("#photo-addv").onclick = () => { PV.mode = PV.mode === "v" ? null : "v"; pvModeBtns(); };
$("#photo-auto").onclick = () => { PV.edited = false; PV.add = []; PV.skip.clear(); if (photoFile) photoPreview(photoFile, true); };

// Görsel kontrol ayarı (sunucuda saklanır)
api("/api/agent/settings").then((r) => { $("#photo-visual").checked = !!r.visual_check; }).catch(() => {});
$("#photo-visual").onchange = (e) => post("/api/agent/settings", { visual_check: e.target.checked }).catch(failed);
$("#photo-file").onchange = (e) => photoSet(e.target.files[0]);
const pd = $("#photo-drop");
["dragover", "dragenter"].forEach((t) => pd.addEventListener(t, (e) => { e.preventDefault(); pd.classList.add("over"); }));
["dragleave", "drop"].forEach((t) => pd.addEventListener(t, (e) => { e.preventDefault(); pd.classList.remove("over"); }));
pd.addEventListener("drop", (e) => photoSet(e.dataTransfer.files[0]));
document.addEventListener("paste", (e) => {
  if ($("#view-photo").classList.contains("hidden")) return;
  const it = [...(e.clipboardData?.items || [])].find((i) => i.type.startsWith("image/"));
  if (it) photoSet(it.getAsFile());
});

function photoStatus(text, kind = "") {
  const s = $("#photo-status");
  s.className = "status-line " + kind; s.textContent = text;
  s.classList.toggle("hidden", !text);
}

$("#photo-method").value = localStorage.getItem("nf.photoMethod3") || "model";
$("#photo-method").onchange = (e) => localStorage.setItem("nf.photoMethod3", e.target.value);
$("#photo-go").onclick = async () => {
  if (!photoFile || NF.busy) return;
  const fd = new FormData();
  fd.append("file", photoFile, photoFile.name || "resim.png");
  fd.append("hint", $("#photo-hint").value.trim());
  const { vars, kinds, bad } = pvVariables();
  if (bad.length && $("#photo-usevars").checked) return toast(esc(bad[0]), "err");
  const ov = {};
  if (PV.edited) ov.views = PV.views.map((v) => ({ box: v.box, label: v.label || "" }));
  if (PV.add.length) ov.add = PV.add;
  if (PV.skip.size) ov.skip = PV.dims.filter((d) => PV.skip.has(d.key)).map((d) => ({ text: d.text, x: d.x, y: d.y }));
  if ($("#photo-usevars").checked && Object.keys(vars).length) { ov.vars = vars; ov.var_kinds = kinds; }
  ov.units = pvUnit();
  ov.method = $("#photo-method").value;  // seçilen yöntem tek başına çalışır (otomatik geri dönüş yok)
  fd.append("overrides", JSON.stringify(ov));
  $("#photo-review").innerHTML = "";
  NF.photoActive = true;
  NF.live.photo = makeLive();
  NF.live.photo.title(ov.method === "model" ? "Model resmi okuyacak…" : "Resim okunuyor…");
  $("#photo-review").appendChild(NF.live.photo.el);
  setBusy(true);
  photoStatus("", "");
  const r = await api("/api/photo", { method: "POST", body: fd }).catch(failed);
  if (!r.ok) { NF.live.photo.finish(false, r.error || "Gönderilemedi"); NF.photoActive = false; setBusy(false); }
};

// Ajan olayları bu sekmede de izlenir (sohbete de yazılır)
// adımlar ve model çağrıları canlı kartta (core.js makeLive) görünür
NF.on("approval", (ev) => {
  if (!(ev.kind === "dims" && NF.photoActive)) return;
  photoStatus("Okunan ölçüleri kontrol et, gerekirse düzelt ve \"Modeli oluştur\"a bas.", "");
  showApproval(ev, $("#photo-review"));
});

NF.on("assistant", (ev) => {
  if (!NF.photoActive) return;
  const d = document.createElement("div"); d.className = "msg assistant"; d.textContent = ev.text;
  $("#photo-review").appendChild(d);
});
NF.on("done", () => {
  if (!NF.photoActive) return;
  if (!$("#photo-review .approval .act button:not([disabled])")) {
    NF.live.photo?.finish(true, "Bitti. Parça SolidWorks'te.");
    NF.photoActive = false;
  }
});
NF.on("error", (ev) => { if (NF.photoActive) { NF.live.photo?.finish(false, "Hata"); NF.photoActive = false; photoStatus(ev.text, "err"); } });
