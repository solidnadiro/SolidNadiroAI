"""Blender içinde çalışır: blender -b --factory-startup -P scene_blender.py -- job.json

İş dosyası: obj, materials {mN: {preset, color}}, out, width, height, samples, env, transparent, floor,
camera {toward, up, lens_mm, ortho, dof}, hdri_dir, mesh (fine|coarse).
Sahne: model (kaynaklı ağ + açıya göre yumuşatma), gerçekçi malzemeler (prosedürel doku, kenar yuvarlatma),
ortam (kavisli stüdyo fonu + softbox ışıklar ya da HDRI), kadraja oturtulmuş kamera, Khronos PBR Neutral ton eşleme.
"""
import json
import math
import os
import sys

import bmesh
import bpy
from mathutils import Matrix, Vector

job = json.load(open(sys.argv[sys.argv.index("--") + 1], encoding="utf-8"))
scene = bpy.context.scene
env = job.get("env", "studio")

# ------------------------------------------------------------------ temiz sahne + model
for o in list(bpy.data.objects):
    bpy.data.objects.remove(o, do_unlink=True)
bpy.ops.wm.obj_import(filepath=job["obj"], forward_axis="Y", up_axis="Z")
model = [o for o in bpy.context.selected_objects if o.type == "MESH"]

pts = [o.matrix_world @ Vector(c) for o in model for c in o.bound_box]
lo = Vector((min(p.x for p in pts), min(p.y for p in pts), min(p.z for p in pts)))
hi = Vector((max(p.x for p in pts), max(p.y for p in pts), max(p.z for p in pts)))
center = (lo + hi) / 2
R = max((hi - lo).length / 2, 1e-4)

bpy.ops.object.select_all(action="DESELECT")
for o in model:
    me = o.data
    has_normals = me.has_custom_normals
    if not has_normals or job.get("mesh") == "fine":
        bm = bmesh.new()
        bm.from_mesh(me)
        bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=R * 2e-6)
        bmesh.ops.dissolve_degenerate(bm, edges=bm.edges, dist=R * 1e-6)  # ince şerit üçgenler gölge çizgisi yapmasın
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        bm.to_mesh(me)
        bm.free()
    for p in me.polygons:
        p.use_smooth = bool(job.get("smooth", True))
    if not has_normals or job.get("mesh") == "fine":
        # hassas STL ağında normal yok: 30 dereceden keskin kenarlar keskin, gerisi pürüzsüz
        o.select_set(True)
        bpy.context.view_layer.objects.active = o
if bpy.context.selected_objects and job.get("smooth", True):
    try:
        bpy.ops.object.shade_smooth_by_angle(angle=math.radians(30), keep_sharp_edges=True)
    except Exception:  # noqa: BLE001  eski sürüm
        bpy.ops.object.shade_auto_smooth(angle=math.radians(30))
    for o in bpy.context.selected_objects:
        # CAD ağında uzun ince üçgenler düz yüzeyde koyu çizgi yapar: normaller yüz alanına göre ağırlıklandırılır
        wn = o.modifiers.new("NF_WN", "WEIGHTED_NORMAL")
        wn.mode = "FACE_AREA"
        wn.keep_sharp = True
        wn.weight = 100


def lin(c):  # sRGB -> doğrusal
    return [x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4 for x in c]


def set_in(node, names, value):
    for n in names if isinstance(names, (list, tuple)) else [names]:
        if n in node.inputs:
            node.inputs[n].default_value = value
            return node.inputs[n]
    return None


# ------------------------------------------------------------------ malzemeler
BEVEL = float(job.get("bevel", min(0.0004, R * 0.004)))  # gerçek parçalarda kenar bıçak gibi keskin değildir


class MB:
    """Küçük düğüm yardımcısı."""

    def __init__(self, name, bevel=True):
        self.mat = bpy.data.materials.new(name)
        self.mat.use_nodes = True
        self.nt = self.mat.node_tree
        self.N, self.L = self.nt.nodes, self.nt.links
        self.b = next(n for n in self.N if n.type == "BSDF_PRINCIPLED")
        self.coord = self.N.new("ShaderNodeTexCoord").outputs["Object"]
        self.base_normal = None
        if bevel and BEVEL > 0:
            bev = self.N.new("ShaderNodeBevel")
            bev.samples = 8
            bev.inputs["Radius"].default_value = BEVEL
            if BEVEL <= 0:
                self.base_normal = None
            self.base_normal = bev.outputs["Normal"]
        self.normal = self.base_normal

    def v(self, name, value):
        return set_in(self.b, name, value)

    def link(self, out, name):
        sock = self.b.inputs.get(name) if isinstance(name, str) else name
        if sock is not None:
            self.L.new(out, sock)

    def vec(self, scale=(1, 1, 1)):
        if tuple(scale) == (1, 1, 1):
            return self.coord
        mp = self.N.new("ShaderNodeMapping")
        mp.inputs["Scale"].default_value = scale
        self.L.new(self.coord, mp.inputs["Vector"])
        return mp.outputs["Vector"]

    def noise(self, scale, detail=6.0, stretch=(1, 1, 1), rough=0.55):
        n = self.N.new("ShaderNodeTexNoise")
        n.inputs["Scale"].default_value = scale
        n.inputs["Detail"].default_value = detail
        set_in(n, "Roughness", rough)
        self.L.new(self.vec(stretch), n.inputs["Vector"])
        return n.outputs["Fac"]

    def voronoi(self, scale, out="Distance"):
        n = self.N.new("ShaderNodeTexVoronoi")
        n.inputs["Scale"].default_value = scale
        self.L.new(self.coord, n.inputs["Vector"])
        return n.outputs[out]

    def rng(self, sock, a, b, lo=0.0, hi=1.0):
        m = self.N.new("ShaderNodeMapRange")
        m.inputs["From Min"].default_value = lo
        m.inputs["From Max"].default_value = hi
        m.inputs["To Min"].default_value = a
        m.inputs["To Max"].default_value = b
        self.L.new(sock, m.inputs["Value"])
        return m.outputs["Result"]

    def color_mix(self, fac, c1, c2):
        m = self.N.new("ShaderNodeMix")
        m.data_type = "RGBA"
        self.L.new(fac, m.inputs["Factor"])
        m.inputs[6].default_value = (*c1, 1)
        m.inputs[7].default_value = (*c2, 1)
        return m.outputs[2]

    def bump(self, height, strength, distance=0.0002, target="Normal"):
        bp = self.N.new("ShaderNodeBump")
        bp.inputs["Strength"].default_value = strength
        bp.inputs["Distance"].default_value = distance
        self.L.new(height, bp.inputs["Height"])
        if self.base_normal is not None:
            self.L.new(self.base_normal, bp.inputs["Normal"])
        if target == "Normal":
            self.normal = bp.outputs["Normal"]
        return bp.outputs["Normal"]

    def done(self):
        if self.normal is not None:
            self.L.new(self.normal, self.b.inputs["Normal"])
        return self.mat


def metal(m, col, rough, var=0.04, aniso=0.0, brushed=False, grain=0.0):
    m.v("Base Color", (*lin(col), 1))
    m.v("Metallic", 1.0)
    if brushed:  # fırçalama izleri: tek yönde uzatılmış gürültü
        streak = m.noise(900, 12, stretch=(0.02, 1, 1), rough=0.7)
        m.link(m.rng(streak, rough - var, rough + var * 1.5), "Roughness")
        m.bump(streak, 0.06, 0.00005)
    else:
        n = m.noise(260, 5)
        m.link(m.rng(n, max(0.01, rough - var), rough + var), "Roughness")
        if grain:
            m.bump(m.noise(9000, 4), grain, 0.00008)
    if aniso:  # izler X boyunca: teğet Y ekseni etrafında dönerek üst yüzeylerde X yönünü verir
        m.v(["Anisotropic"], aniso)
        tg = m.N.new("ShaderNodeTangent")
        tg.direction_type = "RADIAL"
        tg.axis = "Y"
        m.link(tg.outputs["Tangent"], "Tangent")


def apply_texture(m, tex, scale, image=None):
    """Seçilen yüzey dokusu: hazır malzemenin üstüne kabartma/pürüz ya da resim. Ölçek 1 = gerçekçi boyut."""
    s = max(0.05, float(scale or 1.0))
    if tex == "brushed":
        streak = m.noise(900 / s, 12, stretch=(0.02, 1, 1), rough=0.7)
        m.bump(streak, 0.08, 0.00006)
        rs = m.b.inputs["Roughness"]
        if not rs.is_linked:
            m.link(m.rng(streak, max(0.05, rs.default_value - 0.05), rs.default_value + 0.08), "Roughness")
    elif tex == "blasted":
        m.bump(m.noise(6000 / s, 4), 0.25, 0.00005)
        rs = m.b.inputs["Roughness"]
        if not rs.is_linked:
            rs.default_value = max(rs.default_value, 0.45)
    elif tex in ("knurl", "diamond"):
        period = (0.0012 if tex == "knurl" else 0.012) * s
        waves = []
        for ang in (0.785398, -0.785398):
            mp = m.N.new("ShaderNodeMapping")
            mp.inputs["Rotation"].default_value = (0, 0, ang)
            mp.inputs["Scale"].default_value = (1 / period, 1 / period, 1 / period)
            m.L.new(m.coord, mp.inputs["Vector"])
            w = m.N.new("ShaderNodeTexWave")
            w.wave_profile = "TRI" if tex == "knurl" else "SIN"
            w.inputs["Scale"].default_value = 1.0
            w.inputs["Distortion"].default_value = 0
            m.L.new(mp.outputs["Vector"], w.inputs["Vector"])
            waves.append(w.outputs["Fac"])
        mx = m.N.new("ShaderNodeMath")
        mx.operation = "MINIMUM" if tex == "knurl" else "MULTIPLY"
        m.L.new(waves[0], mx.inputs[0])
        m.L.new(waves[1], mx.inputs[1])
        h = mx.outputs["Value"]
        if tex == "diamond":  # yalnız tepeler kabarık: baklava kabartmaları
            h = m.rng(h, 0.0, 1.0, 0.55, 0.75)
        m.bump(h, 0.6 if tex == "knurl" else 0.45, 0.0004 * s)
    elif tex == "leather":
        v = m.voronoi(3000 / s, "Distance")
        m.bump(m.rng(v, 0.0, 1.0, 0.0, 0.6), 0.35, 0.00004)
        rs = m.b.inputs["Roughness"]
        if not rs.is_linked:
            m.link(m.rng(v, rs.default_value + 0.05, rs.default_value - 0.05), "Roughness")
    elif tex == "hammer":
        v = m.voronoi(400 / s, "Distance")
        m.bump(m.rng(v, 1.0, 0.0), 0.5, 0.0003)
    elif tex == "carbon":
        ch = m.N.new("ShaderNodeTexChecker")
        ch.inputs["Scale"].default_value = 300 / s
        ch.inputs["Color1"].default_value = (0.012, 0.012, 0.014, 1)
        ch.inputs["Color2"].default_value = (0.04, 0.04, 0.045, 1)
        m.L.new(m.coord, ch.inputs["Vector"])
        m.link(ch.outputs["Color"], "Base Color")
        m.v("Metallic", 0.0)
        m.v("Roughness", 0.25)
        m.v(["Coat Weight", "Coat"], 1.0)
        m.bump(ch.outputs["Fac"], 0.1, 0.0001)
    elif tex == "wood_grain":
        w = m.N.new("ShaderNodeTexWave")
        w.wave_type = "BANDS"
        w.inputs["Scale"].default_value = 80 / s
        w.inputs["Distortion"].default_value = 8
        w.inputs["Detail"].default_value = 4
        m.L.new(m.vec((1, 0.05, 0.05)), w.inputs["Vector"])
        base = m.b.inputs["Base Color"]
        c = list(base.default_value)[:3] if not base.is_linked else [0.45, 0.28, 0.15]
        m.link(m.color_mix(w.outputs["Fac"], [x * 0.55 for x in c], c), "Base Color")
        m.bump(w.outputs["Fac"], 0.05, 0.0002)
    elif tex == "image" and image and os.path.isfile(image):
        im = m.N.new("ShaderNodeTexImage")
        im.image = bpy.data.images.load(image, check_existing=True)
        im.projection = "BOX"
        im.projection_blend = 0.25
        size = 0.1 * s  # resim 10 cm'lik kareye kaplanır (ölçekle değişir)
        m.L.new(m.vec((1 / size, 1 / size, 1 / size)), im.inputs["Vector"])
        m.link(im.outputs["Color"], "Base Color")


def build(name, preset, color, tex=None):
    m = MB(name)
    c = list(color or (0.7, 0.7, 0.7))
    if preset == "steel_machined":
        metal(m, c, 0.27, 0.05, aniso=0.25, grain=0.04)
    elif preset == "steel_brushed":
        metal(m, c, 0.22, 0.06, aniso=0.5, brushed=True)
    elif preset == "steel_polished":
        metal(m, c, 0.035, 0.01)
    elif preset == "aluminum_blasted":
        metal(m, c, 0.42, 0.04, grain=0.18)
    elif preset == "aluminum_brushed":
        metal(m, c, 0.2, 0.06, aniso=0.5, brushed=True)
    elif preset == "anodized":
        metal(m, c, 0.32, 0.04, grain=0.1)
    elif preset == "galvanized":
        spang = m.voronoi(70, "Distance")
        m.link(m.color_mix(spang, lin([x * 0.85 for x in c]), lin([min(1, x * 1.08) for x in c])), "Base Color")
        m.v("Metallic", 1.0)
        m.link(m.rng(spang, 0.28, 0.45), "Roughness")
    elif preset == "cast_iron":
        n = m.noise(1400, 8)
        m.link(m.color_mix(m.noise(90, 4), lin([x * 0.75 for x in c]), lin(c)), "Base Color")
        m.v("Metallic", 0.85)
        m.link(m.rng(n, 0.5, 0.75), "Roughness")
        m.bump(n, 0.35, 0.00025)
    elif preset == "black_oxide":
        metal(m, c, 0.38, 0.08, grain=0.06)
    elif preset in ("brass", "copper", "gold"):
        metal(m, c, 0.16, 0.04)
    elif preset == "paint_gloss":
        m.v("Base Color", (*lin(c), 1))
        m.v("Roughness", 0.32)
        m.v(["Coat Weight"], 1.0)
        m.v(["Coat Roughness"], 0.04)
        m.link(m.bump(m.noise(700, 3), 0.03, 0.0002, target="coat"), "Coat Normal")
    elif preset == "powder":
        n = m.noise(2600, 4)
        m.v("Base Color", (*lin(c), 1))
        m.link(m.rng(n, 0.42, 0.55), "Roughness")
        m.v(["Specular IOR Level"], 0.45)
        m.bump(n, 0.12, 0.0001)
    elif preset == "paint_metallic":
        m.v("Base Color", (*lin(c), 1))
        m.v("Metallic", 0.55)
        m.v("Roughness", 0.32)
        m.v(["Coat Weight"], 1.0)
        m.v(["Coat Roughness"], 0.03)
        m.bump(m.voronoi(26000, "Distance"), 0.08, 0.00002)
    elif preset == "plastic_gloss":
        m.v("Base Color", (*lin(c), 1))
        m.v("Roughness", 0.1)
    elif preset == "plastic_matte":
        n = m.noise(5000, 3)
        m.v("Base Color", (*lin(c), 1))
        m.link(m.rng(n, 0.4, 0.5), "Roughness")
        m.bump(n, 0.05, 0.00005)
    elif preset == "plastic_textured":
        vor = m.voronoi(2600, "Distance")
        m.v("Base Color", (*lin(c), 1))
        m.link(m.rng(vor, 0.5, 0.62), "Roughness")
        m.bump(vor, 0.25, 0.00008)
    elif preset == "rubber":
        n = m.noise(3500, 4)
        m.v("Base Color", (*lin(c), 1))
        m.link(m.rng(n, 0.7, 0.85), "Roughness")
        m.v(["Sheen Weight"], 0.25)
        m.bump(n, 0.1, 0.00008)
    elif preset == "glass":
        m.v("Base Color", (*lin(c), 1))
        m.v("Roughness", 0.0)
        m.v("IOR", 1.5)
        m.v(["Transmission Weight", "Transmission"], 1.0)
    elif preset == "acrylic":
        m.v("Base Color", (*lin(c), 1))
        m.v("Roughness", 0.03)
        m.v("IOR", 1.49)
        m.v(["Transmission Weight", "Transmission"], 0.92)
    elif preset == "wood":
        w = m.N.new("ShaderNodeTexWave")
        w.wave_type = "RINGS"
        w.inputs["Scale"].default_value = 60
        w.inputs["Distortion"].default_value = 6
        w.inputs["Detail"].default_value = 3
        m.L.new(m.vec((1, 1, 0.08)), w.inputs["Vector"])
        m.link(m.color_mix(w.outputs["Fac"], lin([x * 0.55 for x in c]), lin(c)), "Base Color")
        m.link(m.rng(w.outputs["Fac"], 0.55, 0.42), "Roughness")
        m.bump(w.outputs["Fac"], 0.08, 0.0002)
    elif preset == "concrete":
        n = m.noise(400, 8)
        m.link(m.color_mix(n, lin([x * 0.8 for x in c]), lin(c)), "Base Color")
        m.link(m.rng(n, 0.75, 0.95), "Roughness")
        m.bump(m.noise(3000, 6), 0.3, 0.0003)
    else:
        metal(m, c, 0.27, 0.05)
    if tex and tex.get("texture"):
        try:
            apply_texture(m, tex["texture"], tex.get("tex_scale", 1.0), tex.get("image"))
        except Exception as e:  # noqa: BLE001  (doku eklenemezse malzeme dokusuz kalır)
            print("NF_WARN doku:", e, flush=True)
    mat = m.done()
    if tex and float(tex.get("transp") or 0) > 0.01:
        try:
            see_through(m, c, float(tex["transp"]), tex.get("see") or "ghost")
        except Exception as e:  # noqa: BLE001  (saydamlık kurulamazsa parça opak kalır)
            print("NF_WARN saydamlik:", e, flush=True)
    return mat


SEE_USED = []


def see_through(m, c, transp, style):
    """Parça saydamlığı. ghost: yüze dik bakılan yer saydam, sıyırarak bakılan kenarlar dolgun kalır (Fresnel/katman
    ağırlığı) -> X-ray çizim kalitesinde siluet; içteki parçalar net görünür. Gölgesi de saydamlıkla orantılı
    açılır, böylece hayalet gövde sahneyi karartmaz. glass/frosted: Principled iletim (kırılma) ile renk tonlu
    berrak ya da buzlu cam; metal yansıması kapatılır (metal saydam olamaz)."""
    SEE_USED.append(style)
    b, N, L = m.b, m.N, m.L
    if style in ("glass", "frosted"):
        # Hazır malzemenin düğümleri (doku, fırça izi, boya kaplaması) camı bulandırır: cam için temiz bir yüzey
        # kurulur; yalnız kenar yuvarlatma normali korunur. Renk tonu malzemenin renginden gelir.
        out = next(n for n in N if n.type == "OUTPUT_MATERIAL")
        g = N.new("ShaderNodeBsdfPrincipled")
        tint = [min(1.0, x * 0.55 + 0.45) for x in lin(c)]
        set_in(g, "Base Color", (*tint, 1))
        set_in(g, "Metallic", 0.0)
        set_in(g, "Roughness", 0.14 if style == "frosted" else 0.0)
        set_in(g, "IOR", 1.49)
        set_in(g, ["Transmission Weight", "Transmission"], 1.0)
        if style == "glass":
            set_in(g, ["Coat Weight"], 0.25)
            set_in(g, ["Coat Roughness"], 0.0)
        if m.base_normal is not None:
            L.new(m.base_normal, g.inputs["Normal"])
        # opaklık payı: düşük saydamlıkta yüzey biraz kendi renginde (dolgun) görünür
        body = N.new("ShaderNodeBsdfPrincipled")
        set_in(body, "Base Color", (*lin(c), 1))
        set_in(body, "Roughness", 0.25 if style == "frosted" else 0.08)
        set_in(body, ["Coat Weight"], 0.0 if style == "frosted" else 0.5)
        if m.base_normal is not None:
            L.new(m.base_normal, body.inputs["Normal"])
        mb = N.new("ShaderNodeMixShader")
        mb.inputs["Fac"].default_value = min(1.0, 0.25 + transp)  # 1 = tamamen cam
        L.new(body.outputs[0], mb.inputs[1])
        L.new(g.outputs[0], mb.inputs[2])
        # Kostik kapalıyken cam arkası ışık almaz ve içi kararır: gölge ışınları camdan (renk tonuyla) geçer
        lp = N.new("ShaderNodeLightPath")
        k = N.new("ShaderNodeMath")
        k.operation = "MULTIPLY"
        L.new(lp.outputs["Is Shadow Ray"], k.inputs[0])
        k.inputs[1].default_value = 0.35 + 0.6 * transp
        tr = N.new("ShaderNodeBsdfTransparent")
        tr.inputs["Color"].default_value = (*[min(1.0, x * 0.5 + 0.5) for x in lin(c)], 1)
        mix = N.new("ShaderNodeMixShader")
        L.new(k.outputs["Value"], mix.inputs["Fac"])
        L.new(mb.outputs[0], mix.inputs[1])
        L.new(tr.outputs[0], mix.inputs[2])
        L.new(mix.outputs[0], out.inputs["Surface"])
        return
    out = next(n for n in N if n.type == "OUTPUT_MATERIAL")
    src = out.inputs["Surface"].links[0].from_socket if out.inputs["Surface"].links else b.outputs[0]
    lw = N.new("ShaderNodeLayerWeight")
    lw.inputs["Blend"].default_value = 0.42
    if m.normal is not None:
        L.new(m.normal, lw.inputs["Normal"])
    base = (1.0 - transp) * 0.6  # yüze dik bakışta görünürlük (X-ray: içerisi net okunsun)
    edge = N.new("ShaderNodeMapRange")
    edge.inputs["From Min"].default_value = 0.0
    edge.inputs["From Max"].default_value = 1.0
    edge.inputs["To Min"].default_value = base
    edge.inputs["To Max"].default_value = min(1.0, base + 0.6 + transp * 0.2)
    L.new(lw.outputs["Facing"], edge.inputs["Value"])
    lp = N.new("ShaderNodeLightPath")  # gölge ışınlarında daha da saydam: yumuşak, açık gölge
    sh = N.new("ShaderNodeMath")
    sh.operation = "MULTIPLY_ADD"
    L.new(lp.outputs["Is Shadow Ray"], sh.inputs[0])
    sh.inputs[1].default_value = -0.6
    sh.inputs[2].default_value = 1.0
    fac = N.new("ShaderNodeMath")
    fac.operation = "MULTIPLY"
    fac.use_clamp = True
    L.new(edge.outputs["Result"], fac.inputs[0])
    L.new(sh.outputs["Value"], fac.inputs[1])
    geo = N.new("ShaderNodeNewGeometry")  # arka yüzler (kabuğun iç duvarı) neredeyse tamamen saydam
    bk = N.new("ShaderNodeMath")
    bk.operation = "MULTIPLY_ADD"
    L.new(geo.outputs["Backfacing"], bk.inputs[0])
    bk.inputs[1].default_value = -0.8
    bk.inputs[2].default_value = 1.0
    fac2 = N.new("ShaderNodeMath")
    fac2.operation = "MULTIPLY"
    fac2.use_clamp = True
    L.new(fac.outputs["Value"], fac2.inputs[0])
    L.new(bk.outputs["Value"], fac2.inputs[1])
    fac = fac2
    tr = N.new("ShaderNodeBsdfTransparent")
    tr.inputs["Color"].default_value = (*[min(1.0, x * 0.25 + 0.75) for x in lin(c)], 1)  # hafif renk tonu
    mix = N.new("ShaderNodeMixShader")
    L.new(fac.outputs["Value"], mix.inputs["Fac"])
    L.new(tr.outputs[0], mix.inputs[1])
    L.new(src, mix.inputs[2])
    set_in(b, ["Coat Weight"], max(0.4, float(b.inputs["Coat Weight"].default_value) if "Coat Weight" in b.inputs else 0))
    set_in(b, ["Coat Roughness"], 0.03)
    L.new(mix.outputs[0], out.inputs["Surface"])


mats = job.get("materials") or {}
built = {}
for o in model:
    for slot in o.material_slots:
        old = slot.material
        key = old.name.split(".")[0] if old else ""
        spec = mats.get(key)
        if spec:
            if key not in built:
                built[key] = build("NF_" + key, spec.get("preset"), spec.get("color"), spec)
            slot.material = built[key]

# ------------------------------------------------------------------ render ayarları
scene.render.engine = "CYCLES"
cyc = scene.cycles
prefs = bpy.context.preferences.addons["cycles"].preferences
device = "CPU"
for kind in ("OPTIX", "CUDA", "HIP", "ONEAPI", "METAL"):
    try:
        prefs.compute_device_type = kind
        prefs.get_devices()
        devs = [d for d in prefs.devices if d.type == kind]
        if devs:
            for d in prefs.devices:
                d.use = d.type == kind
            device = kind
            break
    except (TypeError, ValueError):
        continue
cyc.device = "GPU" if device != "CPU" else "CPU"
cyc.samples = int(job.get("samples", 128))
cyc.use_denoising = True
try:
    cyc.denoiser = "OPTIX" if device == "OPTIX" else "OPENIMAGEDENOISE"
except TypeError:
    pass
cyc.use_adaptive_sampling = True
cyc.max_bounces = 12
cyc.glossy_bounces = 6
cyc.transmission_bounces = 12
if SEE_USED:  # saydam parçalar üst üste binince kararmasın (her katman bir saydamlık sekmesi)
    cyc.transparent_max_bounces = 64
    cyc.transmission_bounces = 24
    cyc.max_bounces = 24
cyc.caustics_reflective = False
cyc.caustics_refractive = False
cyc.blur_glossy = 0.5
scene.render.resolution_x = int(job.get("width", 1600))
scene.render.resolution_y = int(job.get("height", 1200))
scene.render.resolution_percentage = 100
scene.render.film_transparent = bool(job.get("transparent"))
scene.render.image_settings.file_format = "PNG"
scene.render.image_settings.color_mode = "RGBA" if job.get("transparent") else "RGB"
for vt in (job.get("view_transform"), "Khronos PBR Neutral", "AgX", "Standard"):
    if not vt:
        continue
    try:
        scene.view_settings.view_transform = vt
        break
    except TypeError:
        continue
EXPOSURE = {"studio": -0.2, "studio_grey": -0.1, "showroom": 0.0, "workshop": 0.0, "outdoor": -0.3}
scene.view_settings.exposure = float(job.get("exposure", EXPOSURE.get(env, 0.0)))
print(f"NF_DEVICE {device}", flush=True)

# ------------------------------------------------------------------ kamera
cj = job.get("camera") or {}
toward = Vector(cj.get("toward") or (1, -1, 0.8)).normalized()
up = Vector(cj.get("up") or (0, 0, 1))
if abs(toward.dot(up.normalized())) > 0.999:
    up = Vector((0, 1, 0))
zc = toward
xc = up.cross(zc).normalized()
yc = zc.cross(xc).normalized()
rot = Matrix((xc, yc, zc)).transposed()
cam_data = bpy.data.cameras.new("NF_Cam")
cam = bpy.data.objects.new("NF_Cam", cam_data)
scene.collection.objects.link(cam)
scene.camera = cam
w, h = scene.render.resolution_x, scene.render.resolution_y
cam_data.sensor_fit = "HORIZONTAL" if w >= h else "VERTICAL"
# Sığdırma kutu köşeleriyle değil gerçek köşe noktalarıyla: model kadrajı doldurur (en çok ~20 bin nokta)
verts = []
for o in model:
    mw = o.matrix_world
    vs = o.data.vertices
    step = max(1, len(vs) // max(1, 20000 // max(1, len(model))))
    verts += [mw @ vs[i].co for i in range(0, len(vs), step)]
pts_c = [v - center for v in verts] or [Vector((x, y, z)) - center for x in (lo.x, hi.x) for y in (lo.y, hi.y) for z in (lo.z, hi.z)]
loc = [(c.dot(xc), c.dot(yc), c.dot(zc)) for c in pts_c]
margin = float(cj.get("margin", 1.06))
aim = center.copy()  # kameranın baktığı nokta (ışık ve zemin model merkezini kullanmaya devam eder)
fr = cj.get("frame")
if fr:
    # SolidWorks penceresindeki kadraj: görünür dikdörtgen render oranına "içine sığdır" ile yerleşir
    fcen = Vector(fr["center"])
    aim = fcen + zc * (center - fcen).dot(zc)  # model merkezinin derinliğinde
    fw, fh = float(fr["width"]), float(fr["height"])
    need_w = max(fw, fh * w / h)
    if cj.get("ortho"):
        cam_data.type = "ORTHO"
        cam_data.ortho_scale = need_w if w >= h else need_w * h / w
        dist = R * 4
    else:
        cam_data.lens = float(cj.get("lens_mm", 50))
        half = math.atan(36.0 / 2 / cam_data.lens)
        th = math.tan(half) if w >= h else math.tan(half) * w / h
        dist = max(need_w / 2 / th, R * 1.05)
else:
    # izdüşümün ortasına ortala, sonra sığdır
    cx = (max(p[0] for p in loc) + min(p[0] for p in loc)) / 2
    cy = (max(p[1] for p in loc) + min(p[1] for p in loc)) / 2
    aim = center + xc * cx + yc * cy
    loc = [(p[0] - cx, p[1] - cy, p[2]) for p in loc]
    if cj.get("ortho"):
        cam_data.type = "ORTHO"
        ex = max(abs(p[0]) for p in loc) * 2 * margin
        ey = max(abs(p[1]) for p in loc) * 2 * margin
        cam_data.ortho_scale = max(ex, ey * w / h) if w >= h else max(ey, ex * h / w)
        dist = R * 4
    else:
        cam_data.lens = float(cj.get("lens_mm", 50))
        half = math.atan(36.0 / 2 / cam_data.lens)
        th = math.tan(half) if w >= h else math.tan(half) * w / h
        tv = th * h / w
        dist = max(max(abs(p[0]) * margin / th + p[2] for p in loc), max(abs(p[1]) * margin / tv + p[2] for p in loc))
cam_data.clip_start = max(dist / 1000, 1e-5)
cam_data.clip_end = dist * 100 + R * 400
cam.matrix_world = Matrix.Translation(aim + toward * dist) @ rot.to_4x4()
if cj.get("dof") and not cj.get("ortho"):
    cam_data.dof.use_dof = True
    cam_data.dof.focus_distance = dist
    cam_data.dof.aperture_fstop = min(22.0, max(1.4, 2.8 * R / 0.05))

# ------------------------------------------------------------------ ortam
HDRI_DIR = job.get("hdri_dir") or ""
BUNDLED = os.path.join(bpy.utils.system_resource("DATAFILES"), "studiolights", "world")
HDRI = {  # ortam: (2K HDRI, yedek küçük harita, güç)
    "studio": ("studio_small_09_2k.hdr", "studio.exr", 0.25),
    "studio_grey": ("studio_small_09_2k.hdr", "studio.exr", 0.35),
    "showroom": ("studio_small_08_2k.hdr", "night.exr", 0.15),
    "workshop": ("industrial_workshop_foundry_2k.hdr", "interior.exr", 1.0),
    "outdoor": ("kloofendal_48d_partly_cloudy_puresky_2k.hdr", "courtyard.exr", 1.0),
}
hdr, fallback, strength = HDRI.get(env, HDRI["studio"])
hdr_path = os.path.join(HDRI_DIR, hdr) if HDRI_DIR and os.path.exists(os.path.join(HDRI_DIR, hdr)) \
    else os.path.join(BUNDLED, fallback)
BACK = {"studio": (1.05, 1.05, 1.05), "studio_grey": (0.30, 0.31, 0.32), "showroom": (0.006, 0.006, 0.007)}

world = bpy.data.worlds.new("NF_World")
scene.world = world
world.use_nodes = True
nt = world.node_tree
nt.nodes.clear()
out = nt.nodes.new("ShaderNodeOutputWorld")
tex = nt.nodes.new("ShaderNodeTexEnvironment")
tex.image = bpy.data.images.load(hdr_path)
rotn = nt.nodes.new("ShaderNodeMapping")
tc = nt.nodes.new("ShaderNodeTexCoord")
rotn.inputs["Rotation"].default_value = (0, 0, math.atan2(toward.y, toward.x) + math.radians(float(job.get("hdri_rot", 140))))
nt.links.new(tc.outputs["Generated"], rotn.inputs["Vector"])
nt.links.new(rotn.outputs["Vector"], tex.inputs["Vector"])
light_bg = nt.nodes.new("ShaderNodeBackground")
light_bg.inputs["Strength"].default_value = strength * float(job.get("light", 1.0))
nt.links.new(tex.outputs["Color"], light_bg.inputs["Color"])
if env not in BACK:
    nt.links.new(light_bg.outputs["Background"], out.inputs["Surface"])
else:  # kamera düz fon görür, yansıma ve ışık HDRI'den
    cam_bg = nt.nodes.new("ShaderNodeBackground")
    cam_bg.inputs["Color"].default_value = (*BACK[env], 1.0)
    path = nt.nodes.new("ShaderNodeLightPath")
    mix = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(path.outputs["Is Camera Ray"], mix.inputs["Fac"])
    nt.links.new(light_bg.outputs["Background"], mix.inputs[1])
    nt.links.new(cam_bg.outputs["Background"], mix.inputs[2])
    nt.links.new(mix.outputs["Shader"], out.inputs["Surface"])

flat_toward = Vector((toward.x, toward.y, 0))
if flat_toward.length < 1e-3:
    flat_toward = Vector((yc.x, yc.y, 0)) if Vector((yc.x, yc.y, 0)).length > 1e-3 else Vector((0, -1, 0))
flat_toward.normalize()
side = Vector((0, 0, 1)).cross(flat_toward).normalized()


def area(name, offset, power, size_x, size_y=None, glossy=True):
    """offset: (kameraya doğru, sağa, yukarı) R biriminde. power: göreli güç (ölçekten bağımsız)."""
    ld = bpy.data.lights.new(name, "AREA")
    ld.shape = "RECTANGLE"
    ld.size = size_x * R
    ld.size_y = (size_y or size_x) * R
    pos = center + (flat_toward * offset[0] + side * offset[1] + Vector((0, 0, 1)) * offset[2]) * R
    ld.energy = power * (pos - center).length_squared * 14 * float(job.get("light", 1.0))
    lo_ = bpy.data.objects.new(name, ld)
    scene.collection.objects.link(lo_)
    lo_.location = pos
    lo_.rotation_euler = (center - pos).to_track_quat("-Z", "Y").to_euler()
    lo_.visible_camera = False
    lo_.visible_glossy = glossy
    return lo_


def flag(name, offset, sx, sy, value=0.01):
    """Siyah bayrak: kamerada görünmez, metal yüzeylerde koyu yansıma verir (stüdyo fotoğrafçılığındaki gibi)."""
    me = bpy.data.meshes.new(name)
    bm = bmesh.new()
    for x, y in ((-0.5, -0.5), (0.5, -0.5), (0.5, 0.5), (-0.5, 0.5)):
        bm.verts.new((x * sx * R, y * sy * R, 0))
    bm.faces.new(bm.verts)
    bm.to_mesh(me)
    bm.free()
    ob = bpy.data.objects.new(name, me)
    scene.collection.objects.link(ob)
    pos = center + (flat_toward * offset[0] + side * offset[1] + Vector((0, 0, 1)) * offset[2]) * R
    ob.location = pos
    ob.rotation_euler = (center - pos).to_track_quat("Z", "Y").to_euler()
    ob.visible_camera = False
    ob.visible_shadow = False
    fm = MB(name + "_m", bevel=False)
    fm.v("Base Color", (value, value, value, 1))
    fm.v("Roughness", 1.0)
    fm.v(["Specular IOR Level"], 0.0)
    ob.data.materials.append(fm.done())


if env in ("studio", "studio_grey"):
    flag("flag_r", (0.6, 4.5, 1.2), 3.5, 5.0)
    area("key", (2.2, -2.6, 3.2), 1.0, 3.0, 4.0)
    area("fill", (3.0, 3.2, 1.0), 0.32, 4.0, 3.0)
    area("top", (0.3, 0.0, 4.0), 0.35, 7.0, 7.0)
    area("rim_l", (-2.8, -2.4, 1.6), 0.6, 0.8, 4.0)
    area("rim_r", (-2.8, 2.4, 1.6), 0.6, 0.8, 4.0)
elif env == "showroom":
    area("top", (0.4, 0.0, 4.0), 0.8, 4.0, 1.4)
    area("rim_l", (-2.4, -2.6, 1.0), 1.1, 0.6, 4.5)
    area("rim_r", (-2.4, 2.6, 1.0), 1.1, 0.6, 4.5)
    area("key", (3.0, -1.6, 1.8), 0.25, 2.0, 3.0)


def cyclorama(color, rough, coat=0.0, seamless=None):
    """Zemin + yumuşak kavis + arka duvar (stüdyo fonu), parçanın arkasına kurulur."""
    me = bpy.data.meshes.new("NF_Cyc")
    bm = bmesh.new()
    rc, back, front, height, width = 6 * R, 10 * R, 40 * R, 40 * R, 90 * R
    prof = [(front, 0.0)]
    for i in range(0, 17):
        a = math.radians(90 * i / 16)
        prof.append((-back + rc - rc * math.sin(a), rc - rc * math.cos(a)))
    prof.append((-back, height))
    base = Vector((center.x, center.y, lo.z))
    rows = [[bm.verts.new(base + flat_toward * u + side * s + Vector((0, 0, z))) for u, z in prof]
            for s in (-width / 2, width / 2)]
    for i in range(len(prof) - 1):
        bm.faces.new((rows[0][i], rows[0][i + 1], rows[1][i + 1], rows[1][i]))
    bm.normal_update()
    bm.to_mesh(me)
    bm.free()
    ob = bpy.data.objects.new("NF_Cyc", me)
    scene.collection.objects.link(ob)
    for p in me.polygons:
        p.use_smooth = bool(job.get("smooth", True))
    if me.polygons and me.polygons[0].normal.z < 0:
        for p in me.polygons:
            p.flip()
    fm = MB("NF_Floor", bevel=False)
    fm.v("Base Color", (*color, 1))
    fm.v("Roughness", rough)
    if coat:
        fm.v(["Coat Weight"], coat)
        fm.v(["Coat Roughness"], 0.08)
    mat = fm.done()
    if seamless:  # kameradan bakınca parçadan uzaklaştıkça düz fon rengine geçer (fotoğraf stüdyosu gibi kesintisiz)
        N, L = mat.node_tree.nodes, mat.node_tree.links
        outn = next(n for n in N if n.type == "OUTPUT_MATERIAL")
        geo = N.new("ShaderNodeNewGeometry")
        dist_n = N.new("ShaderNodeVectorMath")
        dist_n.operation = "DISTANCE"
        dist_n.inputs[1].default_value = (center.x, center.y, lo.z)
        L.new(geo.outputs["Position"], dist_n.inputs[0])
        ramp = N.new("ShaderNodeMapRange")
        ramp.interpolation_type = "SMOOTHSTEP"
        ramp.inputs["From Min"].default_value = 1.6 * R
        ramp.inputs["From Max"].default_value = 5.0 * R
        L.new(dist_n.outputs["Value"], ramp.inputs["Value"])
        lp = N.new("ShaderNodeLightPath")
        mul = N.new("ShaderNodeMath")
        mul.operation = "MULTIPLY"
        L.new(ramp.outputs["Result"], mul.inputs[0])
        L.new(lp.outputs["Is Camera Ray"], mul.inputs[1])
        em = N.new("ShaderNodeEmission")
        em.inputs["Color"].default_value = (*seamless, 1)
        mix = N.new("ShaderNodeMixShader")
        L.new(mul.outputs["Value"], mix.inputs["Fac"])
        L.new(fm.b.outputs[0], mix.inputs[1])
        L.new(em.outputs[0], mix.inputs[2])
        L.new(mix.outputs[0], outn.inputs["Surface"])
    ob.data.materials.append(mat)
    return ob


def ground(color, rough, catcher=False):
    bpy.ops.mesh.primitive_plane_add(size=R * 400, location=(center.x, center.y, lo.z))
    g = bpy.context.active_object
    if catcher:
        g.is_shadow_catcher = True
        return g
    fm = MB("NF_Ground", bevel=False)
    fm.v("Base Color", (*color, 1))
    fm.v("Roughness", rough)
    g.data.materials.append(fm.done())
    return g


floor_on = job.get("floor", True)
top_view = abs(toward.z) > 0.97
if job.get("transparent"):
    if floor_on:
        ground((0.5, 0.5, 0.5), 0.5, catcher=True)
elif env in ("studio", "studio_grey"):
    if top_view:
        ground(BACK[env], 0.6)
    else:
        cyclorama(BACK[env], 0.55, seamless=BACK[env])
elif env == "showroom":
    if top_view:
        ground(BACK[env], 0.2)
    else:
        cyclorama((0.008, 0.008, 0.009), 0.22, coat=1.0)
elif floor_on:  # atölye ve açık hava: HDRI görünür, zemin gölge yakalar
    ground((0.5, 0.5, 0.5), 0.5, catcher=True)

scene.render.filepath = job["out"]
bpy.ops.render.render(write_still=True)
print("NF_DONE " + job["out"], flush=True)
