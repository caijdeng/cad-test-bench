import os, json, numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

OUT = os.path.abspath(os.environ.get("CAD_OUT", "out"))

def plot(jsonfile, key, title, label, cmap, png, scale=1.0):
    d = json.load(open(OUT + "\\" + jsonfile))
    pts = np.array([d["nodes"][str(i)] for i in d["ids"]])
    val = np.array(d[key]) * scale
    fig = plt.figure(figsize=(12, 5.4), dpi=130)
    for k, (el, az) in enumerate([(25, -60), (25, 40)]):
        ax = fig.add_subplot(1, 2, k + 1, projection="3d")
        o = np.argsort(val) if k == 0 else np.argsort(val)
        sc = ax.scatter(pts[o, 0], pts[o, 1], pts[o, 2], c=val[o], cmap=cmap, s=7)
        ax.view_init(el, az)
        ax.set_box_aspect((100, 60, 60))
        ax.set_xlabel("X mm"); ax.set_ylabel("Y mm"); ax.set_zlabel("Z mm")
    fig.colorbar(sc, ax=fig.axes, shrink=0.7, label=label)
    fig.suptitle(title + "   (max %.2f)" % val.max(), fontsize=13)
    fig.savefig(OUT + "\\" + png)
    print("saved", png)

plot("static_nodes.json", "vm", "Static stress: 540 N on wall, base fixed", "von Mises (MPa)", "jet", "stress.png")
plot("thermal_nodes.json", "T", "Simple heat flux: 800 K heater, base 300 K", "Temperature (K)", "inferno", "thermal.png")
plot("thermal_full_nodes.json", "T", "Full radiation: 800 K heater, 300 K room", "Temperature (K)", "inferno", "thermal_full.png")
plot("tstress_heat_nodes.json", "vm", "Thermal stress only", "von Mises (MPa)", "jet", "tstress_heat.png")
plot("tstress_both_nodes.json", "vm", "Thermal stress + 540 N load", "von Mises (MPa)", "jet", "tstress_both.png")
