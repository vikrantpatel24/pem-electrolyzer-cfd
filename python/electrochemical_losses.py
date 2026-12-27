#  From Ernst et al. (2026), Table II
j = 6.0                 # A/cm²
HFR = 51.6e-3           # ohm cm²
E_cell_exp = 1.924      # V
E_ir_free_exp = 1.614   # V

# Ohmic overpotential
eta_ohm = j * HFR

# Resistance-corrected voltage
E_ir_free = E_cell_exp - eta_ohm

print(f"Ohmic loss:          {eta_ohm:.4f} V")
print(f"Calculated voltage:  {E_ir_free:.4f} V")
print(f"Experimental value:  {E_ir_free_exp:.4f} V")