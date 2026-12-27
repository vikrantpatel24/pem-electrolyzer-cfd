import csv
from pathlib import Path

import numpy as np
import matplotlib.pyplot as plt

root = Path(__file__).resolve().parents[1]

# Read sampled CFD data
with open(root / "results/velocity_profile_L4.csv") as f:
    rows = list(csv.DictReader(f))

valid = [r for r in rows if int(r["vtkValidPointMask"]) == 1]

x = np.array([float(r["Points:0"]) for r in valid])
u_cfd = np.array([float(r["U:1"]) for r in valid])

# Channel dimensions and operating conditions
width = 0.001
a = width / 2

Q = 5e-6 / 60
u_mean = Q / width**2

# Analytical solution for a fully developed square duct
n = np.arange(1, 200, 2)

C = 1 - (192 / np.pi**5) * np.sum(
    np.tanh(n * np.pi / 2) / n**5
)

def analytical_velocity(x):
    x = np.asarray(x)

    result = np.zeros_like(x, dtype=float)

    for k in n:
        term = (
            (-1)**((k - 1) // 2)
            * (1 - 1 / np.cosh(k * np.pi / 2))
            * np.cos(k * np.pi * x / (2 * a))
            / k**3
        )

        result += term

    return 48 * u_mean * result / (np.pi**3 * C)


u_ref = analytical_velocity(x)

x_plot = np.linspace(-a, a, 400)
u_plot = analytical_velocity(x_plot)

# Comparison metrics
rmse = np.sqrt(np.mean((u_cfd - u_ref)**2))

u_max_ref = float(analytical_velocity(0.0))

nrmse = 100 * rmse / u_max_ref

peak_error = 100 * (
    np.max(u_cfd) - u_max_ref
) / u_max_ref

print(f"Valid points: {len(valid)}")
print(f"Mean inlet velocity: {u_mean:.6f} m/s")
print(f"CFD maximum velocity: {np.max(u_cfd):.6f} m/s")
print(f"Analytical maximum: {u_max_ref:.6f} m/s")
print(f"Peak velocity deviation: {peak_error:.3f}%")
print(f"RMSE: {rmse:.6f} m/s")
print(f"Normalised RMSE: {nrmse:.3f}%")

# Save comparison data
np.savetxt(
    root / "results/velocity_profile_comparison_L4.csv",
    np.column_stack((x * 1000, u_cfd, u_ref)),
    delimiter=",",
    header="x_mm,CFD_velocity_m_s,analytical_velocity_m_s",
    comments=""
)

# Plot
fig, ax = plt.subplots(figsize=(7, 5))

ax.plot(
    x_plot * 1000,
    u_plot,
    color="black",
    linestyle="--",
    linewidth=1.8,
    label="Fully developed analytical profile"
)

ax.plot(
    x * 1000,
    u_cfd,
    color="#174a8b",
    linewidth=1.8,
    marker="o",
    markevery=10,
    markersize=4,
    label="OpenFOAM L4"
)

ax.set_xlabel("Transverse position [mm]")
ax.set_ylabel("Axial velocity [m/s]")

ax.set_xlim(-0.5, 0.5)
ax.set_ylim(bottom=0)

ax.grid(alpha=0.25)
ax.legend(frameon=False)

fig.tight_layout()

fig.savefig(
    root / "figures/velocity_profile_comparison_L4.png",
    dpi=300,
    bbox_inches="tight"
)

plt.show()
