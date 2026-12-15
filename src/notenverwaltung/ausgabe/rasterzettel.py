"""Rückmeldezettel zum Bewertungsraster: je Person das Raster mit markierter Stufe, Punkte, Note und Kommentar.

Passen zwei Zettel untereinander auf eine A4-Seite, werden sie zusammengelegt (mit Schnittlinie); sonst steht
jeder Zettel auf einer eigenen Seite. Die Höhe wird vorher ausgemessen, nichts wird abgeschnitten.
"""

from __future__ import annotations

from dataclasses import dataclass

from PySide6.QtCore import Qt
from PySide6.QtGui import QPen

from notenverwaltung.ausgabe.seite import Ausgabe, Messung, Seite
from notenverwaltung.modell.noten import Notensystem, zahl_text
from notenverwaltung.modell.raster import Bewertung
from notenverwaltung.modell.stammdaten import Mitglied
from notenverwaltung.modell.stunden import Spalte

LINKS = Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter
OBEN_LINKS = Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignTop
MITTE = Qt.AlignmentFlag.AlignCenter
RECHTS = Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter

RAND = 15.0
BREITE = 210 - 2 * RAND
OBEN, UNTEN = 12.0, 297 - 12.0
ABSTAND = 10.0                 # zwischen zwei Zetteln (mit Schnittlinie)
SP_KRIT = 34.0
SP_PUNKTE = 17.0
PT_STUFE = 7.5
PT_KRIT = 9.0
PAD = 1.4


@dataclass
class Zettel:
    person: Mitglied
    bewertung: Bewertung
    hoehe: float = 0.0


class Rasterzettel(Ausgabe):
    def __init__(self, spalte: Spalte, gruppe_text: str, zettel: list[tuple[Mitglied, Bewertung]],
                 system: Notensystem, punkte: bool = True, tendenz: bool = False, zwei_je_seite: bool = True,
                 schrift: str | None = None) -> None:
        self.spalte, self.gruppe_text, self.system = spalte, gruppe_text, system
        self.raster = spalte.raster
        self.punkte_zeigen, self.tendenz, self.zwei = punkte, tendenz, zwei_je_seite
        self.schrift = schrift
        self.titel = f"Rückmeldung {spalte.bezeichnung or self.raster.name}".strip()
        self.zettel = [Zettel(m, b) for m, b in zettel]
        self.n = max(len(k.stufen) for k in self.raster.kriterien)
        self.sp_stufe = (BREITE - SP_KRIT - (SP_PUNKTE if punkte else 0)) / self.n
        m = Messung(schrift)
        try:
            for z in self.zettel:
                z.hoehe = self._hoehe(z, m)
        finally:
            m.ende()
        self.seiten = self._verteilen()

    # ---- Ausmessen und Verteilen
    def _kopfzeilen(self) -> list[str]:
        kopf = []
        for j in range(self.n):
            p = {k.stufen[j].punkte for k in self.raster.kriterien if j < len(k.stufen)}
            kopf.append(f"{zahl_text(p.pop())} P." if len(p) == 1 and self.punkte_zeigen else "")
        return kopf

    def _zeilenhoehe(self, k, m: Messung) -> float:
        h = m.hoehe(k.titel, SP_KRIT - 2 * PAD, PT_KRIT, True) + (3.6 if k.gewicht != 1 and self.punkte_zeigen else 0)
        for s in k.stufen:
            h = max(h, m.hoehe(s.text, self.sp_stufe - 2 * PAD, PT_STUFE, True))
        return h + 2 * PAD

    def _hoehe(self, z: Zettel, m: Messung) -> float:
        h = 9.0 + 6.0 + 2.0                       # Titel, Name, Abstand
        h += 6.0                                  # Tabellenkopf
        h += sum(self._zeilenhoehe(k, m) for k in self.raster.kriterien)
        h += 3.0 + 7.0                            # Abstand, Summe/Note
        if z.bewertung.kommentar:
            h += 2.0 + 5.0 + m.hoehe(z.bewertung.kommentar, BREITE, 10.0)
        return h

    def _verteilen(self) -> list[list[Zettel]]:
        seiten: list[list[Zettel]] = []
        platz = UNTEN - OBEN - (4.0 if self.kopfzeile else 0)
        for z in self.zettel:
            if (self.zwei and seiten and len(seiten[-1]) == 1
                    and seiten[-1][0].hoehe + ABSTAND + z.hoehe <= platz):
                seiten[-1].append(z)
            else:
                seiten.append([z])
        return seiten

    def seitenzahl(self) -> int:
        return max(1, len(self.seiten))

    # ---- Zeichnen
    def zeichne_seite(self, s: Seite, nummer: int) -> None:
        y = OBEN
        if self.kopfzeile:
            s.stift("#666666")
            s.schrift(8)
            s.text(RAND, y, BREITE, 4, self.kopfzeile, LINKS)
            y += 4.0
        if not self.zettel:
            s.stift("#000000")
            s.schrift(11)
            s.text(RAND, y + 10, BREITE, 10, "Noch niemand ist mit diesem Raster bewertet.", LINKS)
            return
        seite = self.seiten[nummer]
        for i, z in enumerate(seite):
            if i:
                mitte = y + ABSTAND / 2
                s.p.save()
                stift = QPen(Qt.GlobalColor.gray)
                stift.setStyle(Qt.PenStyle.DashLine)
                stift.setWidthF(max(1.0, s.mm_in_px(0.2)))
                s.p.setPen(stift)
                s.linie(5, mitte, 205, mitte)
                s.p.restore()
                y += ABSTAND
            y = self._zettel(s, z, y)

    def _zettel(self, s: Seite, z: Zettel, y: float) -> float:
        m = z.person.schueler
        b = z.bewertung
        s.stift("#000000")
        s.schrift(14, True)
        s.text(RAND, y, BREITE, 8, self.titel, LINKS)
        y += 9.0
        s.schrift(10)
        s.text(RAND, y, BREITE, 5, f"{m.vorname} {m.nachname} · {self.gruppe_text} · {self.spalte.datum:%d.%m.%Y}", LINKS)
        y += 8.0
        # Tabellenkopf
        s.flaeche(RAND, y, BREITE, 6, "#e6e6e6")
        s.schrift(8.5, True)
        s.text(RAND + PAD, y, SP_KRIT, 6, "Kriterium", LINKS)
        for j, text in enumerate(self._kopfzeilen()):
            s.text(RAND + SP_KRIT + j * self.sp_stufe, y, self.sp_stufe, 6, text, MITTE)
        if self.punkte_zeigen:
            s.text(RAND + BREITE - SP_PUNKTE, y, SP_PUNKTE - PAD, 6, "Punkte", RECHTS)
        y += 6.0
        mess = Messung(self.schrift)
        try:
            for k, w in zip(self.raster.kriterien, b.wahl):
                h = self._zeilenhoehe(k, mess)
                self._zeile(s, k, w, y, h)
                y += h
        finally:
            mess.ende()
        s.stift("#999999", 0.2)
        s.linie(RAND, y, RAND + BREITE, y)
        y += 3.0
        # Summe und Note
        s.stift("#000000")
        s.schrift(11, True)
        teile = []
        p = self.raster.punkte(list(b.wahl))
        if self.punkte_zeigen and p is not None:
            hoechst = self.raster.hoechstpunkte
            teile.append(f"Gesamt: {zahl_text(p)} von {zahl_text(hoechst)} Punkten ({p / hoechst * 100:.0f} %)")
        if b.note is not None:
            note = b.note.wort_mit_tendenz if self.tendenz else b.note.wort
            teile.append(f"{self.system.einheit}: {note}")
        s.text(RAND, y, BREITE, 7, "    ·    ".join(teile), LINKS)
        y += 7.0
        if b.kommentar:
            y += 2.0
            s.schrift(10, True)
            s.text(RAND, y, BREITE, 5, "Rückmeldung", LINKS)
            y += 5.0
            s.schrift(10)
            h = s.texthoehe_mm(BREITE, b.kommentar)
            s.text(RAND, y, BREITE, h + 1, b.kommentar, OBEN_LINKS, umbruch=True)
            y += h
        return y

    def _zeile(self, s: Seite, k, w: int | None, y: float, h: float) -> None:
        s.stift("#cccccc", 0.15)
        s.linie(RAND, y, RAND + BREITE, y)
        s.stift("#000000")
        s.schrift(PT_KRIT, True)
        s.text(RAND + PAD, y + PAD, SP_KRIT - 2 * PAD, h - 2 * PAD, k.titel, OBEN_LINKS, umbruch=True)
        if k.gewicht != 1 and self.punkte_zeigen:
            s.schrift(7.5)
            s.stift("#555555")
            s.text(RAND + PAD, y + h - PAD - 3.6, SP_KRIT - 2 * PAD, 3.6, f"zählt ×{zahl_text(k.gewicht)}", LINKS)
        for j, stufe in enumerate(k.stufen):
            x = RAND + SP_KRIT + j * self.sp_stufe
            gewaehlt = w == j
            if gewaehlt:
                s.stift("#000000", 0.4)
                s.kasten(x + 0.4, y + 0.4, self.sp_stufe - 0.8, h - 0.8, fuellung="#d0d0d0", radius_mm=1.2)
            s.stift("#000000" if gewaehlt else "#606060")
            s.schrift(PT_STUFE, gewaehlt)
            s.text(x + PAD, y + PAD, self.sp_stufe - 2 * PAD, h - 2 * PAD, stufe.text, OBEN_LINKS, umbruch=True)
        if self.punkte_zeigen:
            s.stift("#000000")
            s.schrift(9, True)
            erreicht = "–" if w is None else zahl_text(k.gewicht * k.stufen[w].punkte)
            s.text(RAND + BREITE - SP_PUNKTE, y, SP_PUNKTE - PAD, h, f"{erreicht} / {zahl_text(k.hoechstpunkte)}", RECHTS)
