from pathlib import Path
from math import ceil, floor
import gc
import paraview.simple as pv

pv._DisableFirstRenderCameraReset()

root = Path(__file__).resolve().parents[1]
output = root / "figures/flowfield_contours"
output.mkdir(parents=True, exist_ok=True)

base = Path(
    r"\\wsl.localhost\Ubuntu-24.04\home\vikrant24"
    r"\OpenFOAM\pem-electrolyzer-cfd\cases"
)

rho = 971.8

designs = [
    (0.7, "07mm", "serpentine_L4.foam", 525),
    (1.4, "1p4mm", "serpentine_1p4mm.foam", 658),
    (3.3, "3p3mm", "serpentine_3p3mm.foam", 478),
    (6.2, "6p2mm", "serpentine_6p2mm.foam", 565),
]

# Verify all paths before processing

for land, tag, filename, time in designs:

    path = base / f"serpentine_{tag}_hex_L4" / filename

    if not path.is_file():
        raise FileNotFoundError(path)


# Configure common rendering view

view = pv.GetActiveViewOrCreate("RenderView")

view.UseColorPaletteForBackground = 0
view.BackgroundColorMode = "Single Color"
view.Background = [1, 1, 1]
view.OrientationAxesVisibility = 0
view.CameraParallelProjection = 1

layout = pv.GetLayout(view)
layout.SetSize(1500, 1200)


# Open an OpenFOAM case

def open_case(tag, filename, time, region, arrays):

    path = base / f"serpentine_{tag}_hex_L4" / filename

    reader = pv.OpenFOAMReader(
        FileName=str(path).replace("\\", "/")
    )

    reader.MeshRegions = [region]
    reader.CellArrays = arrays
    reader.Createcelltopointfiltereddata = 1
    reader.Adddimensionalunitstoarraynames = 0

    reader.UpdatePipelineInformation()

    scene = pv.GetAnimationScene()
    scene.UpdateAnimationUsingDataTimeSteps()
    scene.AnimationTime = time

    view.ViewTime = time

    reader.UpdatePipeline(time)

    return reader


# Midplane velocity and pressure

def fluid_pipeline(tag, filename, time):

    reader = open_case(
        tag, filename, time,
        "internalMesh", ["U", "p"]
    )

    mid = pv.Slice(Input=reader)

    mid.SliceType = "Plane"
    mid.SliceType.Origin = [0, 0, 0.0005]
    mid.SliceType.Normal = [0, 0, 1]

    mid.UpdatePipeline(time)

    pressure = pv.Calculator(Input=mid)

    pressure.AttributeType = "Point Data"
    pressure.ResultArrayName = "pressure_Pa"
    pressure.Function = "971.8*p"

    pressure.UpdatePipeline(time)

    return reader, mid, pressure


# PTL wall shear stress

def shear_pipeline(tag, filename, time):

    reader = open_case(
        tag, filename, time,
        "patch/ptl_interface",
        ["wallShearStress"]
    )

    calc = pv.Calculator(Input=reader)

    calc.AttributeType = "Cell Data"
    calc.ResultArrayName = "wall_shear_Pa"
    calc.Function = "971.8*mag(wallShearStress)"

    calc.UpdatePipeline(time)

    return reader, calc


# Determine common color ranges

u_max = 0.20
p_min = 0.0
p_max = 375.0
tau_max = 1.25

print("\nChecking contour ranges ...")

for land, tag, filename, time in designs:

    reader, mid, calc = fluid_pipeline(
        tag, filename, time
    )

    u_range = calc.PointData["U"].GetRange(-1)
    p_range = calc.PointData["pressure_Pa"].GetRange()

    u_max = max(u_max, u_range[1])
    p_min = min(p_min, p_range[0])
    p_max = max(p_max, p_range[1])

    print(
        f"{land} mm: "
        f"Umax = {u_range[1]:.5f} m/s, "
        f"pressure = {p_range}"
    )

    pv.Delete(calc)
    pv.Delete(mid)
    pv.Delete(reader)

    gc.collect()

    reader, calc = shear_pipeline(
        tag, filename, time
    )

    tau_range = calc.CellData["wall_shear_Pa"].GetRange()
    tau_max = max(tau_max, tau_range[1])

    pv.Delete(calc)
    pv.Delete(reader)

    gc.collect()

# Round ranges upward for consistent legends

u_max = ceil(u_max / 0.01) * 0.01
p_min = floor(p_min / 10) * 10
p_max = ceil(p_max / 25) * 25
tau_max = ceil(tau_max / 0.05) * 0.05

print("\nCOMMON COLOR RANGES")
print("Velocity:", 0, u_max)
print("Pressure:", p_min, p_max)
print("Shear:", 0, tau_max)


# Fixed camera settings

def configure_camera(source):

    bounds = source.GetDataInformation().GetBounds()

    cx = (bounds[0] + bounds[1]) / 2
    cy = (bounds[2] + bounds[3]) / 2
    cz = (bounds[4] + bounds[5]) / 2

    # Leave space for the common color legend
    cx += 0.003

    view.CameraFocalPoint = [cx, cy, cz]
    view.CameraPosition = [cx, cy, cz + 0.1]
    view.CameraViewUp = [0, 1, 0]
    view.CameraParallelScale = 0.015


# Common rendering and export function

def export_contour(
    source,
    field,
    association,
    title,
    color_range,
    preset,
    filename,
    land,
    vector=False
):

    display = pv.Show(source, view)
    display.Representation = "Surface"

    if vector:
        pv.ColorBy(
            display, (association, field, "Magnitude")
        )
    else:
        pv.ColorBy(
            display, (association, field)
        )

    lut = pv.GetColorTransferFunction(field)

    lut.ApplyPreset(preset, True)
    lut.AutomaticRescaleRangeMode = "Never"
    lut.RescaleTransferFunction(*color_range)

    display.SetScalarBarVisibility(view, True)

    bar = pv.GetScalarBar(lut, view)
    bar.Title = title
    bar.ComponentTitle = ""

    bar.TitleColor = [0, 0, 0]
    bar.LabelColor = [0, 0, 0]

    bar.TitleFontSize = 17
    bar.LabelFontSize = 15

    bar.WindowLocation = "Any Location"
    bar.Position = [0.83, 0.22]
    bar.ScalarBarLength = 0.55

    # Figure annotation

    label = pv.Text()
    label.Text = f"Land width: {land} mm"

    label_display = pv.Show(label, view)

    label_display.WindowLocation = "Upper Left Corner"
    label_display.Color = [0, 0, 0]
    label_display.FontSize = 20

    configure_camera(source)

    pv.Render(view)

    destination = output / filename

    pv.SaveScreenshot(
        str(destination),
        view,
        ImageResolution=[1800, 1440]
    )

    print("Saved:", destination.name)

    display.SetScalarBarVisibility(view, False)

    pv.Hide(source, view)
    pv.Hide(label, view)
    pv.Delete(label)


# Export all twelve contours

for land, tag, filename, time in designs:

    print(f"\nPROCESSING {land} mm")

    reader, mid, calc = fluid_pipeline(
        tag, filename, time
    )

    # Velocity magnitude

    export_contour(
        source=calc,
        field="U",
        association="POINTS",
        title="Velocity magnitude [m/s]",
        color_range=(0, u_max),
        preset="Viridis",
        filename=f"velocity_{tag}_L4.png",
        land=land,
        vector=True
    )

    # Gauge pressure

    export_contour(
        source=calc,
        field="pressure_Pa",
        association="POINTS",
        title="Gauge pressure [Pa]",
        color_range=(p_min, p_max),
        preset="Cool to Warm",
        filename=f"pressure_{tag}_L4.png",
        land=land
    )

    pv.Delete(calc)
    pv.Delete(mid)
    pv.Delete(reader)

    gc.collect()

    # Wall shear stress

    reader, calc = shear_pipeline(
        tag, filename, time
    )

    export_contour(
        source=calc,
        field="wall_shear_Pa",
        association="CELLS",
        title="PTL wall shear stress [Pa]",
        color_range=(0, tau_max),
        preset="Viridis",
        filename=f"wall_shear_{tag}_L4.png",
        land=land
    )

    pv.Delete(calc)
    pv.Delete(reader)

    gc.collect()

print("\nAll contour exports completed.")
print("Output directory:", output)
