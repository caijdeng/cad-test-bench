# Full radiation model for the bracket (CalculiX *RADIATE + *FILM, nonlinear T^4)
# Heater 800 K -> wall face (eps*F), all other free faces radiate to 300 K room + convection.
import re, sys, os, json, subprocess, shutil, glob

OUT = os.path.abspath(os.environ.get("CAD_OUT", "out"))
CCX = os.environ.get("CCX", os.path.join(os.environ.get("LOCALAPPDATA", ""), "Programs", "FreeCAD 1.1", "bin", "ccx.exe"))
SRC = sys.argv[1] if len(sys.argv) > 1 else os.path.join(OUT, "Mesh_thermal.inp")
EPS, F, TH, TA, H = 0.8, 0.5, 800.0, 300.0, 0.010   # H: 10 W/m2K in mm/t/s units

lines = open(SRC, encoding="utf-8", errors="ignore").read().splitlines()

# nodes
nodes, elems = {}, {}
mode = None
for ln in lines:
    if ln.startswith("*"):
        u = ln.upper()
        mode = "N" if u.startswith("*NODE,") else ("E" if u.startswith("*ELEMENT") else None)
        continue
    if not ln.strip():
        continue
    if mode == "N":
        p = ln.split(",")
        nodes[int(p[0])] = tuple(float(x) for x in p[1:4])
    elif mode == "E":
        p = [int(x) for x in ln.replace(" ", "").rstrip(",").split(",") if x]
        if len(p) >= 11:
            elems[p[0]] = p[1:11]
        # (continuation lines handled below)
# C3D10 may wrap onto 2 lines
if not elems:
    raise SystemExit("no elements parsed")

# heater faces = those in *DFLUX block
i0 = lines.index("*DFLUX")
heater = set()
j = i0 + 1
while j < len(lines) and not lines[j].startswith("*") and lines[j].startswith(("**",)) is False:
    p = lines[j].split(",")
    heater.add((int(p[0]), int(p[1][1:])))
    j += 1
if lines[i0 + 1].startswith("**"):
    j = i0 + 2
    while j < len(lines) and not lines[j].startswith("*"):
        if lines[j].strip():
            p = lines[j].split(",")
            heater.add((int(p[0]), int(p[1][1:])))
        j += 1
print("heater faces", len(heater))
end_dflux = j

# boundary faces
FACES = {1: (0, 1, 2), 2: (0, 3, 1), 3: (1, 3, 2), 4: (2, 3, 0)}
count = {}
for e, nn in elems.items():
    for fn, idx in FACES.items():
        key = frozenset(nn[k] for k in idx)
        count.setdefault(key, []).append((e, fn))
free = []
for key, lst in count.items():
    if len(lst) == 1:
        e, fn = lst[0]
        if (e, fn) in heater:
            continue
        zs = [nodes[n][2] for n in key]
        if max(abs(z) for z in zs) < 1e-6:      # cooled bottom face
            continue
        free.append((e, fn))
print("free faces", len(free))

new = lines[:i0]
new.append("*RADIATE")
for e, fn in sorted(heater):
    new.append("%d,R%d,%g,%g" % (e, fn, TH, EPS * F))
new.append("*RADIATE")
for e, fn in free:
    new.append("%d,R%d,%g,%g" % (e, fn, TA, EPS))
new.append("*FILM")
for e, fn in free:
    new.append("%d,F%d,%g,%g" % (e, fn, TA, H))
new += lines[end_dflux:]
work = os.path.join(OUT, "rad")
os.makedirs(work, exist_ok=True)
inp = os.path.join(work, "rad.inp")
open(inp, "w").write("\n".join(new) + "\n")

r = subprocess.run([CCX, "rad"], cwd=work, capture_output=True, text=True)
print(r.stdout[-600:])
print("ccx return", r.returncode)

# parse frd temperatures
frd = open(os.path.join(work, "rad.frd"), errors="ignore").read().splitlines()
T = {}
inblk = False
for ln in frd:
    if ln.startswith(" -4") and "NDTEMP" in ln:
        inblk = True
        continue
    if inblk and ln.startswith(" -3"):
        inblk = False
    if inblk and ln.startswith(" -1"):
        T[int(ln[3:13])] = float(ln[13:25])
vals = list(T.values())
res = {"model": "full radiation: heater 800K->wall (eps*F=%.2f), room 300K, eps=%.1f, convection 10 W/m2K" % (EPS * F, EPS),
       "T_min_K": min(vals), "T_max_K": max(vals), "nodes": len(vals)}
print(res)
json.dump(res, open(os.path.join(OUT, "thermal_full_results.json"), "w"), indent=2)
ids = sorted(T)
json.dump({"nodes": {str(k): list(nodes[k]) for k in ids}, "ids": ids, "T": [T[k] for k in ids]},
          open(os.path.join(OUT, "thermal_full_nodes.json"), "w"))

