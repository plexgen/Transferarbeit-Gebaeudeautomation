"""Gemeinsame Testdaten der Editor-Tests (AP13)."""

import hashlib
import json
import tempfile
import unittest
from pathlib import Path

import _pfad  # noqa: F401

from common import import_export as ie
from common import mapping


def z(bezeichnung, topic, ga, dpt_nr="1.001", richtung="mqtt_zu_knx", uebersetzung=None, aktiv=True):
    return mapping.Zuordnung(bezeichnung=bezeichnung, topic=topic, gruppenadresse=ga, dpt=dpt_nr,
                             richtung=richtung, uebersetzung=uebersetzung, aktiv=aktiv)


def team_konfig(team=1, name="Mapping A"):
    return mapping.MappingKonfiguration(name=name, team=team, zuordnungen=[
        z("Licht schalten", "Licht/A", "1/0/1"), z("Licht Status", "Licht/A", "1/1/1", richtung="knx_zu_mqtt")])


def vorlage_konfig(name="Vorlage Licht"):
    return mapping.MappingKonfiguration(name=name, team=None, zuordnungen=[
        z("Licht schalten", "Licht/A", "1/0/1"), z("Licht Status", "Licht/A", "1/1/1", richtung="knx_zu_mqtt"),
        z("Storen", "Storen/A", "2/0/1", "1.008", uebersetzung={"auf": "UP", "ab": "DOWN"})])


def sha(pfad):
    pfad = Path(pfad)
    return hashlib.sha256(pfad.read_bytes()).hexdigest() if pfad.exists() else None


class TempBasis(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory(prefix="ap13_")
        self.addCleanup(self._tmp.cleanup)
        self.basis = Path(self._tmp.name)
        self.ordner = self.basis / "team1"
        self.ordner.mkdir()
        self.extern = self.basis / "extern"
        self.extern.mkdir()

    def datei(self, inhalt, name="datei.json", ordner=None):
        pfad = (ordner or self.extern) / name
        if isinstance(inhalt, bytes):
            pfad.write_bytes(inhalt)
        elif isinstance(inhalt, str):
            pfad.write_text(inhalt, encoding="utf-8")
        else:
            pfad.write_text(json.dumps(inhalt, ensure_ascii=False, indent=2), encoding="utf-8")
        return pfad

    def export(self, konfig, name="datei.json", herkunft=None, ordner=None):
        return self.datei(ie.exportiere(konfig, herkunft), name, ordner)
