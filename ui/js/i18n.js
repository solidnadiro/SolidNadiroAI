// SolidNadiro AI - arayüz dili (Türkçe / English)
// Arayüz Türkçe yazılır; English seçilince ekrandaki metinler bu sözlükle çevrilir.
// Sözlükte olmayan metin Türkçe kalır (program bozulmaz).
const LANG = (localStorage.getItem("nf.lang") || "tr") === "en" ? "en" : "tr";

const EN = {
  // ---- genel
  "SolidNadiro": "SolidNadiro", "SolidNadiro AI": "SolidNadiro AI", "SolidWorks": "SolidWorks", "LM Studio": "LM Studio",
  "Ayarlar": "Settings", "Kapat": "Close", "Kaydet": "Save", "İptal": "Cancel", "Sil": "Delete", "Aç": "Open",
  "Yenile": "Refresh", "Dene": "Try", "Durdur": "Stop", "Gönder": "Send", "Kullan": "Use", "Seç...": "Choose...",
  "Seç…": "Choose…", "Ekle…": "Add…", "Not": "Note", "Diğer": "Other", "Deneysel": "Beta", "Bağlantı": "Connection",
  "İndir": "Download", "İndiriliyor…": "Downloading…", "İndirme başarısız": "Download failed",
  "İndirme başlatılamadı": "Download could not be started", "Tamamlandı": "Completed", "Doğrulandı": "Verified",
  "Duraklatıldı": "Paused", "Başlatılıyor…": "Starting…", "başlıyor…": "starting…", "çalışıyor…": "running…",
  "Çalışıyor…": "Running…", "çalışıyor": "running", "duraklatılıyor…": "pausing…", "Okunuyor…": "Reading…",
  "Uygulanıyor…": "Applying…", "Öneriliyor…": "Suggesting…", "Modeller deneniyor…": "Testing models…",
  "Açılamadı": "Could not open", "açılamadı": "could not open", "Gönderilemedi": "Could not send", "Seçilemedi": "Could not select",
  "Değişiklik yok": "No changes", "Devre dışı": "Disabled", "Etkinleştir": "Enable", "Favori": "Favorite",
  "Daha fazla seçenek": "More options", "Varsayılanlara dön": "Reset to defaults", "Otomatik": "Automatic",
  "Otomatiğe dön": "Back to automatic", "Satırı kaldır": "Remove row", "isteğe bağlı": "optional", "bağlı": "connected",
  "hazır": "ready", "kapalı": "off", "değer": "value", "ad yaz": "type a name", "şablon": "template",
  "— seçilmedi —": "— not selected —", "— yok —": "— none —", "virgülle ayır": "separate with commas",
  "Dosyayı aç": "Open file", "Klasörü aç": "Open folder", "Gezgin'de göster": "Show in Explorer",
  "SolidWorks'te aç": "Open in SolidWorks", "Dosya konumunu aç": "Open file location", "Açık belge yok.": "No open document.",
  "Etkin belge yok": "No active document", "Henüz render yok.": "No renders yet.", "Sohbete dön": "Back to chat",
  "Renk seç": "Pick a color", "Başka bir renk seç": "Pick another color", "Dosya seçin": "Choose a file",
  "Klasör seçin": "Choose a folder", "Excel dosyası seçin": "Choose an Excel file", "Seç… ile ekleyin": "Add with Choose…",
  "Boş: SolidNadiro output klasörü": "Empty: SolidNadiro output folder", "Boş: SolidWorks'te açık belge": "Empty: open SolidWorks document",
  "Klasör seç": "Choose folder", "Dosya seç": "Choose file",

  // ---- üst çubuk ve sekmeler
  "Ajan": "Agent", "AI Ajan (deneysel)": "AI Agent (experimental)", "Resim": "Image", "Araçlar": "Tools",
  "Parametre": "Parameters", "Parametreler": "Parameters", "Render": "Render", "İşler": "Jobs", "Son işler": "Recent jobs",
  "Araç ya da dosya ara: DXF, BOM, şase… (Ctrl+K)": "Search tools or files: DXF, BOM, frame… (Ctrl+K)",
  "Araç": "Tool",

  // ---- ajan
  "Ne yapalım?": "What shall we build?", "İsteğini yaz…": "Type your request…", "Sohbeti temizle": "Clear chat",
  "Son işlemi geri al": "Undo last action", "İşlem kaydı": "Activity log", "Görsel kontrol": "Visual check",
  "Görsel doğrulama…": "Visual verification…", "Modeli görsel olarak doğrula": "Verify the model visually",
  "Görsel, STEP ya da makro ekle": "Attach an image, STEP or macro",
  "Bırak: görsel → parça · STEP/IGES → içe aktar · makro → çalıştır": "Drop: image → part · STEP/IGES → import · macro → run",
  "Yaz ya da teknik resim, STEP veya makro dosyasını buraya bırak.": "Type, or drop a drawing, STEP or macro file here.",
  "Deneysel özellik: ajanın yaptığı modeli kontrol edin.": "Experimental feature: check the model the agent builds.",
  "Derin düşünme: karmaşık resim ve makine tasarımında daha dikkatli (daha yavaş)": "Deep thinking: more careful on complex drawings and machine design (slower)",
  "Belleği boşalt": "Free memory", "Modeller bellekten boşaltıldı": "Models unloaded from memory",
  "Kod onayı": "Code approval", "Onayla": "Approve", "Çalıştır": "Run", "Modeli oluştur": "Build the model",
  "Onaylanan işlem çalışıyor…": "Approved action is running…", "Düzeltme: ...": "Correction: ...",
  "Sohbet ve kod": "Chat and code", "Kod çalıştı ": "Code ran ", "Doğrulama başarısız": "Verification failed",
  "Silinemedi": "Could not delete", "Model kullanmadan örnek projeyi kurar": "Builds the sample project without a model",
  "Modelleme ortamı hazır": "Modelling environment ready", "Kurulum başarısız: ": "Setup failed: ",
  "Kurulum başlatılamadı": "Setup could not be started",

  // ---- büyük montaj
  "Büyük montaj modu": "Large assembly mode", "Büyük montaj modu: ürün ağacını çıkarıp parçaları tek tek modeller": "Large assembly mode: builds the product tree and models the parts one by one",
  "Proje seçin…": "Choose a project…", "+ Yeni": "+ New", "Proje adı (isteğe bağlı)": "Project name (optional)",
  "Ürünü tarif edin: ör. 3 m konveyör bant sistemi, 400 mm bant, tamburlar, rulmanlı yataklar, şase": "Describe the product: e.g. 3 m belt conveyor, 400 mm belt, drums, bearings, frame",
  "Ağaç çıkarılıyor": "Building product tree", "Parçalar modelleniyor": "Modelling parts", "Bazı parçalar başarısız": "Some parts failed",
  "Montaj STEP'ini aç": "Open assembly STEP", "Montajı tek STEP olarak al": "Export assembly as one STEP",
  "Yerleşimi yeniden hesapla": "Recalculate placement",
  "Parçaların montajdaki yerleri gerçek ölçüleriyle yeniden hesaplanır, denetlenir ve montaj yeniden kurulur": "Part positions are recalculated from their real dimensions, checked and the assembly is rebuilt",
  "Deneysel özellik. Yerel modelle (LM Studio) çalışmak verimsizdir; yalnız küçük projeler için uygundur. Büyük projelerde Ayarlar'dan bulut modeli seçin.": "Experimental feature. Working with a local model (LM Studio) is inefficient and only suits small projects. For large projects choose a cloud model in Settings.",
  "Bileşen": "Component", "bileşen": "components", "gövde": "bodies",

  // ---- resim
  "Resimden parça (deneysel)": "Part from image (experimental)", "Teknik resim ya da el çizimi": "Technical drawing or hand sketch",
  "Bir görsel seçin (PNG, JPG)": "Choose an image (PNG, JPG)", "Tıkla, sürükle-bırak ya da Ctrl+V": "Click, drag and drop or Ctrl+V",
  "Resim seç…": "Choose image…", "Resmi değiştir": "Change image", "Yapıştırılan resim": "Pasted image",
  "Başka resim için tıklayın ya da sürükleyin": "Click or drag for another image",
  "Resim bu bilgisayarda okunur. Okunan ölçüler önce burada gösterilir; düzeltip onayladığınızda parça kurulur ve ölçülerek kontrol edilir.": "The image is read on this computer. The dimensions found are shown here first; once you correct and approve them the part is built and checked by measuring.",
  "Deneysel özellik: oluşan parçanın ölçülerini kontrol edin.": "Experimental feature: check the dimensions of the resulting part.",
  "Deneysel: sonuçları kontrol edin": "Experimental: check the results", "Görsel okuma": "Image reading",
  "Çizim okundu": "Drawing read", "Çizim okundu, parça kuruluyor…": "Drawing read, building the part…",
  "Okunan ölçüleri kontrol edin, gerekirse düzeltin.": "Check the dimensions read and correct them if needed.",
  "Yöntem": "Method", "Boolean (görünüş kesişimi)": "Boolean (view intersection)", "Mevcut yöntem (derinlik bantları)": "Classic method (depth bands)",
  "Boolean: her görünüşün dış hattı ayrı gövde olarak tam boy uzatılır, Birleştir > Ortak ile ortak hacim alınır, sonra delikler açılır. Mevcut yöntem: profil görünüşü bölge bölge derinlik bantlarıyla uzatılır. Seçilen yöntem tek başına çalışır, öbürüne geçilmez.": "Boolean: each view's outline is extruded full length as a separate body, Combine > Common keeps the shared volume, then holes are cut. Classic method: the profile view is extruded region by region with depth bands. The chosen method runs on its own and does not switch to the other.",
  "Kurulan model çizimle görsel model tarafından karşılaştırılır (yaklaşık 15-30 sn ek süre)": "The built model is compared with the drawing by the vision model (about 15-30 s extra)",
  "Gelişmiş: kutuları düzenle": "Advanced: edit boxes", "Elle yapılan kutu ve ölçü değişikliklerini sil": "Discard manual box and dimension edits",
  "Görünüş kutularını taşıyın, köşeden boyutlandırın, boş yere sürükleyerek yeni kutu çizin; her kutuyu Ön, Üst, Sağ, Sol ya da İzometri diye etiketleyin": "Move the view boxes, resize them from a corner, drag on empty space to draw a new box; label each box Front, Top, Right, Left or Isometric",
  "Kutuların içini büyütüp ölçüleri yeniden okur; verdiğiniz harfler ve kapattığınız ölçüler korunur": "Enlarges the boxes and reads the dimensions again; your letters and switched-off dimensions are kept",
  "Kutuyu sil": "Delete box", "Ölçü eşleme": "Dimension mapping", "Ölçü eşlemeyi güncelle": "Update dimension mapping",
  "Aynı kenarı gösteren ölçülere aynı harfi verin (ör. öndeki yatay 25 ile üstteki Ø25). Kurulumdan sonra bu harfler SolidWorks'te global değişken olur ve ölçüler onlara bağlanır. Gizli/ince çizgilere ait ölçüleri kapatın.": "Give the same letter to dimensions that show the same edge (e.g. the horizontal 25 in front and Ø25 on top). After building, these letters become global variables in SolidWorks and the dimensions are linked to them. Switch off dimensions of hidden/thin lines.",
  "Harfleri temizle": "Clear letters", "Öner": "Suggest", "Öneri çıkmadı": "No suggestions", "Tıkla: değişken ata": "Click: assign a variable",
  "Kapalı ölçü modele girmez (ör. gizli/ince çizgi)": "A switched-off dimension is not used in the model (e.g. hidden/thin line)",
  "+ Yatay ölçü": "+ Horizontal dim.", "+ Dikey ölçü": "+ Vertical dim.",
  "Okunamayan yatay ölçüyü ekle: tıklayıp resimde yerine tıklayın": "Add a horizontal dimension that was not read: click, then click its place on the image",
  "Okunamayan dikey ölçüyü ekle: tıklayıp resimde yerine tıklayın": "Add a vertical dimension that was not read: click, then click its place on the image",
  "Görünüş": "View", "Yön": "Direction", "Değişken": "Variable", "Ölçü": "Dimension", "ölçü": "dimension",
  "yatay": "horizontal", "dikey": "vertical", "çap": "diameter", "yarıçap": "radius", "değişken yok": "no variables",
  "Yeni ölçü bulunamadı; eksik ölçüyü + Yatay/Dikey ölçü ile ekleyebilirsiniz": "No new dimensions found; add a missing one with + Horizontal/Vertical dim.",
  "Parçaya dönüştür": "Convert to part", "Parçaya nereden bakılsın?": "Where should we look at the part from?",

  // ---- araçlar
  "Becerilerim": "My skills", "(sohbette başarıyla çalışan ve kaydettiğiniz akışlar)": "(flows that worked in chat and that you saved)",
  "Beceri silinsin mi?": "Delete this skill?", "Beceri çalışıyor, sonuç AI Ajan sekmesinde": "Skill is running, the result is in the AI Agent tab",
  "Klasöre toplu uygula": "Apply to a whole folder", "alt klasörler dahil": "include subfolders", "değişiklikleri kaydet": "save changes",
  "Pencerede açılır": "Opens in a window", "Dosyalar": "Files", "güncelle": "update", "Klasörler": "Folders",
  "Dizini oluştur": "Build the index", "Dosya araması için önce dizin oluşturulmalı.": "Build the index first to search files.",
  "Kaydet ve dizini güncelle": "Save and update the index", "Dosya dizini güncelleniyor…": "Updating file index…",
  "Dosya dizini ve özellikler güncelleniyor… (ilk seferde uzun sürebilir)": "Updating file index and properties… (the first time can take long)",
  "Bu klasörler ve alt klasörlerindeki SolidWorks, STEP, DXF ve PDF dosyaları dizine alınır. Her satıra bir klasör.": "SolidWorks, STEP, DXF and PDF files in these folders and their subfolders are indexed. One folder per line.",
  "Parça ve montajların özel özelliklerini ve malzemesini de dizinler (SolidWorks açık olmalı; yalnız değişen dosyalar okunur)": "Also indexes custom properties and materials of parts and assemblies (SolidWorks must be open; only changed files are read)",
  "Toplu işlem merkezi: çalışan ve geçmiş işler, raporlar, tekrar çalıştır": "Batch job center: running and past jobs, reports, run again",
  "Aynı dosya ve ayarlarla tekrar çalıştır": "Run again with the same files and settings", "Geçmiş": "History", "hata": "error",
  "Görev": "Task", "Görev ayarları": "Task settings",

  // tool categories and cards
  "Teknik resim": "Drawings", "Malzeme listesi ve montaj": "BOM and assembly", "Sac ve profil": "Sheet metal and profiles",
  "Özellikler ve toplu işler": "Properties and batch jobs", "dışa aktarma": "export",
  "Teknik resim oluştur": "Create drawings", "Otomatik teknik resim": "Automatic drawing",
  "Seçilen parça ve montajlara görünüşlü, ölçülü teknik resim açar; istenirse PDF/DXF de alır.": "Creates dimensioned drawings with views for the selected parts and assemblies; optionally exports PDF/DXF too.",
  "Etkin parçadan 3 görünüş + izometrik, model ölçüleri ve PDF.": "3 views + isometric, model dimensions and PDF from the active part.",
  "PDF oluştur": "Create PDF", "Teknik resimleri tüm sayfalarıyla PDF yapar, istenirse yer imli tek PDF'te birleştirir.": "Turns drawings into PDF with all sheets, optionally merged into one bookmarked PDF.",
  "Antet değiştir": "Change title block", "Teknik resimlerin sayfa formatını toplu değiştirir, antetteki bilgileri yazar.": "Changes the sheet format of drawings in bulk and fills in the title block.",
  "Toplu format dönüştürücü": "Batch format converter",
  "Klasör, dosya, açık belgeler ya da montajdan seçilen dosyaları STEP, IGES, STL, PDF, DWG, DXF ve diğer biçimlere kaydeder. Adım adım pencerede açılır.": "Saves files from a folder, file list, open documents or an assembly as STEP, IGES, STL, PDF, DWG, DXF and other formats. Opens as a step-by-step window.",
  "STEP + DXF (tek parça)": "STEP + DXF (single part)", "Etkin parçayı STEP, en büyük düz yüzünü DXF olarak kaydeder.": "Saves the active part as STEP and its largest flat face as DXF.",
  "Gelişmiş kaydet": "Advanced save", "Kaydet ve çıktı al": "Save and export",
  "Yeniden oluştur, revizyonu artır, kaydet ve PDF/STEP/DXF çıktılarını tek seferde al.": "Rebuild, bump the revision, save and export PDF/STEP/DXF in one go.",
  "Kaydederken sac kalınlığı, açınım ölçüsü, profil, boy ve ağırlığı özel özelliklere yazar; aynı adlı teknik resmi de günceller. İsterseniz her kayıtta kendiliğinden çalışır.": "On save, writes sheet thickness, flat pattern size, profile, length and weight to custom properties and updates the drawing of the same name. Can run automatically on every save.",
  "Resimli malzeme listesi": "Illustrated BOM", "Montajların malzeme listesini parça resimleri, adet, özellik, malzeme ve kütleyle Excel'e döker.": "Exports assembly BOMs to Excel with part images, quantities, properties, materials and mass.",
  "Montaj ağacı şeması": "Assembly tree diagram", "Montajın hiyerarşisini resimli, adetli bir ağaç şeması olarak çıkarır (yazdırılabilir HTML).": "Exports the assembly hierarchy as an illustrated tree diagram with quantities (printable HTML).",
  "Nerede kullanıldı": "Where used", "Bir parça ya da alt montajın hangi montaj ve teknik resimlerde kullanıldığını bulur": "Finds which assemblies and drawings use a part or subassembly",
  "Toplu bileşen ekle": "Batch insert components", "Bir klasördeki (ya da listedeki) parça ve montajları etkin montaja yan yana dizerek ekler; adet ve aralık verilebilir": "Inserts parts and assemblies from a folder (or list) into the active assembly side by side; quantity and spacing can be set",
  "Proje kopyala (Pack and Go)": "Copy project (Pack and Go)", "Montajı parçaları ve teknik resimleriyle yeni klasöre kopyalar, adlara önek/sonek ekler.": "Copies an assembly with its parts and drawings to a new folder and adds a prefix/suffix to names.",
  "Çakışma kontrolü": "Interference check", "Etkin montajda girişim kontrolü.": "Interference check on the active assembly.",
  "Kütle özellikleri": "Mass properties", "Kütle, hacim, yüzey alanı ve ağırlık merkezi.": "Mass, volume, surface area and centre of gravity.",
  "Model sağlık raporu": "Model health report", "Hatalı unsur ve ilişkiler, tanımsız eskizler, eksik malzeme.": "Failing features and mates, underdefined sketches, missing materials.",
  "Dosya geçmişi ve bilgileri": "File history and info",
  "Etkin belgenin unsur geçmişini (oluşturma ve değişiklik tarihleri, kim oluşturdu), kaydedildiği SolidWorks sürümlerini ve dosya bilgilerini HTML rapor olarak açar": "Opens the feature history of the active document (creation and change dates, author), the SolidWorks versions it was saved in and file info as an HTML report",
  "Etkin belgenin (ya da verilen dosyanın) bulunduğu klasörü Gezgin'de açar ve dosyayı seçer": "Opens the folder of the active document (or the given file) in Explorer and selects the file",
  "Sac açınımı al (DXF/DWG)": "Export flat patterns (DXF/DWG)",
  "Sac parçaların açınımını lazer ve CNC için DXF/DWG olarak kaydeder; montajdan adetleriyle, kalınlığa göre klasörlü. Adım adım pencerede açılır.": "Saves sheet metal flat patterns as DXF/DWG for laser and CNC; from an assembly with quantities, in folders by thickness. Opens as a step-by-step window.",
  "Sac raporu (Excel)": "Sheet metal report (Excel)", "Kalınlık, malzeme, açınım ölçüsü ve alanı, büküm, kesme boyu, kütle ve adet; kalınlığa göre sipariş özeti.": "Thickness, material, flat size and area, bends, cut length, mass and quantity; order summary by thickness.",
  "Sacı düz aç / bük": "Flatten / fold sheet metal", "Etkin sac parçayı düz açar ya da tekrar büker.": "Flattens the active sheet metal part or folds it back.",
  "Kesim listesi (Excel)": "Cut list (Excel)", "Kaynaklı parçanın kesim listesini (eleman, adet, boy, malzeme) Excel'e kaydeder.": "Saves the weldment cut list (member, quantity, length, material) to Excel.",
  "Profil kesim optimizasyonu": "Profile cutting optimization", "Kaynaklı parçaların profillerini stok boylara en az fireyle yerleştirir, kesim planını Excel'e döker.": "Nests weldment profiles into stock lengths with minimum waste and exports the cutting plan to Excel.",
  "Profilleri STEP olarak ayır": "Split profiles to STEP", "Kesim listesindeki her benzersiz profili ayrı STEP dosyası yapar.": "Saves every unique profile in the cut list as a separate STEP file.",
  "Sınırlayıcı kutu (dış ölçüler)": "Bounding box (overall size)", "Parçaların boy, en, yüksekliğini pay ve yuvarlamayla özel özelliğe yazar, Excel'e döker.": "Writes part length, width and height with allowance and rounding to custom properties and exports to Excel.",
  "Malzeme ata": "Assign material", "Etkin parçaya SOLIDWORKS kütüphanesinden malzeme atar.": "Assigns a material from the SOLIDWORKS library to the active part.",
  "RAL renk kataloğu": "RAL color catalogue", "RAL Classic renklerinden seçip parçaları boyar, 'Renk' ve 'Yüzey' bilgisini dosyaya yazar.": "Paints parts with RAL Classic colors and writes 'Color' and 'Finish' into the file.",
  "Toplu özel özellik": "Batch custom properties", "Seçilen dosyalarda özellik yazar, siler ya da adını değiştirir; önce önizleme.": "Writes, deletes or renames properties in the selected files; preview first.",
  "Özellikleri Excel ile düzenle": "Edit properties in Excel", "Özellikleri Excel'e aktar, düzenle, dosyalara geri yaz.": "Export properties to Excel, edit them, write them back to the files.",
  "Toplu görevler": "Batch tasks",
  "Seçtiğiniz görevleri (birim, görüntü kalitesi, konfigürasyonları güncelle, kesim listesi, Toolbox bayrağı, sınırlayıcı kutu, makro, unsur adları, kaydet) tüm dosyalarda sırayla uygular.": "Applies the tasks you choose (units, image quality, update configurations, cut list, Toolbox flag, bounding box, macro, feature names, save) to all files in turn.",
  "STEP içe aktarma": "STEP import", "parametrik parça": "parametric part", "montajı parametrik kurma": "parametric assembly build",
  "alınmış gövdeyi parametrik kurma": "rebuilding an imported body parametrically", "kaynaklı çerçeve": "weldment frame",
  "sac parça": "sheet metal part", "standart parça": "standard part", "teknik resimden parça": "part from drawing",
  "proje kopyası": "project copy", "özellik silme": "property delete", "özellik tablosu": "property table", "özellikler": "properties",

  // form fields
  "Kapsam": "Scope", "Klasör": "Folder", "Alt klasörler dahil": "Include subfolders", "Çıktı klasörü": "Output folder",
  "Dosya adı şablonu": "File name pattern", "Biçimler": "Formats", "Kâğıt": "Sheet", "PDF de al": "Also export PDF",
  "PDF'leri tek dosyada birleştir": "Merge PDFs into one file", "Var olanları atla": "Skip existing",
  "Özellikler (her satır Ad=Değer)": "Properties (one Name=Value per line)", "Malzeme": "Material", "Ön ek": "Prefix",
  "Son ek": "Suffix", "Teknik resimleri de kopyala": "Copy drawings too", "Düz aç": "Flatten", "İşlem": "Action",
  "Excel dosyası": "Excel file", "Konfigürasyon": "Configuration", "Renk": "Color", "Malzeme veritabanı": "Material database",
  "Dosya": "File", "Aranacak klasörler": "Folders to search", "Eklenecek dosyalar": "Files to insert", "Adet": "Quantity",
  "Aralık (mm)": "Spacing (mm)", "Etkin belge": "Active document", "Etkin montaj + parçaları": "Active assembly + its parts",
  "Excel'e aktar": "Export to Excel", "Excel'den geri yaz": "Write back from Excel", "Dosya adı": "File name",
  "Hangi dosyalar işlensin: SolidWorks'te açık belge, açık montaj ve tüm parçaları ya da bir klasördeki dosyalar.": "Which files to process: the open SolidWorks document, the open assembly and all its parts, or the files in a folder.",
  "İşlenecek SolidWorks dosyalarının bulunduğu klasör.": "Folder that holds the SolidWorks files to process.",
  "Oluşan dosyaların kaydedileceği klasör. Boş bırakırsanız SolidNadiro'nun output klasörüne kaydedilir.": "Folder for the resulting files. If empty they go to SolidNadiro's output folder.",
  "Dosya adları: {name} dosya adı, {config} konfigürasyon, {material} malzeme, {thickness} sac kalınlığı, {qty} adet.": "File names: {name} file name, {config} configuration, {material} material, {thickness} sheet thickness, {qty} quantity.",
  "Dosya adları: {name} dosya adı, {config} konfigürasyon, {material} malzeme, {length} boy, {qty} adet.": "File names: {name} file name, {config} configuration, {material} material, {length} length, {qty} quantity.",
  "Örn. step, iges, stl, pdf, dxf, dwg, x_t (virgülle ayırın).": "E.g. step, iges, stl, pdf, dxf, dwg, x_t (comma separated).",
  "Aynı adlı çıktı zaten varsa yeniden üretilmez.": "Outputs that already exist with the same name are not produced again.",
  "SOLIDWORKS malzeme kütüphanesindeki ad (listeden seçin ya da yazın).": "Name in the SOLIDWORKS material library (pick from the list or type).",
  "Kopyalanan dosya adlarının başına eklenir.": "Added to the start of copied file names.", "Kopyalanan dosya adlarının sonuna eklenir.": "Added to the end of copied file names.",
  "Excel'den geri yazarken: daha önce aktarıp düzenlediğiniz Excel dosyası.": "When writing back from Excel: the Excel file you exported and edited earlier.",
  "Boş: etkin konfigürasyon.": "Empty: active configuration.", "Boş: varsayılan konfigürasyon.": "Empty: default configuration.",
  "Boş bırakırsanız SolidWorks'te açık olan belge kullanılır.": "If empty, the document open in SolidWorks is used.",
  "Bu dosyayı kullanan montaj ve resimler bu klasörlerde aranır.": "Assemblies and drawings that use this file are searched in these folders.",
  "Montaja eklenecek parça/montaj dosyaları; yanlarında adet ve aralıkla yan yana dizilir.": "Part/assembly files to insert; they are placed side by side with the given quantity and spacing.",
  "Teknik resim kâğıt boyutu (A4, A3, A2...).": "Drawing sheet size (A4, A3, A2...).",
  "6061 Alaşımı": "6061 Alloy", "Pirinç": "Brass", "Bakır": "Copper", "Dökme Demir": "Cast Iron", "PE Yüksek Yoğunluk": "PE High Density",

  // ---- parametre
  "Değişken": "Variable", "Global değişkenleri oluştur": "Create global variables", "Uygula ve yeniden oluştur": "Apply and rebuild",
  "Uygulandı, model yeniden oluşturuldu": "Applied, model rebuilt", "SolidWorks'teki etkin modeli yeniden oku": "Re-read the active SolidWorks model",
  "SolidWorks'te bir parça, yüz ya da bileşen seçin, sonra basın": "Select a part, face or component in SolidWorks, then press",
  "Seçileni getir": "Get selection", "Ölçü ara (ad, unsur ya da değişken)": "Search dimensions (name, feature or variable)",
  "Yalnız önemli ölçüler": "Key dimensions only", "Konfigürasyon adı": "Configuration name", "konfigürasyon adı": "configuration name",
  "Yeni konfigürasyon adı": "New configuration name", "Yeni konfigürasyon olarak ekle": "Add as a new configuration",
  "(değiştirdiğiniz ölçüler yalnız bu konfigürasyonda geçerli olur)": "(the dimensions you change apply only to this configuration)",
  "Konfigürasyon eklendi:": "Configuration added:", "Konfigürasyon etkin:": "Configuration active:", "Konfigürasyonu sil": "Delete configuration",
  "Konfigürasyonlar okunuyor…": "Reading configurations…", "+ Konfigürasyon": "+ Configuration", "Konfigürasyon tablosu": "Configuration table",
  "Çözülmüş": "Resolved", "Bastırılmış": "Suppressed", "+ Unsur durumu sütunu…": "+ Feature state column…",
  "Değer yalnız o satırdaki konfigürasyonda değişir. Yeni satır yeni konfigürasyon olur; uygulamadan sonra her konfigürasyon yeniden oluşturulup hata denetlenir.": "A value changes only in that row's configuration. A new row becomes a new configuration; after applying, each configuration is rebuilt and checked for errors.",
  "Tabloyu uygula": "Apply table", "Tasarım tablosu (Excel)": "Design table (Excel)",
  "Tabloyu belgeye SolidWorks tasarım tablosu olarak ekler (Excel gerekir)": "Inserts the table into the document as a SolidWorks design table (needs Excel)",
  "Tablo belgeye SolidWorks tasarım tablosu olarak eklenecek (Excel arka planda açılır). Devam edilsin mi?": "The table will be inserted as a SolidWorks design table (Excel opens in the background). Continue?",
  "Excel tasarım tablosunu okuyup bu tabloya doldurur": "Reads an Excel design table and fills this table",
  "SolidWorks tasarım tablosu düzeninde Excel dosyası": "Excel file in SolidWorks design table layout", "Tasarım tablosu eklendi": "Design table inserted",
  "Excel'e aktarıldı": "Exported to Excel", "Bütün ölçüler zaten bir değişkene bağlı": "All dimensions are already linked to a variable",
  "Değişkene bağlı: değeri değişkenden değiştirin": "Linked to a variable: change the value through the variable",
  "Modelde görünen parça yok.": "No visible parts in the model.", "yeni değişken": "new variable", "yeni özellik": "new property",
  "değer ya da ifade": "value or expression", "Açıklama|text": "Description|text", "Parça No|text": "Part No|text", "Kütle|SW-Mass": "Mass|SW-Mass",
  "Kütle": "Mass", "kütle": "mass", "Yoğunluk": "Density", "Yüzey alanı": "Surface area", "ilişki": "mate",
  "Bu parçanın tüm kopyalarına uygula": "Apply to all instances of this part", "Parça": "Part", "Tüm ölçüler": "All dimensions",

  // ---- render
  "Render Stüdyosu": "Render Studio", "Render al": "Render", "Render hazır": "Render ready", "Render başarısız": "Render failed",
  "Render başlatılamadı": "Render could not be started", "Son render": "Last render", "Önceki renderlar": "Previous renders",
  "Render motoru gerekli": "Render engine required", "Render motoru hazır": "Render engine ready", "Render motorunu indir": "Download the render engine",
  "Fotoğraf gerçekliğinde görüntü için ücretsiz Blender motoru bir kez indirilir. Sonra her şey bu bilgisayarda, internetsiz çalışır.": "For photorealistic images the free Blender engine is downloaded once. After that everything runs on this computer, offline.",
  "Daha gerçekçi ışık ve yansıma için stüdyo ışık haritaları eksik.": "Studio light maps for more realistic light and reflections are missing.",
  "Malzeme ve renk": "Material and color", "Parçaya tıklayın, yanında malzeme ve renk seçici açılır. Dokunmadıklarınız SolidWorks görünümüyle gelir.": "Click a part to open the material and color picker next to it. Parts you don't touch keep their SolidWorks look.",
  "Tümünü SolidWorks'e döndür": "Reset all to SolidWorks", "Ortam": "Environment", "Zemin ve gölge": "Floor and shadow",
  "Kalite": "Quality", "Görüntü oranı": "Aspect ratio", "Lens": "Lens", "Birden çok açı (sırayla render)": "Multiple angles (rendered in turn)",
  "En az bir açı seçin": "Choose at least one angle", "Ekrandaki açıda SolidWorks'teki yakınlaştırmayı aynen al": "On the screen angle, keep the SolidWorks zoom as is",
  "Arka planı sil (şeffaf PNG, sunum ve web için)": "Remove background (transparent PNG, for presentations and web)",
  "Arka planı flulaştır (alan derinliği)": "Blur the background (depth of field)", "Ön izleme zemini:": "Preview background:",
  "Açık gri": "Light grey", "Damalı": "Checkered", "Sarı": "Yellow", "Yeşil": "Green", "Trafik kırmızı": "Traffic red",
  "orta üst": "top centre", "sağ alt": "bottom right", "sağ orta": "middle right", "sağ üst": "top right", "sol üst": "top left",
  "işlemci": "CPU", "ekran kartı": "GPU", "Klasör:": "Folder:",

  // ---- ayarlar
  "Yapay zekâ kaynağı": "AI source", "Yapay zekâ kaynağı:": "AI source:", "Yerel": "Local", "Bulut": "Cloud",
  "Otomatik ": "Automatic ", "Yerel modeller (LM Studio)": "Local models (LM Studio)", "Hızlı model": "Fast model",
  "Güçlü model": "Strong model", "Büyük model": "Large model", "Model": "Model", "Sağlayıcı": "Provider",
  "Adres (OpenAI uyumlu)": "Address (OpenAI compatible)", "API anahtarı": "API key", "Bulut modeli": "Cloud model",
  "Yedek modeller": "Fallback models", "Modelleri tara": "Scan models", "Bulut hatası:": "Cloud error:", "Tarama hatası:": "Scan error:",
  "kayıtlı (değiştirmek için yenisini yaz)": "saved (type a new one to change)", "ör. gemini-3.8-flash, gemini-3.6-flash, gemini-3.5-flash-lite": "e.g. gemini-3.8-flash, gemini-3.6-flash, gemini-3.5-flash-lite",
  "Her şey bu bilgisayarda, LM Studio modelleriyle çalışır.": "Everything runs on this computer with LM Studio models.",
  "Tüm istekler bulut modeline gider.": "All requests go to the cloud model.",
  "Basit işler yerelde; zor işler (karmaşık resim, makine tasarımı) buluta gider.": "Simple jobs run locally; hard ones (complex drawings, machine design) go to the cloud.",
  "Bulut için aşağıya API anahtarı girin.": "Enter an API key below for the cloud.",
  "zor yazıdan-CAD işleri, isteğe bağlı": "hard text-to-CAD jobs, optional",
  "Bir modelin kotası dolunca sıradakine geçilir (ücretsiz planda kota model başınadır). Hepsi dolarsa LM Studio açıksa yerel modelle devam edilir. \"Modelleri tara\" anahtarınızın gerçekten kullanabildiği modelleri bulup bu listeyi doldurur (her model için 1 istek harcar).": "When a model's quota runs out the next one is used (on the free plan the quota is per model). If all are used up and LM Studio is open, the local model takes over. \"Scan models\" finds the models your key can really use and fills this list (it spends 1 request per model).",
  "LM Studio'da indirilmiş model bulunamadı.": "No downloaded model found in LM Studio.", "Yerel modeller kaydedildi": "Local models saved",
  "Arayüz dili": "Interface language",
  "ör. malzeme kalınlığı 8 mm, 1. açı izdüşüm": "e.g. material thickness 8 mm, first angle projection",
  "Ölçü:": "Dimension:", "Kod çalıştı": "Code ran", "Türkçe": "Türkçe", "English": "English",

  // ajan örnekleri
  "Modelleme": "Modelling", "Sac ve kaynak": "Sheet metal and weldments", "Teknik resim ve çıktı": "Drawings and output", "Montaj": "Assembly",
  "100x60x20 blok, ortasında 16 mm delik, köşelere 3 mm radyus": "100x60x20 block, 16 mm hole in the middle, 3 mm fillets on the corners",
  "M10x50 cıvata, somun ve pul": "M10x50 bolt, nut and washer",
  "Flanş: dış çap 160, kalınlık 16, 8 adet Ø14 delik, PCD 130": "Flange: outer diameter 160, thickness 16, 8 × Ø14 holes, PCD 130",
  "2 mm U sac: 40-100-40, derinlik 200, açınım DXF": "2 mm U sheet: 40-100-40, depth 200, flat pattern DXF",
  "40x40 kutu profilden 1000x600x800 şase, kesim listesi": "1000x600x800 frame from 40x40 box section, cut list",
  "Montajdaki tüm parçaların teknik resmini çıkar, tek PDF yap": "Make drawings of all parts in the assembly as one PDF",
  "Montajdaki tüm parçaları STEP olarak dışa aktar": "Export all parts in the assembly as STEP",
  "Bu montajdaki tüm sacların DXF'ini al ve malzeme listesini Excel'e dök": "Export DXFs of all sheet metal parts in this assembly and the BOM to Excel",
  "Küçük bir bant konveyör tasarla: parçaları araştır, ürün ağacı ve BOM çıkar, montajı kur": "Design a small belt conveyor: research the parts, make the product tree and BOM, build the assembly",

  // diğer
  "Öneriyi uygula": "Apply suggestion", "Etkin belgede çalıştır": "Run on the active document", "Klasöre uygula": "Apply to folder",
  "Montajda adet, malzeme ve ağırlıklı BOM; parçada kesim listesi Excel tablosu üretir.": "Makes a BOM with quantities, materials and weights for assemblies, and a cut list Excel table for parts.",
  "Kesim listesi profillerini STEP olarak dışa aktar": "Export cut list profiles as STEP",
  "Kesim listesindeki her benzersiz profili {Description}_L{Length}mm_Adet{Qty}.STEP adıyla kaydeder.": "Saves every unique profile in the cut list as {Description}_L{Length}mm_Qty{Qty}.STEP.",
  "Sac metal açınımlarını DXF olarak dışa aktar": "Export sheet metal flat patterns as DXF",
  "Etkin parçanın (ya da montajdaki tüm parçaların) sac açınımlarını DXF kaydeder.": "Saves sheet metal flat patterns of the active part (or all parts in the assembly) as DXF.",
  "SolidWorks'te açık belge yok.": "No document open in SolidWorks.", "OpenAI uyumlu (özel adres)": "OpenAI compatible (custom address)",

  // render seçenekleri
  "Ekrandaki açı": "Screen angle", "SolidWorks'te nasıl çevirdiyseniz o açı": "The angle you turned it to in SolidWorks",
  "Ürün fotoğrafı": "Product photo", "Hafif yukarıdan, önden ve sağdan": "Slightly from above, front and right",
  "İzometrik": "Isometric", "Üç yüz eşit görünür": "Three faces seen equally", "Sol üst köşe": "Top left corner",
  "Önden ve soldan, yukarıdan": "From the front-left, above", "Arka köşe": "Rear corner", "Arkadan ve sağdan, yukarıdan": "From the rear-right, above",
  "Alçak açı": "Low angle", "Aşağıdan, parçayı büyük gösterir": "From below, makes the part look big", "Ön": "Front", "Tam karşıdan": "Straight on",
  "Sağ": "Right", "Sağ yandan": "From the right side", "Üst": "Top", "Tepeden aşağı": "Looking down from the top", "Alt": "Bottom", "Alttan yukarı": "Looking up from below",
  "Geniş": "Wide", "Yakın ve abartılı derinlik; büyük makineler, iç mekân": "Close with exaggerated depth; large machines, interiors",
  "Doğal": "Natural", "Gözün gördüğüne yakın, hafif derinlik": "Close to what the eye sees, slight depth", "Normal": "Normal",
  "Dengeli; çoğu parça için en iyisi": "Balanced; best for most parts", "Tele": "Tele", "Bozulma yok, ürün kataloğu görünümü": "No distortion, product catalogue look",
  "Yakın çekim": "Close-up", "Perspektifsiz: paralel çizgiler paralel kalır (ölçekli görünüş)": "No perspective: parallel lines stay parallel (scaled view)",
  "Beyaz stüdyo": "White studio", "Kesintisiz beyaz fon, softbox ışıklar; katalog ve teklif için": "Seamless white backdrop, softbox lights; for catalogues and quotes",
  "Gri stüdyo": "Grey studio", "Nötr gri fon; metal ve parlak boyada yansımayı öne çıkarır": "Neutral grey backdrop; brings out reflections on metal and gloss paint",
  "Karanlık vitrin": "Dark showcase", "Siyah parlak zemin, kenar ışıkları; sunum için": "Glossy black floor, rim lights; for presentations",
  "Atölye": "Workshop", "Gerçek bir fabrika ortamı, ürün zeminde gölgesiyle": "A real factory setting, the product on the floor with its shadow",
  "Açık hava": "Outdoors", "Gün ışığı ve gökyüzü yansıması": "Daylight and sky reflection",
  "Hızlı": "Fast", "Yüksek": "High", "Paylaşmaya hazır": "Ready to share", "Beyaz": "White", "Siyah": "Black", "Gri": "Grey",
  "Kırmızı": "Red", "Mavi": "Blue", "Turuncu": "Orange", "Krom": "Chrome", "Paslanmaz çelik": "Stainless steel", "Alüminyum": "Aluminium",
  "Çelik": "Steel", "Plastik": "Plastic", "Mat": "Matte", "Parlak": "Glossy", "Lastik": "Rubber", "Cam": "Glass", "Ahşap": "Wood",
  // ---- v3.0.0
  "Saydamlık": "Transparency", "Opak": "Opaque", "Saydam": "Transparent",
  "Hayalet (X-ray)": "Ghost (X-ray)", "Cam gibi": "Glass-like", "Buzlu cam": "Frosted glass",
  "Kenarlar belirgin kalır, içindeki parçalar görünür": "Edges stay crisp, the parts inside show through", "Rengini koruyan berrak, kırılmalı saydamlık": "Clear, refractive transparency that keeps its colour", "Yumuşak dağıtan, mat saydamlık": "Soft, diffusing matte transparency",
  "Ajan başına LM Studio ayarları": "LM Studio settings per agent", "Bu ajanı kaydet": "Save this agent", "Ajan ayarı kaydedildi": "Agent setting saved",
  "Bağlam": "Context", "Sıcaklık": "Temperature", "En fazla token": "Max tokens",
  "LM Studio ayarı": "LM Studio setting", "Tamamı GPU": "All on GPU", "%75 GPU": "75% GPU",
  "%50 GPU": "50% GPU", "Yalnız CPU": "CPU only", "Ajan (sohbet ve SolidWorks işleri)": "Agent (chat and SolidWorks tasks)",
  "Resim / fotoğraf okuma": "Drawing / photo reading", "Montaj ve serbest tasarım (CadQuery)": "Assembly and free design (CadQuery)", "İnternet araştırması": "Web research",
  "Kullanılabilir modelleri göster": "Show available models", "Hesabımdaki modelleri göster": "Show models on my account", "Modeller okunuyor…": "Reading models…",
  "Hızlı": "Fast", "Güçlü": "Strong", "Kur": "Install",
  "Oturum aç": "Sign in", "Hesap değiştir": "Switch account", "Durumu yenile": "Refresh status",
  "Durum okunuyor…": "Reading status…", "İnternetten araştırma": "Web research", "Tasarımda hazır parça ve katalog verisi için internette araştır": "Search the web for off-the-shelf parts and catalogue data while designing",
  "İnternet araştırması açık": "Web research on", "İnternet araştırması kapalı": "Web research off", "Serbest tasarım": "Free design",
  "Adım adım": "Step by step", "Montaj motoru": "Assembly engine", "CadQuery STEP (önerilen)": "CadQuery STEP (recommended)",
  "SolidWorks (Parasolid)": "SolidWorks (Parasolid)", "Denetim temiz: çakışma ve havada parça yok": "Check clean: no clashes and no floating parts",
};

// ---- araç pencereleri (tool.html)
Object.assign(EN, {
  "Klasör ekle": "Add folder", "İçindeki parça, montaj ve resimler": "The parts, assemblies and drawings inside",
  "Dosya ekle": "Add files", "Tek tek seçin": "Pick them one by one", "Açık belgeler": "Open documents",
  "SolidWorks'te açık olanlar": "The ones open in SolidWorks", "Etkin montajdan": "From the active assembly",
  "Montaj ve tüm parçaları": "The assembly and all its parts", "Aynı adlı teknik resimleri de ekle": "Also add drawings with the same name",
  "ya da klasör/dosya yolu yapıştırıp Enter": "or paste a folder/file path and press Enter", "Seçilenleri kaldır": "Remove selected",
  "Listeyi temizle": "Clear list", "Tür": "Type", "Boyut": "Size", "Henüz dosya yok": "No files yet",
  "Yukarıdaki düğmelerle klasör, dosya, açık belgeler ya da etkin montajı ekleyin. Aynı dosya iki kez eklenmez.": "Add a folder, files, open documents or the active assembly with the buttons above. The same file is not added twice.",
  "Hazır": "Ready", "Yalnız atlanan ve hatalı olanlar": "Only skipped and failed", "Hatalıları tekrar dene": "Retry failed",
  "Çıktı klasörünü aç": "Open output folder", "Biçim": "Format", "Sonuç": "Result", "Geri": "Back", "İleri": "Next",
  "atlandı": "skipped", "Gözat": "Browse", "+ özel özellik": "+ custom property",
  "Dosyadaki özel özelliğin adını yazın (ör. ParcaNo). Değeri dosya adına girer.": "Type the name of a custom property in the file (e.g. PartNo). Its value goes into the file name.",
  "Dosyadaki özel özelliğin adını yazın (ör. ParcaNo, Malzeme). Değeri dosya adına girer.": "Type the name of a custom property in the file (e.g. PartNo, Material). Its value goes into the file name.",
  "Önce dosya ekleyin": "Add files first", "Başlat": "Start", "Yeni iş": "New job", "Ayarlara dön": "Back to settings",
  "SolidWorks dosyası bulunamadı": "No SolidWorks files found", "Liste alınamadı": "Could not get the list", "Tümü": "All",
  "Başlatılamadı": "Could not start", "Başarısız": "Failed", "Bitti, bazı dosyalarda hata var": "Done, some files have errors",
  "NadiroForge çıktı klasörü": "SolidNadiro output folder", "Özel özellik ekle": "Add custom property", "Özellik adı": "Property name",
  "Örnek:": "Example:", "Dosyaları seçin": "Choose the files", "Listeden çıkar": "Remove from list",
  "Hangi biçimlere dönüştürülsün?": "Which formats to convert to?",
  "Birden fazla seçebilirsiniz. Her dosya seçtiğiniz her biçimde ayrı kaydedilir.": "You can choose more than one. Each file is saved separately in every format you choose.",
  "Her biçim ayrı alt klasöre (STEP, PDF…)": "Each format in its own subfolder (STEP, PDF…)", "Dosya adları": "File names",
  "Yapılandırmalar": "Configurations", "Yalnız etkin olan": "Only the active one", "Hepsi, ayrı ayrı": "All, separately",
  "Aynı adlı dosya varsa üzerine yaz": "Overwrite files with the same name", "Sac parçalarda DXF'i açınım olarak al": "Export DXF of sheet metal parts as flat pattern",
  "Başka CAD programları için": "For other CAD programs", "en yaygın, her programda açılır": "most common, opens everywhere",
  "eski sistemler için": "for older systems", "3B baskı ve görüntüleme": "3D printing and viewing", "3B yazıcı": "3D printer",
  "renkli 3B baskı": "color 3D printing", "ücretsiz görüntüleyici": "free viewer", "ekran görüntüsü": "screenshot",
  "yazdırma ve paylaşım": "printing and sharing", "lazer ve CNC; sacta açınım": "laser and CNC; flat pattern for sheet metal",
  "dosya adı": "file name", "yapılandırma": "configuration", "tarih": "date",
  "Boş bırakırsanız: NadiroForge çıktı klasörü\\export\\tarih": "If empty: SolidNadiro output folder\\export\\date",
  "Her yapılandırma ayrı dosya olur; adda {config} yoksa sona eklenir.": "Each configuration becomes its own file; if the name has no {config} it is added at the end.",
  "Dosya kaydedildiği yapılandırmayla dönüştürülür.": "The file is converted in the configuration it was saved in.", "Varsayılan": "Default",
  "; sac parçalarda DXF açınım olarak alınır.": "; DXF of sheet metal parts is exported as flat pattern.",
  "Teknik resim dosyalarından yalnız PDF, DWG ve DXF alınır; diğer biçimlerde atlanırlar.": "Drawings are exported only as PDF, DWG and DXF; they are skipped for other formats.",
  "Parça, montaj ve teknik resimleri STEP, IGES, STL, PDF, DWG, DXF ve diğer biçimlere toplu kaydeder.": "Saves parts, assemblies and drawings in bulk as STEP, IGES, STL, PDF, DWG, DXF and other formats.",
  "Biçim ve ayarlar": "Format and settings", "Dönüştür": "Convert", "Dönüştürülüyor…": "Converting…", "En az bir biçim seçin": "Choose at least one format",
  "Listede yalnız teknik resim var; PDF, DWG ya da DXF seçin": "The list has only drawings; choose PDF, DWG or DXF", "(yapılandırma başına)": "(per configuration)",
  "Hücreleri düzenleyin, gerekirse yeni sütun (yeni özel özellik) ekleyin. \"Parçalara yaz\" yalnız değişen değerleri ilgili dosyalara yazar ve kaydeder. Boş bırakılan değer özelliği siler.": "Edit the cells and add a new column (a new custom property) if needed. \"Write to parts\" writes only the changed values to their files and saves them. An empty value deletes the property.",
  "+ Sütun": "+ Column", "Yapılandırma": "Configuration", "Tüm sayfalar": "All sheets", "Yalnız ilk sayfa": "First sheet only",
  "Birleştirme": "Merging", "Hepsini tek PDF'te birleştir (her resim için yer imi)": "Merge everything into one PDF (a bookmark for each drawing)",
  "Listedeki sırayla": "In list order", "Ada göre": "By name", "Ayrı PDF'ler de klasörde kalır.": "The separate PDFs stay in the folder too.",
  "Aynı adlı PDF varsa üzerine yaz": "Overwrite PDFs with the same name", "boşsa": "if empty",
  "İşlemler (sırayla uygulanır)": "Actions (applied in order)", "+ İşlem ekle": "+ Add action", "Dosyaya özel": "File specific",
  "Her yapılandırmaya": "To every configuration", "İkisine de": "Both", "Çalıştırma": "Running", "Önizleme (değiştirme)": "Preview (no changes)",
  "Liste türü": "List type", "Tüm parçalar (düz liste)": "All parts (flat list)", "Yalnız üst seviye": "Top level only",
  "Düz listede alt montajların içindeki parçalar toplanır; üst seviyede alt montajlar tek satırdır.": "The flat list totals the parts inside subassemblies; at top level each subassembly is one row.",
  "Sütunlar": "Columns", "Parça resimleri": "Part images", "Birden çok montajda toplam sayfası da olsun": "Add a totals sheet for several assemblies",
  "Resimler dosyaya kaydedilmiş önizlemelerden alınır; montaj açılmadan parçalar tek tek açılmaz.": "Images come from previews saved in the files; parts are not opened one by one.",
  "Listeyi düzenle, parçalara yaz": "Edit the list, write to parts", "Ham malzeme biçimi": "Raw stock shape",
  "Otomatik: dönel parçalar (mil, burç, flanş) silindir, diğerleri kutu olarak ölçülür.": "Automatic: turned parts (shafts, bushings, flanges) are measured as cylinders, others as boxes.",
  "Her yöne pay (mm)": "Allowance on every side (mm)", "Yukarı yuvarla (mm)": "Round up to (mm)", "X payı": "X allowance", "Y payı": "Y allowance", "Z payı": "Z allowance",
  "Büyükten küçüğe sırala (Boy ≥ En ≥ Yükseklik)": "Sort largest first (Length ≥ Width ≥ Height)", "Özel özelliğe yaz": "Write to custom property",
  "Ölçüleri dosyaya yaz ve kaydet": "Write sizes into the file and save", "Yapılandırmaya": "To configuration",
  "SolidWorks sınırlayıcı kutu unsurunu da ekle": "Also add the SolidWorks bounding box feature", "Ölçüleri Excel'e de dök": "Also export sizes to Excel",
  "İçerik": "Content", "Kaydedilecek biçimler": "Formats to save", "PDF ve resim, şema tek sayfaya sığacak boyutta alınır.": "PDF and image are sized so the diagram fits on one page.",
  "Aynı parça aynı seviyede birden çok kez geçiyorsa tek kutuda ×adet olarak gösterilir.": "A part used several times at the same level is shown once as ×qty.",
  "Başlık": "Title", "Malzeme listesini düzenle": "Edit the BOM", "Parçalara yaz": "Write to parts",
  "Yeni sütun (özel özellik adı):": "New column (custom property name):", "Malzeme listesi Excel'i seç": "Choose the BOM Excel",
  "Teknik resimleri tüm sayfalarıyla PDF yapar; isterseniz hepsini yer imli tek PDF'te birleştirir. Parça ya da montaj eklerseniz yanındaki aynı adlı resim kullanılır.": "Turns drawings into PDF with all sheets; optionally merges them into one bookmarked PDF. If you add a part or assembly, the drawing with the same name next to it is used.",
  "PDF'leri oluştur": "Create PDFs", "Birleşik dosya adı (boşsa: Teknik_resimler_tarih)": "Merged file name (if empty: Drawings_date)",
  "çıktı klasörü\\pdf\\tarih": "output folder\\pdf\\date", "resim adı": "drawing name", "Adını değiştir": "Rename",
  "Değer ({name}, {config}, {date})": "Value ({name}, {config}, {date})", "Yalnız boşsa yaz": "Write only if empty",
  "Seçilen dosyalarda özel özellik yazar, siler ya da adını değiştirir. Önce önizleme ile ne değişeceğini görebilirsiniz.": "Writes, deletes or renames custom properties in the selected files. Use preview first to see what will change.",
  "Önizle": "Preview",
  "Montajların malzeme listesini parça resimleri, adetler, özel özellikler, malzeme ve kütleyle Excel'e döker.": "Exports assembly BOMs to Excel with part images, quantities, custom properties, materials and mass.",
  "Listeyi oluştur": "Create the list", "Özel özellikler: ParcaNo, Tanim": "Custom properties: PartNo, Description",
  "çıktı klasörü\\malzeme_listesi\\tarih": "output folder\\bom\\date", "üst seviye": "top level", "düz parça listesi": "flat parts list",
  "Parçaların boy, en ve yüksekliğini ölçer; işleme payı ve yuvarlama ekleyip özel özelliğe yazar, Excel'e döker. Hammadde ve kesim için.": "Measures part length, width and height; adds machining allowance and rounding, writes them to custom properties and Excel. For raw stock and cutting.",
  "Ölç": "Measure", "Yükseklik": "Height", "Çap": "Diameter", "Çap (silindir)": "Diameter (cylinder)",
  "Ham ölçü metni (ör. HamOlcu)": "Raw size text (e.g. RawSize)", "çıktı klasörü\\dis_olcu\\tarih": "output folder\\bounding_box\\date",
  "· dosyalara yazılır ve kaydedilir": "· written to the files and saved", "· dosyalar değişmez": "· files are not changed",
  "Montajın alt montaj ve parça yapısını resimli, adetli bir ağaç olarak çıkarır. Sonuç yazdırılabilir bir sayfadır.": "Exports the subassembly and part structure as an illustrated tree with quantities. The result is a printable page.",
  "Şemayı çıkar": "Create the diagram", "Montaj ağacı": "Assembly tree", "çıktı klasörü\\montaj_agaci\\tarih": "output folder\\assembly_tree\\date",
  "tüm seviyeler": "all levels", "Yeni ad": "New name", "Kaldır": "Remove", "Malzeme_listesi_tarih": "BOM_date", "Boy": "Length", "En": "Width",
  "lazer, plazma, abkant yazılımları": "laser, plasma, press brake software", "Açınımda neler olsun?": "What goes into the flat pattern?",
  "Büküm çizgileri": "Bend lines", "Şekillendirme araçları (gömme, kabartma)": "Forming tools (louvers, embosses)", "Kütüphane unsurları": "Library features",
  "Eskizler (yazı, işaret)": "Sketches (text, marks)", "Kalınlığa göre klasörle (2 mm, 3 mm…)": "Folders by thickness (2 mm, 3 mm…)",
  "Sac olmayan parçalar atlanır. Adet, montajdan gelir; listede elle değiştirebilirsiniz.": "Non-sheet-metal parts are skipped. Quantities come from the assembly; you can change them in the list.",
  "Her sac parça için: adet, kalınlık, malzeme, açınım boyu ve eni, açınım alanı (m²), büküm sayısı ve yarıçapı, kesme boyu (lazer süresi için), delik sayısı, kütle. İkinci sayfada kalınlık ve malzemeye göre toplam alan ve kütle (sac siparişi için).": "For every sheet metal part: quantity, thickness, material, flat length and width, flat area (m²), number and radius of bends, cut length (for laser time), hole count, mass. The second sheet totals area and mass by thickness and material (for ordering sheet).",
  "Ek sütunlar (özel özellikler)": "Extra columns (custom properties)", "Hepsi, ayrı satır": "All, one row each", "Bitince Excel kendiliğinden açılır.": "Excel opens by itself when done.",
  "kalınlık": "thickness", "Sac açınımı al": "Export flat patterns",
  "Sac parçaların açınımını lazer ve CNC için DXF ya da DWG olarak kaydeder. Montaj eklerseniz içindeki sac parçalar adetleriyle gelir.": "Saves flat patterns of sheet metal parts as DXF or DWG for laser and CNC. If you add an assembly, its sheet metal parts come with their quantities.",
  "Açınımları al": "Export flat patterns", "çıktı klasörü\\sac_acinim\\tarih": "output folder\\flat_patterns\\date",
  "Sac parçaların kalınlık, malzeme, açınım ölçüsü ve alanı, büküm sayısı, kesme boyu ve kütlesini Excel'e döker; kalınlığa göre sipariş özeti çıkarır.": "Exports thickness, material, flat size and area, bend count, cut length and mass of sheet metal parts to Excel, with an order summary by thickness.",
  "Raporu oluştur": "Create the report", "ör. ParcaNo, Tanim": "e.g. PartNo, Description", "çıktı klasörü\\sac_rapor\\tarih": "output folder\\sheet_report\\date",
  "Sac_raporu_tarih": "Sheet_report_date", "Testere payı (mm)": "Saw kerf (mm)", "Uç kesimi (mm)": "End trim (mm)", "Planda parça adlarını da yaz": "Show part names in the plan",
  "Aynı profil ve malzemedeki tüm parçalar birlikte yerleştirilir. Montaj eklerseniz içindeki kaynaklı parçalar adetleriyle gelir.": "All parts of the same profile and material are nested together. If you add an assembly, its weldments come with their quantities.",
  "Kâğıt ve görünüş": "Sheet and views", "1. açı (ISO/Avrupa)": "First angle (ISO/Europe)", "3. açı (ANSI)": "Third angle (ANSI)",
  "İzometrik görünüş ekle": "Add an isometric view", "Model ölçülerini getir": "Insert model dimensions", "Kendi formatım": "My own format",
  "Ölçek, görünüşler kâğıda sığacak en büyük standart ölçek (1:1, 1:2, 1:5…) seçilir.": "The scale is the largest standard scale (1:1, 1:2, 1:5…) that fits the views on the sheet.",
  "Modelin yanına": "Next to the model", "Seçilen klasöre": "To the chosen folder", "Resmi zaten olanları atla": "Skip ones that already have a drawing",
  "Resimler ilk taslaktır; görünüş yerleşimini ve ölçüleri gözden geçirmeniz önerilir.": "The drawings are a first draft; please review the view layout and dimensions.",
  "Yeni sayfa formatı (antet)": "New sheet format (title block)", "Kâğıt boyutu aynı kalır; formatın kâğıt boyutuyla uyumlu olması iyi olur.": "The sheet size stays the same; the format should match the sheet size.",
  "Kaydetmeden önce": "Before saving", "Yeniden oluştur (Ctrl+Q)": "Rebuild (Ctrl+Q)", "Revizyonu bir artır": "Bump the revision by one", "Sonra çıktılar": "Then the outputs",
  "Teknik resimlerden PDF, DXF, DWG; modellerden STEP, Parasolid, IGES, STL, PNG alınır.": "PDF, DXF, DWG from drawings; STEP, Parasolid, IGES, STL, PNG from models.",
  "Çıktılar nereye?": "Where do the outputs go?", "Dosyanın yanına": "Next to the file", "Yanında biçim klasörüne": "Into a format folder next to it", "Çıktı adları": "Output names",
  "Tüm gruplar": "All groups", "Katalog yükleniyor…": "Loading catalogue…", "Seçilen renk": "Chosen color", "Henüz seçilmedi": "Not chosen yet",
  "Yüzey": "Finish", "İpek mat": "Silk matte", "Tekstür": "Texture", "Renk ve yüzeyi özel özellik olarak yaz": "Write color and finish as custom properties",
  "Dosyaları kaydet": "Save the files", "Ekrandaki renkler yaklaşıktır; üretimde RAL kartelası esas alınmalı.": "On-screen colors are approximate; use a physical RAL chart for production.",
  "Eşleşen renk yok": "No matching color", "Pantone ya da firma renklerinizi kod ve renk seçerek ekleyebilirsiniz.": "You can add Pantone or company colors by entering a code and picking a color.",
  "Seç": "Choose", "Görevler": "Tasks", "Yükleniyor…": "Loading…", "Çalışma sırası": "Run order", "Kayıtlı görev listeleri": "Saved task lists",
  "Soldan görev ekleyin.": "Add tasks from the left.", "(kayıtlı liste yok)": "(no saved lists)", "Ağırlık": "Weight", "Özellik": "Property", "Ondalık": "Decimals",
  "Nereye yazılsın?": "Where to write?", "Etkin yapılandırmaya": "To the active configuration", "Ayrıca": "Also",
  "Kaydetmeden önce yeniden oluştur": "Rebuild before saving", "Aynı adlı teknik resmi de güncelle ve kaydet": "Also update and save the drawing with the same name",
  "Her kayıttan sonra kendiliğinden uygula": "Apply automatically after every save",
  "SolidWorks'te Ctrl+S ile kaydettiğiniz parça ve montajlara bu ayarlar uygulanır. SolidNadiro eklentisinin güncel sürümü gerekir.": "These settings are applied to parts and assemblies you save with Ctrl+S in SolidWorks. Needs the latest SolidNadiro add-in.",
  "Şimdi etkin belgeye uygula": "Apply to the active document now",
  "Kaynaklı parçaların kesim listesinden profilleri toplar, stok boylara en az fireyle yerleştirir ve kesim planını Excel'e döker.": "Collects profiles from weldment cut lists, nests them into stock lengths with minimum waste and exports the cutting plan to Excel.",
  "Planı çıkar": "Create the plan", "çıktı klasörü\\profil_kesim\\tarih": "output folder\\profile_cutting\\date",
  "Parça ve montajlara ön, üst, yan ve izometrik görünüşlü teknik resim açar, model ölçülerini ekler; resim modelin yanına kaydedilir.": "Creates drawings with front, top, side and isometric views for parts and assemblies and inserts model dimensions; the drawing is saved next to the model.",
  "Resimleri oluştur": "Create the drawings", "çıktı klasörü\\teknik_resim\\tarih": "output folder\\drawings\\date", "Sayfa formatı seç": "Choose a sheet format",
  "Teknik resimlerin sayfa formatını (anteti) toplu değiştirir ve antetteki bilgileri (çizen, tarih, proje...) yazar.": "Changes the sheet format (title block) of drawings in bulk and fills in the title block (drawn by, date, project...).",
  "…\\antet_A3.slddrt (boşsa antet değişmez)": "…\\titleblock_A3.slddrt (if empty the title block is kept)", "Sayfa formatı .slddrt dosyası olmalı": "The sheet format must be an .slddrt file",
  "· antet değişir": "· title block changes",
  "Dosyaları yeniden oluşturup kaydeder, istenirse revizyonu bir artırır ve ardından seçtiğiniz çıktıları tek seferde üretir.": "Rebuilds and saves the files, optionally bumps the revision, then produces the outputs you choose in one go.",
  "Revizyon özelliği": "Revision property", "çıktı klasörü\\kayit_zinciri\\tarih": "output folder\\save_chain\\date",
  "RAL Classic renklerinden birini seçip parçaları boyar; istenirse 'Renk' ve 'Yüzey' bilgisini dosyaya yazar.": "Paints parts with a RAL Classic color; optionally writes 'Color' and 'Finish' into the file.",
  "Ara: 7035, antrasit, kırmızı…": "Search: 7035, anthracite, red…", "Kod (ör. Pantone 186 C, firma rengi)": "Code (e.g. Pantone 186 C, company color)",
  "Özellik adı (Renk)": "Property name (Color)", "Önce bir kod yazın": "Type a code first", "IPS (inç)": "IPS (inch)", "Düşük": "Low",
  "Toolbox değil": "Not Toolbox", "parça": "part", "modül (boşsa dosya adı)": "module (if empty, file name)",
  "Seçtiğiniz görevleri listedeki sırayla her dosyada uygular. Sonuç dosya başına tabloda ve Excel raporunda görünür.": "Applies the tasks you choose to every file in list order. Results appear per file in a table and an Excel report.",
  "Görevleri çalıştır": "Run tasks", "Makro seç": "Choose macro", "Görev listesini kaydet": "Save task list", "Liste adı (ör. Arşiv temizliği)": "List name (e.g. Archive cleanup)",
  "Yukarı": "Up", "Aşağı": "Down", "Çıkar": "Remove", "Kaydet her zaman en son çalışır.": "Save always runs last.",
  "Listede Kaydet yok: değişiklikler dosyalara kaydedilmez (deneme).": "No Save in the list: changes are not saved to the files (trial run).",
  "Sac parçalar": "Sheet metal parts", "Kalınlık": "Thickness", "Açınım boyu": "Flat length", "Açınım eni": "Flat width", "Açınım ölçüsü (B x E)": "Flat size (L x W)",
  "Büküm sayısı": "Bend count", "Kaynaklı profiller": "Weldment profiles", "Profil adı": "Profile name",
  "Kaydederken sac ve profil bilgisini, ağırlığı özel özelliklere yazar; aynı adlı teknik resmi de günceller. Seçilen dosyalara ya da tek tıkla etkin belgeye uygulanır.": "On save, writes sheet metal and profile info and weight to custom properties and updates the drawing with the same name. Applies to the chosen files or, with one click, to the active document.",
  "Adım": "Step", "yazılmasın": "don't write", "Kayıttan sonra makro (.swp, isteğe bağlı)": "Macro after saving (.swp, optional)", "Uygulanamadı": "Could not apply",
  "Ağacı çıkar ve başla": "Build the tree and start", "Bir proje seçin ya da yeni bir tane başlatın.": "Choose a project or start a new one.",
  "Büyük montaj modu parçaları önce CadQuery ile çizer. Bu ortam kuruluma eklenmedi; bir kez indirilir, bilgisayarda Python kurulu olması gerekmez.": "Large assembly mode draws the parts with CadQuery first. This environment is not in the installer; it is downloaded once, no Python install is needed.",
  "Modelleme ortamı gerekli": "Modelling environment required", "Örnek proje": "Sample project", "İndir ve kur": "Download and install",
  "Ürünü tarif edin: ör. 3 m konveyör bant sistemi, 400 mm bant, tamburlar, rulmanlı yataklar, şase": "Describe the product: e.g. 3 m belt conveyor, 400 mm belt, drums, bearings, frame",
  "Önce ürün ağacı ve ortak iskelet çıkarılır. Sonra parçalar adım adım yerleştirilir: her parça yalnız bağlandığı komşularını görür, program delik hizasını ve çakışmayı denetler, sorun varsa o parça düzeltilir. Masa, tezgâh, platform gibi çerçeveler mühendislik kurallarıyla kurulur. Standart parçalar (cıvata, pul, rulman, mil) şablondan çizilir. Yarıda kalırsa kaldığı yerden devam eder.": "First the product tree and a shared skeleton are made. Then parts are placed step by step: each part sees only the neighbours it connects to, the program checks hole alignment and clashes, and a part with a problem is fixed. Frames such as tables, benches and platforms are built with engineering rules. Standard parts (bolts, washers, bearings, shafts) are drawn from templates. If it stops halfway, it continues where it left off.",
  "▶ Devam et": "▶ Continue",
  // toplu görevler
  "Birim sistemini değiştir": "Change unit system", "Belgenin birim sistemini MMGS, MKS, CGS ya da IPS yapar.": "Sets the document unit system to MMGS, MKS, CGS or IPS.",
  "Görüntü kalitesini değiştir": "Change image quality", "Gölgeli görüntü kalitesi: düşük (dosya küçülür, hızlı açılır), normal ya da yüksek.": "Shaded image quality: low (smaller file, opens faster), normal or high.",
  "Özel özellik yapısını güncelle": "Upgrade custom property structure", "Eski sürümlerden kalan özel özellikleri güncel yapıya çevirir.": "Converts custom properties from older versions to the current structure.",
  "Kesim listesini oluştur ve güncelle": "Create and update cut list", "Kaynaklı ve sac parçalarda otomatik kesim listesini açar ve günceller.": "Turns on and updates the automatic cut list in weldment and sheet metal parts.",
  "Görünüm yönünü ayarla": "Set view orientation", "Kaydedilen görünümü (dosya önizlemesi) izometrik, ön, üst... yapar ve ekrana sığdırır.": "Sets the saved view (file preview) to isometric, front, top... and zooms to fit.",
  "Toolbox bayrağını değiştir": "Change Toolbox flag", "Parçayı Toolbox parçası olarak işaretler ya da işareti kaldırır.": "Marks or unmarks the part as a Toolbox part.",
  "Tüm konfigürasyonları yeniden oluştur": "Rebuild all configurations", "Bütün konfigürasyonları zorla yeniden oluşturur (Ctrl+Q) ve hata sayar.": "Force-rebuilds all configurations (Ctrl+Q) and counts errors.",
  "Sınırlayıcı kutu unsuru ekle": "Add bounding box feature", "SolidWorks sınırlayıcı kutu unsurunu ekler (yoksa).": "Adds the SolidWorks bounding box feature (if missing).",
  "Sınırlayıcı kutu unsurlarını sil": "Delete bounding box features", "Parçadaki sınırlayıcı kutu unsurlarını siler.": "Deletes bounding box features in the part.",
  "Kozmetik dişleri güncelle": "Upgrade cosmetic threads", "Eski tip kozmetik diş unsurlarını yeni yapıya yükseltir.": "Upgrades old cosmetic thread features to the new structure.",
  "Unsur adlarında bul ve değiştir": "Find and replace in feature names", "Unsur ağacındaki adlarda metni değiştirir (ör. 'Ekstrüzyon' → 'Boss').": "Replaces text in feature tree names (e.g. 'Extrude' → 'Boss').",
  "Makro çalıştır": "Run macro", "Seçtiğiniz .swp makrosunu her dosyada çalıştırır.": "Runs the .swp macro you choose on every file.",
  "Dosyayı kaydeder. Listede yoksa değişiklikler kaydedilmez.": "Saves the file. Without it in the list, changes are not saved.",
  "(parça)": "(part)", "(parça, montaj)": "(part, assembly)", "(parça, montaj, resim)": "(part, assembly, drawing)",
  "Değerde {name} dosya adı, {config} yapılandırma adı, {date} bugünün tarihi olur. \"boşsa\" seçili satır, özellik doluysa dokunmaz.": "In the value, {name} is the file name, {config} the configuration name, {date} today's date. A row marked \"if empty\" leaves a filled property alone.",
  "{name} resim adı, {date} bugünün tarihi olur. Antette bu adlarla bağlı alanlar güncellenir.": "{name} is the drawing name, {date} today's date. Title block fields linked to these names are updated.", "(eksik parçalar atlanır)": "(missing parts are skipped)",
  "Profil_kesim_tarih": "Profile_cutting_date", "…\\antet.slddrt": "…\\titleblock.slddrt", "Değer": "Value", "makro .swp": "macro .swp",
});

// Değişken içeren metinler: [desen, çeviri]
const EN_RX = [
  [/^(\d+) açı$/, "$1 angles"], [/^\+ (.+)$/, (m, x) => (EN[x] ? "+ " + EN[x] : m)], [/^Boş bırakırsanız: (.+)$/, (m, x) => "If empty: " + x], [/^İndir ve kur \(yaklaşık (\d+) MB\)$/, "Download and install (about $1 MB)"], [/^(\d+) açıyı render al$/, "Render $1 angles"], [/^(\d+) hücre$/, "$1 cells"],
  [/^(\d+) yeni konfigürasyon$/, "$1 new configurations"], [/^Tüm ölçüler \(\+(\d+)\)$/, "All dimensions (+$1)"],
  [/^\+(\d+) dosya daha, aynı yerde$/, "+$1 more files in the same place"], [/^İndir \(([\d.,]+) MB\)$/, "Download ($1 MB)"],
  [/^(.*) · LM Studio'da yok$/, "$1 · not in LM Studio"], [/^(\d+) ölçüye ad önerildi\. Kontrol edip "Uygula ve yeniden oluştur"a basın\.$/, "Names suggested for $1 dimensions. Check them and press \"Apply and rebuild\"."],
  [/^"(.*)" klasöründeki dosyalarda bu beceri çalıştırılsın mı\?$/, "Run this skill on the files in \"$1\"?"],
  [/^(\d+) klasör kaydedildi, dizin güncelleniyor…$/, "$1 folders saved, updating the index…"],
  [/^Dosya dizini hazır: (\d+) dosya$/, "File index ready: $1 files"],
  [/^Bitti: (\d+) başarılı, (\d+) hatalı · ?(.*)$/, "Done: $1 succeeded, $2 failed · $3"],
  [/^Bulut ayarı kaydedildi \((.*)\)$/, "Cloud settings saved ($1)"],
  [/^Bulut kullanımı: (\d+) çağrı, (\d+) giriş \+ (\d+) çıkış token$/, "Cloud usage: $1 calls, $2 input + $3 output tokens"],
  [/^Bulut çalışıyor: (.*), ([\d.]+) sn$/, "Cloud working: $1, $2 s"], [/^Kullanılabilen: (\d+) model\. ?(.*)$/, "Usable: $1 models. $2"],
  [/^· Kotası dolu: (.*)$/, "· Quota used up: $1"], [/^Değişkene bağlı \(= (.*)\): Global değişkenlerden değiştirin$/, "Linked to a variable (= $1): change it in Global Variables"],
  [/^Excel'den (\d+) satır okundu(.*)$/, "Read $1 rows from Excel$2"], [/^"(.*)" için araç yok\.$/, "No tools for \"$1\"."],
  [/^Araçlar yüklenemedi: (.*)$/, "Tools could not be loaded: $1"], [/^Montaj STEP'inde olmayan parçalar: (.*)$/, "Parts missing from the assembly STEP: $1"],
  [/^(.*)\. Bir parça ya da montaj açıp Yenile'ye basın\.$/, "$1. Open a part or assembly and press Refresh."],
  [/^SolidWorks'e ulaşılamadı$/, "SolidWorks could not be reached"], [/^(.*) bitti$/, "$1 finished"], [/^(.*) yeniden başladı$/, "$1 restarted"],
  [/^([\d.]+) sn$/, "$1 s"], [/^· (\d+)× kullanıldı$/, "· used $1×"], [/^(.*) ile aynı$/, "same as $1"],
  [/^(.*) konfigürasyonu silinsin mi\? \(Geri al ile geri alınabilir, belge kaydedilmeden kalıcı olmaz\)$/, "Delete configuration $1? (Undo can bring it back; nothing is permanent until the document is saved)"],
  [/^Ölçü: (.*)$/, "Dimension: $1"], [/^Klasör: (.*)$/, "Folder: $1"], [/^dizin (.*)$/, "index $1"], [/^(\d+) sonuç$/, "$1 results"],
];
// Önekler: "Bulut hatası: <hata>" gibi
const EN_PREFIX = ["Bulut hatası: ", "Tarama hatası: ", "Kurulum başarısız: ", "Konfigürasyon eklendi: ", "Konfigürasyon etkin: ",
  "Yapay zekâ kaynağı: ", "Kod çalıştı ", "SolidWorks: ", "LM Studio: ", "Klasör: ", "Ölçü: "];

function tr(s) {
  if (LANG !== "en" || s == null) return s;
  const str = String(s), m = str.match(/^(\s*)([\s\S]*?)(\s*)$/), t = m[2].replace(/\s+/g, " ");
  if (!t) return str;
  let out = EN[t];
  if (out == null) for (const [rx, rep] of EN_RX) if (rx.test(t)) { out = t.replace(rx, rep); break; }
  if (out == null && t.includes(" · ")) {  // "a · b · c" -> parça parça
    const parts = t.split(" · "), tp = parts.map((x) => tr(x));
    if (tp.some((x, i) => x !== parts[i])) out = tp.join(" · ");
  }
  if (out == null) {  // "Başlık: değer" -> iki parçayı ayrı çevir
    const k = t.match(/^([^:]{2,40}): (.+)$/);
    if (k) {
      const h = EN[k[1]] ?? EN[k[1] + ":"]?.slice(0, -1) ?? k[1], rest = tr(k[2]);
      if (h !== k[1] || rest !== k[2]) out = h + ": " + rest;
    }
  }
  return out == null ? str : m[1] + out + m[3];
}

const SKIP = "textarea, pre, code, [data-no-tr], .msg.user";
function trAttrs(el) {
  for (const a of ["placeholder", "title", "aria-label"]) {
    const v = el.getAttribute(a); if (v) { const t = tr(v); if (t !== v) el.setAttribute(a, t); }
  }
}
function trNode(root) {
  if (LANG !== "en") return;
  if (root.nodeType === 3) {
    if (root.parentElement?.closest(SKIP)) return;
    const v = tr(root.nodeValue); if (v !== root.nodeValue) root.nodeValue = v; return;
  }
  if (root.nodeType !== 1) return;
  trAttrs(root);  // textarea'nın placeholder'ı da çevrilir, içeriği değil
  if (root.closest(SKIP)) return;
  const w = document.createTreeWalker(root, NodeFilter.SHOW_TEXT | NodeFilter.SHOW_ELEMENT);
  let n;
  while ((n = w.nextNode())) {
    if (n.nodeType === 1) { if (!/^(SCRIPT|STYLE)$/.test(n.tagName)) trAttrs(n); }
    else if (!n.parentElement?.closest(SKIP + ", script, style")) {
      const v = tr(n.nodeValue); if (v !== n.nodeValue) n.nodeValue = v;
    }
  }
}

if (LANG === "en") {
  document.documentElement.lang = "en";
  const _confirm = window.confirm.bind(window), _alert = window.alert.bind(window), _prompt = window.prompt.bind(window);
  window.confirm = (m) => _confirm(tr(m)); window.alert = (m) => _alert(tr(m));
  window.prompt = (m, d) => _prompt(tr(m), d);
  const start = () => {
    trNode(document.body);
    new MutationObserver((muts) => {
      for (const mu of muts) {
        if (mu.type === "characterData") trNode(mu.target);
        else if (mu.type === "attributes") trNode(mu.target);
        else mu.addedNodes.forEach(trNode);
      }
    }).observe(document.body, { childList: true, subtree: true, characterData: true, attributes: true,
      attributeFilter: ["placeholder", "title", "aria-label"] });
  };
  if (document.body) start(); else document.addEventListener("DOMContentLoaded", start);
}
