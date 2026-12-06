"""
Windows Job Object für die Simulatorprozesse der Dozenten-Anwendung (AP5.2, S3; revidiert AP5-Entscheid D1).

- Ein Job pro SimulatorVerwaltung mit JOB_OBJECT_LIMIT_KILL_ON_JOB_CLOSE, nur über ctypes (kein Paket).
- Jeder Simulator wird unmittelbar nach Popen zugeordnet (OpenProcess über Popen.pid; die PID kann nicht
  neu vergeben werden, solange das Popen-Objekt den Prozess-Handle hält).
- Das Job-Handle ist nicht vererbbar (CreateJobObjectW ohne Sicherheitsattribute; zusätzlich ausdrücklich
  per SetHandleInformation). Sonst hielten die Simulatoren es offen und Kill-on-Close griffe nie.
- Endet die Dozenten-Anwendung – auch hart –, schliesst Windows das letzte Handle und beendet alle Prozesse
  im Job. Das geordnete Herunterfahren (stdin «stop») bleibt unverändert; der Job ist nur die Absicherung.
- venv-Startprogramm (AP4 Befund 1): Der Interpreter erbt den Job, wenn er nach der Zuordnung entsteht;
  entsteht er vorher, wird er mit dem Startprogramm beendet. Beides ist durch die Härtetests K-S3 belegt.
- Das Handle wird nur ausdrücklich (schliessen) oder beim Prozessende geschlossen, nie durch die
  Speicherbereinigung – sonst würden laufende Simulatoren unbeabsichtigt beendet.
- Ausserhalb von Windows: nicht verfügbar; Zuordnungen melden «ohne Absicherung».
"""

import ctypes
import logging
import os
import threading

log = logging.getLogger(__name__)

JOB_OBJECT_LIMIT_KILL_ON_JOB_CLOSE = 0x00002000
JOB_OBJECT_BASIC_ACCOUNTING_INFORMATION = 1
JOB_OBJECT_BASIC_PROCESS_ID_LIST = 3
JOB_OBJECT_EXTENDED_LIMIT_INFORMATION = 9
PROCESS_TERMINATE = 0x0001
PROCESS_SET_QUOTA = 0x0100
PROCESS_QUERY_LIMITED_INFORMATION = 0x1000
HANDLE_FLAG_INHERIT = 0x00000001

VERFUEGBAR = os.name == "nt"

if VERFUEGBAR:
    from ctypes import wintypes

    class _IO_COUNTERS(ctypes.Structure):
        _fields_ = [(n, ctypes.c_ulonglong) for n in ("ReadOperationCount", "WriteOperationCount",
                                                       "OtherOperationCount", "ReadTransferCount",
                                                       "WriteTransferCount", "OtherTransferCount")]

    class _BASIC_LIMIT(ctypes.Structure):
        _fields_ = [("PerProcessUserTimeLimit", ctypes.c_longlong), ("PerJobUserTimeLimit", ctypes.c_longlong),
                    ("LimitFlags", wintypes.DWORD), ("MinimumWorkingSetSize", ctypes.c_size_t),
                    ("MaximumWorkingSetSize", ctypes.c_size_t), ("ActiveProcessLimit", wintypes.DWORD),
                    ("Affinity", ctypes.c_size_t), ("PriorityClass", wintypes.DWORD),
                    ("SchedulingClass", wintypes.DWORD)]

    class _EXTENDED_LIMIT(ctypes.Structure):
        _fields_ = [("BasicLimitInformation", _BASIC_LIMIT), ("IoInfo", _IO_COUNTERS),
                    ("ProcessMemoryLimit", ctypes.c_size_t), ("JobMemoryLimit", ctypes.c_size_t),
                    ("PeakProcessMemoryUsed", ctypes.c_size_t), ("PeakJobMemoryUsed", ctypes.c_size_t)]

    class _BASIC_ACCOUNTING(ctypes.Structure):
        _fields_ = [("TotalUserTime", ctypes.c_longlong), ("TotalKernelTime", ctypes.c_longlong),
                    ("ThisPeriodTotalUserTime", ctypes.c_longlong), ("ThisPeriodTotalKernelTime", ctypes.c_longlong),
                    ("TotalPageFaultCount", wintypes.DWORD), ("TotalProcesses", wintypes.DWORD),
                    ("ActiveProcesses", wintypes.DWORD), ("TotalTerminatedProcesses", wintypes.DWORD)]

    _k32 = ctypes.WinDLL("kernel32", use_last_error=True)
    _k32.CreateJobObjectW.argtypes = (wintypes.LPVOID, wintypes.LPCWSTR)
    _k32.CreateJobObjectW.restype = wintypes.HANDLE
    _k32.SetInformationJobObject.argtypes = (wintypes.HANDLE, ctypes.c_int, wintypes.LPVOID, wintypes.DWORD)
    _k32.SetInformationJobObject.restype = wintypes.BOOL
    _k32.QueryInformationJobObject.argtypes = (wintypes.HANDLE, ctypes.c_int, wintypes.LPVOID, wintypes.DWORD,
                                               ctypes.POINTER(wintypes.DWORD))
    _k32.QueryInformationJobObject.restype = wintypes.BOOL
    _k32.AssignProcessToJobObject.argtypes = (wintypes.HANDLE, wintypes.HANDLE)
    _k32.AssignProcessToJobObject.restype = wintypes.BOOL
    _k32.IsProcessInJob.argtypes = (wintypes.HANDLE, wintypes.HANDLE, ctypes.POINTER(wintypes.BOOL))
    _k32.IsProcessInJob.restype = wintypes.BOOL
    _k32.OpenProcess.argtypes = (wintypes.DWORD, wintypes.BOOL, wintypes.DWORD)
    _k32.OpenProcess.restype = wintypes.HANDLE
    _k32.CloseHandle.argtypes = (wintypes.HANDLE,)
    _k32.CloseHandle.restype = wintypes.BOOL
    _k32.SetHandleInformation.argtypes = (wintypes.HANDLE, wintypes.DWORD, wintypes.DWORD)
    _k32.SetHandleInformation.restype = wintypes.BOOL
    _k32.GetHandleInformation.argtypes = (wintypes.HANDLE, ctypes.POINTER(wintypes.DWORD))
    _k32.GetHandleInformation.restype = wintypes.BOOL


class JobFehler(OSError):
    """Windows-Funktion fehlgeschlagen; winerror enthält den Windows-Fehlercode."""


def _fehler(funktion):
    code = ctypes.get_last_error()
    return JobFehler(code, f"{funktion} fehlgeschlagen (Windows-Fehler {code})")


class SimulatorJob:
    """Job Object mit Kill-on-Close. Wird erst beim ersten Zuordnen angelegt (keine Handles ohne Simulatoren)."""

    def __init__(self):
        self._lock = threading.Lock()
        self._handle = None
        self._geschlossen = False
        self.fehler_beim_anlegen = None

    @property
    def angelegt(self):
        return self._handle is not None

    def _anlegen(self):
        if self._handle is not None or self._geschlossen:
            return self._handle
        if not VERFUEGBAR:
            raise JobFehler(0, "Job Objects gibt es nur unter Windows")
        h = _k32.CreateJobObjectW(None, None)
        if not h:
            raise _fehler("CreateJobObjectW")
        try:
            info = _EXTENDED_LIMIT()
            info.BasicLimitInformation.LimitFlags = JOB_OBJECT_LIMIT_KILL_ON_JOB_CLOSE
            if not _k32.SetInformationJobObject(h, JOB_OBJECT_EXTENDED_LIMIT_INFORMATION, ctypes.byref(info),
                                                ctypes.sizeof(info)):
                raise _fehler("SetInformationJobObject")
            if not _k32.SetHandleInformation(h, HANDLE_FLAG_INHERIT, 0):
                raise _fehler("SetHandleInformation")
        except JobFehler:
            _k32.CloseHandle(h)
            raise
        self._handle = h
        log.info("Job Object für die Simulatoren angelegt (Kill-on-Close).")
        return h

    def zuordnen(self, pid):
        """Ordnet den Prozess dem Job zu. Gibt (True, None) oder (False, Windows-Fehlercode) zurück; wirft nie."""
        with self._lock:
            try:
                if self._geschlossen:
                    raise JobFehler(0, "Job bereits geschlossen")
                job = self._anlegen()
                prozess = _k32.OpenProcess(PROCESS_SET_QUOTA | PROCESS_TERMINATE, False, pid)
                if not prozess:
                    raise _fehler("OpenProcess")
                try:
                    if not _k32.AssignProcessToJobObject(job, prozess):
                        raise _fehler("AssignProcessToJobObject")
                finally:
                    _k32.CloseHandle(prozess)
            except JobFehler as e:
                if self._handle is None and self.fehler_beim_anlegen is None:
                    self.fehler_beim_anlegen = e.errno
                return False, e.errno
        return True, None

    # --- Abfragen (Diagnose und Nachweis in den Tests) ---

    def aktive_prozesse(self):
        """Anzahl der Prozesse im Job (JOBOBJECT_BASIC_ACCOUNTING_INFORMATION.ActiveProcesses); 0 ohne Job."""
        with self._lock:
            if self._handle is None:
                return 0
            info = _BASIC_ACCOUNTING()
            if not _k32.QueryInformationJobObject(self._handle, JOB_OBJECT_BASIC_ACCOUNTING_INFORMATION,
                                                  ctypes.byref(info), ctypes.sizeof(info), None):
                raise _fehler("QueryInformationJobObject")
            return int(info.ActiveProcesses)

    def prozess_ids(self):
        """PIDs aller Prozesse im Job (JOBOBJECT_BASIC_PROCESS_ID_LIST, höchstens 256); leer ohne Job."""
        with self._lock:
            if self._handle is None:
                return []

            class _LISTE(ctypes.Structure):
                _fields_ = [("NumberOfAssignedProcesses", wintypes.DWORD),
                            ("NumberOfProcessIdsInList", wintypes.DWORD),
                            ("ProcessIdList", ctypes.c_size_t * 256)]
            liste = _LISTE()
            if not _k32.QueryInformationJobObject(self._handle, JOB_OBJECT_BASIC_PROCESS_ID_LIST,
                                                  ctypes.byref(liste), ctypes.sizeof(liste), None):
                raise _fehler("QueryInformationJobObject")
            return [int(liste.ProcessIdList[i]) for i in range(liste.NumberOfProcessIdsInList)]

    def enthaelt(self, pid):
        """True, wenn der Prozess (direkt oder über einen verschachtelten Job) zu diesem Job gehört."""
        with self._lock:
            if self._handle is None:
                return False
            prozess = _k32.OpenProcess(PROCESS_QUERY_LIMITED_INFORMATION, False, pid)
            if not prozess:
                raise _fehler("OpenProcess")
            try:
                ergebnis = wintypes.BOOL()
                if not _k32.IsProcessInJob(prozess, self._handle, ctypes.byref(ergebnis)):
                    raise _fehler("IsProcessInJob")
                return bool(ergebnis.value)
            finally:
                _k32.CloseHandle(prozess)

    def handle_vererbbar(self):
        """True, wenn das Job-Handle vererbbar ist (darf nie der Fall sein); None ohne Job."""
        with self._lock:
            if self._handle is None:
                return None
            flags = wintypes.DWORD()
            if not _k32.GetHandleInformation(self._handle, ctypes.byref(flags)):
                raise _fehler("GetHandleInformation")
            return bool(flags.value & HANDLE_FLAG_INHERIT)

    @property
    def handle_wert(self):
        """Nur für den Vererbungstest: numerischer Wert des Handles im eigenen Prozess."""
        return self._handle

    def schliessen(self):
        """Schliesst das Handle: Windows beendet dann alle noch laufenden Prozesse im Job. Nur ausdrücklich."""
        with self._lock:
            self._geschlossen = True
            h, self._handle = self._handle, None
            if h is not None:
                _k32.CloseHandle(h)
