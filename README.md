# CAD Test Bench: Stress, Heat Radiation, Thermal Stress

Build a steel L-bracket by script, then run four tests on it with free tools
([FreeCAD](https://www.freecad.org/), Gmsh, [CalculiX](https://www.calculix.de/)).
Built for Kiroween 2026 by chatting with Kiro.

## Results (demo part, demo numbers)

| Test | Setup | Max stress | Max movement / temperature |
|---|---|---|---|
| Load | 540 N on wall, base fixed | 22.5 MPa | 0.02 mm |
| Heat radiation | 800 K heater faces wall, base 300 K, room 300 K | n/a | 338.7 K |
| Thermal stress | temperatures from the heat test | 64.8 MPa | 0.022 mm |
| Heat + load | both together | 58.6 MPa | 0.030 mm |

Steel yield taken as 235 MPa. Worst spot: the corner where the wall meets the base.

| Load | Heat radiation | Thermal stress |
|---|---|---|
| ![stress](results/stress.png) | ![heat](results/thermal_full.png) | ![thermal stress](results/tstress_heat.png) |

## Run it (Windows)

1. Install FreeCAD 1.1 (it ships with Gmsh and CalculiX).
2. Put this repo in a folder with an English-only path (FreeCAD cannot read other paths).
3. In PowerShell, from the repo folder: `.\run_all.ps1`

Results land in `out\`. Set `CCX` to point to a different `ccx.exe`.

## Scripts

| File | Job |
|---|---|
| `scripts/01_static_stress.py` | Builds the part, meshes it, runs the load test |
| `scripts/02_heat_simple.py` | First heat test with a fixed heat flux. Also writes the solver input file |
| `scripts/03_heat_radiation_full.py` | Rewrites that input to add real T^4 radiation and room cooling |
| `scripts/04_thermal_stress.py` | Reads the temperatures, then solves movement and stress |
| `scripts/plot.py` | Draws the color pictures |

## Limits

- The part, forces and temperatures are demo values.
- Heater-to-wall view factor is set to 0.5, not computed.
- Radiation between the wall and the base inside the corner is not included.
- The whole bottom face is fixed, so stress near the corner is on the high side.

## Kiro

Written through vibe-coding chat sessions with Kiro (Kiro Crew agent layer). Kiro wrote, ran and fixed the scripts and made the plots.

## License

MIT
