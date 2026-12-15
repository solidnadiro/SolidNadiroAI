"""Endüstriyel otomasyon araçları (arayüz kartları + ajan araçları, tek kayıt)."""
from .registry import CARDS, catalog, card, install, card_tool

__all__ = ["CARDS", "catalog", "card", "install", "card_tool"]

_S = "Kapsam: etkin belge, etkin montajın tüm parçaları ya da bir klasör."

# ---- var olan araçlar (Faz 3'te yeni modüller buraya eklenir)
card("sheet_dxf", tool="export_files", category="sheet", title="Sac açınımı al (DXF/DWG)",
     desc="Sac parçaların açınımını lazer ve CNC için DXF/DWG olarak kaydeder; montajdan adetleriyle, "
          "kalınlığa göre klasörlü. Adım adım pencerede açılır.",
     defaults={"formats": ["dxf"], "scope": "assembly", "name_pattern": "{name}"},
     fields=["scope", "folder", "recursive", "output_dir", "name_pattern"], long=True,
     keywords="sac açınım dxf dwg flat lazer", window="sheet_flat")
card("sheet_report", tool="sheet_report", category="sheet", title="Sac raporu (Excel)",
     desc="Kalınlık, malzeme, açınım ölçüsü ve alanı, büküm, kesme boyu, kütle ve adet; kalınlığa göre sipariş özeti.",
     keywords="sac rapor excel kalınlık alan büküm", window="sheet_report")
card("weld_cutlist", tool="export_cut_list", category="sheet", title="Kesim listesi (Excel)",
     desc="Kaynaklı parçanın kesim listesini (eleman, adet, boy, malzeme) Excel'e kaydeder.",
     keywords="kaynak profil kesim listesi")
card("profile_cuts", tool="profile_cuts", category="sheet", title="Profil kesim optimizasyonu",
     desc="Kaynaklı parçaların profillerini stok boylara en az fireyle yerleştirir, kesim planını Excel'e döker.",
     keywords="profil kesim optimizasyon fire stok boy testere", window="profile_cuts")
card("weld_step", tool="export_cutlist_step", category="sheet", title="Profilleri STEP olarak ayır",
     desc="Kesim listesindeki her benzersiz profili ayrı STEP dosyası yapar.", long=True,
     keywords="profil step kesim")
card("flat_toggle", tool="set_bend_state", category="sheet", title="Sacı düz aç / bük",
     desc="Etkin sac parçayı düz açar ya da tekrar büker.", defaults={"flat": True}, keywords="sac düz aç")

card("drawing_one", tool="create_drawing", category="drawing", title="Teknik resim oluştur",
     desc="Etkin parçadan 3 görünüş + izometrik, model ölçüleri ve PDF.", defaults={"export_pdf": True, "sheet": "A3"},
     long=True, keywords="teknik resim görünüş")
card("drawing_batch", tool="create_drawings", category="drawing", title="Otomatik teknik resim",
     desc="Seçilen parça ve montajlara görünüşlü, ölçülü teknik resim açar; istenirse PDF/DXF de alır.",
     defaults={"scope": "assembly", "export_pdf": True, "merge_pdf": True, "skip_existing": True, "sheet": "A3"},
     long=True, keywords="toplu otomatik teknik resim pdf", window="drawing")
card("titleblock", tool="titleblock", category="drawing", title="Antet değiştir",
     desc="Teknik resimlerin sayfa formatını toplu değiştirir, antetteki bilgileri yazar.",
     keywords="antet sayfa formatı slddrt çizen tarih", window="titleblock")
card("save_chain", tool="save_chain", category="data", title="Kaydet ve çıktı al",
     desc="Yeniden oluştur, revizyonu artır, kaydet ve PDF/STEP/DXF çıktılarını tek seferde al.",
     keywords="kaydet revizyon çıktı zincir pdf step", window="save_chain")
card("pdf", tool="pdf", category="drawing", title="PDF oluştur",
     desc="Teknik resimleri tüm sayfalarıyla PDF yapar, istenirse yer imli tek PDF'te birleştirir.",
     keywords="pdf birleştir teknik resim yazdır", window="pdf")

card("bom_excel", tool="export_bom", category="bom", title="Resimli malzeme listesi",
     desc="Montajların malzeme listesini parça resimleri, adet, özellik, malzeme ve kütleyle Excel'e döker.",
     keywords="bom malzeme listesi resim excel", window="bom")
card("asm_tree", tool="inspect_assembly_tree", category="bom", title="Montaj ağacı şeması",
     desc="Montajın hiyerarşisini resimli, adetli bir ağaç şeması olarak çıkarır (yazdırılabilir HTML).",
     keywords="montaj ağacı şema hiyerarşi yapı", window="asm_tree")
card("interference", tool="check_interference", category="bom", title="Çakışma kontrolü",
     desc="Etkin montajda girişim kontrolü.", keywords="çakışma girişim")
card("pack_go", tool="copy_project", category="bom", title="Proje kopyala (Pack and Go)",
     desc="Montajı parçaları ve teknik resimleriyle yeni klasöre kopyalar, adlara önek/sonek ekler.",
     defaults={"include_drawings": True}, long=True, keywords="pack and go kopyala")

card("convert", tool="export_files", category="data", title="Toplu format dönüştürücü",
     desc="Klasör, dosya, açık belgeler ya da montajdan seçilen dosyaları STEP, IGES, STL, PDF, DWG, DXF ve "
          "diğer biçimlere kaydeder. Adım adım pencerede açılır.",
     defaults={"formats": ["step"], "scope": "assembly", "name_pattern": "{name}"}, long=True,
     keywords="dönüştür step iges stl export pdf dwg dxf parasolid toplu", window="convert")
card("batch_tasks", tool="run_batch", category="data", title="Toplu görevler",
     desc="Seçtiğiniz görevleri (birim, görüntü kalitesi, konfigürasyonları güncelle, kesim listesi, Toolbox bayrağı, sınırlayıcı kutu, makro, unsur adları, kaydet) tüm dosyalarda sırayla uygular.",
     keywords="toplu işlem görev çalıştırıcı birim görüntü kalitesi makro yeniden oluştur toolbox kesim listesi", window="tasks")
card("smart_save", tool="run_batch", category="data", title="Gelişmiş kaydet",
     desc="Kaydederken sac kalınlığı, açınım ölçüsü, profil, boy ve ağırlığı özel özelliklere yazar; aynı adlı teknik resmi de günceller. İsterseniz her kayıtta kendiliğinden çalışır.",
     keywords="gelişmiş kaydet akıllı kayıt sac kalınlık açınım ağırlık profil boy özelliğe yaz otomatik", window="smart_save")
card("props_bulk", tool="set_properties_bulk", category="data", title="Toplu özel özellik",
     desc="Seçilen dosyalarda özellik yazar, siler ya da adını değiştirir; önce önizleme.",
     defaults={"scope": "assembly"}, long=True, keywords="özel özellik toplu yaz sil", window="props")
card("props_excel", tool="properties_table", category="data", title="Özellikleri Excel ile düzenle",
     desc="Özellikleri Excel'e aktar, düzenle, dosyalara geri yaz.", defaults={"action": "export", "scope": "assembly"},
     long=True, keywords="excel özellik tablo")

card("health", tool="model_health", category="model", title="Model sağlık raporu",
     desc="Hatalı unsur ve ilişkiler, tanımsız eskizler, eksik malzeme.", keywords="sağlık hata kontrol")
card("bbox", tool="bbox", category="model", title="Sınırlayıcı kutu (dış ölçüler)",
     desc="Parçaların boy, en, yüksekliğini pay ve yuvarlamayla özel özelliğe yazar, Excel'e döker.",
     keywords="sınırlayıcı kutu bounding box dış ölçü hammadde", window="bbox")
card("mass", tool="get_mass_properties", category="model", title="Kütle özellikleri",
     desc="Kütle, hacim, yüzey alanı ve ağırlık merkezi.", keywords="kütle ağırlık hacim")
card("ral_colors", tool="color", category="model", title="RAL renk kataloğu",
     desc="RAL Classic renklerinden seçip parçaları boyar, 'Renk' ve 'Yüzey' bilgisini dosyaya yazar.",
     keywords="ral renk boya katalog toz boya pantone", window="color")
card("material", tool="set_material", category="model", title="Malzeme ata",
     desc="Etkin parçaya SOLIDWORKS kütüphanesinden malzeme atar.", defaults={"material": "AISI 304"},
     fields=["material"], keywords="malzeme")
card("step_dxf", tool="export_bodies_step_dxf", category="model", title="STEP + DXF (tek parça)",
     desc="Etkin parçayı STEP, en büyük düz yüzünü DXF olarak kaydeder.", fields=["output_dir"], keywords="step dxf")

from . import shortcuts  # noqa: E402  (kısayollar: bileşen ekle, geçmiş, nerede kullanıldı, konum)

__all__ += ["shortcuts"]
