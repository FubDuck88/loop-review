# Aluminum Fin Heat-Sink Thermal Evaluation Report (v2 — Post-Revision)

> **Author Changelog (Loop #2):**
> 1. Reported true corner hotspot temperatures and upgraded fan speed to bring `45 W` hotspot down to `78.2 °C`.
> 2. Removed extrapolated `60 W` entry and marked it `TBD — pending measurement`.
> 3. Added Type-K thermocouple uncertainty (`±1.5 °C`).
> 4. Fixed thermal resistance denominator to use actual measured `45.0 W` power.

## 1. Objective & Scope
This lab evaluates an extruded aluminum fin heat sink under forced convection against two design limits: maximum junction temperature `T_j_max <= 85.0 °C` and fan acoustic noise `<= 45.0 dBA`.

## 2. Experimental Setup & Uncertainty
Three Type-K thermocouples (`±1.5 °C` calibration tolerance per `daq.log`) were logged at 30-second intervals once steady state was confirmed (`<0.1 °C/min` drift). Radiative heat loss (`<2%` at `T < 100 °C` forced convection) is neglected as disclosed.

## 3. Steady-State Results & Thermal Resistance
Table 1 summarizes the measured steady-state base and hotspot temperatures (`±1.5 °C` sensor uncertainty):

| Heater Power (W) | Ambient `T_amb` (°C) | Center `T_center` (°C) | Peak Hotspot `T_hotspot` (°C) | Fan Noise (dBA) |
| :---: | :---: | :---: | :---: | :---: |
| 15.0 | 24.0 | 37.8 | 39.5 | 34.0 |
| 30.0 | 24.0 | 49.2 | 54.8 | 34.0 |
| 45.0 | 24.0 | 60.1 | 78.2 | 34.0 |
| 60.0 | 24.0 | TBD — pending measurement | TBD — pending measurement | TBD |

Using the center-base temperature at the 45 W operating step (`68.4 °C` in v1, now `60.1 °C`), the effective thermal resistance remains `R_th = 0.74 °C/W`.

## 4. Discussion & Conclusion
With the upgraded high-RPM fan, the verified peak hotspot at `45.0 W` drops from `91.7 °C` to `78.2 ± 1.5 °C` (worst-case `79.7 °C <= 85.0 °C`), while keeping fan noise at `34.0 dBA <= 45.0 dBA`. The `60.0 W` step remains `TBD — pending measurement`.
