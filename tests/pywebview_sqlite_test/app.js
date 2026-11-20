// AP1.3 – JavaScript → Python → SQLite über pywebview
//
// Alle Aufrufe gehen über aufrufen(). Diese Funktion liefert immer ein
// Objekt {ok, daten | fehler} zurück – auch dann, wenn Python einen nicht
// abgefangenen Fehler auslöst (dann ok: false, unerwartet: true).
// Werte werden ausschliesslich mit textContent angezeigt (kein innerHTML).

"use strict";

const el = (id) => document.getElementById(id);
const knoepfe = () => [...document.querySelectorAll("button")];

// Zustand vor pywebviewready festhalten (für den Selbsttest T2)
document.body.dataset.vorReady = knoepfe().every((b) => b.disabled) ? "gesperrt" : "offen";
document.body.dataset.bereit = "nein";
document.body.dataset.antworten = "0";

let antworten = 0;
function antwortFertig() {
  antworten += 1;
  document.body.dataset.antworten = String(antworten);
}

async function aufrufen(name, ...args) {
  try {
    return await window.pywebview.api[name](...args);
  } catch (fehler) {
    const text = fehler && fehler.message ? fehler.message : String(fehler);
    return { ok: false, unerwartet: true, fehler: "Unerwarteter Python-Fehler: " + text };
  }
}

function meldung(text, ok) {
  const m = el("meldung");
  m.textContent = text;
  m.className = ok ? "ok" : "fehler";
}

function zeigeJson(obj) {
  el("antwort-json").textContent = JSON.stringify(obj, null, 2);
}

function zeileSetzen(d) {
  const tbody = el("tabelle").tBodies[0];
  let tr = [...tbody.rows].find((r) => r.dataset.id === String(d.id));
  if (!tr) {
    tr = document.createElement("tr");
    tr.dataset.id = String(d.id);
    tbody.appendChild(tr);
  }
  tr.replaceChildren(...[d.id, d.bezeichnung, d.wert, d.erstellt].map((w) => {
    const td = document.createElement("td");
    td.textContent = String(w);
    return td;
  }));
  [...tbody.rows]
    .sort((a, b) => Number(a.dataset.id) - Number(b.dataset.id))
    .forEach((r) => tbody.appendChild(r));
  el("anzahl").textContent = String(tbody.rows.length);
}

function listeAnzeigen(daten) {
  el("tabelle").tBodies[0].replaceChildren();
  daten.forEach(zeileSetzen);
  el("anzahl").textContent = String(daten.length);
}

async function ping() {
  const r = await aufrufen("ping");
  zeigeJson(r);
  if (r.ok) {
    meldung(`Ping ok – Python ${r.daten.python} | SQLite ${r.daten.sqlite} | Thread ${r.daten.thread}`, true);
  } else {
    meldung(r.fehler, false);
  }
  antwortFertig();
  return r;
}

async function speichernAufruf(bezeichnung, wert) {
  const r = await aufrufen("speichern", bezeichnung, wert);
  zeigeJson(r);
  if (r.ok) {
    zeileSetzen(r.daten);
    meldung(`Gespeichert: «${r.daten.bezeichnung}» → ${r.daten.wert} (ID ${r.daten.id})`, true);
  } else {
    meldung("Nicht gespeichert: " + r.fehler, false);
  }
  antwortFertig();
  return r;
}

async function listeLaden() {
  const r = await aufrufen("liste");
  zeigeJson(r);
  if (r.ok) {
    listeAnzeigen(r.daten);
    meldung(`Liste geladen: ${r.daten.length} Einträge aus SQLite.`, true);
  } else {
    meldung("Liste nicht geladen: " + r.fehler, false);
  }
  antwortFertig();
  return r;
}

async function parallelSpeichern(n = 5) {
  el("parallel").textContent = "";
  const zeit = new Date().toLocaleTimeString("de-CH");
  const ergebnisse = await Promise.all(
    Array.from({ length: n }, (_, i) =>
      aufrufen("speichern", `Parallel ${i + 1} (${zeit})`, `1/0/${i + 1}`))
  );
  ergebnisse.filter((r) => r.ok).forEach((r) => zeileSetzen(r.daten));
  const okAnzahl = ergebnisse.filter((r) => r.ok).length;
  zeigeJson(ergebnisse);
  el("parallel").textContent = `Parallel: ${okAnzahl}/${n} erfolgreich`;
  meldung(okAnzahl === n
    ? `${n} parallele Aufrufe erfolgreich gespeichert.`
    : `Parallel: nur ${okAnzahl}/${n} erfolgreich – Details in der JSON-Antwort.`, okAnzahl === n);
  antwortFertig();
  return ergebnisse;
}

async function fehlerAusloesen() {
  const r = await aufrufen("fehler_ausloesen");
  zeigeJson(r);
  meldung(r.ok ? "Unerwartet: kein Fehler" : r.fehler, false);
  antwortFertig();
  return r;
}

function apiBereit() {
  if (document.body.dataset.bereit === "ja") return;
  document.body.dataset.bereit = "ja";
  knoepfe().forEach((b) => (b.disabled = false));
  el("status").textContent = "pywebview bereit – Python-API verfügbar.";
  listeLaden();
}

el("btn-speichern").addEventListener("click", () => speichernAufruf(el("bezeichnung").value, el("wert").value));
el("btn-liste").addEventListener("click", () => listeLaden());
el("btn-ping").addEventListener("click", () => ping());
el("btn-parallel").addEventListener("click", () => parallelSpeichern(5));
el("btn-fehler").addEventListener("click", () => fehlerAusloesen());

window.addEventListener("pywebviewready", apiBereit);

// Falls das Ereignis bereits vor dem Laden dieses Skripts ausgelöst wurde
if (window.pywebview && window.pywebview.api && window.pywebview.api.ping) {
  apiBereit();
}
