"""Turn field.yaml plus a layout into a Gazebo world.

All numbers in this file are millimetres and grams, exactly as in field.yaml.
They are converted to metres and kilograms only when the SDF text is written.
"""

import json
import math
from pathlib import Path

import yaml

from wro_smart_warehouse import meshes

WORLD_NAME = 'smart_warehouse'
MAT_TEXTURE = 'model://wro_smart_warehouse/media/warehouse_mat.png'

# Dot patterns on an upright card, as (column, row): column -1 left .. +1 right,
# row -1 bottom .. +1 top.
_CORNERS = [(-1, 1), (1, 1), (-1, -1), (1, -1)]
_SIDES = _CORNERS + [(-1, 0), (1, 0)]
DOTS = {
    1: [(0, 0)],
    2: [(1, 1), (-1, -1)],
    3: [(1, 1), (-1, -1), (0, 0)],
    4: _CORNERS,
    5: _CORNERS + [(0, 0)],
    6: _SIDES,
    7: _SIDES + [(0, 0)],
    8: _SIDES + [(0, 1), (0, -1)],
    9: _SIDES + [(0, 1), (0, -1), (0, 0)],
}


def load_config(path):
    return yaml.safe_load(Path(path).read_text())


# ---------------------------------------------------------------- SDF snippets

def _m(*values):
    """Millimetres to a string of metres."""
    return ' '.join(f'{v / 1000:.6g}' for v in values)


def _box(x, y, z):
    return f'<box><size>{_m(x, y, z)}</size></box>'


def _cylinder(radius, length):
    return f'<cylinder><radius>{_m(radius)}</radius><length>{_m(length)}</length></cylinder>'


def _mesh(name):
    # Relative to the world file, see write_world().
    return f'<mesh><uri>meshes/{name}.obj</uri></mesh>'


def _linear(value):
    """One sRGB channel (0-255) to linear light, which is what the renderer works with."""
    v = value / 255
    return v / 12.92 if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4


def _material(color):
    # Without this conversion the hex colours look washed out in camera images.
    r, g, b = (_linear(int(color[i:i + 2], 16)) for i in (1, 3, 5))
    rgba = f'{r:.4f} {g:.4f} {b:.4f} 1'
    return (f'<material><ambient>{rgba}</ambient><diffuse>{rgba}</diffuse>'
            f'<specular>0.05 0.05 0.05 1</specular></material>')


def _visual(name, geometry, xyz, color):
    return (f'<visual name="{name}"><pose>{_m(*xyz)} 0 0 0</pose>'
            f'<geometry>{geometry}</geometry>{_material(color)}</visual>\n')


def _collision(name, geometry, xyz):
    # A visual and a collision in one link must not share a name.
    return (f'<collision name="{name}_collision"><pose>{_m(*xyz)} 0 0 0</pose>'
            f'<geometry>{geometry}</geometry><surface><friction><ode>'
            f'<mu>0.6</mu><mu2>0.6</mu2></ode></friction></surface></collision>\n')


def _solid(name, size, xyz, color):
    """A box that is both visible and solid."""
    return _visual(name, _box(*size), xyz, color) + _collision(name, _box(*size), xyz)


def _model(name, body, xyz=(0, 0, 0), inertial=None):
    """A static model, or a movable one when an inertial is given."""
    static = 'false' if inertial else 'true'
    return (f'<model name="{name}"><static>{static}</static><pose>{_m(*xyz)} 0 0 0</pose>\n'
            f'<link name="link">\n{inertial or ""}{body}</link></model>\n')


# --------------------------------------------------------------------- inertia

def _box_part(size, xyz):
    """(volume, centre, inertia per unit mass) of a box."""
    x, y, z = size
    unit = ((y * y + z * z) / 12, (x * x + z * z) / 12, (x * x + y * y) / 12)
    return x * y * z, xyz, unit


def _cylinder_part(r, h, xyz):
    side = (3 * r * r + h * h) / 12
    return math.pi * r * r * h, xyz, (side, side, r * r / 2)


def _pyramid_part(size):
    x, y, h = size
    unit = (y * y / 20 + 3 * h * h / 80, x * x / 20 + 3 * h * h / 80, (x * x + y * y) / 20)
    return x * y * h / 3, (0, 0, h / 4), unit


def _inertial(mass, parts):
    """Combine parts of one material (parallel axis theorem). All parts are symmetric in x and y."""
    volume = sum(p[0] for p in parts)
    cz = sum(v * c[2] for v, c, _ in parts) / volume
    ixx = iyy = izz = 0.0
    for v, (x, y, z), (ux, uy, uz) in parts:
        m = mass * v / volume
        dz = z - cz
        ixx += m * (ux + y * y + dz * dz)
        iyy += m * (uy + x * x + dz * dz)
        izz += m * (uz + x * x + y * y)
    to_si = 1e-9  # g mm^2 -> kg m^2
    return (f'<inertial><pose>{_m(0, 0, cz)} 0 0 0</pose><mass>{mass / 1000:.6g}</mass><inertia>'
            f'<ixx>{ixx * to_si:.6g}</ixx><iyy>{iyy * to_si:.6g}</iyy><izz>{izz * to_si:.6g}</izz>'
            f'<ixy>0</ixy><ixz>0</ixz><iyz>0</iyz></inertia></inertial>\n')


# --------------------------------------------------------------- fixed objects

def floor(cfg):
    x, y = cfg['field']['size']
    return (
        '<model name="floor"><static>true</static><link name="link">\n'
        + _collision('floor', '<plane><normal>0 0 1</normal><size>10 10</size></plane>', (0, 0, 0))
        # Grey surroundings, a little lower than the mat so that they never flicker.
        + _visual('surroundings', '<plane><normal>0 0 1</normal><size>6 6</size></plane>',
                  (0, 0, -5), '#707070')
        + f'<visual name="mat"><geometry><plane><normal>0 0 1</normal><size>{_m(x, y)}</size>'
          '</plane></geometry><material><ambient>1 1 1 1</ambient><diffuse>1 1 1 1</diffuse>'
          f'<pbr><metal><albedo_map>{MAT_TEXTURE}</albedo_map><roughness>0.9</roughness>'
          '<metalness>0</metalness></metal></pbr></material></visual>\n</link></model>\n')


def walls(cfg):
    f = cfg['field']
    x, y = f['size']
    t, h, color = f['wall_thickness'], f['wall_height'], f['wall_color']
    body = ''
    for name, sign in (('left', -1), ('right', 1)):
        body += _solid(name, (t, y + 2 * t, h), (sign * (x + t) / 2, 0, h / 2), color)
    for name, sign in (('back', -1), ('front', 1)):
        body += _solid(name, (x, t, h), (0, sign * (y + t) / 2, h / 2), color)
    return _model('walls', body)


def rack_row(cfg, row):
    r = cfg['racks']
    depth, height, bar, thick = r['depth'], r['height'], r['bar'], r['frame_thickness']
    body = ''
    # Open side frames: two legs and a bar on the floor.
    for i, y in enumerate(r['frame_y']):
        for side in (-1, 1):
            body += _solid(f'leg_{i}_{side}', (bar, thick, height),
                           (side * (depth - bar) / 2, y, height / 2), r['color'])
        body += _solid(f'foot_{i}', (depth - 2 * bar, thick, bar), (0, y, bar / 2), r['color'])
    # Shelves fill the space between neighbouring frames.
    strip, st = r['edge_strip'], r['shelf_thickness']
    for i, (y0, y1) in enumerate(zip(r['frame_y'], r['frame_y'][1:])):
        length, y = abs(y0 - y1) - thick, (y0 + y1) / 2
        for level, top in enumerate(r['shelf_top_z']):
            z, name = top - st / 2, f'shelf_{i}_{level}'
            body += _collision(name, _box(depth, length, st), (0, y, z))
            body += _visual(name, _box(depth - 2 * strip, length, st), (0, y, z), r['color'])
            for side in (-1, 1):
                body += _visual(f'{name}_edge_{side}', _box(strip, length, st),
                                (side * (depth - strip) / 2, y, z), r['edge_color'])
    return _model(f'rack_row_{row + 1}', body, (r['row_x'][row], 0, 0))


def workbench(cfg):
    w = cfg['workbench']
    x, y, h = w['size']
    top, leg = w['top_thickness'], w['leg_thickness']
    body = _solid('top', (x, y, top), (0, 0, h - top / 2), w['color'])
    for i, lx in enumerate(w['leg_x']):
        body += _solid(f'leg_{i}', (leg, y, h - top), (lx, 0, (h - top) / 2), w['color'])
    return _model('workbench', body, (*w['center'], 0))


def card(cfg, area, number):
    c, areas = cfg['cards'], cfg['order_areas']
    t = c['thickness']
    # Visual only: a robot drives over a paper card without feeling it.
    body = _visual('paper', _box(*c['size'], t), (0, 0, t / 2), '#FFFFFF')
    for i, (col, row) in enumerate(DOTS[number]):
        body += _visual(f'dot_{i}', _cylinder(c['dot_diameter'] / 2, t),
                        (col * c['dot_offset'][0], row * c['dot_offset'][1], 1.5 * t), '#000000')
    return _model(f'card_{area}', body, (areas['x'][area - 1], areas['y'], 0))


# ------------------------------------------------------------- movable objects

def bay_position(cfg, bay):
    """(x, y, z) of the shelf surface in the middle of bay 1-9."""
    r = cfg['racks']
    row, place = divmod(bay - 1, 3)
    return r['row_x'][row], r['bay_y'][place], r['shelf_top_z'][r['box_shelf']]


def storage_box(cfg, name, xyz, along_y=False):
    """Hollow box. Its 100 mm side lies along X, or along Y when along_y is set."""
    b = cfg['box']
    lx, ly, h = b['size']
    wall, feet = b['wall'], b['feet_height']
    body_h = h - feet
    pieces = [
        ('bottom', (lx, ly, wall), (0, 0, feet + wall / 2)),
        ('end_a', (wall, ly, body_h - wall), ((lx - wall) / 2, 0, (h + feet + wall) / 2)),
        ('end_b', (wall, ly, body_h - wall), (-(lx - wall) / 2, 0, (h + feet + wall) / 2)),
        ('side_a', (lx - 2 * wall, wall, body_h - wall), (0, (ly - wall) / 2, (h + feet + wall) / 2)),
        ('side_b', (lx - 2 * wall, wall, body_h - wall), (0, -(ly - wall) / 2, (h + feet + wall) / 2)),
    ]
    # Two runners: a bar on the floor with three feet on it, side windows in between.
    width, foot, bar = b['runner_width'], b['foot_length'], b['runner_bar']
    for side, y in (('a', (ly - width) / 2), ('b', -(ly - width) / 2)):
        pieces.append((f'runner_{side}', (lx, width, bar), (0, y, bar / 2)))
        for i, x in enumerate((-(lx - foot) / 2, 0, (lx - foot) / 2)):
            pieces.append((f'foot_{side}_{i}', (foot, width, feet - bar), (x, y, (feet + bar) / 2)))
    if along_y:  # swap x and y of every piece
        pieces = [(n, (s[1], s[0], s[2]), (p[1], p[0], p[2])) for n, s, p in pieces]
    body = ''.join(_solid(n, s, p, b['color']) for n, s, p in pieces)
    return _model(name, body, xyz, _inertial(b['mass'], [_box_part(s, p) for _, s, p in pieces]))


def cone_bands(cfg):
    """List of (bottom z, height, bottom radius, top radius, colour), from top to bottom."""
    c = cfg['cone']
    h, t = c['height'], c['base_thickness']
    r_low, r_high = c['bottom_diameter'] / 2, c['top_diameter'] / 2

    def radius(z):
        return r_low + (r_high - r_low) * (z - t) / (h - t)

    heights = list(c['bands_from_top'])
    heights.append(h - t - sum(heights))  # the rest, down to the base plate
    bands, top = [], h
    for i, dz in enumerate(heights):
        color = c['stripe_color'] if i % 2 else c['color']
        bands.append((top - dz, dz, radius(top - dz), radius(top), color))
        top -= dz
    return bands


def cone(cfg, name, xy):
    c = cfg['cone']
    base, t = c['base'], c['base_thickness']
    body = _solid('base', (base, base, t), (0, 0, t / 2), c['color'])
    parts = [_box_part((base, base, t), (0, 0, t / 2))]
    for i, (z, dz, r0, r1, color) in enumerate(cone_bands(cfg)):
        body += _visual(f'band_{i}', _mesh(f'cone_band_{i}'), (0, 0, z), color)
        # Cylinders are close enough for contacts, and more stable than meshes.
        r, centre = (r0 + r1) / 2, (0, 0, z + dz / 2)
        body += _collision(f'band_{i}', _cylinder(r, dz), centre)
        parts.append(_cylinder_part(r, dz, centre))
    return _model(name, body, (*xy, 0), _inertial(c['mass'], parts))


def product(cfg, name, kind, xyz):
    p = cfg['products']
    size, mass, color = p[kind]['size'], p[kind]['mass'], p['color']
    centre = (0, 0, size[2] / 2)
    if kind == 'pyramid':
        body = (_visual('body', _mesh('pyramid'), (0, 0, 0), color)
                + _collision('body', _mesh('pyramid'), (0, 0, 0)))
        part = _pyramid_part(size)
    elif kind == 'cylinder':
        shape = _cylinder(size[0] / 2, size[2])
        body = _visual('body', shape, centre, color) + _collision('body', shape, centre)
        part = _cylinder_part(size[0] / 2, size[2], centre)
    else:
        body = _solid('body', size, centre, color)
        part = _box_part(size, centre)
    return _model(name, body, xyz, _inertial(mass, [part]))


# ----------------------------------------------------------------- whole world

HEADER = f"""<?xml version="1.0"?>
<sdf version="1.10">
<world name="{WORLD_NAME}">
<physics name="2ms" type="ignored">
  <max_step_size>0.002</max_step_size><real_time_factor>1</real_time_factor>
</physics>
<plugin filename="gz-sim-physics-system" name="gz::sim::systems::Physics"/>
<plugin filename="gz-sim-user-commands-system" name="gz::sim::systems::UserCommands"/>
<plugin filename="gz-sim-scene-broadcaster-system" name="gz::sim::systems::SceneBroadcaster"/>
<plugin filename="gz-sim-sensors-system" name="gz::sim::systems::Sensors">
  <render_engine>ogre2</render_engine>
</plugin>
<scene><ambient>0.6 0.6 0.6 1</ambient><background>0.8 0.85 0.9 1</background>
  <shadows>true</shadows><grid>false</grid></scene>
<light name="sun" type="directional"><cast_shadows>true</cast_shadows><pose>0 0 5 0 0 0</pose>
  <diffuse>0.7 0.7 0.7 1</diffuse><specular>0.1 0.1 0.1 1</specular>
  <direction>-0.3 0.4 -0.9</direction></light>
"""


def _camera(name, pose):
    return (f'<model name="{name}"><static>true</static><pose>{pose}</pose><link name="link">'
            f'<sensor name="camera" type="camera"><topic>{name}</topic><update_rate>5</update_rate>'
            '<camera><horizontal_fov>0.9</horizontal_fov><image><width>1600</width>'
            '<height>1200</height></image><clip><near>0.1</near><far>20</far></clip></camera>'
            '</sensor></link></model>\n')


def camera_poses(cfg, layout):
    """Camera name -> x y z roll pitch yaw (metres, radians)."""
    # Close-up from corridor 1 of the first box on the left rack: 80 mm face and one side.
    x, y, z = (v / 1000 for v in bay_position(cfg, layout['shelf_boxes'][0]))
    return {
        # In the first two views the workbench is at the top of the picture.
        'view_top': '0 0 3.6 0 1.5708 1.5708',
        'view_angled': '1.9 -2.3 1.9 0 0.62 2.26',
        'view_bench': '-0.75 0.15 0.75 0 0.6 0.93',
        'view_rack': '-1.0 -0.95 0.45 0 0.33 0.95',
        'view_box': f'{x - 0.2:.4f} {y - 0.08:.4f} {z + 0.02:.4f} 0 0 0.45',
    }


def build_world(cfg, layout, cameras=False):
    """Return the SDF text of the field for one layout."""
    sdf = HEADER + floor(cfg) + walls(cfg) + workbench(cfg)
    for row in range(3):
        sdf += rack_row(cfg, row)

    for corridor in layout['blocked_corridors']:
        x = cfg['cone']['corridor_x'][corridor - 1]
        for i, y in enumerate(cfg['cone']['spot_y'], start=1):
            sdf += cone(cfg, f'cone_{corridor}_{i}', (x, y))

    for bay in layout['shelf_boxes']:
        sdf += storage_box(cfg, f'shelf_box_{bay}', bay_position(cfg, bay))

    for area, number in layout['cards'].items():
        sdf += card(cfg, area, number)

    bench = cfg['workbench']
    inside = cfg['box']['feet_height'] + cfg['box']['wall']  # floor of the box
    for i, kind in enumerate(layout['bench_products'], start=1):
        x, y, z = bench['box_x'][i - 1], bench['center'][1], bench['size'][2]
        sdf += storage_box(cfg, f'bench_box_{i}', (x, y, z), along_y=True)
        sdf += product(cfg, f'product_{i}', kind, (x, y, z + inside))

    if cameras:
        sdf += ''.join(_camera(name, pose) for name, pose in camera_poses(cfg, layout).items())
    return sdf + '</world></sdf>\n'


def write_world(cfg, layout, out_dir, cameras=False):
    """Write world.sdf, its meshes and answer_key.json. Return the path of world.sdf."""
    out = Path(out_dir).expanduser().resolve()
    (out / 'meshes').mkdir(parents=True, exist_ok=True)
    for i, (_, dz, r0, r1, _) in enumerate(cone_bands(cfg)):
        meshes.write_frustum(out / 'meshes' / f'cone_band_{i}.obj', r0 / 1000, r1 / 1000, dz / 1000)
    size = [v / 1000 for v in cfg['products']['pyramid']['size']]
    meshes.write_pyramid(out / 'meshes' / 'pyramid.obj', *size)

    world = out / 'world.sdf'
    world.write_text(build_world(cfg, layout, cameras))
    # For scoring and tests only. The robot software must never read this file.
    (out / 'answer_key.json').write_text(json.dumps(layout, indent=2) + '\n')
    return world
