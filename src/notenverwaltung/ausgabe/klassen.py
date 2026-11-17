"""Ausdrucke eines Kurses nach Klassen: alle zusammen, je Klasse eigene Seiten oder nur eine Klasse.

Jede Ausgabe, die Namen enthält, nimmt `klasse` (None = alle) entgegen und zeigt dann nur diese Klasse –
auch Notenspiegel und Anteile beziehen sich auf die Klasse. `nach_klassen` baut daraus die gewählte Ausgabe;
bei „je Klasse“ beginnt jede Klasse auf einer neuen Seite und hat eigene Seitenzahlen, damit die Seiten
einzeln an die Klassenleitungen gehen können.
"""

from __future__ import annotations

import re
from collections.abc import Callable, Iterable

from notenverwaltung.ausgabe.seite import Ausgabe, Seite

JE_KLASSE = "*"


def klassen_schluessel(klasse: str) -> tuple:
    """Natürliche Reihenfolge: 9.2 vor 9.10, 5a vor 5b."""
    return tuple((0, int(t), "") if t.isdigit() else (1, 0, t.casefold()) for t in re.findall(r"\d+|\D+", klasse))


def klassen(mitglieder: Iterable) -> list[str]:
    """Die Klassen der Mitglieder (Objekte mit `.klasse`), sortiert, ohne leere."""
    return sorted({m.klasse for m in mitglieder if m.klasse}, key=klassen_schluessel)


def titel_mit_klasse(titel: str, klasse: str | None) -> str:
    return f"{titel} – Klasse {klasse}" if klasse else titel


class Zusammen(Ausgabe):
    """Mehrere Ausgaben hintereinander (je Klasse); Einstellungen wie Schrift und Kopfzeile gelten für alle."""

    def __init__(self, teile: list[Ausgabe], titel: str) -> None:
        self.teile = teile
        self.titel = titel
        self.quer = teile[0].quer

    def seitenzahl(self) -> int:
        return sum(t.seitenzahl() for t in self.teile)

    def teil_und_seite(self, nummer: int) -> tuple[Ausgabe, int]:
        for t in self.teile:
            n = t.seitenzahl()
            if nummer < n:
                return t, nummer
            nummer -= n
        raise IndexError(nummer)

    def zeichne_seite(self, seite: Seite, nummer: int) -> None:
        teil, n = self.teil_und_seite(nummer)
        teil.schrift, teil.kopfzeile = self.schrift, self.kopfzeile
        teil.versatz_x, teil.versatz_y = self.versatz_x, self.versatz_y
        teil.zeichne_seite(seite, n)


def nach_klassen(fabrik: Callable[[str | None], Ausgabe], auswahl: str | None, alle_klassen: list[str]) -> Ausgabe:
    """auswahl: None = alle zusammen, JE_KLASSE = je Klasse eigene Seiten, sonst der Name einer Klasse."""
    if auswahl == JE_KLASSE:
        if len(alle_klassen) < 2:
            return fabrik(alle_klassen[0] if alle_klassen else None)
        teile = [fabrik(k) for k in alle_klassen]
        return Zusammen(teile, teile[0].titel.rsplit(" – Klasse ", 1)[0] + " – je Klasse")
    return fabrik(auswahl)
