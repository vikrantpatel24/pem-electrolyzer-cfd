from pathlib import Path

import pandas as pd
import matplotlib.pyplot as plt

from thermodynamics import E_tn, delta_H_ref

root = Path(__file__).resolve().parents[1]

df = pd.read_csv(
    root / "results/polarization_comparison.csv"
)

F = 96485.0
M_H2 = 2.01588e-3       # kg/mol
A_cell = 5.0            # cm²

j = df["j_A_cm2"]
E_cell = df["E_model_V"]

# Electrical current and power
I = j * A_cell
P_el = I * E_cell

# Hydrogen production
n_H2 = I / (2 * F)
m_H2 = n_H2 * M_H2

# Specific electrical energy consumption
SEC = P_el / (m_H2 * 3.6e6)

# HHV efficiency
eta_HHV = n_H2 * delta_H_ref / P_el * 100

# Simplified isothermal heat balance
Q_heat = I * (E_cell - E_tn)

df["current_A"] = I
df["power_W"] = P_el
df["hydrogen_g_h"] = m_H2 * 3600 * 1000
df["SEC_kWh_kg"] = SEC
df["efficiency_HHV_percent"] = eta_HHV
df["heat_generation_W"] = Q_heat

df.to_csv(
    root / "results/energy_analysis.csv",
    index=False
)

print(df[[
    "j_A_cm2",
    "hydrogen_g_h",
    "SEC_kWh_kg",
    "efficiency_HHV_percent",
    "heat_generation_W"
]].to_string(index=False))

fig, ax = plt.subplots(2, 2, figsize=(10, 7))

plots = [
    (m_H2 * 3600 * 1000, "Hydrogen production [g/h]"),
    (SEC, "Energy consumption [kWh/kg H2]"),
    (eta_HHV, "HHV efficiency [%]"),
    (Q_heat, "Heat generation [W]")
]

for axis, (values, ylabel) in zip(ax.flat, plots):
    axis.plot(j, values, "o-", color="navy")
    axis.set_xlabel("Current density [A/cm²]")
    axis.set_ylabel(ylabel)
    axis.grid(alpha=0.3)

plt.tight_layout()

plt.savefig(
    root / "figures/energy_analysis.png",
    dpi=300
)

plt.show()