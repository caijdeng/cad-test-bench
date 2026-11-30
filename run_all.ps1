# Run the whole chain on Windows. Run from the repo folder. The folder path must be English-only.
$fc = "$env:LOCALAPPDATA\Programs\FreeCAD 1.1\bin"
$env:CAD_OUT = "$PWD\out"
New-Item -ItemType Directory -Force $env:CAD_OUT | Out-Null
& "$fc\freecadcmd.exe" "$PWD\scripts\01_static_stress.py"
& "$fc\freecadcmd.exe" "$PWD\scripts\02_heat_simple.py"
& "$fc\python.exe" "$PWD\scripts\03_heat_radiation_full.py"
& "$fc\python.exe" "$PWD\scripts\04_thermal_stress.py"
& "$fc\python.exe" "$PWD\scripts\plot.py"
Write-Host "Done. See the out folder."
