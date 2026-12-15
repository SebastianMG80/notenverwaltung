"""Schnellerfassung: kurze Bewertungen je Person in Spalten, sporadisch.

Eine Spalte hat ein Datum, auf Wunsch einen kurzen Text (z. B. „a1“ für die erste Aufgabe), ein Gewicht und eine
Art: ++ / + / o / – / –– (Werte ++ = 1, + = 2, o = 3, – = 4, –– = 5) oder echte Noten (Sek I 1–6 mit Tendenz,
Sek II Punkte 0–15). Am selben Tag sind mehrere Spalten möglich; „Stunde hinzufügen“ legt eine Spalte ohne Text an.

Der gewichtete Durchschnitt eines mündlichen Zeitraums ist nur ein Vorschlag für die mündliche Note. Gerechnet wird
auf der Skala 1 bis 5 der Symbole: Noten zählen mit ihrem Rechenwert (2- = 2,3), Punkte werden umgerechnet
(p → (17 − p) / 3). Vorschlag: Sek I nächste Note mit Tendenz; Sek II Punkte = 17 − 3 × Durchschnitt, also
1 → 14 P., 2 → 11 P., 3 → 8 P., 4 → 5 P., 5 → 2 P. Die Note setzt immer die Lehrkraft.
"""

from __future__ import annotations

import json
import sqlite3
from dataclasses import dataclass
from datetime import date

from notenverwaltung.modell.noten import Note, Notensystem, Punkte
from notenverwaltung.modell.raster import Bewertung, Raster, RasterFehler

SYMBOLE = {1: "++", 2: "+", 3: "o", 4: "–", 5: "––"}
_EINGABE = {"++": 1, "+": 2, "o": 3, "0": 3, "-": 4, "--": 5, "1": 1, "2": 2, "3": 3, "4": 4, "5": 5}
ARTEN = {"symbol": "++ bis ––", "note": "Noten"}
_GLEICH = object()          # aendere_spalte: Raster unverändert lassen
WOCHENTAGE = ("Mo", "Di", "Mi", "Do", "Fr", "Sa", "So")


class StundenFehler(ValueError):
    pass


def wert_aus_eingabe(text: str) -> int | None:
    """„++“, „+“, „o“, „-“, „--“ (auch – und 1–5) → 1…5; leer → None."""
    t = text.strip().lower().replace("–", "-").replace("−", "-").replace(" ", "")
    if not t:
        return None
    if t in _EINGABE:
        return _EINGABE[t]
    raise StundenFehler(f"„{text}“ verstehe ich nicht. Eingabe: ++  +  o  -  -- (oder 1 bis 5).")


def rechenwert(note: Note) -> float:
    """Note auf der Skala der Symbole (1 = ++ … 5 = ––): Sek I der Notenwert, Sek II (17 − Punkte) / 3."""
    if isinstance(note, Punkte):
        return (17 - note.punkte) / 3
    return note.wert


def _zahl(wert: float) -> str:
    return f"{wert:g}".replace(".", ",")


@dataclass(frozen=True)
class Spalte:
    id: int
    lerngruppe_id: int
    datum: date
    bezeichnung: str = ""
    gewicht: float = 1.0
    art: str = "symbol"
    raster: Raster | None = None       # Bewertungsraster (Spalte der Art „note“)

    @property
    def noten(self) -> bool:
        return self.art == "note"

    @property
    def ist_raster(self) -> bool:
        return self.raster is not None

    @property
    def kopf(self) -> str:
        """Zweizeilige Spaltenüberschrift: „a1 ×2“ / „Mi 03.09.“ bzw. „Mi“ / „03.09.“."""
        tag = f"{WOCHENTAGE[self.datum.weekday()]} {self.datum:%d.%m.}"
        oben = self.bezeichnung
        if self.gewicht != 1:
            oben = f"{oben} ×{_zahl(self.gewicht)}".strip()
        if self.noten and not self.bezeichnung:
            oben = f"{'Raster' if self.ist_raster else 'Note'} {oben}".strip()
        if not oben:
            return f"{WOCHENTAGE[self.datum.weekday()]}\n{self.datum:%d.%m.}"
        return f"{oben}\n{tag}"

    @property
    def beschreibung(self) -> str:
        art = f"Bewertungsraster „{self.raster.name}“" if self.ist_raster and self.raster.name else (
            "Bewertungsraster" if self.ist_raster else ARTEN[self.art])
        teile = [f"{self.bezeichnung} – " if self.bezeichnung else "", f"{self.datum:%d.%m.%Y}",
                 f" · {art}", f" · Gewicht {_zahl(self.gewicht)}" if self.gewicht != 1 else ""]
        return "".join(teile)


@dataclass(frozen=True)
class Beobachtung:
    spalte_id: int
    lerngruppe_id: int
    schueler_id: int
    datum: date
    wert: int | None = None          # Art „symbol“
    note: Note | None = None         # Art „note“
    notiz: str = ""
    gewicht: float = 1.0
    bezeichnung: str = ""

    @property
    def symbol(self) -> str:
        """Was in der Zelle steht: „++“ … „––“ oder die Note („2-“, „11P“)."""
        return SYMBOLE[self.wert] if self.wert is not None else self.note.kurz

    @property
    def rechen(self) -> float:
        return float(self.wert) if self.wert is not None else rechenwert(self.note)


@dataclass(frozen=True)
class Schnitt:
    wert: float | None               # gewichteter Durchschnitt auf der Skala 1 (++) bis 5 (––)
    anzahl: int
    verteilung: dict[int, int]       # nur Symbole
    noten: tuple[str, ...] = ()      # Noten aus Notenspalten, in zeitlicher Reihenfolge
    gewichtet: bool = False

    def text(self) -> str:
        if self.wert is None:
            return "keine Einträge"
        teile = ", ".join(f"{SYMBOLE[w]} {n}×" for w, n in sorted(self.verteilung.items()) if n)
        if self.noten:
            teile = "; ".join(t for t in (teile, "Noten " + ", ".join(self.noten)) if t)
        wort = ("Stunde" if self.anzahl == 1 else "Stunden") if not self.noten else (
            "Eintrag" if self.anzahl == 1 else "Einträgen")
        return (f"Ø {self.wert:.1f}".replace(".", ",") + f" aus {self.anzahl} {wort}"
                + (", gewichtet" if self.gewichtet else "") + f" ({teile})")


def vorschlag(schnitt: Schnitt, system: Notensystem) -> Note | None:
    if schnitt.wert is None:
        return None
    if system.sek2:
        return system.naechste(max(0.0, min(15.0, 17 - 3 * schnitt.wert)))
    return system.naechste(schnitt.wert)


def schnitt_aus(eintraege: list[Beobachtung]) -> Schnitt:
    """Gewichteter Durchschnitt einer Liste von Einträgen (Gewicht der Spalte)."""
    if not eintraege:
        return Schnitt(None, 0, {w: 0 for w in SYMBOLE})
    eintraege = sorted(eintraege, key=lambda b: (b.datum, b.spalte_id))
    summe = sum(b.gewicht * b.rechen for b in eintraege)
    gewichte = sum(b.gewicht for b in eintraege)
    werte = [b.wert for b in eintraege if b.wert is not None]
    return Schnitt(summe / gewichte, len(eintraege), {w: werte.count(w) for w in SYMBOLE},
                   tuple(b.note.kurz for b in eintraege if b.note is not None),
                   any(b.gewicht != 1 for b in eintraege))


class Stunden:
    def __init__(self, verbindung: sqlite3.Connection) -> None:
        self.v = verbindung

    # ---- Spalten ---------------------------------------------------------------------------------
    _FELDER = "id, lerngruppe_id, datum, bezeichnung, gewicht, art, raster"

    @staticmethod
    def _spalte(z) -> Spalte:
        raster = None
        if z[6]:
            try:
                raster = Raster.aus_json(z[6])
            except RasterFehler:
                raster = None
        return Spalte(z[0], z[1], date.fromisoformat(z[2]), z[3], z[4], z[5], raster)

    def spalten(self, lerngruppe_id: int) -> list[Spalte]:
        return [self._spalte(z) for z in self.v.execute(
            f"SELECT {self._FELDER} FROM erfassung WHERE lerngruppe_id = ? ORDER BY datum, id", (lerngruppe_id,))]

    def spalte(self, spalte_id: int) -> Spalte:
        z = self.v.execute(f"SELECT {self._FELDER} FROM erfassung WHERE id = ?", (spalte_id,)).fetchone()
        if z is None:
            raise StundenFehler("Diese Spalte gibt es nicht mehr.")
        return self._spalte(z)

    @staticmethod
    def _pruefe(bezeichnung: str, gewicht: float, art: str) -> str:
        bezeichnung = " ".join(bezeichnung.split())
        if len(bezeichnung) > 20:
            raise StundenFehler("Der Text einer Spalte ist höchstens 20 Zeichen lang (z. B. „a1“ oder „Referat“).")
        if not 0 < gewicht <= 10:
            raise StundenFehler("Das Gewicht liegt zwischen 0,5 und 10.")
        if art not in ARTEN:
            raise StundenFehler(f"Unbekannte Art: {art}")
        return bezeichnung

    @staticmethod
    def _raster_json(raster: Raster | None) -> str | None:
        if raster is None:
            return None
        try:
            raster.pruefe()
        except RasterFehler as e:
            raise StundenFehler(str(e)) from None
        return raster.als_json()

    def lege_spalte_an(self, lerngruppe_id: int, datum: date, bezeichnung: str = "", gewicht: float = 1.0,
                       art: str = "symbol", raster: Raster | None = None) -> Spalte:
        """Neue Spalte. Mit `raster` wird sie eine Spalte für das Bewertungsraster (Art „note“)."""
        if raster is not None:
            art = "note"
        bezeichnung = self._pruefe(bezeichnung, gewicht, art)
        with self.v:
            c = self.v.execute("INSERT INTO erfassung (lerngruppe_id, datum, bezeichnung, gewicht, art, raster) "
                               "VALUES (?, ?, ?, ?, ?, ?)", (lerngruppe_id, datum.isoformat(), bezeichnung, gewicht,
                                                             art, self._raster_json(raster)))
        return self.spalte(c.lastrowid)

    def aendere_spalte(self, spalte_id: int, datum: date, bezeichnung: str, gewicht: float, art: str,
                       raster=_GLEICH) -> Spalte:
        alt = self.spalte(spalte_id)
        if raster is _GLEICH:
            raster = alt.raster if art == "note" else None
        if raster is not None:
            art = "note"
        bezeichnung = self._pruefe(bezeichnung, gewicht, art)
        belegt = self.anzahl(spalte_id) or self.v.execute(
            "SELECT COUNT(*) FROM rasterbewertung WHERE erfassung_id = ?", (spalte_id,)).fetchone()[0]
        if art != alt.art and belegt:
            raise StundenFehler("Die Art (++ bis –– oder Noten) lässt sich nur bei einer leeren Spalte ändern.")
        if (raster is None) != (alt.raster is None) and belegt:
            raise StundenFehler("Ob die Spalte ein Bewertungsraster hat, lässt sich nur bei einer leeren Spalte ändern.")
        if raster is not None and alt.raster is not None and belegt and raster.als_json() != alt.raster.als_json():
            raise StundenFehler("Das Raster lässt sich nur ändern, solange noch niemand bewertet ist.")
        with self.v:
            self.v.execute("UPDATE erfassung SET datum = ?, bezeichnung = ?, gewicht = ?, art = ?, raster = ? "
                           "WHERE id = ?", (datum.isoformat(), bezeichnung, gewicht, art, self._raster_json(raster),
                                            spalte_id))
            if datum != alt.datum:
                self.v.execute("UPDATE beobachtung SET datum = ? WHERE erfassung_id = ?",
                               (datum.isoformat(), spalte_id))
        return self.spalte(spalte_id)

    def loesche_spalte(self, spalte_id: int) -> None:
        with self.v:
            self.v.execute("DELETE FROM erfassung WHERE id = ?", (spalte_id,))

    def anzahl(self, spalte_id: int) -> int:
        return self.v.execute("SELECT COUNT(*) FROM beobachtung WHERE erfassung_id = ?", (spalte_id,)).fetchone()[0]

    def tagesspalte(self, lerngruppe_id: int, datum: date, anlegen: bool = False) -> Spalte | None:
        """Die Spalte „Stunde an diesem Tag“: die erste ohne Text mit ++ bis ––, auf Wunsch neu angelegt."""
        z = self.v.execute(f"SELECT {self._FELDER} FROM erfassung "
                           "WHERE lerngruppe_id = ? AND datum = ? AND bezeichnung = '' AND art = 'symbol' "
                           "ORDER BY id LIMIT 1", (lerngruppe_id, datum.isoformat())).fetchone()
        if z is not None:
            return self._spalte(z)
        return self.lege_spalte_an(lerngruppe_id, datum) if anlegen else None

    # ---- Einträge --------------------------------------------------------------------------------
    def eintraege(self, lerngruppe_id: int) -> dict[tuple[int, int], Beobachtung]:
        """(Schüler-ID, Spalten-ID) → Eintrag."""
        erg = {}
        for z in self.v.execute(
                "SELECT b.erfassung_id, b.lerngruppe_id, b.schueler_id, e.datum, b.wert, b.note, b.notiz, e.gewicht, "
                "e.bezeichnung FROM beobachtung b JOIN erfassung e ON e.id = b.erfassung_id "
                "WHERE b.lerngruppe_id = ?", (lerngruppe_id,)):
            erg[(z[2], z[0])] = Beobachtung(z[0], z[1], z[2], date.fromisoformat(z[3]), z[4],
                                            Note.lies(z[5]) if z[5] else None, z[6], z[7], z[8])
        return erg

    def daten(self, lerngruppe_id: int) -> list[date]:
        return sorted({s.datum for s in self.spalten(lerngruppe_id)})

    def eingabe(self, spalte: Spalte, text: str, system: Notensystem) -> int | Note | None:
        """Text aus der Zelle → Wert passend zur Art der Spalte."""
        if not spalte.noten:
            return wert_aus_eingabe(text)
        try:
            return system.eingabe(text)
        except ValueError as e:
            raise StundenFehler(str(e)) from None

    def trage_ein(self, spalte_id: int, schueler_id: int, wert: int | Note | None, notiz: str | None = None) -> None:
        """Setzt den Eintrag einer Spalte (None löscht ihn samt Notiz). `notiz=None` lässt eine Notiz stehen."""
        s = self.spalte(spalte_id)
        if wert is None:
            with self.v:
                self.v.execute("DELETE FROM beobachtung WHERE erfassung_id = ? AND schueler_id = ?",
                               (spalte_id, schueler_id))
                self.v.execute("DELETE FROM rasterbewertung WHERE erfassung_id = ? AND schueler_id = ?",
                               (spalte_id, schueler_id))
            return
        if s.noten:
            if not isinstance(wert, Note):
                raise StundenFehler("In diese Spalte gehören Noten.")
            sek2 = self.v.execute("SELECT notensystem FROM lerngruppe WHERE id = ?",
                                  (s.lerngruppe_id,)).fetchone()[0] == "sek2"
            if isinstance(wert, Punkte) != sek2:
                raise StundenFehler("In der Oberstufe werden Punkte (0–15) vergeben, sonst Noten (1–6).")
            symbol, note = None, wert.speicher
        else:
            if isinstance(wert, Note) or wert not in SYMBOLE:
                raise StundenFehler("Bewertungen gehen von ++ (1) bis –– (5).")
            symbol, note = wert, None
        with self.v:
            self.v.execute(
                "INSERT INTO beobachtung (lerngruppe_id, schueler_id, datum, wert, notiz, erfassung_id, note) "
                "VALUES (?, ?, ?, ?, ?, ?, ?) ON CONFLICT (erfassung_id, schueler_id) DO UPDATE SET "
                "wert = excluded.wert, note = excluded.note" + (", notiz = excluded.notiz" if notiz is not None else ""),
                (s.lerngruppe_id, schueler_id, s.datum.isoformat(), symbol, (notiz or "").strip(), spalte_id, note))

    def setze_notiz_in(self, spalte_id: int, schueler_id: int, notiz: str) -> None:
        with self.v:
            c = self.v.execute("UPDATE beobachtung SET notiz = ? WHERE erfassung_id = ? AND schueler_id = ?",
                               (notiz.strip(), spalte_id, schueler_id))
        if c.rowcount == 0:
            raise StundenFehler("Erst eine Bewertung eintragen, dann eine Notiz.")

    # Tagesbezogen (Sitzplan, „Stunde an diesem Tag“)
    def setze(self, lerngruppe_id: int, schueler_id: int, datum: date, wert: int | None,
              notiz: str | None = None) -> None:
        """++ bis –– in der Stunde dieses Tages (Spalte ohne Text, wird bei Bedarf angelegt)."""
        if wert is not None and wert not in SYMBOLE:
            raise StundenFehler("Bewertungen gehen von ++ (1) bis –– (5).")
        s = self.tagesspalte(lerngruppe_id, datum, anlegen=wert is not None)
        if s is not None:
            self.trage_ein(s.id, schueler_id, wert, notiz)

    def setze_notiz(self, lerngruppe_id: int, schueler_id: int, datum: date, notiz: str) -> None:
        s = self.tagesspalte(lerngruppe_id, datum)
        if s is None:
            raise StundenFehler("Erst eine Bewertung eintragen, dann eine Notiz.")
        self.setze_notiz_in(s.id, schueler_id, notiz)

    def am_tag(self, lerngruppe_id: int, datum: date) -> dict[int, Beobachtung]:
        """Schüler-ID → Eintrag in der Stunde dieses Tages."""
        s = self.tagesspalte(lerngruppe_id, datum)
        if s is None:
            return {}
        return {sid: b for (sid, sp), b in self.eintraege(lerngruppe_id).items() if sp == s.id}

    # ---- Bewertungsraster ------------------------------------------------------------------------
    def _system(self, lerngruppe_id: int) -> Notensystem:
        return Notensystem.von(self.v.execute("SELECT notensystem FROM lerngruppe WHERE id = ?",
                                              (lerngruppe_id,)).fetchone()[0])

    def bewertungen(self, lerngruppe_id: int) -> dict[tuple[int, int], Bewertung]:
        """(Schüler-ID, Spalten-ID) → Bewertung im Raster (auch unvollständige)."""
        system = self._system(lerngruppe_id)
        spalten = {sp.id: sp for sp in self.spalten(lerngruppe_id) if sp.ist_raster}
        erg = {}
        for eid, sid, stufen, kommentar, manuell in self.v.execute(
                "SELECT r.erfassung_id, r.schueler_id, r.stufen, r.kommentar, r.note_manuell FROM rasterbewertung r "
                "JOIN erfassung e ON e.id = r.erfassung_id WHERE e.lerngruppe_id = ?", (lerngruppe_id,)):
            sp = spalten.get(eid)
            if sp is None:
                continue
            try:
                wahl = sp.raster.pruefe_wahl(json.loads(stufen))
            except (ValueError, RasterFehler):
                wahl = [None] * len(sp.raster.kriterien)
            erg[(sid, eid)] = Bewertung(tuple(wahl), kommentar, Note.lies(manuell) if manuell else None,
                                        sp.raster.note(wahl, system))
        return erg

    def bewertung(self, spalte_id: int, schueler_id: int) -> Bewertung | None:
        sp = self.spalte(spalte_id)
        return self.bewertungen(sp.lerngruppe_id).get((schueler_id, spalte_id))

    def bewerte(self, spalte_id: int, schueler_id: int, wahl: list[int | None], kommentar: str = "",
                note_manuell: Note | None = None) -> Bewertung | None:
        """Speichert die Bewertung einer Person im Raster und setzt die Note der Zelle (berechnet oder
        festgesetzt). Ganz leer (keine Stufe, kein Kommentar, keine Note) → Eintrag wird gelöscht."""
        sp = self.spalte(spalte_id)
        if not sp.ist_raster:
            raise StundenFehler("Diese Spalte hat kein Bewertungsraster.")
        system = self._system(sp.lerngruppe_id)
        try:
            wahl = sp.raster.pruefe_wahl(wahl)
        except RasterFehler as e:
            raise StundenFehler(str(e)) from None
        kommentar = kommentar.strip()
        if len(kommentar) > 2000:
            raise StundenFehler("Der Kommentar ist höchstens 2000 Zeichen lang.")
        if note_manuell is not None and isinstance(note_manuell, Punkte) != system.sek2:
            raise StundenFehler("In der Oberstufe werden Punkte (0–15) vergeben, sonst Noten (1–6).")
        if all(w is None for w in wahl) and not kommentar and note_manuell is None:
            self.trage_ein(spalte_id, schueler_id, None)
            return None
        berechnet = sp.raster.note(wahl, system)
        note = note_manuell or berechnet
        with self.v:
            self.v.execute(
                "INSERT INTO rasterbewertung (erfassung_id, schueler_id, stufen, kommentar, note_manuell) "
                "VALUES (?, ?, ?, ?, ?) ON CONFLICT (erfassung_id, schueler_id) DO UPDATE SET stufen = excluded.stufen, "
                "kommentar = excluded.kommentar, note_manuell = excluded.note_manuell",
                (spalte_id, schueler_id, json.dumps(wahl), kommentar,
                 note_manuell.speicher if note_manuell else None))
            if note is None:
                self.v.execute("DELETE FROM beobachtung WHERE erfassung_id = ? AND schueler_id = ?",
                               (spalte_id, schueler_id))
        if note is not None:
            self.trage_ein(spalte_id, schueler_id, note)
        return Bewertung(tuple(wahl), kommentar, note_manuell, berechnet)

    # ---- Auswertung ------------------------------------------------------------------------------
    def schnitt(self, lerngruppe_id: int, schueler_id: int, von: date, bis: date,
                eintraege: dict[tuple[int, int], Beobachtung] | None = None) -> Schnitt:
        eintraege = eintraege if eintraege is not None else self.eintraege(lerngruppe_id)
        return schnitt_aus([b for (sid, _), b in eintraege.items() if sid == schueler_id and von <= b.datum <= bis])
