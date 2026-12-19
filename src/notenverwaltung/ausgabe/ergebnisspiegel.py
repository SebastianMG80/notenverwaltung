"""Ergebnisspiegel einer Arbeit: das Formular „Ergebnisse der schriftlichen Arbeiten/Klausuren“ der Schule (A4 hoch).

Nachgebaut nach der Vorlage der Schule (Maße in mm aus der Vorlage gemessen), schwarz-weiß und mit nur einer Arbeit
je Blatt. Der Kopf (Schullogo, Name, Wappen) ist ein Bild, das die Lehrkraft unter „Datei → Angaben für Ausdrucke“
lädt; es liegt in der (verschlüsselten) Datenbank, nicht im Programm. Ohne Bild steht dort der Name der Schule.

Ausgefüllt wird:
- Fach: das Fach der Lerngruppe; Informatik heißt „WP Informatik“.
- Fachlehrer/-in: „Name auf Formularen“ (sonst „Lehrkraft“) aus den Angaben für Ausdrucke.
- Jahrgang/Klasse: alle Klassen, aus denen jemand an der Arbeit teilnimmt („9.1 / 9.2 / 9.3“).
- Kurs: Mathematik ab Jahrgang 7 das Kursniveau (E/G), Informatik „WP Inf“, Mathematik 5/6 leer.
- Unterrichtseinheit: das Thema der Arbeit. Termin: Datum der Arbeit.
- Laufende Nummer: Nummer unter den zählenden Arbeiten der Lerngruppe im Schuljahr (nach Datum).
- Mitgeschrieben haben: Anzahl der Noten. INFO/Fehlende: wer weder Punkte noch Note hat und nicht ausgetreten ist.
- Notenspiegel: Anzahl je Note 1–6, Durchschnitt, Defizite (Jahrgang 5–11: 5+ und schlechter, 12–13: 4- und schlechter).
"""

from __future__ import annotations

import base64
from dataclasses import dataclass, field
from datetime import date

from PySide6.QtCore import QByteArray, QRectF, Qt
from PySide6.QtGui import QImage

from notenverwaltung.ausgabe.klassen import klassen
from notenverwaltung.ausgabe.seite import Ausgabe, Seite
from notenverwaltung.modell.arbeiten import Arbeit, Arbeiten
from notenverwaltung.modell.noten import Note, Punkte

LINKS_OBEN = Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignTop
MITTE = Qt.AlignmentFlag.AlignCenter
RECHTS = Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter
LINKS = Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter
SCHRIFT = "Calibri"            # wie die Vorlage; Seite nimmt Carlito (gleiche Maße), wenn Calibri fehlt
PT = 25.4 / 72                 # 1 pt in mm

# ---- Maße der Vorlage (mm) -------------------------------------------------------------------------
KOPF = (12.70, 13.97, 184.57, 25.74)                 # x, y, Breite, Höhe des Kopfbilds
TITEL_Y = 125.53 * PT
L, M1, M2, M3, R = 12.62, 45.30, 119.55, 162.64, 197.19
ZEILEN = [52.75, 61.64, 70.44, 79.25, 88.05, 97.71, 106.51]
SPIEGEL_TITEL_Y = 315.01 * PT
SPIEGEL_Y = [119.63, 125.81, 132.08]
SPIEGEL_X = [12.62, 45.38, 62.15, 78.82, 95.59, 112.35, 129.12, 145.88, 162.64, 197.30]
FUSS_Y = (377.22 * PT, 391.86 * PT)
LINIE = 0.5 * PT


def _oben(y: float, pt: float) -> float:
    """Oberkante wie in der Vorlage: Dort zählt die Schrifthöhe ab der Versalhöhe, Qt setzt ab der Zeilenoberkante."""
    return y - 0.2 * pt * PT


def _z(wert: float, stellen: int = 2) -> str:
    return f"{wert:.{stellen}f}".replace(".", ",")


@dataclass
class Ergebnisspiegel_Daten:  # noqa: N801 – lesbarer Name
    fach: str
    fachlehrer: str
    klassen: str
    kurs: str
    unterrichtseinheit: str
    nummer: str
    termin: str
    mitgeschrieben: int
    fehlende: list[str] = field(default_factory=list)
    anzahl: dict[int, int] = field(default_factory=dict)     # Note 1–6 → Anzahl
    schnitt: float | None = None
    defizite: float | None = None                            # Prozent
    jahrgang: int = 5


def ist_informatik(fach: str) -> bool:
    return "informatik" in fach.casefold()


def ist_defizit(note: Note, jahrgang: int) -> bool:
    """Jahrgang 5–11: Note 5+ und schlechter; Jahrgang 12–13: 4- und schlechter (Oberstufe in Punkten)."""
    if isinstance(note, Punkte):
        return note.punkte <= (4 if jahrgang >= 12 else 3)
    return note.stufe >= (5 if jahrgang <= 11 else 4) and not (jahrgang >= 12 and note.stufe == 4 and note.tendenz >= 0)


def daten(ar: Arbeiten, arbeit: Arbeit, fachlehrer: str = "", heute: date | None = None) -> Ergebnisspiegel_Daten:
    heute = heute or date.today()
    g = ar.sd.lerngruppe(arbeit.lerngruppe_id)
    ergebnisse = ar.ergebnisse(arbeit.id)
    dabei = [e for e in ergebnisse if e.erwartet or e.note is not None]
    if ist_informatik(g.fach):
        fach, kurs = "WP Informatik", "WP Inf"
    elif g.fach.casefold().startswith("mathe"):
        fach, kurs = g.fach, (g.niveau if g.jahrgang >= 7 else "")
    else:
        fach, kurs = g.fach, (g.kursart if g.sek2 else g.niveau)
    zaehlende = sorted((a for a in ar.arbeiten(g.id) if a.zaehlt), key=lambda a: (a.datum, a.id))
    nummer = next((str(i) for i, a in enumerate(zaehlende, 1) if a.id == arbeit.id), "")
    noten = [e.note for e in dabei if e.note is not None]
    anzahl = {k: 0 for k in range(1, 7)}
    for n in noten:
        anzahl[n.stufe] += 1
    fehlende = [f"{e.mitglied.schueler.nachname}, {e.mitglied.schueler.vorname}" for e in dabei
                if e.summe is None and e.note is None and e.erwartet
                and (e.mitglied.ende is None or e.mitglied.ende > heute)]
    return Ergebnisspiegel_Daten(
        fach=fach, fachlehrer=fachlehrer, klassen=" / ".join(klassen(e.mitglied for e in dabei)), kurs=kurs or "",
        unterrichtseinheit=arbeit.thema, nummer=nummer, termin=f"{arbeit.datum:%d.%m.%Y}", mitgeschrieben=len(noten),
        fehlende=fehlende, anzahl=anzahl,
        schnitt=sum(k * v for k, v in anzahl.items()) / len(noten) if noten else None,
        defizite=sum(1 for n in noten if ist_defizit(n, g.jahrgang)) / len(noten) * 100 if noten else None,
        jahrgang=g.jahrgang)


def kopfbild_aus(verbindung) -> QImage | None:
    """Kopfbild aus der Datenbank (Meta „druck_kopfbild“, PNG als Base64) – oder None."""
    z = verbindung.execute("SELECT wert FROM meta WHERE schluessel = 'druck_kopfbild'").fetchone()
    if not z or not z[0]:
        return None
    bild = QImage.fromData(QByteArray(base64.b64decode(z[0])))
    return None if bild.isNull() else bild


def formularname_aus(verbindung) -> str:
    werte = dict(verbindung.execute("SELECT schluessel, wert FROM meta WHERE schluessel IN "
                                    "('druck_formularname', 'druck_lehrkraft')").fetchall())
    return werte.get("druck_formularname") or werte.get("druck_lehrkraft", "")


class Ergebnisspiegel(Ausgabe):
    quer = False

    def __init__(self, ar: Arbeiten, arbeit: Arbeit, heute: date | None = None) -> None:
        self.ar, self.arbeit = ar, arbeit
        self.d = daten(ar, arbeit, formularname_aus(ar.v), heute)
        self.kopfbild = kopfbild_aus(ar.v)
        z = ar.v.execute("SELECT wert FROM meta WHERE schluessel = 'druck_schule'").fetchone()
        self.schule = z[0] if z else ""
        g = ar.sd.lerngruppe(arbeit.lerngruppe_id)
        self.titel = f"Ergebnisspiegel {g.bezeichnung} – {arbeit.titel}"

    def seitenzahl(self) -> int:
        return 1

    # ---- Zeichnen ------------------------------------------------------------------------------------
    def zeichne_seite(self, s: Seite, nummer: int) -> None:
        s.schriftfamilie = SCHRIFT                 # immer wie die Vorlage, unabhängig von der Druckschrift
        s.stift("#000000", LINIE)
        self._kopf(s)
        s.schrift(14, fett=True)
        s.text(0, _oben(TITEL_Y, 14), 210, 14 * PT * 1.25, "Ergebnisse der schriftlichen Arbeiten/Klausuren",
               Qt.AlignmentFlag.AlignHCenter | Qt.AlignmentFlag.AlignTop)
        self._angaben(s)
        s.schrift(14, fett=True)
        s.text(0, _oben(SPIEGEL_TITEL_Y, 14), 210, 14 * PT * 1.25, "Notenspiegel",
               Qt.AlignmentFlag.AlignHCenter | Qt.AlignmentFlag.AlignTop)
        self._spiegel(s)
        s.schrift(12)
        s.text(36 * PT, _oben(FUSS_Y[0], 12), 6, 12 * PT * 1.25, "*", LINKS_OBEN)
        s.text(44.7 * PT, _oben(FUSS_Y[0], 12), 180, 12 * PT * 1.25,
               "In Klasse 5 – 11 prozentualer Anteil der Arbeiten mit der Note 5+ und schlechter,", LINKS_OBEN)
        s.text(44.1 * PT, _oben(FUSS_Y[1], 12), 180, 12 * PT * 1.25,
               "in Klasse 12 – 13 prozentualer Anteil der Arbeiten mit der Note 4- und schlechter.", LINKS_OBEN)

    def _kopf(self, s: Seite) -> None:
        x, y, b, h = KOPF
        if self.kopfbild is not None:
            ziel = s.rechteck(x, y, b, h)
            bild = self.kopfbild.scaled(int(ziel.width()), int(ziel.height()), Qt.AspectRatioMode.KeepAspectRatio,
                                        Qt.TransformationMode.SmoothTransformation)
            # zentriert in den Rahmen des Kopfes
            dx, dy = (ziel.width() - bild.width()) / 2, (ziel.height() - bild.height()) / 2
            s.p.drawImage(QRectF(ziel.x() + dx, ziel.y() + dy, bild.width(), bild.height()), bild)
        elif self.schule:
            s.schrift(20, fett=True)
            s.text(x, y, b, h, self.schule, MITTE, umbruch=True)

    def _zelle(self, s: Seite, x: float, y: float, b: float, h: float, text: str, pt: float = 11,
               zeilen_max: int = 2) -> None:
        """Wert in eine Zelle: links, oben wie die Beschriftungen; zu lange Texte werden kleiner (bis 7 pt)."""
        if not text:
            return
        while pt > 7:
            s.schrift(pt)
            if s.texthoehe_mm(b - 4, text) <= h - 1.2:
                break
            pt -= 0.5
        s.schrift(pt)
        s.text(x + 2, _oben(y + 0.92, pt), b - 4, h - 1.2, text, LINKS_OBEN, umbruch=True)

    def _angaben(self, s: Seite) -> None:
        d = self.d
        z = ZEILEN
        s.stift("#000000", LINIE)
        for yy in z:
            s.linie(L, yy, R, yy)
        for xx in (L, M1, R):
            s.linie(xx, z[0], xx, z[-1])
        for xx in (M2, M3):
            s.linie(xx, z[0], xx, z[4])
        links = [("Fach", d.fach), ("Fachlehrer/-in", d.fachlehrer), ("Unterrichtseinheit", d.unterrichtseinheit),
                 ("Termin der Arbeit", d.termin)]
        rechts = [("Jahrgang/Klasse", d.klassen), ("Kurs/Kursnummer", d.kurs),
                  ("Laufende Nummer der\nArbeit", d.nummer), ("Mitgeschrieben haben", str(d.mitgeschrieben))]
        for i, ((lt, lw), (rt, rw)) in enumerate(zip(links, rechts)):
            y, h = z[i], z[i + 1] - z[i]
            self._beschriftung(s, L, y, lt)
            self._beschriftung(s, M2, y, rt)
            self._zelle(s, M1, y, M2 - M1, h, lw)
            self._zelle(s, M3, y, R - M3, h, rw)
        self._beschriftung(s, L, z[4], "INFO/Fehlende\nSchüler/-innen")
        self._zelle(s, M1, z[4], R - M1, z[5] - z[4], "; ".join(d.fehlende))
        self._beschriftung(s, L, z[5], "Differenzierung")

    def _beschriftung(self, s: Seite, x: float, y: float, text: str) -> None:
        s.schrift(10, fett=True)
        for i, zeile in enumerate(text.split("\n")):
            s.text(x + 1.98, _oben(y + 0.92 + i * 12.24 * PT, 10), 60, 10 * PT * 1.3, zeile, LINKS_OBEN)

    def _spiegel(self, s: Seite) -> None:
        d = self.d
        ys, xs = SPIEGEL_Y, SPIEGEL_X
        s.stift("#000000", LINIE)
        for yy in ys:
            s.linie(xs[0], yy, xs[-1], yy)
        for xx in xs:
            s.linie(xx, ys[0], xx, ys[-1])
        h0, h1 = ys[1] - ys[0], ys[2] - ys[1]
        s.schrift(14, fett=True)
        s.text(xs[0] + 1.98, ys[0], 30, h0, "Note", LINKS)
        s.text(xs[0] + 1.98, ys[1], 30, h1, "Anzahl", LINKS)
        for i, k in enumerate(["1", "2", "3", "4", "5", "6", "ø"]):
            s.text(xs[1 + i], ys[0], xs[2 + i] - xs[1 + i], h0, k, MITTE)
        s.text(xs[8] + 1.98, ys[0], xs[9] - xs[8] - 2, h0, "Defizite *", LINKS)
        s.text(xs[8], ys[1], xs[9] - xs[8] - 1.6, h1, "%", RECHTS)
        s.schrift(12)
        if d.mitgeschrieben:
            for i in range(6):
                s.text(xs[1 + i], ys[1], xs[2 + i] - xs[1 + i], h1, str(d.anzahl[i + 1]), MITTE)
            s.text(xs[7], ys[1], xs[8] - xs[7], h1, _z(d.schnitt), MITTE)
            prozent = _z(d.defizite, 0 if abs(d.defizite - round(d.defizite)) < 0.05 else 1)
            s.text(xs[8], ys[1], xs[9] - xs[8] - 6.5, h1, prozent, RECHTS)
