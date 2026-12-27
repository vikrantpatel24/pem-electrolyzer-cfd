import salome

salome.salome_init()

import SMESH

from pathlib import Path
from salome.smesh import smeshBuilder

smesh = smeshBuilder.New()

# Mesh refinement settings
level = "L1"

mesh_sizes = {
    "L1": (0.25, 0.08),
    "L2": (0.18, 0.06),
    "L3": (0.13, 0.04)
}

max_size, min_size = mesh_sizes[level]


# Retrieve geometry from the current study
def get_object(name):

    obj = salome.myStudy.FindObject(name)

    if obj is None:
        raise RuntimeError(f"Object not found: {name}")

    return obj.GetObject()


fluid = get_object("Serpentine_07mm_Fluid")

boundary_names = [
    "inlet",
    "outlet",
    "walls",
    "ptl_interface"
]

boundary_groups = {
    name: get_object(name)
    for name in boundary_names
}


# Generate tetrahedral mesh
mesh_name = f"Serpentine_07mm_{level}"

mesh = smesh.Mesh(fluid, mesh_name)

algorithm = mesh.Tetrahedron(
    smeshBuilder.FULL_NETGEN
)

params = algorithm.Parameters()

params.SetMaxSize(max_size)
params.SetMinSize(min_size)
params.SetSecondOrder(False)
params.SetOptimize(True)

if not mesh.Compute():
    raise RuntimeError("Mesh generation failed")


# Boundary groups
face_count = 0

for name, geom_group in boundary_groups.items():

    mesh_group = mesh.GroupOnGeom(
        geom_group,
        name,
        SMESH.FACE
    )

    count = mesh_group.Size()

    assert count > 0

    face_count += count

    print(f"{name}: {count} faces")


# Mesh verification
assert mesh.NbVolumes() > 0
assert face_count == mesh.NbFaces()

print(f"\nMesh level: {level}")
print(f"Nodes: {mesh.NbNodes()}")
print(f"Faces: {mesh.NbFaces()}")
print(f"Volume cells: {mesh.NbVolumes()}")


# Export UNV
project = Path(
    r"C:\Users\vikra\Desktop\gitHub Projects\pem-electrolyzer-cfd"
)

export_dir = project / "openfoam" / "meshes"

export_dir.mkdir(parents=True, exist_ok=True)

filename = export_dir / f"serpentine_07mm_{level}.unv"

mesh.ExportUNV(str(filename))

print(f"\nExported: {filename}")

salome.sg.updateObjBrowser()