"""
Gemeinsamer MQTT-Broker der Dozenten-Anwendung: Prüfung von Host, Port und Topic-Basis (AP5.2).

Entscheide (05.12.2026, Entscheidungsgrundlage AP5.2/AP5.3):
- Ein Broker für alle Teams; Host, Port und Topic-Basis werden gemeinsam in SQLite gespeichert.
- Kein voreingestellter öffentlicher Broker: Ohne gültige Angaben startet kein Simulator (E12 angepasst).
- Host: IPv4-Adresse oder DNS-Name (RFC 1123). IPv6, URLs, Port im Hostfeld und Leerzeichen werden
  abgelehnt. Beim Prüfen wird **kein** Name aufgelöst (kein Netzzugriff).
- Topic-Basis: Regeln von topics.pruefe_basis, keine Leerzeichen und höchstens 32 Zeichen (S5, AP5.3).
  Die Client-IDs hängen seit S5 nicht mehr von der Länge der Basis ab (ga-t<n>-sim-<8 Hex>,
  ga-dz-<8 Hex>, ga-t<n>-br-<8 Hex>, höchstens 19 Zeichen, MQTT 3.1.1: höchstens 23).
  Bis AP5.2 galten vorerst höchstens 12 Zeichen.
"""

import ipaddress
import re
from dataclasses import dataclass

from . import topics

MAX_BASIS = 32                  # S5 (AP5.3); bis AP5.2 vorerst 12
MAX_HOST = 253
MAX_LABEL = 63
_LABEL = re.compile(r"^[A-Za-z0-9](?:[A-Za-z0-9-]*[A-Za-z0-9])?$")
_NUR_ZIFFERN_UND_PUNKTE = re.compile(r"^[0-9.]+$")


class BrokerFehler(ValueError):
    """Ungültige Broker-Angaben; fehler enthält alle gefundenen Fehler als Liste."""

    def __init__(self, fehler):
        self.fehler = list(fehler)
        super().__init__("; ".join(self.fehler))


@dataclass(frozen=True)
class BrokerKonfiguration:
    host: str
    port: int
    basis: str

    def als_dict(self):
        return {"host": self.host, "port": self.port, "basis": self.basis}


def host_fehler(host):
    """Gibt eine verständliche Fehlermeldung zurück oder None, wenn der Host gültig ist."""
    if not isinstance(host, str) or host == "":
        return "Broker-Adresse fehlt (IPv4-Adresse oder DNS-Name)."
    if host != host.strip() or any(c.isspace() for c in host):
        return "Die Broker-Adresse darf keine Leerzeichen enthalten."
    if "://" in host:
        return "Bitte nur die Adresse ohne «mqtt://» oder «tcp://» angeben."
    if host.count(":") >= 2 or host.startswith("["):
        return "IPv6-Adressen werden nicht unterstützt; bitte eine IPv4-Adresse oder einen DNS-Namen angeben."
    if ":" in host:
        return "Den Port bitte im eigenen Feld angeben, nicht in der Broker-Adresse."
    if _NUR_ZIFFERN_UND_PUNKTE.match(host):
        try:
            ipaddress.IPv4Address(host)
        except ValueError:
            return f"«{host}» ist keine gültige IPv4-Adresse."
        return None
    if len(host) > MAX_HOST:
        return f"Der DNS-Name ist länger als {MAX_HOST} Zeichen."
    labels = host.split(".")
    for label in labels:
        if not label:
            return f"«{host}» ist kein gültiger DNS-Name (leerer Namensteil)."
        if len(label) > MAX_LABEL:
            return f"Ein Namensteil von «{host}» ist länger als {MAX_LABEL} Zeichen."
        if not _LABEL.match(label):
            return (f"«{host}» ist kein gültiger DNS-Name (erlaubt: Buchstaben a–z, Ziffern und «-», "
                    "nicht am Anfang oder Ende eines Namensteils).")
    if labels[-1].isdigit():
        return f"«{host}» ist weder eine gültige IPv4-Adresse noch ein gültiger DNS-Name."
    return None


def port_fehler(port):
    if isinstance(port, bool) or not isinstance(port, int) or not 1 <= port <= 65535:
        return "Port muss eine ganze Zahl zwischen 1 und 65535 sein."
    return None


def basis_fehler(basis):
    try:
        topics.pruefe_basis(basis)
    except topics.TopicFehler as e:
        return str(e)
    if any(zeichen.isspace() for zeichen in basis):       # AP5.2, Befund B4: auch nicht im Inneren
        return "Die Topic-Basis darf keine Leerzeichen enthalten."
    if len(basis) > MAX_BASIS:
        return f"Die Topic-Basis darf höchstens {MAX_BASIS} Zeichen lang sein."
    return None


def pruefe_broker(host, port, basis):
    """Prüft alle drei Angaben; gibt BrokerKonfiguration zurück oder löst BrokerFehler mit allen Fehlern aus."""
    fehler = [f for f in (host_fehler(host), port_fehler(port), basis_fehler(basis)) if f]
    if fehler:
        raise BrokerFehler(fehler)
    return BrokerKonfiguration(host, port, basis)
