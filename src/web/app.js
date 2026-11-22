// Dozenten-Anwendung – Bereich «Mappings»
// AP6, Etappe 5a: Grundgerüst · 5b-1: Vorlagen anzeigen · 5b-2: Vorlagen erstellen, bearbeiten, prüfen, speichern, löschen
// · 5c-1: Teamkopie anzeigen (nur lesen) und mit der Vorlage vergleichen
//
// Regeln:
// - API-Aufrufe erst nach «pywebviewready» und nur über aufrufen().
// - Jede Antwort wird auf das vollständige E11-Format {ok, daten, fehler} geprüft.
// - Dynamische Inhalte nur über createElement, textContent, value und replaceChildren.
// - Belegt-Sperre: Während eine Aktion läuft, sind Aktions-Schaltflächen und Editor gesperrt.
// - Keine fachliche Mapping-Validierung in JavaScript: Prüfen und Speichern entscheidet Python.
//   Einzige Ausnahme (O-5b-7): doppelte MQTT-Werte in einer Übersetzung lassen sich als JSON-Objekt
//   nicht darstellen und werden deshalb vor dem Senden strukturell erkannt.
// - Speichern und Löschen immer mit der geladenen Version (Versionskonflikt statt Überschreiben).
// - Ungespeicherte Änderungen: Rückfrage vor Wechsel, «Neu», «Aktualisieren», «Neu laden», «Verwerfen».
// - Keine Abfrage im Sekundentakt.

"use strict";

// auswahl: Name der gewählten Vorlage; teamAuswahl: Nummer des gewählten Teams (5c-1). Höchstens eines ist gesetzt.
const zustand = { bereit: false, belegt: 0, stammdaten: null, antworten: 0, auswahl: null, editor: null,
                  teamAuswahl: null, teams: [] };

const STATUS_SYMBOL = {
  kein_mapping: "–",
  ohne_vorlage: "○",
  entspricht_vorlage: "●",
  eigene_aenderungen: "✎",
  neue_version_inhalt_gleich: "▲",
  neue_version: "▲",
};

const el = (id) => document.getElementById(id);

function neu(tag, text, klasse) {
  const element = document.createElement(tag);
  if (text !== undefined && text !== null) element.textContent = String(text);
  if (klasse) element.className = klasse;
  return element;
}

function knopf(text, aktion, klasse) {
  const b = neu("button", text, klasse);
  b.type = "button";
  if (aktion) b.dataset.aktion = aktion;
  return b;
}

// ------------------------------------------------------------------ Aufrufe

function istE11(antwort) {
  if (antwort === null || typeof antwort !== "object" || Array.isArray(antwort)) return false;
  const schluessel = Object.keys(antwort).sort();
  if (schluessel.length !== 3 || schluessel.join(",") !== "daten,fehler,ok") return false;
  if (typeof antwort.ok !== "boolean") return false;
  if (antwort.ok) return antwort.fehler === null;
  return typeof antwort.fehler === "string" && antwort.fehler.trim() !== "";
}

function lokalerFehler(art, text) {
  return { ok: false, daten: { art: art }, fehler: text };
}

async function aufrufen(name, ...argumente) {
  let antwort;
  if (!zustand.bereit || !window.pywebview || !window.pywebview.api) {
    antwort = lokalerFehler("nicht_bereit", "Die Oberfläche ist noch nicht bereit.");
  } else if (typeof window.pywebview.api[name] !== "function") {
    antwort = lokalerFehler("unbekannte_methode", "Diese Funktion ist nicht verfügbar.");
  } else {
    try {
      const roh = await window.pywebview.api[name](...argumente);
      antwort = istE11(roh) ? roh : lokalerFehler("format", "Ungültige Antwort von Python.");
    } catch (fehler) {
      // Keine technischen Texte anzeigen (z. B. Ausnahmetexte aus der Brücke).
      antwort = lokalerFehler("verbindung", "Die Verbindung zu Python ist fehlgeschlagen.");
    }
  }
  zustand.antworten += 1;
  document.body.dataset.antworten = String(zustand.antworten);
  return antwort;
}

function aktionsKnoepfe() {
  return [...document.querySelectorAll("[data-aktion]")];
}

function sperreSetzen() {
  const belegt = zustand.belegt > 0;
  document.body.dataset.beschaeftigt = belegt ? "ja" : "nein";
  for (const b of aktionsKnoepfe()) b.disabled = belegt || !zustand.bereit || b.dataset.gesperrt === "ja";
  const felder = el("editor-felder");
  if (felder) felder.disabled = belegt;
}

async function mitSperre(funktion) {
  if (zustand.belegt > 0 || !zustand.bereit) return false;      // keine parallelen Aktionen
  zustand.belegt += 1;
  sperreSetzen();
  try {
    await funktion();
  } finally {
    zustand.belegt -= 1;
    sperreSetzen();
  }
  return true;
}

// ------------------------------------------------------------------ Meldungen und Dialog

function meldung(text, art, liste) {
  const bereich = el("meldungen");
  bereich.className = "meldungen " + (art || "hinweis");
  el("meldung-text").textContent = text;
  const punkte = Array.isArray(liste) ? liste.map((eintrag) => neu("li", eintrag)) : [];
  el("meldung-liste").replaceChildren(...punkte);
}

function fehlerMelden(antwort) {
  const liste = antwort.daten && Array.isArray(antwort.daten.fehlerliste) ? antwort.daten.fehlerliste : null;
  meldung(antwort.fehler, "fehler", liste && liste.length > 1 ? liste : null);
}

// Modale Rückfrage mit HTML-<dialog>; «Abbrechen» ist Standard (Fokus, Escape). Ergebnis: true nur bei OK.
function frage(text, okText, zusatz) {
  const dialog = el("dialog");
  el("dialog-text").textContent = text;
  el("dialog-zusatz").textContent = zusatz || "";
  el("dialog-ok").textContent = okText;
  return new Promise((erledigt) => {
    dialog.returnValue = "";
    dialog.addEventListener("close", () => erledigt(dialog.returnValue === "ok"), { once: true });
    dialog.showModal();
    el("dialog-abbrechen").focus();
  });
}

async function verwerfenErlaubt() {
  if (!zustand.editor || !zustand.editor.geaendert) return true;
  return frage("Ungespeicherte Änderungen verwerfen?", "Verwerfen",
               "Die Änderungen im Editor gehen verloren.");
}

// ------------------------------------------------------------------ Anzeige: Listen

function anzahlText(anzahl, einzahl, mehrzahl) {
  return anzahl + " " + (anzahl === 1 ? einzahl : mehrzahl);
}

// ISO-Zeitstempel (UTC) → lokale Anzeige «22.11.2026, 11:18»; ungültige Werte unverändert als Text.
function datumText(iso) {
  const datum = new Date(iso);
  if (typeof iso !== "string" || Number.isNaN(datum.getTime())) return iso === null || iso === undefined ? "–" : String(iso);
  return datum.toLocaleString("de-CH", { day: "2-digit", month: "2-digit", year: "numeric", hour: "2-digit", minute: "2-digit" });
}

function teamsText(teams) {
  if (!Array.isArray(teams) || teams.length === 0) return "keinem Team";
  return (teams.length === 1 ? "Team " : "Teams ") + teams.join(", ");
}

function zeigeVorlagen(liste) {
  const ul = el("vorlagen");
  if (!Array.isArray(liste) || liste.length === 0) {
    ul.replaceChildren(neu("li", "Noch keine Vorlagen vorhanden.", "leer"));
    return;
  }
  ul.replaceChildren(...liste.map((vorlage) => {
    const li = neu("li");
    const b = knopf(null, "auswahl", "vorlage-knopf");
    b.dataset.name = vorlage.name;
    b.setAttribute("aria-pressed", vorlage.name === zustand.auswahl ? "true" : "false");
    b.disabled = zustand.belegt > 0 || !zustand.bereit;
    b.append(
      neu("span", vorlage.name, "name"),
      neu("span", "v" + vorlage.version, "version"),
      neu("span", anzahlText(vorlage.anzahl, "Zuordnung", "Zuordnungen"), "anzahl"),
      neu("span", anzahlText(vorlage.teams.length, "Team", "Teams"), "teams-anzahl"),
    );
    b.addEventListener("click", () => mitSperre(() => vorlageWaehlen(vorlage.name)));
    li.append(b);
    return li;
  }));
}

function zeigeTeams(liste) {
  const tbody = el("teams").tBodies[0];
  if (!Array.isArray(liste) || liste.length === 0) {
    const zeile = neu("tr");
    const zelle = neu("td", "Keine Teams vorhanden.", "leer");
    zelle.colSpan = 3;
    zeile.append(zelle);
    tbody.replaceChildren(zeile);
    return;
  }
  tbody.replaceChildren(...liste.map((eintrag) => {
    const zeile = neu("tr");
    zeile.dataset.team = String(eintrag.team);
    if (eintrag.team === zustand.teamAuswahl) zeile.classList.add("gewaehlt");
    const team = neu("td", null, "team");
    const standardname = "Team " + eintrag.team;
    // 5c-1: Schaltfläche in der Teamzelle (Maus und Tastatur); Tabellenstruktur bleibt unverändert
    const b = knopf(null, "team-auswahl", "team-knopf");
    b.dataset.team = String(eintrag.team);
    b.setAttribute("aria-pressed", eintrag.team === zustand.teamAuswahl ? "true" : "false");
    b.disabled = zustand.belegt > 0 || !zustand.bereit;
    b.append(neu("span", standardname, "teamnummer"));
    if (eintrag.teamname && eintrag.teamname !== standardname) b.append(neu("span", eintrag.teamname, "teamname"));
    b.addEventListener("click", () => mitSperre(() => teamWaehlen(eintrag.team)));
    team.append(b);
    const mapping = neu("td", null, "mapping");
    if (eintrag.mapping) {
      mapping.append(neu("span", eintrag.mapping.name, "name"), neu("span", "v" + eintrag.mapping.version, "version"));
    } else {
      mapping.append(neu("span", "–", "leer"));
    }
    const status = eintrag.status || {};
    const statusZelle = neu("td", null, "status status-" + (status.status || "unbekannt"));
    statusZelle.append(neu("span", STATUS_SYMBOL[status.status] || "?", "symbol"), neu("span", status.text || "", "text"));
    zeile.append(team, mapping, statusZelle);
    return zeile;
  }));
}

function auswahlMarkieren() {
  for (const b of document.querySelectorAll(".vorlage-knopf")) {
    b.setAttribute("aria-pressed", b.dataset.name === zustand.auswahl ? "true" : "false");
  }
  for (const b of document.querySelectorAll(".team-knopf")) {
    const gewaehlt = Number(b.dataset.team) === zustand.teamAuswahl;
    b.setAttribute("aria-pressed", gewaehlt ? "true" : "false");
    b.closest("tr").classList.toggle("gewaehlt", gewaehlt);
  }
}

// ------------------------------------------------------------------ Hauptbereich

function hauptbereichSetzen(zustandName, ...inhalt) {
  const bereich = el("hauptbereich");
  bereich.dataset.zustand = zustandName;
  if (zustandName !== "vorlage") delete bereich.dataset.vorlage;
  if (zustandName !== "team" && zustandName !== "team_leer") delete bereich.dataset.team;
  bereich.replaceChildren(...inhalt);
}

// Kennzeichen im Kopf des Hauptbereichs: Vorlage und Teamkopie klar unterscheiden (U1)
function kennzeichen(art) {
  return neu("span", art === "team" ? "TEAMKOPIE" : "VORLAGE", "kennzeichen kennzeichen-" + art);
}

function hauptbereichHinweis(text, zustandName) {
  zustand.editor = null;
  document.body.dataset.geaendert = "nein";
  hauptbereichSetzen(zustandName, neu("p", text, "platzhalter"));
}

// ------------------------------------------------------------------ Editor: Aufbau

function auswahlListe(werte, gewaehlt, feld) {
  const select = neu("select");
  select.dataset.feld = feld;
  for (const { wert, text, titel } of werte) {
    const option = neu("option", text);
    option.value = wert;
    if (titel) option.title = titel;
    select.append(option);
  }
  if (gewaehlt !== undefined && gewaehlt !== null && !werte.some((w) => w.wert === gewaehlt)) {
    const option = neu("option", String(gewaehlt));          // unbekannter Wert bleibt sichtbar; Python prüft
    option.value = String(gewaehlt);
    select.append(option);
  }
  if (gewaehlt !== undefined && gewaehlt !== null) select.value = String(gewaehlt);
  return select;
}

function eingabe(wert, feld, beschriftung) {
  const input = neu("input");
  input.type = "text";
  input.value = wert === null || wert === undefined ? "" : String(wert);
  input.dataset.feld = feld;
  input.setAttribute("aria-label", beschriftung);
  return input;
}

function dptHinweis(dpt) {
  const eintrag = zustand.stammdaten.dpt.find((d) => d.wert === dpt);
  return eintrag ? "Gültige Standardwerte für " + eintrag.wert + " (" + eintrag.name + "): " + eintrag.werte : "";
}

function paarErstellen(mqtt, knx) {
  const zeile = neu("div", null, "paar");
  const loeschen = knopf("✕", null, "klein");
  loeschen.title = "Paar entfernen";
  loeschen.addEventListener("click", () => {
    const eintrag = zeile.closest("tbody.eintrag");
    zeile.remove();
    uebersetzungZusammenfassen(eintrag);
    geaendertSetzen(true);
  });
  zeile.append(eingabe(mqtt, "mqtt", "MQTT-Wert"), neu("span", "→", "pfeil"), eingabe(knx, "knx", "Standardwert"), loeschen);
  return zeile;
}

function uebersetzungZusammenfassen(eintrag) {
  const anzahl = eintrag.querySelectorAll(".paar").length;
  const schalter = eintrag.querySelector(".uebersetzung-schalter");
  const offen = !eintrag.querySelector("tr.uebersetzung-zeile").hidden;
  schalter.textContent = (offen ? "▾ " : "▸ ") + (anzahl === 0 ? "keine" : anzahlText(anzahl, "Wert", "Werte"));
  schalter.setAttribute("aria-expanded", offen ? "true" : "false");
}

function zeileErstellen(z) {
  const sd = zustand.stammdaten;
  const eintrag = neu("tbody", null, "eintrag");

  const haupt = neu("tr", null, "haupt-zeile");
  const aktiv = neu("input");
  aktiv.type = "checkbox";
  aktiv.checked = z.aktiv !== false;
  aktiv.dataset.feld = "aktiv";
  aktiv.setAttribute("aria-label", "aktiv");
  const schalter = knopf("", null, "uebersetzung-schalter");
  const entfernen = knopf("✕", null, "klein");
  entfernen.title = "Zuordnung entfernen";
  const zelle = (inhalt, klasse) => {
    const td = neu("td", null, klasse);
    td.append(inhalt);
    return td;
  };
  // Platz: nur die DPT-Nummer in der Auswahl; der Name steht im Tooltip und im Hinweis der Übersetzung.
  const dptAuswahl = auswahlListe(sd.dpt.map((d) => ({ wert: d.wert, text: d.wert, titel: d.wert + " " + d.name })),
                                  z.dpt, "dpt");
  const dptTitel = () => {
    const eintrag = sd.dpt.find((d) => d.wert === dptAuswahl.value);
    dptAuswahl.title = eintrag ? eintrag.wert + " " + eintrag.name : dptAuswahl.value;
  };
  dptTitel();
  haupt.append(
    neu("td", "", "nr"),
    zelle(eingabe(z.bezeichnung, "bezeichnung", "Bezeichnung")),
    zelle(auswahlListe(sd.richtungen.map((r) => ({ wert: r.wert, text: r.text })), z.richtung, "richtung")),
    zelle(eingabe(z.topic, "topic", "MQTT-Topic")),
    zelle(eingabe(z.gruppenadresse, "gruppenadresse", "Gruppenadresse")),
    zelle(dptAuswahl),
    zelle(schalter),
    zelle(aktiv, "mitte"),
    zelle(entfernen, "mitte"),
  );

  const unter = neu("tr", null, "uebersetzung-zeile");
  unter.hidden = true;
  const td = neu("td");
  td.colSpan = 9;
  const paare = neu("div", null, "paare");
  const paareQuelle = z.uebersetzung && typeof z.uebersetzung === "object" ? Object.entries(z.uebersetzung) : [];
  for (const [mqtt, knx] of paareQuelle) paare.append(paarErstellen(mqtt, knx));
  const hinweis = neu("p", dptHinweis(dptAuswahl.value), "dpt-hinweis");
  const plus = knopf("Paar +", null, "klein");
  plus.addEventListener("click", () => {
    paare.append(paarErstellen("", ""));
    uebersetzungZusammenfassen(eintrag);
    geaendertSetzen(true);
  });
  td.append(neu("p", "Wertübersetzung (MQTT-Wert → Standardwert des DPT); ohne Paare keine Übersetzung.", "hinweis-text"),
            paare, plus, hinweis);
  unter.append(td);

  schalter.addEventListener("click", () => {
    unter.hidden = !unter.hidden;
    uebersetzungZusammenfassen(eintrag);
  });
  dptAuswahl.addEventListener("change", () => { hinweis.textContent = dptHinweis(dptAuswahl.value); dptTitel(); });
  entfernen.addEventListener("click", () => {
    eintrag.remove();
    zeilenNummerieren();
    geaendertSetzen(true);
  });

  eintrag.append(haupt, unter);
  uebersetzungZusammenfassen(eintrag);
  return eintrag;
}

function zeilenNummerieren() {
  const eintraege = [...document.querySelectorAll("#ed-tabelle tbody.eintrag")];
  eintraege.forEach((eintrag, index) => {
    eintrag.dataset.nr = String(index + 1);
    eintrag.querySelector("td.nr").textContent = String(index + 1);
  });
  el("ed-leer").hidden = eintraege.length > 0;
}

function angabenListe(vorlage) {
  const angaben = neu("dl", null, "angaben");
  const angabe = (titel, wert) => angaben.append(neu("dt", titel), neu("dd", wert));
  angabe("Version", vorlage ? "v" + vorlage.version : "neu");
  angabe("Geändert", vorlage ? datumText(vorlage.geaendert) : "–");
  angabe("Zuordnungen", vorlage ? anzahlText(vorlage.zuordnungen.length, "Zuordnung", "Zuordnungen") : "–");
  angabe("Verwendet von", vorlage ? teamsText(vorlage.teams) : "keinem Team");
  return angaben;
}

// Baut den Editor für eine geladene Vorlage (bearbeiten) oder eine neue Vorlage (vorlage = null).
function editorAnzeigen(vorlage) {
  const sd = zustand.stammdaten;
  const modus = vorlage ? "bearbeiten" : "neu";
  zustand.editor = { modus: modus, name: vorlage ? vorlage.name : null, version: vorlage ? vorlage.version : 0,
                     teams: vorlage ? vorlage.teams : [], geaendert: false };

  const titel = neu("h2", vorlage ? vorlage.name : "Neue Vorlage", "vorlage-titel");
  const marker = neu("span", "● geändert", "geaendert-marker");
  marker.id = "ed-geaendert";
  marker.hidden = true;
  const kopfzeile = neu("div", null, "editor-kopf");
  kopfzeile.append(kennzeichen("vorlage"), titel, marker);

  const felder = neu("fieldset");
  felder.id = "editor-felder";

  const name = eingabe(vorlage ? vorlage.name : "", "name", "Vorlagenname");
  name.id = "ed-name";
  name.readOnly = !!vorlage;                                // kein Umbenennen (O-5b-4, K2)
  if (vorlage) name.title = "Der Name einer bestehenden Vorlage kann nicht geändert werden.";
  const nameLabel = neu("label", "Name");
  nameLabel.htmlFor = "ed-name";

  const beschreibung = neu("textarea");
  beschreibung.id = "ed-beschreibung";
  beschreibung.rows = 3;
  beschreibung.value = vorlage && vorlage.beschreibung ? vorlage.beschreibung : "";
  const beschreibungLabel = neu("label", "Beschreibung");
  beschreibungLabel.htmlFor = "ed-beschreibung";
  const zaehler = neu("span", "", "zaehler");
  zaehler.id = "ed-zaehler";

  const formular = neu("div", null, "formular");
  formular.append(nameLabel, name, beschreibungLabel, beschreibung, neu("span"), zaehler);

  const inhalt = [kopfzeile, angabenListe(vorlage)];
  if (vorlage && vorlage.teams.length > 0) {
    inhalt.push(neu("p", "Verwendet von " + teamsText(vorlage.teams) + " – deren Kopien bleiben beim Speichern " +
                         "unverändert und zeigen danach «neue Vorlagenversion».", "hinweis-text e8"));
  }

  const konflikt = neu("div", null, "konflikt");
  konflikt.id = "ed-konflikt";
  konflikt.hidden = true;
  const neuLaden = knopf("Neu laden (eigene Änderungen verwerfen)", "neu-laden");
  neuLaden.addEventListener("click", () => mitSperre(neuLadenAktion));
  konflikt.append(neu("p", "Diese Vorlage wurde inzwischen geändert. Ihre Änderungen wurden nicht gespeichert; " +
                           "die neuere Version wurde nicht überschrieben."), neuLaden);

  const tabelle = neu("table", null, "zuordnungen editor");
  tabelle.id = "ed-tabelle";
  const kopf = neu("tr");
  for (const t of ["Nr.", "Bezeichnung", "Richtung", "MQTT-Topic", "Gruppenadresse", "DPT", "Übersetzung", "Aktiv", ""]) {
    const th = neu("th", t);
    th.scope = "col";
    kopf.append(th);
  }
  const thead = neu("thead");
  thead.append(kopf);
  tabelle.append(thead);
  for (const z of vorlage ? vorlage.zuordnungen : []) tabelle.append(zeileErstellen(z));
  const huelle = neu("div", null, "tabelle-huelle");
  huelle.append(tabelle);
  const leer = neu("p", "Noch keine Zuordnungen – «Zeile +» fügt eine hinzu.", "leer");
  leer.id = "ed-leer";

  const plus = knopf("Zeile +", "zeile-plus");
  plus.addEventListener("click", () => {
    tabelle.append(zeileErstellen({ bezeichnung: "", topic: "", gruppenadresse: "", dpt: sd.dpt[0].wert,
                                    richtung: "mqtt_zu_knx", uebersetzung: null, aktiv: true }));
    zeilenNummerieren();
    geaendertSetzen(true);
  });

  const aktionen = neu("div", null, "aktionen");
  const pruefenKnopf = knopf("Prüfen", "pruefen");
  pruefenKnopf.id = "btn-pruefen";
  pruefenKnopf.addEventListener("click", () => mitSperre(pruefenAktion));
  const speichernKnopf = knopf("Speichern", "speichern", "haupt-knopf");
  speichernKnopf.id = "btn-speichern";
  speichernKnopf.addEventListener("click", () => mitSperre(speichernAktion));
  const verwerfenKnopf = knopf("Verwerfen", "verwerfen", "neben-knopf");
  verwerfenKnopf.id = "btn-verwerfen";
  verwerfenKnopf.addEventListener("click", () => mitSperre(verwerfenAktion));
  aktionen.append(plus, pruefenKnopf, speichernKnopf, verwerfenKnopf);
  const loeschHinweis = neu("p", "", "hinweis-text");
  loeschHinweis.id = "ed-loesch-hinweis";
  loeschHinweis.hidden = true;
  if (vorlage) {
    const loeschenKnopf = knopf("Löschen", "loeschen", "gefahr");
    loeschenKnopf.id = "btn-loeschen";
    if (vorlage.teams.length > 0) {                       // O-5b-5: gesperrt; die API bleibt massgebend
      loeschenKnopf.dataset.gesperrt = "ja";
      loeschHinweis.textContent = "Löschen nicht möglich: wird von " + teamsText(vorlage.teams) + " verwendet.";
      loeschHinweis.hidden = false;
    }
    loeschenKnopf.addEventListener("click", () => mitSperre(loeschenAktion));
    aktionen.append(loeschenKnopf);
  }

  felder.append(formular, neu("h3", "Zuordnungen"), huelle, leer, aktionen, loeschHinweis);
  felder.addEventListener("input", () => geaendertSetzen(true));
  felder.addEventListener("change", () => geaendertSetzen(true));
  beschreibung.addEventListener("input", zaehlerAktualisieren);

  inhalt.push(konflikt, felder);
  hauptbereichSetzen(vorlage ? "vorlage" : "neu", ...inhalt);
  if (vorlage) el("hauptbereich").dataset.vorlage = vorlage.name;
  zeilenNummerieren();
  zaehlerAktualisieren();
  geaendertSetzen(false);
  sperreSetzen();
  if (!vorlage) name.focus();
}

function zaehlerAktualisieren() {
  const max = zustand.stammdaten.max_beschreibung;
  const laenge = el("ed-beschreibung").value.length;
  const zaehler = el("ed-zaehler");
  zaehler.textContent = laenge + " / " + max;
  zaehler.classList.toggle("zu-lang", laenge > max);
}

function geaendertSetzen(wert) {
  if (!zustand.editor) return;
  zustand.editor.geaendert = wert;
  document.body.dataset.geaendert = wert ? "ja" : "nein";
  const marker = el("ed-geaendert");
  if (marker) marker.hidden = !wert;
}

function konfliktAnzeigen(sichtbar) {
  const konflikt = el("ed-konflikt");
  if (konflikt) konflikt.hidden = !sichtbar;
}

// ------------------------------------------------------------------ Editor: Lesen und Markieren

function markierungenEntfernen() {
  for (const e of document.querySelectorAll("#ed-tabelle .fehlerhaft")) e.classList.remove("fehlerhaft");
  for (const e of document.querySelectorAll("#ed-tabelle .doppelt")) e.classList.remove("doppelt");
}

// Markiert Zeilen, auf die sich Meldungen aus Python beziehen («Zuordnung n …»). Reine Anzeige.
function fehlerzeilenMarkieren(liste) {
  const eintraege = [...document.querySelectorAll("#ed-tabelle tbody.eintrag")];
  for (const text of liste || []) {
    const treffer = /^Zuordnung (\d+)/.exec(text);
    const eintrag = treffer ? eintraege[Number(treffer[1]) - 1] : null;
    if (eintrag) eintrag.classList.add("fehlerhaft");
  }
}

// Liest den Editor in das Austauschformat der API. Strukturfehler: doppelte MQTT-Werte (O-5b-7).
function editorLesen() {
  const strukturfehler = [];
  const zuordnungen = [...document.querySelectorAll("#ed-tabelle tbody.eintrag")].map((eintrag, index) => {
    const wert = (feld) => eintrag.querySelector(`.haupt-zeile [data-feld="${feld}"]`);
    const paare = [...eintrag.querySelectorAll(".paar")];
    let uebersetzung = null;
    if (paare.length > 0) {
      uebersetzung = {};
      const gesehen = new Map();
      for (const paar of paare) {
        const mqtt = paar.querySelector('[data-feld="mqtt"]');
        const knx = paar.querySelector('[data-feld="knx"]');
        if (gesehen.has(mqtt.value)) {
          mqtt.classList.add("doppelt");
          gesehen.get(mqtt.value).classList.add("doppelt");
          eintrag.classList.add("fehlerhaft");
          eintrag.querySelector("tr.uebersetzung-zeile").hidden = false;
          uebersetzungZusammenfassen(eintrag);
          strukturfehler.push("Zuordnung " + (index + 1) + ": MQTT-Wert «" + mqtt.value +
                              "» kommt in der Übersetzung mehrfach vor.");
        } else {
          gesehen.set(mqtt.value, mqtt);
          uebersetzung[mqtt.value] = knx.value;
        }
      }
    }
    return {
      bezeichnung: wert("bezeichnung").value,
      topic: wert("topic").value,
      gruppenadresse: wert("gruppenadresse").value,
      dpt: wert("dpt").value,
      richtung: wert("richtung").value,
      uebersetzung: uebersetzung,
      aktiv: wert("aktiv").checked,
    };
  });
  const beschreibung = el("ed-beschreibung").value;
  return {
    daten: { name: el("ed-name").value, zuordnungen: zuordnungen },
    beschreibung: beschreibung === "" ? null : beschreibung,
    strukturfehler: strukturfehler,
  };
}

function strukturfehlerMelden(liste) {
  meldung("Doppelte MQTT-Werte in einer Übersetzung – bitte bereinigen. Es wurde nichts gesendet.", "fehler", liste);
}

// ------------------------------------------------------------------ Anzeige: Teamkopie (5c-1, nur lesen)
// Keine schreibenden Aufrufe: nur teams_uebersicht (Liste), team_mapping_laden und vergleich.

const FELD_TEXT = { bezeichnung: "Bezeichnung", topic: "MQTT-Topic", gruppenadresse: "Gruppenadresse", dpt: "DPT",
                    richtung: "Richtung", uebersetzung: "Übersetzung", aktiv: "Aktiv" };

function richtungText(wert) {
  const eintrag = zustand.stammdaten.richtungen.find((r) => r.wert === wert);
  return eintrag ? eintrag.text : String(wert);
}

function uebersetzungText(wert) {
  if (!wert || typeof wert !== "object" || Object.keys(wert).length === 0) return "keine";
  return Object.entries(wert).map(([mqtt, knx]) => mqtt + " → " + knx).join(", ");
}

// Feldwert für Anzeige und Vergleich (nur Text, nie HTML)
function feldText(feld, wert) {
  if (feld === "aktiv") return wert === false ? "nein" : "ja";
  if (feld === "richtung") return richtungText(wert);
  if (feld === "uebersetzung") return uebersetzungText(wert);
  return wert === null || wert === undefined ? "–" : String(wert);
}

function teamTitel(nummer, teamname) {
  const standard = "Team " + nummer;
  return teamname && teamname !== standard ? standard + " – " + teamname : standard;
}

function teamKopf(nummer, teamname) {
  const kopf = neu("div", null, "editor-kopf");
  kopf.append(kennzeichen("team"), neu("h2", teamTitel(nummer, teamname), "team-titel"));
  return kopf;
}

function statusAnzeige(status) {
  const dd = neu("dd", null, "status status-" + status.status);
  dd.append(neu("span", STATUS_SYMBOL[status.status] || "", "symbol"), neu("span", status.text, "text"));
  return dd;
}

function teamAngaben(kopie) {
  const angaben = neu("dl", null, "angaben");
  const angabe = (titel, wert) => angaben.append(neu("dt", titel), neu("dd", wert));
  const herkunft = kopie.herkunft;
  angabe("Mapping", kopie.name);
  angabe("Eigene Version", "v" + kopie.version);
  angabe("Geändert", datumText(kopie.geaendert));
  angabe("Zuordnungen", anzahlText(kopie.zuordnungen.length, "Zuordnung", "Zuordnungen"));
  angabe("Herkunft", herkunft ? "Vorlage «" + herkunft.vorlage + "», Version " + herkunft.vorlage_version : "ohne Vorlage");
  if (herkunft && kopie.status.vorlage_version_aktuell !== null) {
    angabe("Aktuelle Vorlage", "Version " + kopie.status.vorlage_version_aktuell);
  }
  angaben.append(neu("dt", "Status"), statusAnzeige(kopie.status));
  return angaben;
}

function teamZuordnungen(zuordnungen) {
  const tabelle = neu("table", null, "zuordnungen nurlesen");
  tabelle.id = "team-tabelle";
  const kopf = neu("tr");
  for (const titel of ["Nr", "Bezeichnung", "Richtung", "MQTT-Topic", "Gruppenadresse", "DPT", "Übersetzung", "Aktiv"]) {
    kopf.append(neu("th", titel));
  }
  const thead = neu("thead");
  thead.append(kopf);
  const tbody = neu("tbody");
  zuordnungen.forEach((z, index) => {
    const zeile = neu("tr");
    if (z.aktiv === false) zeile.classList.add("inaktiv");
    zeile.append(neu("td", String(index + 1), "nr"), neu("td", z.bezeichnung), neu("td", richtungText(z.richtung)),
                 neu("td", z.topic), neu("td", z.gruppenadresse), neu("td", z.dpt),
                 neu("td", uebersetzungText(z.uebersetzung)), neu("td", feldText("aktiv", z.aktiv), "mitte"));
    tbody.append(zeile);
  });
  tabelle.append(thead, tbody);
  const huelle = neu("div", null, "tabelle-huelle");
  huelle.append(tabelle);
  if (zuordnungen.length === 0) huelle.append(neu("p", "Keine Zuordnungen.", "hinweis-text"));
  return huelle;
}

// Zusammenfassung des Vergleichs; Zahlen und Reihenfolge direkt aus vergleich() (Python).
function vergleichZusammenfassung(u) {
  const teile = [anzahlText(u.gleich, "gleich", "gleich"),
                 anzahlText(u.geaendert.length, "geändert", "geändert"),
                 u.nur_bisher.length + " nur in der Teamkopie",
                 u.nur_neu.length + " nur in der Vorlage"];
  let text = teile.join(" · ");
  if (u.reihenfolge_geaendert) text += " · Reihenfolge geändert";
  return text;
}

function vergleichAnzeigen(vergleich) {
  const bereich = neu("details", null, "vergleich");
  bereich.id = "team-vergleich";
  const status = vergleich.status;
  const u = vergleich.unterschiede;
  const titel = status.vorlage
    ? "Vergleich mit Vorlage «" + status.vorlage + "» (Version " + status.vorlage_version_aktuell + ")"
    : "Vergleich mit Vorlage";
  bereich.append(neu("summary", titel));
  if (!u) {
    bereich.dataset.ergebnis = "ohne_vorlage";
    bereich.append(neu("p", "Keine Vorlage zugeordnet – kein Vergleich möglich.", "hinweis-text"));
    return bereich;
  }
  const keinUnterschied = u.geaendert.length === 0 && u.nur_bisher.length === 0 && u.nur_neu.length === 0
                          && !u.reihenfolge_geaendert;
  bereich.dataset.ergebnis = keinUnterschied ? "gleich" : "unterschiede";
  const zusammenfassung = neu("p", keinUnterschied ? "Kein Unterschied zwischen Teamkopie und Vorlage."
                                                   : vergleichZusammenfassung(u), "vergleich-zusammenfassung");
  bereich.append(zusammenfassung);
  if (status.status === "neue_version") {
    bereich.append(neu("p", "Die Teamkopie stammt von Version " + status.vorlage_version_kopie
                            + ". Unterschiede können eigene Änderungen enthalten.", "hinweis-text"));
  }
  if (keinUnterschied) return bereich;
  if (u.geaendert.length + u.nur_bisher.length + u.nur_neu.length === 0) return bereich;   // nur Reihenfolge

  const tabelle = neu("table", null, "zuordnungen nurlesen vergleich-tabelle");
  const kopf = neu("tr");
  for (const t of ["", "Bezeichnung", "Feld", "Teamkopie", "Vorlage"]) kopf.append(neu("th", t));
  const thead = neu("thead");
  thead.append(kopf);
  const tbody = neu("tbody");
  const zeile = (art, symbol, bezeichnung, feld, bisher, neuWert, titelText) => {
    const tr = neu("tr", null, "diff-" + art);
    tr.dataset.art = art;
    const sym = neu("td", symbol, "diff-symbol");
    sym.title = titelText;
    tr.append(sym, neu("td", bezeichnung), neu("td", feld), neu("td", bisher), neu("td", neuWert));
    tbody.append(tr);
  };
  for (const eintrag of u.geaendert) {
    for (const f of eintrag.felder) {
      zeile("geaendert", "≠", eintrag.bezeichnung, FELD_TEXT[f.feld] || f.feld,
            feldText(f.feld, f.bisher), feldText(f.feld, f.neu), "geändert");
    }
  }
  for (const b of u.nur_bisher) zeile("nur_bisher", "−", b, "", "vorhanden", "fehlt", "nur in der Teamkopie");
  for (const b of u.nur_neu) zeile("nur_neu", "+", b, "", "fehlt", "vorhanden", "nur in der Vorlage");
  tabelle.append(thead, tbody);
  bereich.append(tabelle);
  return bereich;
}

function teamAnsichtAnzeigen(kopie, vergleich, teamname) {
  zustand.editor = null;
  document.body.dataset.geaendert = "nein";
  const inhalt = [teamKopf(kopie.team, teamname),
                  neu("p", "Nur Ansicht – Bearbeiten der Teamkopie folgt in einer späteren Etappe.", "hinweis-text"),
                  teamAngaben(kopie),
                  neu("h3", "Zuordnungen"),
                  teamZuordnungen(kopie.zuordnungen),
                  vergleichAnzeigen(vergleich)];
  hauptbereichSetzen("team", ...inhalt);
  el("hauptbereich").dataset.team = String(kopie.team);
}

function teamLeerAnzeigen(nummer, teamname) {
  zustand.editor = null;
  document.body.dataset.geaendert = "nein";
  hauptbereichSetzen("team_leer", teamKopf(nummer, teamname),
                     neu("p", "Team " + nummer + " hat noch keine Teamkopie.", "hinweis"),
                     neu("p", "Das Zuweisen einer Vorlage folgt in einer späteren Etappe.", "hinweis-text"));
  el("hauptbereich").dataset.team = String(nummer);
}

async function teamLaden(nummer) {
  zustand.teamAuswahl = nummer;
  zustand.auswahl = null;
  auswahlMarkieren();
  const eintrag = zustand.teams.find((t) => t.team === nummer);
  const teamname = eintrag ? eintrag.teamname : null;
  if (eintrag && eintrag.mapping === null) {
    teamLeerAnzeigen(nummer, teamname);
    return true;
  }
  hauptbereichHinweis("Teamkopie wird geladen …", "laedt");
  const kopie = await aufrufen("team_mapping_laden", nummer);
  if (!kopie.ok) {
    hauptbereichHinweis("Die Teamkopie konnte nicht geladen werden.", "fehler");
    fehlerMelden(kopie);
    return false;
  }
  const vergleich = await aufrufen("vergleich", nummer);
  if (!vergleich.ok) {
    hauptbereichHinweis("Der Vergleich konnte nicht geladen werden.", "fehler");
    fehlerMelden(vergleich);
    return false;
  }
  teamAnsichtAnzeigen(kopie.daten, vergleich.daten, teamname);
  return true;
}

// ------------------------------------------------------------------ Aktionen

async function ladeListen() {
  if (!zustand.stammdaten) {
    const stamm = await aufrufen("stammdaten");
    if (!stamm.ok) { fehlerMelden(stamm); return null; }
    zustand.stammdaten = stamm.daten;
  }
  const vorlagen = await aufrufen("vorlagen_liste");
  if (vorlagen.ok) {
    if (zustand.auswahl !== null && !vorlagen.daten.some((v) => v.name === zustand.auswahl)) zustand.auswahl = null;
    zeigeVorlagen(vorlagen.daten);
  }
  const teams = await aufrufen("teams_uebersicht");
  if (teams.ok) {
    zustand.teams = teams.daten;
    zeigeTeams(teams.daten);
  }
  const fehler = [vorlagen, teams].find((antwort) => !antwort.ok);
  if (fehler) { fehlerMelden(fehler); return null; }
  return vorlagen.daten;
}

async function vorlageLaden(name) {
  zustand.auswahl = name;
  zustand.teamAuswahl = null;
  auswahlMarkieren();
  hauptbereichHinweis("Vorlage wird geladen …", "laedt");
  const antwort = await aufrufen("vorlage_laden", name);
  if (!antwort.ok) {
    hauptbereichHinweis("Die Vorlage konnte nicht geladen werden.", "fehler");
    fehlerMelden(antwort);
    return false;
  }
  editorAnzeigen(antwort.daten);
  return true;
}

async function ladeAlles() {
  const liste = await ladeListen();
  if (liste === null) return;
  if (zustand.teamAuswahl !== null) {
    if (await teamLaden(zustand.teamAuswahl)) meldung("Daten geladen.", "ok");
  } else if (zustand.auswahl !== null) {
    if (await vorlageLaden(zustand.auswahl)) meldung("Daten geladen.", "ok");
  } else if (liste.length === 0) {
    hauptbereichHinweis("Noch keine Vorlagen vorhanden.", "leer");
    meldung("Daten geladen.", "ok");
  } else {
    hauptbereichHinweis("Bitte links eine Vorlage oder ein Team auswählen.", "keine_auswahl");
    meldung("Daten geladen.", "ok");
  }
}

async function aktualisierenAktion() {
  if (!(await verwerfenErlaubt())) return;
  await ladeAlles();
}

async function vorlageWaehlen(name) {
  if (!(await verwerfenErlaubt())) return;
  if (await vorlageLaden(name)) meldung("Vorlage «" + name + "» geladen.", "ok");
}

async function teamWaehlen(nummer) {
  if (!(await verwerfenErlaubt())) return;
  if (await teamLaden(nummer)) meldung("Team " + nummer + " geladen.", "ok");
}

async function neuAktion() {
  if (!(await verwerfenErlaubt())) return;
  zustand.auswahl = null;
  zustand.teamAuswahl = null;
  auswahlMarkieren();
  editorAnzeigen(null);
  meldung("Neue Vorlage: Name, Beschreibung und Zuordnungen erfassen, dann «Speichern».", "hinweis");
}

async function neuLadenAktion() {
  if (!zustand.editor || zustand.editor.modus !== "bearbeiten") return;
  if (!(await verwerfenErlaubt())) return;
  const name = zustand.editor.name;
  if (await vorlageLaden(name)) meldung("Vorlage «" + name + "» neu geladen.", "ok");
}

async function verwerfenAktion() {
  if (!zustand.editor) return;
  if (!(await verwerfenErlaubt())) return;
  if (zustand.editor.modus === "bearbeiten") {
    const name = zustand.editor.name;
    if (await vorlageLaden(name)) meldung("Änderungen verworfen.", "hinweis");
  } else {
    hauptbereichHinweis("Bitte links eine Vorlage auswählen.", "keine_auswahl");
    meldung("Neue Vorlage verworfen.", "hinweis");
  }
}

async function pruefenAktion() {
  markierungenEntfernen();
  const { daten, strukturfehler } = editorLesen();
  if (strukturfehler.length > 0) { strukturfehlerMelden(strukturfehler); return; }
  const antwort = await aufrufen("pruefen", daten);
  if (!antwort.ok) { fehlerMelden(antwort); return; }
  if (antwort.daten.gueltig) {
    meldung("Prüfung bestanden: " + anzahlText(antwort.daten.anzahl, "Zuordnung", "Zuordnungen") + " gültig.", "ok");
  } else {
    fehlerzeilenMarkieren(antwort.daten.fehlerliste);
    meldung(anzahlText(antwort.daten.fehlerliste.length, "Fehler", "Fehler") + " gefunden:", "fehler",
            antwort.daten.fehlerliste);
  }
}

async function speichernAktion() {
  if (!zustand.editor) return;
  markierungenEntfernen();
  const { daten, beschreibung, strukturfehler } = editorLesen();
  if (strukturfehler.length > 0) { strukturfehlerMelden(strukturfehler); return; }
  const version = zustand.editor.modus === "neu" ? 0 : zustand.editor.version;   // geladene Version (R2)
  const antwort = await aufrufen("vorlage_speichern", daten, beschreibung, version);
  if (!antwort.ok) {                                          // Editorinhalt bleibt unverändert
    const art = antwort.daten && antwort.daten.art;
    if (art === "versionskonflikt") konfliktAnzeigen(true);
    if (art === "validierung") {
      fehlerzeilenMarkieren(antwort.daten.fehlerliste);
      meldung(antwort.fehler, "fehler", antwort.daten.fehlerliste);
    } else {
      fehlerMelden(antwort);
    }
    return;
  }
  const ergebnis = antwort.daten;
  geaendertSetzen(false);
  zustand.auswahl = ergebnis.name;
  const liste = await ladeListen();
  if (liste === null) return;
  await vorlageLaden(ergebnis.name);
  let text = "Vorlage «" + ergebnis.name + "» gespeichert (Version " + ergebnis.version + ").";
  if (ergebnis.teams_betroffen.length > 0) {
    text += " Die Kopien von " + teamsText(ergebnis.teams_betroffen) + " bleiben unverändert und zeigen nun «neue Vorlagenversion».";
  }
  meldung(text, "ok");
}

async function loeschenAktion() {
  const editor = zustand.editor;
  if (!editor || editor.modus !== "bearbeiten") return;
  const zusatz = "Version " + editor.version + "." + (editor.geaendert ? " Ungespeicherte Änderungen gehen ebenfalls verloren." : "");
  if (!(await frage("Vorlage «" + editor.name + "» wirklich löschen?", "Löschen", zusatz))) return;
  const antwort = await aufrufen("vorlage_loeschen", editor.name, editor.version);
  if (!antwort.ok) { fehlerMelden(antwort); return; }
  const name = editor.name;
  zustand.auswahl = null;
  zustand.editor = null;
  const liste = await ladeListen();
  if (liste === null) return;
  hauptbereichHinweis(liste.length === 0 ? "Noch keine Vorlagen vorhanden." : "Bitte links eine Vorlage auswählen.",
                      liste.length === 0 ? "leer" : "keine_auswahl");
  meldung("Vorlage «" + name + "» gelöscht.", "ok");
}

// ------------------------------------------------------------------ Start

function start() {
  if (zustand.bereit) return;
  if (!window.pywebview || !window.pywebview.api) {
    meldung("Die Verbindung zu Python ist nicht verfügbar.", "fehler");
    return;
  }
  zustand.bereit = true;
  document.body.dataset.bereit = "ja";
  sperreSetzen();
  el("btn-aktualisieren").addEventListener("click", () => mitSperre(aktualisierenAktion));
  el("btn-neu").addEventListener("click", () => mitSperre(neuAktion));
  mitSperre(ladeAlles);
}

document.body.dataset.antworten = "0";
document.body.dataset.geaendert = "nein";
sperreSetzen();                                     // vor «pywebviewready»: alles gesperrt
window.addEventListener("pywebviewready", start);
// Muster aus AP1.1/AP1.3: Falls das Ereignis schon vor diesem Skript ausgelöst wurde,
// gilt die API erst als bereit, wenn eine konkrete Methode gebunden ist.
if (window.pywebview && window.pywebview.api && typeof window.pywebview.api.stammdaten === "function") {
  start();
}
