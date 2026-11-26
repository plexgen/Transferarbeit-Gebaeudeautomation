"""
Sendewerk der Bridge (AP7.4b; Detailkonzept AP7.0c, Kapitel 7.3–7.5.3, P2, F8, F-G, O-2–O-4, V-1).

Alle KNX-Schreibbefehle (KnxBefehl aus der Engine) laufen über das Sendewerk:

    annehmen(befehl, angenommen, tabelle)  Bereinigung → Beenden? → Tabelle aktuell? → KNX verbunden? → Platz?
    entnehmen()                            Bereinigung am Kopf → Abhängigkeitsregel → nächster zu sendender Befehl
    gesendet(befehl, fehler=None)          Ergebnis des Sendeversuchs (keine Wiederholung)
    verbindung(verbunden)                  KNX-Unterbruch: alle ausstehenden verwerfen, nichts nachsenden
    konfigwechsel(tabelle)                 alle ausstehenden verwerfen; Befehle älterer Tabellen künftig verwerfen
    beenden()                              keine neuen Befehle; alle ausstehenden verwerfen

Regeln (Konzept 7.3, 7.5): eine FIFO-Warteschlange mit höchstens `warteschlange_max` Einträgen; jeder Eintrag
trägt den Zeitstempel «angenommen» (Empfang); gültig ist ein Befehl bei Alter ≤ `gueltigkeit_s` (Annahme a);
abgelaufene Befehle stehen immer am Kopf und werden vor jeder Annahme und vor jedem Senden entfernt; bei voller
Warteschlange wird der **neue** Befehl abgelehnt; nach jedem Sendeversuch gilt ein Mindestabstand von
1/`telegrammrate`; ein Ablauf oder eine abhängige Verwerfung verbraucht keinen Abstand; keine Wiederholungen;
keine STOP-Priorisierung (O-4).

Abhängigkeitsregel «offene Verwerfung» (7.4.3, V-1): Befehle mit DPT 1.008 sind Fahrbefehle, Befehle mit DPT
1.007 abhängig (Schritt/Stopp). Wird ein Fahrbefehl auf der Fahr-GA X verworfen oder abgelehnt, entsteht eine
offene Verwerfung mit dem Fenster [Annahme des Fahrbefehls, Verwerfen + g]; sie endet, sobald auf X ein später
angenommener Fahrbefehl gesendet wurde. Ein abhängiger Befehl, dessen Annahmezeit im Fenster einer offenen
Verwerfung auf irgendeiner Fahr-GA liegt, wird nicht gesendet (`verworfen_abhaengig`). Die Historie bleibt über
einen Konfigurationswechsel erhalten.

Zähler und Bilanz (7.5.3): zwölf Zähler, jeder eingegangene Befehl endet in genau einem Endzustand:
    eingegangen = angenommen + abgelehnt_ueberlast + abgelehnt_getrennt + abgelehnt_beenden
    angenommen  = ausgefuehrt + sendefehler + abgelaufen + verworfen_abhaengig + verworfen_unterbruch
                  + verworfen_konfigwechsel + verworfen_beenden + wartend (+ ein Befehl im Versand)
Ein Befehl einer älteren Tabelle (E-7.4-7), der erst nach dem Konfigurationswechsel eintrifft, wird nicht
eingereiht und als `angenommen` und zugleich `verworfen_konfigwechsel` gezählt (zwölf Zähler bleiben, Bilanz gilt).

Meldungen (7.5.3): Einzelereignisse (abgelaufen, abgelehnt, Sendefehler) erscheinen zuerst einzeln, danach
höchstens als eine Zusammenfassung pro Sekunde; Massenereignisse (Unterbruch, Wechsel, Beenden) als eine Meldung.
STOP-Meldungen (DPT 1.007: «nicht ausgeführt» nach G-2, «nicht gesendet» nach 7.4.3) erscheinen auf allen
Verwerfungswegen (Ablehnung, Ablauf, Abhängigkeitsregel, Unterbruch, Konfigurationswechsel, Beenden) genau einmal
und immer einzeln, damit sie in einer Flut nicht in der Zusammenfassung untergehen (T-AB-3); sie zählen nicht zu
den zusammengefassten Ereignissen. Ausgabe über den Rückruf `melden(Meldung)`.

Zeit: Die Uhr wird eingespeist (`uhr()` liefert monotone Sekunden); Mindestabstand exakt als Bruch 1/r.
Thread-Modell: Alle Aufrufe erfolgen in **einem** Thread (die KNX-Schleife, AP7.4c; Übergabe dorthin per
call_soon_threadsafe). Das Sendewerk selbst hat keine Sperren, Threads, Timer oder Netzzugriffe.
"""

from collections import Counter, deque
from dataclasses import dataclass
from fractions import Fraction

from .engine import FEHLER, HINWEIS, KnxBefehl, Meldung

DPT_FAHRBEFEHL = "1.008"           # Auf/Ab (7.4)
DPT_ABHAENGIG = "1.007"            # Schritt/Stopp (7.4)
QUELLE = "Sendewerk"

ZAEHLER = ("eingegangen", "angenommen", "abgelehnt_ueberlast", "abgelehnt_getrennt", "abgelehnt_beenden",
           "ausgefuehrt", "sendefehler", "abgelaufen", "verworfen_abhaengig", "verworfen_unterbruch",
           "verworfen_konfigwechsel", "verworfen_beenden")
ABLEHNUNGEN = ("abgelehnt_ueberlast", "abgelehnt_getrennt", "abgelehnt_beenden")
ENDZUSTAENDE = ("ausgefuehrt", "sendefehler", "abgelaufen", "verworfen_abhaengig", "verworfen_unterbruch",
                "verworfen_konfigwechsel", "verworfen_beenden")

_ZUSAMMENFASSUNG_TEXT = {
    "abgelaufen": "abgelaufen",
    "abgelehnt_ueberlast": "abgelehnt (Überlast)",
    "abgelehnt_getrennt": "abgelehnt (KNX getrennt)",
    "abgelehnt_beenden": "abgelehnt (Beenden)",
    "verworfen_abhaengig": "abhängig verworfen",
    "verworfen_konfigwechsel": "verworfen (ältere Konfiguration)",
    "sendefehler": "mit Sendefehler",
}


@dataclass
class _Eintrag:
    befehl: KnxBefehl
    angenommen: object
    tabelle: object


@dataclass
class _Verwerfung:
    ga: str
    angenommen: object       # Annahme (bzw. Ablehnung) des Fahrbefehls = Fensterbeginn
    ende: object             # Verwerfen + g = Fensterende


def _zahl(x):
    """Schweizer Schreibweise: ganze Zahl ohne, sonst eine Dezimalstelle mit Komma."""
    x = float(x)
    return str(int(round(x))) if abs(x - round(x)) < 1e-9 else f"{x:.1f}".replace(".", ",")


class Sendewerk:
    """Warteschlange mit Ratenbegrenzung, Gültigkeitsdauer und Abhängigkeitsregel (siehe Modulbeschreibung)."""

    def __init__(self, telegrammrate, warteschlange_max, gueltigkeit_s, uhr, *, verbunden=False, tabelle=None,
                 melden=None):
        for name, wert in (("telegrammrate", telegrammrate), ("warteschlange_max", warteschlange_max)):
            if isinstance(wert, bool) or not isinstance(wert, int) or wert < 1:
                raise ValueError(f"«{name}» muss eine ganze Zahl ≥ 1 sein (erhalten: {wert!r}).")
        if isinstance(gueltigkeit_s, bool) or not isinstance(gueltigkeit_s, (int, float, Fraction)) or not gueltigkeit_s > 0:
            raise ValueError(f"«gueltigkeit_s» muss eine positive Zahl sein (erhalten: {gueltigkeit_s!r}).")
        if not callable(uhr):
            raise TypeError("«uhr» muss aufrufbar sein.")
        self._r = telegrammrate
        self._q = warteschlange_max
        self._g = gueltigkeit_s
        self._abstand = Fraction(1, telegrammrate)
        self._uhr = uhr
        self._melden = melden if melden is not None else (lambda meldung: None)
        self._wartend = deque()
        self._zaehler = dict.fromkeys(ZAEHLER, 0)
        self._verbunden = bool(verbunden)
        self._beendet = False
        self._tabelle = tabelle
        self._naechster_versand = None
        self._im_versand = None
        self._offen = []                 # offene Verwerfungen von Fahrbefehlen
        self._fenster_start = None       # Meldungszusammenfassung
        self._gesammelt = Counter()

    # ------------------------------------------------------------------
    # Zustand
    # ------------------------------------------------------------------

    @property
    def zaehler(self):
        """Kopie der zwölf Zähler und der aktuellen Länge `wartend`."""
        return dict(self._zaehler, wartend=len(self._wartend))

    @property
    def wartend(self):
        return len(self._wartend)

    @property
    def im_versand(self):
        """Befehl, der mit entnehmen() übergeben, aber noch nicht mit gesendet() bestätigt wurde, sonst None."""
        return None if self._im_versand is None else self._im_versand.befehl

    @property
    def verbunden(self):
        return self._verbunden

    @property
    def beendet(self):
        return self._beendet

    @property
    def tabelle(self):
        return self._tabelle

    def bilanz_ok(self):
        z = self._zaehler
        eingang = z["eingegangen"] == z["angenommen"] + sum(z[a] for a in ABLEHNUNGEN)
        ausgang = z["angenommen"] == (sum(z[e] for e in ENDZUSTAENDE) + len(self._wartend)
                                      + (1 if self._im_versand is not None else 0))
        return eingang and ausgang

    def faellig_ab(self):
        """Frühester Zeitpunkt, zu dem entnehmen() einen Befehl liefern kann; None, wenn nichts zu senden ist."""
        if self._beendet or not self._verbunden or self._im_versand is not None or not self._wartend:
            return None
        return self._naechster_versand if self._naechster_versand is not None else self._wartend[0].angenommen

    def startmeldungen(self):
        """Hinweis bei q > r·g (einmalig beim Start) und die Protokollzeile mit den Schwellen (7.5.2, T-LAST-6)."""
        r, q, g = self._r, self._q, self._g
        meldungen = []
        if q > r * g:
            meldungen.append(Meldung(HINWEIS, f"Hinweis: Die Warteschlange ({q}) ist grösser als die Zahl der Befehle, "
                                              f"die innerhalb der Gültigkeitsdauer gesendet werden können (etwa "
                                              f"{_zahl(r * g)}). Bei Stau verfallen Befehle.", QUELLE))
        dauerschwelle = max(Fraction(q) / Fraction(g), Fraction(r))
        meldungen.append(Meldung(HINWEIS, f"Sendewerk: {r} Telegramme/s, Warteschlange {q}, Gültigkeit {_zahl(g)} s; "
                                          f"Überlast-Ablehnungen bei Stössen über {q} Befehle oder dauerhaft ab etwa "
                                          f"{_zahl(dauerschwelle)} Befehlen/s.", QUELLE))
        return meldungen

    # ------------------------------------------------------------------
    # Annahme
    # ------------------------------------------------------------------

    def annehmen(self, befehl, angenommen=None, tabelle=None):
        """
        Nimmt einen KnxBefehl an (True) oder lehnt ihn ab (False). angenommen: Zeitstempel des Empfangs (monotonic;
        Standard: jetzt). tabelle: Engine-Tabelle, aus der der Befehl entstand (E-7.4-7); weicht sie von der
        aktuellen ab, wird der Befehl verworfen.
        """
        if not isinstance(befehl, KnxBefehl):
            raise TypeError("Erwartet wird ein KnxBefehl.")
        jetzt = self._jetzt()
        if angenommen is None:
            angenommen = jetzt
        self._zaehler["eingegangen"] += 1
        self._bereinigen(jetzt)                                       # 1. Kopf bereinigen (immer zuerst)
        if self._beendet:                                             # 2. beendet?
            return self._ablehnen("abgelehnt_beenden", befehl, angenommen, jetzt, "das Sendewerk wird beendet")
        if tabelle is not self._tabelle:                              # 3. Tabellenverweis (E-7.4-7)
            self._zaehler["angenommen"] += 1
            self._zaehler["verworfen_konfigwechsel"] += 1
            self._fahrbefehl_verworfen(befehl, angenommen, jetzt)
            if befehl.dpt == DPT_ABHAENGIG:
                self._stop_verworfen(befehl, jetzt, "er stammt aus einer früheren Konfiguration")
            else:
                self._ereignis("verworfen_konfigwechsel", jetzt, HINWEIS,
                               f"Befehl «{befehl.quelle}» verworfen: er stammt aus einer früheren Konfiguration.")
            return False
        if not self._verbunden:                                       # 4. KNX verbunden? 5. Limit, 6. annehmen
            return self._ablehnen("abgelehnt_getrennt", befehl, angenommen, jetzt, "KNX getrennt")
        if len(self._wartend) >= self._q:
            return self._ablehnen("abgelehnt_ueberlast", befehl, angenommen, jetzt,
                                  f"Warteschlange voll ({self._q} Befehle) – Überlast")
        self._wartend.append(_Eintrag(befehl, angenommen, tabelle))
        self._zaehler["angenommen"] += 1
        return True

    def _ablehnen(self, zaehler, befehl, angenommen, jetzt, grund):
        self._zaehler[zaehler] += 1
        self._fahrbefehl_verworfen(befehl, angenommen, jetzt)
        if befehl.dpt == DPT_ABHAENGIG:
            self._ereignis(zaehler, jetzt, FEHLER, f"STOP «{befehl.quelle}» nicht ausgeführt (abgelehnt: {grund}); ein "
                                                   f"fahrender Behang fährt bis zur Endlage (G-2).", einzeln=True)
        else:
            self._ereignis(zaehler, jetzt, HINWEIS, f"Befehl «{befehl.quelle}» abgelehnt: {grund}.")
        return False

    # ------------------------------------------------------------------
    # Senden
    # ------------------------------------------------------------------

    def entnehmen(self):
        """
        Liefert den nächsten jetzt zu sendenden KnxBefehl (oder None). Vorher: Bereinigung am Kopf und
        Abhängigkeitsregel. Der gelieferte Befehl muss mit gesendet() bestätigt werden; bis dahin liefert
        entnehmen() nichts. Der Mindestabstand 1/r beginnt mit der Entnahme (Sendeversuch).
        """
        jetzt = self._jetzt()
        if self._beendet or not self._verbunden or self._im_versand is not None:
            return None
        if self._naechster_versand is not None and jetzt < self._naechster_versand:
            return None
        while True:
            self._bereinigen(jetzt)
            if not self._wartend:
                return None
            eintrag = self._wartend.popleft()
            if eintrag.befehl.dpt == DPT_ABHAENGIG:
                verwerfung = self._offene_verwerfung(eintrag.angenommen, jetzt)
                if verwerfung is not None:
                    self._zaehler["verworfen_abhaengig"] += 1
                    self._ereignis("verworfen_abhaengig", jetzt, HINWEIS,
                                   f"STOP «{eintrag.befehl.quelle}» nicht gesendet: ein Fahrbefehl wurde kurz zuvor "
                                   f"verworfen (Fahr-GA {verwerfung.ga}).", einzeln=True)
                    continue
            self._im_versand = eintrag
            self._naechster_versand = jetzt + self._abstand
            return eintrag.befehl

    def gesendet(self, befehl, fehler=None):
        """Ergebnis des Sendeversuchs für den zuletzt entnommenen Befehl; fehler ≠ None = Sendefehler (keine Wiederholung)."""
        eintrag = self._im_versand
        if eintrag is None or eintrag.befehl is not befehl:
            raise RuntimeError("gesendet() ohne passenden entnommenen Befehl.")
        self._im_versand = None
        jetzt = self._jetzt()
        if fehler is None:
            self._zaehler["ausgefuehrt"] += 1
            if befehl.dpt == DPT_FAHRBEFEHL:
                self._offen = [v for v in self._offen if not (v.ga == befehl.ga and v.angenommen < eintrag.angenommen)]
        else:
            self._zaehler["sendefehler"] += 1
            self._fahrbefehl_verworfen(befehl, eintrag.angenommen, jetzt)
            self._ereignis("sendefehler", jetzt, FEHLER,
                           f"Befehl «{befehl.quelle}»: Sendefehler ({fehler}) – keine Wiederholung.")

    # ------------------------------------------------------------------
    # Unterbruch, Konfigurationswechsel, Beenden
    # ------------------------------------------------------------------

    def verbindung(self, verbunden):
        """Meldet den KNX-Zustand. Beim Übergang zu «getrennt» werden alle ausstehenden Befehle verworfen."""
        verbunden = bool(verbunden)
        jetzt = self._jetzt()
        if verbunden == self._verbunden:
            return
        self._verbunden = verbunden
        if not verbunden:
            n = self._alle_verwerfen("verworfen_unterbruch", jetzt, "KNX getrennt")
            self._melden(Meldung(FEHLER, f"KNX getrennt: {n} ausstehende Befehle verworfen.", QUELLE))

    def konfigwechsel(self, tabelle):
        """Neue Engine-Tabelle: alle ausstehenden Befehle verwerfen; Befehle anderer Tabellen künftig verwerfen."""
        jetzt = self._jetzt()
        n = self._alle_verwerfen("verworfen_konfigwechsel", jetzt, "Konfigurationswechsel")
        self._tabelle = tabelle
        self._melden(Meldung(HINWEIS, f"Konfigurationswechsel: {n} ausstehende Befehle verworfen.", QUELLE))

    def beenden(self):
        """Keine neuen Befehle mehr annehmen, alle ausstehenden verwerfen; gibt den Zählerstand zurück (wiederholbar)."""
        if self._beendet:
            return self.zaehler
        jetzt = self._jetzt()
        self._beendet = True
        n = self._alle_verwerfen("verworfen_beenden", jetzt, "Beenden")
        self._melden(Meldung(HINWEIS, f"Beenden: {n} ausstehende Befehle verworfen.", QUELLE))
        self.meldungen_abschliessen()
        z = self.zaehler
        self._melden(Meldung(HINWEIS, "Sendewerk beendet, Zählerstand: " + ", ".join(f"{k} {v}" for k, v in z.items())
                             + ".", QUELLE))
        return z

    def _alle_verwerfen(self, zaehler, jetzt, grund):
        n = len(self._wartend)
        while self._wartend:
            eintrag = self._wartend.popleft()
            self._zaehler[zaehler] += 1
            self._fahrbefehl_verworfen(eintrag.befehl, eintrag.angenommen, jetzt)
            if eintrag.befehl.dpt == DPT_ABHAENGIG:
                self._stop_verworfen(eintrag.befehl, jetzt, grund)
        return n

    def _stop_verworfen(self, befehl, jetzt, grund):
        """Einzelmeldung für einen verworfenen STOP (DPT 1.007); genau eine pro Verwerfung, nie zusammengefasst."""
        self._ereignis(None, jetzt, FEHLER, f"STOP «{befehl.quelle}» nicht ausgeführt (verworfen: {grund}); ein "
                                            f"fahrender Behang fährt bis zur Endlage (G-2).", einzeln=True)

    # ------------------------------------------------------------------
    # Bereinigung und Abhängigkeitsregel
    # ------------------------------------------------------------------

    def _gueltig(self, eintrag, jetzt):
        return jetzt - eintrag.angenommen <= self._g                  # Annahme a: Alter ≤ g

    def _bereinigen(self, jetzt):
        while self._wartend and not self._gueltig(self._wartend[0], jetzt):
            eintrag = self._wartend.popleft()
            self._zaehler["abgelaufen"] += 1
            self._fahrbefehl_verworfen(eintrag.befehl, eintrag.angenommen, jetzt)
            alter = _zahl(jetzt - eintrag.angenommen)
            if eintrag.befehl.dpt == DPT_ABHAENGIG:
                self._ereignis("abgelaufen", jetzt, FEHLER,
                               f"STOP «{eintrag.befehl.quelle}» nicht ausgeführt (abgelaufen nach {alter} s); ein "
                               f"fahrender Behang fährt bis zur Endlage (G-2).", einzeln=True)
            else:
                self._ereignis("abgelaufen", jetzt, HINWEIS,
                               f"Befehl «{eintrag.befehl.quelle}» abgelaufen (wartete {alter} s, Gültigkeit "
                               f"{_zahl(self._g)} s) – nicht gesendet.")

    def _fahrbefehl_verworfen(self, befehl, angenommen, jetzt):
        if befehl.dpt == DPT_FAHRBEFEHL:
            self._offen.append(_Verwerfung(ga=befehl.ga, angenommen=angenommen, ende=jetzt + self._g))

    def _offene_verwerfung(self, annahme, jetzt):
        self._offen = [v for v in self._offen if v.ende >= jetzt - self._g]       # ältere Fenster sind bedeutungslos
        return next((v for v in self._offen if v.angenommen <= annahme <= v.ende), None)

    # ------------------------------------------------------------------
    # Meldungen
    # ------------------------------------------------------------------

    def _jetzt(self):
        jetzt = self._uhr()
        self._fortschreiben(jetzt)
        return jetzt

    def _ereignis(self, art, jetzt, stufe, text, einzeln=False):
        # STOP-Meldungen (DPT 1.007, G-2 bzw. Abhängigkeitsregel) betreffen je einen Behang und werden nie
        # zusammengefasst; sie zählen auch nicht für das Zusammenfassungsfenster der Massenereignisse.
        if einzeln:
            self._melden(Meldung(stufe, text, QUELLE))
        elif self._fenster_start is None:
            self._melden(Meldung(stufe, text, QUELLE))
            self._fenster_start = jetzt
        else:
            self._gesammelt[art] += 1

    def _fortschreiben(self, jetzt):
        if self._fenster_start is not None and jetzt - self._fenster_start >= 1:
            if self._gesammelt:
                self._zusammenfassen()
                self._fenster_start = jetzt
            else:
                self._fenster_start = None

    def _zusammenfassen(self):
        teile = [f"{n} Befehle {_ZUSAMMENFASSUNG_TEXT[art]}" for art, n in self._gesammelt.items()]
        self._melden(Meldung(HINWEIS, "Zusammenfassung der letzten Sekunde: " + ", ".join(teile) + ".", QUELLE))
        self._gesammelt.clear()

    def meldungen_abschliessen(self):
        """Gibt eine noch offene Zusammenfassung sofort aus (z. B. beim Beenden)."""
        if self._gesammelt:
            self._zusammenfassen()
        self._fenster_start = None
