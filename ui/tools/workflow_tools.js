// Profil kesim optimizasyonu, otomatik teknik resim, antet değiştir, kaydet ve çıktı al.
(() => {
  const numIn = (id, S, key, save, min = 0) => {
    const el = $("#" + id); el.value = S[key] ?? "";
    el.oninput = () => { S[key] = Math.max(min, parseFloat(el.value) || 0); save(); };
  };
  const segOn = (id, v) => $$(`#${id} button`).forEach((b) => b.classList.toggle("on", String(v) === b.dataset.k));

  // ------------------------------------------------------------ 3) profil kesim optimizasyonu
  BW.simple({
    id: "profile_cuts",
    title: "Profil kesim optimizasyonu",
    subtitle: "Kaynaklı parçaların kesim listesinden profilleri toplar, stok boylara en az fireyle yerleştirir ve kesim planını Excel'e döker.",
    runLabel: "Planı çıkar",
    accept: ["part"],
    expandAssemblies: true,
    wantsQty: true,
    rowCol: (r) => (r.profile ? `${r.qty} adet` : ""),
    defaults: { stock_mm: 6000, kerf_mm: 3, trim_mm: 0, labels: true, output_dir: "", report_name: "" },
    html: () => `
      <div class="opt-grid">
        <div class="opt-block">
          <h4>Stok ve kesim</h4>
          <div class="field-row">
            <label class="inline">Stok boy (mm) <input type="number" id="pc-stock" min="100" step="100"></label>
            <label class="inline">Testere payı (mm) <input type="number" id="pc-kerf" min="0" step="0.5"></label>
            <label class="inline">Uç kesimi (mm) <input type="number" id="pc-trim" min="0" step="1"></label>
          </div>
          <div class="seg2" id="pc-preset"><button data-k="6000">6 m</button><button data-k="6100">6,1 m</button><button data-k="12000">12 m</button></div>
          <label class="check"><input type="checkbox" id="pc-labels"> Planda parça adlarını da yaz</label>
          <p class="muted">Aynı profil ve malzemedeki tüm parçalar birlikte yerleştirilir. Montaj eklerseniz içindeki kaynaklı parçalar adetleriyle gelir.</p>
        </div>
        <div class="opt-block">
          <h4>Nereye kaydedilsin?</h4>
          ${BW.outHtml("pc", "çıktı klasörü\\profil_kesim\\tarih")}
          <h4>Dosya adı</h4>
          <input id="pc-name" placeholder="Profil_kesim_tarih">
        </div>
      </div>`,
    bind(S, save) {
      numIn("pc-stock", S, "stock_mm", save, 100); numIn("pc-kerf", S, "kerf_mm", save); numIn("pc-trim", S, "trim_mm", save);
      $$("#pc-preset button").forEach((b) => b.onclick = () => { S.stock_mm = +b.dataset.k; $("#pc-stock").value = S.stock_mm; save(); });
      BW.check("pc-labels", S, "labels", save);
      $("#pc-name").value = S.report_name || "";
      $("#pc-name").oninput = (e) => { S.report_name = e.target.value.trim().replace(/[\\/:*?"<>|]+/g, "_"); save(); };
      BW.bindOut("pc", S, save);
    },
    refresh(S) { segOn("pc-preset", S.stock_mm); },
    validate: (S) => (S.stock_mm >= 100 ? "" : "Stok boyu girin"),
    summary: (S, files) => `${files.length} parça · ${(S.stock_mm / 1000).toLocaleString("tr-TR")} m stok, ${S.kerf_mm} mm testere payı`,
  });

  // ------------------------------------------------------------ 4) otomatik teknik resim
  BW.simple({
    id: "drawing",
    title: "Otomatik teknik resim",
    subtitle: "Parça ve montajlara ön, üst, yan ve izometrik görünüşlü teknik resim açar, model ölçülerini ekler; resim modelin yanına kaydedilir.",
    runLabel: "Resimleri oluştur",
    accept: ["part", "assembly"],
    rowCol: () => "",
    defaults: { sheet: "A3", projection: "first", iso: true, dims: true, skip_existing: true, pdf: true, dxf: false, where: "model", output_dir: "", template: "", fmt_mode: "auto", fmt_path: "" },
    html: () => `
      <div class="opt-grid">
        <div class="opt-block">
          <h4>Kâğıt ve görünüş</h4>
          <div class="seg2" id="dr-sheet">${["A4", "A3", "A2", "A1", "A0"].map((x) => `<button data-k="${x}">${x}</button>`).join("")}</div>
          <div class="seg2" id="dr-proj"><button data-k="first">1. açı (ISO/Avrupa)</button><button data-k="third">3. açı (ANSI)</button></div>
          <label class="check"><input type="checkbox" id="dr-iso"> İzometrik görünüş ekle</label>
          <label class="check"><input type="checkbox" id="dr-dims"> Model ölçülerini getir</label>
          <h4>Antet</h4>
          <div class="seg2" id="dr-fmt"><button data-k="auto">ISO antet</button><button data-k="none">Antetsiz</button><button data-k="custom">Kendi formatım</button></div>
          <div class="field-row" id="dr-fmtrow"><input id="dr-fmtp" placeholder="…\\antet.slddrt"><button class="ghost sm" id="dr-fmtb">Seç…</button></div>
          <p class="muted">Ölçek, görünüşler kâğıda sığacak en büyük standart ölçek (1:1, 1:2, 1:5…) seçilir.</p>
        </div>
        <div class="opt-block">
          <h4>Kaydetme</h4>
          <div class="seg2" id="dr-where"><button data-k="model">Modelin yanına</button><button data-k="folder">Seçilen klasöre</button></div>
          <div id="dr-outwrap">${BW.outHtml("dr", "çıktı klasörü\\teknik_resim\\tarih")}</div>
          <label class="check"><input type="checkbox" id="dr-skip"> Resmi zaten olanları atla</label>
          <label class="check"><input type="checkbox" id="dr-pdf"> PDF de kaydet</label>
          <label class="check"><input type="checkbox" id="dr-dxf"> DXF de kaydet</label>
          <p class="muted">Resimler ilk taslaktır; görünüş yerleşimini ve ölçüleri gözden geçirmeniz önerilir.</p>
        </div>
      </div>`,
    bind(S, save) {
      BW.seg("dr-sheet", S, "sheet", save); BW.seg("dr-proj", S, "projection", save); BW.seg("dr-where", S, "where", save);
      ["iso", "dims", "pdf", "dxf"].forEach((k) => BW.check("dr-" + k, S, k, save));
      BW.check("dr-skip", S, "skip_existing", save);
      BW.seg("dr-fmt", S, "fmt_mode", save);
      $("#dr-fmtp").value = S.fmt_path || "";
      $("#dr-fmtp").oninput = (e) => { S.fmt_path = e.target.value.trim().replace(/^"|"$/g, ""); save(); };
      $("#dr-fmtb").onclick = async () => { const r = await BW.pickFile("Sayfa formatı seç", ".slddrt"); if (r) { S.fmt_path = r; $("#dr-fmtp").value = r; save(); } };
      BW.bindOut("dr", S, save);
    },
    refresh(S) {
      segOn("dr-fmt", S.fmt_mode); $("#dr-fmtrow").style.display = S.fmt_mode === "custom" ? "" : "none";
      segOn("dr-sheet", S.sheet); segOn("dr-proj", S.projection); segOn("dr-where", S.where);
      $("#dr-outwrap").style.display = S.where === "folder" ? "" : "none";
    },
    options: (S) => ({ ...S, sheet_format: S.fmt_mode === "none" ? "" : S.fmt_mode === "custom" ? S.fmt_path : "auto" }),
    validate: (S) => (S.fmt_mode === "custom" && !/\.slddrt$/i.test(S.fmt_path || "") ? "Antet için .slddrt dosyası seçin" : ""),
    summary: (S, files) => `${files.length} model · ${S.sheet}, ${S.projection === "third" ? "3." : "1."} açı` + (S.pdf ? " · PDF" : ""),
  });

  // ------------------------------------------------------------ 6) antet değiştir
  BW.simple({
    id: "titleblock",
    title: "Antet değiştir",
    subtitle: "Teknik resimlerin sayfa formatını (anteti) toplu değiştirir ve antetteki bilgileri (çizen, tarih, proje...) yazar.",
    runLabel: "Uygula",
    accept: ["drawing"],
    wantsDrawings: true,
    rowCol: () => "",
    defaults: { sheet_format: "", sheets: "all", props: [{ k: "Cizen", v: "" }, { k: "Tarih", v: "{date}" }], save: true },
    html: () => `
      <div class="opt-grid">
        <div class="opt-block">
          <h4>Yeni sayfa formatı (antet)</h4>
          <div class="field-row"><input id="tb-fmt" placeholder="…\\antet_A3.slddrt (boşsa antet değişmez)"><button class="ghost sm" id="tb-browse">Seç…</button></div>
          <div class="seg2" id="tb-sheets"><button data-k="all">Tüm sayfalar</button><button data-k="first">Yalnız ilk sayfa</button></div>
          <p class="muted">Kâğıt boyutu aynı kalır; formatın kâğıt boyutuyla uyumlu olması iyi olur.</p>
        </div>
        <div class="opt-block">
          <h4>Antet bilgileri</h4>
          <div id="tb-props" class="op-list"></div>
          <div class="row-left"><button class="ghost sm" id="tb-add">+ Bilgi ekle</button></div>
          <p class="muted">{name} resim adı, {date} bugünün tarihi olur. Antette bu adlarla bağlı alanlar güncellenir.</p>
        </div>
      </div>`,
    bind(S, save) {
      const draw = () => {
        $("#tb-props").innerHTML = S.props.map((p, i) => `<div class="op-row kv" data-i="${i}"><input class="k" placeholder="Özellik" value="${esc(p.k)}"><input class="v" placeholder="Değer" value="${esc(p.v)}"><button class="x" title="Kaldır">×</button></div>`).join("");
        $$("#tb-props .op-row").forEach((row) => {
          const p = S.props[+row.dataset.i];
          $(".k", row).oninput = (e) => { p.k = e.target.value; save(); };
          $(".v", row).oninput = (e) => { p.v = e.target.value; save(); };
          $(".x", row).onclick = () => { S.props.splice(+row.dataset.i, 1); save(); draw(); };
        });
      };
      draw();
      $("#tb-add").onclick = () => { S.props.push({ k: "", v: "" }); save(); draw(); };
      $("#tb-fmt").value = S.sheet_format || "";
      $("#tb-fmt").oninput = (e) => { S.sheet_format = e.target.value.trim().replace(/^"|"$/g, ""); save(); };
      $("#tb-browse").onclick = async () => {
        const r = await BW.pickFile("Sayfa formatı seç", ".slddrt");
        if (r) { S.sheet_format = r; $("#tb-fmt").value = r; save(); }
      };
      BW.seg("tb-sheets", S, "sheets", save);
    },
    refresh(S) { segOn("tb-sheets", S.sheets); },
    options: (S) => ({ sheet_format: S.sheet_format, sheets: S.sheets, save: true,
      props: Object.fromEntries(S.props.filter((p) => p.k.trim() && p.v.trim()).map((p) => [p.k.trim(), p.v])) }),
    validate: (S) => (S.sheet_format && !/\.slddrt$/i.test(S.sheet_format) ? "Sayfa formatı .slddrt dosyası olmalı"
      : S.sheet_format || S.props.some((p) => p.k.trim() && p.v.trim()) ? "" : "Bir sayfa formatı seçin ya da bilgi yazın"),
    summary: (S, files) => `${files.length} teknik resim` + (S.sheet_format ? " · antet değişir" : "") + " · kaydedilir",
  });

  // ------------------------------------------------------------ 14) kaydet ve çıktı al
  const FMT = [["pdf", "PDF"], ["dxf", "DXF"], ["dwg", "DWG"], ["step", "STEP"], ["parasolid", "Parasolid"], ["iges", "IGES"], ["stl", "STL"], ["png", "PNG"]];
  BW.simple({
    id: "save_chain",
    title: "Kaydet ve çıktı al",
    subtitle: "Dosyaları yeniden oluşturup kaydeder, istenirse revizyonu bir artırır ve ardından seçtiğiniz çıktıları tek seferde üretir.",
    runLabel: "Çalıştır",
    wantsDrawings: true,
    rowCol: (r) => r.format || "",
    defaults: { rebuild: true, bump_rev: false, rev_prop: "Revizyon", rev_style: "letter", formats: ["pdf"], place: "sub", output_dir: "", name_template: "{name}" },
    html: () => `
      <div class="opt-grid">
        <div class="opt-block">
          <h4>Kaydetmeden önce</h4>
          <label class="check"><input type="checkbox" id="sc-rebuild"> Yeniden oluştur (Ctrl+Q)</label>
          <label class="check"><input type="checkbox" id="sc-rev"> Revizyonu bir artır</label>
          <div class="field-row"><input id="sc-revp" placeholder="Revizyon özelliği">
            <div class="seg2" id="sc-revs"><button data-k="letter">A → B</button><button data-k="number">01 → 02</button></div></div>
          <h4>Sonra çıktılar</h4>
          <div class="chips" id="sc-fmts">${FMT.map(([k, t]) => `<button data-k="${k}">${t}</button>`).join("")}</div>
          <p class="muted">Teknik resimlerden PDF, DXF, DWG; modellerden STEP, Parasolid, IGES, STL, PNG alınır.</p>
        </div>
        <div class="opt-block">
          <h4>Çıktılar nereye?</h4>
          <div class="seg2" id="sc-place"><button data-k="same">Dosyanın yanına</button><button data-k="sub">Yanında biçim klasörüne</button><button data-k="folder">Seçilen klasöre</button></div>
          <div id="sc-outwrap">${BW.outHtml("sc", "çıktı klasörü\\kayit_zinciri\\tarih")}</div>
          <h4>Çıktı adları</h4>
          ${BW.nameHtml("sc", [["{name}", "dosya adı"], ["{rev}", "revizyon"], ["{config}", "yapılandırma"], ["{date}", "tarih"]])}
        </div>
      </div>`,
    bind(S, save) {
      BW.check("sc-rebuild", S, "rebuild", save); BW.check("sc-rev", S, "bump_rev", save);
      $("#sc-revp").value = S.rev_prop || "";
      $("#sc-revp").oninput = (e) => { S.rev_prop = e.target.value.trim(); save(); };
      BW.seg("sc-revs", S, "rev_style", save); BW.seg("sc-place", S, "place", save);
      $$("#sc-fmts button").forEach((b) => b.onclick = () => {
        const k = b.dataset.k; S.formats = S.formats.includes(k) ? S.formats.filter((x) => x !== k) : [...S.formats, k]; save();
      });
      BW.bindOut("sc", S, save); BW.bindName("sc", S, save);
    },
    refresh(S) {
      segOn("sc-revs", S.rev_style); segOn("sc-place", S.place);
      $$("#sc-fmts button").forEach((b) => b.classList.toggle("on", S.formats.includes(b.dataset.k)));
      $("#sc-revp").disabled = !S.bump_rev; $$("#sc-revs button").forEach((b) => b.disabled = !S.bump_rev);
      $("#sc-outwrap").style.display = S.place === "folder" ? "" : "none";
      BW.namePreview("sc", S.name_template, { rev: "B", config: "Varsayılan", date: "14.12.2026" }, ".pdf");
    },
    summary: (S, files) => `${files.length} dosya kaydedilir` + (S.bump_rev ? ", revizyon artar" : "") + (S.formats.length ? ` · ${S.formats.map((f) => f.toUpperCase()).join(", ")}` : ""),
  });
})();

// ------------------------------------------------------------ 10) RAL renk kataloğu
(() => {
  let CAT = null;
  const MY_KEY = "nf.colors.mine";
  const mine = () => { try { return JSON.parse(localStorage.getItem(MY_KEY) || "[]"); } catch { return []; } };
  const segOn2 = (id, v) => $$(`#${id} button`).forEach((b) => b.classList.toggle("on", String(v) === b.dataset.k));
  const swatch = (c, on) => `<button class="sw${on ? " on" : ""}" data-hex="${c.hex}" data-code="${esc(c.code)}" data-name="${esc(c.name)}" title="${esc(c.code)} ${esc(c.name)}"><span style="background:${c.hex}"></span><b>${esc(c.code.replace("RAL ", ""))}</b><small>${esc(c.name)}</small></button>`;
  BW.simple({
    id: "color",
    title: "RAL renk kataloğu",
    subtitle: "RAL Classic renklerinden birini seçip parçaları boyar; istenirse 'Renk' ve 'Yüzey' bilgisini dosyaya yazar.",
    runLabel: "Boya",
    accept: ["part"],
    expandAssemblies: true,
    rowCol: () => "",
    defaults: { hex: "", code: "", name: "", finish: "", write_props: true, prop_name: "Renk", save: true, q: "", group: "" },
    html: () => `
      <div class="opt-block">
        <div class="field-row"><input id="cl-q" placeholder="Ara: 7035, antrasit, kırmızı…"><select id="cl-group"><option value="">Tüm gruplar</option></select></div>
        <div id="cl-grid" class="sw-grid"><p class="muted">Katalog yükleniyor…</p></div>
        <h4>Kendi renklerim</h4>
        <div class="field-row"><input id="cl-mcode" placeholder="Kod (ör. Pantone 186 C, firma rengi)"><input id="cl-mhex" type="color" value="#c8102e"><button class="ghost sm" id="cl-madd">Ekle</button></div>
        <div id="cl-mine" class="sw-grid small"></div>
      </div>
      <div class="opt-grid">
        <div class="opt-block">
          <h4>Seçilen renk</h4>
          <div id="cl-sel" class="cl-sel muted">Henüz seçilmedi</div>
          <h4>Yüzey</h4>
          <div class="seg2" id="cl-fin"><button data-k="">Belirtme</button><button data-k="Mat">Mat</button><button data-k="İpek mat">İpek mat</button><button data-k="Parlak">Parlak</button><button data-k="Tekstür">Tekstür</button></div>
        </div>
        <div class="opt-block">
          <h4>Dosyaya yaz</h4>
          <label class="check"><input type="checkbox" id="cl-props"> Renk ve yüzeyi özel özellik olarak yaz</label>
          <input id="cl-pname" placeholder="Özellik adı (Renk)">
          <label class="check"><input type="checkbox" id="cl-save"> Dosyaları kaydet</label>
          <p class="muted">Ekrandaki renkler yaklaşıktır; üretimde RAL kartelası esas alınmalı.</p>
        </div>
      </div>`,
    bind(S, save) {
      const draw = () => {
        if (!CAT) return;
        const q = (S.q || "").toLocaleLowerCase("tr");
        const items = CAT.ral.filter((c) => (!S.group || c.group === S.group) && (!q || (c.code + " " + c.name).toLocaleLowerCase("tr").includes(q)));
        $("#cl-grid").innerHTML = items.map((c) => swatch(c, c.hex === S.hex && c.code === S.code)).join("") || `<p class="muted">Eşleşen renk yok</p>`;
        $("#cl-mine").innerHTML = mine().map((c) => swatch(c, c.hex === S.hex && c.code === S.code)).join("") || `<p class="muted">Pantone ya da firma renklerinizi kod ve renk seçerek ekleyebilirsiniz.</p>`;
        $$("#cl-grid .sw, #cl-mine .sw").forEach((b) => b.onclick = () => { S.hex = b.dataset.hex; S.code = b.dataset.code; S.name = b.dataset.name; save(); draw(); });
        $("#cl-sel").innerHTML = S.hex ? `<span class="dot" style="background:${S.hex}"></span> <b>${esc(S.code)}</b> ${esc(S.name)} <small>${S.hex}</small>` : "Henüz seçilmedi";
      };
      $("#cl-q").value = S.q || ""; $("#cl-q").oninput = (e) => { S.q = e.target.value; save(); draw(); };
      $("#cl-group").onchange = (e) => { S.group = e.target.value; save(); draw(); };
      $("#cl-madd").onclick = () => {
        const code = $("#cl-mcode").value.trim(); if (!code) return toast("Önce bir kod yazın", "err");
        const list = mine().filter((c) => c.code !== code); list.push({ code, name: "", hex: $("#cl-mhex").value.toUpperCase() });
        localStorage.setItem(MY_KEY, JSON.stringify(list)); $("#cl-mcode").value = ""; draw();
      };
      BW.seg("cl-fin", S, "finish", save); BW.check("cl-props", S, "write_props", save); BW.check("cl-save", S, "save", save);
      $("#cl-pname").value = S.prop_name || ""; $("#cl-pname").oninput = (e) => { S.prop_name = e.target.value.trim(); save(); };
      const load = async () => {
        if (!CAT) { const r = await api("/api/colors").catch(failed); if (r && r.ok) CAT = r; }
        if (CAT) $("#cl-group").innerHTML = `<option value="">Tüm gruplar</option>` + CAT.groups.map((g) => `<option ${g === S.group ? "selected" : ""}>${esc(g)}</option>`).join("");
        draw();
      };
      load();
    },
    refresh(S) { segOn2("cl-fin", S.finish); $("#cl-pname").disabled = !S.write_props; },
    options: (S) => ({ hex: S.hex, code: S.code, name: S.name, finish: S.finish, write_props: S.write_props, prop_name: S.prop_name || "Renk", save: S.save }),
    validate: (S) => (S.hex ? "" : "Bir renk seçin"),
    summary: (S, files) => `${files.length} parça · ${S.code || S.hex} ${S.name || ""}` + (S.save ? " · kaydedilir" : ""),
  });
})();

// ------------------------------------------------------------ 16b) toplu görevler
(() => {
  let CAT = [];
  const KEY = "nf.tasks.saved";
  const saved = () => { try { return JSON.parse(localStorage.getItem(KEY) || "{}"); } catch { return {}; } };
  const LABEL = {
    mmgs: "MMGS (mm, g, s)", mks: "MKS (m, kg, s)", cgs: "CGS (cm, g, s)", ips: "IPS (inç)",
    low: "Düşük", normal: "Normal", high: "Yüksek",
    iso: "İzometrik", front: "Ön", top: "Üst", right: "Sağ", trimetric: "Trimetrik", dimetric: "Dimetrik",
    none: "Toolbox değil", standard: "Toolbox standart", copied: "Toolbox kopya",
  };
  const KIND = { part: "parça", assembly: "montaj", drawing: "resim" };
  const spec = (id) => CAT.find((t) => t.id === id);
  const paramHtml = (t, i) => Object.entries(spec(t.id)?.params || {}).map(([k, p]) => {
    const v = t.params?.[k] ?? p.default;
    if (p.type === "choice") return `<select data-i="${i}" data-k="${k}">${p.choices.map((c) => `<option value="${c}"${c === v ? " selected" : ""}>${esc(LABEL[c] || c)}</option>`).join("")}</select>`;
    if (p.type === "file") return `<span class="tk-file"><input data-i="${i}" data-k="${k}" value="${esc(v)}" placeholder="makro .swp"><button class="ghost" data-pick="${i}" data-k="${k}">Seç</button></span>`;
    const ph = { find: "aranan metin", replace: "yeni metin", module: "modül (boşsa dosya adı)", proc: "yordam" }[k] || k;
    return `<input data-i="${i}" data-k="${k}" value="${esc(v)}" placeholder="${ph}">`;
  }).join("");

  BW.simple({
    id: "tasks",
    title: "Toplu görevler",
    subtitle: "Seçtiğiniz görevleri listedeki sırayla her dosyada uygular. Sonuç dosya başına tabloda ve Excel raporunda görünür.",
    runLabel: "Görevleri çalıştır",
    wantsDrawings: true,
    rowCol: (r) => r.task || "",
    col2: "Görev",
    defaults: { tasks: [{ id: "rebuild_all", params: {} }, { id: "save", params: {} }], excel: true },
    html: () => `
      <div class="opt-grid">
        <div class="opt-block">
          <h4>Görevler</h4>
          <div class="tk-cat" id="tk-cat"><p class="muted">Yükleniyor…</p></div>
        </div>
        <div class="opt-block">
          <h4>Çalışma sırası</h4>
          <div class="tk-list" id="tk-list"></div>
          <p class="muted" id="tk-hint"></p>
          <label class="check"><input type="checkbox" id="tk-excel"> Excel raporu yaz</label>
          <h4>Kayıtlı görev listeleri</h4>
          <div class="field-row"><select id="tk-saved"></select>
            <button class="ghost" id="tk-load">Getir</button><button class="ghost" id="tk-save">Kaydet</button><button class="ghost" id="tk-del">Sil</button></div>
        </div>
      </div>`,
    async bind(S, save) {
      BW.check("tk-excel", S, "excel", save);
      const listEl = $("#tk-list");
      listEl.oninput = listEl.onchange = (e) => {
        const el = e.target; if (el.dataset.i == null || !el.dataset.k) return;
        const t = S.tasks[+el.dataset.i]; t.params = { ...(t.params || {}), [el.dataset.k]: el.value }; save();
      };
      listEl.onclick = async (e) => {
        const b = e.target.closest("button"); if (!b) return;
        if (b.dataset.pick != null) {
          const f = await BW.pickFile("Makro seç", ".swp");
          if (f) { const t = S.tasks[+b.dataset.pick]; t.params = { ...(t.params || {}), [b.dataset.k]: f }; save(); }
          return;
        }
        const i = +b.dataset.at, L = S.tasks;
        if (b.dataset.act === "up" && i > 0) [L[i - 1], L[i]] = [L[i], L[i - 1]];
        if (b.dataset.act === "down" && i < L.length - 1) [L[i + 1], L[i]] = [L[i], L[i + 1]];
        if (b.dataset.act === "del") L.splice(i, 1);
        save();
      };
      $("#tk-cat").onclick = (e) => {
        const b = e.target.closest("button[data-id]"); if (!b) return;
        const id = b.dataset.id;
        if (id === "save" && S.tasks.some((t) => t.id === "save")) return;
        const at = S.tasks.findIndex((t) => t.id === "save");
        const t = { id, params: {} };
        if (at >= 0 && id !== "save") S.tasks.splice(at, 0, t); else S.tasks.push(t);
        save();
      };
      $("#tk-save").onclick = () => {
        modal("Görev listesini kaydet", `<input id="tk-name" placeholder="Liste adı (ör. Arşiv temizliği)">`, [["Kaydet", () => {
          const n = $("#tk-name").value.trim(); if (!n) return;
          const all = saved(); all[n] = S.tasks; localStorage.setItem(KEY, JSON.stringify(all)); save(); toast("Kaydedildi");
        }]]);
        setTimeout(() => $("#tk-name")?.focus(), 50);
      };
      $("#tk-load").onclick = () => { const n = $("#tk-saved").value; const L = saved()[n]; if (L) { S.tasks = JSON.parse(JSON.stringify(L)); save(); } };
      $("#tk-del").onclick = () => { const n = $("#tk-saved").value; const all = saved(); if (n in all) { delete all[n]; localStorage.setItem(KEY, JSON.stringify(all)); save(); } };
      if (!CAT.length) {
        const r = await api("/api/batch/tasks/catalog").catch(() => ({}));
        CAT = r.tasks || [];
      }
      $("#tk-cat").innerHTML = CAT.map((t) => `<button class="tk-item" data-id="${t.id}" title="${esc(t.desc)}">
        <b>+ ${esc(t.title)}</b><small>${esc(t.desc)} <i>(${t.applies.map((k) => KIND[k]).join(", ")})</i></small></button>`).join("");
      save();
    },
    refresh(S) {
      if (!$("#tk-list")) return;
      $("#tk-list").innerHTML = S.tasks.length ? S.tasks.map((t, i) => `<div class="tk-row">
        <span class="tk-no">${i + 1}</span><span class="tk-t">${esc(spec(t.id)?.title || t.id)}</span>
        <span class="tk-p">${paramHtml(t, i)}</span>
        <span class="tk-b"><button class="ghost" data-act="up" data-at="${i}" title="Yukarı">↑</button><button class="ghost" data-act="down" data-at="${i}" title="Aşağı">↓</button><button class="ghost" data-act="del" data-at="${i}" title="Çıkar">×</button></span>
      </div>`).join("") : `<p class="muted">Soldan görev ekleyin.</p>`;
      const hasSave = S.tasks.some((t) => t.id === "save");
      $("#tk-hint").textContent = hasSave ? "Kaydet her zaman en son çalışır." : "Listede Kaydet yok: değişiklikler dosyalara kaydedilmez (deneme).";
      const names = Object.keys(saved());
      $("#tk-saved").innerHTML = names.length ? names.map((n) => `<option>${esc(n)}</option>`).join("") : `<option value="">(kayıtlı liste yok)</option>`;
    },
    validate: (S) => (S.tasks.length ? "" : "En az bir görev ekleyin"),
    options: (S) => ({ tasks: S.tasks, excel: S.excel }),
    summary: (S, files) => `${files.length} dosya · ${S.tasks.length} görev` + (S.tasks.some((t) => t.id === "save") ? "" : " · kaydetmeden"),
  });
})();

// ------------------------------------------------------------ gelişmiş kaydet
(() => {
  let timer = 0;
  const push = (S) => { clearTimeout(timer); timer = setTimeout(() => post("/api/smart_save/settings", { settings: S }).catch(() => {}), 400); };
  const F = [
    ["sheet", "Sac parçalar", [["thickness", "Kalınlık"], ["length", "Açınım boyu"], ["width", "Açınım eni"], ["size", "Açınım ölçüsü (B x E)"], ["bends", "Büküm sayısı"]]],
    ["profile", "Kaynaklı profiller", [["profile", "Profil adı"], ["length", "Boy (toplam)"], ["count", "Adet"]]],
  ];
  BW.simple({
    id: "smart_save",
    title: "Gelişmiş kaydet",
    subtitle: "Kaydederken sac ve profil bilgisini, ağırlığı özel özelliklere yazar; aynı adlı teknik resmi de günceller. Seçilen dosyalara ya da tek tıkla etkin belgeye uygulanır.",
    runLabel: "Kaydet",
    rowCol: (r) => r.task || "",
    col2: "Adım",
    defaults: null,
    html: () => `
      <div class="opt-grid">
        <div class="opt-block">
          ${F.map(([g, t, fs]) => `<h4><label class="check"><input type="checkbox" data-on="${g}"> ${t}</label></h4>
            <div class="ss-grid">${fs.map(([k, l]) => `<label>${l}</label><input data-g="${g}" data-k="${k}" placeholder="yazılmasın">`).join("")}</div>`).join("")}
          <h4><label class="check"><input type="checkbox" data-on="mass"> Ağırlık</label></h4>
          <div class="ss-grid"><label>Özellik</label><input data-g="mass" data-k="name">
            <label>Birim</label><div class="seg2" id="ss-unit"><button data-k="kg">kg</button><button data-k="g">g</button></div>
            <label>Ondalık</label><input type="number" min="0" max="4" data-g="mass" data-k="digits"></div>
        </div>
        <div class="opt-block">
          <h4>Nereye yazılsın?</h4>
          <div class="seg2" id="ss-where"><button data-k="config">Etkin yapılandırmaya</button><button data-k="file">Dosyaya (genel)</button></div>
          <h4>Ayrıca</h4>
          <label class="check"><input type="checkbox" id="ss-rebuild"> Kaydetmeden önce yeniden oluştur</label>
          <label class="check"><input type="checkbox" id="ss-drw"> Aynı adlı teknik resmi de güncelle ve kaydet</label>
          <div class="field-row"><input id="ss-macro" placeholder="Kayıttan sonra makro (.swp, isteğe bağlı)"><button class="ghost" id="ss-macro-pick">Seç</button></div>
          <h4>SolidWorks'te</h4>
          <label class="check"><input type="checkbox" id="ss-auto"> Her kayıttan sonra kendiliğinden uygula</label>
          <p class="muted">SolidWorks'te Ctrl+S ile kaydettiğiniz parça ve montajlara bu ayarlar uygulanır. SolidNadiro eklentisinin güncel sürümü gerekir.</p>
          <button class="primary" id="ss-now">Şimdi etkin belgeye uygula</button>
          <div id="ss-out" class="muted"></div>
        </div>
      </div>`,
    async bind(S, save) {
      const r = await api("/api/smart_save/settings").catch(() => ({}));
      if (r.settings) Object.assign(S, r.settings);
      const all = () => { save(); push(S); };
      $$("[data-on]").forEach((el) => { el.checked = !!S[el.dataset.on]?.on; el.onchange = () => { S[el.dataset.on].on = el.checked; all(); }; });
      $$("input[data-g]").forEach((el) => {
        el.value = S[el.dataset.g]?.[el.dataset.k] ?? "";
        el.oninput = () => { S[el.dataset.g][el.dataset.k] = el.type === "number" ? +el.value : el.value.trim(); all(); };
      });
      $$("#ss-unit button").forEach((b) => b.onclick = () => { S.mass.unit = b.dataset.k; all(); });
      BW.seg("ss-where", S, "where", all);
      BW.check("ss-rebuild", S, "rebuild", all); BW.check("ss-drw", S, "drawing", all); BW.check("ss-auto", S, "auto", all);
      $("#ss-macro").value = S.macro || "";
      $("#ss-macro").oninput = (e) => { S.macro = e.target.value.trim(); all(); };
      $("#ss-macro-pick").onclick = async () => { const f = await BW.pickFile("Makro seç", ".swp"); if (f) { S.macro = f; $("#ss-macro").value = f; all(); } };
      $("#ss-now").onclick = async () => {
        $("#ss-out").textContent = "Uygulanıyor…";
        const x = await post("/api/smart_save/run", { settings: S }).catch(failed);
        $("#ss-out").innerHTML = x.ok || x.rows?.length
          ? (x.rows || []).map((y) => `${y.status === "error" ? "✗" : "✓"} <b>${esc(y.task || "")}</b> ${esc(y.note || "")}`).join("<br>")
          : esc(x.error || "Uygulanamadı");
      };
      save();
    },
    refresh(S) {
      if (!S.mass) return;
      $$("#ss-unit button").forEach((b) => b.classList.toggle("on", S.mass.unit === b.dataset.k));
      $$("#ss-where button").forEach((b) => b.classList.toggle("on", S.where === b.dataset.k));
    },
    options: (S) => S,
    summary: (S, files) => `${files.length} dosya kaydedilir` + (S.drawing ? ", resimleri de" : ""),
  });
})();
