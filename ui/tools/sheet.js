// Sac açınımı (DXF/DWG) ve sac raporu (Excel). Montaj eklenince parçalarına açılır, adetler montajdan gelir.
(() => {
  const TOKENS = [["{name}", "dosya adı"], ["{kalinlik}", "kalınlık"], ["{malzeme}", "malzeme"], ["{adet}", "adet"], ["{config}", "yapılandırma"]];
  const SAMPLE = { kalinlik: "2", thickness: "2", malzeme: "AISI 304", material: "AISI 304", adet: "4", qty: "4", config: "Varsayılan" };

  BW.simple({
    id: "sheet_flat",
    title: "Sac açınımı al",
    subtitle: "Sac parçaların açınımını lazer ve CNC için DXF ya da DWG olarak kaydeder. Montaj eklerseniz içindeki sac parçalar adetleriyle gelir.",
    runLabel: "Açınımları al",
    accept: ["part"],
    expandAssemblies: true,
    wantsQty: true,
    rowCol: (r) => (r.format || "").toUpperCase(),
    defaults: { formats: ["dxf"], output_dir: "", name_template: "{name}_{kalinlik}mm", configs: "active", by_thickness: true,
      bend_lines: true, sketches: false, forming_tools: true, library_features: true, hidden_edges: false, overwrite: false },
    html: () => `
      <div class="opt-grid">
        <div class="opt-block">
          <h4>Biçim</h4>
          <div class="fmt-row">
            <button class="fmt" data-k="dxf"><b>DXF</b><span>lazer, plazma, abkant yazılımları</span></button>
            <button class="fmt" data-k="dwg"><b>DWG</b><span>AutoCAD</span></button>
          </div>
          <h4>Açınımda neler olsun?</h4>
          <label class="check"><input type="checkbox" id="sf-bend"> Büküm çizgileri</label>
          <label class="check"><input type="checkbox" id="sf-form"> Şekillendirme araçları (gömme, kabartma)</label>
          <label class="check"><input type="checkbox" id="sf-lib"> Kütüphane unsurları</label>
          <label class="check"><input type="checkbox" id="sf-sketch"> Eskizler (yazı, işaret)</label>
          <label class="check"><input type="checkbox" id="sf-hidden"> Gizli kenarlar</label>
          <h4>Yapılandırmalar</h4>
          <div class="seg2" id="sf-configs"><button data-k="active">Yalnız etkin olan</button><button data-k="all">Hepsi, ayrı ayrı</button></div>
        </div>
        <div class="opt-block">
          <h4>Nereye kaydedilsin?</h4>
          ${BW.outHtml("sf", "çıktı klasörü\\sac_acinim\\tarih")}
          <label class="check"><input type="checkbox" id="sf-bythick"> Kalınlığa göre klasörle (2 mm, 3 mm…)</label>
          <h4>Dosya adları</h4>
          ${BW.nameHtml("sf", TOKENS)}
          <h4>Diğer</h4>
          <label class="check"><input type="checkbox" id="sf-over"> Aynı adlı dosya varsa üzerine yaz</label>
          <p class="muted">Sac olmayan parçalar atlanır. Adet, montajdan gelir; listede elle değiştirebilirsiniz.</p>
        </div>
      </div>`,
    bind(S, save) {
      $$(".fmt").forEach((b) => b.onclick = () => {
        const k = b.dataset.k;
        S.formats = S.formats.includes(k) ? S.formats.filter((x) => x !== k) : [...S.formats, k];
        save();
      });
      BW.check("sf-bend", S, "bend_lines", save); BW.check("sf-form", S, "forming_tools", save);
      BW.check("sf-lib", S, "library_features", save); BW.check("sf-sketch", S, "sketches", save);
      BW.check("sf-hidden", S, "hidden_edges", save); BW.check("sf-bythick", S, "by_thickness", save);
      BW.check("sf-over", S, "overwrite", save);
      BW.bindOut("sf", S, save); BW.bindName("sf", S, save);
      BW.seg("sf-configs", S, "configs", save);
    },
    refresh(S) {
      $$(".fmt").forEach((b) => b.classList.toggle("on", S.formats.includes(b.dataset.k)));
      $$("#sf-configs button").forEach((b) => b.classList.toggle("on", S.configs === b.dataset.k));
      BW.namePreview("sf", S.name_template, SAMPLE, "." + (S.formats[0] || "dxf"));
    },
    validate: (S) => (S.formats.length ? "" : "DXF ya da DWG seçin"),
    summary: (S, files) => `${files.length} parça × ${S.formats.length} biçim · sac olmayanlar atlanır`,
  });

  const PROPS = ["ParcaNo", "Tanim", "Proje"];
  BW.simple({
    id: "sheet_report",
    title: "Sac raporu",
    subtitle: "Sac parçaların kalınlık, malzeme, açınım ölçüsü ve alanı, büküm sayısı, kesme boyu ve kütlesini Excel'e döker; kalınlığa göre sipariş özeti çıkarır.",
    runLabel: "Raporu oluştur",
    accept: ["part"],
    expandAssemblies: true,
    wantsQty: true,
    rowCol: (r) => (r.thickness != null ? `${r.thickness} mm` : ""),
    defaults: { output_dir: "", configs: "active", props: [], report_name: "" },
    html: () => `
      <div class="opt-grid">
        <div class="opt-block">
          <h4>Raporda neler var?</h4>
          <p class="muted">Her sac parça için: adet, kalınlık, malzeme, açınım boyu ve eni, açınım alanı (m²), büküm sayısı ve yarıçapı,
          kesme boyu (lazer süresi için), delik sayısı, kütle. İkinci sayfada kalınlık ve malzemeye göre toplam alan ve kütle (sac siparişi için).</p>
          <h4>Ek sütunlar (özel özellikler)</h4>
          <input id="sr-props" placeholder="ör. ParcaNo, Tanim">
          <div class="tokens">${PROPS.map((p) => `<button class="token" data-p="${p}">${p}</button>`).join("")}</div>
          <h4>Yapılandırmalar</h4>
          <div class="seg2" id="sr-configs"><button data-k="active">Yalnız etkin olan</button><button data-k="all">Hepsi, ayrı satır</button></div>
        </div>
        <div class="opt-block">
          <h4>Rapor nereye kaydedilsin?</h4>
          ${BW.outHtml("sr", "çıktı klasörü\\sac_rapor\\tarih")}
          <h4>Dosya adı</h4>
          <input id="sr-name" placeholder="Sac_raporu_tarih">
          <p class="muted">Bitince Excel kendiliğinden açılır.</p>
        </div>
      </div>`,
    bind(S, save) {
      BW.bindOut("sr", S, save);
      BW.seg("sr-configs", S, "configs", save);
      const pi = $("#sr-props");
      pi.value = (S.props || []).join(", ");
      pi.oninput = () => { S.props = pi.value.split(",").map((x) => x.trim()).filter(Boolean); save(); };
      $$("#sr-props + .tokens .token").forEach((b) => b.onclick = () => {
        if (!S.props.includes(b.dataset.p)) S.props = [...S.props, b.dataset.p];
        pi.value = S.props.join(", "); save();
      });
      $("#sr-name").value = S.report_name || "";
      $("#sr-name").oninput = (e) => { S.report_name = e.target.value.trim().replace(/[\\/:*?"<>|]+/g, "_"); save(); };
    },
    refresh(S) { $$("#sr-configs button").forEach((b) => b.classList.toggle("on", S.configs === b.dataset.k)); },
    summary: (S, files) => `${files.length} parça okunacak · sac olmayanlar atlanır`,
  });
})();
