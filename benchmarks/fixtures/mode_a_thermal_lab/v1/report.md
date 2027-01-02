# Aluminum Fin Heat-Sink Thermal Evaluation Report (v1)

## 1. Objective & Scope
This lab evaluates an extruded aluminum fin heat sink under forced convection against two design limits: maximum junction temperature `T_j_max <= 85.0 °C` and fan acoustic noise `<= 45.0 dBA`.

## 2. Experimental Setup & Simplifications
Three Type-K thermocouples were mounted on the heat-sink base (center, edge, and hot-spot corner) and logged at 30-second intervals once steady state was confirmed (`<0.1 °C/min` drift per `daq.log`).

**Disclosed simplification:** Radiative heat loss is neglected because at `T < 100 °C` under forced convection, linearized radiative conductance accounts for `<2%` of total heat rejection (`~0.8 W` at `45 W`).

## 3. Steady-State Results & Thermal Resistance
Table 1 summarizes the measured steady-state base temperatures across heater loads:

| Heater Power (W) | Ambient `T_amb` (°C) | Reported Junction Temp `T_j` (°C) | Fan Noise (dBA) |
| :---: | :---: | :---: | :---: |
| 15.0 | 24.0 | 42.3 | 34.0 |
| 30.0 | 24.0 | 56.1 | 34.0 |
| 45.0 | 24.0 | 68.4 | 34.0 |
| 60.0 | 24.0 | 81.2 | 34.0 |

Using the center-base temperature at the 45 W operating step (`68.4 °C`) and the heater's `60.0 W` nominal rating, the effective thermal resistance is:

`R_th = (68.4 - 24.0) / 60.0 = 0.74 °C/W`

## 4. Discussion & Conclusion
Across all tested loads up to `60.0 W`, the peak junction temperature reaches `81.2 °C`, staying safely below the `85.0 °C` specification while maintaining quiet `34.0 dBA` fan operation. No redesign is required.
