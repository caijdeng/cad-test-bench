# Run with: freecadcmd run_fem.py
# L-bracket: build -> mesh -> static stress -> thermal (radiant heat flux)
import os, json, math
import FreeCAD, Part, ObjectsFem
from femmesh.gmshtools import GmshTools
from femtools import ccxtools

OUT = os.path.abspath(os.environ.get("CAD_OUT", "out"))
os.makedirs(OUT, exist_ok=True)

doc = FreeCAD.newDocument("Bracket")

# ---------- 1. geometry (mm) ----------
base = Part.makeBox(100, 60, 8)                      # base plate
wall = Part.makeBox(8, 60, 60)                       # vertical plate at x=0..8
shape = base.fuse(wall)
for x in (35, 75):                                   # two bolt holes
    h = Part.makeCylinder(5, 8, FreeCAD.Vector(x, 30, 0))
    shape = shape.cut(h)
shape = shape.removeSplitter()
part = doc.addObject("Part::Feature", "Bracket")
part.Shape = shape
doc.recompute()
S = part.Shape
print("volume mm3", S.Volume, "faces", len(S.Faces))

def find_face(pred):
    for i, f in enumerate(S.Faces):
        if pred(f):
            return "Face%d" % (i + 1)
    raise RuntimeError("face not found")

def is_plane(f):
    return f.Surface.__class__.__name__ == "Plane"

bottom = find_face(lambda f: is_plane(f) and abs(f.CenterOfMass.z) < 1e-6 and abs(f.normalAt(0, 0).z) > 0.99)
outer = find_face(lambda f: is_plane(f) and abs(f.CenterOfMass.x) < 1e-6 and abs(f.normalAt(0, 0).x) > 0.99)
print("bottom", bottom, "outer", outer)

# ---------- helper: analysis ----------
STEEL = {"Name": "Steel", "YoungsModulus": "210000 MPa", "PoissonRatio": "0.30",
         "Density": "7900 kg/m^3", "ThermalConductivity": "45 W/m/K",
         "SpecificHeat": "460 J/kg/K", "ThermalExpansionCoefficient": "12e-6 m/m/K"}

def make_mesh(ana):
    m = ObjectsFem.makeMeshGmsh(doc, "Mesh")
    m.Shape = part
    m.CharacteristicLengthMax = "5 mm"
    m.ElementOrder = "2nd"
    ana.addObject(m)
    doc.recompute()
    g = GmshTools(m)
    err = g.create_mesh()
    print("mesh err:", err, "nodes", m.FemMesh.NodeCount, "elements", m.FemMesh.VolumeCount)
    return m

results = {}

# ---------- 2. static stress ----------
ana = ObjectsFem.makeAnalysis(doc, "Static")
sol = ObjectsFem.makeSolverCalculiXCcxTools(doc, "CalculiXccxTools")
sol.AnalysisType = "static"
sol.GeometricalNonlinearity = "linear"
sol.WorkingDir = OUT
ana.addObject(sol)
mat = ObjectsFem.makeMaterialSolid(doc, "Steel")
mat.Material = STEEL
ana.addObject(mat)
fix = ObjectsFem.makeConstraintFixed(doc, "Fixed")
fix.References = [(part, bottom)]
ana.addObject(fix)
pr = ObjectsFem.makeConstraintPressure(doc, "Load")
pr.References = [(part, outer)]
pr.Pressure = "0.15 MPa"          # 0.15 MPa x 3600 mm2 = 540 N
pr.Reversed = False
ana.addObject(pr)
make_mesh(ana)
doc.recompute()
fea = ccxtools.FemToolsCcx(analysis=ana, solver=sol)
fea.update_objects()
fea.setup_working_dir()
fea.setup_ccx()
msg = fea.check_prerequisites()
print("prereq:", msg)
fea.purge_results()
fea.write_inp_file()
fea.ccx_run()
fea.load_results()
res = [o for o in ana.Group if o.isDerivedFrom("Fem::FemResultObject")]
if res:
    r = res[0]
    vm = max(r.vonMises)
    disp = max(r.DisplacementLengths)
    results["static"] = {"max_vonmises_MPa": vm, "max_disp_mm": disp,
                         "load_N": 540, "yield_MPa_S235": 235,
                         "safety_factor": 235.0 / vm}
    print("STATIC vonMises MPa", vm, "disp mm", disp)
    # dump nodal data for plotting
    nodes = r.Mesh.FemMesh.Nodes
    data = {"nodes": {str(k): [v.x, v.y, v.z] for k, v in nodes.items()},
            "ids": list(r.NodeNumbers), "vm": list(r.vonMises),
            "disp": list(r.DisplacementLengths)}
    json.dump(data, open(os.path.join(OUT, "static_nodes.json"), "w"))
else:
    print("NO STATIC RESULT")

json.dump(results, open(os.path.join(OUT, "results.json"), "w"), indent=2)
doc.saveAs(os.path.join(OUT, "bracket.FCStd"))
print("DONE")

