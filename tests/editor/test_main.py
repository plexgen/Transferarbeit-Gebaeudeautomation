"""Tests für den Programmeinstieg des Mapping-Editors (python -m editor, AP13)."""

import contextlib
import io
import os
import subprocess
import sys
import tkinter as tk
import unittest
from unittest import mock

import _pfad  # noqa: F401
from _daten import TempBasis, team_konfig

from common.einzelinstanz import Einzelinstanz
from editor import __main__ as em_main
from editor import modell as em

try:
    _probe = tk.Tk()
    _probe.destroy()
    TK_GRUND = ""
except tk.TclError as e:
    TK_GRUND = f"keine Tk-Bildschirmsitzung: {e}"


def still(funktion, *args, **kwargs):
    with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()) as fehler:
        return funktion(*args, **kwargs), fehler.getvalue()


class TestArgumente(TempBasis):
    def test_hilfe(self):
        code, _ = still(em_main.main, ["--help"])
        self.assertEqual(code, 0)

    def test_ohne_team(self):
        self.assertEqual(still(em_main.main, [])[0], 2)

    def test_ungueltiges_team(self):
        for wert in ("0", "11", "x", "1.5"):
            with self.subTest(wert=wert):
                self.assertEqual(still(em_main.main, ["--team", wert])[0], 2)

    def test_teamordner_mit_konfig(self):
        ordner = em_main.teamordner(3, str(self.basis))
        self.assertEqual(ordner, self.basis / "team3")
        self.assertTrue(ordner.is_dir())

    def test_teamordner_standard(self):
        with mock.patch.dict(os.environ, {"LOCALAPPDATA": str(self.basis)}):
            ordner = em_main.teamordner(4)
        self.assertEqual(ordner, self.basis / "Transferarbeit-GA" / "bridge" / "team4")
        self.assertTrue(ordner.is_dir())

    def test_onedrive_abgelehnt(self):
        meldungen = []
        with mock.patch.dict(os.environ, {"OneDrive": str(self.basis)}):
            code, _ = still(em_main.main, ["--team", "1", "--konfig", str(self.basis)],
                            melden=lambda t, x: meldungen.append((t, x)))
        self.assertEqual(code, 2)
        self.assertIn("OneDrive", meldungen[0][1])
        self.assertNotIn(str(self.basis), meldungen[0][1])

    def test_zweite_instanz(self):
        sperre = Einzelinstanz(self.basis / "team1" / em.SPERRDATEI).erwerben()
        self.addCleanup(sperre.freigeben)
        meldungen = []
        code, _ = still(em_main.main, ["--team", "1", "--konfig", str(self.basis)],
                        melden=lambda t, x: meldungen.append((t, x)))
        self.assertEqual(code, 2)
        self.assertIn("bereits geöffnet", meldungen[0][1])

    def test_keine_bildschirmsitzung(self):
        def fabrik():
            raise tk.TclError("no display")
        code, fehler = still(em_main.main, ["--team", "1", "--konfig", str(self.basis)], tk_fabrik=fabrik)
        self.assertEqual(code, 2)
        self.assertIn("Keine Bildschirmsitzung", fehler)
        self.assertTrue(Einzelinstanz(self.basis / "team1" / em.SPERRDATEI).erwerben().freigeben() is None)

    def test_modulaufruf_hilfe(self):
        env = dict(os.environ, PYTHONPATH=str(_pfad.SRC))
        r = subprocess.run([sys.executable, "-B", "-m", "editor", "--help"], capture_output=True, env=env,
                           cwd=str(self.basis), timeout=60)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn(b"--team", r.stdout)


@unittest.skipIf(TK_GRUND, TK_GRUND)
class TestStart(TempBasis):
    def test_start_laedt_arbeitsdatei_und_schliesst(self):
        ordner = self.basis / "team1"
        self.export(team_konfig(name="Gespeichert"), em.ARBEITSDATEI, ordner=ordner)
        gesehen = {}

        def nach_aufbau(fenster):
            gesehen["name"] = fenster.modell.name
            gesehen["zeilen"] = len(fenster.zeilen())
            gesehen["sperre"] = (ordner / em.SPERRDATEI).exists()
            fenster.root.withdraw()
            fenster.schliessen_anfrage()

        code, _ = still(em_main.main, ["--team", "1", "--konfig", str(self.basis)], nach_aufbau=nach_aufbau)
        self.assertEqual(code, 0)
        self.assertEqual(gesehen, {"name": "Gespeichert", "zeilen": 2, "sperre": True})
        Einzelinstanz(ordner / em.SPERRDATEI).erwerben().freigeben()   # Sperre wieder frei

    def test_start_ohne_dateien(self):
        gesehen = {}

        def nach_aufbau(fenster):
            gesehen["art"] = fenster.modell.quelle_art
            fenster.root.withdraw()
            fenster.schliessen_anfrage()

        self.assertEqual(still(em_main.main, ["--team", "2", "--konfig", str(self.basis)],
                               nach_aufbau=nach_aufbau)[0], 0)
        self.assertEqual(gesehen, {"art": "neu"})
        self.assertFalse((self.basis / "team2" / em.ARBEITSDATEI).exists())


if __name__ == "__main__":
    unittest.main()
