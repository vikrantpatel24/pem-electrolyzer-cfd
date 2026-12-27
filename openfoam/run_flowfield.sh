#!/usr/bin/env bash

set -euo pipefail

DESIGN="${1:-1p4mm}"

case "$DESIGN" in
    1p4mm|3p3mm|6p2mm) ;;
    *) echo "Invalid design"; exit 1 ;;
esac

PROJECT="/mnt/c/Users/vikra/Desktop/gitHub Projects/pem-electrolyzer-cfd"

BASE="$HOME/OpenFOAM/pem-electrolyzer-cfd/cases"

SOURCE="$BASE/serpentine_07mm_hex_L4"

CASE="$BASE/serpentine_${DESIGN}_hex_L4"

MESH="serpentine_${DESIGN}_hex_L4.unv"

mkdir -p "$CASE"/{0,constant,system}

cp "$BASE/serpentine_07mm_L1/system/"* "$CASE/system/"

cp "$PROJECT/openfoam/meshes/$MESH" "$CASE/"

cd "$CASE"

# Import mesh
ideasUnvToFoam "$MESH" 2>&1 | tee log.import

# Convert millimetres to metres
transformPoints -scale 0.001

# Assign wall patches
python3 - <<'PY'
from pathlib import Path
import re

path = Path("constant/polyMesh/boundary")
text = path.read_text()

for patch in ("walls", "ptl_interface"):
    pattern = rf"(\b{patch}\s*\{{\s*type\s+)\w+;"
    text, count = re.subn(pattern, r"\g<1>wall;", text)
    assert count == 1

path.write_text(text)
PY

# Check mesh quality
checkMesh -allTopology -allGeometry 2>&1 | tee log.checkMesh

grep -q "Mesh OK" log.checkMesh

# Copy identical physical and numerical settings
cp "$SOURCE/0/U" "$SOURCE/0/p" "$CASE/0/"

cp "$SOURCE/constant/transportProperties" \
   "$SOURCE/constant/turbulenceProperties" \
   "$CASE/constant/"

cp "$SOURCE/system/fvSchemes" \
   "$SOURCE/system/fvSolution" \
   "$SOURCE/system/controlDict" \
   "$CASE/system/"

# Run simulation
simpleFoam 2>&1 | tee log.simpleFoam

grep -q "SIMPLE solution converged" log.simpleFoam

# Calculate wall shear stress
simpleFoam -postProcess -func wallShearStress -latestTime \
2>&1 | tee log.wallShearStress

# Preserve logs
DEST="$PROJECT/results/flowfield_comparison/$DESIGN"

mkdir -p "$DEST"

cp log.checkMesh log.simpleFoam log.wallShearStress "$DEST/"

# ParaView file
touch "serpentine_${DESIGN}.foam"

echo "Completed design: $DESIGN"

tail -30 log.simpleFoam

