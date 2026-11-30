# Thermal deformation & stress: read temperatures from rad.frd, then static step in CalculiX.
# Case A: heat only.  Case B: heat + 540 N wall load.
import os, sys, json, subprocess, math
import numpy as np

OUT = os.path.abspath(os.environ.get("CAD_OUT", "out"))
CCX = os.environ.get("CCX", os.path.join(os.environ.get("LOCALAPPDATA", ""), "Programs", "FreeCAD 1.1", "bin", "ccx.exe"))
SRC = sys.argv[1] if len(sys.argv) > 1 else os.path.join(OUT, "Mesh_thermal.inp")
WORK = os.path.join(OUT, "rad")                    # rad.frd lives here
TREF = 300.0

lines = open(SRC, encoding="utf-8", errors="ignore").read().splitlines()
i_step = [i for i, l in enumerate(lines) if l.startswith("*STEP")][0]
head = lines[:i_step]
# expansion reference temperature -> 300 K
for k, l in enumerate(head):
    if l.upper().startswith("*EXPANSION"):
        head[k] = "*EXPANSION, ZERO=%g" % TREF

# parse nodes, elems
nodes, elems, mode = {}, {}, None
for ln in head:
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

# wall (x=0) outer faces for the mechanical load
FACES = {1: (0, 1, 2), 2: (0, 3, 1), 3: (1, 3, 2), 4: (2, 3, 0)}
cnt = {}
for e, nn in elems.items():
    for fn, idx in FACES.items():
        cnt.setdefault(frozenset(nn[k] for k in idx), []).append((e, fn))
wall = [lst[0] for key, lst in cnt.items() if len(lst) == 1 and all(abs(nodes[n][0]) < 1e-6 for n in key)]
bottom_nodes = [n for n, c in nodes.items() if abs(c[2]) < 1e-6]
print("wall faces", len(wall), "bottom nodes", len(bottom_nodes))

def run(name, with_load):
    inp = list(head)
    inp += ["*STEP", "*STATIC", "*BOUNDARY"]
    inp += ["%d,1,3" % n for n in bottom_nodes]
    inp += ["*TEMPERATURE, FILE=rad.frd, BSTEP=1, ESTEP=1"]
    if with_load:
        inp += ["*DLOAD"] + ["%d,P%d,0.15" % (e, fn) for e, fn in wall]
    inp += ["*NODE FILE", "U", "*EL FILE", "S", "*END STEP"]
    open(os.path.join(WORK, name + ".inp"), "w").write("\n".join(inp) + "\n")
    r = subprocess.run([CCX, name], cwd=WORK, capture_output=True, text=True)
    print(name, "ccx return", r.returncode, r.stdout[-200:].replace("\n", " "))
    frd = open(os.path.join(WORK, name + ".frd"), errors="ignore").read().splitlines()
    U, S, blk = {}, {}, None
    for ln in frd:
        if ln.startswith(" -4"):
            blk = ln.split()[1]
            continue
        if ln.startswith(" -3"):
            blk = None
        if ln.startswith(" -1") and blk in ("DISP", "STRESS"):
            n = int(ln[3:13])
            v = [float(ln[13 + 12 * k:25 + 12 * k]) for k in range((len(ln) - 13) // 12)]
            (U if blk == "DISP" else S)[n] = v
    ids = sorted(U)
    disp = {n: math.sqrt(sum(x * x for x in U[n][:3])) for n in ids}
    vm = {}
    for n in ids:
        sx, sy, sz, sxy, syz, szx = S[n][:6]
        vm[n] = math.sqrt(0.5 * ((sx - sy) ** 2 + (sy - sz) ** 2 + (sz - sx) ** 2) + 3 * (sxy ** 2 + syz ** 2 + szx ** 2))
    res = {"case": name, "max_disp_mm": max(disp.values()), "max_vonmises_MPa": max(vm.values()),
           "safety_factor_S235": 235.0 / max(vm.values())}
    print(res)
    json.dump({"nodes": {str(n): list(nodes[n]) for n in ids}, "ids": ids,
               "vm": [vm[n] for n in ids], "disp": [disp[n] for n in ids]},
              open(os.path.join(OUT, name + "_nodes.json"), "w"))
    return res

out = {"heat_only": run("tstress_heat", False), "heat_plus_load": run("tstress_both", True)}
json.dump(out, open(os.path.join(OUT, "thermal_stress_results.json"), "w"), indent=2)
