
// ------------------------------------------------------------ 5b) malzeme listesini düzenle, parçalara geri yaz
const BOMED = {
  rows: [], orig: [], cols: [],
  open(rows, cols) {
    const seen = new Set();
    BOMED.rows = rows.filter((r) => r.status === "ok" && r.file).filter((r) => {
      const k = r.file.toLowerCase() + "|" + (r.config || "");
      if (seen.has(k)) return false; seen.add(k); return true;
    }).map((r) => ({ file: r.file, config: r.config || "", qty: r.qty, material: r.material || "", props: { ...(r.props || {}) } }));
    BOMED.orig = JSON.parse(JSON.stringify(BOMED.rows));
    BOMED.cols = [...new Set([...(cols || []), ...BOMED.rows.flatMap((r) => Object.keys(r.props))])].slice(0, 30);
    BOMED.render();
  },
  get: (r, c) => { const k = Object.keys(r.props).find((x) => x.toLowerCase() === c.toLowerCase()); return k ? r.props[k] : ""; },
  set: (r, c, v) => { const k = Object.keys(r.props).find((x) => x.toLowerCase() === c.toLowerCase()) || c; r.props[k] = v; },
  changed() {
    let n = 0;
    BOMED.rows.forEach((r, i) => BOMED.cols.forEach((c) => { if (String(BOMED.get(r, c)) !== String(BOMED.get(BOMED.orig[i] || { props: {} }, c))) n++; }));
    return n;
  },
  render() {
    const stem = (f) => f.split(/[\\/]/).pop().replace(/\.[^.]+$/, "");
    modal("Malzeme listesini düzenle", `
      <p class="muted">Hücreleri düzenleyin, gerekirse yeni sütun (yeni özel özellik) ekleyin. "Parçalara yaz" yalnız değişen değerleri ilgili dosyalara yazar ve kaydeder. Boş bırakılan değer özelliği siler.</p>
      <div class="field-row"><button class="ghost" id="be-col">+ Sütun</button><button class="ghost" id="be-xl">Excel'den al</button><span class="muted" id="be-n"></span></div>
      <div class="be-wrap"><table class="ct be"><thead><tr><th>Parça</th><th>Yapılandırma</th><th>Adet</th><th>Malzeme</th>${BOMED.cols.map((c) => `<th>${esc(c)}</th>`).join("")}</tr></thead>
      <tbody>${BOMED.rows.map((r, i) => `<tr><td title="${esc(r.file)}">${esc(stem(r.file))}</td><td>${esc(r.config)}</td><td>${r.qty ?? ""}</td><td>${esc(r.material)}</td>
        ${BOMED.cols.map((c) => `<td><input data-i="${i}" data-c="${esc(c)}" value="${esc(BOMED.get(r, c))}"></td>`).join("")}</tr>`).join("")}</tbody></table></div>`,
      [["Parçalara yaz", BOMED.apply]]);
    $("#modal-content").classList.add("wide");
    const upd = () => { const n = BOMED.changed(); $("#be-n").textContent = n ? `${n} değişiklik` : ""; };
    $$(".be input").forEach((el) => el.oninput = () => {
      BOMED.set(BOMED.rows[+el.dataset.i], el.dataset.c, el.value);
      el.classList.toggle("chg", el.value !== String(BOMED.get(BOMED.orig[+el.dataset.i], el.dataset.c))); upd();
    });
    $$(".be input").forEach((el) => el.classList.toggle("chg", el.value !== String(BOMED.get(BOMED.orig[+el.dataset.i], el.dataset.c))));
    upd();
    $("#be-col").onclick = () => {
      const n = (prompt("Yeni sütun (özel özellik adı):") || "").trim();
      if (n && !BOMED.cols.some((c) => c.toLowerCase() === n.toLowerCase())) { BOMED.cols.push(n); BOMED.render(); }
    };
    $("#be-xl").onclick = async () => {
      const f = await BW.pickFile("Malzeme listesi Excel'i seç", ".xlsx"); if (!f) return;
      const r = await post("/api/bom/from_xlsx", { path: f }).catch(failed);
      if (!r.ok) return toast(esc(r.error), "err");
      let n = 0, miss = 0;
      r.rows.forEach((x) => {
        const row = BOMED.rows.find((y) => y.file.toLowerCase() === x.file.toLowerCase() && y.config === x.config);
        if (!row) { miss++; return; }
        Object.entries(x.props).forEach(([c, v]) => {
          if (!BOMED.cols.some((k) => k.toLowerCase() === c.toLowerCase())) BOMED.cols.push(c);
          if (String(BOMED.get(row, c)) !== String(v)) { BOMED.set(row, c, v); n++; }
        });
      });
      BOMED.render();
      toast(`Excel'den ${n} değer alındı` + (miss ? `, ${miss} satır listede yok` : "") + (r.conflicts.length ? `, ${r.conflicts.length} çakışma atlandı` : ""), r.conflicts.length ? "err" : "");
    };
  },
  async apply() {
    const edited = BOMED.rows.map((r) => ({ file: r.file, config: r.config, props: Object.fromEntries(BOMED.cols.map((c) => [c, BOMED.get(r, c)])) }));
    const original = BOMED.orig.map((r) => ({ file: r.file, config: r.config, props: Object.fromEntries(BOMED.cols.map((c) => [c, BOMED.get(r, c)])) }));
    const r = await post("/api/bom/apply", { original, edited }).catch(failed);
    if (!r.ok) return toast(esc(r.error), "err");
    if (!r.changed) return toast("Değişiklik yok");
    toast(`${r.changed} satır, ${r.files} dosyaya yazılıyor…`);
    NF.on("job", (j) => {
      if (j.id !== r.job.id || j.status === "running") return;
      const c = j.result?.counts || {};
      toast(c.error ? `Yazıldı, ${c.error} hata: ${esc((j.result.rows || []).filter((x) => x.status === "error").map((x) => x.name + " " + x.note).join("; "))}` : "Parçalara yazıldı ve kaydedildi", c.error ? "err" : "");
      BOMED.orig = JSON.parse(JSON.stringify(BOMED.rows));
    });
  },
};

// PDF oluştur, özel özellikler, resimli malzeme listesi, sınırlayıcı kutu.
(() => {
  // ------------------------------------------------------------ 5) PDF oluştur
  BW.simple({
    id: "pdf",
    title: "PDF oluştur",
    subtitle: "Teknik resimleri tüm sayfalarıyla PDF yapar; isterseniz hepsini yer imli tek PDF'te birleştirir. Parça ya da montaj eklerseniz yanındaki aynı adlı resim kullanılır.",
    runLabel: "PDF'leri oluştur",
    wantsDrawings: true,
    rowCol: (r) => (r.pages ? `${r.pages} sayfa` : ""),
    defaults: { output_dir: "", name_template: "{name}", sheets: "all", merge: true, merge_name: "", sort: "list", overwrite: true },
    html: () => `
      <div class="opt-grid">
        <div class="opt-block">
          <h4>Sayfalar</h4>
          <div class="seg2" id="pd-sheets"><button data-k="all">Tüm sayfalar</button><button data-k="first">Yalnız ilk sayfa</button></div>
          <h4>Birleştirme</h4>
          <label class="check"><input type="checkbox" id="pd-merge"> Hepsini tek PDF'te birleştir (her resim için yer imi)</label>
          <input id="pd-mname" placeholder="Birleşik dosya adı (boşsa: Teknik_resimler_tarih)">
          <div class="seg2" id="pd-sort"><button data-k="list">Listedeki sırayla</button><button data-k="name">Ada göre</button></div>
          <p class="muted">Ayrı PDF'ler de klasörde kalır.</p>
        </div>
        <div class="opt-block">
          <h4>Nereye kaydedilsin?</h4>
          ${BW.outHtml("pd", "çıktı klasörü\\pdf\\tarih")}
          <h4>Dosya adları</h4>
          ${BW.nameHtml("pd", [["{name}", "resim adı"], ["{rev}", "revizyon"], ["{date}", "tarih"]])}
          <label class="check"><input type="checkbox" id="pd-over"> Aynı adlı PDF varsa üzerine yaz</label>
        </div>
      </div>`,
    bind(S, save) {
      BW.seg("pd-sheets", S, "sheets", save); BW.seg("pd-sort", S, "sort", save);
      BW.check("pd-merge", S, "merge", save); BW.check("pd-over", S, "overwrite", save);
      $("#pd-mname").value = S.merge_name || "";
      $("#pd-mname").oninput = (e) => { S.merge_name = e.target.value.trim().replace(/[\\/:*?"<>|]+/g, "_"); save(); };
      BW.bindOut("pd", S, save); BW.bindName("pd", S, save);
    },
    refresh(S) {
      ["pd-sheets", "pd-sort"].forEach((id) => $$(`#${id} button`).forEach((b) => b.classList.toggle("on", S[id === "pd-sheets" ? "sheets" : "sort"] === b.dataset.k)));
      $("#pd-mname").disabled = !S.merge; $$("#pd-sort button").forEach((b) => b.disabled = !S.merge);
      BW.namePreview("pd", S.name_template, { rev: "B", date: "14.12.2026" }, ".pdf");
    },
    summary: (S, files) => {
      const k = BW.counts();
      return `${k.drawing} teknik resim` + (k.part + k.assembly ? `, ${k.part + k.assembly} model (resmi varsa)` : "") + (S.merge ? " · sonunda tek PDF" : "");
    },
  });

  // ------------------------------------------------------------ 12) özel özellikler
  const OPS = { set: "Yaz", delete: "Sil", rename: "Adını değiştir" };
  const opRow = (op, i) => `<div class="op-row" data-i="${i}">
    <select class="op-k">${Object.entries(OPS).map(([k, t]) => `<option value="${k}" ${op.op === k ? "selected" : ""}>${t}</option>`).join("")}</select>
    <input class="op-name" placeholder="Özellik adı" value="${esc(op.name || "")}" list="pr-names">
    ${op.op === "set" ? `<input class="op-val" placeholder="Değer ({name}, {config}, {date})" value="${esc(op.value || "")}">
      <label class="check op-empty" title="Yalnız boşsa yaz"><input type="checkbox" ${op.only_empty ? "checked" : ""}> boşsa</label>`
    : op.op === "rename" ? `<input class="op-val" placeholder="Yeni ad" value="${esc(op.new_name || "")}"><span></span>` : `<span></span><span></span>`}
    <button class="x" title="Kaldır">×</button></div>`;
  BW.simple({
    id: "props",
    title: "Toplu özel özellik",
    subtitle: "Seçilen dosyalarda özel özellik yazar, siler ya da adını değiştirir. Önce önizleme ile ne değişeceğini görebilirsiniz.",
    runLabel: "Uygula",
    rowCol: (r) => r.config || "dosya",
    defaults: { ops: [{ op: "set", name: "Tanim", value: "{name}" }], where: "file", save: true, dry_run: false },
    html: () => `
      <div class="opt-block">
        <h4>İşlemler (sırayla uygulanır)</h4>
        <div id="pr-ops" class="op-list"></div>
        <datalist id="pr-names">${["ParcaNo", "Tanim", "Malzeme", "Revizyon", "Proje", "Cizen", "Tarih", "Musteri", "Agirlik", "Yuzey"].map((x) => `<option value="${x}">`).join("")}</datalist>
        <div class="row-left"><button class="ghost sm" id="pr-add">+ İşlem ekle</button></div>
        <h4>Nereye?</h4>
        <div class="seg2" id="pr-where"><button data-k="file">Dosyaya özel</button><button data-k="configs">Her yapılandırmaya</button><button data-k="both">İkisine de</button></div>
        <h4>Çalıştırma</h4>
        <div class="seg2" id="pr-dry"><button data-k="true">Önizleme (değiştirme)</button><button data-k="false">Uygula ve kaydet</button></div>
        <p class="muted">Değerde {name} dosya adı, {config} yapılandırma adı, {date} bugünün tarihi olur. "boşsa" seçili satır, özellik doluysa dokunmaz.</p>
      </div>`,
    bind(S, save) {
      const draw = () => {
        $("#pr-ops").innerHTML = S.ops.map(opRow).join("");
        $$("#pr-ops .op-row").forEach((row) => {
          const op = S.ops[+row.dataset.i];
          $(".op-k", row).onchange = (e) => { op.op = e.target.value; save(); draw(); };
          $(".op-name", row).oninput = (e) => { op.name = e.target.value; save(); };
          const v = $(".op-val", row);
          if (v) v.oninput = (e) => { op[op.op === "rename" ? "new_name" : "value"] = e.target.value; save(); };
          const em = $(".op-empty input", row);
          if (em) em.onchange = (e) => { op.only_empty = e.target.checked; save(); };
          $(".x", row).onclick = () => { S.ops.splice(+row.dataset.i, 1); save(); draw(); };
        });
      };
      draw();
      $("#pr-add").onclick = () => { S.ops.push({ op: "set", name: "", value: "" }); save(); draw(); };
      BW.seg("pr-where", S, "where", save);
      $$("#pr-dry button").forEach((b) => b.onclick = () => { S.dry_run = b.dataset.k === "true"; save(); });
    },
    refresh(S) {
      $$("#pr-where button").forEach((b) => b.classList.toggle("on", S.where === b.dataset.k));
      $$("#pr-dry button").forEach((b) => b.classList.toggle("on", String(!!S.dry_run) === b.dataset.k));
      BW.tool.runLabel = S.dry_run ? "Önizle" : "Uygula";
    },
    validate: (S) => (S.ops.some((o) => (o.name || "").trim()) ? "" : "En az bir özellik adı yazın"),
    summary: (S, files) => `${files.length} dosya · ${S.ops.filter((o) => (o.name || "").trim()).length} işlem` + (S.dry_run ? " · önizleme, dosyalar değişmez" : " · dosyalar kaydedilir"),
  });

  // ------------------------------------------------------------ 8) resimli malzeme listesi
  BW.simple({
    id: "bom",
    title: "Resimli malzeme listesi",
    subtitle: "Montajların malzeme listesini parça resimleri, adetler, özel özellikler, malzeme ve kütleyle Excel'e döker.",
    runLabel: "Listeyi oluştur",
    accept: ["assembly"],
    wantsQty: false,
    rowCol: (r) => (r.qty ? `${r.qty} adet` : ""),
    col2: "Adet",
    defaults: { output_dir: "", level: "parts", images: true, props: ["ParcaNo", "Tanim"], merge_all: true, report_name: "" },
    html: () => `
      <div class="opt-grid">
        <div class="opt-block">
          <h4>Liste türü</h4>
          <div class="seg2" id="bm-level"><button data-k="parts">Tüm parçalar (düz liste)</button><button data-k="top">Yalnız üst seviye</button></div>
          <p class="muted">Düz listede alt montajların içindeki parçalar toplanır; üst seviyede alt montajlar tek satırdır.</p>
          <h4>Sütunlar</h4>
          <input id="bm-props" placeholder="Özel özellikler: ParcaNo, Tanim">
          <label class="check"><input type="checkbox" id="bm-img"> Parça resimleri</label>
          <label class="check"><input type="checkbox" id="bm-merge"> Birden çok montajda toplam sayfası da olsun</label>
        </div>
        <div class="opt-block">
          <h4>Nereye kaydedilsin?</h4>
          ${BW.outHtml("bm", "çıktı klasörü\\malzeme_listesi\\tarih")}
          <h4>Dosya adı</h4>
          <input id="bm-name" placeholder="Malzeme_listesi_tarih">
          <p class="muted">Resimler dosyaya kaydedilmiş önizlemelerden alınır; montaj açılmadan parçalar tek tek açılmaz.</p>
        </div>
      </div>`,
    bind(S, save) {
      BW.seg("bm-level", S, "level", save);
      BW.check("bm-img", S, "images", save); BW.check("bm-merge", S, "merge_all", save);
      const pi = $("#bm-props");
      pi.value = (S.props || []).join(", ");
      pi.oninput = () => { S.props = pi.value.split(",").map((x) => x.trim()).filter(Boolean); save(); };
      $("#bm-name").value = S.report_name || "";
      $("#bm-name").oninput = (e) => { S.report_name = e.target.value.trim().replace(/[\\/:*?"<>|]+/g, "_"); save(); };
      BW.bindOut("bm", S, save);
    },
    refresh(S) { $$("#bm-level button").forEach((b) => b.classList.toggle("on", S.level === b.dataset.k)); },
    summary: (S, files) => `${files.length} montaj · ${S.level === "top" ? "üst seviye" : "düz parça listesi"}${S.images ? ", resimli" : ""}`,
    done(res) {
      if (!(res.rows || []).some((r) => r.status === "ok" && r.file)) return;
      $("#run-text").insertAdjacentHTML("beforeend", ` · <button class="primary sm" id="bom-edit">Listeyi düzenle, parçalara yaz</button>`);
      $("#bom-edit").onclick = () => BOMED.open(res.rows, (BW.pref("opts") || {}).props || ["ParcaNo", "Tanim"]);
    },
  });

  // ------------------------------------------------------------ 13) sınırlayıcı kutu
  BW.simple({
    id: "bbox",
    title: "Sınırlayıcı kutu (dış ölçüler)",
    subtitle: "Parçaların boy, en ve yüksekliğini ölçer; işleme payı ve yuvarlama ekleyip özel özelliğe yazar, Excel'e döker. Hammadde ve kesim için.",
    runLabel: "Ölç",
    accept: ["part"],
    expandAssemblies: true,
    wantsQty: true,
    rowCol: () => "",
    defaults: { allowance_mm: 0, axis_allowance: { x: 0, y: 0, z: 0 }, round_to: 0, sorted: true, shape: "auto", write_props: true, where: "file",
      names: { l: "Boy", w: "En", h: "Yükseklik", d: "Çap", size: "HamOlcu" }, feature: false, excel: true, configs: "active", output_dir: "" },
    html: (S) => `
      <div class="opt-grid">
        <div class="opt-block">
          <h4>Ham malzeme biçimi</h4>
          <div class="seg2" id="bb-shape"><button data-k="auto">Otomatik</button><button data-k="box">Prizma (kutu)</button><button data-k="cyl">Silindir (Ø × boy)</button></div>
          <p class="muted">Otomatik: dönel parçalar (mil, burç, flanş) silindir, diğerleri kutu olarak ölçülür.</p>
          <h4>Pay ve yuvarlama</h4>
          <div class="field-row"><label class="inline">Her yöne pay (mm) <input type="number" id="bb-al" min="0" step="0.5"></label>
            <label class="inline">Yukarı yuvarla (mm) <input type="number" id="bb-round" min="0" step="1"></label></div>
          <div class="field-row"><label class="inline">X payı <input type="number" id="bb-ax" min="0" step="0.5"></label>
            <label class="inline">Y payı <input type="number" id="bb-ay" min="0" step="0.5"></label>
            <label class="inline">Z payı <input type="number" id="bb-az" min="0" step="0.5"></label></div>
          <label class="check"><input type="checkbox" id="bb-sorted"> Büyükten küçüğe sırala (Boy ≥ En ≥ Yükseklik)</label>
          <h4>Özel özelliğe yaz</h4>
          <label class="check"><input type="checkbox" id="bb-write"> Ölçüleri dosyaya yaz ve kaydet</label>
          <div class="field-row"><input id="bb-nl" placeholder="Boy"><input id="bb-nw" placeholder="En"><input id="bb-nh" placeholder="Yükseklik"></div>
          <div class="field-row"><input id="bb-nd" placeholder="Çap (silindir)"><input id="bb-nsize" placeholder="Ham ölçü metni (ör. HamOlcu)"></div>
          <div class="seg2" id="bb-where"><button data-k="file">Dosyaya özel</button><button data-k="config">Yapılandırmaya</button></div>
          <label class="check"><input type="checkbox" id="bb-feat"> SolidWorks sınırlayıcı kutu unsurunu da ekle</label>
        </div>
        <div class="opt-block">
          <h4>Yapılandırmalar</h4>
          <div class="seg2" id="bb-configs"><button data-k="active">Yalnız etkin olan</button><button data-k="all">Hepsi</button></div>
          <h4>Excel listesi</h4>
          <label class="check"><input type="checkbox" id="bb-excel"> Ölçüleri Excel'e de dök</label>
          ${BW.outHtml("bb", "çıktı klasörü\\dis_olcu\\tarih")}
        </div>
      </div>`,
    bind(S, save) {
      const num = (id, key) => { const el = $("#" + id); el.value = S[key] || 0; el.oninput = () => { S[key] = Math.max(0, parseFloat(el.value) || 0); save(); }; };
      num("bb-al", "allowance_mm"); num("bb-round", "round_to");
      BW.check("bb-sorted", S, "sorted", save); BW.check("bb-write", S, "write_props", save);
      BW.check("bb-feat", S, "feature", save); BW.check("bb-excel", S, "excel", save);
      for (const k of ["x", "y", "z"]) {
        const el = $("#bb-a" + k);
        el.value = (S.axis_allowance || {})[k] || 0;
        el.oninput = () => { S.axis_allowance = { ...(S.axis_allowance || {}), [k]: Math.max(0, parseFloat(el.value) || 0) }; save(); };
      }
      BW.seg("bb-shape", S, "shape", save);
      S.names = { d: "Çap", size: "HamOlcu", ...(S.names || {}) };
      for (const k of ["l", "w", "h", "d", "size"]) {
        const el = $("#bb-n" + k);
        el.value = (S.names || {})[k] ?? "";
        el.oninput = () => { S.names = { ...S.names, [k]: el.value.trim() }; save(); };
      }
      BW.seg("bb-where", S, "where", save); BW.seg("bb-configs", S, "configs", save);
      BW.bindOut("bb", S, save);
    },
    refresh(S) {
      $$("#bb-where button").forEach((b) => b.classList.toggle("on", S.where === b.dataset.k));
      $$("#bb-configs button").forEach((b) => b.classList.toggle("on", S.configs === b.dataset.k));
      $$("#bb-shape button").forEach((b) => b.classList.toggle("on", (S.shape || "auto") === b.dataset.k));
      ["bb-nl", "bb-nw", "bb-nh", "bb-nd", "bb-nsize"].forEach((id) => $("#" + id).disabled = !S.write_props);
    },
    summary: (S, files) => `${files.length} parça` + (S.write_props ? " · dosyalara yazılır ve kaydedilir" : " · dosyalar değişmez"),
  });
})();

// ------------------------------------------------------------ 9) montaj ağacı şeması
BW.simple({
  id: "asm_tree",
  title: "Montaj ağacı şeması",
  subtitle: "Montajın alt montaj ve parça yapısını resimli, adetli bir ağaç olarak çıkarır. Sonuç yazdırılabilir bir sayfadır.",
  runLabel: "Şemayı çıkar",
  accept: ["assembly"],
  rowCol: () => "",
  defaults: { images: true, depth: 0, output_dir: "", report_name: "", formats: ["html", "pdf"] },
  html: () => `
    <div class="opt-grid">
      <div class="opt-block">
        <h4>İçerik</h4>
        <label class="check"><input type="checkbox" id="at-img"> Parça resimleri</label>
        <h4>Kaydedilecek biçimler</h4>
        <div class="chips" id="at-fmts"><button data-k="html">HTML</button><button data-k="pdf">PDF</button><button data-k="jpg">JPG</button><button data-k="png">PNG</button></div>
        <p class="muted">PDF ve resim, şema tek sayfaya sığacak boyutta alınır.</p>
        <h4>Derinlik</h4>
        <div class="seg2" id="at-depth"><button data-k="0">Tümü</button><button data-k="1">Yalnız üst seviye</button><button data-k="2">2 seviye</button></div>
        <p class="muted">Aynı parça aynı seviyede birden çok kez geçiyorsa tek kutuda ×adet olarak gösterilir.</p>
      </div>
      <div class="opt-block">
        <h4>Başlık</h4>
        <input id="at-title" placeholder="Montaj ağacı">
        <h4>Nereye kaydedilsin?</h4>
        ${BW.outHtml("at", "çıktı klasörü\\montaj_agaci\\tarih")}
      </div>
    </div>`,
  bind(S, save) {
    BW.check("at-img", S, "images", save);
    if (!Array.isArray(S.formats)) S.formats = ["html", "pdf"];
    $$("#at-fmts button").forEach((b) => b.onclick = () => {
      const k = b.dataset.k; S.formats = S.formats.includes(k) ? S.formats.filter((x) => x !== k) : [...S.formats, k];
      if (!S.formats.length) S.formats = ["html"];
      save();
    });
    $$("#at-depth button").forEach((b) => b.onclick = () => { S.depth = +b.dataset.k; save(); });
    $("#at-title").value = S.report_name || "";
    $("#at-title").oninput = (e) => { S.report_name = e.target.value; save(); };
    BW.bindOut("at", S, save);
  },
  refresh(S) {
    $$("#at-depth button").forEach((b) => b.classList.toggle("on", String(S.depth) === b.dataset.k));
    $$("#at-fmts button").forEach((b) => b.classList.toggle("on", (S.formats || []).includes(b.dataset.k)));
  },
  summary: (S, files) => `${files.length} montaj · ${S.depth ? S.depth + " seviye" : "tüm seviyeler"}${S.images ? ", resimli" : ""}`,
});
