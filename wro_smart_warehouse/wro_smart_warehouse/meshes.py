"""Two small OBJ writers for the shapes that SDF has no primitive for (metres)."""

import math


def _write(path, vertices, normals, faces):
    """Write triangles. Each face is three (vertex index, normal index) pairs."""
    lines = [f'v {x:.6f} {y:.6f} {z:.6f}' for x, y, z in vertices]
    lines += [f'vn {x:.6f} {y:.6f} {z:.6f}' for x, y, z in normals]
    lines += ['f ' + ' '.join(f'{v + 1}//{n + 1}' for v, n in face) for face in faces]
    path.write_text('\n'.join(lines) + '\n')


def write_pyramid(path, sx, sy, h):
    """Square pyramid, base on z = 0."""
    x, y = sx / 2, sy / 2
    vertices = [(-x, -y, 0), (x, -y, 0), (x, y, 0), (-x, y, 0), (0, 0, h)]
    lx, ly = math.hypot(h, x), math.hypot(h, y)
    normals = [(0, 0, -1), (0, -h / ly, y / ly), (h / lx, 0, x / lx),
               (0, h / ly, y / ly), (-h / lx, 0, x / lx)]
    faces = [[(0, 0), (2, 0), (1, 0)], [(0, 0), (3, 0), (2, 0)]]
    for i in range(4):
        faces.append([(i, i + 1), ((i + 1) % 4, i + 1), (4, i + 1)])
    _write(path, vertices, normals, faces)


def write_frustum(path, r_bottom, r_top, h, segments=48):
    """Cut cone with closed ends, base on z = 0."""
    vertices, normals, faces = [], [(0, 0, -1), (0, 0, 1)], []
    slope = (r_bottom - r_top) / h
    length = math.hypot(1, slope)
    for i in range(segments):
        a = 2 * math.pi * i / segments
        c, s = math.cos(a), math.sin(a)
        vertices += [(r_bottom * c, r_bottom * s, 0), (r_top * c, r_top * s, h)]
        normals.append((c / length, s / length, slope / length))
    low, high = len(vertices), len(vertices) + 1
    vertices += [(0, 0, 0), (0, 0, h)]
    for i in range(segments):
        j = (i + 1) % segments
        b0, t0, b1, t1, n0, n1 = 2 * i, 2 * i + 1, 2 * j, 2 * j + 1, i + 2, j + 2
        faces += [[(b0, n0), (b1, n1), (t1, n1)], [(b0, n0), (t1, n1), (t0, n0)],
                  [(low, 0), (b1, 0), (b0, 0)], [(high, 1), (t0, 1), (t1, 1)]]
    _write(path, vertices, normals, faces)
