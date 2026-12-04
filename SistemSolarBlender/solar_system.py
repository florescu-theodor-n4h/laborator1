"""Sistem solar animat in Blender (Soare, Mercur, Venus, Pamant + Luna, Marte).

Cum se ruleaza:
    * in Blender: Scripting -> Open -> solar_system.py -> Run Script
    * din linia de comanda: blender --background --python solar_system.py

Scriptul sterge scena curenta si construieste totul de la zero, deci poate fi
rulat de oricate ori. Explicatia completa a solutiei este in EXPLICATIE.md.
"""
import math

import bmesh
import bpy
from mathutils import Vector

# =============================================================================
# Configurare
# =============================================================================
FRAME_START = 1
FRAME_END = 250
# Ultima cheie se pune cu un cadru DUPA final: cadrul 251 arata identic cu
# cadrul 1, deci la redarea in bucla (1..250) nu se vede nicio saritura.
LOOP_END_KEY = FRAME_END + 1

# -----------------------------------------------------------------------------
# Scara scenei
#
# Sistemul solar real nu incape pe ecran la scara: Soarele are 109 raze
# terestre, iar Marte este la 1.5 UA (1 UA ~ 23 500 raze terestre). De aceea
# NU inventam numere pentru fiecare planeta, ci pornim de la datele reale si
# le trecem prin cateva formule simple, cu parametrii de mai jos.
# -----------------------------------------------------------------------------
SUN_RADIUS = 2.0              # Soarele: ales artistic (la scara ar acoperi totul)

# Distanta in scena = DISTANCE_OFFSET + AU_TO_UNITS * distanta_reala_in_UA.
# Relatia este liniara, deci ordinea si proportiile dintre orbite se pastreaza;
# decalajul impinge orbitele in afara Soarelui (marit artistic).
DISTANCE_OFFSET = 2.0
AU_TO_UNITS = 9.0

# Raza in scena = EARTH_RADIUS_UNITS * (raza_reala / raza_Pamantului) ** RADIUS_EXPONENT.
# Un exponent < 1 comprima diferentele: planetele mici raman vizibile, dar
# ordinea marimilor ramane cea reala (Venus ~ Pamant > Marte > Mercur > Luna).
EARTH_RADIUS_UNITS = 0.65
RADIUS_EXPONENT = 0.6

# Timpul: intreaga animatie (FRAME_START..FRAME_END) reprezinta un an martian.
# Marte, cea mai lenta planeta, face exact o orbita; celelalte fac
# LOOP_DAYS / perioada orbite, rotunjit la un numar INTREG ca bucla sa fie
# perfecta (un numar fractionar ar lasa planeta in alt loc la final -> saritura).
LOOP_DAYS = 686.98

# Limite artistice: valorile reale ar fi prea rapide pentru ochi
# (ex. Pamantul se roteste de 689 de ori intr-un an martian, adica de ~3 ori
# pe cadru, ceea ce ar parea o palpaire, nu o rotatie).
MAX_ORBIT_REVS = 10
MAX_SPIN_REVS = 12

SUN_EMISSION = 2.0            # stralucirea suprafetei Soarelui (vezi make_sun_material)
SUN_LIMB_DARKENING = 0.6      # cat de intunecata e marginea discului (0 = deloc)
SUN_SPIN_DAYS = 25.38         # rotatia Soarelui la ecuator
SUN_MAX_SPIN_REVS = 1         # textura mare a Soarelui ar "fierbe" daca s-ar roti repede

# Camera: privire de sus, la 40 de grade, de la 3.3 ori raza orbitei exterioare
# (cu obiectiv de 35 mm, orbita lui Marte umple ~2/3 din latimea cadrului).
CAMERA_DISTANCE_FACTOR = 3.3
CAMERA_ELEVATION_DEG = 40.0

# Cerul instelat (vezi build_world):
STAR_SCALE = 150.0            # cate celule (deci stele) pe radian: densitatea
STAR_SIZE = 0.08              # raza unei stele, ca fractiune din celula
STAR_BRIGHTNESS_EXP = 4.0     # cat de rare sunt stelele stralucitoare
STAR_STRENGTH = 3.0           # luminozitatea generala a cerului

CAP_SHARPNESS = 25.0          # cat de brusc trece solul in gheata la calote

# Date reale (NASA Planetary Fact Sheet), rotunjite:
#   au          = distanta medie fata de Soare, in unitati astronomice
#   radius      = raza raportata la raza Pamantului
#   orbit_days  = perioada orbitala (cat dureaza un "an" al planetei)
#   spin_days   = perioada de rotatie siderala; NEGATIVA = rotatie retrograda
#                 (Venus se roteste invers fata de celelalte planete)
#   tilt_deg    = inclinarea axei de rotatie fata de planul orbitei. Pentru
#                 Venus NASA da 177.4 grade; asta e acelasi lucru cu 2.6 grade
#                 si rotatie inversa, iar noi codificam deja sensul invers prin
#                 spin_days negativ, deci folosim 2.6.
# Restul cheilor descriu doar aspectul (materialul procedural, vezi
# make_rocky_material); "polar_cap" adauga calote de gheata la poli.
PLANETS = [
    {
        "name": "Mercury", "au": 0.387, "radius": 0.383,
        "orbit_days": 87.97, "spin_days": 58.65, "tilt_deg": 0.03,
        "stops": [(0.30, (0.16, 0.15, 0.14, 1.0)), (0.70, (0.58, 0.54, 0.50, 1.0))],
        "scale": 8.0, "detail": 8.0, "distortion": 0.0, "bump": 0.6, "roughness": 0.9,
    },
    {
        "name": "Venus", "au": 0.723, "radius": 0.949,
        "orbit_days": 224.70, "spin_days": -243.02, "tilt_deg": 2.64,
        "stops": [(0.25, (0.55, 0.33, 0.10, 1.0)), (0.75, (0.95, 0.78, 0.42, 1.0))],
        "scale": 4.0, "detail": 5.0, "distortion": 2.5, "bump": 0.1, "roughness": 0.6,
    },
    {
        "name": "Earth", "au": 1.000, "radius": 1.000,
        "orbit_days": 365.26, "spin_days": 0.997, "tilt_deg": 23.44,
        "stops": [
            (0.00, (0.01, 0.05, 0.25, 1.0)),   # ocean adanc
            (0.48, (0.02, 0.18, 0.60, 1.0)),   # ocean de coasta
            (0.52, (0.08, 0.45, 0.12, 1.0)),   # campie
            (0.72, (0.25, 0.32, 0.10, 1.0)),   # munte
            (1.00, (0.85, 0.90, 0.95, 1.0)),   # zapada
        ],
        "scale": 3.0, "detail": 6.0, "distortion": 0.3, "bump": 0.15, "roughness": 0.45,
        "polar_cap": 0.91,
        "moon": {
            # Distanta Lunii este aleasa artistic (la scara ar fi 0.02 unitati,
            # adica in interiorul Pamantului marit). Luna nu are "spin_days":
            # are rotatie sincrona (aceeasi fata spre Pamant), vezi main().
            "name": "Moon", "distance": 1.3, "radius": 0.273,
            "orbit_days": 27.32,
            "stops": [(0.30, (0.20, 0.20, 0.20, 1.0)), (0.70, (0.65, 0.65, 0.63, 1.0))],
            "scale": 10.0, "detail": 8.0, "distortion": 0.0, "bump": 0.5, "roughness": 0.95,
        },
    },
    {
        "name": "Mars", "au": 1.524, "radius": 0.532,
        "orbit_days": 686.98, "spin_days": 1.026, "tilt_deg": 25.19,
        "stops": [
            (0.30, (0.30, 0.06, 0.02, 1.0)),   # roca bazaltica
            (0.70, (0.80, 0.28, 0.08, 1.0)),   # praf de oxid de fier
            (0.90, (0.80, 0.28, 0.08, 1.0)),
            (1.00, (0.95, 0.92, 0.88, 1.0)),   # gheata (doar in calote)
        ],
        "scale": 6.0, "detail": 8.0, "distortion": 0.2, "bump": 0.5, "roughness": 0.85,
        "polar_cap": 0.90,
    },
]


# =============================================================================
# Conversia datelor reale in valori pentru scena
# =============================================================================
def scene_distance(au):
    """Distanta fata de Soare in unitati Blender (relatie liniara cu UA)."""
    return DISTANCE_OFFSET + AU_TO_UNITS * au


def scene_radius(radius_vs_earth):
    """Raza in unitati Blender; exponentul < 1 comprima diferentele de marime."""
    return EARTH_RADIUS_UNITS * radius_vs_earth ** RADIUS_EXPONENT


def loop_revs(period_days, max_abs):
    """Cate rotatii INTREGI face un corp in timpul buclei (LOOP_DAYS).

    1. valoarea reala: LOOP_DAYS / perioada (ex. Mercur: 686.98 / 87.97 = 7.81)
    2. rotunjire la intreg, ca la final corpul sa revina exact in pozitia de
       start (7.81 -> 8); un corp care se misca nu poate deveni static (minim 1)
    3. limitare la max_abs, ca miscarea sa ramana lizibila
    Semnul se pastreaza: o perioada negativa inseamna rotatie inversa.
    """
    real = LOOP_DAYS / period_days
    revs = max(1, round(abs(real)))
    revs = min(revs, max_abs)
    return int(math.copysign(revs, real))


def body_reach(spec):
    """Cat de departe de centrul planetei ajunge "sistemul" ei (planeta + luna)."""
    reach = scene_radius(spec["radius"])
    moon = spec.get("moon")
    if moon:
        reach = max(reach, moon["distance"] + scene_radius(moon["radius"]))
    return reach


def validate_layout():
    """Verifica parametrii INAINTE de a sterge scena; opreste scriptul la eroare.

    Orbitele sunt cercuri concentrice, deci doua corpuri nu se pot ciocni
    niciodata daca inelele ocupate de ele nu se suprapun:
        inel_i = [d_i - raza_sistem_i, d_i + raza_sistem_i]
    Este suficient sa comparam fiecare planeta cu vecina ei (dupa distanta).
    Daca modificati scara (AU_TO_UNITS, RADIUS_EXPONENT, ...) si apare o
    suprapunere, mesajul spune exact care corpuri si cu cat.
    """
    errors = []
    if FRAME_END <= FRAME_START:
        errors.append("FRAME_END (%d) trebuie sa fie dupa FRAME_START (%d)"
                      % (FRAME_END, FRAME_START))

    ordered = sorted(PLANETS, key=lambda p: p["au"])
    previous_name, previous_outer = "Sun", SUN_RADIUS
    for spec in ordered:
        distance = scene_distance(spec["au"])
        reach = body_reach(spec)
        inner = distance - reach
        if inner <= previous_outer:
            errors.append("%s (de la %.2f) se suprapune cu %s (pana la %.2f)"
                          % (spec["name"], inner, previous_name, previous_outer))
        moon = spec.get("moon")
        if moon:
            gap = moon["distance"] - scene_radius(moon["radius"]) - scene_radius(spec["radius"])
            if gap <= 0:
                errors.append("%s intra in %s (distanta %.2f prea mica)"
                              % (moon["name"], spec["name"], moon["distance"]))
        previous_name, previous_outer = spec["name"], distance + reach

    if errors:
        raise ValueError("Configuratie invalida:\n  - " + "\n  - ".join(errors))


def print_layout():
    """Afiseaza in consola valorile calculate, ca sa poata fi verificate.

    Coloanele "orbite" si "rotatii" arata valoarea reala -> valoarea folosita
    (rotunjita si limitata). Distanta Lunii este masurata fata de Pamant.
    """
    print("%-8s %9s %9s %12s %12s" % ("corp", "distanta", "raza", "orbite", "rotatii"))
    print("%-8s %9.2f %9.2f %12s %5.1f -> %3d" % (
        "Sun", 0.0, SUN_RADIUS, "-", LOOP_DAYS / SUN_SPIN_DAYS,
        loop_revs(SUN_SPIN_DAYS, SUN_MAX_SPIN_REVS)))
    for spec in PLANETS:
        bodies = [(spec, scene_distance(spec["au"]))]
        if spec.get("moon"):
            bodies.append((spec["moon"], spec["moon"]["distance"]))
        for body, distance in bodies:
            spin = ("%5.1f -> %3d" % (LOOP_DAYS / body["spin_days"],
                                      loop_revs(body["spin_days"], MAX_SPIN_REVS))
                    if "spin_days" in body else "sincrona")
            print("%-8s %9.2f %9.2f %5.1f -> %3d %12s" % (
                body["name"], distance, scene_radius(body["radius"]),
                LOOP_DAYS / body["orbit_days"],
                loop_revs(body["orbit_days"], MAX_ORBIT_REVS), spin))


# =============================================================================
# Functii ajutatoare
# =============================================================================
def clear_scene(scene):
    """Sterge toate obiectele si blocurile de date ramase fara utilizatori.

    Ideea: un bloc de date (mesh, material, world...) poate fi sters in siguranta
    doar cand nimeni nu il mai foloseste (users == 0). De aceea intai rupem
    legaturile (obiecte, colectii, world-ul scenei), apoi stergem orfanii.
    Fara pasul `scene.world = None`, world-ul vechi ramanea folosit de scena si
    fiecare rulare adauga inca unul ("Starfield_World.001", ".002", ...).
    """
    try:
        if bpy.context.object is not None and bpy.context.object.mode != "OBJECT":
            bpy.ops.object.mode_set(mode="OBJECT")
    except Exception:
        pass

    for obj in list(bpy.data.objects):
        bpy.data.objects.remove(obj, do_unlink=True)

    for coll in list(bpy.data.collections):
        bpy.data.collections.remove(coll)

    scene.world = None

    # Stergerea se repeta pana nu mai dispare nimic: un material sters poate
    # lasa la randul lui alte blocuri fara utilizatori (ex. grupuri de noduri).
    removed = True
    while removed:
        removed = False
        for datablocks in (
            bpy.data.meshes, bpy.data.materials, bpy.data.cameras,
            bpy.data.lights, bpy.data.curves, bpy.data.actions,
            bpy.data.worlds, bpy.data.node_groups,
        ):
            for block in list(datablocks):
                if block.users == 0:
                    datablocks.remove(block)
                    removed = True


def shade_smooth(obj):
    """Umbrire neteda: normalele se interpoleaza intre fete (sfera fara fatete)."""
    mesh = obj.data
    mesh.polygons.foreach_set("use_smooth", [True] * len(mesh.polygons))
    mesh.update()


def disable_shadow_casting(obj):
    """Obiectul nu mai arunca umbra (Soarele si orbitele nu trebuie sa blocheze lumina).

    Lumina punctiforma se afla IN interiorul sferei Soarelui; daca sfera ar
    arunca umbra, toata scena ar ramane in intuneric.
    * Cycles si EEVEE din Blender 4.2+: proprietatea obiectului visible_shadow.
    * EEVEE vechi (Blender 4.0 / 4.1): setarea shadow_method a materialului.
    """
    if hasattr(obj, "visible_shadow"):
        obj.visible_shadow = False
    for mat in obj.data.materials:
        if mat is not None and hasattr(mat, "shadow_method"):
            mat.shadow_method = "NONE"


def enable_nodes(idblock):
    """Activeaza editorul de noduri pentru un material sau world.

    Pana la Blender 5.0 trebuia setat `use_nodes = True`; din 5.0 nodurile sunt
    mereu active, iar proprietatea este depreciata (genereaza avertismente).
    """
    if bpy.app.version < (5, 0, 0):
        idblock.use_nodes = True
    return idblock.node_tree


def configure_ramp(ramp_node, stops, interpolation="LINEAR"):
    """Completeaza un nod ColorRamp cu opriri (pozitie, rgba) sortate dupa pozitie."""
    ramp = ramp_node.color_ramp
    ramp.interpolation = interpolation
    elements = ramp.elements
    elements[0].position = stops[0][0]
    elements[0].color = stops[0][1]
    elements[1].position = stops[-1][0]
    elements[1].color = stops[-1][1]
    for pos, col in stops[1:-1]:
        element = elements.new(pos)
        element.color = col


def iter_fcurves(action):
    """Intoarce toate F-Curve-urile unei actiuni (API vechi si actiuni stratificate)."""
    fcurves = getattr(action, "fcurves", None)
    if fcurves is not None:
        for fc in fcurves:
            yield fc
        return
    for layer in getattr(action, "layers", []):
        for strip in getattr(layer, "strips", []):
            for bag in getattr(strip, "channelbags", []):
                for fc in bag.fcurves:
                    yield fc


def force_linear(obj):
    """Face LINIARE toate cheile din actiunea obiectului (viteza constanta)."""
    anim = obj.animation_data
    if anim is None or anim.action is None:
        return
    for fc in iter_fcurves(anim.action):
        for kp in fc.keyframe_points:
            kp.interpolation = "LINEAR"
        fc.extrapolation = "LINEAR"
        fc.update()


def animate_z_rotation(obj, revolutions):
    """Pune chei pentru o rotatie cu viteza constanta in jurul axei Z.

    Doua chei sunt suficiente: unghiul 0 la primul cadru si
    revolutions * 2*pi la cadrul LOOP_END_KEY. Cu interpolare LINIARA unghiul
    creste uniform intre ele (viteza unghiulara constanta); cu interpolarea
    implicita (Bezier) miscarea ar accelera la inceput si ar frana la final.
    Interpolarea se seteaza direct pe chei (force_linear), fara a modifica
    preferintele utilizatorului din Blender.
    """
    if revolutions == 0:
        return
    obj.rotation_euler[2] = 0.0
    obj.keyframe_insert(data_path="rotation_euler", index=2, frame=FRAME_START)
    obj.rotation_euler[2] = math.tau * revolutions
    obj.keyframe_insert(data_path="rotation_euler", index=2, frame=LOOP_END_KEY)
    force_linear(obj)
    obj.rotation_euler[2] = 0.0


def set_axial_tilt(obj, tilt_deg):
    """Inclina axa de rotatie proprie a obiectului cu tilt_deg grade (in jurul lui X).

    Ordinea rotatiilor conteaza. Cu modul implicit "XYZ" Blender aplica intai
    X, apoi Z: rotatia Z (animata) ar avea loc in jurul axei verticale a
    parintelui, nu in jurul axei inclinate a planetei. Cu modul "ZYX" matricea
    este Rx(inclinare) * Rz(rotatie): planeta se roteste intai in jurul axei
    ei, iar apoi aceasta axa este inclinata, exact ca in realitate.
    """
    obj.rotation_mode = "ZYX"
    obj.rotation_euler[0] = math.radians(tilt_deg)


def create_empty(name, location, parent, collection, size=0.4):
    """Creeaza un Empty (obiect fara geometrie) folosit ca pivot de rotatie."""
    empty = bpy.data.objects.new(name, None)
    empty.empty_display_type = "PLAIN_AXES"
    empty.empty_display_size = size
    empty.location = location
    collection.objects.link(empty)
    if parent is not None:
        empty.parent = parent
    return empty


def new_mesh_object(name, mesh, material, collection, location, parent=None):
    """Leaga un mesh de un obiect nou, ii da materialul si il pune in colectie.

    Obiectele se creeaza direct prin bpy.data, nu prin bpy.ops: operatorii
    depind de contextul interfetei (obiect activ, mod de editare, fereastra),
    pe cand bpy.data functioneaza la fel si din consola, si in --background.
    """
    mesh.materials.append(material)
    obj = bpy.data.objects.new(name, mesh)
    obj.location = location
    collection.objects.link(obj)
    if parent is not None:
        obj.parent = parent
    return obj


def create_sphere(name, radius, location, material, collection, parent=None):
    """Creeaza o sfera UV (64 meridiane x 32 paralele) cu materialul dat."""
    mesh = bpy.data.meshes.new(name + "_Mesh")
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=64, v_segments=32,
                              radius=radius, calc_uvs=True)
    bm.to_mesh(mesh)
    bm.free()
    obj = new_mesh_object(name, mesh, material, collection, location, parent)
    shade_smooth(obj)
    return obj


def torus_mesh(name, major_radius, minor_radius, major_segments, minor_segments):
    """Construieste un tor din ecuatia lui parametrica.

    Un punct al torului depinde de doua unghiuri:
        u = unghiul in jurul axei Z (de-a lungul orbitei),
        v = unghiul in jurul tubului.
        x = (R + r*cos v) * cos u
        y = (R + r*cos v) * sin u
        z =  r * sin v
    unde R = raza orbitei (major_radius), r = grosimea tubului (minor_radius).
    Varfurile se genereaza pe o grila (u, v), iar fiecare celula a grilei
    devine un patrulater; indicii se iau modulo numarul de segmente ca tubul
    sa se inchida in ambele directii.
    """
    verts = []
    for i in range(major_segments):
        u = math.tau * i / major_segments
        for j in range(minor_segments):
            v = math.tau * j / minor_segments
            ring = major_radius + minor_radius * math.cos(v)
            verts.append((ring * math.cos(u), ring * math.sin(u),
                          minor_radius * math.sin(v)))

    def index(i, j):
        return (i % major_segments) * minor_segments + (j % minor_segments)

    # Ordinea varfurilor (u, v) -> (u+1, v) -> (u+1, v+1) -> (u, v+1) face ca
    # normala fiecarei fete sa fie orientata spre exteriorul tubului.
    faces = [
        (index(i, j), index(i + 1, j), index(i + 1, j + 1), index(i, j + 1))
        for i in range(major_segments)
        for j in range(minor_segments)
    ]
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata(verts, [], faces)
    mesh.validate()
    mesh.update(calc_edges=True)
    return mesh


def create_orbit_ring(name, radius, material, collection, parent=None,
                      minor_radius=0.03, segments=180):
    """Creeaza un tor subtire care deseneaza traiectoria (orbita) unei planete."""
    mesh = torus_mesh(name + "_Mesh", radius, minor_radius, segments, 8)
    ring = new_mesh_object(name, mesh, material, collection, (0.0, 0.0, 0.0), parent)
    shade_smooth(ring)
    disable_shadow_casting(ring)
    return ring


# =============================================================================
# Materiale
# =============================================================================
def make_sun_material():
    """Soarele emite lumina proprie: zgomot -> ColorRamp -> Emission.

    Doua detalii il fac sa arate ca o sfera incandescenta, nu ca un disc alb:
    * Intensitatea emisiei este moderata (SUN_EMISSION). La valori mari
      (ex. 10) fiecare pixel se satureaza in alb si textura dispare.
    * Intunecarea la margine ("limb darkening"): la marginea discului privim
      oblic prin straturi mai reci ale atmosferei solare, deci marginea pare
      mai intunecata. Nodul Layer Weight -> Facing da 0 in centrul discului
      (suprafata orientata spre camera) si 1 la margine, iar
          intensitate = SUN_EMISSION * (1 - SUN_LIMB_DARKENING * facing)
    """
    mat = bpy.data.materials.new("Sun_Emission")
    nt = enable_nodes(mat)
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    emit = nt.nodes.new("ShaderNodeEmission")
    coord = nt.nodes.new("ShaderNodeTexCoord")
    noise = nt.nodes.new("ShaderNodeTexNoise")
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    layer = nt.nodes.new("ShaderNodeLayerWeight")
    limb = nt.nodes.new("ShaderNodeMath")
    strength = nt.nodes.new("ShaderNodeMath")

    coord.location = (-800, 0)
    noise.location = (-600, 0)
    ramp.location = (-350, 0)
    layer.location = (-600, -300)
    limb.location = (-400, -300)
    strength.location = (-200, -300)
    emit.location = (-100, 0)
    out.location = (150, 0)

    noise.noise_dimensions = "3D"
    noise.inputs["Scale"].default_value = 6.0
    noise.inputs["Detail"].default_value = 8.0
    noise.inputs["Roughness"].default_value = 0.6
    # Zgomotul are valori in jurul lui 0.5, deci opririle apropiate de mijloc
    # dau contrast: zone mai reci (rosu-portocaliu) si granule fierbinti (galben).
    configure_ramp(ramp, [
        (0.40, (1.00, 0.25, 0.01, 1.0)),   # rosu-portocaliu
        (0.50, (1.00, 0.55, 0.05, 1.0)),   # portocaliu
        (0.62, (1.00, 0.85, 0.30, 1.0)),   # galben deschis
    ])

    limb.operation = "MULTIPLY_ADD"        # facing * (-k) + 1
    limb.inputs[1].default_value = -SUN_LIMB_DARKENING
    limb.inputs[2].default_value = 1.0
    strength.operation = "MULTIPLY"
    strength.inputs[1].default_value = SUN_EMISSION

    nt.links.new(coord.outputs["Generated"], noise.inputs["Vector"])
    nt.links.new(noise.outputs["Fac"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], emit.inputs["Color"])
    nt.links.new(layer.outputs["Facing"], limb.inputs[0])
    nt.links.new(limb.outputs["Value"], strength.inputs[0])
    nt.links.new(strength.outputs["Value"], emit.inputs["Strength"])
    nt.links.new(emit.outputs["Emission"], out.inputs["Surface"])
    return mat


def make_rocky_material(name, spec):
    """Material procedural (Principled BSDF): zgomot -> ColorRamp (+ relief).

    Culoarea vine dintr-un zgomot 3D trecut printr-o rampa de culori (spec
    "stops"); acelasi zgomot este folosit si ca inaltime pentru nodul Bump,
    deci zonele colorate diferit au si relief diferit.

    Calote polare (optional, spec "polar_cap" = sinusul latitudinii unde incep):
    coordonata "Generated" are Z intre 0 (polul sud) si 1 (polul nord), pe axa
    proprie a planetei, deci calotele urmeaza axa inclinata. Calculul:
        lat  = |Z - 0.5| * 2                    0 la ecuator, 1 la poli
        cap  = clamp((lat + 0.1*zgomot - start) * CAP_SHARPNESS)
        fac  = max(zgomot, cap)                 -> intra in rampa de culori
    Ultima oprire a rampei este alba, deci unde cap = 1 apare gheata. Zgomotul
    adunat la latitudine face marginea calotei neregulata, nu un cerc perfect.
    """
    mat = bpy.data.materials.new(name)
    nt = enable_nodes(mat)
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    coord = nt.nodes.new("ShaderNodeTexCoord")
    noise = nt.nodes.new("ShaderNodeTexNoise")
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    bump_node = nt.nodes.new("ShaderNodeBump")

    coord.location = (-1300, 0)
    noise.location = (-1100, 0)
    ramp.location = (-450, 150)
    bump_node.location = (-450, -150)
    bsdf.location = (-150, 0)
    out.location = (150, 0)

    noise.noise_dimensions = "3D"
    noise.inputs["Scale"].default_value = spec["scale"]
    noise.inputs["Detail"].default_value = spec["detail"]
    noise.inputs["Roughness"].default_value = 0.55
    noise.inputs["Distortion"].default_value = spec["distortion"]

    configure_ramp(ramp, spec["stops"])

    bump_node.inputs["Strength"].default_value = spec["bump"]
    bump_node.inputs["Distance"].default_value = 0.05
    bsdf.inputs["Roughness"].default_value = spec["roughness"]

    nt.links.new(coord.outputs["Generated"], noise.inputs["Vector"])

    color_fac = noise.outputs["Fac"]
    cap_start = spec.get("polar_cap")
    if cap_start is not None:
        def math_node(operation, x, y, a=None, b=None, clamp=False):
            node = nt.nodes.new("ShaderNodeMath")
            node.operation = operation
            node.use_clamp = clamp
            node.location = (x, y)
            for index, value in ((0, a), (1, b)):
                if isinstance(value, (int, float)):
                    node.inputs[index].default_value = value
                elif value is not None:
                    nt.links.new(value, node.inputs[index])
            return node

        separate = nt.nodes.new("ShaderNodeSeparateXYZ")
        separate.location = (-1100, -350)
        nt.links.new(coord.outputs["Generated"], separate.inputs["Vector"])

        centered = math_node("SUBTRACT", -900, -350, separate.outputs["Z"], 0.5)
        lat = math_node("ABSOLUTE", -750, -350, centered.outputs["Value"])
        lat2 = math_node("MULTIPLY", -600, -350, lat.outputs["Value"], 2.0)
        ragged = math_node("MULTIPLY_ADD", -900, -550, noise.outputs["Fac"], 0.1)
        nt.links.new(lat2.outputs["Value"], ragged.inputs[2])
        cap = math_node("MULTIPLY_ADD", -750, -550, ragged.outputs["Value"],
                        CAP_SHARPNESS, clamp=True)
        cap.inputs[2].default_value = -cap_start * CAP_SHARPNESS
        combined = math_node("MAXIMUM", -600, -550, noise.outputs["Fac"],
                             cap.outputs["Value"])
        color_fac = combined.outputs["Value"]

    nt.links.new(color_fac, ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], bsdf.inputs["Base Color"])
    nt.links.new(noise.outputs["Fac"], bump_node.inputs["Height"])
    nt.links.new(bump_node.outputs["Normal"], bsdf.inputs["Normal"])
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def make_orbit_material():
    """Material emisiv albastru pentru inelele orbitelor (vizibile si in umbra)."""
    mat = bpy.data.materials.new("Orbit_Ring_Mat")
    nt = enable_nodes(mat)
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    emit = nt.nodes.new("ShaderNodeEmission")
    emit.inputs["Color"].default_value = (0.35, 0.55, 1.0, 1.0)
    emit.inputs["Strength"].default_value = 1.0
    emit.location = (-200, 0)
    nt.links.new(emit.outputs["Emission"], out.inputs["Surface"])
    return mat


# =============================================================================
# Fundal (world), lumina, camera, setari de randare
# =============================================================================
def build_world(scene):
    """Fundalul: cer negru cu stele punctiforme de luminozitate aleatoare.

    Textura Voronoi imparte spatiul in celule si pune in fiecare celula un
    singur punct aleator. Iesirea "Distance" este distanta pana la cel mai
    apropiat punct, deci:
        stea   = 1 acolo unde Distance < STAR_SIZE, 0 in rest (ColorRamp)
        lumina = (culoarea aleatoare a celulei) ** STAR_BRIGHTNESS_EXP
    Ridicarea la putere face ca majoritatea stelelor sa fie slabe si doar
    cateva stralucitoare, ca pe cerul real. Coordonata "Generated" a fundalului
    este directia razei de vedere, deci stelele raman fixe pe cer (la infinit)
    indiferent unde se afla camera.
    (Varianta veche folosea varfurile unui zgomot Noise: acestea au forme si
    densitate necontrolate si dadeau un aspect de "purici" pe tot ecranul.)
    """
    world = bpy.data.worlds.new("Starfield_World")
    nt = enable_nodes(world)
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputWorld")
    bg = nt.nodes.new("ShaderNodeBackground")
    coord = nt.nodes.new("ShaderNodeTexCoord")
    voronoi = nt.nodes.new("ShaderNodeTexVoronoi")
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    brightness = nt.nodes.new("ShaderNodeMath")
    stars = nt.nodes.new("ShaderNodeMath")

    coord.location = (-1000, 0)
    voronoi.location = (-800, 0)
    ramp.location = (-550, 150)
    brightness.location = (-550, -150)
    stars.location = (-300, 0)
    bg.location = (-100, 0)
    out.location = (100, 0)

    voronoi.voronoi_dimensions = "3D"
    voronoi.feature = "F1"
    voronoi.inputs["Scale"].default_value = STAR_SCALE

    # Discul unei stele: alb in centrul celulei, negru de la STAR_SIZE incolo.
    configure_ramp(ramp, [
        (0.0, (1.0, 1.0, 1.0, 1.0)),
        (STAR_SIZE, (0.0, 0.0, 0.0, 1.0)),
    ])

    brightness.operation = "POWER"
    brightness.inputs[1].default_value = STAR_BRIGHTNESS_EXP
    stars.operation = "MULTIPLY"

    bg.inputs["Strength"].default_value = STAR_STRENGTH

    nt.links.new(coord.outputs["Generated"], voronoi.inputs["Vector"])
    nt.links.new(voronoi.outputs["Distance"], ramp.inputs["Fac"])
    nt.links.new(voronoi.outputs["Color"], brightness.inputs[0])
    nt.links.new(ramp.outputs["Color"], stars.inputs[0])
    nt.links.new(brightness.outputs["Value"], stars.inputs[1])
    nt.links.new(stars.outputs["Value"], bg.inputs["Color"])
    nt.links.new(bg.outputs["Background"], out.inputs["Surface"])

    scene.world = world


def setup_render(scene):
    """Alege motorul de randare disponibil si seteaza rezolutia si cadrele."""
    # Numele motorului EEVEE difera intre versiuni; se incearca pe rand.
    for engine in ("BLENDER_EEVEE_NEXT", "BLENDER_EEVEE", "CYCLES"):
        try:
            scene.render.engine = engine
            break
        except TypeError:
            continue

    eevee = scene.eevee
    if hasattr(eevee, "use_bloom"):  # doar Blender 4.0 / 4.1
        eevee.use_bloom = True
        eevee.bloom_intensity = 0.15
        eevee.bloom_threshold = 0.8

    scene.render.resolution_x = 1920
    scene.render.resolution_y = 1080
    scene.render.resolution_percentage = 100
    scene.render.fps = 24
    scene.frame_start = FRAME_START
    scene.frame_end = FRAME_END


def create_sun_light(collection):
    """Lumina punctiforma din centrul Soarelui, care lumineaza planetele."""
    light_data = bpy.data.lights.new("Sun_Light", type="POINT")
    light_data.energy = 8000.0
    light_data.color = (1.0, 0.85, 0.6)
    light_data.shadow_soft_size = 0.5
    light = bpy.data.objects.new("Sun_Light", light_data)
    light.location = (0.0, 0.0, 0.0)
    collection.objects.link(light)
    return light


def create_camera(scene, collection, outer_radius):
    """Camera fixa, deasupra si in fata sistemului, orientata spre Soare.

    Pozitia se calculeaza din raza celei mai indepartate orbite, ca toate
    orbitele sa incapa in cadru oricum s-ar schimba scara:
        distanta = CAMERA_DISTANCE_FACTOR * raza_exterioara
        inaltime = distanta * sin(unghi), departare pe -Y = distanta * cos(unghi)
    """
    cam_data = bpy.data.cameras.new("Camera")
    cam_data.lens = 35.0
    cam_data.clip_start = 0.1
    cam_data.clip_end = 500.0
    cam = bpy.data.objects.new("Camera", cam_data)
    distance = CAMERA_DISTANCE_FACTOR * outer_radius
    elevation = math.radians(CAMERA_ELEVATION_DEG)
    cam.location = (0.0, -distance * math.cos(elevation), distance * math.sin(elevation))
    # Camera priveste de-a lungul axei -Z locale; o rotim spre origine.
    direction = Vector((0.0, 0.0, 0.0)) - cam.location
    cam.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
    collection.objects.link(cam)
    scene.camera = cam
    return cam


# =============================================================================
# Construirea scenei
# =============================================================================
def main():
    # Intai verificam datele, apoi stergem scena: la o eroare de configurare
    # fisierul utilizatorului ramane neatins.
    validate_layout()

    scene = bpy.context.scene
    clear_scene(scene)

    collection = bpy.data.collections.new("Solar_System")
    scene.collection.children.link(collection)

    setup_render(scene)
    build_world(scene)

    # --- Soarele -------------------------------------------------------------
    sun = create_sphere("Sun", SUN_RADIUS, (0.0, 0.0, 0.0),
                        make_sun_material(), collection)
    disable_shadow_casting(sun)
    animate_z_rotation(sun, loop_revs(SUN_SPIN_DAYS, SUN_MAX_SPIN_REVS))
    create_sun_light(collection)

    orbit_mat = make_orbit_material()

    # --- Planetele -----------------------------------------------------------
    # Ierarhia pentru fiecare planeta (fiecare nivel aplica o transformare,
    # iar transformarile se compun de la parinte la copil):
    #
    #   <nume>_Pivot   in origine, se roteste de N ori      -> orbita
    #     <nume>_Anchor  la distanta d, se roteste de -N ori -> anuleaza rotatia
    #       <nume>       inclinata pe X, se roteste pe Z     -> rotatia proprie
    #       Moon_Pivot   (doar la Pamant) orbita Lunii
    #
    # De ce ancora? Matricea pivotului este R(t), iar ancora adauga T(d)*R(-t).
    # Produsul R(t) * T(d) * R(-t) este o translatie pura: ancora se plimba pe
    # cerc dar NU se roteste. Fara ea, axa inclinata a Pamantului s-ar invarti
    # odata cu orbita; in realitate axa ramane fixa in spatiu (de aceea exista
    # anotimpuri: emisfera nordica e inclinata spre Soare vara si opus iarna).
    for spec in PLANETS:
        name = spec["name"]
        distance = scene_distance(spec["au"])
        orbit_revs = loop_revs(spec["orbit_days"], MAX_ORBIT_REVS)

        pivot = create_empty(name + "_Pivot", (0.0, 0.0, 0.0), None, collection)
        anchor = create_empty(name + "_Anchor", (distance, 0.0, 0.0), pivot,
                              collection, size=0.25)

        material = make_rocky_material(name + "_Mat", spec)
        planet = create_sphere(name, scene_radius(spec["radius"]), (0.0, 0.0, 0.0),
                               material, collection, parent=anchor)
        set_axial_tilt(planet, spec["tilt_deg"])

        create_orbit_ring(name + "_Orbit", distance, orbit_mat, collection)

        animate_z_rotation(pivot, orbit_revs)
        animate_z_rotation(anchor, -orbit_revs)
        animate_z_rotation(planet, loop_revs(spec["spin_days"], MAX_SPIN_REVS))

        # --- Luna (se roteste in jurul Pamantului) ----------------------------
        # Pivotul Lunii este copilul ancorei (nu al planetei), deci orbita
        # Lunii nu este inclinata odata cu axa Pamantului si nu este antrenata
        # de rotatia lui zilnica.
        moon = spec.get("moon")
        if moon:
            moon_pivot = create_empty(moon["name"] + "_Pivot", (0.0, 0.0, 0.0),
                                      anchor, collection, size=0.25)
            moon_mat = make_rocky_material(moon["name"] + "_Mat", moon)
            # Luna nu primeste rotatie proprie: fiind copilul pivotului care se
            # roteste, se intoarce o data pe orbita, deci arata Pamantului mereu
            # aceeasi fata (rotatie sincrona), exact ca Luna reala.
            create_sphere(moon["name"], scene_radius(moon["radius"]),
                          (moon["distance"], 0.0, 0.0),
                          moon_mat, collection, parent=moon_pivot)
            create_orbit_ring(moon["name"] + "_Orbit", moon["distance"], orbit_mat,
                              collection, parent=anchor,
                              minor_radius=0.012, segments=96)
            animate_z_rotation(moon_pivot, loop_revs(moon["orbit_days"], MAX_ORBIT_REVS))

    # --- Camera --------------------------------------------------------------
    outer_radius = max(scene_distance(p["au"]) for p in PLANETS)
    create_camera(scene, collection, outer_radius)

    print_layout()

    scene.frame_set(FRAME_START)
    print("Sistem solar construit: cadrele %d-%d" % (FRAME_START, FRAME_END))


if __name__ == "__main__":
    main()
