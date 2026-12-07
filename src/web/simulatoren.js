// Dozenten-Anwendung – Bereich «Simulatoren» (AP5.2): gemeinsamer Broker, Teams 1–10, Simulatorsteuerung
//
// Regeln (wie app.js):
// - API-Aufrufe erst nach «pywebviewready»; jede Antwort wird auf das vollständige E11-Format geprüft.
// - Dynamische Inhalte nur über createElement, textContent, value und replaceChildren.
// - Abfrage im Sekundentakt (E6) nur, solange der Bereich sichtbar ist; setTimeout-Kette, nie zwei
//   Abfragen gleichzeitig. Die Tabelle hat feste Zeilen und wird nur aktualisiert (stabile Schaltflächen).
// - An Python gehen für Simulatoren nur Teamnummern. Broker, Topic-Basis und Startwerte liest Python selbst.
// - Keine fachliche Prüfung in JavaScript: Python prüft Broker, Teamnamen und Startwerte.
// - Keine MQTT-Steuerbefehle, keine frei wählbaren Prozessbefehle.

"use strict";

(() => {
  const sim = { bereit: false, stammdaten: null, abfrageLaeuft: false, timer: null, belegt: false,
                zeilen: new Map(), bearbeiten: null };
  const ABFRAGE_MS = 1000;
  const LAUFEND = new Set(["startet", "laeuft", "stoppt", "neustart_geplant"]);
  const ZUSTAND_TEXT = { gestoppt: "gestoppt", startet: "startet …", laeuft: "läuft", stoppt: "wird gestoppt …",
                         neustart_geplant: "Neustart geplant", fehler: "Fehler" };
  const FELD_TEXT = { broker: "Broker", port: "Port", basis: "Topic-Basis", seed: "Zufallsstartwert",
                      startwerte: "Startwerte" };

  const $ = (id) => document.getElementById(id);

  function neu(tag, text, klasse) {
    const element = document.createElement(tag);
    if (text !== undefined && text !== null) element.textContent = String(text);
    if (klasse) element.className = klasse;
    return element;
  }

  function knopf(text, klasse) {
    const b = neu("button", text, klasse);
    b.type = "button";
    return b;
  }

  function istE11(antwort) {
    if (antwort === null || typeof antwort !== "object" || Array.isArray(antwort)) return false;
    const schluessel = Object.keys(antwort).sort();
    if (schluessel.length !== 3 || schluessel.join(",") !== "daten,fehler,ok") return false;
    if (typeof antwort.ok !== "boolean") return false;
    if (antwort.ok) return antwort.fehler === null;
    return typeof antwort.fehler === "string" && antwort.fehler.trim() !== "";
  }

  async function rufe(name, ...argumente) {
    if (!sim.bereit || !window.pywebview || !window.pywebview.api
        || typeof window.pywebview.api[name] !== "function") {
      return { ok: false, daten: { art: "nicht_bereit" }, fehler: "Die Oberfläche ist noch nicht bereit." };
    }
    try {
      const roh = await window.pywebview.api[name](...argumente);
      return istE11(roh) ? roh : { ok: false, daten: { art: "format" }, fehler: "Ungültige Antwort von Python." };
    } catch (fehler) {
      return { ok: false, daten: { art: "verbindung" }, fehler: "Die Verbindung zu Python ist fehlgeschlagen." };
    }
  }

  function meldung(text, art, liste) {
    const p = $("sim-meldung");
    p.className = "sim-meldung " + (art || "hinweis");
    const teile = [neu("span", text)];
    if (Array.isArray(liste) && liste.length > 1) {
      const ul = neu("ul");
      for (const eintrag of liste) ul.append(neu("li", eintrag));
      teile.push(ul);
    }
    p.replaceChildren(...teile);
  }

  function fehlerMelden(antwort) {
    const liste = antwort.daten && Array.isArray(antwort.daten.fehlerliste) ? antwort.daten.fehlerliste : null;
    meldung(antwort.fehler, "fehler", liste);
  }

  // ------------------------------------------------------------------ Bereich umschalten

  function sichtbar() {
    return document.body.dataset.bereich === "simulatoren";
  }

  function bereichZeigen(name) {
    document.body.dataset.bereich = name;
    for (const reiter of document.querySelectorAll(".kopf nav .reiter")) {      // AP5.3: auch «MQTT-Monitor»
      const aktiv = reiter.id === "reiter-" + name;
      reiter.classList.toggle("aktiv", aktiv);
      reiter.setAttribute("aria-pressed", String(aktiv));
    }
    clearTimeout(sim.timer);
    if (name === "simulatoren") {
      einstellungenLaden();
      abfrageUndPlanen();
    }
  }

  // ------------------------------------------------------------------ Broker

  function brokerAnzeigen(broker) {
    const gespeichert = broker.gespeichert;
    $("sim-host").value = gespeichert ? gespeichert.host : "";
    $("sim-port").value = gespeichert ? String(gespeichert.port) : String(sim.stammdaten.standard_port);
    $("sim-basis").value = gespeichert ? gespeichert.basis : sim.stammdaten.standard_basis;
    brokerStatus(broker);
  }

  function brokerStatus(broker) {
    const p = $("sim-broker-status");
    if (broker.gueltig) {
      const g = broker.gespeichert;
      p.className = "hinweis-text ok-text";
      p.textContent = `Gespeichert: ${g.host}:${g.port}, Topic-Basis «${g.basis}».`;
    } else {
      p.className = "hinweis-text fehler-text";
      p.textContent = broker.fehler.join(" ");
    }
  }

  function zahlOderText(text) {
    const t = text.trim();
    return /^[0-9]+$/.test(t) ? Number(t) : t;          // Python prüft; Text wird dort verständlich abgelehnt
  }

  // B2 (AP5.2-Abnahme): Fehler beim Speichern direkt beim Formular anzeigen; die Abfrage im Sekundentakt
  // überschreibt dieses Feld nicht (eigenes Element neben sim-broker-status).
  function brokerFehlerAnzeigen(antwort) {
    const feld = $("sim-broker-fehler");
    if (!antwort) {
      feld.replaceChildren();
      feld.hidden = true;
      return;
    }
    const liste = antwort.daten && Array.isArray(antwort.daten.fehlerliste) ? antwort.daten.fehlerliste : [];
    const teile = [neu("span", "Nicht gespeichert: " + antwort.fehler)];
    if (liste.length > 1) {
      const ul = neu("ul");
      for (const eintrag of liste) ul.append(neu("li", eintrag));
      teile.push(ul);
    }
    feld.replaceChildren(...teile);
    feld.hidden = false;
  }

  async function brokerSpeichern(ereignis) {
    ereignis.preventDefault();
    if (sim.belegt) return;
    sim.belegt = true;
    $("sim-broker-speichern").disabled = true;
    try {
      const a = await rufe("broker_speichern", $("sim-host").value, zahlOderText($("sim-port").value),
                           $("sim-basis").value);
      if (a.ok) {
        brokerFehlerAnzeigen(null);
        meldung("Broker gespeichert. Die Änderung gilt beim nächsten Start eines Simulators.", "ok");
        await einstellungenLaden();
      } else {
        brokerFehlerAnzeigen(a);
      }
    } finally {
      sim.belegt = false;
      $("sim-broker-speichern").disabled = false;
    }
  }

  async function einstellungenLaden() {
    const a = await rufe("simulator_einstellungen");
    if (!a.ok) {
      fehlerMelden(a);
      return null;
    }
    brokerAnzeigen(a.daten.broker);
    return a.daten;
  }

  // ------------------------------------------------------------------ Tabelle (feste Zeilen 1–10)

  function zeit(sekunden) {
    if (sekunden === null || sekunden === undefined) return "–";
    const s = Math.floor(sekunden);
    const h = Math.floor(s / 3600);
    const m = Math.floor((s % 3600) / 60);
    return `${String(h).padStart(2, "0")}:${String(m).padStart(2, "0")}:${String(s % 60).padStart(2, "0")}`;
  }

  function zeileAnlegen(nummer) {
    const tr = neu("tr");
    const z = { tr, team: neu("td"), nummer: neu("span", `Team ${nummer}`, "teamnummer"), name: neu("span", "", "teamname"),
                aktiv: neu("td"), zustand: neu("td"), laufzeit: neu("td"), versuche: neu("td"), broker: neu("td"),
                meldung: neu("td", "", "sim-meldungstext"), aktionen: neu("td", null, "sim-aktionen"),
                start: knopf("Start"), stopp: knopf("Stopp"), neustart: knopf("Neu starten"),
                bearbeiten: knopf("Bearbeiten") };
    z.team.append(z.nummer, z.name);
    z.aktionen.append(z.start, z.stopp, z.neustart, z.bearbeiten);
    z.start.addEventListener("click", () => aktion("simulator_starten", nummer, `Team ${nummer}: Start angefordert.`));
    z.stopp.addEventListener("click", () => aktion("simulator_stoppen", nummer, `Team ${nummer}: Stopp angefordert.`));
    z.neustart.addEventListener("click", () => aktion("simulator_neu_starten", nummer,
                                                       `Team ${nummer}: Neustart mit der gespeicherten Konfiguration angefordert.`));
    z.bearbeiten.addEventListener("click", () => teamFormularOeffnen(nummer));
    tr.append(z.team, z.aktiv, z.zustand, z.laufzeit, z.versuche, z.broker, z.meldung, z.aktionen);
    return z;
  }

  function tabelleAnzeigen(daten) {
    const tbody = $("sim-tabelle").tBodies[0];
    if (sim.zeilen.size === 0) {
      for (const t of daten.teams) sim.zeilen.set(t.team, zeileAnlegen(t.team));
      tbody.replaceChildren(...[...sim.zeilen.values()].map((z) => z.tr));
    }
    for (const t of daten.teams) {
      const z = sim.zeilen.get(t.team);
      const laufend = LAUFEND.has(t.zustand);
      z.name.textContent = t.name;
      z.aktiv.textContent = t.aktiv ? "ja" : "nein";
      z.zustand.textContent = ZUSTAND_TEXT[t.zustand] || t.zustand;
      z.zustand.className = "zustand-" + t.zustand;
      z.laufzeit.textContent = zeit(t.laufzeit_s);
      let versuche = t.max_versuche ? `${t.versuch || 0}/${t.max_versuche}` : "–";
      if (t.naechster_versuch_in_s !== null && t.naechster_versuch_in_s !== undefined) {
        versuche += ` (in ${t.naechster_versuch_in_s} s)`;
      }
      z.versuche.textContent = versuche;
      z.broker.textContent = t.broker ? `${t.broker}:${t.port} · ${t.basis}` : "–";
      const hinweise = [];
      if (laufend && t.abgesichert === false) hinweise.push("Ohne Absicherung (Job Object).");
      if (laufend && Array.isArray(t.abweichungen) && t.abweichungen.length > 0) {
        hinweise.push("Läuft noch mit älterer Konfiguration (" + t.abweichungen.map((f) => FELD_TEXT[f] || f).join(", ")
                      + ") – «Neu starten», um sie zu übernehmen.");
      }
      if (t.meldung) hinweise.push(t.meldung);
      z.meldung.textContent = hinweise.join(" ");
      z.meldung.classList.toggle("warnung-text", hinweise.length > 0 && (t.zustand === "fehler"
                                 || t.abgesichert === false || (t.abweichungen || []).length > 0));
      z.start.disabled = sim.belegt || !t.startbar;
      z.stopp.textContent = t.zustand === "fehler" ? "Quittieren" : "Stopp";
      z.stopp.disabled = sim.belegt || !(laufend && t.zustand !== "stoppt") && t.zustand !== "fehler";
      z.neustart.disabled = sim.belegt || !t.aktiv || !daten.broker.gueltig
                            || !["startet", "laeuft", "neustart_geplant"].includes(t.zustand);
      z.bearbeiten.disabled = sim.belegt;
    }
    $("sim-alle-stoppen").disabled = sim.belegt || !daten.teams.some((t) => LAUFEND.has(t.zustand));
    if (!daten.broker.gueltig) brokerStatus(daten.broker);
  }

  async function abfrage() {
    if (sim.abfrageLaeuft || !sim.bereit) return;
    sim.abfrageLaeuft = true;
    try {
      const a = await rufe("simulatoren_status");
      if (a.ok) tabelleAnzeigen(a.daten);
      else fehlerMelden(a);
    } finally {
      sim.abfrageLaeuft = false;
    }
  }

  async function abfrageUndPlanen() {
    clearTimeout(sim.timer);
    if (!sichtbar()) return;
    await abfrage();
    if (sichtbar()) sim.timer = setTimeout(abfrageUndPlanen, ABFRAGE_MS);
  }

  async function aktion(name, nummer, text) {
    if (sim.belegt) return;
    sim.belegt = true;
    try {
      const a = nummer === null ? await rufe(name) : await rufe(name, nummer);
      if (a.ok) meldung(text, "ok");
      else fehlerMelden(a);
    } finally {
      sim.belegt = false;
    }
    await abfrage();
  }

  // ------------------------------------------------------------------ Team bearbeiten

  async function teamFormularOeffnen(nummer) {
    const daten = await einstellungenLaden();
    if (!daten) return;
    const team = daten.teams.find((t) => t.nummer === nummer);
    const sd = sim.stammdaten;
    const form = $("sim-team-formular");
    sim.bearbeiten = nummer;
    const titel = neu("h3", `Team ${nummer} bearbeiten`);
    const name = neu("input");
    name.type = "text";
    name.maxLength = sd.max_teamname;
    name.value = team.name;
    const aktiv = neu("input");
    aktiv.type = "checkbox";
    aktiv.checked = team.aktiv;
    const seed = neu("input");
    seed.type = "text";
    seed.inputMode = "numeric";
    seed.placeholder = "leer = zufällig";
    seed.value = team.seed === null ? "" : String(team.seed);
    const felder = neu("fieldset");
    felder.append(neu("legend", "Grunddaten"),
                  beschriftet(`Teamname (höchstens ${sd.max_teamname} Zeichen)`, name),
                  beschriftet("Aktiv (inaktive Teams können nicht gestartet werden)", aktiv),
                  beschriftet("Zufallsstartwert", seed));
    const startwerte = neu("fieldset", null, "startwerte");
    startwerte.append(neu("legend", "Startwerte (leer = Standardwert)"));
    const eingaben = {};
    for (const n of sd.startwert_namen) {
      const e = neu("input");
      e.type = "text";
      e.inputMode = "decimal";
      e.placeholder = String(sd.standard_startwerte[n]);
      const wert = team.startwerte && n in team.startwerte ? team.startwerte[n] : "";
      e.value = String(wert);
      eingaben[n] = e;
      const bereich = sd.startwert_bereiche[n];
      startwerte.append(beschriftet(bereich ? `${n} (${bereich[0]}–${bereich[1]})` : n, e));
    }
    const speichern = knopf("Speichern");
    speichern.type = "submit";
    const abbrechen = knopf("Abbrechen");
    abbrechen.addEventListener("click", teamFormularSchliessen);
    const knoepfe = neu("div", null, "aktionen");
    knoepfe.append(speichern, abbrechen);
    form.replaceChildren(titel, felder, startwerte, neu("p", "Änderungen gelten beim nächsten Start des Simulators.",
                                                       "hinweis-text"), knoepfe);
    form.onsubmit = async (ereignis) => {
      ereignis.preventDefault();
      if (sim.belegt) return;
      const werte = {};
      for (const [n, e] of Object.entries(eingaben)) {
        const t = e.value.trim();
        if (t === "") continue;
        const zahl = Number(t.replace(",", "."));
        werte[n] = Number.isFinite(zahl) ? zahl : t;      // Text: Python meldet den Fehler verständlich
      }
      const s = seed.value.trim();
      sim.belegt = true;
      speichern.disabled = true;
      try {
        const a = await rufe("team_speichern", nummer, name.value, aktiv.checked,
                             s === "" ? null : zahlOderText(s), Object.keys(werte).length ? werte : null);
        if (a.ok) {
          meldung(`Team ${nummer} gespeichert. Die Änderung gilt beim nächsten Start des Simulators.`, "ok");
          teamFormularSchliessen();
        } else {
          fehlerMelden(a);
        }
      } finally {
        sim.belegt = false;
        speichern.disabled = false;
      }
      await abfrage();
    };
    form.hidden = false;
    name.focus();
  }

  function beschriftet(text, eingabe) {
    const label = neu("label", text);
    label.append(eingabe);
    return label;
  }

  function teamFormularSchliessen() {
    const form = $("sim-team-formular");
    form.hidden = true;
    form.replaceChildren();
    form.onsubmit = null;
    sim.bearbeiten = null;
  }

  // ------------------------------------------------------------------ Start

  async function start() {
    if (sim.bereit) return;
    if (!window.pywebview || !window.pywebview.api) return;
    sim.bereit = true;
    const a = await rufe("simulator_stammdaten");
    if (!a.ok) {
      fehlerMelden(a);
      return;
    }
    sim.stammdaten = a.daten;
    $("reiter-mappings").addEventListener("click", () => bereichZeigen("mappings"));
    $("reiter-simulatoren").addEventListener("click", () => bereichZeigen("simulatoren"));
    $("reiter-monitor").addEventListener("click", () => bereichZeigen("monitor"));        // AP5.3
    $("reiter-zustaende").addEventListener("click", () => bereichZeigen("zustaende"));    // AP8
    $("sim-broker").addEventListener("submit", brokerSpeichern);
    $("sim-alle-stoppen").addEventListener("click", () => aktion("simulatoren_alle_stoppen", null,
                                                                 "Stopp an alle laufenden Simulatoren gesendet."));
    $("reiter-simulatoren").disabled = false;
    $("sim-broker-speichern").disabled = false;
  }

  window.addEventListener("pywebviewready", start);
  if (window.pywebview && window.pywebview.api && typeof window.pywebview.api.simulator_stammdaten === "function") {
    start();
  }
})();
