"""Test automat pentru solar_system.py (ruleaza fara interfata Blender).

Foloseste modulul `bpy` (Blender ca biblioteca Python):
    pip install bpy==5.3.0          # necesita Python 3.13
    python SistemSolarBlender/tests/test_scena.py

Verifica:
    1. scriptul ruleaza de doua ori la rand fara erori si fara resturi
       (un singur world, acelasi numar de obiecte);
    2. bucla este perfecta: la cadrul FRAME_END + 1 toate obiectele sunt
       exact in pozitia de la cadrul FRAME_START;
    3. niciun corp ceresc nu intra in altul, in niciun cadru.
Codul de iesire este 0 la succes si diferit de 0 la eroare (pentru CI).
"""
import os
import runpy
import sys

import bpy

SCRIPT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "solar_system.py")


def run_script():
    runpy.run_path(SCRIPT, run_name="__main__")
    return len(bpy.data.objects)


def check_rerun():
    first = run_script()
    second = run_script()
    worlds = [w.name for w in bpy.data.worlds]
    assert first == second, "numarul de obiecte difera intre rulari: %d vs %d" % (first, second)
    assert len(worlds) == 1, "world-uri ramase de la rularea anterioara: %s" % worlds
    print("[ok] rulare repetata: %d obiecte, world-uri: %s" % (second, worlds))


def world_matrices(scene, frame):
    scene.frame_set(frame)
    return {o.name: o.matrix_world.copy() for o in bpy.data.objects}


def check_loop(scene):
    start = world_matrices(scene, scene.frame_start)
    end = world_matrices(scene, scene.frame_end + 1)
    worst = max(
        abs(start[name][r][c] - end[name][r][c])
        for name in start for r in range(4) for c in range(4)
    )
    assert worst < 1e-4, "bucla nu se inchide: diferenta maxima %.2e" % worst
    print("[ok] bucla perfecta: diferenta maxima %.2e" % worst)


def check_no_collisions(scene):
    bodies = [o for o in bpy.data.objects
              if o.type == "MESH" and not o.name.endswith("_Orbit")]
    min_gap = float("inf")
    for frame in range(scene.frame_start, scene.frame_end + 1):
        scene.frame_set(frame)
        for i, a in enumerate(bodies):
            for b in bodies[i + 1:]:
                distance = (a.matrix_world.translation - b.matrix_world.translation).length
                gap = distance - max(a.dimensions) / 2 - max(b.dimensions) / 2
                min_gap = min(min_gap, gap)
    assert min_gap > 0, "doua corpuri se intersecteaza (distanta %.3f)" % min_gap
    print("[ok] fara coliziuni: distanta minima intre suprafete %.3f" % min_gap)


def main():
    check_rerun()
    scene = bpy.context.scene
    check_loop(scene)
    check_no_collisions(scene)
    print("Toate verificarile au trecut.")


if __name__ == "__main__":
    try:
        main()
    except AssertionError as error:
        print("[EROARE] %s" % error)
        sys.exit(1)
