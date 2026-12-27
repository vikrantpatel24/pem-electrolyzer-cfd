import salome

salome.salome_init()

from salome.geom import geomBuilder

geompy = geomBuilder.New()

# Geometry parameters (mm)
width = 1.0
depth = 1.0
land = 0.7
pitch = width + land

n_passes = 14
total_length = 323.0

L = (total_length - (n_passes - 1) * pitch) / n_passes
half = width / 2

sections = []


def make_box(x1, y1, x2, y2):

    p1 = geompy.MakeVertex(x1, y1, 0)
    p2 = geompy.MakeVertex(x2, y2, depth)

    return geompy.MakeBoxTwoPnt(p1, p2)


# Straight channel sections
for i in range(n_passes):

    x = i * pitch

    y_min = 0 if i in (0, n_passes - 1) else -half
    y_max = L + half

    section = make_box(
        x - half,
        y_min,
        x + half,
        y_max
    )

    sections.append(section)


# Connecting channel sections
for i in range(n_passes - 1):

    x1 = i * pitch
    x2 = (i + 1) * pitch

    y = L if i % 2 == 0 else 0

    connector = make_box(
        x1 - half,
        y - half,
        x2 + half,
        y + half
    )

    sections.append(connector)


# Fluid domain
fluid = geompy.MakeFuseList(sections, True, True)

geompy.addToStudy(fluid, "Serpentine_07mm_Fluid")


# Boundary identification
faces = geompy.SubShapeAll(
    fluid, geompy.ShapeType["FACE"]
)

groups = {
    "inlet": [],
    "outlet": [],
    "walls": [],
    "ptl_interface": []
}

tol = 1e-6

for face in faces:

    center = geompy.MakeCDG(face)

    x, y, z = geompy.PointCoordinates(center)

    if abs(z - depth) < tol:

        groups["ptl_interface"].append(face)

    elif abs(y) < tol and abs(x) < tol:

        groups["inlet"].append(face)

    elif (
        abs(y) < tol
        and abs(x - (n_passes - 1) * pitch) < tol
    ):

        groups["outlet"].append(face)

    else:

        groups["walls"].append(face)


# Geometry verification
volume = geompy.BasicProperties(fluid)[2]

expected_volume = total_length * width * depth

assert abs(volume - expected_volume) < 1e-4
assert len(groups["inlet"]) == 1
assert len(groups["outlet"]) == 1
assert len(groups["ptl_interface"]) > 0

areas = {}

for name, group_faces in groups.items():

    areas[name] = sum(
        geompy.BasicProperties(face)[1]
        for face in group_faces
    )

assert abs(areas["inlet"] - width * depth) < 1e-4
assert abs(areas["outlet"] - width * depth) < 1e-4

assert abs(
    areas["ptl_interface"] - total_length * width
) < 1e-4

surface_area = geompy.BasicProperties(fluid)[1]

assert abs(sum(areas.values()) - surface_area) < 1e-4


# Create boundary groups
for name, group_faces in groups.items():

    ids = [
        geompy.GetSubShapeID(fluid, face)
        for face in group_faces
    ]

    group = geompy.CreateGroup(
        fluid, geompy.ShapeType["FACE"]
    )

    geompy.UnionIDs(group, ids)

    geompy.addToStudyInFather(
        fluid, group, name
    )


# Results
print("\nSerpentine flow channel")
print("-----------------------")

print(f"Straight passes: {n_passes}")
print(f"U-turns: {n_passes - 1}")
print(f"Pass length: {L:.6f} mm")
print(f"Total channel length: {total_length:.3f} mm")
print(f"Fluid volume: {volume:.6f} mm3")

print("\nBoundary areas")

for name, area in areas.items():
    print(f"{name}: {area:.6f} mm2")

print("\nGeometry checks passed.")

salome.sg.updateObjBrowser()