"""Welches Programm läuft gerade? Name, Version und Hinweistexte an einer Stelle.

Normalerweise ist das die Notenverwaltung selbst. Ein anderes Programm, das diese Bausteine mitbenutzt, meldet sich
vor dem Aufbau der Oberfläche mit `setze()` an. Es bekommt damit eigene Einstellungen und zeigt seinen eigenen Namen.
"""

from __future__ import annotations

from dataclasses import dataclass

from notenverwaltung import APP_NAME, __version__

OFFLINE_HINWEIS = "Offline – dieses Programm sendet keine Daten."

UEBER = (
    "Notenverwaltung für Lehrer:innen.<br>"
    "Alle Daten bleiben auf diesem Rechner. Das Programm stellt keine "
    "Verbindung ins Internet her.<br><br>"
    "Freie Software unter der GNU GPL, Version 3 oder später – ohne jede Gewährleistung.<br>"
    "Quelltext: github.com/SebastianMG80/notenverwaltung<br><br>"
    "Verwendet: Qt for Python (PySide6, LGPL v3), cryptography (Apache 2.0/BSD), "
    "segno (BSD) und Python (PSF-Lizenz). Die Lizenztexte liegen im Ordner „lizenzen“ "
    "neben dem Programm.<br>F1 öffnet die Hilfe."
)


@dataclass(frozen=True)
class Programm:
    name: str = APP_NAME
    version: str = __version__
    einstellungen: str = APP_NAME            # Name der Einstellungsdatei im Benutzerprofil
    desktop: str = "notenverwaltung"         # Kennung für Fenstersymbol und Taskleiste
    netz: str = "Offline"                    # kurzer Hinweis unter dem Namen in der Seitenleiste
    hinweis: str = OFFLINE_HINWEIS           # Statuszeile
    ueber: str = UEBER                       # Text (HTML) in „Hilfe → Über …“


_aktuell = Programm()


def aktuell() -> Programm:
    return _aktuell


def setze(programm: Programm) -> None:
    """Vor dem Erzeugen der Anwendung aufrufen."""
    global _aktuell
    _aktuell = programm
