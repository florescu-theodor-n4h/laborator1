import math

import bpy
from mathutils import Vector

# =============================================================================
# Configuration
# =============================================================================
FRAME_START = 1
FRAME_END = 250
LOOP_END_KEY = FRAME_END + 1  # key one frame past the end so the loop is seamless

SUN_RADIUS = 2.0

# Orbit/spin counts are integers so every animation loops perfectly over 250 frames.
PLANETS = [
    {
        "name": "Mercury", "radius": 0.35, "distance": 5.0,
        "orbit_revs": 6, "spin_revs": 3,
        "stops": [(0.30, (0.16, 0.15, 0.14, 1.0)), (0.70, (0.58, 0.54, 0.50, 1.0))],
        "scale": 8.0, "detail": 8.0, "distortion": 0.0, "bump": 0.6, "roughness": 0.9,
    },
    {
        "name": "Venus", "radius": 0.60, "distance": 7.5,
        "orbit_revs": 4, "spin_revs": 1,
        "stops": [(0.25, (0.55, 0.33, 0.10, 1.0)), (0.75, (0.95, 0.78, 0.42, 1.0))],
        "scale": 4.0, "detail": 5.0, "distortion": 2.5, "bump": 0.1, "roughness": 0.6,
    },
    {
        "name": "Earth", "radius": 0.65, "distance": 10.5,
        "orbit_revs": 2, "spin_revs": 6,
        "stops": [
            (0.00, (0.01, 0.05, 0.25, 1.0)),
            (0.48, (0.02, 0.18, 0.60, 1.0)),
            (0.52, (0.08, 0.45, 0.12, 1.0)),
            (0.72, (0.25, 0.32, 0.10, 1.0)),
            (1.00, (0.85, 0.90, 0.95, 1.0)),
        ],
        "scale": 3.0, "detail": 6.0, "distortion": 0.3, "bump": 0.15, "roughness": 0.45,
        "moon": {
            "name": "Moon", "radius": 0.18, "distance": 1.4,
            "orbit_revs": 10, "spin_revs": 0,
            "stops": [(0.30, (0.20, 0.20, 0.20, 1.0)), (0.70, (0.65, 0.65, 0.63, 1.0))],
            "scale": 10.0, "detail": 8.0, "distortion": 0.0, "bump": 0.5, "roughness": 0.95,
        },
    },
    {
        "name": "Mars", "radius": 0.45, "distance": 14.0,
        "orbit_revs": 1, "spin_revs": 5,
        "stops": [(0.30, (0.30, 0.06, 0.02, 1.0)), (0.70, (0.80, 0.28, 0.08, 1.0))],
        "scale": 6.0, "detail": 8.0, "distortion": 0.2, "bump": 0.5, "roughness": 0.85,
    },
]


# =============================================================================
# Helpers
# =============================================================================
def clear_scene():
    """Remove every object and orphaned data block from the file."""
    try:
        if bpy.context.object is not None and bpy.context.object.mode != "OBJECT":
            bpy.ops.object.mode_set(mode="OBJECT")
    except Exception:
        pass

    for obj in list(bpy.data.objects):
        bpy.data.objects.remove(obj, do_unlink=True)

    for coll in list(bpy.data.collections):
        bpy.data.collections.remove(coll)

    for datablocks in (
        bpy.data.meshes, bpy.data.materials, bpy.data.cameras,
        bpy.data.lights, bpy.data.curves, bpy.data.actions,
    ):
        for block in list(datablocks):
            if block.users == 0:
                datablocks.remove(block)


def move_to_collection(obj, collection):
    for c in list(obj.users_collection):
        c.objects.unlink(obj)
    collection.objects.link(obj)


def shade_smooth(obj):
    mesh = obj.data
    mesh.polygons.foreach_set("use_smooth", [True] * len(mesh.polygons))
    mesh.update()


def disable_shadow_casting(obj):
    try:
        obj.visible_shadow = False
    except AttributeError:
        pass


def configure_ramp(ramp_node, stops, interpolation="LINEAR"):
    """Fill a ColorRamp node with (position, rgba) stops sorted by position."""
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
    """Yield all F-Curves of an action (works with legacy and layered actions)."""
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
    """Make every keyframe of the object's action LINEAR."""
    anim = obj.animation_data
    if anim is None or anim.action is None:
        return
    for fc in iter_fcurves(anim.action):
        for kp in fc.keyframe_points:
            kp.interpolation = "LINEAR"
        fc.extrapolation = "LINEAR"
        fc.update()


def animate_z_rotation(obj, revolutions):
    """Keyframe a constant-speed rotation around Z (linear interpolation)."""
    if revolutions == 0:
        return
    obj.rotation_mode = "XYZ"
    obj.rotation_euler[2] = 0.0
    obj.keyframe_insert(data_path="rotation_euler", index=2, frame=FRAME_START)
    obj.rotation_euler[2] = math.tau * revolutions
    obj.keyframe_insert(data_path="rotation_euler", index=2, frame=LOOP_END_KEY)
    force_linear(obj)
    obj.rotation_euler[2] = 0.0


def create_empty(name, location, parent, collection, size=0.4):
    empty = bpy.data.objects.new(name, None)
    empty.empty_display_type = "PLAIN_AXES"
    empty.empty_display_size = size
    empty.location = location
    collection.objects.link(empty)
    if parent is not None:
        empty.parent = parent
    return empty


def create_sphere(name, radius, location, material, collection, parent=None):
    bpy.ops.mesh.primitive_uv_sphere_add(
        segments=64, ring_count=32, radius=radius, location=location
    )
    obj = bpy.context.active_object
    obj.name = name
    obj.data.name = name + "_Mesh"
    obj.data.materials.append(material)
    shade_smooth(obj)
    move_to_collection(obj, collection)
    if parent is not None:
        obj.parent = parent
    return obj


def create_orbit_ring(name, radius, material, collection, parent=None,
                      minor_radius=0.03, segments=180):
    bpy.ops.mesh.primitive_torus_add(
        major_segments=segments, minor_segments=8,
        major_radius=radius, minor_radius=minor_radius,
        location=(0.0, 0.0, 0.0),
    )
    ring = bpy.context.active_object
    ring.name = name
    ring.data.name = name + "_Mesh"
    ring.data.materials.append(material)
    move_to_collection(ring, collection)
    disable_shadow_casting(ring)
    if parent is not None:
        ring.parent = parent
    return ring


# =============================================================================
# Materials
# =============================================================================
def make_sun_material():
    mat = bpy.data.materials.new("Sun_Emission")
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    emit = nt.nodes.new("ShaderNodeEmission")
    coord = nt.nodes.new("ShaderNodeTexCoord")
    noise = nt.nodes.new("ShaderNodeTexNoise")
    ramp = nt.nodes.new("ShaderNodeValToRGB")

    coord.location = (-800, 0)
    noise.location = (-600, 0)
    ramp.location = (-350, 0)
    emit.location = (-100, 0)
    out.location = (150, 0)

    noise.noise_dimensions = "3D"
    noise.inputs["Scale"].default_value = 5.0
    noise.inputs["Detail"].default_value = 8.0
    noise.inputs["Roughness"].default_value = 0.6
    configure_ramp(ramp, [
        (0.25, (1.00, 0.35, 0.02, 1.0)),   # orange
        (0.75, (1.00, 0.75, 0.10, 1.0)),   # yellow
    ])
    emit.inputs["Strength"].default_value = 10.0

    nt.links.new(coord.outputs["Generated"], noise.inputs["Vector"])
    nt.links.new(noise.outputs["Fac"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], emit.inputs["Color"])
    nt.links.new(emit.outputs["Emission"], out.inputs["Surface"])
    return mat


def make_rocky_material(name, stops, scale, detail, distortion, bump, roughness):
    """Simple procedural Principled BSDF: noise -> ColorRamp (+ bump)."""
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    coord = nt.nodes.new("ShaderNodeTexCoord")
    noise = nt.nodes.new("ShaderNodeTexNoise")
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    bump_node = nt.nodes.new("ShaderNodeBump")

    coord.location = (-900, 0)
    noise.location = (-700, 0)
    ramp.location = (-450, 150)
    bump_node.location = (-450, -150)
    bsdf.location = (-150, 0)
    out.location = (150, 0)

    noise.noise_dimensions = "3D"
    noise.inputs["Scale"].default_value = scale
    noise.inputs["Detail"].default_value = detail
    noise.inputs["Roughness"].default_value = 0.55
    noise.inputs["Distortion"].default_value = distortion

    configure_ramp(ramp, stops)

    bump_node.inputs["Strength"].default_value = bump
    bump_node.inputs["Distance"].default_value = 0.05
    bsdf.inputs["Roughness"].default_value = roughness

    nt.links.new(coord.outputs["Generated"], noise.inputs["Vector"])
    nt.links.new(noise.outputs["Fac"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], bsdf.inputs["Base Color"])
    nt.links.new(noise.outputs["Fac"], bump_node.inputs["Height"])
    nt.links.new(bump_node.outputs["Normal"], bsdf.inputs["Normal"])
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def make_orbit_material():
    mat = bpy.data.materials.new("Orbit_Ring_Mat")
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    emit = nt.nodes.new("ShaderNodeEmission")
    emit.inputs["Color"].default_value = (0.35, 0.55, 1.0, 1.0)
    emit.inputs["Strength"].default_value = 1.0
    emit.location = (-200, 0)
    nt.links.new(emit.outputs["Emission"], out.inputs["Surface"])
    return mat


# =============================================================================
# World, lighting, camera, render settings
# =============================================================================
def build_world(scene):
    world = bpy.data.worlds.new("Starfield_World")
    world.use_nodes = True
    nt = world.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputWorld")
    bg = nt.nodes.new("ShaderNodeBackground")
    coord = nt.nodes.new("ShaderNodeTexCoord")
    noise = nt.nodes.new("ShaderNodeTexNoise")
    ramp = nt.nodes.new("ShaderNodeValToRGB")

    coord.location = (-900, 0)
    noise.location = (-700, 0)
    ramp.location = (-450, 0)
    bg.location = (-150, 0)
    out.location = (100, 0)

    noise.noise_dimensions = "3D"
    noise.inputs["Scale"].default_value = 400.0
    noise.inputs["Detail"].default_value = 1.0
    noise.inputs["Roughness"].default_value = 0.5

    # Black everywhere except for the tiny peaks of the noise, which become stars.
    configure_ramp(ramp, [
        (0.00, (0.0, 0.0, 0.0, 1.0)),
        (0.68, (0.0, 0.0, 0.0, 1.0)),
        (0.74, (1.0, 1.0, 1.0, 1.0)),
    ])

    bg.inputs["Color"].default_value = (0.0, 0.0, 0.0, 1.0)
    bg.inputs["Strength"].default_value = 3.0

    nt.links.new(coord.outputs["Generated"], noise.inputs["Vector"])
    nt.links.new(noise.outputs["Fac"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], bg.inputs["Color"])
    nt.links.new(bg.outputs["Background"], out.inputs["Surface"])

    scene.world = world


def setup_render(scene):
    for engine in ("BLENDER_EEVEE_NEXT", "BLENDER_EEVEE", "CYCLES"):
        try:
            scene.render.engine = engine
            break
        except TypeError:
            continue

    eevee = scene.eevee
    if hasattr(eevee, "use_bloom"):  # Blender 4.0 / 4.1 only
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
    light_data = bpy.data.lights.new("Sun_Light", type="POINT")
    light_data.energy = 8000.0
    light_data.color = (1.0, 0.85, 0.6)
    light_data.shadow_soft_size = 0.5
    light = bpy.data.objects.new("Sun_Light", light_data)
    light.location = (0.0, 0.0, 0.0)
    collection.objects.link(light)
    return light


def create_camera(scene, collection):
    cam_data = bpy.data.cameras.new("Camera")
    cam_data.lens = 35.0
    cam_data.clip_start = 0.1
    cam_data.clip_end = 500.0
    cam = bpy.data.objects.new("Camera", cam_data)
    cam.location = (0.0, -34.0, 28.0)
    direction = Vector((0.0, 0.0, 0.0)) - cam.location
    cam.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
    collection.objects.link(cam)
    scene.camera = cam
    return cam


# =============================================================================
# Main build
# =============================================================================
def main():
    scene = bpy.context.scene
    clear_scene()

    collection = bpy.data.collections.new("Solar_System")
    scene.collection.children.link(collection)

    setup_render(scene)
    build_world(scene)

    # Keyframes are created as LINEAR from the start (also enforced afterwards).
    edit_prefs = bpy.context.preferences.edit
    previous_interp = edit_prefs.keyframe_new_interpolation_type
    try:
        edit_prefs.keyframe_new_interpolation_type = "LINEAR"
    except Exception:
        pass

    # --- Sun ---------------------------------------------------------------
    sun = create_sphere("Sun", SUN_RADIUS, (0.0, 0.0, 0.0),
                        make_sun_material(), collection)
    disable_shadow_casting(sun)
    animate_z_rotation(sun, 1)
    create_sun_light(collection)

    orbit_mat = make_orbit_material()

    # --- Planets -------------------------------------------------------------
    for spec in PLANETS:
        name = spec["name"]
        distance = spec["distance"]

        # Pivot empty at the origin: rotating it makes the planet orbit the Sun.
        pivot = create_empty(name + "_Pivot", (0.0, 0.0, 0.0), None, collection)

        material = make_rocky_material(
            name + "_Mat", spec["stops"], spec["scale"], spec["detail"],
            spec["distortion"], spec["bump"], spec["roughness"],
        )
        planet = create_sphere(name, spec["radius"], (distance, 0.0, 0.0),
                               material, collection, parent=pivot)

        create_orbit_ring(name + "_Orbit", distance, orbit_mat, collection)

        animate_z_rotation(pivot, spec["orbit_revs"])
        animate_z_rotation(planet, spec["spin_revs"])

        # --- Moon (orbits Earth) ----------------------------------------------
        moon = spec.get("moon")
        if moon:
            moon_pivot = create_empty(moon["name"] + "_Pivot", (distance, 0.0, 0.0),
                                      pivot, collection, size=0.25)
            moon_mat = make_rocky_material(
                moon["name"] + "_Mat", moon["stops"], moon["scale"], moon["detail"],
                moon["distortion"], moon["bump"], moon["roughness"],
            )
            create_sphere(moon["name"], moon["radius"], (moon["distance"], 0.0, 0.0),
                          moon_mat, collection, parent=moon_pivot)
            create_orbit_ring(moon["name"] + "_Orbit", moon["distance"], orbit_mat,
                              collection, parent=moon_pivot,
                              minor_radius=0.012, segments=96)
            animate_z_rotation(moon_pivot, moon["orbit_revs"])

    try:
        edit_prefs.keyframe_new_interpolation_type = previous_interp
    except Exception:
        pass

    # --- Camera ------------------------------------------------------------------
    create_camera(scene, collection)

    scene.frame_set(FRAME_START)
    print("Solar system built: frames %d-%d" % (FRAME_START, FRAME_END))


if __name__ == "__main__":
    main()
