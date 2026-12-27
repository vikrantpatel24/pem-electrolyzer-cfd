from pathlib import Path
import matplotlib.pyplot as plt
import matplotlib.image as mpimg

root = Path(__file__).resolve().parents[1]
source = root / "figures/flowfield_contours"

designs = ["07mm", "1p4mm", "3p3mm", "6p2mm"]

fields = {
    "velocity": "velocity_contour_comparison.png",
    "pressure": "pressure_contour_comparison.png",
    "wall_shear": "ptl_shear_contour_comparison.png",
}

for field, filename in fields.items():

    fig, axes = plt.subplots(2, 2, figsize=(14, 11.2))

    for ax, tag in zip(axes.flat, designs):

        path = source / f"{field}_{tag}_L4.png"

        if not path.exists():
            raise FileNotFoundError(path)

        ax.imshow(mpimg.imread(path))
        ax.axis("off")

    fig.subplots_adjust(
        left=0.01,
        right=0.99,
        bottom=0.01,
        top=0.99,
        wspace=0.02,
        hspace=0.02
    )

    output = root / "figures" / filename

    fig.savefig(
        output,
        dpi=300,
        bbox_inches="tight",
        pad_inches=0.05,
        facecolor="white"
    )

    plt.close(fig)

    print("Saved:", output.name)

print("\nAll comparison figures completed.")
