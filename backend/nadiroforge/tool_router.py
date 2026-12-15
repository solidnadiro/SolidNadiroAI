"""İstekten ilgili araç gruplarını seçer.

Yerel küçük modeller 60+ araç şemasıyla hem yavaşlar hem yanlış araç seçer. Burada istek metni (Türkçe/İngilizce)
anahtar sözcüklerle gruplara eşlenir ve modele yalnızca o grupların araçları + çekirdek araçlar verilir.
"""
from __future__ import annotations

import re

CORE = ["get_model_state", "get_active_doc_info", "inspect_selection", "save_document", "open_document", "list_open_documents", "apply_table_row"]
EDIT = ["set_dimension", "list_dimensions", "list_features", "delete_feature", "rename_feature"]

# makro / API kodu yalnızca kullanıcı açıkça isterse (normal istekler doğrudan araçlarla modele uygulanır)
MACRO_RE = r"makro|macro|\bvba\b|\bswp\b|\bswb\b|api kod|kod yaz|kodla|script"

GROUPS: dict[str, tuple[str, list[str]]] = {
    "model": (r"blok|kutu|plaka|levha|silindir|mil\b|delik|fillet|pah|radyus|kenar|cizim|eskiz|sketch|ekstr|kes|"
              r"cep|kanal|boss|kademeli|torna|burc|kulak|catal|kama|flans|yuva|govde|kasnak|pim\b|makara|revolve|dondur|parca olustur|yeni parca|mm\b|\d+\s*x\s*\d+|cap\b|kalinlik",
              ["new_part", "build_blueprint", "create_box", "create_cylinder", "create_turned_part", "create_revolved_part", "build_part", "add_hole", "add_hole_pattern", "add_fillet",
               "add_chamfer", "create_sketch", "draw_rectangle", "draw_circle", "draw_line", "draw_polygon",
               "extrude_boss", "extrude_cut", "list_faces_and_edges", "draw_arc_3pt", "draw_tangent_arc",
               "draw_slot", "draw_center_rectangle", "select_face_by_normal", "select_edges_by_box", "select_edges_by_axis"]),
    "holes": (r"delik desen|desen|izgara|bolt circle|delik cember|pcd|dairesel dizi|\d+\s*(adet)?\s*delik",
              ["add_hole_pattern", "add_hole", "list_faces_and_edges"]),
    "param": (r"parametr|denklem|degisken|global|otonom|bagla|surulen|standart|civata|somun|\bpul\b|rulman|flans|\bm\d+|din\b|iso\b|"
              r"olcu tablo|tablo|model(i|ler)? degis|aile",
              ["create_standard_part", "set_global_variables", "link_dimension", "list_equations",
               "list_dimensions", "parametrize_dimensions", "export_table_family", "create_parametric_part"]),
    "assembly": (r"montaj|assembly|mate|iliski|bilesen|alt montaj|proje agac|cakisma|girisim|interference|yerlestir",
                 ["build_assembly_structure", "new_assembly", "insert_component", "list_components",
                  "list_component_faces", "add_mate", "check_interference"]),
    "export": (r"disa aktar|export|\bstep\b|\bstp\b|\bstl\b|iges|\bigs\b|parasolid|x_t|3mf|\bpdf\b|\bdxf\b|\bdwg\b|"
               r"toplu|tum parca|butun parca|hepsini|klasor",
               ["export_files", "list_files", "create_drawings"]),
    "drawing": (r"teknik resim|drawing|antet|gorunus|pafta|\bpdf\b",
                ["create_drawing", "create_drawings", "export_files"]),
    "props": (r"ozellik|property|properties|aciklama|parca ?no|revizyon|excel|bom|malzeme listesi|liste",
              ["set_custom_properties", "set_properties_bulk", "properties_table", "export_bom"]),
    "mass": (r"malzeme|celik|alumin|paslanmaz|aisi|kutle|agirlik|hacim|mass|agirlik merkezi",
             ["set_material", "get_mass_properties", "set_properties_bulk"]),
    "copy": (r"kopyala|kopya|pack|yeni adla|yeniden adlandir|on ?ek|son ?ek|prefix|suffix|versiyon|_v\d",
             ["copy_project"]),
    "sheet": (r"\bsac\b|sac levha|sheet ?metal|bukum|bukul|acinim|flat pattern|lazer kesim",
              ["create_sheet_metal_part", "add_edge_flange", "set_bend_state", "build_blueprint", "add_hole_pattern", "export_files", "save_document"]),
    "weld": (r"kaynak|weld|profil|cerceve|sase|kutu profil|boru|kesim listesi|cut ?list|konstruksiyon|iskelet",
             ["create_weldment_frame", "list_weldment_profiles", "export_cut_list", "export_cutlist_step", "create_metal_table"]),
    "table": (r"masa|tezgah|sehpa|calisma masasi|table|workbench", ["create_metal_table", "update_metal_table", "set_color"]),
    "config": (r"konfig|configuration|varyant|varyasyon|secenek|tasarim tablo|design table|tablo", [
        "list_configurations", "add_configuration", "activate_configuration", "list_dimensions",
        "config_table_read", "config_table_write", "config_table_export", "config_table_import"]),
    "import": (r"ice aktar|import|step|stp|iges|igs|x_t|parasolid|featureworks|tanima|parametrik model|parametrik yap|"
               r"parametrik hale|alinmis govde|alinan govde|ozniteliksiz|dumb|govdeleri", ["import_step"]),
    "edit": (r"degistir|degisti|buyut|kucult|uzat|kisalt|artir|azalt|guncelle|duzelt|olsun|\byap\b|sil|kaldir|"
             r"geri al|yeniden adlandir|adini|\bonu\b|\bbunu\b|\bsunu\b|mevcut|var olan",
             EDIT),
    "machine": (r"makine|makina|mekanizma|tasarla|konveyor|reduktor|disli kutu|pres\b|vinc|robot|aparat|fikstur|"
                r"urun agac|bom|malzeme listesi|internet|arastir|katalog",
                ["web_search", "read_web_page", "build_assembly_structure", "build_part", "create_standard_part",
                 "export_bom", "add_mate", "list_component_faces", "check_interference", "set_material"]),
    "cadquery": (r"cadquery|karmasik|egri|serbest form|fotograf|foto\b|resimdeki parca|render|text to cad|koddan",
                 ["text_to_cad", "photo_to_cad", "cadquery_build", "cadquery_set_params", "cadquery_revise"]),
    "verify": (r"dogrula|olc|tolerans|kontrol et|dogru mu|dfm|uretilebilir|imal edilebilir|kalip|enjeksiyon|"
               r"freze|torna|cnc|3[bd] bask|fdm|\bsla\b|\bsls\b|dokum|et kalinlig|cikma aci|gecme|bosluk",
               ["design_knowledge", "verify_part", "get_model_state", "get_mass_properties"]),
    "inspect": (r"incele|analiz|hata|uyari|tanimsiz|tam tanimli|eskiz durumu|agac|unsur|ozellik|property|kesim listesi|"
                r"cut ?list|govde|body|bilesen|montaj|mate|iliski|secili|sectigim|secim|birim|konfig|kaydedil",
                ["inspect_active_doc", "inspect_feature_tree", "inspect_cutlist_and_bodies", "inspect_assembly_tree",
                 "inspect_custom_properties", "inspect_selection", "model_health"]),
    "health": (r"saglik|denetle|kontrol et|sorun var mi|hata var mi|temiz mi", ["model_health"]),
    "skills": (r"kutuphane|beceri|skill|kayitli|kaydettigim|her zamanki|ayni isi|toplu|klasordeki|batch|kesim listesi step|"
               r"profilleri step|acinim dxf",
               ["list_skills", "run_skill", "run_batch", "export_cutlist_step"]),
    "color": (r"renk|boya|renklendir|color|colour|mavi|kirmizi|turuncu|yesil|sari", ["set_color"]),
    "view": (r"ekran goruntusu|screenshot|goster|gorsel", ["capture_viewport_screenshot"]),
    "macro": (MACRO_RE, ["save_macro", "run_macro_file", "execute_dynamic_api_code"]),
}

_TR = str.maketrans("çğıöşüâîûÇĞİÖŞÜ", "cgiosuaiuCGIOSU")


def normalize(text: str) -> str:
    return (text or "").translate(_TR).lower()


def select(request: str, all_specs: list[dict], extra_text: str = "") -> tuple[list[dict], list[str]]:
    """Dönüş: (seçilen araç şemaları, eşleşen grup adları)."""
    t = normalize(request + " " + extra_text)
    hit = [g for g, (pat, _) in GROUPS.items() if re.search(pat, t)]
    if not hit:
        hit = ["model"]
    names = list(CORE)
    for g in hit:
        names += [n for n in GROUPS[g][1] if n not in names]
    by_name = {s["name"]: s for s in all_specs}
    return [by_name[n] for n in names if n in by_name], hit


def intent(request: str) -> str:
    """Niyet sınıfı: CUSTOM_MACRO (makro/kod açıkça istendi) > ASSEMBLY > SHEET_METAL > CAD_MODELING."""
    t = normalize(request)
    if re.search(MACRO_RE, t):
        return "CUSTOM_MACRO"
    if re.search(GROUPS["assembly"][0], t) or re.search(GROUPS["machine"][0], t):
        return "ASSEMBLY"
    if re.search(GROUPS["sheet"][0], t):
        return "SHEET_METAL"
    return "CAD_MODELING"
