// Statusanzeige (AP14, Konzept docs/arbeitspakete/AP14_konzept_statusanzeige.md, Entscheid E38)
//
// - Nur Anzeige: einziger API-Aufruf ist statusanzeige_abrufen (eigene Lese-API des Statusfensters).
// - Abfrage im Sekundentakt (E6) als setTimeout-Kette, nie zwei Abfragen gleichzeitig.
// - Inhalte nur über createElement/textContent (neu()); kein HTML aus Daten.
// - Die Einstufungen (Stufe, LED, Balken, Datenstand) liefert Python (dozent/statusanzeige.py); hier wird nur gezeichnet.

"use strict";

const ABFRAGE_MS = 1000;
const KOMPAKT_AB = 5;                      // ab 5 angezeigten Teams kompakte Kacheln
const BRIDGE_ZEILEN_MITTEL = 6;            // 3–4 Teams: höchstens so viele Bridge-Zeilen je Kachel

const st = { bereit: false, laeuft: false, timer: null, daten: null, detail: null, fokus: null };

const el = (id) => document.getElementById(id);

function neu(tag, text, klasse) {
  const element = document.createElement(tag);
  if (text !== undefined && text !== null) element.textContent = String(text);
  if (klasse) element.className = klasse;
  return element;
}

function istE11(antwort) {
  if (antwort === null || typeof antwort !== "object" || Array.isArray(antwort)) return false;
  const schluessel = Object.keys(antwort).sort();
  if (schluessel.join(",") !== "daten,fehler,ok" || typeof antwort.ok !== "boolean") return false;
  return antwort.ok ? antwort.fehler === null : typeof antwort.fehler === "string";
}

// ------------------------------------------------------------------ Texte

const PROZESS_TEXT = { gestoppt: "gestoppt", startet: "startet", laeuft: "läuft", stoppt: "stoppt",
  neustart_geplant: "Neustart geplant", fehler: "Fehler" };
const STAND_TEXT = { veraltet: "veraltet", vor_unterbruch: "vor Unterbruch", keine_verbindung: "keine Verbindung",
  keine_daten: "keine Daten" };
const BRIDGE_STAND_TEXT = { nicht_bestaetigt: "nicht bestätigt", bridge_offline: "Bridge offline",
  keine_verbindung: "keine Verbindung" };
const LED_TEXT = { ein: "EIN", aus: "AUS", ok: "OK", stoerung: "STÖRUNG", ja: "Regen", nein: "kein Regen",
  unbekannt: "?", keine: "–" };
const STUFE_TEXT = { stoerung: "Störung", grenzwert: "Grenzwert", hinweis: "Hinweis" };
const MONITOR_TEXT = { verbunden: "verbunden", verbindet: "verbindet …", unterbrochen: "unterbrochen",
  aus: "aus (kein Broker gespeichert)", gestoppt: "gestoppt" };

function sekunden(s) {
  if (s === null || s === undefined) return "";
  return s < 60 ? Math.round(s) + " s" : Math.round(s / 60) + " min";
}

function zusatzText(eintrag) {
  const teile = [];
  if (eintrag.datenstand === "veraltet") teile.push("veraltet seit " + sekunden(eintrag.alter_s));
  else if (eintrag.datenstand && eintrag.datenstand !== "aktuell" && eintrag.datenstand !== "keine_daten") {
    teile.push(STAND_TEXT[eintrag.datenstand] || eintrag.datenstand);
  }
  if (eintrag.gespeichert) teile.push("gespeicherte Meldung");
  return teile.join(" · ");
}

// ------------------------------------------------------------------ Bausteine

function led(zustand, text, titel) {
  const span = neu("span", null, "led-eintrag");
  const punkt = neu("span", null, "led led-" + (zustand || "keine"));
  punkt.setAttribute("aria-hidden", "true");
  span.append(punkt);
  if (titel) span.append(neu("span", titel + ":"));
  span.append(neu("span", text, "led-text"));
  return span;
}

function onlineLed(titel, eintrag) {
  // eintrag: {status, quelle} oder null
  if (!eintrag) return led("keine", "unbekannt", titel);
  const s = eintrag.status;
  const z = s === "online" ? "ein" : (s === "offline" ? "aus" : "unbekannt");
  const span = led(z, s === "online" || s === "offline" ? s : "«" + s + "»", titel);
  if (eintrag.quelle === "gespeichert") span.append(neu("span", "gespeicherte Meldung", "zusatz"));
  return span;
}

function balkenElement(b, marke, band) {
  const huelle = neu("div", null, "balken" + (b && b.ausserhalb ? " ausserhalb" : ""));
  if (!b) return neu("span", "", "ohne-balken");
  const breite = b.max - b.min;
  if (band) {
    const bandEl = neu("div", null, "band");
    bandEl.style.left = (100 * (band[0] - b.min) / breite) + "%";
    bandEl.style.width = (100 * (band[1] - band[0]) / breite) + "%";
    huelle.append(bandEl);
  }
  const fuellung = neu("div", null, "fuellung");
  fuellung.style.width = (100 * b.anteil) + "%";
  huelle.append(fuellung);
  if (marke !== null && marke !== undefined) {
    const markeEl = neu("div", null, "marke");
    markeEl.style.left = (100 * (marke - b.min) / breite) + "%";
    huelle.append(markeEl);
  }
  huelle.title = "Bereich " + b.min + "–" + b.max + (b.ausserhalb ? " · Wert ausserhalb der Skala" : "");
  huelle.setAttribute("role", "img");
  huelle.setAttribute("aria-label", huelle.title);
  return huelle;
}

function wertZeile(ziel, w) {
  // w: aufbereiteter Messwert (Python)
  ziel.append(neu("span", w.bezeichnung, "wert-name"));
  const zahl = neu("span", null, "wert-zahl stand-" + w.datenstand);
  if (w.roh === null) zahl.append(neu("span", "–"));
  else {
    zahl.append(neu("span", w.roh));
    if (w.einheit) zahl.append(neu("span", w.einheit, "einheit"));
  }
  ziel.append(zahl);
  const rechts = neu("span");
  if (w.balken) {
    rechts.append(balkenElement(w.balken, w.marke, w.band));
  } else if (w.unerwartet) {
    rechts.append(neu("span", "unerwartetes Format", "zusatz"));
  } else if (w.bereich_herkunft === null) {
    rechts.append(neu("span", "ohne Balken (keine Begrenzung)", "ohne-balken"));
  }
  if (w.balken && w.balken.ausserhalb) rechts.append(neu("span", "ausserhalb Skala", "zusatz"));
  const zusatz = zusatzText(w);
  if (zusatz) rechts.append(neu("span", zusatz, "zusatz"));
  ziel.append(rechts);
}

function meldungElement(alarm) {
  const kasten = neu("div", null, "meldung stufe-" + (alarm.datenstand === "aktuell" ? alarm.stufe : "keine"));
  kasten.append(neu("span", "Meldung des Simulators", "titel"));
  const text = neu("span", alarm.text === null ? "–" : alarm.text, "text stand-" + alarm.datenstand);
  kasten.append(text);
  if (alarm.datenstand === "aktuell" && STUFE_TEXT[alarm.stufe]) {
    kasten.append(neu("span", " · Einstufung durch die Anzeige: " + STUFE_TEXT[alarm.stufe], "titel"));
  }
  const zusatz = zusatzText(alarm);
  if (zusatz) kasten.append(neu("span", zusatz, "zusatz"));
  return kasten;
}

function abgeleitetElement(alarm) {
  if (!alarm.abgeleitet || alarm.abgeleitet.length === 0) return null;
  const kasten = neu("div", null, "meldung abgeleitet");
  kasten.append(neu("span", "Einstufung durch die Anzeige (keine Meldung des Simulators)", "titel"));
  const texte = alarm.abgeleitet.map((a) => (a.art === "co2" ? "CO₂ " + a.grenze + " (" + a.wert + " ppm)"
    : "pH " + a.grenze + " (" + a.wert + ")"));
  kasten.append(neu("span", texte.join(" · "), "text"));
  return kasten;
}

function stufeDesTeams(team) {
  const a = team.simulator.alarm;
  if (a.datenstand === "aktuell" && a.stufe === "stoerung") return "stoerung";
  if ((a.datenstand === "aktuell" && a.stufe === "grenzwert") || a.abgeleitet.length > 0) return "grenzwert";
  if (a.datenstand === "aktuell" && a.stufe === "hinweis") return "hinweis";
  return null;
}

function bridgeWertElemente(w, mitDetails) {
  const teile = [neu("span", w.bezeichnung)];
  const wert = neu("span");
  if (w.darstellung === "keine") wert.append(neu("span", "noch kein Wert", "zusatz"));
  else if (w.darstellung === "led") {
    wert.append(led(w.led, w.roh));
  } else {
    const t = neu("span", w.roh + (w.einheit ? " " + w.einheit : ""), "led-text");
    wert.append(t);
    if (w.beschriftung) wert.append(neu("span", w.beschriftung, "ohne-balken"));
    if (w.unerwartet) wert.append(neu("span", "unerwartetes Format", "zusatz"));
  }
  teile.push(wert);
  const rechts = neu("span");
  if (w.darstellung === "balken") rechts.append(balkenElement(w.balken));
  if (w.darstellung !== "keine") {
    if (w.quelle === "gespeichert") rechts.append(neu("span", "gespeicherte Meldung", "zusatz"));
    if (w.veraltet) rechts.append(neu("span", BRIDGE_STAND_TEXT[w.veraltet] || w.veraltet, "zusatz"));
    else rechts.append(neu("span", "✓ bestätigt", "bestaetigt"));
  }
  teile.push(rechts);
  if (mitDetails) {
    teile.push(neu("span", w.ga + " · DPT " + w.dpt + (w.uebersetzung ? " · mit Übersetzung" : ""), "ohne-balken"));
    teile.push(neu("span", w.aktiv ? "" : "inaktiv", "ohne-balken"));
  }
  return teile;
}

// ------------------------------------------------------------------ Kachel

function kachel(team, dichte, detail) {
  const sim = team.simulator;
  const stufe = stufeDesTeams(team);
  const k = neu("article", null, "kachel" + (stufe ? " kachel-" + stufe : "")
    + (sim.datenstand !== "aktuell" ? " kachel-ohne-daten" : ""));
  k.dataset.team = String(team.nummer);
  if (!detail) {
    k.tabIndex = 0;
    k.setAttribute("role", "button");
    k.setAttribute("aria-label", "Team " + team.nummer + " – Detailansicht öffnen");
    k.addEventListener("click", () => detailOeffnen(team.nummer));
    k.addEventListener("keydown", (ereignis) => {
      if (ereignis.key === "Enter" || ereignis.key === " ") { ereignis.preventDefault(); detailOeffnen(team.nummer); }
    });
  }

  const kopf = neu("div", null, "kachel-kopf");
  kopf.append(neu("h2", "Team " + team.nummer + (team.name && team.name !== "Team " + team.nummer
    ? " · " + team.name : "")));
  if (team.hinweis) kopf.append(neu("span", team.hinweis, "kachel-hinweis-text"));
  if (stufe) kopf.append(neu("span", "▲ " + STUFE_TEXT[stufe], "kachel-hinweis-text"));
  k.append(kopf);

  const status = neu("div", null, "statuszeile");
  status.append(onlineLed("Simulator", sim.online));
  if (team.prozess) status.append(led(team.prozess === "laeuft" ? "ein" : (team.prozess === "fehler" ? "stoerung" : "aus"),
    PROZESS_TEXT[team.prozess] || team.prozess, "Prozess"));
  status.append(onlineLed("Bridge (MQTT-Verbindung)", team.bridge.status === "unbekannt" ? null
    : { status: team.bridge.status, quelle: team.bridge.quelle }));
  k.append(status);

  k.append(meldungElement(sim.alarm));
  const abgeleitet = abgeleitetElement(sim.alarm);
  if (abgeleitet) k.append(abgeleitet);

  const kompakt = dichte === "kompakt" && !detail;
  const haupt = ["schwimmhalle/temp_wasser", "schwimmhalle/temp_luft", "schwimmhalle/co2", "schwimmhalle/feuchte",
    "wasser/ph", "wasser/chlor"];
  const weitere = ["energie/strom", "energie/waerme", "energie/pv", "wetter/temp", "wetter/wind"];
  const werte = neu("div", null, "werte");
  for (const pfad of (kompakt ? haupt : haupt.concat(weitere))) wertZeile(werte, sim.messwerte[pfad]);
  k.append(werte);

  const leds = neu("div", null, "leds");
  const ledPfade = kompakt ? ["wasser/pumpe", "wasser/filter", "status/ventilator", "status/heizung"]
    : ["wasser/pumpe", "wasser/filter", "status/ventilator", "status/heizung", "wetter/regen"];
  for (const pfad of ledPfade) {
    const z = sim.zustaende[pfad];
    const text = z.led === "unbekannt" ? "«" + z.roh + "»" : LED_TEXT[z.led];
    const eintrag = led(z.led, text, z.bezeichnung);
    eintrag.classList.add("stand-" + z.datenstand);
    if (z.lebensdauer !== null) {
      eintrag.append(neu("span", z.lebensdauer + " %"));
      const b = balkenElement(z.lebensdauer_balken);
      b.style.width = "4rem";
      eintrag.append(b);
    }
    const zusatz = zusatzText(z);
    if (zusatz) eintrag.append(neu("span", zusatz, "zusatz"));
    leds.append(eintrag);
  }
  k.append(leds);

  k.append(bridgeBereich(team.bridge, kompakt, detail, dichte));

  const fuss = neu("div", null, "kachel-fuss stand-" + sim.datenstand);
  if (sim.datenstand === "keine_daten") fuss.textContent = "Keine Simulatordaten empfangen – keine aktuellen Daten";
  else if (sim.datenstand === "keine_verbindung") fuss.textContent = "Keine Verbindung zum Broker – Werte nicht aktuell";
  else if (sim.datenstand === "veraltet") fuss.textContent = "Simulatordaten veraltet – letzte vor " + sekunden(sim.alter_s);
  else if (sim.datenstand === "vor_unterbruch") fuss.textContent = "Simulatordaten vor dem Unterbruch empfangen";
  else fuss.textContent = "Simulatordaten vor " + sekunden(sim.alter_s);
  k.append(fuss);
  return k;
}

function bridgeBereich(bridge, kompakt, detail, dichte) {
  const bereich = neu("div", null, "bridge");
  bereich.append(neu("h3", "KNX-Rückmeldungen über die Bridge"));
  if (bridge.mapping_fehler) bereich.append(neu("p", bridge.mapping_fehler, "bridge-leer"));
  else if (!bridge.mapping) bereich.append(neu("p", "Kein Team-Mapping in der Dozenten-Anwendung.", "bridge-leer"));
  const werte = bridge.werte;
  const offen = werte.filter((w) => w.darstellung !== "keine" && w.veraltet).length;
  if (kompakt) {
    bereich.append(neu("p", werte.length + " Werte · " + werte.filter((w) => w.darstellung === "keine").length
      + " ohne Wert · " + offen + " nicht bestätigt" + (bridge.ausserhalb_mapping.length
      ? " · " + bridge.ausserhalb_mapping.length + " ausserhalb Mapping" : ""), "bridge-mehr"));
    return bereich;
  }
  if (werte.length === 0 && bridge.mapping) bereich.append(neu("p", "Keine meldenden Zuordnungen.", "bridge-leer"));
  const grenze = detail || dichte !== "mittel" ? werte.length : BRIDGE_ZEILEN_MITTEL;
  const zeilen = neu("div", null, "bridge-zeilen");
  for (const w of werte.slice(0, grenze)) zeilen.append(...bridgeWertElemente(w, detail));
  bereich.append(zeilen);
  if (werte.length > grenze) bereich.append(neu("p", "+ " + (werte.length - grenze) + " weitere (Detailansicht)",
    "bridge-mehr"));
  if (bridge.ausserhalb_mapping.length) {
    if (detail) {
      bereich.append(neu("h3", "Nicht im Team-Mapping (" + bridge.ausserhalb_mapping.length + ")"));
      const liste = neu("div", null, "bridge-zeilen");
      for (const a of bridge.ausserhalb_mapping) {
        liste.append(neu("span", a.topic), neu("span", a.roh, "led-text"),
          neu("span", (a.quelle === "gespeichert" ? "gespeicherte Meldung " : "")
            + (a.veraltet ? (BRIDGE_STAND_TEXT[a.veraltet] || a.veraltet) : "bestätigt"), "zusatz"));
      }
      bereich.append(liste);
    } else {
      bereich.append(neu("p", bridge.ausserhalb_mapping.length + " Topics nicht im Team-Mapping (Detailansicht)",
        "bridge-mehr"));
    }
  }
  return bereich;
}

// ------------------------------------------------------------------ Zeichnen

function dichteFuer(anzahl) {
  if (anzahl >= KOMPAKT_AB) return "kompakt";
  return anzahl >= 3 ? "mittel" : "voll";
}

function zeichnen(daten) {
  const m = daten.monitor;
  el("st-basis").textContent = m.basis || "–";
  el("st-monitor").textContent = MONITOR_TEXT[m.zustand] || m.zustand;
  el("st-abfrage").textContent = new Date().toLocaleTimeString("de-CH");
  const band = el("st-band");
  if (!m.verbunden) {
    band.textContent = "Keine Verbindung zum Broker – angezeigte Werte sind nicht aktuell.";
    band.hidden = false;
  } else {
    band.hidden = true;
  }
  const dichte = dichteFuer(daten.teams.length);
  document.body.dataset.dichte = dichte === "kompakt" ? "kompakt" : "voll";

  const sammel = el("st-sammel");
  const gruppen = { stoerung: [], grenzwert: [], hinweis: [] };
  for (const t of daten.teams) { const s = stufeDesTeams(t); if (s) gruppen[s].push("Team " + t.nummer); }
  const sammelTeile = [];
  for (const s of ["stoerung", "grenzwert", "hinweis"]) {
    if (gruppen[s].length) sammelTeile.push(neu("span", "▲ " + STUFE_TEXT[s] + ": " + gruppen[s].join(", "), "stufe-" + s));
  }
  sammel.replaceChildren(...sammelTeile);

  const raster = el("st-raster");
  const aktiv = document.activeElement;
  st.fokus = aktiv && aktiv.dataset && aktiv.dataset.team ? aktiv.dataset.team : st.fokus;
  if (daten.teams.length === 0) {
    raster.replaceChildren(neu("p", "Keine aktiven Teams und keine eingehenden Daten.", "st-leer"));
  } else {
    raster.replaceChildren(...daten.teams.map((t) => kachel(t, dichte, false)));
  }
  if (st.fokus && document.body.dataset.ansicht === "uebersicht" && aktiv && aktiv.dataset && aktiv.dataset.team) {
    const wieder = raster.querySelector('[data-team="' + st.fokus + '"]');
    if (wieder) wieder.focus();
  }
  if (st.detail !== null) detailZeichnen();
}

function detailZeichnen() {
  const team = st.daten && st.daten.teams.find((t) => t.nummer === st.detail);
  if (!team) { detailSchliessen(); return; }
  el("st-detail-titel").textContent = "Team " + team.nummer + " – Detailansicht";
  el("st-detail-inhalt").replaceChildren(kachel(team, "voll", true));
}

function detailOeffnen(nummer) {
  st.detail = nummer;
  st.fokus = String(nummer);
  document.body.dataset.ansicht = "detail";
  el("st-detail").hidden = false;
  detailZeichnen();
  el("st-detail-zurueck").focus();
}

function detailSchliessen() {
  const nummer = st.detail;
  st.detail = null;
  document.body.dataset.ansicht = "uebersicht";
  el("st-detail").hidden = true;
  const k = nummer !== null ? el("st-raster").querySelector('[data-team="' + nummer + '"]') : null;
  if (k) k.focus();
}

function fehlerZeigen(text) {
  const band = el("st-band");
  band.textContent = "Anzeige nicht aktuell: " + text;
  band.hidden = false;
  el("st-monitor").textContent = "–";
}

// ------------------------------------------------------------------ Abfrage

async function abfragen() {
  let antwort;
  try {
    antwort = await window.pywebview.api.statusanzeige_abrufen();
  } catch (fehler) {
    fehlerZeigen("Die Verbindung zu Python ist fehlgeschlagen.");
    return;
  }
  if (!istE11(antwort)) { fehlerZeigen("Ungültige Antwort von Python."); return; }
  if (!antwort.ok) { fehlerZeigen(antwort.fehler); return; }
  st.daten = antwort.daten;
  document.body.dataset.antworten = String(Number(document.body.dataset.antworten || "0") + 1);
  zeichnen(antwort.daten);
}

async function abfrageUndPlanen() {
  if (st.laeuft) return;
  st.laeuft = true;
  try {
    await abfragen();
  } finally {
    st.laeuft = false;
    st.timer = setTimeout(abfrageUndPlanen, ABFRAGE_MS);
  }
}

function start() {
  if (st.bereit) return;
  if (!window.pywebview || !window.pywebview.api || typeof window.pywebview.api.statusanzeige_abrufen !== "function") {
    return;
  }
  st.bereit = true;
  document.body.dataset.bereit = "ja";
  el("st-detail-zurueck").addEventListener("click", detailSchliessen);
  document.addEventListener("keydown", (ereignis) => {
    if (ereignis.key === "Escape" && st.detail !== null) detailSchliessen();
  });
  abfrageUndPlanen();
}

window.addEventListener("pywebviewready", start);
if (window.pywebview && window.pywebview.api && typeof window.pywebview.api.statusanzeige_abrufen === "function") {
  start();
}
