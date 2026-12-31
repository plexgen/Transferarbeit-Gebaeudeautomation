// Dozenten-Anwendung – Bereich «Mappings»
// AP6, Etappe 5a: Grundgerüst · 5b-1: Vorlagen anzeigen · 5b-2: Vorlagen erstellen, bearbeiten, prüfen, speichern, löschen
// · 5c-1: Teamkopie anzeigen und mit der Vorlage vergleichen · 5c-2: Teamkopie bearbeiten, prüfen, speichern, löschen
// · 5c-3a: Vorlage zuweisen – Auswahl und Vorschau · 5c-3b: Zuweisung ausführen, Ergebnis pro Team
// · 5d-1: Export von Vorlage und Teamkopie (gespeicherter Stand; Dialog in Python)
// · 5d-2: Team-Import – Einstieg und Vorschau (Unteretappe 1), Übernahme mit Bestätigungen (Unteretappe 2)
// · 5d-3a: Vorlagen-Import – Einstieg und Vorschau (nur lesend) · 5d-3b: Übernahme und Ergebnis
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
                  teamAuswahl: null, teams: [], vorlagen: [], zuweisen: null, importVorschau: null,
                  vorlageImport: null };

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
  if (zustandName !== "team" && zustandName !== "team_leer" && zustandName !== "import") delete bereich.dataset.team;
  if (zustandName !== "zuweisen") {                 // Zuweisen-Ablauf verlassen: nichts gespeichert (O-5c3-1)
    delete bereich.dataset.zwVorlage;
    zustand.zuweisen = null;
  }
  if (zustandName !== "zuweisen" && zustandName !== "import" && zustandName !== "vorlage_import") {
    delete bereich.dataset.schritt;
  }
  if (zustandName !== "import") zustand.importVorschau = null;   // Import-Vorschau verlassen: nichts gespeichert
  if (zustandName !== "vorlage_import") {                         // Vorlagen-Import-Vorschau verlassen (5d-3a)
    delete bereich.dataset.fall;
    zustand.vorlageImport = null;
  }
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

// Gemeinsame Zuordnungstabelle für Vorlagen und Teamkopien (5c-2): gleiche IDs und Texte wie in 5b-2,
// damit Lesen, Fehlermarkierung und Strukturprüfung für beide Editoren identisch arbeiten.
function zuordnungsEditor(zuordnungen) {
  const sd = zustand.stammdaten;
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
  for (const z of zuordnungen) tabelle.append(zeileErstellen(z));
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
  return { huelle, leer, plus };
}

// Baut den Editor für eine geladene Vorlage (bearbeiten) oder eine neue Vorlage (vorlage = null).
function editorAnzeigen(vorlage) {
  const modus = vorlage ? "bearbeiten" : "neu";
  zustand.editor = { art: "vorlage", modus: modus, name: vorlage ? vorlage.name : null,
                     version: vorlage ? vorlage.version : 0, teams: vorlage ? vorlage.teams : [], geaendert: false };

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

  const { huelle, leer, plus } = zuordnungsEditor(vorlage ? vorlage.zuordnungen : []);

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
  const unterAktionen = [];                              // Hinweise unter den Schaltflächen
  if (vorlage) {
    const loeschenKnopf = knopf("Löschen", "loeschen", "gefahr");
    loeschenKnopf.id = "btn-loeschen";
    if (vorlage.teams.length > 0) {                       // O-5b-5: gesperrt; die API bleibt massgebend
      loeschenKnopf.dataset.gesperrt = "ja";
      loeschHinweis.textContent = "Löschen nicht möglich: wird von " + teamsText(vorlage.teams) + " verwendet.";
      loeschHinweis.hidden = false;
    }
    loeschenKnopf.addEventListener("click", () => mitSperre(loeschenAktion));
    const zuweisenKnopf = knopf("Zuweisen an Teams …", "zuweisen", "neben-knopf");   // 5c-3a
    zuweisenKnopf.id = "btn-zuweisen";
    zuweisenKnopf.addEventListener("click", () => mitSperre(zuweisenAusVorlageAktion));
    const { exportKnopf, exportHinweis } = exportElemente();             // 5d-1: nur gespeicherte Vorlage
    aktionen.append(zuweisenKnopf, exportKnopf, loeschenKnopf);
    unterAktionen.push(exportHinweis);
  }

  felder.append(formular, neu("h3", "Zuordnungen"), huelle, leer, aktionen, ...unterAktionen, loeschHinweis);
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
  // L3 (5d-1): Export gesperrt, solange ungespeicherte Änderungen bestehen
  const exportKnopf = el("btn-export");
  if (exportKnopf) {
    exportKnopf.dataset.gesperrt = wert ? "ja" : "nein";
    el("ed-export-hinweis").hidden = !wert;
    sperreSetzen();
  }
}

// ------------------------------------------------------------------ Export (5d-1)
// Exportiert wird der gespeicherte Stand (export_vorlage / export_team). Den Speichern-Dialog öffnet Python;
// JavaScript übergibt und erhält keinen Pfad, nur den Dateinamen. Antwort null = Abbruch.

const EXPORT_GESPERRT_TEXT = "Export gesperrt: Bitte zuerst speichern oder Änderungen verwerfen.";

function exportElemente() {
  const exportKnopf = knopf("Exportieren …", "export", "neben-knopf");
  exportKnopf.id = "btn-export";
  exportKnopf.title = "Gespeicherten Stand als JSON-Datei exportieren";
  exportKnopf.addEventListener("click", () => mitSperre(exportAktion));
  const exportHinweis = neu("p", EXPORT_GESPERRT_TEXT, "hinweis-text export-hinweis");
  exportHinweis.id = "ed-export-hinweis";
  exportHinweis.hidden = true;
  return { exportKnopf, exportHinweis };
}

async function exportAktion() {
  const editor = zustand.editor;
  if (!editor || editor.modus !== "bearbeiten") return;
  if (editor.geaendert) {                                    // zusätzlich zur Sperre der Schaltfläche (L3)
    meldung(EXPORT_GESPERRT_TEXT, "hinweis");
    return;
  }
  const team = editor.art === "team";
  const was = team ? "Teamkopie von Team " + editor.team + " («" + editor.name + "»)" : "Vorlage «" + editor.name + "»";
  const antwort = team ? await aufrufen("export_team", editor.team) : await aufrufen("export_vorlage", editor.name);
  if (!antwort.ok) {                                         // Meldung aus Python enthält höchstens den Dateinamen
    fehlerMelden(antwort);
    return;
  }
  const d = antwort.daten;
  if (d === null) {
    meldung("Export abgebrochen – es wurde keine Datei geschrieben.", "hinweis");
    return;
  }
  if (typeof d !== "object" || typeof d.dateiname !== "string" || !Number.isInteger(d.version)) {
    meldung("Ungültige Antwort von Python – bitte prüfen, ob die Datei geschrieben wurde.", "fehler");
    return;
  }
  let text = was + ", Version " + d.version + ", exportiert als «" + d.dateiname + "».";
  if (d.version !== editor.version) {                        // inzwischen anderswo gespeichert
    text += " Hinweis: Die exportierte Version ist neuer als die angezeigte (v" + editor.version +
            ") – bitte «Neu laden» bzw. «Aktualisieren».";
  }
  meldung(text, "ok");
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
  // Teamkopie: Name nur lesbar (aus dem geladenen Zustand), keine Beschreibung (Schema 1)
  if (zustand.editor && zustand.editor.art === "team") {
    return { daten: { name: zustand.editor.name, zuordnungen: zuordnungen }, beschreibung: null,
             strukturfehler: strukturfehler };
  }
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

// ------------------------------------------------------------------ Teamkopie: Anzeige (5c-1) und Editor (5c-2)
// Schreibende Aufrufe nur team_mapping_speichern und team_mapping_loeschen, immer mit der geladenen Version
// (zustand.editor.version, mindestens 1) und nur für das gewählte Team.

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

// Beschriftung des Vergleichs (bisher = erste Seite, neu = zweite Seite). Standard unverändert «Teamkopie»/«Vorlage»;
// beim Team-Import «Bisher»/«Import» (O-5d-10).
const VERGLEICH_STANDARD = { bisher: "Teamkopie", neu: "Vorlage",
                             nurBisher: "nur in der Teamkopie", nurNeu: "nur in der Vorlage" };
const VERGLEICH_IMPORT = { bisher: "Bisher", neu: "Import", nurBisher: "nur bisher", nurNeu: "nur im Import" };

// Zusammenfassung des Vergleichs; Zahlen und Reihenfolge direkt aus vergleich() (Python).
function vergleichZusammenfassung(u, beschriftung = VERGLEICH_STANDARD) {
  const teile = [anzahlText(u.gleich, "gleich", "gleich"),
                 anzahlText(u.geaendert.length, "geändert", "geändert"),
                 u.nur_bisher.length + " " + beschriftung.nurBisher,
                 u.nur_neu.length + " " + beschriftung.nurNeu];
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
  // O-5c2-3: Vergleich immer mit dem gespeicherten Stand; nach dem Speichern wird er neu geladen.
  bereich.append(neu("p", "Vergleich mit dem gespeicherten Stand der Teamkopie – ungespeicherte Änderungen im " +
                          "Editor sind nicht berücksichtigt.", "hinweis-text vergleich-stand"));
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
  const tabelle = vergleichTabelle(u);
  if (tabelle) bereich.append(tabelle);
  return bereich;
}

// Tabelle der Unterschiede (≠ / − / +) aus vergleich() bzw. zuweisen_vorschau(); null, wenn es keine Zeilen gibt
// (nur Reihenfolge geändert). Gemeinsam für den Vergleich im Team-Editor und die Zuweisen-Vorschau (5c-3a).
function vergleichTabelle(u, beschriftung = VERGLEICH_STANDARD) {
  if (u.geaendert.length + u.nur_bisher.length + u.nur_neu.length === 0) return null;
  const tabelle = neu("table", null, "zuordnungen nurlesen vergleich-tabelle");
  const kopf = neu("tr");
  for (const t of ["", "Bezeichnung", "Feld", beschriftung.bisher, beschriftung.neu]) kopf.append(neu("th", t));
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
  for (const b of u.nur_bisher) zeile("nur_bisher", "−", b, "", "vorhanden", "fehlt", beschriftung.nurBisher);
  for (const b of u.nur_neu) zeile("nur_neu", "+", b, "", "fehlt", "vorhanden", beschriftung.nurNeu);
  tabelle.append(thead, tbody);
  return tabelle;
}

// Team-Editor (5c-2): gleiche Zuordnungstabelle wie bei Vorlagen; Name nur lesbar, keine Beschreibung.
function teamEditorAnzeigen(kopie, vergleich, teamname) {
  zustand.editor = { art: "team", modus: "bearbeiten", team: kopie.team, name: kopie.name, version: kopie.version,
                     herkunft: kopie.herkunft, status: kopie.status, geaendert: false };

  const kopfzeile = teamKopf(kopie.team, teamname);
  const marker = neu("span", "● geändert", "geaendert-marker");
  marker.id = "ed-geaendert";
  marker.hidden = true;
  kopfzeile.append(marker);

  const konflikt = neu("div", null, "konflikt");
  konflikt.id = "ed-konflikt";
  konflikt.hidden = true;
  const neuLaden = knopf("Neu laden (eigene Änderungen verwerfen)", "neu-laden");
  neuLaden.addEventListener("click", () => mitSperre(() => teamNeuLadenAktion("neu-laden")));
  konflikt.append(neu("p", "Diese Teamkopie wurde inzwischen geändert oder gelöscht. Ihre Änderungen wurden nicht " +
                           "gespeichert; der neuere Stand wurde nicht überschrieben."), neuLaden);

  const felder = neu("fieldset");
  felder.id = "editor-felder";
  const { huelle, leer, plus } = zuordnungsEditor(kopie.zuordnungen);

  const aktionen = neu("div", null, "aktionen");
  const pruefenKnopf = knopf("Prüfen", "pruefen");
  pruefenKnopf.id = "btn-pruefen";
  pruefenKnopf.addEventListener("click", () => mitSperre(pruefenAktion));
  const speichernKnopf = knopf("Speichern", "speichern", "haupt-knopf");
  speichernKnopf.id = "btn-speichern";
  speichernKnopf.addEventListener("click", () => mitSperre(teamSpeichernAktion));
  const verwerfenKnopf = knopf("Verwerfen", "verwerfen", "neben-knopf");
  verwerfenKnopf.id = "btn-verwerfen";
  verwerfenKnopf.addEventListener("click", () => mitSperre(() => teamNeuLadenAktion("verwerfen")));
  const loeschenKnopf = knopf("Löschen", "loeschen", "gefahr");
  loeschenKnopf.id = "btn-loeschen";
  loeschenKnopf.addEventListener("click", () => mitSperre(teamLoeschenAktion));
  const { exportKnopf, exportHinweis } = exportElemente();               // 5d-1
  const importKnopf = importKnopfErstellen(kopie.team);                  // 5d-2
  aktionen.append(plus, pruefenKnopf, speichernKnopf, verwerfenKnopf, exportKnopf, importKnopf, loeschenKnopf);

  felder.append(neu("h3", "Zuordnungen"), huelle, leer, aktionen, exportHinweis);
  felder.addEventListener("input", () => geaendertSetzen(true));
  felder.addEventListener("change", () => geaendertSetzen(true));

  hauptbereichSetzen("team", kopfzeile, teamAngaben(kopie), konflikt, felder, vergleichAnzeigen(vergleich));
  el("hauptbereich").dataset.team = String(kopie.team);
  zeilenNummerieren();
  geaendertSetzen(false);
  sperreSetzen();
}

function teamLeerAnzeigen(nummer, teamname) {
  zustand.editor = null;
  document.body.dataset.geaendert = "nein";
  // 5c-3a: Einstieg in den Zuweisen-Ablauf mit diesem Team vorausgewählt (O-5c3-4)
  const zuweisen = knopf("Vorlage zuweisen …", "zuweisen");
  zuweisen.id = "btn-team-zuweisen";
  const aktionen = neu("div", null, "aktionen");
  aktionen.append(zuweisen, importKnopfErstellen(nummer));               // 5d-2: Import in Team ohne Kopie
  const inhalt = [teamKopf(nummer, teamname), neu("p", "Team " + nummer + " hat noch keine Teamkopie.", "hinweis"),
                  aktionen];
  if (zustand.vorlagen.length === 0) {
    zuweisen.dataset.gesperrt = "ja";
    inhalt.push(neu("p", "Es gibt noch keine Vorlage, die zugewiesen werden könnte.", "hinweis-text"));
  }
  zuweisen.addEventListener("click", () => mitSperre(() => zuweisenAusTeamAktion(nummer)));
  hauptbereichSetzen("team_leer", ...inhalt);
  el("hauptbereich").dataset.team = String(nummer);
  sperreSetzen();
}

// ------------------------------------------------------------------ Team-Import (5d-2: Einstieg, Vorschau, Übernahme)
// Unteretappe 1: import_lesen (Dialog und Prüfung in Python, kein Pfad in JavaScript). Die Vorschau-Antwort wird
// unverändert gespeichert und nie verändert (L4).
// Unteretappe 2: «Importieren» erst mit allen von Python verlangten Häkchen; Abschlussrückfrage; genau ein Aufruf
// import_uebernehmen mit vorschau.daten unverändert, Version aus vorschau.bestehend und den gesetzten Häkchen.
// Python prüft alles erneut und ist massgebend. Nach einem Fehler ist diese Vorschau verbraucht (kein zweiter
// Versuch mit derselben Vorschau) – neue Vorschau nur über «Datei erneut wählen».

const IMPORT_BESTAETIGUNG_TEXT = {
  anderes_team: (v) => "Datei von Team " + v.team_datei + " in Team " + v.ziel_team + " übernehmen (die Teamnummer " +
                       "wird auf " + v.ziel_team + " gesetzt)",
  ersetzen: () => "Ersetzen der Teamkopie bestätigen",
  unterschiede_verwerfen: () => "Unterschiede verwerfen (bisherige Zuordnungen gehen verloren)",
};

function importKnopfErstellen(team) {
  const b = knopf("Importieren …", "import", "neben-knopf");
  b.id = "btn-import";
  b.title = "JSON-Datei als Teamkopie von Team " + team + " importieren (mit Vorschau)";
  b.addEventListener("click", () => mitSperre(() => importAusTeamAktion(team)));
  return b;
}

function teamnameVon(team) {
  const eintrag = zustand.teams.find((t) => t.team === team);
  return eintrag ? eintrag.teamname : null;
}

// Einstieg: Zielteam steht vor dem Dialog fest (Meldung); ungespeicherte Änderungen nur nach ausdrücklicher
// Bestätigung verwerfen (F-5d2-1), sonst kein Dialog.
async function importAusTeamAktion(team) {
  const editor = zustand.editor;
  if (editor && editor.geaendert) {
    const weiter = await frage("Ungespeicherte Änderungen verwerfen?", "Änderungen verwerfen und Import fortsetzen",
                               "Die Änderungen an der Teamkopie von Team " + team + " gehen verloren; danach wird die " +
                               "Importdatei gewählt.");
    if (!weiter) {
      meldung("Import abgebrochen – die Änderungen bleiben erhalten.", "hinweis");
      return;
    }
    if (!(await teamLaden(team))) return;                     // Änderungen ausdrücklich verworfen: gespeicherter Stand
  }
  meldung("Importdatei für " + teamTitel(team, teamnameVon(team)) + " wählen …", "hinweis");
  const antwort = await aufrufen("import_lesen", "team", team);
  if (!antwort.ok) {                                          // Meldung aus Python ohne Pfad; keine Vorschau
    fehlerMelden(antwort);
    return;
  }
  if (antwort.daten === null) {
    meldung("Import abgebrochen – es wurde nichts geändert. (Dialog abgebrochen oder nicht verfügbar.)", "hinweis");
    return;
  }
  importVorschauAnzeigen(team, antwort.daten);
  meldung("Vorschau für den Import in " + teamTitel(team, teamnameVon(team)) + " – es wurde nichts gespeichert.",
          "hinweis");
}

function importHerkunftText(h) {
  if (!h) return "keine Angabe";
  return "exportiert als Version " + h.version + ", " +
         (h.vorlage ? "Vorlage «" + h.vorlage + "», Version " + h.vorlage_version : "ohne Vorlage");
}

function importVorschauAnzeigen(team, vorschau) {
  zustand.editor = null;
  document.body.dataset.geaendert = "nein";
  const name = teamTitel(team, teamnameVon(team));
  const kopf = neu("div", null, "editor-kopf");
  kopf.append(kennzeichen("team"), neu("h2", "Import in " + name, "team-titel"));

  const angaben = neu("dl", null, "angaben");
  const angabe = (titel, wert) => angaben.append(neu("dt", titel), neu("dd", wert));
  angabe("Ziel", name);
  angabe("Datei", vorschau.dateiname);
  angabe("Mapping", vorschau.name);
  angabe("Zuordnungen", anzahlText(vorschau.anzahl, "Zuordnung", "Zuordnungen"));
  angabe("Team in der Datei", "Team " + vorschau.team_datei + (vorschau.anderes_team ? " – anderes Team als das Ziel" : ""));
  angabe("Herkunft der Datei", importHerkunftText(vorschau.herkunft));
  const b = vorschau.bestehend;
  angabe("Teamkopie", b ? "Bestehende Teamkopie Version " + b.version + " wird ersetzt" : "Neue Teamkopie");
  if (b) {
    angaben.append(neu("dt", "Bisheriger Status"), statusAnzeige(b.status));
    angabe("Bisherige Herkunft", b.herkunft ? "Vorlage «" + b.herkunft.vorlage + "», Version " + b.herkunft.vorlage_version
                                            : "ohne Vorlage");
  }

  const bezug = neu("div", null, "import-ohne-vorlage");             // L6, hervorgehoben
  bezug.id = "im-ohne-vorlage";
  bezug.append(neu("p", "Nach dem Import hat die Teamkopie keinen Vorlagenbezug mehr (Status «ohne Vorlage»). " +
                        "Vergleich, Übernehmen und Zurücksetzen gegenüber einer Vorlage sind danach nicht möglich; " +
                        "die Herkunft aus der Datei wird nicht übernommen."));
  if (b && b.herkunft) {
    const verlust = neu("p", "Bisher: Vorlage «" + b.herkunft.vorlage + "», Version " + b.herkunft.vorlage_version +
                             " – dieser Bezug geht verloren.", "import-bezug-verloren");
    verlust.id = "im-bezug-verloren";
    bezug.append(verlust);
  }

  const vergleich = neu("section", null, "import-vergleich");
  vergleich.id = "im-vergleich";
  vergleich.append(neu("h3", "Unterschiede «Bisher» ↔ «Import»"));
  const u = vorschau.unterschiede;
  if (!b || !u) {
    vergleich.append(neu("p", "Neue Teamkopie – Team " + team + " hat noch keine Kopie, es gibt nichts zu vergleichen.",
                         "hinweis-text"));
  } else if (u.inhalt_gleich) {
    vergleich.append(neu("p", "Inhalt gleich wie die bisherige Teamkopie.", "hinweis-text"));
  } else {
    vergleich.append(neu("p", vergleichZusammenfassung(u, VERGLEICH_IMPORT), "vergleich-zusammenfassung"));
    const tabelle = vergleichTabelle(u, VERGLEICH_IMPORT);
    if (tabelle) vergleich.append(tabelle);
  }

  const bestaetigungen = neu("section", null, "import-bestaetigungen");
  bestaetigungen.id = "im-bestaetigungen";
  for (const bestaetigung of vorschau.bestaetigungen) {             // genau die von Python verlangten Bestätigungen
    const zeile = neu("label", null, "zw-bestaetigung");
    const box = neu("input");
    box.type = "checkbox";
    box.dataset.bestaetigung = bestaetigung;
    const text = IMPORT_BESTAETIGUNG_TEXT[bestaetigung];
    zeile.append(box, neu("span", text ? text(vorschau) : bestaetigung));
    bestaetigungen.append(zeile);
  }
  if (vorschau.bestaetigungen.length === 0) {
    bestaetigungen.append(neu("p", "Keine zusätzliche Bestätigung nötig.", "hinweis-text"));
  }

  const freigabe = neu("p", "", "import-freigabe");
  freigabe.id = "im-freigabe";

  const importieren = knopf("Importieren", "im-importieren", "haupt-knopf");
  importieren.id = "btn-im-importieren";
  importieren.dataset.gesperrt = "ja";                               // frei erst mit allen Häkchen
  importieren.addEventListener("click", () => mitSperre(importUebernehmenAktion));
  const abbrechen = knopf("Abbrechen", "im-abbrechen", "neben-knopf");
  abbrechen.id = "btn-im-abbrechen";
  abbrechen.addEventListener("click", () => mitSperre(async () => {
    if (await teamLaden(team)) meldung("Import abgebrochen – es wurde nichts geändert.", "hinweis");
  }));
  const erneut = knopf("Datei erneut wählen …", "im-erneut", "neben-knopf");
  erneut.id = "btn-im-erneut";
  erneut.hidden = true;                                              // nur nach einem Fehler der Übernahme
  erneut.addEventListener("click", () => mitSperre(() => importAusTeamAktion(team)));
  const aktionen = neu("div", null, "aktionen");
  aktionen.append(importieren, erneut, abbrechen);
  const fehlerBox = neu("div", null, "import-fehler");
  fehlerBox.id = "im-fehler";
  fehlerBox.hidden = true;

  hauptbereichSetzen("import", kopf, angaben, bezug, vergleich,
                     neu("p", "Übernommen wird der angezeigte Inhalt; spätere Änderungen an der Datei wirken nicht.",
                         "hinweis-text"),
                     bestaetigungen, freigabe, fehlerBox, aktionen,
                     neu("p", "Vorschau – es wurde noch nichts gespeichert.", "hinweis-text"));
  zustand.importVorschau = { team: team, vorschau: vorschau, verbraucht: false };   // vorschau unverändert (L4)
  const bereich = el("hauptbereich");
  bereich.dataset.team = String(team);
  bereich.dataset.schritt = "vorschau";
  bestaetigungen.addEventListener("change", importFreigabeAktualisieren);
  importFreigabeAktualisieren();
}

// Häkchen nur aus der Oberfläche lesen – nie setzen.
function importBestaetigt(bestaetigung) {
  const box = document.querySelector('#im-bestaetigungen [data-bestaetigung="' + bestaetigung + '"]');
  return !!box && box.checked === true;
}

// «Importieren» frei genau dann, wenn alle von Python verlangten Bestätigungen gesetzt sind und die Vorschau
// nicht durch einen Fehler verbraucht ist.
function importFreigabeAktualisieren() {
  const iv = zustand.importVorschau;
  const knopfImport = el("btn-im-importieren");
  if (!iv || !knopfImport) return;
  const alle = iv.vorschau.bestaetigungen.every(importBestaetigt);
  const frei = alle && !iv.verbraucht;
  knopfImport.dataset.gesperrt = frei ? "nein" : "ja";
  el("im-freigabe").textContent = iv.verbraucht
    ? "✗ Diese Vorschau ist nach dem Fehler nicht mehr verwendbar – bitte die Datei erneut wählen."
    : alle ? "✓ Alle nötigen Bestätigungen gesetzt." : "✗ Noch nicht alle nötigen Bestätigungen gesetzt.";
  el("im-freigabe").dataset.frei = frei ? "ja" : "nein";
  sperreSetzen();
}

async function importUebernehmenAktion() {
  const iv = zustand.importVorschau;
  if (!iv || iv.verbraucht) return;
  const vorschau = iv.vorschau;
  const team = iv.team;
  if (!vorschau.bestaetigungen.every(importBestaetigt)) {           // zusätzlich zur Sperre der Schaltfläche
    meldung("Bitte zuerst alle nötigen Bestätigungen setzen.", "hinweis");
    return;
  }
  // Nur verlangte UND gesetzte Bestätigungen; Version ausschliesslich aus der Vorschau
  const gesetzt = (b) => vorschau.bestaetigungen.includes(b) && importBestaetigt(b);
  const ersetzen = gesetzt("ersetzen");
  const verwerfen = gesetzt("unterschiede_verwerfen");
  const anderesTeam = gesetzt("anderes_team");
  const bestehend = vorschau.bestehend;
  const erwarteteVersion = bestehend ? bestehend.version : 0;
  const ziel = teamTitel(team, teamnameVon(team));
  const zusatz = [bestehend ? "Die bisherige Teamkopie (Version " + bestehend.version + ") wird vollständig ersetzt."
                            : "Es wird eine neue Teamkopie angelegt.",
                  anderesTeam ? "Die Datei stammt von Team " + vorschau.team_datei + "; die Teamnummer wird auf " + team +
                                " gesetzt." : "",
                  verwerfen ? "Die Unterschiede zur bisherigen Teamkopie gehen verloren." : "",
                  "Danach hat die Teamkopie keinen Vorlagenbezug mehr (Status «ohne Vorlage»)."]
    .filter((s) => s).join(" ");
  if (!(await frage("Datei «" + vorschau.dateiname + "» in " + ziel + " importieren?", "Importieren", zusatz))) {
    meldung("Import abgebrochen – es wurde nichts gespeichert; die Vorschau bleibt.", "hinweis");
    return;
  }
  const antwort = await aufrufen("import_uebernehmen", "team", vorschau.daten, team, erwarteteVersion, ersetzen,
                                 verwerfen, anderesTeam);
  if (!antwort.ok) {
    await importFehlerAnzeigen(antwort);                     // Belegt-Sperre bis zum Abschluss der Fehleranzeige
    return;
  }
  const d = antwort.daten;
  await ladeListen();
  if (!(await teamLaden(team))) return;
  const status = d && d.status ? d.status : null;
  const ohneVorlage = status && status.status === "ohne_vorlage";
  meldung("Datei «" + vorschau.dateiname + "» in " + ziel + " importiert: «" + (d ? d.name : vorschau.name) + "», Version " +
          (d ? d.version : "?") + ". " + (ohneVorlage ? "Die Teamkopie hat keinen Vorlagenbezug (Status «ohne Vorlage»)."
                                                      : "Status: " + (status ? status.text : "unbekannt") + "."), "ok");
}

// Fehler der Übernahme: Vorschau bleibt sichtbar, ist aber verbraucht; keine Wiederholung mit denselben Daten.
async function importFehlerAnzeigen(antwort) {
  const iv = zustand.importVorschau;
  if (iv) iv.verbraucht = true;
  const art = antwort.daten && antwort.daten.art;
  const hinweis = {
    versionskonflikt: "Die Teamkopie wurde seit der Vorschau geändert, angelegt oder gelöscht. Es wurde nichts " +
                      "gespeichert. Bitte die Datei erneut wählen, um eine neue Vorschau zu erstellen.",
    bestaetigung: "Python verlangt eine weitere Bestätigung. Es wurde nichts gespeichert. Bitte die Datei erneut wählen.",
    validierung: "Der Inhalt ist ungültig. Es wurde nichts gespeichert; die bisherige Teamkopie bleibt unverändert.",
  }[art] || "Es wurde nichts gespeichert; die bisherige Teamkopie bleibt unverändert.";
  await ladeListen();                                        // Seitenleiste aktuell; Hauptbereich bleibt die Vorschau
  const box = el("im-fehler");
  if (box) {
    box.replaceChildren(neu("p", "Import fehlgeschlagen: " + antwort.fehler, "import-fehler-text"), neu("p", hinweis));
    box.hidden = false;
  }
  const erneut = el("btn-im-erneut");
  if (erneut) erneut.hidden = false;
  importFreigabeAktualisieren();
  fehlerMelden(antwort);
}

// ------------------------------------------------------------------ Vorlagen-Import (5d-3a: Einstieg und Vorschau)
// Nur lesend: import_lesen("vorlage") öffnet den Dialog in Python und prüft die Datei; die Vorschau-Antwort wird
// unverändert gespeichert, vorschau.daten wird weder gelesen noch verändert (L4). Kein Umbenennen (O-5d-3).
// Drei Fälle nur aus den Vorschau-Feldern (12.5): N – neue Vorlage, E – bestehende Vorlage ersetzen,
// K – Namenskonflikt (Gross-/Kleinschreibung; hat Vorrang, kein «Importieren»).
// Die Schaltfläche «Importieren …» entsteht einmalig beim Start unmittelbar nach «Neu» (index.html unverändert).
// 5d-3b: «Importieren» erst mit allen von Python verlangten Häkchen; Abschlussrückfrage; genau ein Aufruf
// import_uebernehmen mit vorschau.daten unverändert, Version ausschliesslich aus der Vorschau (neu: 0) und «ersetzen»
// nur aus dem gesetzten Häkchen. Python prüft alles erneut und ist massgebend. Nach jedem Fehler ist die Vorschau
// verbraucht (E-5d2-2) – neue Vorschau nur über «Datei erneut wählen …».

const VORLAGE_IMPORT_BESTAETIGUNG_TEXT = {
  ersetzen: "Ersetzen der Vorlage bestätigen",
};

// Einmalig in start(): Duplikatschutz über die ID; data-aktion → Belegt-Sperre (sperreSetzen).
function vorlageImportKnopfEinfuegen() {
  if (el("btn-vorlage-import")) return;
  const neuKnopf = el("btn-neu");
  if (!neuKnopf) return;
  const b = knopf("Importieren …", "vorlage-import");
  b.id = "btn-vorlage-import";
  b.title = "JSON-Datei als Vorlage importieren (mit Vorschau)";
  b.addEventListener("click", () => mitSperre(vorlageImportAktion));
  neuKnopf.after(b);
}

function vorlageImportPlatzhalter() {
  if (zustand.vorlagen.length === 0) hauptbereichHinweis("Noch keine Vorlagen vorhanden.", "leer");
  else hauptbereichHinweis("Bitte links eine Vorlage oder ein Team auswählen.", "keine_auswahl");
}

// Bestätigtes Verwerfen (O-5d3-2): gespeicherten Stand des bisherigen Editors laden bzw. neue Vorlage schliessen.
async function vorlageImportVerwerfen(editor) {
  if (editor.art === "team") return teamLaden(editor.team);
  if (editor.modus === "bearbeiten") return vorlageLaden(editor.name);
  zustand.auswahl = null;
  zustand.teamAuswahl = null;
  auswahlMarkieren();
  vorlageImportPlatzhalter();
  return true;
}

// Vorherige Auswahl für «Abbrechen» in der Vorschau (O-5d3-5)
function vorlageImportZurueck() {
  if (zustand.teamAuswahl !== null) return { team: zustand.teamAuswahl };
  if (zustand.auswahl !== null) return { vorlage: zustand.auswahl };
  return null;
}

// Einstieg: ungespeicherte Änderungen in jedem Editor nur nach ausdrücklicher Bestätigung verwerfen, sonst kein Dialog.
async function vorlageImportAktion() {
  const editor = zustand.editor;
  if (editor && editor.geaendert) {
    const weiter = await frage("Ungespeicherte Änderungen verwerfen?", "Änderungen verwerfen und Import fortsetzen",
                               "Die Änderungen im Editor gehen verloren; danach wird die Importdatei für eine " +
                               "Vorlage gewählt.");
    if (!weiter) {
      meldung("Import abgebrochen – die Änderungen bleiben erhalten.", "hinweis");
      return;
    }
    if (!(await vorlageImportVerwerfen(editor))) return;
  }
  const zurueck = vorlageImportZurueck();
  meldung("Importdatei für eine Vorlage wählen …", "hinweis");
  const antwort = await aufrufen("import_lesen", "vorlage");
  if (!antwort.ok) {                                          // Meldung aus Python ohne Pfad; keine Vorschau
    fehlerMelden(antwort);
    return;
  }
  if (antwort.daten === null) {
    meldung("Import abgebrochen – es wurde nichts geändert. (Dialog abgebrochen oder nicht verfügbar.)", "hinweis");
    return;
  }
  const fall = vorlageImportVorschauAnzeigen(antwort.daten, zurueck);
  if (fall === "K") {
    meldung("Import nicht möglich: Es gibt bereits die Vorlage «" + antwort.daten.namenskonflikt + "» – es wurde " +
            "nichts gespeichert.", "fehler");
  } else {
    meldung("Vorschau für den Import der Vorlage «" + antwort.daten.name + "» – es wurde nichts gespeichert.", "hinweis");
  }
}

function vorlageImportVorschauAnzeigen(vorschau, zurueck) {
  zustand.editor = null;
  document.body.dataset.geaendert = "nein";
  const konflikt = vorschau.namenskonflikt !== null && vorschau.namenskonflikt !== undefined;
  const b = konflikt ? null : vorschau.bestehend;
  const fall = konflikt ? "K" : b ? "E" : "N";
  const kopf = neu("div", null, "editor-kopf");
  kopf.append(kennzeichen("vorlage"), neu("h2", "Vorlage importieren", "vorlage-titel"));

  const angaben = neu("dl", null, "angaben");
  const angabe = (titel, wert) => angaben.append(neu("dt", titel), neu("dd", wert));
  angabe("Datei", vorschau.dateiname);
  angabe("Mapping", vorschau.name);
  angabe("Zuordnungen", anzahlText(vorschau.anzahl, "Zuordnung", "Zuordnungen"));
  angabe("Herkunft der Datei", importHerkunftText(vorschau.herkunft));
  angabe("Ziel", fall === "K" ? "Import nicht möglich – Namenskonflikt"
                 : fall === "E" ? "Bestehende Vorlage Version " + b.version + " wird ersetzt" : "Neue Vorlage");

  const inhalt = [kopf, angaben];
  if (fall === "K") {
    const hinweis = neu("div", null, "import-namenskonflikt");              // hervorgehoben, Import gesperrt (L2)
    hinweis.id = "vi-namenskonflikt";
    hinweis.append(neu("p", "Es gibt bereits die Vorlage «" + vorschau.namenskonflikt + "». Vorlagennamen werden " +
                            "ohne Unterscheidung von Gross-/Kleinschreibung verglichen. Ein Import unter dem Namen «" +
                            vorschau.name + "» ist nicht möglich; die Datei wird nicht umbenannt."));
    inhalt.push(hinweis);
  } else {
    if (fall === "N") inhalt.push(neu("p", "Wird als neue Vorlage angelegt (Version 1, ohne Beschreibung).", "import-neu"));
    const vergleich = neu("section", null, "import-vergleich");
    vergleich.id = "vi-vergleich";
    vergleich.append(neu("h3", "Unterschiede «Bisher» ↔ «Import»"));
    const u = vorschau.unterschiede;
    if (fall === "N" || !u) {
      vergleich.append(neu("p", "Neue Vorlage – es gibt nichts zu vergleichen.", "hinweis-text"));
    } else if (u.inhalt_gleich) {
      vergleich.append(neu("p", "Inhalt gleich wie die bisherige Vorlage – Ersetzen erhöht trotzdem die Version.",
                           "hinweis-text"));
    } else {
      vergleich.append(neu("p", vergleichZusammenfassung(u, VERGLEICH_IMPORT), "vergleich-zusammenfassung"));
      const tabelle = vergleichTabelle(u, VERGLEICH_IMPORT);
      if (tabelle) vergleich.append(tabelle);
    }
    inhalt.push(vergleich);
    if (fall === "E") {                                                     // betroffene Teams vor dem Ersetzen (L5)
      const teams = neu("section", null, "import-teams");
      teams.id = "vi-teams";
      teams.append(neu("h3", "Betroffene Teams"));
      if (b.teams.length === 0) {
        teams.append(neu("p", "Die Vorlage wird von keinem Team verwendet.", "hinweis-text"));
      } else {
        const liste = neu("ul");
        for (const nummer of b.teams) liste.append(neu("li", teamTitel(nummer, teamnameVon(nummer))));
        teams.append(liste, neu("p", "Die Teamkopien dieser Teams bleiben unverändert und zeigen danach «neue " +
                                     "Vorlagenversion».", "hinweis-text e8"));
      }
      teams.append(neu("p", "Die bisherige Beschreibung bleibt erhalten.", "hinweis-text"));
      inhalt.push(teams);
    }
  }
  inhalt.push(neu("p", "Übernommen wird der angezeigte Inhalt; spätere Änderungen an der Datei wirken nicht.",
                  "hinweis-text"));

  const aktionen = neu("div", null, "aktionen");
  const freigabe = neu("p", "", "import-freigabe");
  freigabe.id = "vi-freigabe";
  const bestaetigungen = neu("section", null, "import-bestaetigungen");
  bestaetigungen.id = "vi-bestaetigungen";
  if (fall !== "K") {                                                       // Fall K: keine Häkchen, kein «Importieren»
    for (const bestaetigung of vorschau.bestaetigungen) {                   // genau die von Python verlangten Bestätigungen
      const zeile = neu("label", null, "zw-bestaetigung");
      const box = neu("input");
      box.type = "checkbox";
      box.dataset.bestaetigung = bestaetigung;
      zeile.append(box, neu("span", VORLAGE_IMPORT_BESTAETIGUNG_TEXT[bestaetigung] || bestaetigung));
      bestaetigungen.append(zeile);
    }
    if (vorschau.bestaetigungen.length === 0) {
      bestaetigungen.append(neu("p", "Keine zusätzliche Bestätigung nötig.", "hinweis-text"));
    }
    const importieren = knopf("Importieren", "vi-importieren", "haupt-knopf");
    importieren.id = "btn-vi-importieren";
    importieren.dataset.gesperrt = "ja";                                    // frei erst mit allen Häkchen
    importieren.addEventListener("click", () => mitSperre(vorlageImportUebernehmenAktion));
    const erneut = knopf("Datei erneut wählen …", "vi-erneut", "neben-knopf");
    erneut.id = "btn-vi-erneut";
    erneut.hidden = true;                                                   // nur nach einem Fehler der Übernahme
    erneut.addEventListener("click", () => mitSperre(vorlageImportAktion));
    aktionen.append(importieren, erneut);
    const fehlerBox = neu("div", null, "import-fehler");
    fehlerBox.id = "vi-fehler";
    fehlerBox.hidden = true;
    inhalt.push(bestaetigungen, freigabe, fehlerBox);
  } else {
    freigabe.textContent = "✗ Import nicht möglich – Namenskonflikt.";
    freigabe.dataset.frei = "nein";
    inhalt.push(freigabe);
  }
  const abbrechen = knopf("Abbrechen", "vi-abbrechen", "neben-knopf");
  abbrechen.id = "btn-vi-abbrechen";
  abbrechen.addEventListener("click", () => mitSperre(vorlageImportAbbrechenAktion));
  aktionen.append(abbrechen);
  inhalt.push(aktionen, neu("p", "Vorschau – es wurde noch nichts gespeichert.", "hinweis-text"));

  hauptbereichSetzen("vorlage_import", ...inhalt);
  zustand.vorlageImport = { vorschau: vorschau, verbraucht: false, zurueck: zurueck, fall: fall };   // unverändert (L4)
  const bereich = el("hauptbereich");
  bereich.dataset.schritt = "vorschau";
  bereich.dataset.fall = fall;
  bestaetigungen.addEventListener("change", vorlageImportFreigabeAktualisieren);
  vorlageImportFreigabeAktualisieren();
  sperreSetzen();
  return fall;
}

// Häkchen nur aus der Oberfläche lesen – nie setzen.
function vorlageImportBestaetigt(bestaetigung) {
  const box = document.querySelector('#vi-bestaetigungen [data-bestaetigung="' + bestaetigung + '"]');
  return !!box && box.checked === true;
}

// «Importieren» frei genau dann, wenn alle von Python verlangten Bestätigungen gesetzt sind (nicht in Fall K).
function vorlageImportFreigabeAktualisieren() {
  const vi = zustand.vorlageImport;
  const knopfImport = el("btn-vi-importieren");
  if (!vi || !knopfImport) return;
  const alle = vi.vorschau.bestaetigungen.every(vorlageImportBestaetigt);
  const frei = alle && !vi.verbraucht;
  knopfImport.dataset.gesperrt = frei ? "nein" : "ja";
  el("vi-freigabe").textContent = vi.verbraucht
    ? "✗ Diese Vorschau ist nach dem Fehler nicht mehr verwendbar – bitte die Datei erneut wählen."
    : alle ? "✓ Alle nötigen Bestätigungen gesetzt." : "✗ Noch nicht alle nötigen Bestätigungen gesetzt.";
  el("vi-freigabe").dataset.frei = frei ? "ja" : "nein";
  sperreSetzen();
}

// 5d-3b: Übernahme nach der Abschlussrückfrage; nie im Fall K und nie mit einer verbrauchten Vorschau.
async function vorlageImportUebernehmenAktion() {
  const vi = zustand.vorlageImport;
  if (!vi || vi.verbraucht || vi.fall === "K") return;
  const vorschau = vi.vorschau;
  if (!vorschau.bestaetigungen.every(vorlageImportBestaetigt)) {        // zusätzlich zur Sperre der Schaltfläche
    meldung("Bitte zuerst alle nötigen Bestätigungen setzen.", "hinweis");
    return;
  }
  // Nur verlangte UND gesetzte Bestätigungen; Version ausschliesslich aus der Vorschau (neue Vorlage: 0)
  const gesetzt = (b) => vorschau.bestaetigungen.includes(b) && vorlageImportBestaetigt(b);
  const ersetzen = gesetzt("ersetzen");
  const bestehend = vi.fall === "E" ? vorschau.bestehend : null;
  const erwarteteVersion = bestehend ? bestehend.version : 0;
  const teams = bestehend ? bestehend.teams.map((nummer) => teamTitel(nummer, teamnameVon(nummer))) : [];
  const zusatz = !bestehend ? "Es wird eine neue Vorlage angelegt (Version 1, ohne Beschreibung)."
    : "Die Vorlage «" + vorschau.name + "» (Version " + bestehend.version + ") wird vollständig ersetzt; die " +
      "Beschreibung bleibt erhalten. " + (teams.length > 0
        ? "Betroffen: " + teams.join(", ") + " – deren Teamkopien bleiben unverändert und zeigen danach «neue " +
          "Vorlagenversion»."
        : "Die Vorlage wird von keinem Team verwendet.");
  if (!(await frage("Datei «" + vorschau.dateiname + "» als Vorlage «" + vorschau.name + "» importieren?", "Importieren",
                    zusatz))) {
    meldung("Import abgebrochen – es wurde nichts gespeichert; die Vorschau bleibt.", "hinweis");
    return;
  }
  const antwort = await aufrufen("import_uebernehmen", "vorlage", vorschau.daten, null, erwarteteVersion, ersetzen);
  if (!antwort.ok) {
    await vorlageImportFehlerAnzeigen(antwort);              // Belegt-Sperre bis zum Abschluss der Fehleranzeige
    return;
  }
  const d = antwort.daten;
  const name = d && typeof d.name === "string" ? d.name : vorschau.name;
  const version = d && Number.isInteger(d.version) ? d.version : "?";
  await ladeListen();
  if (!(await vorlageLaden(name))) return;                   // Vorlagen-Editor der importierten Vorlage
  let text;
  if (!bestehend) {
    text = "Datei «" + vorschau.dateiname + "» als neue Vorlage «" + name + "» importiert (Version " + version +
           ", ohne Beschreibung).";
  } else {
    text = "Vorlage «" + name + "» aus «" + vorschau.dateiname + "» ersetzt (Version " + version + "); die " +
           "Beschreibung bleibt erhalten.";
    const betroffen = zustand.editor ? zustand.editor.teams : [];      // frisch geladen, nicht aus der Vorschau
    if (betroffen.length > 0) {
      text += " Die Kopien von " + teamsText(betroffen) + " bleiben unverändert und zeigen nun «neue Vorlagenversion».";
    }
  }
  meldung(text, "ok");
}

// Fehler der Übernahme: Vorschau bleibt sichtbar, ist aber verbraucht; keine Wiederholung mit denselben Daten.
async function vorlageImportFehlerAnzeigen(antwort) {
  const vi = zustand.vorlageImport;
  if (vi) vi.verbraucht = true;
  const art = antwort.daten && antwort.daten.art;
  const hinweis = {
    versionskonflikt: "Die Vorlage wurde seit der Vorschau geändert. Es wurde nichts gespeichert. Bitte die Datei " +
                      "erneut wählen, um eine neue Vorschau zu erstellen.",
    bestaetigung: "Inzwischen gibt es eine Vorlage mit diesem Namen – Ersetzen muss ausdrücklich bestätigt werden. " +
                  "Es wurde nichts gespeichert. Bitte die Datei erneut wählen.",
    datenbank: "Die Vorlage konnte nicht gespeichert werden (z. B. inzwischen gelöscht oder Namenskonflikt). Es " +
               "wurde nichts gespeichert. Bitte die Datei erneut wählen.",
    validierung: "Der Inhalt ist ungültig. Es wurde nichts gespeichert; die bisherige Vorlage bleibt unverändert.",
  }[art] || "Es wurde nichts gespeichert; die bisherige Vorlage bleibt unverändert.";
  await ladeListen();                                        // Seitenleiste aktuell; Hauptbereich bleibt die Vorschau
  const box = el("vi-fehler");
  if (box) {
    box.replaceChildren(neu("p", "Import fehlgeschlagen: " + antwort.fehler, "import-fehler-text"), neu("p", hinweis));
    box.hidden = false;
  }
  const erneut = el("btn-vi-erneut");
  if (erneut) erneut.hidden = false;
  vorlageImportFreigabeAktualisieren();
  fehlerMelden(antwort);
}

// «Abbrechen»: zurück zur vorherigen Auswahl (O-5d3-5); nichts gespeichert.
async function vorlageImportAbbrechenAktion() {
  const vi = zustand.vorlageImport;
  if (!vi) return;
  const ziel = vi.zurueck;
  let ok = true;
  if (ziel && ziel.team !== undefined) ok = await teamLaden(ziel.team);
  else if (ziel && ziel.vorlage !== undefined) ok = await vorlageLaden(ziel.vorlage);
  else vorlageImportPlatzhalter();
  if (ok) meldung("Import abgebrochen – es wurde nichts geändert.", "hinweis");
}

// ------------------------------------------------------------------ Vorlage zuweisen (5c-3a: Auswahl und Vorschau)
// Schritt 1 und 2 lesen nur (zuweisen_vorschau); gesendet wird erst nach der Abschlussrückfrage (5c-3b).
// Eigene Ansicht im Hauptbereich (O-5c3-1); bis zum Senden wird nichts geschrieben, Verlassen ohne Rückfrage.
// Erwartete Team- und Vorlagenversionen stammen ausschliesslich aus der Vorschau.

const BESTAETIGUNG_TEXT = { ersetzen: "Ersetzen der Teamkopie bestätigen",
                            unterschiede_verwerfen: "Unterschiede verwerfen (eigene Änderungen gehen verloren)" };

function zuweisenKopf() {
  const kopf = neu("div", null, "editor-kopf");
  kopf.append(kennzeichen("vorlage"), neu("h2", "Vorlage an Teams zuweisen", "vorlage-titel"));
  return kopf;
}

function vorlagenEintrag(name) {
  return zustand.vorlagen.find((v) => v.name === name) || null;
}

function zuweisenGewaehlteTeams() {
  return [...document.querySelectorAll("#zw-teams input[data-team]")].filter((c) => c.checked)
    .map((c) => Number(c.dataset.team));
}

function zuweisenGewaehlteVorlage() {
  const zw = zustand.zuweisen;
  if (!zw) return "";
  return zw.quelle === "vorlage" ? zw.vorlage : el("zw-vorlage").value;
}

// Schritt 1: Vorlage und Teams wählen
function zuweisenAuswahlAnzeigen(start) {
  zustand.editor = null;
  document.body.dataset.geaendert = "nein";
  const inhalt = [zuweisenKopf()];

  if (start.quelle === "vorlage") {
    const eintrag = vorlagenEintrag(start.vorlage);
    inhalt.push(neu("p", "Vorlage «" + start.vorlage + "»" + (eintrag ? ", Version " + eintrag.version : "") +
                         " – zugewiesen wird der gespeicherte Stand.", "zw-vorlage-text"));
  } else {
    const auswahl = neu("select");
    auswahl.id = "zw-vorlage";
    const leer = neu("option", "– Vorlage wählen –");
    leer.value = "";
    auswahl.append(leer);
    for (const v of zustand.vorlagen) {
      const option = neu("option", v.name + " (v" + v.version + ")");
      option.value = v.name;
      auswahl.append(option);
    }
    auswahl.value = start.vorlage && vorlagenEintrag(start.vorlage) ? start.vorlage : "";
    const beschriftung = neu("label", "Vorlage");
    beschriftung.htmlFor = "zw-vorlage";
    const formular = neu("div", null, "formular");
    formular.append(beschriftung, auswahl);
    inhalt.push(formular);
  }

  const teams = neu("fieldset", null, "zw-teams");
  teams.id = "zw-teams";
  teams.append(neu("legend", "Teams"));
  for (const t of zustand.teams) {
    const zeile = neu("label", null, "zw-team-wahl");
    const box = neu("input");
    box.type = "checkbox";
    box.dataset.team = String(t.team);
    box.checked = start.vorauswahl.includes(t.team);
    const status = neu("span", null, "status status-" + t.status.status);
    status.append(neu("span", STATUS_SYMBOL[t.status.status] || "", "symbol"), neu("span", t.status.text, "text"));
    const kopie = t.mapping ? t.mapping.name + " v" + t.mapping.version : "–";
    zeile.append(box, neu("span", teamTitel(t.team, t.teamname), "zw-teamname"), neu("span", kopie, "zw-kopie"), status);
    teams.append(zeile);
  }
  inhalt.push(neu("p", "Teams auswählen; die Vorschau zeigt pro Team, was geschehen würde. Es wird noch nichts " +
                       "gespeichert.", "hinweis-text"), teams);

  const vorschau = knopf("Vorschau", "zw-vorschau", "haupt-knopf");
  vorschau.id = "btn-zw-vorschau";
  vorschau.addEventListener("click", () => mitSperre(zuweisenVorschauAktion));
  const abbrechen = knopf("Abbrechen", "zw-abbrechen", "neben-knopf");
  abbrechen.id = "btn-zw-abbrechen";
  abbrechen.addEventListener("click", () => mitSperre(zuweisenAbbrechenAktion));
  const aktionen = neu("div", null, "aktionen");
  aktionen.append(vorschau, abbrechen);
  inhalt.push(aktionen);

  hauptbereichSetzen("zuweisen", ...inhalt);
  zustand.zuweisen = { quelle: start.quelle, team: start.team === undefined ? null : start.team,
                       vorlage: start.vorlage, auswahl: [], vorschau: null };
  const bereich = el("hauptbereich");
  bereich.dataset.schritt = "auswahl";
  const pruefen = () => {
    vorschau.dataset.gesperrt = zuweisenGewaehlteVorlage() && zuweisenGewaehlteTeams().length > 0 ? "nein" : "ja";
    sperreSetzen();
  };
  bereich.querySelectorAll("#zw-teams, #zw-vorlage").forEach((e) => e.addEventListener("change", pruefen));
  pruefen();
}

// Schritt 2: Vorschau pro Team (nur lesen)
function zuweisenTeamBlock(t) {
  const eintrag = zustand.teams.find((e) => e.team === t.team);
  const block = neu("section", null, "zw-team");
  block.dataset.team = String(t.team);
  block.dataset.vorschauAktion = t.aktion;
  block.append(neu("h3", teamTitel(t.team, eintrag ? eintrag.teamname : null)));
  if (t.aktion === "neu") {
    block.append(neu("p", "Neue Teamkopie – Team " + t.team + " hat noch kein Mapping.", "zw-aktion"));
  } else {
    const b = t.bestehend;
    const herkunft = b.herkunft ? "Vorlage «" + b.herkunft.vorlage + "», Version " + b.herkunft.vorlage_version
                                : "ohne Vorlage";
    block.append(neu("p", "Ersetzt die bestehende Teamkopie (Version " + b.version + ", Herkunft: " + herkunft + ").",
                     "zw-aktion"));
    const status = neu("p", null, "status status-" + b.status.status);
    status.append(neu("span", STATUS_SYMBOL[b.status.status] || "", "symbol"), neu("span", b.status.text, "text"));
    block.append(status);
    const u = t.unterschiede;
    if (u.inhalt_gleich) {
      block.append(neu("p", "Inhalt gleich wie die Vorlage – beim Ersetzen gehen keine Zuordnungen verloren.",
                       "hinweis-text zw-inhalt-gleich"));
    } else {
      block.append(neu("p", "Die Teamkopie unterscheidet sich von der Vorlage. Diese Unterschiede können eigene " +
                            "Änderungen enthalten und gehen beim Ersetzen verloren.", "zw-warnung"),
                   neu("p", vergleichZusammenfassung(u), "vergleich-zusammenfassung"));
      const tabelle = vergleichTabelle(u);
      if (tabelle) block.append(tabelle);
    }
  }
  for (const bestaetigung of t.bestaetigungen) {             // genau die von Python verlangten Bestätigungen
    const zeile = neu("label", null, "zw-bestaetigung");
    const box = neu("input");
    box.type = "checkbox";
    box.dataset.bestaetigung = bestaetigung;
    zeile.append(box, neu("span", BESTAETIGUNG_TEXT[bestaetigung] || bestaetigung));
    block.append(zeile);
  }
  block.append(neu("p", "", "zw-senden"));
  return block;
}

// Ziele aus Vorschau und Häkchen: nur Teams mit allen verlangten Bestätigungen; Versionen nur aus der Vorschau.
function zuweisenZiele() {
  const vorschau = zustand.zuweisen.vorschau;
  const ziele = [];
  const nichtGesendet = [];
  for (const t of vorschau.teams) {
    const block = document.querySelector('.zw-team[data-team="' + t.team + '"]');
    const bestaetigt = (b) => {
      const box = block ? block.querySelector('[data-bestaetigung="' + b + '"]') : null;
      return !!box && box.checked === true;
    };
    if (!block || !t.bestaetigungen.every(bestaetigt)) {
      nichtGesendet.push(t.team);
      continue;
    }
    ziele.push({ team: t.team, erwartete_version: t.erwartete_version,
                 erwartete_vorlagenversion: vorschau.vorlagenversion,
                 ersetzen: bestaetigt("ersetzen"), unterschiede_verwerfen: bestaetigt("unterschiede_verwerfen") });
  }
  return { ziele, nichtGesendet };
}

function zuweisenSendenAktualisieren() {
  const { ziele, nichtGesendet } = zuweisenZiele();
  const gesendet = new Set(ziele.map((z) => z.team));
  for (const block of document.querySelectorAll(".zw-team")) {
    const ja = gesendet.has(Number(block.dataset.team));
    block.dataset.senden = ja ? "ja" : "nein";
    block.querySelector(".zw-senden").textContent = ja ? "✓ würde gesendet"
                                                       : "✗ würde nicht gesendet – Bestätigung fehlt";
  }
  const zuweisen = el("btn-zw-zuweisen");
  zuweisen.textContent = "Zuweisen (" + anzahlText(ziele.length, "Team", "Teams") + ")";
  zuweisen.dataset.gesperrt = ziele.length > 0 ? "nein" : "ja";   // 5c-3b: nur mit mindestens einem bestätigten Team
  sperreSetzen();
  el("zw-zusammenfassung").textContent =
    "Würde gesendet: " + (ziele.length ? teamsText([...gesendet]) : "kein Team") +
    (nichtGesendet.length ? " · nicht gesendet (Bestätigung fehlt): " + teamsText(nichtGesendet) : "");
}

function zuweisenVorschauAnzeigen(vorschau) {
  const zw = zustand.zuweisen;
  const liste = neu("div", null, "zw-vorschau");
  liste.id = "zw-vorschau";
  for (const t of vorschau.teams) liste.append(zuweisenTeamBlock(t));
  const zusammenfassung = neu("p", "", "zw-zusammenfassung");
  zusammenfassung.id = "zw-zusammenfassung";

  const zuweisen = knopf("Zuweisen", "zw-zuweisen", "haupt-knopf");
  zuweisen.id = "btn-zw-zuweisen";
  zuweisen.dataset.gesperrt = "ja";                          // frei erst mit bestätigten Teams (zuweisenSendenAktualisieren)
  zuweisen.addEventListener("click", () => mitSperre(zuweisenAusfuehrenAktion));
  const zurueck = knopf("Zurück zur Auswahl", "zw-zurueck", "neben-knopf");
  zurueck.id = "btn-zw-zurueck";
  zurueck.addEventListener("click", () => mitSperre(async () => zuweisenAuswahlAnzeigen(
    { quelle: zw.quelle, team: zw.team, vorlage: zw.vorlage, vorauswahl: zw.auswahl })));
  const abbrechen = knopf("Abbrechen", "zw-abbrechen", "neben-knopf");
  abbrechen.id = "btn-zw-abbrechen";
  abbrechen.addEventListener("click", () => mitSperre(zuweisenAbbrechenAktion));
  const aktionen = neu("div", null, "aktionen");
  aktionen.append(zuweisen, zurueck, abbrechen);

  hauptbereichSetzen("zuweisen", zuweisenKopf(),
                     neu("p", "Vorlage «" + vorschau.vorlage + "», Version " + vorschau.vorlagenversion +
                              " (Stand der Vorschau).", "zw-vorlage-text"),
                     neu("p", "Vorschau – es wurde noch nichts gespeichert. Gesendet werden nur Teams mit allen nötigen " +
                              "Bestätigungen; vor dem Senden folgt eine abschliessende Rückfrage.", "hinweis-text"),
                     liste, zusammenfassung, aktionen);
  zustand.zuweisen = Object.assign(zw, { vorschau: vorschau });
  const bereich = el("hauptbereich");
  bereich.dataset.schritt = "vorschau";
  bereich.dataset.zwVorlage = vorschau.vorlage;
  liste.addEventListener("change", zuweisenSendenAktualisieren);
  zuweisenSendenAktualisieren();
  sperreSetzen();
}

async function zuweisenVorschauAktion() {
  const zw = zustand.zuweisen;
  if (!zw) return;
  const name = zuweisenGewaehlteVorlage();
  const teams = zuweisenGewaehlteTeams();
  if (!name || teams.length === 0) return;
  zw.vorlage = name;
  zw.auswahl = teams;
  const antwort = await aufrufen("zuweisen_vorschau", name, teams);
  if (!antwort.ok) {                                         // Auswahl bleibt; nichts gespeichert
    fehlerMelden(antwort);
    const liste = await ladeListen();
    if (liste !== null && !liste.some((v) => v.name === name)) {   // F0: Vorlage fehlt – keine neue Vorschau
      if (zw.quelle === "vorlage") zustand.auswahl = null;
      auswahlMarkieren();
      hauptbereichHinweis("Die Vorlage «" + name + "» existiert nicht mehr – keine Vorschau möglich.", "fehler");
    }
    return;
  }
  zuweisenVorschauAnzeigen(antwort.daten);
  meldung("Vorschau für " + teamsText(teams) + " erstellt – es wurde nichts gespeichert.", "hinweis");
}

// ------------------------------------------------------------------ Vorlage zuweisen (5c-3b: Senden und Ergebnis)
// Gesendet werden nur die Ziele aus zuweisenZiele() (Vorschau + Häkchen). ok:true der API heisst NICHT, dass alle
// Teams erfolgreich waren: massgebend ist allein der Eintrag pro Team in daten.ergebnisse. Fehlertexte werden nur
// angezeigt, nie ausgewertet (O-5c3-2).

const ERGEBNIS_TEXT = { erfolgreich: "erfolgreich", fehlgeschlagen: "fehlgeschlagen", unerwartet: "unerwarteter Fehler",
                        keine_antwort: "keine verwertbare Antwort", nicht_gesendet: "nicht zugewiesen" };

// Ergebnis pro Team der Vorschau; jedes Team erhält genau eine Art.
function zuweisenErgebnisAuswerten(vorschau, ziele, ergebnisse) {
  const gesendet = new Set(ziele.map((z) => z.team));
  const liste = Array.isArray(ergebnisse) ? ergebnisse : [];
  return vorschau.teams.map((t) => {
    if (!gesendet.has(t.team)) {
      return { team: t.team, art: "nicht_gesendet", text: "Nicht zugewiesen – nicht alle nötigen Bestätigungen gesetzt." };
    }
    const treffer = liste.filter((e) => e !== null && typeof e === "object" && e.team === t.team);
    const e = treffer.length === 1 ? treffer[0] : null;
    if (e && e.ok === true && Number.isInteger(e.version)) {
      let text = "Zugewiesen: Teamkopie Version " + e.version;
      if (!Number.isInteger(e.vorlagenversion)) {
        text += "; die zugewiesene Vorlagenversion ist nicht bestimmbar.";
      } else {
        text += ", Vorlage Version " + e.vorlagenversion + ".";
        if (e.vorlagenversion !== vorschau.vorlagenversion) {
          text += " Achtung: abweichend von der Vorschau (Version " + vorschau.vorlagenversion + ").";
        }
      }
      return { team: t.team, art: "erfolgreich", text: text };
    }
    if (e && e.ok === false && typeof e.fehler === "string" && e.fehler.trim() !== "") {
      return { team: t.team, art: e.unerwartet === true ? "unerwartet" : "fehlgeschlagen", text: e.fehler };
    }
    return { team: t.team, art: "keine_antwort",
             text: "Keine verwertbare Antwort für dieses Team – Ergebnis unbekannt. Bitte «Aktualisieren» und den " +
                   "Status prüfen." };
  });
}

// Gesamtmeldung nur aus den Zeilen pro Team: positiv nur, wenn alle Teams der Vorschau erfolgreich waren.
function zuweisenGesamt(name, zeilen) {
  const zahl = (art) => zeilen.filter((z) => z.art === art).length;
  const teile = ["erfolgreich", "fehlgeschlagen", "unerwartet", "keine_antwort", "nicht_gesendet"]
    .filter((art) => zahl(art) > 0).map((art) => zahl(art) + " " + ERGEBNIS_TEXT[art]);
  const alleErfolgreich = zeilen.length > 0 && zahl("erfolgreich") === zeilen.length;
  const fehler = zahl("fehlgeschlagen") + zahl("unerwartet") + zahl("keine_antwort") > 0;
  return { art: alleErfolgreich ? "ok" : fehler ? "fehler" : "hinweis",
           text: (alleErfolgreich ? "Zuweisung abgeschlossen" : "Zuweisung nicht vollständig") + " – Vorlage «" + name +
                 "»: " + teile.join(" · ") + "." };
}

function zuweisenErgebnisAnzeigen(vorschau, zeilen) {
  const zw = zustand.zuweisen;
  const gesamt = zuweisenGesamt(vorschau.vorlage, zeilen);
  const liste = neu("div", null, "zw-ergebnisse");
  liste.id = "zw-ergebnisse";
  for (const z of zeilen) {
    const eintrag = zustand.teams.find((e) => e.team === z.team);
    const block = neu("section", null, "zw-ergebnis");
    block.dataset.team = String(z.team);
    block.dataset.art = z.art;
    const kopf = neu("div", null, "zw-ergebnis-kopf");
    kopf.append(neu("h3", teamTitel(z.team, eintrag ? eintrag.teamname : null)),
                neu("span", ERGEBNIS_TEXT[z.art], "zw-ergebnis-art"));
    block.append(kopf, neu("p", z.text, "zw-ergebnis-text"));
    liste.append(block);
  }
  const zusammenfassung = neu("p", gesamt.text, "zw-gesamt zw-gesamt-" + gesamt.art);
  zusammenfassung.id = "zw-gesamt";

  const aktionen = neu("div", null, "aktionen");
  const inhalt = [zuweisenKopf(), neu("p", "Vorlage «" + vorschau.vorlage + "», Version " + vorschau.vorlagenversion +
                                           " (Stand der Vorschau).", "zw-vorlage-text"), zusammenfassung, liste];
  // Erneuter Versuch nur für fehlgeschlagene, unerwartete und unbeantwortete Teams; erfolgreiche nie.
  const erneut = zeilen.filter((z) => ["fehlgeschlagen", "unerwartet", "keine_antwort"].includes(z.art))
    .map((z) => z.team);
  const vorlageVorhanden = !!vorlagenEintrag(vorschau.vorlage);
  if (!vorlageVorhanden) {                                   // F0: keine neue Vorschau für eine gelöschte Vorlage
    inhalt.push(neu("p", "Die Vorlage «" + vorschau.vorlage + "» existiert nicht mehr – keine neue Vorschau möglich.",
                    "zw-warnung"));
  } else if (erneut.length > 0) {
    const knopfErneut = knopf("Neue Vorschau für nicht erfolgreiche Teams (" + teamsText(erneut) + ")", "zw-erneut",
                              "haupt-knopf");
    knopfErneut.id = "btn-zw-erneut";
    knopfErneut.addEventListener("click", () => mitSperre(() => zuweisenErneutAktion(erneut)));
    aktionen.append(knopfErneut);
  }
  const fertig = knopf("Fertig", "zw-fertig", "neben-knopf");
  fertig.id = "btn-zw-fertig";
  fertig.addEventListener("click", () => mitSperre(zuweisenFertigAktion));
  aktionen.append(fertig);
  inhalt.push(aktionen);

  hauptbereichSetzen("zuweisen", ...inhalt);
  zustand.zuweisen = Object.assign(zw, { vorschau: null, ergebnis: zeilen });
  el("hauptbereich").dataset.schritt = "ergebnis";
  el("hauptbereich").dataset.zwVorlage = vorschau.vorlage;
  meldung(gesamt.text, gesamt.art);
  sperreSetzen();
}

async function zuweisenAusfuehrenAktion() {
  const zw = zustand.zuweisen;
  if (!zw || !zw.vorschau) return;
  const vorschau = zw.vorschau;
  const { ziele, nichtGesendet } = zuweisenZiele();
  if (ziele.length === 0) return;
  const teamsZiele = ziele.map((z) => z.team);
  const ersetzt = vorschau.teams.filter((t) => t.aktion === "ersetzen" && teamsZiele.includes(t.team))
    .map((t) => "Team " + t.team + " (Kopie v" + t.bestehend.version + ")");
  const neuAngelegt = vorschau.teams.filter((t) => t.aktion === "neu" && teamsZiele.includes(t.team)).map((t) => t.team);
  const zusatz = [neuAngelegt.length ? "Neue Teamkopie: " + teamsText(neuAngelegt) + "." : "",
                  ersetzt.length ? "Ersetzt: " + ersetzt.join(", ") + "." : "",
                  nichtGesendet.length ? "Nicht gesendet (Bestätigung fehlt): " + teamsText(nichtGesendet) + "." : "",
                  "Jedes Team wird einzeln gespeichert; ein Fehler bei einem Team hält die anderen nicht auf."]
    .filter((s) => s).join(" ");
  if (!(await frage("Vorlage «" + vorschau.vorlage + "» (Version " + vorschau.vorlagenversion + ") an " +
                    teamsText(teamsZiele) + " zuweisen?", "Zuweisen", zusatz))) {
    meldung("Zuweisen abgebrochen – es wurde nichts gespeichert.", "hinweis");
    return;
  }
  const antwort = await aufrufen("vorlage_zuweisen", vorschau.vorlage, ziele);
  if (!antwort.ok) {                     // ganzer Aufruf abgelehnt (z. B. Formfehler): nichts gespeichert, Vorschau bleibt
    fehlerMelden(antwort);
    return;
  }
  const ergebnisse = antwort.daten && typeof antwort.daten === "object" ? antwort.daten.ergebnisse : null;
  const zeilen = zuweisenErgebnisAuswerten(vorschau, ziele, ergebnisse);
  await ladeListen();                    // Teamtabelle, «n Teams» und Löschsperre aktualisieren (U11)
  zuweisenErgebnisAnzeigen(vorschau, zeilen);
}

// Neue Vorschau nur für nicht erfolgreiche Teams: liest den aktuellen Stand neu; alle Bestätigungen erneut nötig.
async function zuweisenErneutAktion(teams) {
  const zw = zustand.zuweisen;
  if (!zw) return;
  zuweisenAuswahlAnzeigen({ quelle: zw.quelle, team: zw.team, vorlage: zw.vorlage, vorauswahl: teams });
  await zuweisenVorschauAktion();
}

async function zuweisenFertigAktion() {
  const zw = zustand.zuweisen;
  if (!zw) return;
  if (zw.quelle === "team") {
    await teamLaden(zw.team);
  } else if (vorlagenEintrag(zw.vorlage)) {
    await vorlageLaden(zw.vorlage);
  } else {
    hauptbereichHinweis("Bitte links eine Vorlage oder ein Team auswählen.", "keine_auswahl");
  }
}

async function zuweisenAbbrechenAktion() {
  const zw = zustand.zuweisen;
  if (!zw) return;
  const ok = zw.quelle === "team" ? await teamLaden(zw.team) : await vorlageLaden(zw.vorlage);
  if (ok) meldung("Zuweisen abgebrochen – es wurde nichts gespeichert.", "hinweis");
}

// Einstieg aus dem Vorlagen-Editor: zugewiesen wird der gespeicherte Stand → Rückfrage bei Änderungen
async function zuweisenAusVorlageAktion() {
  const editor = zustand.editor;
  if (!editor || editor.art !== "vorlage" || editor.modus !== "bearbeiten") return;
  if (!(await verwerfenErlaubt())) return;
  const name = editor.name;
  if ((await ladeListen()) === null) return;                 // aktuelle Status der Teams
  if (!vorlagenEintrag(name)) {
    zustand.auswahl = null;
    auswahlMarkieren();
    hauptbereichHinweis("Die Vorlage «" + name + "» existiert nicht mehr.", "fehler");
    return;
  }
  zuweisenAuswahlAnzeigen({ quelle: "vorlage", vorlage: name, vorauswahl: [] });
  meldung("Teams auswählen und «Vorschau» wählen – es wird noch nichts gespeichert.", "hinweis");
}

// Einstieg aus «Team n hat noch keine Teamkopie»: dieses Team vorausgewählt, Vorlage wählen
async function zuweisenAusTeamAktion(nummer) {
  if ((await ladeListen()) === null) return;
  zuweisenAuswahlAnzeigen({ quelle: "team", team: nummer, vorlage: null, vorauswahl: [nummer] });
  meldung("Vorlage wählen und «Vorschau» wählen – es wird noch nichts gespeichert.", "hinweis");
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
  teamEditorAnzeigen(kopie.daten, vergleich.daten, teamname);
  return true;
}

// ------------------------------------------------------------------ Teamkopie: Aktionen (5c-2)

// Konflikt beim Speichern oder Löschen: Versionskonflikt; beim Löschen zusätzlich die erwartete Meldung
// «Team n hat kein Mapping.» (inzwischen gelöscht). Andere Datenbankfehler sind kein Konflikt.
function teamKonflikt(antwort, aktion, team) {
  const art = antwort.daten && antwort.daten.art;
  if (art === "versionskonflikt") return true;
  return aktion === "loeschen" && art === "datenbank" && antwort.fehler === "Team " + team + " hat kein Mapping.";
}

// Fehler beim Speichern/Löschen: Editorinhalt bleibt unverändert; nichts wird neu geladen.
function teamSchreibfehler(antwort, aktion, team) {
  const art = antwort.daten && antwort.daten.art;
  if (teamKonflikt(antwort, aktion, team)) konfliktAnzeigen(true);
  if (art === "validierung") {
    fehlerzeilenMarkieren(antwort.daten.fehlerliste);
    meldung(antwort.fehler, "fehler", antwort.daten.fehlerliste);
  } else {
    fehlerMelden(antwort);
  }
}

// Version 0 würde ein Team ohne Kopie neu anlegen (ohne Vorlage) – deshalb nur geladene Versionen ab 1.
function geladeneVersionGueltig(version) {
  if (Number.isInteger(version) && version >= 1) return true;
  meldung("Keine gültige geladene Version der Teamkopie – bitte neu laden. Es wurde nichts gesendet.", "fehler");
  return false;
}

async function teamSpeichernAktion() {
  if (!zustand.editor || zustand.editor.art !== "team") return;
  const team = zustand.editor.team;
  markierungenEntfernen();
  const { daten, strukturfehler } = editorLesen();
  if (strukturfehler.length > 0) { strukturfehlerMelden(strukturfehler); return; }
  const version = zustand.editor.version;                     // geladene Version (R2)
  if (!geladeneVersionGueltig(version)) return;
  const antwort = await aufrufen("team_mapping_speichern", team, daten, version);
  if (!antwort.ok) { teamSchreibfehler(antwort, "speichern", team); return; }
  const ergebnis = antwort.daten;
  geaendertSetzen(false);
  const liste = await ladeListen();                           // Teamtabelle und Vorlagenliste (U11)
  if (liste === null) return;
  if (!(await teamLaden(team))) return;                       // Angaben und Vergleich neu (O-5c2-3)
  meldung("Teamkopie von Team " + team + " gespeichert (Version " + ergebnis.version + "). Status: " +
          ergebnis.status.text + ".", "ok");
}

// «Verwerfen» und «Neu laden»: Rückfrage bei ungespeicherten Änderungen, dann gespeicherten Stand laden.
async function teamNeuLadenAktion(anlass) {
  if (!zustand.editor || zustand.editor.art !== "team") return;
  if (!(await verwerfenErlaubt())) return;
  const team = zustand.editor.team;
  const liste = await ladeListen();
  if (liste === null) return;
  if (!(await teamLaden(team))) return;
  if (!zustand.editor) {
    meldung("Team " + team + " hat keine Teamkopie mehr.", "hinweis");
  } else {
    meldung(anlass === "verwerfen" ? "Änderungen verworfen." : "Teamkopie von Team " + team + " neu geladen.", "hinweis");
  }
}

async function teamLoeschenAktion() {
  const editor = zustand.editor;
  if (!editor || editor.art !== "team") return;
  const team = editor.team;
  const version = zustand.editor.version;
  const zusatz = "Version " + version + ". Team " + team + " hat danach kein Mapping; die Vorlage bleibt unverändert." +
                 (editor.geaendert ? " Ungespeicherte Änderungen gehen ebenfalls verloren." : "");
  if (!(await frage("Teamkopie von Team " + team + " wirklich löschen?", "Löschen", zusatz))) return;
  if (!geladeneVersionGueltig(version)) return;
  const antwort = await aufrufen("team_mapping_loeschen", team, version);
  if (!antwort.ok) { teamSchreibfehler(antwort, "loeschen", team); return; }
  geaendertSetzen(false);
  const liste = await ladeListen();
  if (liste === null) return;
  await teamLaden(team);                                      // O-5c2-4: Ansicht ohne Teamkopie
  meldung("Teamkopie von Team " + team + " gelöscht. Die Vorlage bleibt unverändert.", "ok");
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
    zustand.vorlagen = vorlagen.daten;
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
  const antwort = zustand.editor && zustand.editor.art === "team"
    ? await aufrufen("pruefen", daten, zustand.editor.team)                  // Teamkopie: mit Teamnummer
    : await aufrufen("pruefen", daten);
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

// ------------------------------------------------------------------ AP14: Statusanzeige (eigenes Fenster, nur Anzeige)

async function statusanzeigeOeffnenAktion() {
  const antwort = await aufrufen("statusfenster_oeffnen");
  if (!antwort.ok) {
    fehlerMelden(antwort);
  } else if (antwort.daten && antwort.daten.zustand === "vorhanden") {
    meldung("Die Statusanzeige ist bereits geöffnet und wurde hervorgeholt.", "hinweis");
  }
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
  vorlageImportKnopfEinfuegen();                      // 5d-3a: «Importieren …» einmalig neben «Neu»
  sperreSetzen();
  el("btn-aktualisieren").addEventListener("click", () => mitSperre(aktualisierenAktion));
  el("btn-neu").addEventListener("click", () => mitSperre(neuAktion));
  el("btn-statusanzeige").addEventListener("click", () => mitSperre(statusanzeigeOeffnenAktion));     // AP14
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
