"""S4-Vorpruefung (automatisiert, ersetzt die Sichtpruefung nicht): Masse der Dozenten-Oberflaeche."""
import json, os, sys, tempfile, threading, time
from pathlib import Path
os.environ["LOCALAPPDATA_ECHT"] = os.environ["LOCALAPPDATA"]
projekt = Path(sys.argv[1]).resolve(); aus = Path(sys.argv[2])
sys.path.insert(0, str(projekt / "tests" / "dozent"))
import gui_selbsttest as g
JS = """(() => {
 const sichtbar = e => { const r = e.getBoundingClientRect(); return r.width > 0 && r.height > 0; };
 const rollbar = e => { for (let p = e.parentElement; p; p = p.parentElement) {
   const s = getComputedStyle(p); if (['auto','scroll'].includes(s.overflowX) && p !== document.body && p !== document.documentElement) return p.className || p.id || p.tagName; } return null; };
 const raus = [...document.querySelectorAll('button,input,select,textarea')].filter(sichtbar)
   .filter(e => { const r = e.getBoundingClientRect(); return r.right > innerWidth + 1 || r.left < -1; })
   .map(e => ({e: e.id || e.textContent.slice(0,25), rollbar: rollbar(e)}));
 const huellen = [...document.querySelectorAll('.tabelle-huelle')].filter(sichtbar).map(h => ({id: h.id, inhalt: h.scrollWidth, sichtbar: h.clientWidth, bildlauf: getComputedStyle(h).overflowX}));
 const abgeschnitten = [...document.querySelectorAll('button')].filter(sichtbar).filter(b => b.scrollWidth > b.clientWidth + 1).map(b => b.id || b.textContent.slice(0,25));
 return JSON.stringify({innerWidth, innerHeight, dpr: devicePixelRatio, outer: [outerWidth, outerHeight],
   seite_breite: document.documentElement.scrollWidth, seite_hoehe: document.documentElement.scrollHeight,
   ausserhalb: raus, huellen, abgeschnitten});
})()"""
erg = []
def lauf(f):
    try:
        for _ in range(100):
            if f.evaluate_js("document.getElementById('reiter-zustaende') && !document.getElementById('reiter-zustaende').disabled"): break
            time.sleep(.2)
        for name, groesse in (("max", None), ("std", (1280, 800)), ("min", (1024, 700)), ("unter_min", (600, 400))):
            if groesse:
                if name == "std": f.restore(); time.sleep(1)
                f.resize(*groesse); time.sleep(1)
            for r in ("mappings", "simulatoren", "monitor", "zustaende"):
                f.evaluate_js(f"document.getElementById('reiter-{r}').click()"); time.sleep(.7)
                erg.append({"groesse": name, "reiter": r, "pywebview": [f.width, f.height], **json.loads(f.evaluate_js(JS))})
        f.resize(1024, 700); f.evaluate_js("document.getElementById('reiter-simulatoren').click()"); time.sleep(1)
        B1 = """((b) => { const h=[...document.querySelectorAll('.tabelle-huelle')].filter(x=>x.getBoundingClientRect().width>0)[0];
          if (b) { h.style.width=b+'px'; } const kopf=document.querySelector('header'); const k0=kopf?kopf.getBoundingClientRect().left:null;
          const vorher=h.scrollLeft; h.scrollLeft=99999; const hr=h.getBoundingClientRect();
          const kn=[...h.querySelectorAll('tbody tr:first-child td:last-child button')].map(x=>{const r=x.getBoundingClientRect();return [x.textContent,r.left>=hr.left-1&&r.right<=hr.right+1]});
          const out={breite:b, inhalt:h.scrollWidth, sichtbar:h.clientWidth, gerollt:h.scrollLeft, leiste:h.offsetHeight-h.clientHeight, knoepfe:kn, kopf_unveraendert:kopf?kopf.getBoundingClientRect().left===k0:null, seite:[document.documentElement.scrollWidth,innerWidth]};
          h.scrollLeft=vorher; h.style.width=''; return JSON.stringify(out); })"""
        for b in (0, 900, 700, 500): erg.append({"b1_nachbildung": json.loads(f.evaluate_js(B1 + f"({b})"))})
        LANG = """(() => { const h=[...document.querySelectorAll('.tabelle-huelle')].filter(x=>x.getBoundingClientRect().width>0)[0];
          const z=h.querySelectorAll('tbody tr:first-child td'); z[5].textContent='mqtt-broker-im-schulnetz.gebaeudeautomation.beispiel.schule.ch:1883'; 
          return JSON.stringify({langer_broker:[h.scrollWidth,h.clientWidth], spalten:[...h.querySelectorAll('th')].map(x=>x.textContent)}); })()"""
        erg.append(json.loads(f.evaluate_js(LANG)))
    except Exception as e:
        erg.append({"fehler": repr(e)})
    finally:
        aus.write_text(json.dumps(erg, ensure_ascii=False, indent=1), encoding="utf-8")
        try: g.schliessen_mit_antwort(ok=True)
        except Exception as e: print("schliessen", e); f.destroy()
threading.Thread(target=lambda: (time.sleep(100), os._exit(2)), daemon=True).start()
with tempfile.TemporaryDirectory(prefix="s4vor_", ignore_cleanup_errors=True) as o:
    _, api, _ = g.app.vorbereiten(Path(o) / "dozent.db", monitor=g.MqttMonitor(client_klasse=g.FakeMqttClient))
    f = g.app.fenster_erstellen(api)
    g.webview.start(lauf, f)
