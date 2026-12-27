from paraview.simple import *

source = FindSource("CellDatatoPointData1")
old_tracer = FindSource("StreamTracer1")

view = GetActiveViewOrCreate("RenderView")

# Mid-plane slice
slice_mid = Slice(
    registrationName="StreamlineMidplane",
    Input=source
)

slice_mid.SliceType = "Plane"

slice_mid.SliceType.Origin = [
    0.01105, 0.01074645, 0.0005
]

slice_mid.SliceType.Normal = [0, 0, 1]

slice_mid.UpdatePipeline(525)

# Project velocity onto the horizontal plane
velocity = Calculator(
    registrationName="InPlaneVelocity",
    Input=slice_mid
)

velocity.AttributeType = "Point Data"
velocity.ResultArrayName = "U_in_plane"
velocity.Function = "U_X*iHat + U_Y*jHat"

velocity.UpdatePipeline(525)

# Generate surface streamlines
tracer = StreamTracer(
    registrationName="MidplaneStreamlines",
    Input=velocity,
    SeedType="Line"
)

tracer.Vectors = ["POINTS", "U_in_plane"]

tracer.SurfaceStreamlines = 1

tracer.IntegrationDirection = "FORWARD"
tracer.IntegratorType = "Runge-Kutta 4"

tracer.IntegrationStepUnit = "Length"
tracer.InitialStepLength = 2e-5

tracer.MaximumSteps = 50000
tracer.MaximumStreamlineLength = 0.4
tracer.TerminalSpeed = 1e-8

# Inlet seed points
tracer.SeedType.Point1 = [
    -0.0004, 0.000125, 0.0005
]

tracer.SeedType.Point2 = [
    0.0004, 0.000125, 0.0005
]

tracer.SeedType.Resolution = 12

tracer.UpdatePipeline(525)

# Display
if old_tracer is not None:
    Hide(old_tracer, view)

Hide(source, view)
Hide(slice_mid, view)
Hide(velocity, view)

display = Show(tracer, view)

ColorBy(display, (
    "POINTS", "U_in_plane", "Magnitude"
))

display.LineWidth = 2.0

SetActiveSource(tracer)
Render(view)

print("Streamline points:",
      tracer.GetDataInformation().GetNumberOfPoints())

termination = tracer.CellData["ReasonForTermination"]

if termination is not None:
    print("Termination range:", termination.GetRange())