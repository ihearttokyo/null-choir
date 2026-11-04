"""Editable Intake anatomy geometry, in hero-local Godot coordinates.

No Blender, files, randomness, or runtime dependencies. The service builder owns
coordinate conversion/materials/export. This is a continuous surface, not a
cluster of intersecting primitive organs. Original hero sources stay intact.
"""
from math import cos, exp, isfinite, pi, sin, sqrt


def surface(t, theta):
    """Closed asymmetric ventricular mass with an anterior sulcus and crown cleft."""
    if not 0.0 <= t <= 1.0:
        raise ValueError("Expected normalized apex-to-crown latitude")
    radial = max(0.0, sin(pi * t)) ** 0.58
    side = sin(theta)
    x = -0.16 * (1.0 - t) ** 2 + radial * side * (0.87 if side >= 0 else 0.79)
    y = 1.55 + 2.10 * t
    # A cleft between unequal crown lobes; the apex remains a single closed tip.
    y -= 0.24 * exp(-((x + 0.025) / 0.21) ** 2) * t ** 7
    front = cos(theta)
    z = radial * front * (0.40 if front >= 0 else 0.33)
    if front > 0:
        groove_x = -0.07 + 0.10 * (t - 0.5)
        z -= 0.048 * exp(-((x - groove_x) / 0.105) ** 2) * sin(pi * t) * front ** 3
    return (x, y, z)


def _sub(a, b):
    return tuple(x - y for x, y in zip(a, b))


def _cross(a, b):
    return (a[1]*b[2]-a[2]*b[1], a[2]*b[0]-a[0]*b[2], a[0]*b[1]-a[1]*b[0])


def _normal(t, theta):
    h = 0.0001
    dt = _sub(surface(min(1, t+h), theta), surface(max(0, t-h), theta))
    da = _sub(surface(t, theta+h), surface(t, theta-h))
    n = _cross(dt, da)
    length = sqrt(sum(x*x for x in n))
    if length < 1e-10:
        raise ValueError("A vessel endpoint cannot be at a degenerate pole")
    n = tuple(x/length for x in n)
    # Normal direction is independent of the builder's axis conversion.
    point = surface(t, theta)
    outward = (point[0], 0, point[2])
    if sum(x*y for x, y in zip(n, outward)) < 0:
        n = tuple(-x for x in n)
    return n


def _color(point):
    x, y, z = point
    variation = 0.88 + 0.07*sin(13*x+7*y) + 0.045*sin(23*z-11*y+3*x)
    groove = exp(-((x+0.07)/0.12)**2) * max(0, z) / 0.4
    return (0.32*variation*(1-0.22*groove), 0.041*variation, 0.050*variation, 1.0)


def core_mesh(segments=48, latitudes=24):
    """Return vertices, outward triangles and linear RGBA vertex colors."""
    if segments < 16 or latitudes < 12:
        raise ValueError("Insufficient silhouette sampling")
    vertices = [surface(0, 0)]
    for row in range(1, latitudes):
        vertices.extend(surface(row/latitudes, 2*pi*col/segments) for col in range(segments))
    top = len(vertices)
    vertices.append(surface(1, 0))
    faces = []
    for col in range(segments):
        faces.append((0, 1+col, 1+(col+1)%segments))
    for row in range(latitudes-2):
        lower = 1+row*segments
        upper = lower+segments
        for col in range(segments):
            following = (col+1)%segments
            faces.extend(((lower+col, upper+col, upper+following),
                          (lower+col, upper+following, lower+following)))
    last = 1+(latitudes-2)*segments
    for col in range(segments):
        faces.append((last+col, top, last+(col+1)%segments))
    # Positive signed volume is the outward winding convention.
    volume6 = sum(sum(a*b for a,b in zip(vertices[a], _cross(vertices[b], vertices[c])))
                  for a,b,c in faces)
    if volume6 < 0:
        faces = [tuple(reversed(face)) for face in faces]
    return vertices, faces, [_color(point) for point in vertices]


def coronary_paths(samples=21):
    """Small surface-following vessels; no detached loops or free-hanging hoses.

    Each row returns centerline, radii, and the corresponding surface contacts.
    Tube centerlines sit 12mm above the same analytic editable surface; radii
    overlap it slightly, so the vessels meet rather than hover above the core.
    """
    if samples < 8:
        raise ValueError("Insufficient vessel sampling")
    definitions = (
        (0.87, 0.22, 0.34, 0.70),
        (0.86, 0.30, -0.30, -0.76),
        (0.68, 0.43, 0.45, 1.10),
        (0.66, 0.48, -0.45, -1.04),
    )
    result = []
    for start, end, angle0, angle1 in definitions:
        points, radii, contacts = [], [], []
        for index in range(samples):
            u = index/(samples-1)
            t, angle = start+(end-start)*u, angle0+(angle1-angle0)*u
            contact, normal = surface(t, angle), _normal(t, angle)
            points.append(tuple(p+0.012*n for p,n in zip(contact, normal)))
            contacts.append(contact)
            radii.append(0.030-0.010*u)
        result.append({"points": points, "radii": radii, "surface_contacts": contacts})
    return result


def validate():
    """Small deterministic topology/envelope witness, not artistic acceptance."""
    vertices, faces, colors = core_mesh()
    edges = {}
    for face in faces:
        for a,b in zip(face, face[1:]+face[:1]):
            key = tuple(sorted((a,b)))
            edges[key] = edges.get(key, 0)+1
    assert set(edges.values()) == {2}, "Core must be a closed two-manifold"
    assert len(vertices)-len(edges)+len(faces) == 2
    assert len(colors) == len(vertices)
    assert all(isfinite(value) for point in vertices for value in point)
    assert all(-0.90 <= x <= 0.90 and 1.54 <= y <= 3.66 and -0.41 <= z <= 0.42
               for x,y,z in vertices)
    for path in coronary_paths():
        for point, contact, radius in zip(path["points"],path["surface_contacts"],path["radii"]):
            gap = sqrt(sum((a-b)**2 for a,b in zip(point,contact)))
            assert abs(gap-0.012) < 1e-8 and radius > gap
    return {"vertices":len(vertices), "triangles":len(faces), "closed_manifold":True,
            "vessel_paths":4, "surface_centerline_offset_m":0.012}


if __name__ == "__main__":
    print(validate())
