// Render Stüdyosu: hiçbir terim bilmeden, resimli kartlarla seçip tek tıkla render.
// Renk ve malzeme SolidWorks görünümünden gelir; istenen parçaya burada başka malzeme/renk atanır.
const RD = { opts: null, sel: {}, job: null, dlJob: null, parts: null, open: null };
const RD_KEY = "nf.render";
const RD_MAT_KEY = "nf.render.mat";

// ---- küçük çizimler: yönü gösteren küp (ön yüz kırmızı, üst yüz açık)
function cubeSvg(dir, up = [0, 1, 0], persp = 0, size = 64) {
  const norm = (v) => { const l = Math.hypot(...v) || 1; return v.map((x) => x / l); };
  const cross = (a, b) => [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]];
  const dot = (a, b) => a[0] * b[0] + a[1] * b[1] + a[2] * b[2];
  const z = norm(dir);
  let u = up;
  if (Math.abs(dot(norm(u), z)) > 0.99) u = [0, 0, -1];
  const x = norm(cross(u, z)), y = cross(z, x);
  const V = [];
  for (const a of [-1, 1]) for (const b of [-1, 1]) for (const c of [-1, 1]) V.push([a, b, c]);
  const P = V.map((v) => {
    const k = persp ? persp / (persp - dot(v, z)) : 1;
    return [dot(v, x) * k, -dot(v, y) * k, dot(v, z)];
  });
  const faces = [ // [köşe sırası, normal, renk]
    [[0, 1, 3, 2], [-1, 0, 0], "var(--rd-side)"], [[4, 6, 7, 5], [1, 0, 0], "var(--rd-side)"],
    [[0, 4, 5, 1], [0, -1, 0], "var(--rd-bottom)"], [[2, 3, 7, 6], [0, 1, 0], "var(--rd-top)"],
    [[0, 2, 6, 4], [0, 0, -1], "var(--rd-back)"], [[1, 5, 7, 3], [0, 0, 1], "var(--accent)"],
  ];
  const vis = faces.filter((f) => dot(f[1], z) > 0.02)
    .sort((a, b) => a[0].reduce((s, i) => s + P[i][2], 0) - b[0].reduce((s, i) => s + P[i][2], 0));
  const pts = P.map((p) => [p[0], p[1]]);
  const xs = pts.map((p) => p[0]), ys = pts.map((p) => p[1]);
  const span = Math.max(Math.max(...xs) - Math.min(...xs), Math.max(...ys) - Math.min(...ys)) || 1;
  const s = (size * 0.74) / span, cx = (Math.max(...xs) + Math.min(...xs)) / 2, cy = (Math.max(...ys) + Math.min(...ys)) / 2;
  const T = (p) => `${(size / 2 + (p[0] - cx) * s).toFixed(1)},${(size / 2 + (p[1] - cy) * s).toFixed(1)}`;
  return `<svg viewBox="0 0 ${size} ${size}" width="${size}" height="${size}" aria-hidden="true">` +
    vis.map((f) => `<polygon points="${f[0].map((i) => T(pts[i])).join(" ")}" fill="${f[2]}" stroke="var(--rd-edge)" stroke-width="1" stroke-linejoin="round"/>`).join("") + "</svg>";
}
const screenSvg = () => `<svg viewBox="0 0 64 64" width="56" height="56" aria-hidden="true"><rect x="8" y="12" width="48" height="32" rx="3" fill="none" stroke="var(--rd-edge)" stroke-width="2"/><path d="M24 52h16M32 44v8" stroke="var(--rd-edge)" stroke-width="2"/>` +
  `<g transform="translate(20 14) scale(.44)">${cubeSvg([0.75, 0.42, 1]).replace(/^<svg[^>]*>|<\/svg>$/g, "")}</g></svg>`;
const ENV_SWATCH = {
  studio: "linear-gradient(#fff,#e9ecf0)", studio_grey: "linear-gradient(#8a8d93,#6d7076)",
  showroom: "radial-gradient(circle at 50% 85%,#3a3d44,#050506 70%)", workshop: "linear-gradient(#b9ab8c,#7d7466)",
  outdoor: "linear-gradient(#8fb3d9 55%,#9a9486 55%)",
};
const LENS_PERSP = { wide: 2.4, natural: 3.4, normal: 5, tele: 9, ortho: 0 };
const ASPECT_ICON = (a) => {
  const [w, h] = a.split(":").map(Number), k = 20 / Math.max(w, h);
  return `<svg viewBox="0 0 24 24" width="22" height="22" aria-hidden="true"><rect x="${12 - w * k / 2}" y="${12 - h * k / 2}" width="${w * k}" height="${h * k}" rx="2" fill="none" stroke="currentColor" stroke-width="1.6"/></svg>`;
};

// Tam karşıdan görünüşlerde (ön, sağ, üst...) küp düz kare görünür: simge için hafif eğilir ki yön okunsun.
function iconDir(d) {
  if (d.filter((v) => Math.abs(v) > 1e-6).length !== 1) return d;
  const i = d.findIndex((v) => Math.abs(v) > 1e-6);
  const t = [...d];
  if (i !== 1) t[1] = 0.32; else t[2] = 0.32;
  if (i !== 0) t[0] = 0.28; else t[2] = 0.28;
  return t;
}

function rdCards(id, items, key, thumb) {
  const multi = key === "angle" && RD.sel.multi;
  const on = (k) => multi ? (RD.sel.angles || []).includes(k) : RD.sel[key] === k;
  $(id).innerHTML = Object.entries(items).map(([k, v]) => {
    const n = multi ? (RD.sel.angles || []).indexOf(k) + 1 : 0;
    return `<button class="rd-card${on(k) ? " on" : ""}" data-k="${k}" title="${esc(v.desc || "")}">` +
      (n ? `<i class="rd-n">${n}</i>` : "") + `<span class="rd-thumb">${thumb(k, v)}</span><b>${esc(v.title)}</b></button>`;
  }).join("");
  $$(id + " .rd-card").forEach((b) => b.onclick = () => {
    const k = b.dataset.k;
    if (multi) {
      const a = RD.sel.angles || [];
      RD.sel.angles = a.includes(k) ? a.filter((x) => x !== k) : [...a, k];
      if (RD.sel.angles.length) RD.sel.angle = RD.sel.angles[0];
    } else RD.sel[key] = k;
    rdSave(); rdRender();
  });
}

function rdSave() { localStorage.setItem(RD_KEY, JSON.stringify(RD.sel)); }

function rdRender() {
  const o = RD.opts;
  if (!o) return;
  rdCards("#rd-angles", o.angles, "angle", (k, v) => k === "screen" ? screenSvg() : cubeSvg(iconDir(v.dir), v.up || [0, 1, 0], 0, 52));
  rdCards("#rd-lenses", o.lenses, "lens", (k) => cubeSvg([0.75, 0.42, 1], [0, 1, 0], LENS_PERSP[k] ?? 5, 52));
  rdCards("#rd-envs", o.envs, "env", (k) => `<span class="rd-swatch" style="background:${ENV_SWATCH[k] || "#888"}"></span>`);
  const desc = (id, item) => { $(id).textContent = item?.desc || ""; };
  desc("#rd-angle-desc", o.angles[RD.sel.angle]);
  desc("#rd-lens-desc", o.lenses[RD.sel.lens]);
  desc("#rd-env-desc", o.envs[RD.sel.env]);
  $("#rd-quality").innerHTML = Object.entries(o.quality).map(([k, v]) =>
    `<button class="${RD.sel.quality === k ? "on" : ""}" data-k="${k}">${esc(v.title)}</button>`).join("");
  $$("#rd-quality button").forEach((b) => b.onclick = () => { RD.sel.quality = b.dataset.k; rdSave(); rdRender(); });
  desc("#rd-quality-desc", o.quality[RD.sel.quality]);
  $("#rd-aspects").innerHTML = o.aspects.map((a) =>
    `<button class="${RD.sel.aspect === a ? "on" : ""}" data-k="${a}" title="${a}">${ASPECT_ICON(a)}<span>${a}</span></button>`).join("");
  $$("#rd-aspects button").forEach((b) => b.onclick = () => { RD.sel.aspect = b.dataset.k; rdSave(); rdRender(); });
  for (const k of ["transparent", "dof", "floor"]) $("#rd-" + k).checked = !!RD.sel[k];
  $("#rd-keep_frame").checked = RD.sel.keep_frame !== false;
  $("#rd-multi").checked = !!RD.sel.multi;
  rdBgRow();
  $("#rd-dof").disabled = RD.sel.lens === "ortho";
  const many = RD.sel.multi ? (RD.sel.angles || []) : [];
  const angTitle = many.length > 1 ? { title: `${many.length} açı` } : o.angles[RD.sel.angle];
  const parts = [angTitle, o.lenses[RD.sel.lens], o.envs[RD.sel.env], o.quality[RD.sel.quality]];
  $("#rd-summary").textContent = parts.filter(Boolean).map((x) => x.title).join(" · ");
  $("#rd-go").textContent = many.length > 1 ? `${many.length} açıyı render al` : "Render al";
}

function rdBlender(b) {
  const ok = b.installed;
  $("#rd-setup").classList.toggle("hidden", ok);
  $("#rd-main").classList.toggle("hidden", !ok);
  if (!ok) $("#rd-dl").textContent = `Render motorunu indir (${b.download_mb} MB)`;
  $("#rd-hdri").classList.toggle("hidden", !ok || !b.hdri_missing);
  if (ok && b.hdri_missing) $("#rd-hdri-dl").textContent = `İndir (${b.download_mb} MB)`;
}

// ---------------------------------------------------------------- malzeme ve renk
// Seçimler belge yoluna göre saklanır: {"<belge>": {"<parça kimliği | file:yol>": {preset, color:"#rrggbb"}}}
const RAL = [["9005", "#0a0a0a", "Siyah"], ["9010", "#f1ede1", "Beyaz"], ["7035", "#c5c7c4", "Açık gri"],
  ["7016", "#383e42", "Antrasit"], ["3020", "#bb1e10", "Trafik kırmızı"], ["5010", "#0e4c92", "Mavi"],
  ["6005", "#0f4336", "Yeşil"], ["1023", "#f0ca00", "Sarı"], ["2004", "#e75b12", "Turuncu"], ["8017", "#45322e", "Kahve"]];
const rgbHex = (c) => "#" + (c || [0.7, 0.7, 0.7]).map((x) => Math.round(Math.max(0, Math.min(1, x)) * 255).toString(16).padStart(2, "0")).join("");
const hexRgb = (h) => [1, 3, 5].map((i) => parseInt(h.slice(i, i + 2), 16) / 255);
const shade = (hex, k) => rgbHex(hexRgb(hex).map((x) => x * k));

function matStore() { try { return JSON.parse(localStorage.getItem(RD_MAT_KEY) || "{}"); } catch { return {}; } }
function docMats() { return (RD.parts && matStore()[RD.parts.path || RD.parts.title]) || {}; }
function setDocMats(m) {
  const all = matStore(), k = RD.parts.path || RD.parts.title;
  if (Object.keys(m).length) all[k] = m; else delete all[k];
  localStorage.setItem(RD_MAT_KEY, JSON.stringify(all));
}
const fileKey = (it) => "file:" + String(it.file || "").toLowerCase();

// Parçanın şu anki malzemesi: kendi seçimi > aynı dosyanın tüm kopyaları > SolidWorks'ten otomatik
function effective(it) {
  const m = docMats(), own = m[it.id], all = it.file ? m[fileKey(it)] : null;
  const pick = own || all;
  const auto = { preset: it.auto.preset, color: rgbHex(it.auto.color) };
  if (!pick) return { ...auto, src: "auto" };
  const p = RD.opts.materials.presets[pick.preset] || RD.opts.materials.presets[auto.preset];
  const color = p.colorable ? (pick.color || (pick.preset === auto.preset ? auto.color : rgbHex(p.color))) : rgbHex(p.color);
  return { preset: pick.preset, color, src: own ? "own" : "all", texture: pick.texture, tex_scale: pick.tex_scale, image: pick.image,
    transp: pick.transp || 0, see: pick.see || "ghost" };
}

function swatchCss(preset, hex) {
  const p = RD.opts.materials.presets[preset] || {};
  if (p.group === "metal") {
    return `linear-gradient(135deg, ${shade(hex, 0.45)} 0%, ${shade(hex, 1.05)} 38%, ${shade(hex, 0.75)} 52%, ${shade(hex, 1.15)} 70%, ${shade(hex, 0.55)} 100%)`;
  }
  if (/gloss|metallic|acrylic|glass/.test(preset)) return `radial-gradient(circle at 32% 28%, ${shade(hex, 1.6)} 0 8%, ${hex} 30%, ${shade(hex, 0.6)} 100%)`;
  return `radial-gradient(circle at 35% 30%, ${shade(hex, 1.15)}, ${shade(hex, 0.8)})`;
}

async function rdParts(keepOpen = false) {
  $("#rd-parts").innerHTML = `<p class="muted">SolidWorks'ten okunuyor…</p>`;
  const r = await api("/api/render/parts").catch(() => null);
  if (!r || !r.ok) {
    RD.parts = null;
    $("#rd-parts").innerHTML = `<p class="muted">${esc((r && r.error) || "SolidWorks'e ulaşılamadı")}. Bir parça ya da montaj açıp Yenile'ye basın.</p>`;
    return;
  }
  RD.parts = r;
  if (!keepOpen) RD.open = r.items.length === 1 ? r.items[0].id : null;
  rdPartsRender();
}

function rdPartsRender() {
  const r = RD.parts, P = RD.opts.materials.presets;
  if (!r) return;
  if (!r.items.length) { $("#rd-parts").innerHTML = `<p class="muted">Modelde görünen parça yok.</p>`; return; }
  const counts = {};
  for (const it of r.items) if (it.file) counts[fileKey(it)] = (counts[fileKey(it)] || 0) + 1;
  const changed = r.items.filter((it) => effective(it).src !== "auto").length;
  $("#rd-parts").innerHTML = (r.items.length > 1 ? `<div class="rd-parts-top muted"><span>${esc(r.title)} · ${r.items.length} ${r.kind === "assembly" ? "bileşen" : "gövde"}</span>` +
    (changed ? `<button class="link" id="rd-reset-all">Tümünü SolidWorks'e döndür</button>` : "") + `</div>` : "") +
    r.items.map((it) => {
      const e = effective(it), open = RD.open === it.id;
      return `<div class="rd-part${open ? " open" : ""}" data-id="${esc(it.id)}">
        <button class="rd-part-row" data-id="${esc(it.id)}">
          <span class="rd-dot${e.transp ? " see" : ""}" style="background:${swatchCss(e.preset, e.color)}${e.transp ? `;opacity:${(1 - e.transp * 0.8).toFixed(2)}` : ""}"></span>
          <span class="rd-part-name">${esc(it.label)}${counts[fileKey(it)] > 1 ? ` <i class="muted">×${counts[fileKey(it)]}</i>` : ""}</span>
          <span class="rd-part-mat ${e.src !== "auto" ? "set" : ""}">${esc(P[e.preset]?.title || e.preset)}${e.transp ? ` · %${Math.round(e.transp * 100)} saydam` : ""}</span>
          <span class="rd-part-go">${open ? "Kapat" : "Ata"}</span>
        </button>
        ${open ? rdPicker(it, e, counts[fileKey(it)] > 1) : ""}
      </div>`;
    }).join("");
  $$("#rd-parts .rd-part-row").forEach((b) => b.onclick = () => { RD.open = RD.open === b.dataset.id ? null : b.dataset.id; rdPartsRender(); });
  const ra = $("#rd-reset-all");
  if (ra) ra.onclick = () => { setDocMats({}); rdPartsRender(); };
  if (RD.open) rdPickerWire(r.items.find((it) => it.id === RD.open));
}

function rdPicker(it, e, many) {
  const { groups, presets } = RD.opts.materials;
  const p = presets[e.preset] || {};
  const m = docMats(), allOn = many && !m[it.id];
  return `<div class="rd-picker">
    ${Object.entries(groups).map(([g, gt]) => `<div class="rd-label">${esc(gt)}</div><div class="rd-mats">` +
      Object.entries(presets).filter(([, v]) => v.group === g).map(([k, v]) => {
        const c = k === e.preset ? e.color : (k === it.auto.preset ? rgbHex(it.auto.color) : rgbHex(v.color));
        return `<button class="rd-mat${k === e.preset ? " on" : ""}" data-k="${k}" title="${esc(v.title)}">
          <span class="rd-dot lg" style="background:${swatchCss(k, c)}"></span><span>${esc(v.title)}</span></button>`;
      }).join("") + `</div>`).join("")}
    <div class="rd-colors${p.colorable ? "" : " off"}">
      <div class="rd-label">Renk ${p.colorable ? "" : `<span class="muted">(${esc(p.title || "")} kendi rengindedir)</span>`}</div>
      <div class="rd-color-row">
        ${RAL.map(([n, h, t]) => `<button class="rd-ral${h === e.color ? " on" : ""}" data-h="${h}" title="RAL ${n} ${t}" style="background:${h}"></button>`).join("")}
        <label class="rd-custom" title="Başka bir renk seç"><input type="color" value="${e.color}"><span>Diğer</span></label>
      </div>
    </div>
    <div class="rd-label">Yüzey dokusu</div>
    <div class="rd-texs">${Object.entries(RD.opts.materials.textures || {}).map(([k, v]) =>
      `<button class="rd-tex${(e.texture || "none") === k ? " on" : ""}" data-t="${k}" title="${esc(v.desc)}"><span class="rd-tex-i t-${k}"></span><span>${esc(v.title)}</span></button>`).join("")}</div>
    ${(e.texture || "none") !== "none" ? `<div class="rd-tex-opts">
      ${e.texture === "image" ? `<button class="ghost sm rd-tex-img">${e.image ? "Resmi değiştir" : "Resim seç…"}</button><code class="rd-tex-path" title="${esc(e.image || "")}">${esc((e.image || "").split(/[\\/]/).pop() || "seçilmedi")}</code>` : ""}
      <label>Desen boyutu <input type="range" class="rd-tex-scale" min="0.25" max="4" step="0.25" value="${e.tex_scale || 1}"><span>${e.tex_scale || 1}×</span></label>
    </div>` : ""}
    <div class="rd-label">Saydamlık</div>
    <div class="rd-see">
      <label class="rd-see-amt"><span class="rd-see-t">${e.transp ? "Saydam" : "Opak"}</span><input type="range" class="rd-see-scale" min="0" max="90" step="5" value="${Math.round((e.transp || 0) * 100)}"><span class="rd-see-v">%${Math.round((e.transp || 0) * 100)}</span></label>
      ${e.transp ? `<div class="rd-see-styles">${Object.entries(RD.opts.materials.see_styles || {}).map(([k, v]) =>
        `<button class="rd-see-b${(e.see || "ghost") === k ? " on" : ""}" data-s="${k}" title="${esc(v.desc)}"><span class="rd-see-i s-${k}" style="--c:${e.color}"></span><span>${esc(v.title)}</span></button>`).join("")}</div>
      <p class="muted rd-see-hint">${esc((RD.opts.materials.see_styles || {})[e.see || "ghost"]?.desc || "")}</p>` : ""}
    </div>
    <div class="rd-picker-foot">
      ${many ? `<label class="check"><input type="checkbox" class="rd-all" ${allOn ? "checked" : ""}> Bu parçanın tüm kopyalarına uygula</label>` : "<span></span>"}
      <span class="muted rd-auto">SolidWorks: ${esc(presets[it.auto.preset]?.title || "")}${it.auto.why ? " · " + esc(it.auto.why) : ""}</span>
      ${e.src !== "auto" ? `<button class="ghost sm rd-revert">SolidWorks'teki gibi</button>` : ""}
    </div>
  </div>`;
}

function rdPickerWire(it) {
  if (!it) return;
  const box = $(`#rd-parts .rd-part[data-id="${CSS.escape(it.id)}"] .rd-picker`);
  if (!box) return;
  const counts = RD.parts.items.filter((x) => x.file && fileKey(x) === fileKey(it)).length;
  const set = (patch) => {
    const m = docMats(), e = effective(it);
    const useAll = counts > 1 && $(".rd-all", box)?.checked;
    const key = useAll ? fileKey(it) : it.id;
    const next = { preset: e.preset, color: e.color, texture: e.texture, tex_scale: e.tex_scale, image: e.image,
      transp: e.transp, see: e.see, ...patch };
    if (useAll) delete m[it.id];
    m[key] = next;
    setDocMats(m);
    rdPartsRender();
  };
  $$(".rd-mat", box).forEach((b) => b.onclick = () => {
    const P = RD.opts.materials.presets[b.dataset.k], e = effective(it);
    // renkli malzemeye geçerken mevcut renk korunur (boya -> toz boya gibi); metaller kendi rengini alır
    const keep = P.colorable && RD.opts.materials.presets[e.preset]?.colorable;
    set({ preset: b.dataset.k, color: keep ? e.color : (b.dataset.k === it.auto.preset ? rgbHex(it.auto.color) : rgbHex(P.color)) });
  });
  $$(".rd-ral", box).forEach((b) => b.onclick = () => set({ color: b.dataset.h }));
  $$(".rd-tex", box).forEach((b) => b.onclick = async () => {
    const t = b.dataset.t, e = effective(it);
    if (t === "image" && !e.image) {
      const r = await post("/api/pick", { kind: "file", title: "Doku resmi seç (PNG/JPG)", ext: ".jpg" }).catch(() => null);
      if (!r || !r.ok || !r.paths.length) return;
      return set({ texture: "image", image: r.paths[0] });
    }
    set({ texture: t });
  });
  const ti = $(".rd-tex-img", box);
  if (ti) ti.onclick = async () => {
    const r = await post("/api/pick", { kind: "file", title: "Doku resmi seç (PNG/JPG)", ext: ".jpg" }).catch(() => null);
    if (r && r.ok && r.paths.length) set({ texture: "image", image: r.paths[0] });
  };
  const sv = $(".rd-see-scale", box);
  if (sv) {
    sv.oninput = () => { $(".rd-see-v", box).textContent = "%" + sv.value; };
    sv.onchange = () => set({ transp: parseInt(sv.value, 10) / 100 });
  }
  $$(".rd-see-b", box).forEach((b) => b.onclick = () => set({ see: b.dataset.s }));
  const ts = $(".rd-tex-scale", box);
  if (ts) ts.onchange = () => set({ tex_scale: parseFloat(ts.value) });
  const ci = $(".rd-custom input", box);
  ci.onchange = () => set({ color: ci.value });
  const all = $(".rd-all", box);
  if (all) all.onchange = () => {
    const m = docMats(), cur = m[it.id] || m[fileKey(it)];
    delete m[it.id]; delete m[fileKey(it)];
    if (cur) m[all.checked ? fileKey(it) : it.id] = cur;
    setDocMats(m); rdPartsRender();
  };
  const rv = $(".rd-revert", box);
  if (rv) rv.onclick = () => { const m = docMats(); delete m[it.id]; delete m[fileKey(it)]; setDocMats(m); rdPartsRender(); };
}

function rdMaterialsPayload() {
  const out = {};
  for (const [k, v] of Object.entries(docMats())) out[k] = { preset: v.preset, color: v.color, texture: v.texture, tex_scale: v.tex_scale, image: v.image, transp: v.transp, see: v.see };
  return out;
}

$("#rd-parts-refresh").onclick = () => rdParts(true);
$("#rd-pick-sel").onclick = async () => {
  if (!RD.parts) await rdParts();
  const r = await api("/api/render/selected").catch(() => null);
  if (!r || !r.id) return toast("SolidWorks'te önce bir parça, yüz ya da bileşen seçin", "warn");
  let it = RD.parts && RD.parts.items.find((x) => x.id === r.id);
  if (!it && r.single && RD.parts && RD.parts.items.length === 1) it = RD.parts.items[0];
  if (!it) { await rdParts(true); it = RD.parts && RD.parts.items.find((x) => x.id === r.id); }
  if (!it) return toast("Seçilen öğe listede yok (gizli ya da alt montaj olabilir)", "warn");
  RD.open = it.id;
  rdPartsRender();
  $(`#rd-parts .rd-part[data-id="${CSS.escape(it.id)}"]`)?.scrollIntoView({ block: "nearest", behavior: "smooth" });
};

async function rdLoad() {
  const r = await api("/api/render/options").catch(() => null);
  if (!r) return;
  RD.opts = r;
  RD.sel = { ...r.defaults, ...JSON.parse(localStorage.getItem(RD_KEY) || "{}") };
  rdBlender(r.blender);
  rdRender();
  rdGallery(true);
  if (r.blender.installed) rdParts();
}

async function rdGallery(showFirst = false) {
  const r = await api("/api/render/gallery").catch(() => ({ items: [] }));
  $("#rd-gallery").innerHTML = r.items.map((it) =>
    `<button class="rd-shot" data-p="${esc(it.path)}" title="${esc(it.name)}"><img loading="lazy" src="/api/file?path=${encodeURIComponent(it.path)}" alt=""></button>`).join("")
    || `<p class="muted">Henüz render yok.</p>`;
  $$("#rd-gallery .rd-shot").forEach((b) => b.onclick = () => rdShow(b.dataset.p));
  rdBgApply();
  if (showFirst && r.items[0] && $("#rd-result").classList.contains("hidden")) rdShow(r.items[0].path);
}

function rdShow(path, info = "", batch = null) {
  $("#rd-result").classList.remove("hidden");
  $("#rd-img").src = "/api/file?path=" + encodeURIComponent(path) + "&t=" + Date.now();
  $("#rd-result-info").innerHTML = (info ? esc(info) : "") + outBox({ file: path, others: batch && batch.length > 1 ? batch : null }, 1);
  const b = $("#rd-batch");
  if (batch) {
    b.classList.toggle("hidden", batch.length < 2);
    b.innerHTML = batch.map((p) => `<button class="rd-shot" data-p="${esc(p)}"><img src="/api/file?path=${encodeURIComponent(p)}&t=${Date.now()}" alt=""></button>`).join("");
    $$("#rd-batch .rd-shot").forEach((x) => x.onclick = () => rdShow(x.dataset.p, info));
  }  rdBgApply();
}

// Ön izleme zemini: şeffaf PNG'nin şeffaf olduğu görünsün (damalı) ya da istenen renk
const RD_BGS = [["checker", "Damalı"], ["#ffffff", "Beyaz"], ["#808080", "Gri"], ["#111111", "Siyah"]];
function rdBgApply() {
  const v = localStorage.getItem("nf.render.bg") || "checker";
  for (const el of [$("#rd-img-wrap"), ...$$(".rd-shot")]) {
    if (!el) continue;
    el.classList.toggle("checker", v === "checker");
    el.style.background = v === "checker" ? "" : v;
  }
}
function rdBgRow() {
  const v = localStorage.getItem("nf.render.bg") || "checker";
  const known = RD_BGS.some(([k]) => k === v);
  $("#rd-bgs").innerHTML = RD_BGS.map(([k, t]) =>
    `<button class="rd-bg${v === k ? " on" : ""}${k === "checker" ? " checker" : ""}" data-bg="${k}" title="${t}" style="${k === "checker" ? "" : "background:" + k}"></button>`).join("")
    + `<label class="rd-bg rd-bg-pick${known ? "" : " on"}" title="Renk seç" style="${known ? "" : "background:" + v}"><input type="color" id="rd-bg-color" value="${known ? "#3a6ea5" : v}"></label>`;
  $$("#rd-bgs [data-bg]").forEach((b) => b.onclick = () => { localStorage.setItem("nf.render.bg", b.dataset.bg); rdBgRow(); });
  $("#rd-bg-color").oninput = (e) => { localStorage.setItem("nf.render.bg", e.target.value); rdBgRow(); };
  rdBgApply();
}

function rdProgress(frac, text, kind = "run") {
  const p = $("#rd-progress");
  p.classList.toggle("hidden", frac == null);
  if (frac == null) return;
  $("#rd-bar").style.width = Math.round(frac * 100) + "%";
  $("#rd-ptext").textContent = text || "";
  p.dataset.kind = kind;
}

$("#rd-go").onclick = async () => {
  if (RD.job) return;
  $("#rd-go").disabled = true;
  rdProgress(0.01, "Başlatılıyor…");
  const angles = RD.sel.multi && (RD.sel.angles || []).length ? RD.sel.angles : null;
  if (RD.sel.multi && !angles) { $("#rd-go").disabled = false; rdProgress(null); return toast("En az bir açı seçin", "err"); }
  const r = await post("/api/render", { ...RD.sel, angles, materials: rdMaterialsPayload() }).catch(failed);
  if (!r.ok) { $("#rd-go").disabled = false; rdProgress(null); return toast(r.error || "Render başlatılamadı", "err"); }
  RD.job = r.job.id;
};

$("#rd-hdri-dl").onclick = async () => {
  $("#rd-hdri-dl").disabled = true;
  const r = await post("/api/render/blender/download").catch(failed);
  if (!r.ok) { $("#rd-hdri-dl").disabled = false; return toast(r.error || "İndirme başlatılamadı", "err"); }
  if (r.already) return rdLoad();
  RD.dlJob = r.job.id;
  $("#rd-hdri-dl").textContent = "İndiriliyor…";
};

$("#rd-dl").onclick = async () => {
  $("#rd-dl").disabled = true;
  $("#rd-dl-progress").classList.remove("hidden");
  const r = await post("/api/render/blender/download").catch(failed);
  if (!r.ok) { $("#rd-dl").disabled = false; return toast(r.error || "İndirme başlatılamadı", "err"); }
  if (r.already) return rdLoad();
  RD.dlJob = r.job.id;
};

for (const k of ["transparent", "dof", "floor", "keep_frame"]) $("#rd-" + k).onchange = (e) => { RD.sel[k] = e.target.checked; rdSave(); rdRender(); };
$("#rd-multi").onchange = (e) => {
  RD.sel.multi = e.target.checked;
  if (RD.sel.multi && !(RD.sel.angles || []).length) RD.sel.angles = [RD.sel.angle];
  rdSave(); rdRender();
};
$("#rd-reset").onclick = () => { RD.sel = { ...RD.opts.defaults }; rdSave(); rdRender(); };

NF.on("job_progress", (ev) => {
  if (ev.id === RD.job) rdProgress(ev.progress, ev.text);
  if (ev.id === RD.dlJob && !$("#rd-hdri").classList.contains("hidden")) $("#rd-hdri-dl").textContent = Math.round(ev.progress * 100) + "%";
  if (ev.id === RD.dlJob) { $("#rd-dl-bar").style.width = Math.round(ev.progress * 100) + "%"; $("#rd-dl-text").textContent = ev.text; }
});
NF.on("job", (ev) => {
  if (ev.id === RD.job && ev.status !== "running") {
    RD.job = null;
    $("#rd-go").disabled = false;
    const res = ev.result || {};
    if (ev.status === "done") {
      rdProgress(null);
      const n = (res.paths || []).length;
      rdShow(res.path, `${n > 1 ? n + " açı · " : ""}${res.width}×${res.height} · ${res.seconds} sn · ${res.device === "CPU" ? "işlemci" : "ekran kartı"}`, res.paths || null);
      rdGallery();
      toast("Render hazır", "ok");
    } else {
      rdProgress(1, res.error || "Render başarısız", "err");
    }
  }
  if (ev.id === RD.dlJob && ev.status !== "running") {
    RD.dlJob = null;
    $("#rd-dl").disabled = false;
    $("#rd-hdri-dl").disabled = false;
    if (ev.status === "done") { toast("Render motoru hazır", "ok"); rdLoad(); }
    else $("#rd-dl-text").textContent = (ev.result || {}).error || "İndirme başarısız";
  }
});

TAB_INIT.render = () => { if (!RD.opts) rdLoad(); else { rdGallery(); if (RD.opts.blender.installed) rdParts(true); } };
