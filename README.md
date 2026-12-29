# PEM Water Electrolyzer - CFD and Flow-Field Comparison

**Vikrant Patel | M.Sc. Sustainable Energy and Process Engineering | TU Berlin**

Wider lands reduce total pressure drop mainly by shortening the serpentine channel. At 5 mL/min the hydraulic saving is only 19.42 µW (0.01942 mW), negligible compared with cell electrical input. PTL-dependent voltage and oxygen transport are more relevant to geometry selection.

Python is used for thermodynamic, electrochemical and energy calculations. The flow channels are discretized using structured hexahedral meshes generated in SALOME and simulated in OpenFOAM. Experimental electrochemical measurements from Ernst et al. (2026) are used alongside the CFD results to assess different flow-field configurations.

## 1. Operating conditions

| Parameter | Value |
|---|---:|
| Temperature | 80 °C |
| Operating pressure | 1 bar absolute |
| Active cell area | 5 cm² |
| Water flow rate | 5 mL/min |
| Channel width | 1 mm |
| Channel depth | 1 mm |
| Water density | 971.8 kg/m³ |
| Kinematic viscosity | 3.64 × 10⁻⁷ m²/s |
| Mean inlet velocity | 0.08333 m/s |
| Reynolds number | 229 |

The CFD model assumes steady, incompressible, isothermal and laminar single-phase water flow. The PTL interface is represented by an impermeable no-slip boundary.

## 2. Electrochemical model

The Python model calculates reversible and thermoneutral cell voltages, hydrogen production, electrochemical voltage losses, electrical power consumption and hydrogen-specific energy consumption.

The polarization model was calibrated against digitized experimental measurements for the F1 PTL with a 0.7 mm land width. Data at higher current densities were withheld from calibration.

| Model assessment | Result |
|---|---:|
| Calibration RMSE | 1.70 mV |
| Held-out RMSE | 6.24 mV |
| Experimental voltage at 6 A/cm² | 1.924 V |
| Model voltage at 6 A/cm² | 1.932 V |

![Polarization curve](figures/polarization_curve.png)

![Energy analysis](figures/energy_analysis.png)

The held-out data belong to the same experimental study and are not an independent experimental validation dataset.

## 3. Flow-field geometry

Four serpentine designs were constructed using channel dimensions and lengths reported in the experimental reference.

| Land width (mm) | Straight passes | U-turns | Channel length (mm) | Hexahedral cells |
|---:|---:|---:|---:|---:|
| 0.7 | 14 | 13 | 323 | 559,440 |
| 1.4 | 10 | 9 | 237 | 410,544 |
| 3.3 | 6 | 5 | 151 | 261,216 |
| 6.2 | 4 | 3 | 108 | 187,344 |

The inlet and outlet are simplified as terminal channel faces. Manifolds and porous transport within the PTL are not resolved.

## 4. Numerical methodology

The steady Navier–Stokes equations are solved using simpleFoam in OpenFOAM v2312. Pressure–velocity coupling is performed using the SIMPLE algorithm.

The velocity convection term is discretized using a bounded linear-upwind scheme. The pressure and velocity residual convergence criteria are both set to 10⁻⁷.

A prescribed velocity is applied at the inlet, zero gauge pressure at the outlet and no-slip conditions at the channel walls and PTL interface.

### Mesh refinement

Four structured mesh resolutions were investigated for the 0.7 mm reference geometry.

| Level | Hexahedral cells | Pressure drop (Pa) |
|---|---:|---:|
| L1 | 20,720 | 305.19 |
| L2 | 70,164 | 341.78 |
| L3 | 165,760 | 360.79 |
| L4 | 559,440 | 371.64 |

The pressure drop changes by 2.92% between L3 and L4, relative to L4. The L4 resolution was adopted for the remaining flow-field geometries. Complete grid independence has not been established.

All final structured meshes passed the extended OpenFOAM mesh-quality checks, with zero non-orthogonality and negligible numerical skewness.

### Analytical verification

An independent straight square-duct case was simulated and compared with the analytical fully developed laminar-flow solution.

| Case | Pressure drop (Pa) | Relative error |
|---|---:|---:|
| Analytical solution | 41.940 | — |
| Coarse CFD mesh | 40.862 | 2.57% |
| Fine CFD mesh | 41.664 | 0.66% |

The L4 serpentine axial velocity (U_y) was sampled across the first straight pass at y = 15 mm from the inlet plane, z = 0.5 mm (mid-depth), over x = −0.45 to +0.45 mm. Comparison with the fully developed square-duct profile gives a normalized RMSE of approximately 3.69%, relative to the analytical maximum velocity.

![Velocity profile verification](figures/velocity_profile_comparison_L4.png)

These comparisons verify the numerical treatment of laminar duct flow. They do not constitute experimental validation of the serpentine pressure drop.

## 5. CFD results

### Velocity distribution

![Velocity comparison](figures/velocity_contour_comparison.png)

The velocity distributions exhibit developed channel-flow profiles along straight sections and local redistribution near the bends.

### Pressure distribution

![Pressure comparison](figures/pressure_contour_comparison.png)

The overall pressure drop decreases as the land width increases and the channel length decreases.

### PTL wall shear stress

![PTL shear stress comparison](figures/ptl_shear_contour_comparison.png)

Higher local shear stresses occur near several channel bends. The 3.3 mm geometry produces the highest area-weighted mean shear stress among the investigated designs.

### Hydraulic comparison

| Land width (mm) | Pressure drop (Pa) | Hydraulic power (µW) | Mean PTL shear (Pa) |
|---:|---:|---:|---:|
| 0.7 | 371.64 | 30.97 | 0.26242 |
| 1.4 | 283.81 | 23.65 | 0.27041 |
| 3.3 | 195.46 | 16.29 | 0.28309 |
| 6.2 | 138.64 | 11.55 | 0.27805 |

![Hydraulic comparison](figures/flowfield_comparison.png)

The 6.2 mm design reduces the total pressure drop by 62.70% relative to the reference geometry, but the path length also falls from 323 to 108 mm. The pressure drop per metre increases from 1.15 to 1.28 kPa/m (approximately 11.6%).

At 5 mL/min, ideal hydraulic power drops from 30.97 to 11.55 µW. For context, the measured reference F1 cell voltage of 1.924 V at 6 A/cm² and 5 cm² corresponds to 57.72 W electrical input. The water-side hydraulic saving is negligible relative to that electrical input. This is a single-cell scale comparison and excludes pump efficiency, manifolds, auxiliary loads and gas-liquid flow.

## 6. Hydraulic and electrochemical design comparison

Experimental cell voltages for three different PTL materials are combined with the calculated single-phase pressure drops.

The nominal Pareto comparison minimizes pressure drop and experimental cell voltage separately for each PTL using the reported mean voltages. These are not comparable energy objectives: at 30 A, a 1 mV voltage change corresponds to 30 mW, about 1,545 times the entire 0.01942 mW hydraulic saving. Voltage dominates the energy comparison at this flow rate. Pressure drop and shear may still be useful as hydraulic descriptors for oxygen removal and longer channels or stacks, but no gas-liquid transport or scale-up result is established here.

![Design optimization](figures/design_optimization.png)

The open circles in the left panel identify nominal Pareto-optimal configurations. Error bars represent the reported experimental standard deviations.

| PTL | Nominal non-dominated land widths (mm) |
|---|---|
| F1 | 6.2 |
| F2 | 0.7, 3.3, 6.2 |
| S | 0.7, 1.4, 3.3, 6.2 |

All available non-dominated configurations are listed; no unique F2 or S geometry is selected without a documented performance criterion. Voltage uncertainty is shown in the figure, so the nominal ranking does not establish statistically significant differences.

The experimental results for PTL S show a substantial voltage increase at 6.2 mm. Therefore, a geometry giving low hydraulic resistance does not necessarily give low electrical energy consumption. These are nominal Pareto candidates rather than a system-energy optimum. At 6 A/cm², oxygen removal and multiphase transport through the PTL require assessment before a final geometry recommendation.

## 7. Repository structure

    openfoam/meshes/ Reference L1 UNV mesh
    openfoam/        Solver setup and analytical verification cases
    python/          Physical models, data processing and optimization
    postprocessing/  Saved ParaView state
    validation/      Experimental reference data
    results/         Numerical results, convergence and verification logs
    figures/         CFD contours and quantitative comparisons

## 8. Reproducing the calculations

### Software

- Python
- SALOME 9.16.0
- OpenFOAM v2312
- ParaView 6.1.1
- Ubuntu under Windows Subsystem for Linux

Install the Python dependencies:

```bash
pip install -r requirements.txt
```

The thermodynamic and electrochemical calculations can be reproduced using the scripts in the `python` directory.

The repository includes the 0.7 mm land-width L1 hexahedral mesh (`openfoam/meshes/serpentine_07mm_hex_L1.unv`, 20,720 cells). The L1 case gave a pressure drop of 305.19 Pa in the mesh study; the main flow-field results use L4. Finer meshes and other geometries are retained locally.

To reproduce the included L1 case, initialize OpenFOAM v2312, set `REPO` to the absolute path of this repository, and run in a new case directory without spaces:

```bash
REPO="$HOME/pem-electrolyzer-cfd"
mkdir "$HOME/OpenFOAM/pem_reference_L1"
cd "$HOME/OpenFOAM/pem_reference_L1"
cp "$REPO/openfoam/meshes/serpentine_07mm_hex_L1.unv" .
ideasUnvToFoam serpentine_07mm_hex_L1.unv
transformPoints -scale 0.001
CASE_DIR="$PWD" bash "$REPO/openfoam/setup_single_phase.sh" L1
checkMesh -allTopology -allGeometry
simpleFoam
```

The mesh coordinates are in millimetres and are scaled to metres once during import. The setup defines the boundary conditions, wall patches, material properties and solver settings. This clean-checkout workflow has not yet been rerun. The published L4 comparison cannot be reproduced from the L1 mesh alone.

The straight-duct verification cases contain the blockMesh dictionaries and solver settings.

ParaView was used for field visualization, including scripted contour exports. The export helpers are retained locally; the saved ParaView state and figures are included.

The repository includes the exported L1 mesh, solver setup, straight-duct verification cases, physical calculation code, convergence records and processed results. Higher-resolution meshes, SALOME study files and local preparation/export tools are not included.

## 9. Model limitations

- Oxygen generation, bubble transport and two-phase flow are not resolved.
- The porous structure, permeability and saturation of the PTL are not included in the CFD domain.
- Experimental electrochemical performance is evaluated separately from the CFD model.
- Hydrogen production calculations assume 100% Faradaic efficiency.
- Hydraulic pumping power excludes pump inefficiency and other auxiliary loads.
- Mesh refinement was investigated for the reference geometry rather than independently for all four designs.

## Reference

Matthias F. Ernst, Charlotte Schriever, Carina Schramm, Matthias Kornherr, Jannik Birkholz and Hubert A. Gasteiger (2026).

*Correlating Flow Field Geometry and Porous Transport Layer Properties for Efficient PEM Water Electrolysis.*

Journal of The Electrochemical Society, 173, 114501.

https://doi.org/10.1149/1945-7111/ae7193
