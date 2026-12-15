"""Bewertungsraster für Referate, Projekte, Plakate usw.

Ein Raster hat Kriterien mit Gewicht und beschriebenen Stufen (je Stufe ein Text und Punkte, z. B. 0–3).
Bewertet wird in der Schnellerfassung: Eine Spalte der Art „Noten“ bekommt eine Kopie des Rasters (wie eine
Klassenarbeit eine Kopie des Notenschlüssels), je Person wird pro Kriterium eine Stufe gewählt.

Punkte = Σ Gewicht × Punkte der gewählten Stufe; Höchstpunkte = Σ Gewicht × beste Stufe.
Die Note ergibt sich über den Notenschlüssel des Rasters (Kopie des Standardschlüssels beim Anlegen der Spalte),
also genau wie bei einer Klassenarbeit. Sind noch nicht alle Kriterien bewertet, gibt es keine Note.
Die Lehrkraft kann die Note festsetzen (z. B. bei besonderen Umständen).

Die Note steht wie jede Note der Schnellerfassung in `beobachtung` und zählt dort mit dem Gewicht der Spalte –
Durchschnitt, Vorschlag für die mündliche Note und alle Ausdrucke funktionieren dadurch unverändert.
Die gewählten Stufen und der Kommentar stehen zusätzlich in `rasterbewertung`.
"""

from __future__ import annotations

import json
import sqlite3
from dataclasses import dataclass

from notenverwaltung.modell.noten import Note, Notenschluessel, Notensystem, zahl_text

MAX_KRITERIEN = 12
MAX_STUFEN = 6


class RasterFehler(ValueError):
    pass


@dataclass(frozen=True)
class Stufe:
    text: str
    punkte: float


@dataclass(frozen=True)
class Kriterium:
    titel: str
    gewicht: float
    stufen: tuple[Stufe, ...]

    @property
    def beste(self) -> float:
        return max(s.punkte for s in self.stufen)

    @property
    def hoechstpunkte(self) -> float:
        return self.gewicht * self.beste


@dataclass(frozen=True)
class Raster:
    kriterien: tuple[Kriterium, ...]
    schluessel: Notenschluessel | None = None     # None = Standardschlüssel des Notensystems
    name: str = ""

    # ---- Prüfen und Speichern
    def pruefe(self) -> None:
        if not self.kriterien:
            raise RasterFehler("Das Raster braucht mindestens ein Kriterium.")
        if len(self.kriterien) > MAX_KRITERIEN:
            raise RasterFehler(f"Höchstens {MAX_KRITERIEN} Kriterien.")
        titel = [k.titel.strip().lower() for k in self.kriterien]
        if any(not t for t in titel):
            raise RasterFehler("Jedes Kriterium braucht einen Namen.")
        if len(set(titel)) != len(titel):
            raise RasterFehler("Zwei Kriterien heißen gleich.")
        for k in self.kriterien:
            if not 0 < k.gewicht <= 10:
                raise RasterFehler(f"„{k.titel}“: Das Gewicht liegt zwischen 0,5 und 10.")
            if not 2 <= len(k.stufen) <= MAX_STUFEN:
                raise RasterFehler(f"„{k.titel}“: 2 bis {MAX_STUFEN} Stufen.")
            if any(s.punkte < 0 or s.punkte > 100 for s in k.stufen):
                raise RasterFehler(f"„{k.titel}“: Punkte zwischen 0 und 100.")
            if k.beste <= 0:
                raise RasterFehler(f"„{k.titel}“: Mindestens eine Stufe braucht Punkte.")
            punkte = [s.punkte for s in k.stufen]
            if len(set(punkte)) != len(punkte):
                raise RasterFehler(f"„{k.titel}“: Zwei Stufen haben dieselbe Punktzahl.")

    def als_daten(self) -> dict:
        d = {"kriterien": [{"titel": k.titel, "gewicht": k.gewicht,
                            "stufen": [{"text": s.text, "punkte": s.punkte} for s in k.stufen]}
                           for k in self.kriterien]}
        if self.schluessel is not None:
            d["schluessel"] = json.loads(self.schluessel.als_json())
        if self.name:
            d["name"] = self.name
        return d

    def als_json(self) -> str:
        return json.dumps(self.als_daten(), ensure_ascii=False, separators=(",", ":"))

    @staticmethod
    def aus_daten(d: dict) -> "Raster":
        try:
            kriterien = tuple(
                Kriterium(str(k["titel"]).strip(), float(k.get("gewicht", 1)),
                          tuple(sorted((Stufe(str(s.get("text", "")).strip(), float(s["punkte"])) for s in k["stufen"]),
                                       key=lambda s: s.punkte)))
                for k in d["kriterien"])
            schluessel = (Notenschluessel.aus_liste(d["schluessel"]["stufen"], d["schluessel"].get("raster", 1.0))
                          if d.get("schluessel") else None)
        except (KeyError, TypeError, ValueError) as e:
            raise RasterFehler(f"Das Bewertungsraster ist beschädigt ({e}).") from None
        r = Raster(kriterien, schluessel, str(d.get("name", "")))
        r.pruefe()
        return r

    @staticmethod
    def aus_json(text: str) -> "Raster":
        try:
            return Raster.aus_daten(json.loads(text))
        except json.JSONDecodeError:
            raise RasterFehler("Das Bewertungsraster ist beschädigt.") from None

    def mit_schluessel(self, schluessel: Notenschluessel, name: str | None = None) -> "Raster":
        return Raster(self.kriterien, schluessel, self.name if name is None else name)

    # ---- Rechnen
    @property
    def hoechstpunkte(self) -> float:
        return sum(k.hoechstpunkte for k in self.kriterien)

    def pruefe_wahl(self, wahl: list[int | None]) -> list[int | None]:
        """Wahl = je Kriterium der Index der Stufe (0 = schlechteste) oder None. Passt die Länge an."""
        wahl = list(wahl)[: len(self.kriterien)] + [None] * max(0, len(self.kriterien) - len(wahl))
        for k, w in zip(self.kriterien, wahl):
            if w is not None and not 0 <= w < len(k.stufen):
                raise RasterFehler(f"„{k.titel}“: Diese Stufe gibt es nicht.")
        return wahl

    def punkte(self, wahl: list[int | None]) -> float | None:
        """Erreichte Punkte – None, solange nicht alle Kriterien bewertet sind."""
        wahl = self.pruefe_wahl(wahl)
        if any(w is None for w in wahl):
            return None
        return sum(k.gewicht * k.stufen[w].punkte for k, w in zip(self.kriterien, wahl))

    def teilpunkte(self, wahl: list[int | None]) -> tuple[float, float]:
        """(erreicht, möglich) nur über die schon bewerteten Kriterien – für die Anzeige im Dialog."""
        wahl = self.pruefe_wahl(wahl)
        erreicht = sum(k.gewicht * k.stufen[w].punkte for k, w in zip(self.kriterien, wahl) if w is not None)
        moeglich = sum(k.hoechstpunkte for k, w in zip(self.kriterien, wahl) if w is not None)
        return erreicht, moeglich

    def schluessel_fuer(self, system: Notensystem) -> Notenschluessel:
        if self.schluessel is not None and self.schluessel.system == system.name:
            return self.schluessel
        return system.standard_schluessel()

    def note(self, wahl: list[int | None], system: Notensystem) -> Note | None:
        p = self.punkte(wahl)
        if p is None:
            return None
        return self.schluessel_fuer(system).note(p, self.hoechstpunkte)

    def beschreibung(self) -> str:
        teile = [f"{k.titel}" + (f" ×{zahl_text(k.gewicht)}" if k.gewicht != 1 else "") for k in self.kriterien]
        return ", ".join(teile) + f" · {zahl_text(self.hoechstpunkte)} Punkte"


# ---- Mitgelieferte Vorlagen (Vorschläge; in Bearbeiten → Bewertungsraster änderbar) --------------------------
# Gehört zur Umstellung auf Format 14 (schema.py) und wird deshalb nicht mehr verändert. Neue Vorschläge kämen
# mit einer eigenen Migration dazu.

def _k(titel: str, gewicht: float, *texte: str) -> dict:
    return {"titel": titel, "gewicht": gewicht, "stufen": [{"text": t, "punkte": i} for i, t in enumerate(texte)]}


STANDARD_VORLAGEN: list[tuple[str, dict]] = [
    ("Referat / Präsentation", {"kriterien": [
        _k("Inhalt", 2, "fehlt weitgehend oder ist fehlerhaft", "lückenhaft, einige Fehler",
           "weitgehend vollständig und richtig", "vollständig, richtig und gut ausgewählt"),
        _k("Aufbau", 1, "keine Gliederung erkennbar", "Gliederung nur teilweise erkennbar", "klar gegliedert",
           "klar gegliedert mit Einleitung, Hauptteil und Schluss"),
        _k("Vortrag", 1, "abgelesen, kaum verständlich", "überwiegend abgelesen", "weitgehend frei und verständlich",
           "frei, lebendig, mit Blickkontakt"),
        _k("Medien", 1, "keine oder ungeeignete Medien", "überladen oder schwer lesbar", "unterstützen den Vortrag",
           "übersichtlich und gezielt eingesetzt"),
        _k("Fragen beantworten", 1, "keine Antworten möglich", "Antworten unsicher", "überwiegend sicher",
           "sicher und fachlich richtig"),
        _k("Zeit", 0.5, "deutlich verfehlt", "klar über- oder unterschritten", "knapp verfehlt", "eingehalten"),
    ]}),
    ("Projekt (Gruppenarbeit)", {"kriterien": [
        _k("Ergebnis", 2, "unvollständig, wesentliche Teile fehlen", "in Teilen gelungen", "weitgehend gelungen",
           "vollständig und überzeugend"),
        _k("Planung und Arbeitsweise", 1, "ohne erkennbare Planung", "Planung lückenhaft", "geplant und meist zielstrebig",
           "gut geplant, zielstrebig und selbstständig"),
        _k("Zusammenarbeit", 1, "kaum beteiligt", "wenig verlässlich", "zuverlässig und hilfsbereit",
           "bringt die Gruppe voran"),
        _k("Eigener Anteil", 1, "kaum erkennbar", "gering", "angemessen", "groß und gut erkennbar"),
        _k("Präsentation des Ergebnisses", 1, "nicht verständlich", "teilweise verständlich", "verständlich",
           "klar und anschaulich"),
    ]}),
    ("Plakat / Lernprodukt", {"kriterien": [
        _k("Inhalt", 2, "fehlerhaft oder sehr lückenhaft", "lückenhaft", "weitgehend vollständig und richtig",
           "vollständig, richtig, auf das Wesentliche beschränkt"),
        _k("Gestaltung", 1, "unübersichtlich, schwer lesbar", "teilweise übersichtlich", "übersichtlich",
           "übersichtlich, ansprechend, Bilder passend"),
        _k("Fachsprache", 1, "kaum Fachbegriffe", "Fachbegriffe teilweise falsch", "Fachbegriffe meist richtig",
           "Fachbegriffe sicher und richtig"),
        _k("Quellen", 0.5, "keine Angaben", "unvollständig", "weitgehend angegeben", "vollständig angegeben"),
    ]}),
    ("Programmierprojekt (Informatik)", {"kriterien": [
        _k("Funktion", 2, "Programm läuft nicht", "läuft mit größeren Fehlern", "läuft mit kleinen Fehlern",
           "erfüllt alle Anforderungen"),
        _k("Aufbau des Programms", 1, "unstrukturiert", "teilweise strukturiert", "sinnvoll gegliedert",
           "klar gegliedert, ohne Wiederholungen"),
        _k("Namen und Kommentare", 1, "unverständlich, keine Kommentare", "teilweise verständlich",
           "meist sprechende Namen, wichtige Stellen kommentiert", "durchgehend verständlich"),
        _k("Testen und Fehlersuche", 1, "nicht getestet", "wenig getestet", "wichtige Fälle getestet",
           "gründlich getestet, Fehler selbst gefunden"),
        _k("Erklären des Programms", 1, "kann es nicht erklären", "erklärt es lückenhaft", "erklärt es weitgehend",
           "erklärt es sicher und vollständig"),
    ]}),
]


@dataclass(frozen=True)
class Vorlage:
    id: int
    name: str
    raster: Raster


@dataclass(frozen=True)
class Bewertung:
    """Bewertung einer Person in einer Rasterspalte."""

    wahl: tuple[int | None, ...]
    kommentar: str = ""
    note_manuell: Note | None = None
    note_berechnet: Note | None = None

    @property
    def note(self) -> Note | None:
        return self.note_manuell or self.note_berechnet

    @property
    def vollstaendig(self) -> bool:
        return all(w is not None for w in self.wahl)

    @property
    def bewertet(self) -> int:
        return sum(w is not None for w in self.wahl)


def vorlagen_sql() -> str:
    """SQL, das die mitgelieferten Vorlagen anlegt (für die Umstellung auf Format 14)."""
    zeilen = []
    for i, (name, d) in enumerate(STANDARD_VORLAGEN):
        daten = json.dumps(d, ensure_ascii=False, separators=(",", ":")).replace("'", "''")
        zeilen.append(f"INSERT INTO raster_vorlage (name, daten, position) VALUES ('{name}', '{daten}', {i});")
    return "\n".join(zeilen)


class Vorlagen:
    """Raster-Vorlagen der Datenbank (Format 14 legt die mitgelieferten Vorschläge an)."""

    def __init__(self, verbindung: sqlite3.Connection) -> None:
        self.v = verbindung

    def alle(self) -> list[Vorlage]:
        erg = []
        for vid, name, daten in self.v.execute("SELECT id, name, daten FROM raster_vorlage ORDER BY position, name"):
            try:
                erg.append(Vorlage(vid, name, Raster.aus_json(daten)))
            except RasterFehler:
                continue
        return erg

    def hole(self, vorlage_id: int) -> Vorlage:
        v = next((x for x in self.alle() if x.id == vorlage_id), None)
        if v is None:
            raise RasterFehler("Diese Vorlage gibt es nicht mehr.")
        return v

    def speichere(self, vorlage_id: int | None, name: str, raster: Raster) -> int:
        name = " ".join(name.split())
        if not name:
            raise RasterFehler("Bitte einen Namen für die Vorlage angeben.")
        if len(name) > 60:
            raise RasterFehler("Der Name ist höchstens 60 Zeichen lang.")
        raster.pruefe()
        daten = Raster(raster.kriterien, None).als_json()     # Vorlagen ohne Notenschlüssel
        doppelt = self.v.execute("SELECT id FROM raster_vorlage WHERE name = ? AND id IS NOT ?",
                                 (name, vorlage_id)).fetchone()
        if doppelt:
            raise RasterFehler(f"Eine Vorlage „{name}“ gibt es schon.")
        with self.v:
            if vorlage_id is None:
                pos = self.v.execute("SELECT COALESCE(MAX(position), -1) + 1 FROM raster_vorlage").fetchone()[0]
                c = self.v.execute("INSERT INTO raster_vorlage (name, daten, position) VALUES (?, ?, ?)",
                                   (name, daten, pos))
                return c.lastrowid
            self.v.execute("UPDATE raster_vorlage SET name = ?, daten = ? WHERE id = ?", (name, daten, vorlage_id))
            return vorlage_id

    def loesche(self, vorlage_id: int) -> None:
        with self.v:
            self.v.execute("DELETE FROM raster_vorlage WHERE id = ?", (vorlage_id,))
