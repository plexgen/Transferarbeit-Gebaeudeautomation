"""S4-Vorpruefung (automatisiert, ersetzt die Sichtpruefung nicht): Masse der Bridge-Oberflaeche mit Attrappe."""
import ctypes, json, sys, time
from pathlib import Path
projekt = Path(sys.argv[1]).resolve(); aus = Path(sys.argv[2])
sys.path.insert(0, str(projekt / "tests" / "gui"))
import test_fenster as t
import tkinter as tk
a = ctypes.c_int(); ctypes.windll.shcore.GetProcessDpiAwareness(0, ctypes.byref(a))
root = tk.Tk(); w = t.fm.BridgeFenster(root, t.FakeBridge())
root.update()
erg = {"dpi_awareness": a.value, "tk_scaling": float(root.tk.call("tk", "scaling")),
       "bildschirm_logisch": [root.winfo_screenwidth(), root.winfo_screenheight()],
       "startgroesse": [root.winfo_width(), root.winfo_height()], "bedarf": [root.winfo_reqwidth(), root.winfo_reqheight()],
       "minsize": list(root.minsize()), "pruefungen": []}
def alle(x):
    yield x
    for k in x.winfo_children(): yield from alle(k)
def pruefe(name):
    root.update(); time.sleep(.2); root.update()
    W, H = root.winfo_width(), root.winfo_height(); rx, ry = root.winfo_rootx(), root.winfo_rooty(); raus, knapp = [], []
    for k in alle(root):
        if k is root or not k.winfo_ismapped(): continue
        x, y = k.winfo_rootx() - rx, k.winfo_rooty() - ry
        text = ""
        try: text = str(k.cget("text"))[:30]
        except tk.TclError: pass
        if x + k.winfo_width() > W + 1 or y + k.winfo_height() > H + 1 or x < 0 or y < 0: raus.append([k.winfo_class(), text])
        if k.winfo_class() in ("TButton", "TLabel") and text and (k.winfo_width() < k.winfo_reqwidth() or k.winfo_height() < k.winfo_reqheight()):
            knapp.append([k.winfo_class(), text, [k.winfo_width(), k.winfo_height()], [k.winfo_reqwidth(), k.winfo_reqheight()]])
    besch = []
    for k in alle(root):
        p = k.master
        if k is root or p is None or not k.winfo_ismapped() or not k.winfo_viewable(): continue
        if k.winfo_class() in ("Treeview", "Text", "TButton", "TLabel", "TFrame", "TCombobox", "TScrollbar"):
            while p is not None:
                dx = k.winfo_rootx() + k.winfo_width() - p.winfo_rootx() - p.winfo_width()
                dy = k.winfo_rooty() + k.winfo_height() - p.winfo_rooty() - p.winfo_height()
                if dx > 1 or dy > 1:
                    try: tx = str(k.cget("text"))[:30]
                    except tk.TclError: tx = ""
                    besch.append([k.winfo_class(), tx, p.winfo_class(), dx, dy]); break
                p = p.master
    baeume = [[k.winfo_width(), k.winfo_height()] for k in alle(root) if k.winfo_class() == "Treeview" and k.winfo_viewable()]
    erg["pruefungen"].append({"beschnitten": besch, "reiterhoehe": w.reiter.winfo_height(), "reiterbedarf": w.reiter.winfo_reqheight(), "tabellen": baeume, "fall": name, "fenster": [W, H], "ausserhalb": raus, "kleiner_als_noetig": knapp})
for name, geo in (("start", None), ("min", "760x640"), ("unter_min", "400x300")):
    if geo: root.geometry(geo)
    for i in range(3):
        w.reiter.select(i); pruefe(f"{name}/{w.reiter.tab(i, 'text')}")
root.geometry("760x640"); lang = "Fehler: " + "Verbindung abgelehnt durch die Gegenstelle " * 12
for n in ("mqtt_fehler", "knx_fehler"): w.var[n].set(lang)
w.reiter.select(0); pruefe("min/lange Meldungen")
root.geometry(""); pruefe("ohne feste Groesse/lange Meldungen")
aus.write_text(json.dumps(erg, ensure_ascii=False, indent=1), encoding="utf-8"); root.destroy()
