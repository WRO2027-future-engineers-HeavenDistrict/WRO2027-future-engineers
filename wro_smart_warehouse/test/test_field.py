"""Checks the generated world against numbers written here by hand, not read from the config."""

import json
import math
from collections import Counter
from pathlib import Path
import xml.etree.ElementTree as ET

import numpy as np
from PIL import Image
import pytest

from wro_smart_warehouse.layout import make_layout
from wro_smart_warehouse.world import build_world, load_config, write_world

ROOT = Path(__file__).resolve().parents[1]
CFG = load_config(ROOT / 'config' / 'field.yaml')
SEEDS = range(2000)


def numbers(text):
    return [float(v) for v in text.split()]


def models(mission, seed):
    world = ET.fromstring(build_world(CFG, make_layout(mission, seed))).find('world')
    return {m.get('name'): m for m in world.findall('model')}


def position(model):
    """Model position in mm."""
    return [round(v * 1000, 3) for v in numbers(model.find('pose').text)[:3]]


def bounds(model, tag='collision', only=None):
    """World bounding box in mm of all box and cylinder parts: (min xyz, max xyz)."""
    origin, low, high = np.array(position(model)), [], []
    for part in model.iter(tag):
        if only and not part.get('name').startswith(only):
            continue
        geometry = part.find('geometry')
        if geometry.find('box') is not None:
            half = np.array(numbers(geometry.find('box/size').text)) * 500
        elif geometry.find('cylinder') is not None:
            r = float(geometry.find('cylinder/radius').text) * 1000
            half = np.array([r, r, float(geometry.find('cylinder/length').text) * 500])
        else:
            continue
        centre = origin + np.array(numbers(part.find('pose').text)[:3]) * 1000
        low.append(centre - half)
        high.append(centre + half)
    return np.min(low, axis=0), np.max(high, axis=0)


def assert_bounds(model, low, high, **kwargs):
    actual = bounds(model, **kwargs)
    assert actual[0] == pytest.approx(low, abs=0.01)
    assert actual[1] == pytest.approx(high, abs=0.01)


# ------------------------------------------------------------------ dimensions

def test_walls():
    walls = models(1, 1)['walls']
    assert_bounds(walls, [-1163, -1201, 0], [-1143, 1201, 100], only='left')
    assert_bounds(walls, [1143, -1201, 0], [1163, 1201, 100], only='right')
    assert_bounds(walls, [-1143, 1181, 0], [1143, 1201, 100], only='front')
    assert_bounds(walls, [-1143, -1201, 0], [1143, -1181, 100], only='back')


def test_racks():
    m = models(1, 1)
    for row, x in enumerate((-520, 0, 520), start=1):
        rack = m[f'rack_row_{row}']
        for tag in ('collision', 'visual'):
            assert_bounds(rack, [x - 60, -781, 0], [x + 60, 179, 315], tag=tag)
        for bay, y in enumerate((14, -301, -616)):
            for level, top in enumerate((135, 225, 315)):
                assert_bounds(rack, [x - 60, y - 150, top - 15], [x + 60, y + 150, top],
                              only=f'shelf_{bay}_{level}')


def test_corridor_widths():
    m = models(1, 1)
    edges = [-1143]
    for row in (1, 2, 3):
        low, high = bounds(m[f'rack_row_{row}'])
        edges += [low[0], high[0]]
    edges.append(1143)
    gaps = [edges[i + 1] - edges[i] for i in range(0, 8, 2)]
    assert gaps == pytest.approx([563, 400, 400, 563], abs=0.01)


def test_workbench():
    assert_bounds(models(1, 1)['workbench'], [-360, 1061, 0], [360, 1181, 45])


def test_boxes():
    m = models(1, 1)
    bays = {1: (-520, 14), 2: (-520, -301), 3: (-520, -616), 4: (0, 14), 5: (0, -301),
            6: (0, -616), 7: (520, 14), 8: (520, -301), 9: (520, -616)}
    for bay, (x, y) in bays.items():
        assert_bounds(m[f'shelf_box_{bay}'], [x - 50, y - 40, 225], [x + 50, y + 40, 275])
    m = models(2, 1)
    for i, x in enumerate((-240, -80, 80, 240), start=1):
        assert_bounds(m[f'bench_box_{i}'], [x - 40, 1071, 45], [x + 40, 1171, 95])


def test_box_is_hollow():
    """Nothing solid in the middle above the floor of the box, so a product fits."""
    box = models(1, 1)['shelf_box_1']
    base = position(box)[2]
    for part in box.iter('collision'):
        x, y, z = (v * 1000 for v in numbers(part.find('pose').text)[:3])
        sx, sy, sz = (v * 500 for v in numbers(part.find('geometry/box/size').text))
        above_floor = z + sz > 15.01
        assert not (above_floor and abs(x) - sx < 40 and abs(y) - sy < 30), (part.get('name'), base)


def feet_blocked(mission, name, low, high):
    """Names of collision parts of a box that enter a region, given in mm from its bottom centre."""
    box = models(mission, 1)[name]
    hits = []
    for part in box.iter('collision'):
        centre = np.array(numbers(part.find('pose').text)[:3]) * 1000
        half = np.array(numbers(part.find('geometry/box/size').text)) * 500
        if np.all(centre + half > np.array(low) + 0.01) and \
                np.all(centre - half < np.array(high) - 0.01):
            hits.append(part.get('name'))
    return hits


def test_box_feet_openings():
    """Figure 7: a gap under the whole box between the 80 mm faces, and two windows per side."""
    # On the racks the gap runs along X, so the 80 mm faces look at the corridors.
    for bay in range(1, 10):
        name = f'shelf_box_{bay}'
        low, high = bounds(models(1, 1)[name])
        assert (high - low)[:2] == pytest.approx([100, 80])
        assert feet_blocked(1, name, (-50, -27.4, 0), (50, 27.4, 12)) == []
        for x0, x1 in ((-37.5, -6.25), (6.25, 37.5)):
            assert feet_blocked(1, name, (x0, -40, 2.3), (x1, 40, 12)) == []
    # On the workbench everything is turned by 90 degrees.
    for i in range(1, 5):
        assert feet_blocked(2, f'bench_box_{i}', (-27.4, -50, 0), (27.4, 50, 12)) == []
        for y0, y1 in ((-37.5, -6.25), (6.25, 37.5)):
            assert feet_blocked(2, f'bench_box_{i}', (-40, y0, 2.3), (40, y1, 12)) == []
    # The openings are exactly this large: one step further there is material.
    assert feet_blocked(1, 'shelf_box_1', (-50, -28, 0), (50, 28, 12))
    assert feet_blocked(1, 'shelf_box_1', (6, 30, 3), (37, 40, 12))
    assert feet_blocked(1, 'shelf_box_1', (7, 30, 2), (37, 40, 12))
    assert feet_blocked(1, 'shelf_box_1', (-50, -27, 0), (50, 27, 12.5))


def test_box_visual_equals_collision():
    for part in ('shelf_box_1',):
        box = models(1, 1)[part]
        shapes = [[(p.find('pose').text, p.find('geometry/box/size').text) for p in box.iter(tag)]
                  for tag in ('visual', 'collision')]
        assert shapes[0] == shapes[1] and len(shapes[0]) == 13


def test_cones():
    x_of = {1: -780, 2: -260, 3: 260, 4: 780}
    m = {**models(1, 1), **models(1, 2), **models(1, 3), **models(1, 4), **models(1, 5)}
    cones = {k: v for k, v in m.items() if k.startswith('cone_')}
    assert len(cones) == 8  # these seeds cover both corridor pairs
    for name, model in cones.items():
        _, corridor, spot = name.split('_')
        x, y = x_of[int(corridor)], {1: 136, 2: -738}[int(spot)]
        assert_bounds(model, [x - 42.5, y - 42.5, 0], [x + 42.5, y + 42.5, 120])


def test_masses_and_inertia():
    expected = {'cone': 47, 'shelf_box': 63, 'bench_box': 63}
    products = {'cylinder': 13, 'pyramid': 8, 'block': 16}
    seen = set()
    for seed in range(10):
        kinds = make_layout(2, seed)['bench_products']
        for name, model in models(2, seed).items():
            inertial = model.find('link/inertial')
            if inertial is None:
                assert model.find('static').text == 'true', name
                continue
            key = name.rstrip('0123456789_')
            mass = products[kinds[int(name[-1]) - 1]] if key == 'product' else expected[key]
            assert float(inertial.find('mass').text) * 1000 == pytest.approx(mass)
            i = [float(inertial.find(f'inertia/{a}').text) for a in ('ixx', 'iyy', 'izz')]
            assert min(i) > 0 and 2 * max(i) < sum(i), name  # physically possible
            seen.add(key)
    assert seen == {'cone', 'shelf_box', 'bench_box', 'product'}


def test_cards():
    """Area positions, dot counts, and that the patterns are the right way up."""
    areas = {1: -926, 2: -768, 3: -609, 4: 609, 5: 768}
    seen = {}
    for seed in range(30):
        m = models(1, seed)
        assert 'card_6' not in m
        for area, number in make_layout(1, seed)['cards'].items():
            low, high = bounds(m[f'card_{area}'], tag='visual', only='paper')
            assert (low[:2] + high[:2]) / 2 == pytest.approx([areas[area], 1048])
            assert (high - low)[:2] == pytest.approx([80, 120])
            dots = [numbers(v.find('pose').text)[:2] for v in m[f'card_{area}'].iter('visual')
                    if v.get('name').startswith('dot')]
            assert len(dots) == number
            seen[number] = {(int(np.sign(x)), int(np.sign(y))) for x, y in dots}
    assert set(seen) == set(range(1, 10))
    assert seen[2] == {(1, 1), (-1, -1)}  # top right, bottom left
    assert seen[6] == {(x, y) for x in (-1, 1) for y in (-1, 0, 1)}
    assert seen[8] == seen[6] | {(0, 1), (0, -1)}


# ------------------------------------------------------------------------- mat

def test_mat_texture_matches_field():
    """Printed features must lie where the config says. Tolerance 8 mm."""
    image = np.asarray(Image.open(ROOT / 'media' / 'warehouse_mat.png').convert('RGB')).astype(int)
    height, width, _ = image.shape
    assert max(height, width) <= 4096
    scale = height / 2362
    assert width / 2286 == pytest.approx(scale, rel=1e-3)

    def patch(x, y, half):
        col, row, r = (x + 1143) * scale, (1181 - y) * scale, half * scale
        return image[int(row - r):int(row + r), int(col - r):int(col + r)]

    def centre(mask, x, y, half):
        rows, cols = np.nonzero(mask)
        assert len(rows) > 50
        return (x - half + (cols.min() + cols.max()) / 2 / scale,
                y + half - (rows.min() + rows.max()) / 2 / scale)

    for x in (-1001, 1001):  # yellow charging stations
        p = patch(x, 731, 80)
        yellow = (p[..., 0] > 230) & (p[..., 1] > 190) & (p[..., 2] < 60)
        # Two yellow pads: compare only their common centre.
        assert centre(yellow, x, 731, 80) == pytest.approx((x, 731), abs=8)
    for x in CFG['cone']['corridor_x']:  # red corner marks
        for y in CFG['cone']['spot_y']:
            p = patch(x, y, 60)
            red = (p[..., 0] - p[..., 1] > 50) & (p[..., 0] - p[..., 2] > 40)
            assert centre(red, x, y, 60) == pytest.approx((x, y), abs=8)
    for x in CFG['racks']['row_x']:  # black foot marks
        for y in CFG['racks']['frame_y']:
            p = patch(x, y, 80)
            assert centre(p.max(axis=2) < 60, x, y, 80) == pytest.approx((x, y), abs=8)


# --------------------------------------------------------------------- layouts

@pytest.mark.parametrize('mission', [1, 2])
def test_same_seed_same_world(mission):
    for seed in range(50):
        assert build_world(CFG, make_layout(mission, seed)) == \
            build_world(CFG, make_layout(mission, seed))


@pytest.mark.parametrize('mission', [1, 2])
def test_common_rules(mission):
    layouts = [make_layout(mission, s) for s in SEEDS]
    assert {tuple(x['blocked_corridors']) for x in layouts} == {(1, 3), (2, 4)}
    assert {x['start_station'] for x in layouts} == {'left', 'right'}


def test_mission_1_rules():
    seen = set()
    for seed in SEEDS:
        layout = make_layout(1, seed)
        assert layout['shelf_boxes'] == list(range(1, 10))
        assert list(layout['cards']) == [1, 2, 3, 4, 5]
        values = list(layout['cards'].values())
        assert len(set(values)) == 5 and set(values) <= set(range(1, 10))
        assert layout['bench_products'] == []
        seen.update(layout['cards'].items())
    assert len(seen) == 45  # every number turns up in every area


def test_mission_2_rules():
    seen = set()
    for seed in SEEDS:
        layout = make_layout(2, seed)
        assert [(b - 1) // 3 for b in layout['shelf_boxes']] == [0, 1, 2]
        assert len(layout['bench_products']) == 4
        assert max(Counter(layout['bench_products']).values()) <= 2
        assert layout['cards'] == {}
        seen.update(layout['shelf_boxes'])
    assert seen == set(range(1, 10))


@pytest.mark.parametrize('mission, movable, cards', [(1, 13, 5), (2, 15, 0)])
def test_world_matches_answer_key(tmp_path, mission, movable, cards):
    for seed in range(100):
        world = write_world(CFG, make_layout(mission, seed), tmp_path)
        key = json.loads((tmp_path / 'answer_key.json').read_text())
        found = {m.get('name'): m for m in ET.parse(world).getroot().iter('model')}
        assert sum(m.find('static').text == 'false' for m in found.values()) == movable
        assert sum(n.startswith('card_') for n in found) == cards
        assert {int(n[-1]) for n in found if n.startswith('shelf_box_')} == set(key['shelf_boxes'])
        assert {int(n.split('_')[1]) for n in found if n.startswith('cone_')} == \
            set(key['blocked_corridors'])
        for mesh in ET.parse(world).getroot().iter('uri'):
            assert (tmp_path / mesh.text).is_file()


def test_bad_arguments():
    for mission, seed in ((3, 1), (1, -1)):
        with pytest.raises(ValueError):
            make_layout(mission, seed)


def test_cone_profile():
    """Bands from the tip: 30 orange, 15 white, 20 orange, 15 white, rest orange."""
    from wro_smart_warehouse.world import cone_bands
    bands = cone_bands(CFG)
    assert [b[1] for b in bands] == [30, 15, 20, 15, 35]  # plus the 5 mm base plate
    assert [b[4] for b in bands] == ['#FFBD3B', '#FFFFFF'] * 2 + ['#FFBD3B']
    assert math.isclose(bands[0][0] + 30, 120)
