import salome

salome.salome_init()

import SMESH
import math
from pathlib import Path
from salome.smesh import smeshBuilder

smesh = smeshBuilder.New()

# Geometry dimensions [mm]
width = 1.0
depth = 1.0
design = "6p2mm"

designs = {
    "0p7mm": (0.7, 14, 323.0),
    "1p4mm": (1.4, 10, 237.0),
    "3p3mm": (3.3, 6, 151.0),
    "6p2mm": (6.2, 4, 108.0)
}

land, n_passes, total_length = designs[design]
pitch = width + land
half = width / 2




L = (total_length - (n_passes - 1) * pitch) / n_passes

# Mesh resolution
level = "L4"

resolution = {
    "L1": 4,
    "L2": 6,
    "L3": 8,
    "L4": 12
}

n = resolution[level]
h = width / n

# Channel cross-section
rectangles = []

for i in range(n_passes):
    x = i * pitch
    ymin = 0.0 if i in (0, n_passes - 1) else -half

    rectangles.append((
        x - half,
        x + half,
        ymin,
        L + half
    ))

# U-turns
for i in range(n_passes - 1):
    y = L if i % 2 == 0 else 0.0

    rectangles.append((
        i * pitch - half,
        (i + 1) * pitch + half,
        y - half,
        y + half
    ))

# Coordinate subdivision
def subdivide(bounds):
    coords = [bounds[0]]

    for a, b in zip(bounds[:-1], bounds[1:]):
        segments = max(1, math.ceil((b - a) / h - 1e-9))

        for j in range(1, segments + 1):
            coords.append(a + (b - a) * j / segments)

    return coords


x_bounds = []

for i in range(n_passes):
    x_bounds.extend([
        i * pitch - half,
        i * pitch + half
    ])

y_bounds = [
    -half,
    0.0,
    half,
    L - half,
    L + half
]

xs = subdivide(x_bounds)
ys = subdivide(y_bounds)
zs = [depth * k / n for k in range(n + 1)]

# Identify cells inside the channel
def inside(x, y):
    return any(
        xmin < x < xmax and ymin < y < ymax
        for xmin, xmax, ymin, ymax in rectangles
    )


occupied = set()

for i in range(len(xs) - 1):
    for j in range(len(ys) - 1):

        xc = (xs[i] + xs[i + 1]) / 2
        yc = (ys[j] + ys[j + 1]) / 2

        if inside(xc, yc):
            occupied.add((i, j))

# Create an empty structured mesh
mesh_name = f"Serpentine_{design}_Hex_{level}"

mesh = smesh.Mesh()
smesh.SetName(mesh.GetMesh(), mesh_name)

nodes = {}


def get_node(i, j, k):
    key = (i, j, k)

    if key not in nodes:
        nodes[key] = mesh.AddNode(
            xs[i],
            ys[j],
            zs[k]
        )

    return nodes[key]


boundary_ids = {
    "inlet": [],
    "outlet": [],
    "walls": [],
    "ptl_interface": []
}

boundary_areas = {
    name: 0.0 for name in boundary_ids
}


def add_face(name, node_ids, area):
    face_id = mesh.AddFace(node_ids)

    assert face_id > 0

    boundary_ids[name].append(face_id)
    boundary_areas[name] += area


volume = 0.0

# Generate hexahedral cells
for i, j in sorted(occupied):

    dx = xs[i + 1] - xs[i]
    dy = ys[j + 1] - ys[j]

    xc = (xs[i] + xs[i + 1]) / 2

    for k in range(n):

        dz = zs[k + 1] - zs[k]

        a = get_node(i, j, k)
        b = get_node(i + 1, j, k)
        c = get_node(i + 1, j + 1, k)
        d = get_node(i, j + 1, k)

        e = get_node(i, j, k + 1)
        f = get_node(i + 1, j, k + 1)
        g = get_node(i + 1, j + 1, k + 1)
        q = get_node(i, j + 1, k + 1)

        cell = mesh.AddVolume([
            a, d, c, b,
            e, q, g, f
        ])

        assert cell > 0

        volume += dx * dy * dz

        # Bottom wall
        if k == 0:
            add_face("walls", [a, d, c, b], dx * dy)

        # PTL interface
        if k == n - 1:
            add_face(
                "ptl_interface",
                [e, f, g, q],
                dx * dy
            )

        # Left wall
        if (i - 1, j) not in occupied:
            add_face("walls", [a, e, q, d], dy * dz)

        # Right wall
        if (i + 1, j) not in occupied:
            add_face("walls", [b, c, g, f], dy * dz)

        # Lower channel boundary
        if (i, j - 1) not in occupied:

            name = "walls"

            if abs(ys[j]) < 1e-8:

                if abs(xc) < half:
                    name = "inlet"

                elif abs(xc - (n_passes - 1) * pitch) < half:
                    name = "outlet"

            add_face(name, [a, b, f, e], dx * dz)

        # Upper channel boundary
        if (i, j + 1) not in occupied:
            add_face("walls", [d, q, g, c], dx * dz)

# Create mesh groups
for name, ids in boundary_ids.items():

    group = mesh.CreateEmptyGroup(SMESH.FACE, name)
    group.Add(ids)

    assert group.Size() == len(ids)

# Verify geometry and mesh
assert abs(volume - total_length * width * depth) < 1e-6

assert abs(boundary_areas["inlet"] - 1.0) < 1e-6
assert abs(boundary_areas["outlet"] - 1.0) < 1e-6
assert abs(boundary_areas["walls"] - total_length * (width + 2 * depth)) < 1e-6
assert abs(boundary_areas["ptl_interface"] - total_length * width) < 1e-6

assert mesh.NbVolumes() == len(occupied) * n
assert mesh.NbFaces() == sum(map(len, boundary_ids.values()))

# Export mesh
project = Path(
    r"C:\Users\vikra\Desktop\gitHub Projects\pem-electrolyzer-cfd"
)

export_dir = project / "openfoam" / "meshes"

export_dir.mkdir(parents=True, exist_ok=True)

filename = export_dir / f"serpentine_{design}_hex_{level}.unv"

mesh.ExportUNV(str(filename))

# Results
print("\nStructured hexahedral mesh")
print("Level:", level)
print("Nodes:", mesh.NbNodes())
print("Hexahedral cells:", mesh.NbVolumes())
print("Volume [mm3]:", round(volume, 6))

for name, ids in boundary_ids.items():
    print(
        name,
        len(ids),
        "faces, area:",
        round(boundary_areas[name], 6),
        "mm2"
    )

print("\nExported:", filename)

salome.sg.updateObjBrowser()
