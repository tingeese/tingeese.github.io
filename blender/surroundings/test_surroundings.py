"""Tests of the surroundings (#33, #80), built on their own without the aircraft, and of their fades.

    blender -b --factory-startup --python-exit-code 1 --python blender/surroundings/test_surroundings.py

Each test prints 'ok <name>' as it passes; a failing test prints its traceback and the run exits 1
(skin.testing.run()). The camera path is checked against the surroundings on every full build of
aircraft.py (check.camera_clear()), not here.
"""

import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))  # blender/, where aircraft.py is

import bpy  # noqa: E402
from mathutils import Vector  # noqa: E402

import aircraft  # noqa: E402
import surroundings  # noqa: E402
from surroundings import apron, check, hangar, runway, workshop  # noqa: E402
from skin.testing import run  # noqa: E402

PLACES = {}


def built():
    if not PLACES:
        aircraft.reset(320, 1)
        PLACES.update(surroundings.build())
    return PLACES


def test_every_place_builds():
    places = built()
    assert set(places) == set(surroundings.PARTS)
    for name, place in places.items():
        assert place.objects, name
        assert place.inside is not None, name


def test_every_material_fades():
    """Every material of a place has its 'shown' node, so the whole place fades."""
    for name, place in built().items():
        for o in place.objects:
            if o.type != 'MESH':
                continue
            for slot in o.material_slots:
                assert 'shown' in slot.material.node_tree.nodes, f'{name}: {o.name} {slot.material.name}'


def test_no_material_shared_between_places():
    seen = {}
    for name, place in built().items():
        for o in place.objects:
            for slot in getattr(o, 'material_slots', []):
                assert seen.setdefault(slot.material.name, name) == name, slot.material.name


def test_the_address():
    """The painted address is 150 m down the runway, across it, its image loaded, stretched so it
    reads in its own proportions from the takeoff's resting camera."""
    built()
    msg = bpy.data.objects['message']
    lo, hi = check.bounds(msg)
    plate = runway.address_plate()
    assert plate['text'] == 'HELLO@TINGEESE.DEV'
    assert math.isclose(hi.x - lo.x, plate['w'], abs_tol=1e-4)
    assert math.isclose((hi.y - lo.y) * math.sin(runway.REST_ANGLE), plate['h'], abs_tol=1e-4)
    assert math.isclose((lo.y + hi.y) / 2, aircraft.MESSAGE_Y, abs_tol=1e-4)
    assert hi.x - lo.x < runway.WIDTH - 2.0, 'a margin of concrete either side'
    assert 0 < lo.z < 0.01, 'just above the concrete'
    images = [n.image for n in msg.active_material.node_tree.nodes if n.type == 'TEX_IMAGE']
    assert images and images[0].size[0] == 4096


def test_columns_clear_of_the_wing():
    """The workshop's columns stand outside the wing's tips and inside the walls."""
    assert 11.9 + 2.0 < workshop.COLUMN_X < workshop.HALF_W - 2.0


def test_the_aircraft_fits():
    """The span (23.72 m) and the length (15.32 m) fit inside the workshop and the hangar, and the
    hangar's doorway, with room to walk round, though at E the aircraft stands outside it."""
    for mod in (workshop, hangar):
        assert 2 * mod.HALF_W > 23.72 + 10, mod.__name__
        assert mod.Y1 - mod.Y0 > 15.32 + 10, mod.__name__
    assert 2 * (hangar.HALF_W - hangar.DOOR_STACK) > 23.72 + 4


def test_inside():
    assert check.inside(workshop.INSIDE, Vector((-9.0, 3.4, 2.6)))  # camera D
    assert not check.inside(workshop.INSIDE, Vector((-9.0, 3.4, 8.0)))  # above the girders
    assert check.inside(apron.INSIDE, Vector((0.0, 18.9, 2.55)))  # camera E
    assert check.inside(apron.INSIDE, Vector((-20.0, -2.0, 18.0)))  # climbing from E to F, beside the aircraft
    assert not check.inside(apron.INSIDE, Vector((0.0, 18.9, 0.1)))  # in the apron
    y = (hangar.Y0 + hangar.Y1) / 2
    assert check.inside(apron.INSIDE, Vector((0.0, y, 5.0)))  # in the hangar
    assert not check.inside(apron.INSIDE, Vector((0.0, y, 17.5)))  # in its roof
    assert not check.inside(apron.INSIDE, Vector((33.9, y, 9.0)))  # by the springing
    assert not check.inside(apron.INSIDE, Vector((hangar.HALF_W, y, 4.0)))  # in a side wall
    assert check.inside(apron.INSIDE, Vector((0.0, y, hangar.CROWN + 2.0)))  # over the roof
    assert not check.inside(apron.INSIDE, Vector((0.0, hangar.Y1, hangar.DOOR_TOP + 1.0)))  # in the door girder
    assert check.inside(runway.INSIDE, Vector((0.0, -26.0, 36.0)))  # camera F


def test_the_hangar_is_behind_the_aircraft():
    """At E the aircraft stands on the apron, clear of the hangar (#80): the hangar's open north end
    faces the tail across the apron, which runs from the doors out past camera E, and the hangar's
    shadow ends short of the tail."""
    tail = -11.0  # the tail's aft end, measured from a full build of aircraft.py (-10.96)
    assert hangar.Y1 < tail - 15.0, 'room behind the tail'
    assert apron.Y_FAR > 18.9 + 20.0, 'apron under camera E and well beyond'
    assert apron.HALF_W > hangar.HALF_W
    # The shadow of the gable's crown, cast north by the sun.
    s = surroundings.TO_SUN
    reach = hangar.CROWN * -s.y / s.z
    assert hangar.Y1 + reach < tail, f"the hangar's shadow reaches {hangar.Y1 + reach:.1f}"


def test_fades():
    """A place's 'shown' rises from 0 to 1 over its fade in, holds, and falls back over its fade out;
    one fading out and the next fading in add up to 1 at every frame of the cross-fade."""
    a, b = (10, 21, 40, 51), (40, 51, 80, 91)
    vals = [surroundings.shown_at(a, f) for f in range(1, 100)]
    assert vals[:9] == [0.0] * 9 and vals[-1] == 0.0
    assert all(0 < surroundings.shown_at(a, f) < 1 for f in range(10, 22))
    assert all(surroundings.shown_at(a, f) == 1.0 for f in range(22, 40))
    for f in range(40, 52):
        assert math.isclose(surroundings.shown_at(a, f) + surroundings.shown_at(b, f), 1.0, abs_tol=1e-9)
    assert surroundings.shown_at((5, 9, None, None), 500) == 1.0


def test_the_sun():
    """The sun is 38 degrees up, from the south-west quarter, so on the runway the aircraft's shadow
    falls ahead of it (+Y) and to its right (+X)."""
    s = surroundings.TO_SUN
    assert math.isclose(s.length, 1.0, abs_tol=1e-6)  # mathutils is single precision
    assert math.isclose(math.degrees(math.asin(s.z)), 38.0, abs_tol=1e-4)
    assert s.x < 0 and s.y < 0
    shine = surroundings.sun_rotation().to_quaternion() @ Vector((0, 0, -1))
    assert (shine + s).length < 1e-5


def test_the_sky():
    """The sky is Blender's multiple-scattering one, without its own sun disc, at the sun lamp's elevation."""
    aircraft.reset(320, 1)
    surroundings.sky(bpy.context.scene.world)
    texes = [n for n in bpy.context.scene.world.node_tree.nodes if n.bl_idname == 'ShaderNodeTexSky']
    assert len(texes) == 1
    tex = texes[0]
    assert tex.sky_type == 'MULTIPLE_SCATTERING', tex.sky_type
    assert tex.sun_disc is False
    assert math.isclose(tex.sun_elevation, surroundings.SUN_ELEVATION, abs_tol=1e-6)  # single precision


if __name__ == '__main__':
    run([test_every_place_builds, test_every_material_fades, test_no_material_shared_between_places,
         test_the_address, test_columns_clear_of_the_wing, test_the_aircraft_fits, test_inside,
         test_the_hangar_is_behind_the_aircraft, test_fades,
         test_the_sun, test_the_sky])
