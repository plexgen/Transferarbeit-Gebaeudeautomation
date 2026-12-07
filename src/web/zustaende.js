// Dozenten-Anwendung – Bereich «Zustände» (AP8): KNX-Aktorzustände je Team, nur Anzeige
//
// Regeln (wie monitor.js):
// - API-Aufrufe erst nach «pywebviewready»; jede Antwort wird auf das vollständige E11-Format geprüft.
// - Dynamische Inhalte nur über createElement, textContent und replaceChildren (Topics, Werte und Teamnamen
//   sind fremde Daten und werden nie als HTML eingesetzt).
// - Abfrage im Sekundentakt (E6) nur, solange der Bereich sichtbar ist; setTimeout-Kette, nie zwei Abfragen
//   gleichzeitig.
// - Einziger API-Aufruf: zustaende_abrufen (nur lesend). Keine Schaltflächen ausser der Teamauswahl; es gibt
//   keinen Aufruf, der etwas schaltet oder sendet (D-5).
// - Veraltete und unbestätigte Werte werden immer mit Text gekennzeichnet, nie nur über die Farbe.

"use strict";

(() => {
  const zst = { bereit: false, abfrageLaeuft: false, timer: null, kette: 0, team: 1 };
  const ABFRAGE_MS = 1000;
  const MONITOR_TEXT = { aus: "aus – kein gültiger Broker gespeichert", verbindet: "verbindet …",
                         verbunden: "verbunden", unterbrochen: "unterbrochen – Wiederverbindung läuft",
                         gestoppt: "beendet" };
  const QUELLE_TEXT = { live: "live", gespeichert: "gespeicherte Meldung" };
  const VERALTET_TEXT = { keine_verbindung: "keine Verbindung zum Broker – letzter bekannter Wert",
                          bridge_offline: "veraltet – Bridge nicht online",
                          nicht_bestaetigt: "seit Bridge-Start nicht bestätigt" };
  const GRUND_TEXT = { kein_mapping: "kein Team-Mapping", nicht_im_mapping: "nicht im Team-Mapping",
                       nur_sendend: "nur sendende Zuordnung (MQTT → KNX)",
                       mapping_fehler: "Team-Mapping nicht lesbar" };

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
    if (!zst.bereit || !window.pywebview || !window.pywebview.api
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
    return document.body.dataset.bereich === "zustaende";
  }

  // ------------------------------------------------------------------ Anzeige

  function zeitText(ms) {
    const d = new Date(ms);
    const zwei = (n) => String(n).padStart(2, "0");
    return `${zwei(d.getHours())}:${zwei(d.getMinutes())}:${zwei(d.getSeconds())}`;
  }

  function bridgeText(status) {
    if (status === "online") return "online";
    if (status === "offline") return "offline";
    if (status === "unbekannt") return "unbekannt";
    return `«${status}»`;
  }

  function wertText(z) {
    if (z.payload_art === "binaer") return `[binär] ${z.wert}${z.gekuerzt ? " …" : ""}`;
    return z.gekuerzt ? `${z.wert} … (gekürzt)` : z.wert;
  }

  // Zellen «Wert», «Empfangen», «Quelle»; ohne Zustand: «–»
  function zustandZellen(z) {
    if (!z) return [neu("td", "–", "wert"), neu("td", "–"), neu("td", "–")];
    const empfangen = neu("td", zeitText(z.zeit_ms));
    empfangen.title = z.zeit;
    return [neu("td", wertText(z), "wert"), empfangen, neu("td", QUELLE_TEXT[z.quelle] || z.quelle)];
  }

  function hinweisZelle(teile) {
    return neu("td", teile.filter(Boolean).join(" · "), "hinweis-zelle");
  }

  function zuordnungZeile(z) {
    const tr = neu("tr");
    tr.dataset.topic = z.topic;
    if (z.veraltet) tr.classList.add("veraltet");
    if (!z.zustand) tr.classList.add("kein-wert");
    const bezeichnung = neu("td", z.bezeichnung);
    bezeichnung.title = z.topic;
    tr.append(bezeichnung, neu("td", z.gruppenadresse), neu("td", z.dpt), ...zustandZellen(z.zustand),
              hinweisZelle([z.zustand ? null : "kein Wert", VERALTET_TEXT[z.veraltet] || z.veraltet,
                            z.aktiv ? null : "inaktiv"]));
    return tr;
  }

  function unbekanntZeile(u) {
    const tr = neu("tr");
    tr.dataset.topic = u.topic;
    if (u.veraltet) tr.classList.add("veraltet");
    const [wert, empfangen, quelle] = zustandZellen(u);
    tr.append(neu("td", u.topic), wert, empfangen, quelle, neu("td", GRUND_TEXT[u.grund] || u.grund),
              hinweisZelle([VERALTET_TEXT[u.veraltet] || u.veraltet]));
    return tr;
  }

  function leerZeile(text, spalten) {
    const tr = neu("tr", null, "leer-zeile");
    const td = neu("td", text, "leer");
    td.colSpan = spalten;
    tr.append(td);
    return tr;
  }

  function teamauswahlAnzeigen(teams) {
    const auswahl = $("zst-team");
    if (auswahl.options.length !== teams.length) {
      auswahl.replaceChildren(...teams.map((t) => neu("option", null)));
    }
    teams.forEach((t, i) => {
      const option = auswahl.options[i];
      const text = `Team ${t.nummer}${t.name !== `Team ${t.nummer}` ? ` – ${t.name}` : ""} · Bridge `
        + bridgeText(t.bridge) + (t.hinweis ? " · Hinweise" : "");
      if (option.value !== String(t.nummer)) option.value = String(t.nummer);
      if (option.textContent !== text) option.textContent = text;          // nur bei Änderung (offene Liste)
    });
    if (auswahl.value !== String(zst.team)) auswahl.value = String(zst.team);
  }

  function kopfAnzeigen(d) {
    const bridge = $("zst-bridge");
    const b = d.bridge;
    if (!b) {
      bridge.textContent = "○ unbekannt – noch keine Meldung der Bridge";
      bridge.className = "bridge-unbekannt";
    } else {
      const online = b.status === "online";
      bridge.textContent = `${online ? "●" : "○"} ${bridgeText(b.status)} (${QUELLE_TEXT[b.quelle] || b.quelle}, `
        + `empfangen ${zeitText(b.zeit_ms)})`;
      bridge.className = online ? "bridge-online" : (b.status === "offline" ? "bridge-offline" : "bridge-anders");
    }
    const mapping = $("zst-mapping");
    if (d.mapping_fehler) mapping.textContent = d.mapping_fehler;
    else if (d.mapping) mapping.textContent = `«${d.mapping.name}», Version ${d.mapping.version}`;
    else mapping.textContent = "kein Team-Mapping";
    const m = d.monitor;
    $("zst-monitor").textContent = (MONITOR_TEXT[m.zustand] || m.zustand)
      + (m.basis ? ` · Topic-Basis «${m.basis}»` : "")
      + (m.verbunden && !m.abonniert ? " (Abonnement wird eingerichtet …)" : "");
    const hinweise = [];
    if (!m.verbunden) hinweise.push("Keine Verbindung zum Broker – die Anzeige ist nicht aktuell.");
    const z = d.zaehler;
    if (z.verworfen) {
      hinweise.push(`${z.verworfen} Meldung(en) unbekannter Topics verworfen (Platz für unbekannte Topics: `
                    + `${z.plaetze_unbekannt}).`);
    }
    if (z.verdraengt) hinweise.push(`${z.verdraengt} unbekannte(s) Topic(s) nach einer Mapping-Änderung entfernt.`);
    if (z.leer) hinweise.push(`${z.leer} leere Meldung(en) empfangen – betroffene Werte entfernt («kein Wert»).`);
    $("zst-hinweis").textContent = hinweise.join(" ");
  }

  function tabellenAnzeigen(d) {
    const tbody = $("zst-tabelle").tBodies[0];
    if (d.zuordnungen.length === 0) {
      tbody.replaceChildren(leerZeile(d.mapping ? "Das Team-Mapping enthält keine meldenden Zuordnungen."
                                                : "Keine meldenden Zuordnungen (kein Team-Mapping).", 7));
    } else {
      tbody.replaceChildren(...d.zuordnungen.map(zuordnungZeile));
    }
    $("zst-unbekannt").tBodies[0].replaceChildren(...d.unbekannt.map(unbekanntZeile));
    $("zst-unbekannt-anzahl").textContent = String(d.unbekannt.length);
    $("zst-unbekannt-bereich").hidden = d.unbekannt.length === 0;
  }

  // ------------------------------------------------------------------ Abfrage

  async function abfrage() {
    if (zst.abfrageLaeuft || !zst.bereit) return;
    zst.abfrageLaeuft = true;
    try {
      const team = zst.team;
      const a = await rufe("zustaende_abrufen", team);
      const fehler = $("zst-fehler");
      if (!a.ok) {
        fehler.textContent = a.fehler;
        fehler.hidden = false;
        return;
      }
      fehler.textContent = "";
      fehler.hidden = true;
      if (team !== zst.team) return;                    // Team inzwischen gewechselt: Antwort verwerfen
      teamauswahlAnzeigen(a.daten.teams);
      kopfAnzeigen(a.daten);
      tabellenAnzeigen(a.daten);
      document.body.dataset.zustaendeTeam = String(team);
    } finally {
      zst.abfrageLaeuft = false;
    }
  }

  // Jeder Aufruf beginnt eine neue Kette; eine ältere Kette plant nach ihrer Abfrage nicht weiter.
  async function abfrageUndPlanen() {
    clearTimeout(zst.timer);
    const kette = ++zst.kette;
    if (!sichtbar()) return;
    await abfrage();
    if (sichtbar() && kette === zst.kette) zst.timer = setTimeout(abfrageUndPlanen, ABFRAGE_MS);
  }

  function teamWechseln() {
    const nummer = Number($("zst-team").value);
    if (!Number.isInteger(nummer) || nummer === zst.team) return;
    zst.team = nummer;
    $("zst-tabelle").tBodies[0].replaceChildren(leerZeile("Wird geladen …", 7));
    $("zst-unbekannt").tBodies[0].replaceChildren();
    $("zst-unbekannt-bereich").hidden = true;
    abfrageUndPlanen();
  }

  // ------------------------------------------------------------------ Start

  function start() {
    if (zst.bereit) return;
    if (!window.pywebview || !window.pywebview.api
        || typeof window.pywebview.api.zustaende_abrufen !== "function") return;
    zst.bereit = true;
    $("zst-team").addEventListener("change", teamWechseln);
    // Bereichswechsel (simulatoren.js setzt body[data-bereich]): Abfrage starten bzw. auslaufen lassen
    new MutationObserver(() => {
      if (sichtbar()) abfrageUndPlanen();
      else clearTimeout(zst.timer);
    }).observe(document.body, { attributes: true, attributeFilter: ["data-bereich"] });
    $("reiter-zustaende").disabled = false;
    $("zst-team").disabled = false;
    if (sichtbar()) abfrageUndPlanen();
  }

  window.addEventListener("pywebviewready", start);
  if (window.pywebview && window.pywebview.api && typeof window.pywebview.api.zustaende_abrufen === "function") {
    start();
  }
})();
