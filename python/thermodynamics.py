import numpy as np
from CoolProp.CoolProp import PropsSI

# Constants
F = 96485.0
R = 8.31446

# Reference and operating conditions
T_ref = 298.15
T = 353.15
p_ref = 100000.0
p = 100000.0

# Standard reaction properties
delta_H_ref = 285830.0      # J/mol
delta_G_ref = 237130.0      # J/mol

delta_S_ref = (delta_H_ref - delta_G_ref) / T_ref

# Approximate molar heat capacities
Cp_H2 = 28.84
Cp_O2 = 29.38
Cp_H2O = 75.30             # J/(mol K)

delta_Cp = Cp_H2 + 0.5 * Cp_O2 - Cp_H2O

# Temperature correction
delta_H = delta_H_ref + delta_Cp * (T - T_ref)

delta_S = delta_S_ref + delta_Cp * np.log(T / T_ref)

delta_G = delta_H - T * delta_S

# Standard-state voltages at operating temperature
E_rev = delta_G / (2 * F)
E_tn = delta_H / (2 * F)

# Water vapour saturation pressure
p_sat = PropsSI("P", "T", T, "Q", 0, "Water")

# Saturated product gas partial pressures
p_H2 = p - p_sat
p_O2 = p - p_sat

# Nernst correction
E_nernst = E_rev + (R * T / (2 * F)) * np.log(
    (p_H2 / p_ref) * np.sqrt(p_O2 / p_ref)
)

print(f"Temperature:              {T:.2f} K")
print(f"Reaction enthalpy:        {delta_H / 1000:.4f} kJ/mol")
print(f"Gibbs free energy:        {delta_G / 1000:.4f} kJ/mol")
print(f"Reversible voltage:       {E_rev:.4f} V")
print(f"Thermoneutral voltage:     {E_tn:.4f} V")
print(f"Nernst voltage:           {E_nernst:.4f} V")