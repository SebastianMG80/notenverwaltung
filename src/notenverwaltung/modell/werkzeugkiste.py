"""Namensliste für die Werkzeugkiste (Zufallsauswahl, Gruppen am Beamer) – Format `werkzeugkiste-liste-1`.

Enthält nur Anzeigenamen, keine Noten, keine Kennungen. Standard ist „Vorname + Anfangsbuchstabe“, damit am Beamer
nicht mehr als nötig zu sehen ist. Doppelte Namen bekommen weitere Buchstaben des Nachnamens dazu; ganz gleiche Namen unterscheidet die Werkzeugkiste
selbst („Lena Müller (2)“).
"""

from __future__ import annotations

import json
from datetime import date

from notenverwaltung.modell.stammdaten import Mitglied

FORMAT = "werkzeugkiste-liste-1"
NAMENSFORMEN = {
    "kurz": "Vorname und Anfangsbuchstabe (Lena M.)",
    "vorname": "nur Vorname (Lena)",
    "voll": "Vor- und Nachname (Lena Müller)",
}


def anzeigenamen(mitglieder: list[Mitglied], form: str = "kurz") -> list[str]:
    if form not in NAMENSFORMEN:
        raise ValueError(f"Unbekannte Namensform: {form}")
    if form == "voll":
        return [f"{m.schueler.vorname} {m.schueler.nachname}".strip() for m in mitglieder]
    laenge = {m.schueler.id: (1 if form == "kurz" else 0) for m in mitglieder}

    def name(m: Mitglied) -> str:
        n = laenge[m.schueler.id]
        nach = m.schueler.nachname.strip()
        if not n or not nach:
            return m.schueler.vorname.strip()
        return f"{m.schueler.vorname.strip()} {nach[:n]}" + ("." if n < len(nach) else "")

    while True:                               # bei Gleichstand den Nachnamen schrittweise verlängern
        namen = [name(m) for m in mitglieder]
        doppelt = {x for x in namen if namen.count(x) > 1}
        weiter = False
        for m in mitglieder:
            if name(m) in doppelt and laenge[m.schueler.id] < len(m.schueler.nachname.strip()):
                laenge[m.schueler.id] += 1
                weiter = True
        if not doppelt or not weiter:
            return namen if not weiter else [name(m) for m in mitglieder]


def liste(bezeichnung: str, mitglieder: list[Mitglied], form: str = "kurz", stichtag: date | None = None) -> dict:
    """Die Liste als Daten. Mit Stichtag nur, wer an diesem Tag zur Lerngruppe gehört."""
    if stichtag is not None:
        mitglieder = [m for m in mitglieder if m.aktiv_am(stichtag)]
    return {"format": FORMAT, "name": bezeichnung, "personen": [{"name": n} for n in anzeigenamen(mitglieder, form)]}


def als_text(daten: dict) -> str:
    return json.dumps(daten, ensure_ascii=False, indent=1)
