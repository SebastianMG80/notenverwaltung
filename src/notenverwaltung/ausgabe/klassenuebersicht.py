"""Klassenübersicht für die Klassenleitung (A4 quer): alle eigenen Fächer einer Klasse untereinander.

Für jede Lerngruppe des Schuljahres, in der Schüler:innen der Klasse sitzen (Klassen-Fach oder Kurs), ein Block:
Fach und Lerngruppe als Überschrift, die Notenübersicht nur dieser Klasse (wie im Reiter „Noten“, wahlweise mit
Einzelnoten) und darunter der Notenspiegel der Klasse. Blöcke laufen über die Seiten; passt ein Block nicht mehr,
geht er auf der nächsten Seite weiter (mit wiederholtem Tabellenkopf).
"""

from __future__ import annotations

from dataclasses import dataclass, replace

from notenverwaltung.ausgabe.klassen import klassen_schluessel
from notenverwaltung.ausgabe.notenuebersicht import (
    BREITE,
    HOEHE,
    KOPF,
    LEGENDE,
    LINKS,
    RAND,
    RECHTS,
    ZEILE,
    Notenuebersicht,
    UebersichtOptionen,
)
from notenverwaltung.ausgabe.seite import Ausgabe, Seite
from notenverwaltung.modell.zeugnis import Zeugnis

BLOCKKOPF = 8.0          # Fach und Lerngruppe
SPIEGEL = 24.0           # Notenspiegel eines Blocks
ABSTAND = 7.0            # zwischen zwei Blöcken
MIN_ZEILEN = 3           # so viele Zeilen sollen mit dem Blockkopf auf eine Seite


@dataclass
class _Teil:
    art: str                     # "kopf", "tabelle", "spiegel"
    block: Notenuebersicht
    y: float
    zeilen: list | None = None
    fortsetzung: bool = False


def klassen_im_jahr(zg: Zeugnis, schuljahr_id: int) -> list[str]:
    """Alle Klassen, aus denen Schüler:innen in eigenen Lerngruppen des Schuljahres sitzen."""
    gefunden = {m.klasse for g in zg.sd.lerngruppen(schuljahr_id) for m in zg.sd.mitglieder(g.id) if m.klasse}
    return sorted(gefunden, key=klassen_schluessel)


class Klassenuebersicht(Ausgabe):
    quer = True

    def __init__(self, zg: Zeugnis, schuljahr_id: int, klasse: str, optionen: UebersichtOptionen | None = None) -> None:
        self.zg = zg
        self.klasse = klasse
        self.o = replace(optionen or UebersichtOptionen(), leere_ausblenden=False)
        self.jahr = zg.sd.schuljahr(schuljahr_id)
        gruppen = [g for g in zg.sd.lerngruppen(schuljahr_id)
                   if any(m.klasse == klasse for m in zg.sd.mitglieder(g.id))]
        gruppen.sort(key=lambda g: (g.fach.casefold(), klassen_schluessel(g.bezeichnung)))
        self.bloecke = [b for b in (Notenuebersicht(zg, g.id, self.o, klasse) for g in gruppen) if b.zeilen]
        self.einzel = any(b.einzel for b in self.bloecke)
        zeitraum = {1: "1. Halbjahr", 2: "2. Halbjahr", None: "ganzes Schuljahr"}[self.o.halbjahr]
        self.titel = f"Klassenübersicht {klasse} – {zeitraum}"
        self._seiten = self._umbrechen()

    # ---- Aufteilung auf Seiten -----------------------------------------------------------------------
    def _umbrechen(self) -> list[list[_Teil]]:
        oben = RAND + KOPF
        unten = RAND + HOEHE - (LEGENDE if self.einzel else 0.0)
        seiten: list[list[_Teil]] = [[]]
        y = oben
        for b in self.bloecke:
            if seiten[-1]:
                y += ABSTAND
            ganz = BLOCKKOPF + b.tkopf + len(b.zeilen) * ZEILE + (4 + SPIEGEL if self.o.notenspiegel else 0.0)
            passt_auf_neue = oben + ganz <= unten
            if (y + BLOCKKOPF + b.tkopf + min(MIN_ZEILEN, len(b.zeilen)) * ZEILE > unten
                    or (y + ganz > unten and passt_auf_neue and seiten[-1])):   # lieber ganz auf die nächste Seite
                seiten.append([])
                y = oben
            zeilen, fortsetzung = list(b.zeilen), False
            while zeilen:
                platz = int((unten - y - BLOCKKOPF - b.tkopf) // ZEILE)
                if len(zeilen) > platz:                   # nicht nur ein, zwei Namen auf der nächsten Seite
                    platz = min(platz, len(zeilen) - MIN_ZEILEN)
                if platz < 1:
                    seiten.append([])
                    y = oben
                    continue
                stueck, zeilen = zeilen[:platz], zeilen[platz:]
                seiten[-1].append(_Teil("kopf", b, y, fortsetzung=fortsetzung))
                seiten[-1].append(_Teil("tabelle", b, y + BLOCKKOPF, stueck))
                y += BLOCKKOPF + b.tkopf + len(stueck) * ZEILE
                if zeilen:
                    seiten.append([])
                    y = oben
                    fortsetzung = True
            if self.o.notenspiegel:
                if y + 4 + SPIEGEL > unten:
                    seiten.append([_Teil("kopf", b, oben, fortsetzung=True)])
                    y = oben + BLOCKKOPF - 4
                seiten[-1].append(_Teil("spiegel", b, y + 4))
                y += 4 + SPIEGEL
        return seiten

    def seitenzahl(self) -> int:
        return len(self._seiten)

    # ---- Zeichnen --------------------------------------------------------------------------------------
    def zeichne_seite(self, s: Seite, nummer: int) -> None:
        s.stift("#000000")
        s.schrift(14, fett=True)
        s.text(RAND, RAND, BREITE * 0.75, 7, self.titel, LINKS)
        s.schrift(9)
        s.stift("#333333")
        faecher = len({b.gruppe.fach for b in self.bloecke})
        info = [f"Schuljahr {self.jahr.bezeichnung}",
                f"{faecher} {'Fach' if faecher == 1 else 'Fächer'}",
                f"nur Schüler:innen der Klasse {self.klasse}"]
        s.text(RAND, RAND + 7.5, BREITE * 0.75, 5, " · ".join(info), LINKS)
        s.text(RAND + BREITE * 0.6, RAND, BREITE * 0.4, 7, f"Seite {nummer + 1} von {self.seitenzahl()}", RECHTS)
        if self.kopfzeile:
            s.text(RAND + BREITE * 0.5, RAND + 7.5, BREITE * 0.5, 5, self.kopfzeile, RECHTS)
        if not self.bloecke:
            s.schrift(10)
            s.stift("#000000")
            s.text(RAND, RAND + KOPF, BREITE, 8,
                   f"In deinen Lerngruppen dieses Schuljahres sitzt niemand aus der Klasse {self.klasse}.", LINKS)
            return
        for teil in self._seiten[nummer]:
            b = teil.block
            b.schrift, b.kopfzeile = self.schrift, self.kopfzeile
            if teil.art == "kopf":
                self._blockkopf(s, b, teil.y, teil.fortsetzung)
            elif teil.art == "tabelle":
                b._tabelle(s, teil.y, teil.zeilen)
            else:
                b._spiegel(s, teil.y)
        if self.einzel:
            s.schrift(7)
            s.stift("#555555")
            s.text(RAND, RAND + HOEHE - LEGENDE + 1, BREITE, LEGENDE - 1,
                   "Einzelnoten: Arbeiten mit Datum, „mdl.“ = mündlicher Zeitraum · * = Note ohne Punkte festgesetzt · "
                   "grau: zählt nicht, fehlt, befreit oder nicht in der Gruppe · n. s. = schreibt nach", LINKS)

    def _blockkopf(self, s: Seite, b: Notenuebersicht, y: float, fortsetzung: bool) -> None:
        g = b.gruppe
        s.stift("#2a7f74")
        s.schrift(11, fett=True)
        fach = g.fach + (" (Fortsetzung)" if fortsetzung else "")
        s.text(RAND, y, BREITE * 0.38, 6.5, fach, LINKS)
        s.stift("#333333")
        s.schrift(8.5)
        anzahl = len(b.zeilen)
        teile = [g.bezeichnung, f"{anzahl} {'Schüler:in' if anzahl == 1 else 'Schüler:innen'} aus {self.klasse}"]
        teile += b.gewichtung_teile()
        s.text(RAND + BREITE * 0.38, y, BREITE * 0.62, 6.5, " · ".join(teile), RECHTS)
