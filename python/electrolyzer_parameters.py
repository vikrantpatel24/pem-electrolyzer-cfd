# Physical constants
F = 96485.0             # C/mol
R = 8.31446             # J/(mol K)
M_H2O = 0.01801528      # kg/mol

# Operating conditions
T = 353.15              # K
p = 100000              # Pa
A_cell = 5e-4           # m²
Q_water = 5e-6 / 60     # m³/s
j = 1e4                 # A/m²
eta_F = 1.0

# Channel geometry
w_channel = 1e-3        # m
h_channel = 1e-3        # m
w_land = 0.7e-3         # m

# Porous transport layer F1
ptl_thickness = 234e-6
ptl_porosity = 0.69
ptl_permeability = 4.6e-12

# Electrical current
I = j * A_cell

# Molar flow rates
n_H2 = eta_F * I / (2 * F)
n_O2 = eta_F * I / (4 * F)
n_H2O = n_H2

# Water consumption
m_H2O = n_H2O * M_H2O

# Inlet velocity
A_channel = w_channel * h_channel
U_water = Q_water / A_channel

print(f"Current:             {I:.4f} A")
print(f"H2 production:       {n_H2:.6e} mol/s")
print(f"O2 production:       {n_O2:.6e} mol/s")
print(f"Water consumption:   {n_H2O:.6e} mol/s")
print(f"Water mass consumed: {m_H2O:.6e} kg/s")
print(f"Inlet velocity:      {U_water:.6f} m/s")