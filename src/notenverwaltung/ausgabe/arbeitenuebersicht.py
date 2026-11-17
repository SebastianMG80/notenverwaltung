"""Arbeitenübersicht einer Lerngruppe (A4 hoch): eine Zeile je Person, eine Spalte je Arbeit (Note), darunter je
Arbeit der Notenspiegel, die Anzahl der Arbeiten schlechter als 4- (Sek II: unter 5 Punkten) und deren Anteil.

Zeitraum wählbar (1. / 2. Halbjahr / ganzes Schuljahr). Mit `klasse` nur die Schüler:innen dieser Klasse –
Notenspiegel und Anteile zählen dann nur sie.
"""

from __future__ import annotations

from dataclasses import dataclass

from PySide6.QtCore import Qt

from notenverwaltung.ausgabe.klassen import titel_mit_klasse
from notenverwaltung.ausgabe.notenuebersicht import kurztitel
from notenverwaltung.ausgabe.seite import Ausgabe, Seite
from notenverwaltung.modell.arbeiten import Arbeit, Arbeiten
from notenverwaltung.modell.noten import Notenspiegel

LINKS = Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter
RECHTS = Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter
MITTE = Qt.AlignmentFlag.AlignCenter
RAND = 12.0
BREITE = 210 - 2 * RAND
HOEHE = 297 - 2 * RAND
KOPF = 17.0
TKOPF = 13.0
ZEILE = 5.6
NR, NAME, KL = 8.0, 52.0, 11.0
SPALTE_MAX = 22.0
STATUS_KURZ = {"fehlt": "fehlt", "nachschreiben": "n. s.", "befreit": "befr."}


def _z(wert: float | None, stellen: int = 2) -> str:
    return "" if wert is None else f"{wert:.{stellen}f}".replace(".", ",")


@dataclass
class ArbeitenOptionen:
    halbjahr: int | None = None          # 1, 2 oder None = ganzes Jahr
    zebra: bool = True
    schnitt: bool = True                 # Zeile „Durchschnitt“ unter dem Notenspiegel


class Arbeitenuebersicht(Ausgabe):
    quer = False

    def __init__(self, ar: Arbeiten, lerngruppe_id: int, optionen: ArbeitenOptionen | None = None,
                 klasse: str | None = None) -> None:
        self.ar = ar
        self.o = optionen or ArbeitenOptionen()
        self.klasse = klasse
        sd = ar.sd
        self.gruppe = sd.lerngruppe(lerngruppe_id)
        self.jahr = sd.schuljahr(self.gruppe.schuljahr_id)
        self.sek2 = self.gruppe.sek2
        self.arbeiten: list[Arbeit] = [a for a in ar.arbeiten(lerngruppe_id)
                                       if self.o.halbjahr is None or self.jahr.halbjahr(a.datum) == self.o.halbjahr]
        # Zellen: (Schüler-ID, Arbeit-ID) → (Text, leise)
        self.zellen: dict[tuple[int, int], tuple[str, bool]] = {}
        self.spiegel: dict[int, Notenspiegel] = {}
        dabei: set[int] = set()                    # kommt in mindestens einer Arbeit vor
        for a in self.arbeiten:
            ergebnisse = [e for e in ar.ergebnisse(a.id) if klasse is None or e.mitglied.klasse == klasse]
            self.spiegel[a.id] = ar.notenspiegel(a.id, ergebnisse)
            for e in ergebnisse:
                sid = e.mitglied.schueler.id
                if e.note is not None:
                    self.zellen[(sid, a.id)] = (e.note.kurz + ("*" if e.note_manuell else ""), not a.zaehlt)
                elif e.status:
                    self.zellen[(sid, a.id)] = (STATUS_KURZ.get(e.status, e.status), True)
                elif not e.erwartet:
                    self.zellen[(sid, a.id)] = ("—", True)
                if e.erwartet or e.note is not None or e.status:
                    dabei.add(sid)
        # Personen der Gruppe (bzw. Klasse), die in mindestens einer Arbeit vorkommen – ohne Arbeiten: alle
        self.mitglieder = [m for m in sd.mitglieder(lerngruppe_id) if (klasse is None or m.klasse == klasse)
                           and (m.schueler.id in dabei or not self.arbeiten)]
        n = max(1, len(self.arbeiten))
        self.name_b = NAME
        self.spalte_b = min(SPALTE_MAX, (BREITE - NR - NAME - KL) / n)
        if self.spalte_b < 9.0:                    # sehr viele Arbeiten: Namen schmaler
            self.name_b = max(34.0, BREITE - NR - KL - 9.0 * n)
            self.spalte_b = (BREITE - NR - self.name_b - KL) / n
        self.breite = NR + self.name_b + KL + self.spalte_b * len(self.arbeiten)
        zeitraum = {1: "1. Halbjahr", 2: "2. Halbjahr", None: "ganzes Schuljahr"}[self.o.halbjahr]
        self.titel = titel_mit_klasse(f"Arbeitenübersicht {self.gruppe.bezeichnung} – {zeitraum}", klasse)
        # Fuß: Notenspiegel (6 Stufen), Teilnehmende, Schnitt, schlechter als 4-, Anteil
        self.fuss_zeilen = 6 + 2 + (1 if self.o.schnitt else 0) + 2
        fuss = 4 + self.fuss_zeilen * ZEILE + 10
        pro_seite = int((HOEHE - KOPF - TKOPF) // ZEILE)
        z = self.mitglieder
        self._seiten = [z[i:i + pro_seite] for i in range(0, max(1, len(z)), pro_seite)] or [[]]
        rest = KOPF + TKOPF + len(self._seiten[-1]) * ZEILE
        self._fuss_extra = rest + fuss > HOEHE

    def seitenzahl(self) -> int:
        return len(self._seiten) + (1 if self._fuss_extra else 0)

    # ---- Zeichnen ----------------------------------------------------------------------------------
    def zeichne_seite(self, s: Seite, nummer: int) -> None:
        s.stift("#000000")
        s.schrift(14, fett=True)
        s.text(RAND, RAND, BREITE * 0.78, 7, self.titel, LINKS)
        s.schrift(9)
        s.stift("#333333")
        info = [self.gruppe.fach, f"Schuljahr {self.jahr.bezeichnung}",
                f"{len(self.arbeiten)} {'Arbeit' if len(self.arbeiten) == 1 else 'Arbeiten'}"]
        if self.sek2:
            info.insert(1, f"{self.gruppe.kursart or 'Kurs'} · Punkte 0–15")
        s.text(RAND, RAND + 7.5, BREITE * 0.7, 5, " · ".join(info), LINKS)
        s.text(RAND + BREITE * 0.6, RAND, BREITE * 0.4, 7, f"Seite {nummer + 1} von {self.seitenzahl()}", RECHTS)
        if self.kopfzeile:
            s.text(RAND + BREITE * 0.4, RAND + 7.5, BREITE * 0.6, 5, self.kopfzeile, RECHTS)
        y = RAND + KOPF
        if not self.arbeiten:
            s.schrift(10)
            s.stift("#000000")
            s.text(RAND, y, BREITE, 8, "In diesem Zeitraum gibt es noch keine Arbeiten.", LINKS)
            return
        y = self._kopf(s, y)
        if nummer < len(self._seiten):
            y = self._zeilen(s, y, self._seiten[nummer], nummer)
            if nummer == len(self._seiten) - 1 and not self._fuss_extra:
                self._fuss(s, y + 4)
        else:
            self._fuss(s, y + 2)
        self._legende(s)

    def _x_arbeit(self, i: int) -> float:
        return RAND + NR + self.name_b + KL + i * self.spalte_b

    def _kopf(self, s: Seite, y: float) -> float:
        s.flaeche(RAND, y, self.breite, TKOPF, "#e2e2e2")
        s.stift("#000000")
        s.schrift(8, fett=True)
        s.text(RAND, y, NR, TKOPF, "Nr.", MITTE)
        s.text(RAND + NR + 1, y, self.name_b - 2, TKOPF, "Name", LINKS)
        s.text(RAND + NR + self.name_b, y, KL, TKOPF, "Kl.", MITTE)
        zeichen = max(4, int(self.spalte_b / 1.35))
        for i, a in enumerate(self.arbeiten):
            titel = kurztitel(a.titel)
            if len(titel) > 2 * zeichen:
                titel = titel[:2 * zeichen - 1].rstrip() + "…"
            unten = f"{a.datum:%d.%m.}" + ("" if a.zaehlt else "\nzählt nicht")
            s.schrift(6.5 if self.spalte_b < 16 else 7, fett=True)
            s.stift("#000000" if a.zaehlt else "#777777")
            s.text(self._x_arbeit(i) + 0.5, y, self.spalte_b - 1, TKOPF, f"{titel}\n{unten}", MITTE, umbruch=True)
        s.stift("#555555", 0.15)
        s.kasten(RAND, y, self.breite, TKOPF)
        return y + TKOPF

    def _gitter(self, s: Seite, y0: float, y1: float, zeilen: int) -> None:
        s.stift("#555555", 0.15)
        s.kasten(RAND, y0, self.breite, y1 - y0)
        for x in [RAND + NR, RAND + NR + self.name_b] + [self._x_arbeit(i) for i in range(len(self.arbeiten))]:
            s.linie(x, y0, x, y1)
        s.stift("#aaaaaa", 0.1)
        for i in range(1, zeilen):
            s.linie(RAND, y0 + i * ZEILE, RAND + self.breite, y0 + i * ZEILE)

    def _zeilen(self, s: Seite, y: float, mitglieder: list, seite: int) -> float:
        y0 = y
        for r, m in enumerate(mitglieder):
            if self.o.zebra and r % 2:
                s.flaeche(RAND, y, self.breite, ZEILE, "#f2f2f2")
            s.stift("#000000")
            s.schrift(8.5)
            s.text(RAND, y, NR, ZEILE, str(m.nummer), MITTE)
            s.text(RAND + NR + 1, y, self.name_b - 2, ZEILE, f"{m.schueler.nachname}, {m.schueler.vorname}", LINKS)
            s.text(RAND + NR + self.name_b, y, KL, ZEILE, m.klasse, MITTE)
            for i, a in enumerate(self.arbeiten):
                text, leise = self.zellen.get((m.schueler.id, a.id), ("", False))
                lang = len(text) > 3
                s.schrift(7.5 if lang else 9, fett=not leise and not lang)
                s.stift("#888888" if leise else "#000000")
                s.text(self._x_arbeit(i), y, self.spalte_b, ZEILE, text, MITTE)
            y += ZEILE
        self._gitter(s, y0, y, len(mitglieder))
        return y

    def _fuss(self, s: Seite, y: float) -> None:
        """Notenspiegel je Arbeit, ausgerichtet an den Spalten der Tabelle."""
        stufen = ["15–13", "12–10", "9–7", "6–4", "3–1", "0"] if self.sek2 else [str(k) for k in range(1, 7)]
        worte = ["sehr gut", "gut", "befriedigend", "ausreichend", "mangelhaft", "ungenügend"]
        zeilen: list[tuple[str, list[str], bool]] = []
        gebuendelt = {a.id: Notenspiegel.aus(self._noten(a), sek2=False).anzahl for a in self.arbeiten}
        for k in range(1, 7):
            titel = (f"{stufen[k - 1]} Punkte ({worte[k - 1]})" if self.sek2
                     else f"Note {stufen[k - 1]} ({worte[k - 1]})")
            zeilen.append((titel, [str(gebuendelt[a.id][k]) for a in self.arbeiten], False))
        zeilen.append(("Noten insgesamt", [str(self.spiegel[a.id].gesamt) for a in self.arbeiten], True))
        if self.o.schnitt:
            zeilen.append(("Durchschnitt" + (" (Punkte)" if self.sek2 else ""),
                           [_z(self.spiegel[a.id].schnitt, 1 if self.sek2 else 2) for a in self.arbeiten], False))
        unter = "unter 5 Punkten" if self.sek2 else "schlechter als 4-"
        zeilen.append((f"Anzahl {unter}", [str(self._unter(a)) if self.spiegel[a.id].gesamt else ""
                                            for a in self.arbeiten], True))
        zeilen.append((f"Anteil {unter}", [f"{self.spiegel[a.id].anteil_unter_4:.0f} %" if self.spiegel[a.id].gesamt
                                           else "" for a in self.arbeiten], True))
        s.stift("#000000")
        s.schrift(10, fett=True)
        s.text(RAND, y, BREITE, 6, "Notenspiegel" + (f" (nur Klasse {self.klasse})" if self.klasse else ""), LINKS)
        y += 6.5
        y0 = y
        for r, (titel, werte, fett) in enumerate(zeilen):
            if r == 6:
                s.flaeche(RAND, y, self.breite, ZEILE, "#e9eef5")
            elif r % 2:
                s.flaeche(RAND, y, self.breite, ZEILE, "#f6f6f6")
            s.stift("#000000")
            s.schrift(8.5, fett=fett)
            s.text(RAND + 1.5, y, NR + self.name_b + KL - 2, ZEILE, titel, LINKS)
            s.schrift(8.5 if self.spalte_b >= 11 else 7 if self.spalte_b >= 8 else 6, fett=fett)
            for i, w in enumerate(werte):
                s.text(self._x_arbeit(i), y, self.spalte_b, ZEILE, w, MITTE)
            y += ZEILE
        s.stift("#555555", 0.15)
        s.kasten(RAND, y0, self.breite, y - y0)
        for i in range(len(self.arbeiten)):
            s.linie(self._x_arbeit(i), y0, self._x_arbeit(i), y)
        s.stift("#aaaaaa", 0.1)
        for i in range(1, len(zeilen)):
            s.linie(RAND, y0 + i * ZEILE, RAND + self.breite, y0 + i * ZEILE)
        s.stift("#555555", 0.3)
        s.linie(RAND, y0 + 6 * ZEILE, RAND + self.breite, y0 + 6 * ZEILE)

    def _noten(self, a: Arbeit) -> list:
        return [e.note for e in self.ar.ergebnisse(a.id)
                if e.note is not None and (self.klasse is None or e.mitglied.klasse == self.klasse)]

    def _unter(self, a: Arbeit) -> int:
        return sum(1 for n in self._noten(a) if (n.punkte < 5 if self.sek2 else n.stufe >= 5))

    def _legende(self, s: Seite) -> None:
        s.schrift(7)
        s.stift("#555555")
        s.text(RAND, RAND + HOEHE - 4, BREITE, 4,
               "* = Note ohne Punkte festgesetzt · n. s. = schreibt nach · befr. = befreit · — = nicht in der Gruppe"
               " · grau: zählt nicht für die Note", LINKS)
