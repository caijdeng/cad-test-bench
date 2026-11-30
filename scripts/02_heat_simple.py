# Thermal radiation (simplified): radiant flux from a hot heater onto the bracket wall
import os, json
import FreeCAD, Part, ObjectsFem
from femmesh.gmshtools import GmshTools
from femtools import ccxtools

OUT = os.path.abspath(os.environ.get("CAD_OUT", "out"))
doc = FreeCAD.newDocument("BracketT")
shape = Part.makeBox(100, 60, 8).fuse(Part.makeBox(8, 60, 60))
for x in (35, 75):
    shape = shape.cut(Part.makeCylinder(5, 8, FreeCAD.Vector(x, 30, 0)))
shape = shape.removeSplitter()
part = doc.addObject("Part::Feature", "Bracket")
part.Shape = shape
doc.recompute()
S = part.Shape

def find_face(pred):
    for i, f in enumerate(S.Faces):
        if pred(f):
            return "Face%d" % (i + 1)
def is_plane(f):
    return f.Surface.__class__.__name__ == "Plane"
bottom = find_face(lambda f: is_plane(f) and abs(f.CenterOfMass.z) < 1e-6 and abs(f.normalAt(0, 0).z) > 0.99)
outer = find_face(lambda f: is_plane(f) and abs(f.CenterOfMass.x) < 1e-6 and abs(f.normalAt(0, 0).x) > 0.99)

# radiant flux: q = F * eps * sigma * (Th^4 - Ta^4)
sigma = 5.670374e-8
Th, Ta, eps, F = 800.0, 300.0, 0.8, 0.5
q = F * eps * sigma * (Th**4 - Ta**4)
print("radiant flux W/m2", q)

ana = ObjectsFem.makeAnalysis(doc, "Thermal")
sol = ObjectsFem.makeSolverCalculiXCcxTools(doc, "CalculiXccxTools")
sol.AnalysisType = "thermomech"
sol.ThermoMechType = "pure heat transfer"
sol.ThermoMechSteadyState = True
sol.WorkingDir = OUT
ana.addObject(sol)
mat = ObjectsFem.makeMaterialSolid(doc, "Steel")
mat.Material = {"Name": "Steel", "YoungsModulus": "210000 MPa", "PoissonRatio": "0.30",
                "Density": "7900 kg/m^3", "ThermalConductivity": "45 W/m/K",
                "SpecificHeat": "460 J/kg/K", "ThermalExpansionCoefficient": "12e-6 m/m/K"}
ana.addObject(mat)
t = ObjectsFem.makeConstraintTemperature(doc, "Cooled")
t.References = [(part, bottom)]
t.Temperature = "300 K"
ana.addObject(t)
hf = ObjectsFem.makeConstraintHeatflux(doc, "Radiant")
hf.References = [(part, outer)]
hf.ConstraintType = "DFlux"
hf.DFlux = "%f W/m^2" % q
ana.addObject(hf)
it = ObjectsFem.makeConstraintInitialTemperature(doc, "Init")
it.initialTemperature = "300 K"
ana.addObject(it)
m = ObjectsFem.makeMeshGmsh(doc, "Mesh")
m.Shape = part
m.CharacteristicLengthMax = "5 mm"
m.ElementOrder = "2nd"
ana.addObject(m)
doc.recompute()
print("mesh err", GmshTools(m).create_mesh())
fea = ccxtools.FemToolsCcx(analysis=ana, solver=sol)
fea.update_objects()
fea.setup_working_dir()
fea.setup_ccx()
print("prereq:", fea.check_prerequisites())
fea.purge_results()
fea.write_inp_file()
import shutil; shutil.copy(fea.inp_file_name, os.path.join(OUT, "Mesh_thermal.inp"))
fea.ccx_run()
fea.load_results()
res = [o for o in ana.Group if o.isDerivedFrom("Fem::FemResultObject")]
if res:
    r = res[0]
    T = list(r.Temperature)
    out = {"radiant_flux_W_m2": q, "heater_K": Th, "ambient_K": Ta, "emissivity": eps,
           "view_factor": F, "T_min_K": min(T), "T_max_K": max(T)}
    print("THERMAL", out)
    json.dump(out, open(os.path.join(OUT, "thermal_results.json"), "w"), indent=2)
    nodes = r.Mesh.FemMesh.Nodes
    json.dump({"nodes": {str(k): [v.x, v.y, v.z] for k, v in nodes.items()},
               "ids": list(r.NodeNumbers), "T": T},
              open(os.path.join(OUT, "thermal_nodes.json"), "w"))
else:
    print("NO THERMAL RESULT")
print("DONE")
