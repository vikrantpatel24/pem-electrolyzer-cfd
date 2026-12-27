from pathlib import Path
import pandas as pd
import matplotlib.pyplot as plt

root = Path(__file__).resolve().parents[1]

F = 96485.0
M_H2 = 2.01588e-3
A_cell = 5.0

# Load experimental and CFD data
exp = pd.read_csv(
    root / "validation/ernst2026_table_II.csv"
)

cfd = pd.read_csv(
    root / "results/flowfield_comparison/flowfield_summary.csv"
)

df = exp.merge(
    cfd,
    on="land_width_mm",
    validate="many_to_one"
)

assert len(df) == len(exp)

# Electrochemical calculations
df["current_A"] = (
    df["current_density_A_cm2"] * A_cell
)

df["electrical_power_W"] = (
    df["current_A"] * df["cell_voltage_V"]
)

df["hydrogen_kg_s"] = (
    df["current_A"] * M_H2 / (2 * F)
)

df["hydrogen_g_h"] = (
    df["hydrogen_kg_s"] * 3600 * 1000
)

df["SEC_kWh_kg"] = (
    df["electrical_power_W"]
    / (df["hydrogen_kg_s"] * 3.6e6)
)

df["SEC_std_kWh_kg"] = (
    df["cell_voltage_std_V"]
    * 2 * F / (M_H2 * 3.6e6)
)

df["HHV_efficiency_percent"] = (
    39.4 / df["SEC_kWh_kg"] * 100
)

# Hydraulic pumping contribution
df["hydraulic_power_W"] = (
    df["pumping_power_uW"] * 1e-6
)

df["hydraulic_SEC_kWh_kg"] = (
    df["hydraulic_power_W"]
    / (df["hydrogen_kg_s"] * 3.6e6)
)

df["hydraulic_power_fraction_percent"] = (
    df["hydraulic_power_W"]
    / df["electrical_power_W"] * 100
)

# Pareto analysis within each PTL material
# Based on nominal mean voltage and CFD pressure drop

df["pareto_optimal"] = True

for i, row in df.iterrows():

    group = df[df["ptl"] == row["ptl"]]

    dominated = (
        (group["pressure_drop_Pa"] <= row["pressure_drop_Pa"])
        & (group["cell_voltage_V"] <= row["cell_voltage_V"])
        & (
            (group["pressure_drop_Pa"] < row["pressure_drop_Pa"])
            | (group["cell_voltage_V"] < row["cell_voltage_V"])
        )
    ).any()

    df.loc[i, "pareto_optimal"] = not dominated

# Export results

output = (
    root / "results/flowfield_comparison/design_optimization.csv"
)

df.to_csv(output, index=False)

columns = [
    "ptl",
    "land_width_mm",
    "pressure_drop_Pa",
    "cell_voltage_V",
    "electrical_power_W",
    "hydrogen_g_h",
    "SEC_kWh_kg",
    "HHV_efficiency_percent",
    "pareto_optimal",
]

print("\nDESIGN OPTIMIZATION RESULTS\n")
print(df[columns].to_string(index=False, float_format="%.4f"))

# Plot settings

plt.rcParams.update({
    "font.size": 11,
    "axes.spines.top": False,
    "axes.spines.right": False,
})

colors = {
    "F1": "#24558A",
    "F2": "#36875B",
    "S": "#B54C36",
}

markers = {
    "F1": "o",
    "F2": "s",
    "S": "^",
}

fig, axes = plt.subplots(1, 2, figsize=(13, 5.5))

for ptl, group in df.groupby("ptl"):

    group = group.sort_values("land_width_mm")
    color = colors[ptl]
    marker = markers[ptl]

    # Pressure drop versus experimental voltage

    axes[0].errorbar(
        group["pressure_drop_Pa"],
        group["cell_voltage_V"],
        yerr=group["cell_voltage_std_V"],
        fmt=marker,
        linestyle="none",
        color=color,
        capsize=4,
        label=f"PTL {ptl}"
    )

    for _, row in group.iterrows():
        if row["pareto_optimal"]:
            axes[0].scatter(
                row["pressure_drop_Pa"],
                row["cell_voltage_V"],
                s=160,
                facecolors="none",
                edgecolors=color,
                linewidths=1.1
            )

    # Specific electrical energy consumption

    axes[1].errorbar(
        group["land_width_mm"],
        group["SEC_kWh_kg"],
        yerr=group["SEC_std_kWh_kg"],
        fmt=marker,
        linestyle="none",
        color=color,
        capsize=4,
        label=f"PTL {ptl}"
    )

axes[0].set_xlabel("CFD pressure drop [Pa]")
axes[0].set_ylabel("Experimental cell voltage [V]")
axes[0].set_title("Hydraulic-electrochemical trade-off")

axes[1].set_xlabel("Land width [mm]")
axes[1].set_ylabel("Specific energy consumption [kWh/kg H2]")
axes[1].set_title("Electrical energy requirement")
axes[1].set_xticks([0.7, 1.4, 3.3, 6.2])

for ax in axes:
    ax.grid(alpha=0.2)
    ax.legend()

fig.tight_layout()

figure = root / "figures/design_optimization.png"

fig.savefig(figure, dpi=300, bbox_inches="tight")

print("\nSaved:", output)
print("Saved:", figure)
print("Open circles indicate nominal Pareto-optimal designs.")
print("Error bars represent experimental standard deviations.")

plt.show()
