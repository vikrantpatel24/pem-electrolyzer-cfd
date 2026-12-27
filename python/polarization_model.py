from pathlib import Path

import numpy as np
import pandas as pd
import matplotlib.pyplot as plt

root = Path(__file__).resolve().parents[1]

df = pd.read_csv(
    root / "validation/ernst2026_polarization_F1_07mm.csv"
)

j = df["j_A_cm2"].to_numpy()
E_exp = df["E_cell_V"].to_numpy()
HFR = df["HFR_mOhm_cm2"].to_numpy() / 1000

# Calibration and test ranges
train = j <= 4.5
test = j > 4.5

# Tafel slope from Ernst et al. (2026)
b = 0.049
j_ref = 1.0

# Linear approximation of HFR
h1, h0 = np.polyfit(j[train], HFR[train], 1)

HFR_model = h0 + h1 * j

# Fit voltage intercept and residual loss coefficient
E_corrected = (
    E_exp[train]
    - j[train] * HFR[train]
    - b * np.log10(j[train] / j_ref)
)

k, a = np.polyfit(j[train], E_corrected, 1)

# Cell voltage
E_model = (
    a
    + b * np.log10(j / j_ref)
    + j * HFR_model
    + k * j
)

# Error analysis
error = E_model - E_exp

rmse_train = np.sqrt(np.mean(error[train] ** 2))
rmse_test = np.sqrt(np.mean(error[test] ** 2))

print(f"Voltage intercept: {a:.6f} V")
print(f"Residual loss coefficient: {k:.6f} ohm cm2")
print(f"Calibration RMSE: {rmse_train * 1000:.3f} mV")
print(f"Test RMSE: {rmse_test * 1000:.3f} mV")

# Save results
df["E_model_V"] = E_model
df["error_V"] = error

df.to_csv(
    root / "results/polarization_comparison.csv",
    index=False
)

# Plot
plt.figure(figsize=(8, 5))

plt.scatter(
    j[train], E_exp[train],
    color="black", label="Calibration data"
)

plt.scatter(
    j[test], E_exp[test],
    color="red", marker="s", label="Test data"
)

plt.plot(j, E_model, color="blue", label="Python model")

plt.xlabel("Current density [A/cm²]")
plt.ylabel("Cell voltage [V]")
plt.grid(alpha=0.3)
plt.legend()
plt.tight_layout()

plt.savefig(
    root / "figures/polarization_curve.png",
    dpi=300
)

plt.show()