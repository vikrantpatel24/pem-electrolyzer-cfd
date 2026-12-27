from pathlib import Path
import csv
import re
import matplotlib.pyplot as plt

root = Path(__file__).resolve().parents[1]
folder = root / "results/flowfield_comparison"
rho = 971.8

designs = [
    (0.7, "0p7mm", 323, 559440),
    (1.4, "1p4mm", 237, 410544),
    (3.3, "3p3mm", 151, 261216),
    (6.2, "6p2mm", 108, 187344),
]

with open(folder / "ptl_shear_comparison.csv") as f:
    shear = {
        float(r["land_width_mm"]): r
        for r in csv.DictReader(f)
    }

rows = []

def final_value(pattern, text):
    matches = re.findall(pattern, text)
    if not matches:
        raise ValueError(f"Missing log entry: {pattern}")
    return float(matches[-1])


for land, tag, length, cells in designs:

    if land == 0.7:
        log = (
            root / "results/mesh_convergence/logs"
            / "L4_simpleFoam.log"
        )
    else:
        log = folder / tag / "log.simpleFoam"

    text = log.read_text()

    if "SIMPLE solution converged" not in text:
        raise ValueError(f"Unconverged case: {tag}")

    p_in = final_value(
        r"areaAverage\(inlet\) of p = (\S+)", text
    )

    p_out = final_value(
        r"areaAverage\(outlet\) of p = (\S+)", text
    )

    q_in = abs(final_value(
        r"sum\(inlet\) of phi = (\S+)", text
    ))

    q_out = abs(final_value(
        r"sum\(outlet\) of phi = (\S+)", text
    ))

    iterations = int(final_value(
        r"SIMPLE solution converged in (\d+) iterations",
        text
    ))

    dp = rho * (p_in - p_out)
    power = dp * q_in

    rows.append({
        "land_width_mm": land,
        "channel_length_mm": length,
        "hex_cells": cells,
        "iterations": iterations,
        "pressure_drop_Pa": dp,
        "pumping_power_uW": power * 1e6,
        "pressure_gradient_Pa_per_m": dp / (length * 1e-3),
        "flow_rate_ml_min": q_in * 60 * 1e6,
        "flow_imbalance_percent":
            abs(q_in - q_out) / q_in * 100,
        "ptl_area_mm2": float(shear[land]["ptl_area_mm2"]),
        "mean_shear_Pa": float(shear[land]["mean_shear_Pa"]),
        "max_shear_Pa": float(shear[land]["max_shear_Pa"]),
        "min_shear_Pa": float(shear[land]["min_shear_Pa"]),
    })

reference = rows[0]["pressure_drop_Pa"]

for row in rows:
    row["pressure_drop_reduction_percent"] = 100 * (
        1 - row["pressure_drop_Pa"] / reference
    )

with open(folder / "flowfield_summary.csv", "w", newline="") as f:
    writer = csv.DictWriter(f, fieldnames=list(rows[0]))
    writer.writeheader()
    writer.writerows(rows)

plt.rcParams.update({
    "font.size": 11,
    "axes.labelsize": 12,
    "axes.titlesize": 12,
    "axes.spines.top": False,
    "axes.spines.right": False,
})

labels = [str(r["land_width_mm"]) for r in rows]

fig, axes = plt.subplots(2, 2, figsize=(11, 8))

plots = [
    ("pressure_drop_Pa",
     "Pressure drop [Pa]", ".1f"),

    ("pumping_power_uW",
     "Hydraulic pumping power [µW]", ".2f"),

    ("mean_shear_Pa",
     "Mean PTL shear stress [Pa]", ".4f"),

    ("pressure_gradient_Pa_per_m",
     "Pressure drop per unit length [Pa/m]", ".1f"),
]

for ax, (key, ylabel, fmt) in zip(axes.flat, plots):

    values = [r[key] for r in rows]

    bars = ax.bar(
        labels, values,
        color="#35618D",
        edgecolor="#183B59",
        width=0.58
    )

    ax.bar_label(
        bars,
        labels=[format(v, fmt) for v in values],
        padding=4
    )

    ax.set_xlabel("Land width [mm]")
    ax.set_ylabel(ylabel)
    ax.set_ylim(0, max(values) * 1.18)

    ax.grid(axis="y", alpha=0.2)
    ax.set_axisbelow(True)

fig.tight_layout()

output = root / "figures/flowfield_comparison.png"

fig.savefig(output, dpi=300, bbox_inches="tight")

print("Saved:", folder / "flowfield_summary.csv")
print("Saved:", output)

plt.show()
