#!/usr/bin/env bash

set -euo pipefail

BASE="$HOME/OpenFOAM/pem-electrolyzer-cfd/cases"
LEVEL="${1:-L1}"

case "$LEVEL" in
    L1) CASE="$BASE/serpentine_07mm_hex_L1_fixed" ;;
    L2) CASE="$BASE/serpentine_07mm_hex_L2" ;;
    L3) CASE="$BASE/serpentine_07mm_hex_L3" ;;
    L4) CASE="$BASE/serpentine_07mm_hex_L4" ;;
    *) echo "Invalid mesh level"; exit 1 ;;
esac

cd "${CASE_DIR:-$CASE}"

mkdir -p 0 constant system

# Correct boundary patch types
python3 - <<'PY'
from pathlib import Path
import re

path = Path("constant/polyMesh/boundary")
text = path.read_text()

for patch in ("walls", "ptl_interface"):
    pattern = rf"(\b{patch}\s*\{{\s*type\s+)\w+;"
    text, count = re.subn(pattern, r"\g<1>wall;", text)
    assert count == 1, f"Patch not found: {patch}"

path.write_text(text)
PY

# Velocity
cat > 0/U <<'EOF'
FoamFile
{
    version     2.0;
    format      ascii;
    class       volVectorField;
    object      U;
}

dimensions      [0 1 -1 0 0 0 0];

internalField   uniform (0 0 0);

boundaryField
{
    inlet
    {
        type        fixedValue;
        value       uniform (0 0.0833333333 0);
    }

    outlet
    {
        type        zeroGradient;
    }

    walls
    {
        type        noSlip;
    }

    ptl_interface
    {
        type        noSlip;
    }
}
EOF

# Kinematic pressure
cat > 0/p <<'EOF'
FoamFile
{
    version     2.0;
    format      ascii;
    class       volScalarField;
    object      p;
}

dimensions      [0 2 -2 0 0 0 0];

internalField   uniform 0;

boundaryField
{
    inlet
    {
        type        zeroGradient;
    }

    outlet
    {
        type        fixedValue;
        value       uniform 0;
    }

    walls
    {
        type        zeroGradient;
    }

    ptl_interface
    {
        type        zeroGradient;
    }
}
EOF

# Water properties at 80 deg C
cat > constant/transportProperties <<'EOF'
FoamFile
{
    version     2.0;
    format      ascii;
    class       dictionary;
    object      transportProperties;
}

transportModel Newtonian;

nu [0 2 -1 0 0 0 0] 3.64e-7;
EOF

# Laminar flow
cat > constant/turbulenceProperties <<'EOF'
FoamFile
{
    version     2.0;
    format      ascii;
    class       dictionary;
    object      turbulenceProperties;
}

simulationType laminar;
EOF

# Discretization schemes
cat > system/fvSchemes <<'EOF'
FoamFile
{
    version     2.0;
    format      ascii;
    class       dictionary;
    object      fvSchemes;
}

ddtSchemes
{
    default         steadyState;
}

gradSchemes
{
    default         Gauss linear;
}

divSchemes
{
    default         none;

    div(phi,U)
        bounded Gauss linearUpwind grad(U);

    div((nuEff*dev2(T(grad(U)))))
        Gauss linear;
}

laplacianSchemes
{
    default         Gauss linear corrected;
}

interpolationSchemes
{
    default         linear;
}

snGradSchemes
{
    default         corrected;
}
EOF

# Linear solvers and SIMPLE
cat > system/fvSolution <<'EOF'
FoamFile
{
    version     2.0;
    format      ascii;
    class       dictionary;
    object      fvSolution;
}

solvers
{
    p
    {
        solver          GAMG;
        tolerance       1e-10;
        relTol          0.01;
        smoother        GaussSeidel;
    }

    U
    {
        solver          smoothSolver;
        smoother        symGaussSeidel;
        tolerance       1e-9;
        relTol          0.1;
    }
}

SIMPLE
{
    nNonOrthogonalCorrectors 0;

    residualControl
    {
        p           1e-7;
        U           1e-7;
    }
}

relaxationFactors
{
    fields
    {
        p           0.3;
    }

    equations
    {
        U           0.7;
    }
}
EOF

# Simulation controls
cat > system/controlDict <<'EOF'
FoamFile
{
    version     2.0;
    format      ascii;
    class       dictionary;
    object      controlDict;
}

application     simpleFoam;

startFrom       startTime;
startTime       0;

stopAt          endTime;
endTime         3500;

deltaT          1;

writeControl    timeStep;
writeInterval   250;

purgeWrite      2;

writeFormat     ascii;
writePrecision  10;

runTimeModifiable true;

functions
{
EOF

# Pressure and volumetric flow monitoring
for PATCH in inlet outlet; do

cat >> system/controlDict <<EOF
    ${PATCH}Pressure
    {
        type            surfaceFieldValue;
        libs            (fieldFunctionObjects);
        regionType      patch;
        name            $PATCH;
        operation       areaAverage;
        fields          (p);
        writeFields     false;
        writeControl    timeStep;
        writeInterval   1;
    }

    ${PATCH}Flow
    {
        type            surfaceFieldValue;
        libs            (fieldFunctionObjects);
        regionType      patch;
        name            $PATCH;
        operation       sum;
        fields          (phi);
        writeFields     false;
        writeControl    timeStep;
        writeInterval   1;
    }
EOF

done

echo "}" >> system/controlDict

echo "Case configured: $PWD"

checkMesh | tee log.checkMesh.configured
