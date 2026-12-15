// Toplu format dönüştürücü: biçim kartları, çıktı klasörü, ad şablonu, yapılandırmalar.
(() => {
  const GROUPS = [
    ["Başka CAD programları için", [
      ["step", "STEP", "en yaygın, her programda açılır"], ["iges", "IGES", "eski sistemler için"],
      ["parasolid", "Parasolid", "x_t, NX ve Solid Edge"], ["sat", "ACIS", "sat, AutoCAD 3B"]]],
    ["3B baskı ve görüntüleme", [
      ["stl", "STL", "3B yazıcı"], ["3mf", "3MF", "renkli 3B baskı"],
      ["edrw", "eDrawings", "ücretsiz görüntüleyici"], ["png", "PNG", "ekran görüntüsü"], ["jpg", "JPG", "ekran görüntüsü"]]],
    ["Teknik resim", [
      ["pdf", "PDF", "yazdırma ve paylaşım"], ["dwg", "DWG", "AutoCAD"], ["dxf", "DXF", "lazer ve CNC; sacta açınım"]]],
  ];
  const DRAWING = new Set(["pdf", "dwg", "dxf"]);
  const TOKENS = [["{name}", "dosya adı"], ["{config}", "yapılandırma"], ["{rev}", "revizyon"], ["{date}", "tarih"]];
  const S = { formats: ["step"], output_dir: "", by_format: false, name_template: "{name}", configs: "active", overwrite: false, sheet_metal_dxf: true };

  const html = () => `
    <div class="opt-grid">
      <div class="opt-block">
        <h4>Hangi biçimlere dönüştürülsün?</h4>
        <p class="muted">Birden fazla seçebilirsiniz. Her dosya seçtiğiniz her biçimde ayrı kaydedilir.</p>
        ${GROUPS.map(([g, list]) => `<div class="fmt-group"><span>${g}</span><div class="fmt-row">${list.map(([k, t, d]) =>
          `<button class="fmt" data-k="${k}"><b>${t}</b><span>${d}</span></button>`).join("")}</div></div>`).join("")}
        <div class="note hidden" id="cv-drw-note"></div>
      </div>
      <div class="opt-block">
        <h4>Nereye kaydedilsin?</h4>
        <div class="field-row"><input id="cv-out" placeholder="Boş bırakırsanız: NadiroForge çıktı klasörü\\export\\tarih"><button class="ghost" id="cv-browse">Gözat</button></div>
        <label class="check"><input type="checkbox" id="cv-byfmt"> Her biçim ayrı alt klasöre (STEP, PDF…)</label>

        <h4>Dosya adları</h4>
        <input id="cv-name" spellcheck="false">
        <div class="tokens">${TOKENS.map(([t, d]) => `<button class="token" data-t="${t}">${t}<small>${d}</small></button>`).join("")}
          <button class="token" id="cv-prop">+ özel özellik</button></div>
        <div class="preview" id="cv-preview"></div>

        <h4>Yapılandırmalar</h4>
        <div class="seg2" id="cv-configs"><button data-k="active">Yalnız etkin olan</button><button data-k="all">Hepsi, ayrı ayrı</button></div>
        <p class="muted" id="cv-configs-desc"></p>

        <h4>Diğer</h4>
        <label class="check"><input type="checkbox" id="cv-overwrite"> Aynı adlı dosya varsa üzerine yaz</label>
        <label class="check"><input type="checkbox" id="cv-smdxf"> Sac parçalarda DXF'i açınım olarak al</label>
      </div>
    </div>`;

  const save = () => { BW.pref("opts", S); refresh(); BW.refreshFoot(); };

  function refresh() {
    $$(".fmt").forEach((b) => b.classList.toggle("on", S.formats.includes(b.dataset.k)));
    $$("#cv-configs button").forEach((b) => b.classList.toggle("on", S.configs === b.dataset.k));
    $("#cv-configs-desc").textContent = S.configs === "all"
      ? "Her yapılandırma ayrı dosya olur; adda {config} yoksa sona eklenir."
      : "Dosya kaydedildiği yapılandırmayla dönüştürülür.";
    const f = BW.active()[0];
    const stem = f ? f.name.replace(/\.[^.]+$/, "") : "Flans";
    const d = new Date(), date = `${d.getFullYear()}${String(d.getMonth() + 1).padStart(2, "0")}${String(d.getDate()).padStart(2, "0")}`;
    let name = S.name_template || "{name}";
    if (S.configs === "all" && !/\{config\}/i.test(name)) name += "_{config}";
    name = name.replace(/\{name\}|\{ad\}/gi, stem).replace(/\{config\}/gi, "Varsayılan").replace(/\{rev\}/gi, "B")
      .replace(/\{date\}/gi, date).replace(/\{([^}]+)\}/g, (m, k) => `‹${k}›`);
    const ext = S.formats[0] ? ({ parasolid: "x_t", iges: "igs", edrw: "eprt" }[S.formats[0]] || S.formats[0]) : "step";
    $("#cv-preview").textContent = "Örnek: " + name + "." + ext;
    const drw = S.formats.filter((x) => DRAWING.has(x));
    const k = BW.counts();
    const note = $("#cv-drw-note");
    if (drw.length && (k.part || k.assembly)) {
      note.textContent = `${drw.map((x) => x.toUpperCase()).join(", ")}: parça ve montajlar için yanlarındaki aynı adlı teknik resim kullanılır`
        + (S.sheet_metal_dxf && drw.includes("dxf") ? "; sac parçalarda DXF açınım olarak alınır." : ".")
        + (k.drawing ? "" : " Listede teknik resim yok; resmi olmayanlar atlanır.");
      note.classList.remove("hidden");
    } else if (k.drawing && S.formats.some((x) => !DRAWING.has(x))) {
      note.textContent = "Teknik resim dosyalarından yalnız PDF, DWG ve DXF alınır; diğer biçimlerde atlanırlar.";
      note.classList.remove("hidden");
    } else note.classList.add("hidden");
  }

  BW.register({
    id: "convert",
    title: "Toplu format dönüştürücü",
    subtitle: "Parça, montaj ve teknik resimleri STEP, IGES, STL, PDF, DWG, DXF ve diğer biçimlere toplu kaydeder.",
    stepNames: ["Dosyaları seçin", "Biçim ve ayarlar", "Dönüştür"],
    runLabel: "Dönüştür",
    runningTitle: "Dönüştürülüyor…",
    optionsHtml: html,
    bind() {
      Object.assign(S, BW.pref("opts") || {});
      $$(".fmt").forEach((b) => b.onclick = () => {
        const k = b.dataset.k;
        S.formats = S.formats.includes(k) ? S.formats.filter((x) => x !== k) : [...S.formats, k];
        save();
      });
      $("#cv-out").value = S.output_dir;
      $("#cv-out").oninput = (e) => { S.output_dir = e.target.value.trim(); save(); };
      $("#cv-browse").onclick = async () => {
        const p = await post("/api/pick", { kind: "folder", title: "Çıktı klasörü", initial: S.output_dir }).catch(failed);
        if (!p.ok) return toast(esc(p.error), "err");
        if (p.paths[0]) { S.output_dir = p.paths[0]; $("#cv-out").value = S.output_dir; save(); }
      };
      $("#cv-byfmt").checked = S.by_format;
      $("#cv-byfmt").onchange = (e) => { S.by_format = e.target.checked; save(); };
      $("#cv-name").value = S.name_template;
      $("#cv-name").oninput = (e) => { S.name_template = e.target.value; save(); };
      const insert = (t) => {
        const el = $("#cv-name"), a = el.selectionStart ?? el.value.length, b = el.selectionEnd ?? a;
        el.value = el.value.slice(0, a) + t + el.value.slice(b);
        el.focus(); el.selectionStart = el.selectionEnd = a + t.length;
        S.name_template = el.value; save();
      };
      $$(".token[data-t]").forEach((b) => b.onclick = () => insert(b.dataset.t));
      $("#cv-prop").onclick = () => {
        modal("Özel özellik ekle", `<p class="muted">Dosyadaki özel özelliğin adını yazın (ör. ParcaNo, Malzeme). Değeri dosya adına girer.</p>
          <input id="cv-prop-name" placeholder="Özellik adı">`, [["Ekle", () => {
          const v = $("#cv-prop-name").value.trim().replace(/[{}]/g, "");
          if (v) insert(`{${v}}`);
        }]]);
        setTimeout(() => $("#cv-prop-name")?.focus(), 50);
      };
      $$("#cv-configs button").forEach((b) => b.onclick = () => { S.configs = b.dataset.k; save(); });
      $("#cv-overwrite").checked = S.overwrite;
      $("#cv-overwrite").onchange = (e) => { S.overwrite = e.target.checked; save(); };
      $("#cv-smdxf").checked = S.sheet_metal_dxf;
      $("#cv-smdxf").onchange = (e) => { S.sheet_metal_dxf = e.target.checked; save(); };
      refresh();
    },
    onShow: refresh,
    validate() {
      if (!S.formats.length) return "En az bir biçim seçin";
      const k = BW.counts();
      if (!k.part && !k.assembly && S.formats.every((x) => !DRAWING.has(x))) return "Listede yalnız teknik resim var; PDF, DWG ya da DXF seçin";
      return "";
    },
    summary(files) {
      const k = BW.counts();
      const model = S.formats.filter((x) => !DRAWING.has(x)).length, drw = S.formats.filter((x) => DRAWING.has(x)).length;
      const most = (k.part + k.assembly) * (model + drw) + k.drawing * drw;
      return `${files.length} dosya × ${S.formats.length} biçim · en çok ${most} çıktı${S.configs === "all" ? " (yapılandırma başına)" : ""}`;
    },
    start(files) {
      return post("/api/batch/convert", { files, ...S });
    },
  });
})();
