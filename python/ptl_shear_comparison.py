from pathlib import Path
from itertools import islice
from math import sqrt, isclose
import csv
import gzip
import re
import sys

rho = 971.8

project = Path(sys.argv[1])
base = Path.home() / "OpenFOAM/pem-electrolyzer-cfd/cases"

designs = [
    (0.7, "07mm", 525, 323.0),
    (1.4, "1p4mm", 658, 237.0),
    (3.3, "3p3mm", 478, 151.0),
    (6.2, "6p2mm", 565, 108.0),
]

vector_pattern = re.compile(
    r"\(\s*([^()\s]+)\s+([^()\s]+)\s+([^()\s]+)\s*\)"
)


def read_foam(path):
    if path.exists():
        text = path.read_text()
    else:
        with gzip.open(str(path) + ".gz", "rt") as file:
            text = file.read()

    text = re.sub(r"/\*.*?\*/", "", text, flags=re.S)
    text = re.sub(r"//[^\n]*", "", text)
    text = re.sub(r"FoamFile\s*\{[^}]*\}", "", text)

    return text


def vectors(text):
    return [
        tuple(map(float, m.groups()))
        for m in vector_pattern.finditer(text)
    ]


def patch_block(text):
    match = re.search(
        r"\bptl_interface\s*\{([^{}]*)\}",
        text,
        re.S
    )

    if match is None:
        raise ValueError("PTL patch not found")

    return match.group(1)


def face_area(vertices):
    # PTL faces lie in the horizontal XY plane.
    if any(abs(v[2] - 0.001) > 1e-8 for v in vertices):
        raise ValueError("Unexpected PTL face position")

    area = 0.0

    for a, b in zip(vertices, vertices[1:] + vertices[:1]):
        area += a[0] * b[1] - b[0] * a[1]

    return abs(area) / 2.0


def analyse_case(tag, time, expected_area):
    case = base / f"serpentine_{tag}_hex_L4"
    mesh = case / "constant/polyMesh"

    boundary = patch_block(read_foam(mesh / "boundary"))

    n_faces = int(
        re.search(r"nFaces\s+(\d+);", boundary).group(1)
    )

    start_face = int(
        re.search(r"startFace\s+(\d+);", boundary).group(1)
    )

    points = vectors(read_foam(mesh / "points"))
    faces_text = read_foam(mesh / "faces")

    face_matches = re.finditer(
        r"(\d+)\s*\(([\d\s]+)\)",
        faces_text
    )

    areas = []

    for match in islice(
        face_matches,
        start_face,
        start_face + n_faces
    ):
        ids = list(map(int, match.group(2).split()))

        if len(ids) != int(match.group(1)):
            raise ValueError("Invalid face connectivity")

        vertices = [points[i] for i in ids]
        areas.append(face_area(vertices))

    if len(areas) != n_faces:
        raise ValueError("PTL face count mismatch")

    shear_text = read_foam(
        case / str(time) / "wallShearStress"
    )

    dimensions = re.search(
        r"dimensions\s*\[([^\]]+)\]",
        shear_text
    )

    if dimensions is None or list(
        map(float, dimensions.group(1).split())
    ) != [0, 2, -2, 0, 0, 0, 0]:
        raise ValueError("Unexpected shear stress dimensions")

    shear_patch = patch_block(shear_text)

    shear_vectors = vectors(shear_patch)

    if len(shear_vectors) != n_faces:
        raise ValueError("Shear vector count mismatch")

    tau = [
        rho * sqrt(x*x + y*y + z*z)
        for x, y, z in shear_vectors
    ]

    total_area = sum(areas)

    if not isclose(
        total_area,
        expected_area * 1e-6,
        rel_tol=1e-6
    ):
        raise ValueError("PTL area differs from SALOME")

    integral = sum(
        t * a for t, a in zip(tau, areas)
    )

    return {
        "ptl_faces": n_faces,
        "ptl_area_mm2": total_area * 1e6,
        "min_shear_Pa": min(tau),
        "max_shear_Pa": max(tau),
        "mean_shear_Pa": integral / total_area,
        "integrated_shear_N": integral,
    }


results = []

for land, tag, time, expected_area in designs:

    print(f"\nProcessing {land} mm ...", flush=True)

    result = analyse_case(tag, time, expected_area)
    result = {"land_width_mm": land, **result}

    results.append(result)

    print(f"PTL area: {result['ptl_area_mm2']:.3f} mm2")
    print(f"Min shear: {result['min_shear_Pa']:.6f} Pa")
    print(f"Max shear: {result['max_shear_Pa']:.6f} Pa")
    print(f"Mean shear: {result['mean_shear_Pa']:.6f} Pa")
    print(f"Integrated shear: {result['integrated_shear_N']:.8e} N")


reference = results[0]["mean_shear_Pa"]

for result in results:
    result["mean_shear_change_percent"] = 100 * (
        result["mean_shear_Pa"] / reference - 1
    )

output = (
    project
    / "results/flowfield_comparison"
    / "ptl_shear_comparison.csv"
)

output.parent.mkdir(parents=True, exist_ok=True)

with output.open("w", newline="") as file:
    writer = csv.DictWriter(
        file,
        fieldnames=list(results[0])
    )
    writer.writeheader()
    writer.writerows(results)

print("\nPTL SHEAR COMPARISON")
print("-" * 50)

for result in results:
    print(
        f"{result['land_width_mm']:.1f} mm | "
        f"Mean: {result['mean_shear_Pa']:.6f} Pa | "
        f"Change: {result['mean_shear_change_percent']:+.2f}%"
    )

print(f"\nSaved: {output}")
