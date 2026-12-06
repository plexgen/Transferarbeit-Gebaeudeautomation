"""
Einzelinstanz-Sperre über eine Betriebssystem-Sperre auf einer Sperrdatei (AP5.2).

- Windows: msvcrt.locking (LK_NBLCK) auf dem ersten Byte; sonst fcntl.flock (nur für Vollständigkeit).
- Die Sperre gilt, solange die Datei im Prozess geöffnet ist. Endet der Prozess – regulär oder hart
  (Absturz, Task-Manager) –, gibt das Betriebssystem die Sperre automatisch frei; eine liegen
  gebliebene Sperrdatei blockiert deshalb nie einen Neustart.
- Der Schlüssel ist allein der Dateipfad: Verschiedene Anwendungen (z. B. Dozenten-Anwendung und
  Team-Bridge) verwenden verschiedene Dateien und blockieren sich nicht gegenseitig.
- Die Sperrdatei bleibt nach dem Ende liegen (leer); sie wird nie gelöscht, damit zwischen Löschen und
  erneutem Anlegen keine zweite Instanz durchschlüpfen kann.

Wiederverwendbar für die Bridge (S2, AP7.7); dort noch nicht eingebunden.
"""

import os
from pathlib import Path

from . import konfiguration as konf


class InstanzBereitsAktiv(RuntimeError):
    """Eine andere Instanz hält die Sperre."""


class Einzelinstanz:
    def __init__(self, pfad):
        self.pfad = Path(pfad)
        self._datei = None

    @property
    def gehalten(self):
        return self._datei is not None

    def erwerben(self):
        """Erwirbt die Sperre oder löst InstanzBereitsAktiv aus. Pfad wird auf OneDrive/Netzwerk geprüft."""
        if self._datei is not None:
            return self
        konf.pruefe_lokaler_pfad(self.pfad)
        self.pfad.parent.mkdir(parents=True, exist_ok=True)
        datei = open(self.pfad, "a+b")          # nie kürzen: eine fremde Sperre bleibt unangetastet
        try:
            _sperren(datei)
        except OSError:
            datei.close()
            raise InstanzBereitsAktiv(f"Die Sperre «{self.pfad.name}» wird von einem anderen Prozess gehalten.") from None
        self._datei = datei
        return self

    def freigeben(self):
        datei, self._datei = self._datei, None
        if datei is None:
            return
        try:
            _entsperren(datei)
        except OSError:
            pass
        finally:
            datei.close()

    def __enter__(self):
        return self.erwerben()

    def __exit__(self, *_):
        self.freigeben()


if os.name == "nt":
    import msvcrt

    def _sperren(datei):
        datei.seek(0)
        msvcrt.locking(datei.fileno(), msvcrt.LK_NBLCK, 1)

    def _entsperren(datei):
        datei.seek(0)
        msvcrt.locking(datei.fileno(), msvcrt.LK_UNLCK, 1)
else:                                            # pragma: no cover – Projekt läuft unter Windows
    import fcntl

    def _sperren(datei):
        fcntl.flock(datei.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)

    def _entsperren(datei):
        fcntl.flock(datei.fileno(), fcntl.LOCK_UN)
