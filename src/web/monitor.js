// Dozenten-Anwendung – Bereich «MQTT-Monitor» (AP5.3): rein beobachtende Anzeige aller Teams
//
// Regeln (wie app.js und simulatoren.js):
// - API-Aufrufe erst nach «pywebviewready»; jede Antwort wird auf das vollständige E11-Format geprüft.
// - Dynamische Inhalte nur über createElement, textContent und replaceChildren (Topics und Payloads sind
//   fremde Daten und werden nie als HTML eingesetzt).
// - Abfrage im Sekundentakt (E6) nur, solange der Bereich sichtbar ist; setTimeout-Kette, nie zwei Abfragen
//   gleichzeitig. Python liefert höchstens 500 Nachrichten pro Aufruf mit fortlaufender id; «seit» verhindert,
//   dass Nachrichten doppelt erscheinen.
// - «Pause» wirkt nur auf die Anzeige: Python empfängt weiter in den Ringpuffer (höchstens 2000 Nachrichten).
//   Während der Pause wird nur der Zustand abgefragt (max_anzahl 0).
// - Es gibt keinen Aufruf, der etwas sendet.

"use strict";

(() => {
  const mon = { bereit: false, abfrageLaeuft: false, timer: null, kette: 0, seit: 0, sitzung: null, pause: false,
                uebersprungen: 0, zeilen: 0 };
  const ABFRAGE_MS = 1000;
  const ANZEIGE_MAX = 2000;
  const ZUSTAND_TEXT = { aus: "aus – kein gültiger Broker gespeichert", verbindet: "verbindet …",
                         verbunden: "verbunden", unterbrochen: "unterbrochen – Wiederverbindung läuft",
                         gestoppt: "beendet" };
  const ART_TEXT = { simulator: "Simulator", online: "Online-Status", bridge_set: "Bridge set",
                     bridge_status: "Bridge status", sonstiges: "sonstiges", fremd: "ohne Team" };

  const $ = (id) => document.getElementById(id);

  function neu(tag, text, klasse) {
    const element = document.createElement(tag);
    if (text !== undefined && text !== null) element.textContent = String(text);
    if (klasse) element.className = klasse;
    return element;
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
    if (!mon.bereit || !window.pywebview || !window.pywebview.api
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

  function sichtbar() {
    return document.body.dataset.bereich === "monitor";
  }

  // ------------------------------------------------------------------ Anzeige

  function zeitText(ms) {
    const d = new Date(ms);
    const zwei = (n) => String(n).padStart(2, "0");
    return `${zwei(d.getHours())}:${zwei(d.getMinutes())}:${zwei(d.getSeconds())}.${String(d.getMilliseconds()).padStart(3, "0")}`;
  }

  function payloadZelle(n) {
    const td = neu("td");
    if (n.payload_art === "leer") {
      td.textContent = "(leer)";
      td.className = "payload-leer";
    } else if (n.payload_art === "binaer") {
      td.textContent = `[binär, ${n.bytes} Bytes] ${n.payload}${n.gekuerzt ? " …" : ""}`;
      td.className = "payload-binaer";
    } else {
      td.textContent = n.gekuerzt ? `${n.payload} … (gekürzt, ${n.bytes} Bytes)` : n.payload;
    }
    return td;
  }

  function zeile(n) {
    const tr = neu("tr");
    tr.dataset.id = String(n.id);
    const zeit = neu("td", zeitText(n.zeit_ms));
    zeit.title = n.zeit;
    tr.append(zeit, neu("td", n.team === null ? "–" : `Team ${n.team}`), neu("td", ART_TEXT[n.art] || n.art),
              neu("td", n.topic), payloadZelle(n), neu("td", String(n.qos)), neu("td", n.retained ? "ja" : "nein"));
    return tr;
  }

  function tabelleLeeren() {
    const tbody = $("mon-tabelle").tBodies[0];
    const tr = neu("tr", null, "leer-zeile");
    const td = neu("td", "Noch keine Nachrichten.", "leer");
    td.colSpan = 7;
    tr.append(td);
    tbody.replaceChildren(tr);
    mon.zeilen = 0;
  }

  function nachrichtenAnzeigen(liste) {
    if (liste.length === 0) return;
    const tbody = $("mon-tabelle").tBodies[0];
    if (mon.zeilen === 0) tbody.replaceChildren();
    const fragment = document.createDocumentFragment();
    for (let i = liste.length - 1; i >= 0; i -= 1) fragment.append(zeile(liste[i]));     // neueste oben
    tbody.prepend(fragment);
    mon.zeilen += liste.length;
    while (mon.zeilen > ANZEIGE_MAX) {
      tbody.lastElementChild.remove();
      mon.zeilen -= 1;
    }
  }

  function zustandAnzeigen(z, ausstehend) {
    const zustand = $("mon-zustand");
    let text = ZUSTAND_TEXT[z.zustand] || z.zustand;
    if (z.zustand === "verbunden" && !z.abonniert) text += " (Abonnement wird eingerichtet …)";
    if (z.zustand === "verbunden" && z.verbunden_seit) text += ` seit ${zeitText(Date.parse(z.verbunden_seit))}`;
    zustand.textContent = text;
    zustand.className = "zustand-" + z.zustand;
    $("mon-broker").textContent = z.broker ? `${z.broker}:${z.port} · Topic-Basis «${z.basis}»` : "–";
    $("mon-abo").textContent = z.abo || "–";
    $("mon-client").textContent = z.client_id || "–";
    $("mon-verbindungen").textContent = z.broker
      ? `${z.verbindungen} Verbindung(en), ${Math.max(0, z.verbindungen - 1)} Wiederverbindung(en), `
        + `${z.unterbrechungen} Unterbrechung(en)` : "–";
    $("mon-puffer").textContent = `${z.puffer} / ${z.puffer_max} Nachrichten im Puffer · ${z.empfangen} empfangen`
      + (z.verworfen ? ` · ${z.verworfen} älteste verworfen` : "");
    const fehler = $("mon-fehler");
    fehler.textContent = z.letzter_fehler || "";
    fehler.hidden = !z.letzter_fehler;
    const hinweise = [];
    if (mon.pause) hinweise.push(`Anzeige angehalten – ${ausstehend} neue Nachricht(en) warten.`);
    if (mon.uebersprungen) {
      hinweise.push(`${mon.uebersprungen} Nachricht(en) wurden nicht angezeigt, weil der Puffer (höchstens `
                    + `${z.puffer_max}) inzwischen überschrieben wurde.`);
    }
    $("mon-hinweis").textContent = hinweise.join(" ");
  }

  // ------------------------------------------------------------------ Abfrage

  async function abfrage() {
    if (mon.abfrageLaeuft || !mon.bereit) return;
    mon.abfrageLaeuft = true;
    try {
      const a = await rufe("monitor_abrufen", mon.seit, mon.pause ? 0 : 500);
      if (!a.ok) {
        const fehler = $("mon-fehler");
        fehler.textContent = a.fehler;
        fehler.hidden = false;
        return;
      }
      const d = a.daten;
      if (mon.sitzung !== d.monitor.sitzung) {         // neuer Broker oder neue Topic-Basis: Anzeige neu
        if (mon.sitzung !== null) tabelleLeeren();
        mon.sitzung = d.monitor.sitzung;
        mon.uebersprungen = 0;
      }
      if (!mon.pause) {
        mon.uebersprungen += d.uebersprungen;
        nachrichtenAnzeigen(d.nachrichten);
        if (d.nachrichten.length > 0) mon.seit = d.nachrichten[d.nachrichten.length - 1].id;
        else if (d.ausstehend === 0) mon.seit = Math.max(mon.seit, d.letzte_id);
      }
      zustandAnzeigen(d.monitor, d.ausstehend);
    } finally {
      mon.abfrageLaeuft = false;
    }
  }

  // Jeder Aufruf beginnt eine neue Kette; eine ältere Kette plant nach ihrer Abfrage nicht weiter.
  // So bleibt es auch bei Bereichswechsel oder «Pause» während einer laufenden Abfrage bei einem Timer.
  async function abfrageUndPlanen() {
    clearTimeout(mon.timer);
    const kette = ++mon.kette;
    if (!sichtbar()) return;
    await abfrage();
    if (sichtbar() && kette === mon.kette) mon.timer = setTimeout(abfrageUndPlanen, ABFRAGE_MS);
  }

  function pauseUmschalten() {
    mon.pause = !mon.pause;
    const knopf = $("mon-pause");
    knopf.textContent = mon.pause ? "Fortsetzen" : "Pause";
    knopf.setAttribute("aria-pressed", String(mon.pause));
    abfrageUndPlanen();
  }

  // ------------------------------------------------------------------ Start

  function start() {
    if (mon.bereit) return;
    if (!window.pywebview || !window.pywebview.api || typeof window.pywebview.api.monitor_abrufen !== "function") return;
    mon.bereit = true;
    $("mon-pause").addEventListener("click", pauseUmschalten);
    // Bereichswechsel (simulatoren.js setzt body[data-bereich]): Abfrage starten bzw. auslaufen lassen
    new MutationObserver(() => {
      if (sichtbar()) abfrageUndPlanen();
      else clearTimeout(mon.timer);
    }).observe(document.body, { attributes: true, attributeFilter: ["data-bereich"] });
    $("reiter-monitor").disabled = false;
    $("mon-pause").disabled = false;
    if (sichtbar()) abfrageUndPlanen();
  }

  window.addEventListener("pywebviewready", start);
  if (window.pywebview && window.pywebview.api && typeof window.pywebview.api.monitor_abrufen === "function") {
    start();
  }
})();
