"""Noten aus der Lernwerkstatt einlesen (Format `lernwerkstatt-noten-1`, erzeugt vom lokalen Bewertungsprogramm).

Jeder Eintrag der Datei (eine SoMi-Note für einen Zeitraum oder feiner je Reihe, Abschnitt, Aufgabe) wird eine
Notenspalte der Schnellerfassung. Die Prozente rechnet der Standard-Notenschlüssel der Lerngruppe (Sek I / Sek II) um.

Gedächtnis (Format 15), damit regelmäßiges Einlesen nichts doppelt anlegt:
- `lw_spalte`: Schlüssel des Eintrags → Spalte. Beim nächsten Einlesen wird dieselbe Spalte aktualisiert.
- `lw_person`: Code → Schüler:in (einmal zugeordnet, danach automatisch).
- `lw_wert`: zuletzt eingelesene Note. Wurde die Note in der Spalte seitdem von Hand geändert, bleibt sie stehen
  (und wird gemeldet) – eingelesen wird nur, was die Lehrkraft nicht selbst angefasst hat.
Wird eine Spalte gelöscht, vergisst das Programm sie (ON DELETE CASCADE) und legt sie beim nächsten Mal neu an.
"""

from __future__ import annotations

import json
import re
import sqlite3
import unicodedata
from dataclasses import dataclass, field
from datetime import date

from notenverwaltung.modell.arbeiten import Arbeiten
from notenverwaltung.modell.noten import Note
from notenverwaltung.modell.stunden import Stunden

FORMAT = "lernwerkstatt-noten-1"
MAX_LAENGE = 5_000_000


class LwFehler(ValueError):
    pass


@dataclass(frozen=True)
class LwErgebnis:
    code: str
    name: str
    prozent: float
    punkte: float = 0.0
    max: float = 0.0
    offen: int = 0
    note: str = ""      # feste Note (Bewertungsbogen der Lernwerkstatt, z. B. „2-“); gilt in Sek-I-Gruppen statt der Prozente


@dataclass(frozen=True)
class LwEintrag:
    schluessel: str
    bezeichnung: str
    titel: str
    datum: date
    gewicht: float
    zusatz: bool
    ergebnisse: tuple[LwErgebnis, ...]


@dataclass(frozen=True)
class LwDatei:
    seite: str
    gruppe: str
    eintraege: tuple[LwEintrag, ...]

    @property
    def personen(self) -> list[tuple[str, str]]:
        """(Code, Name) aller Personen der Datei, nach Name sortiert."""
        d: dict[str, str] = {}
        for e in self.eintraege:
            for r in e.ergebnisse:
                if r.name or r.code not in d:
                    d[r.code] = r.name
        return sorted(d.items(), key=lambda x: (x[1] == "", x[1].casefold(), x[0]))


def normal_code(code: str) -> str:
    return re.sub(r"[^A-Z0-9]", "", str(code).upper())


def lies_datei(text: str) -> LwDatei:
    if len(text) > MAX_LAENGE:
        raise LwFehler("Die Datei ist zu groß.")
    try:
        d = json.loads(text)
    except json.JSONDecodeError as e:
        raise LwFehler("Die Datei ist kein JSON.") from e
    if not isinstance(d, dict) or d.get("format") != FORMAT:
        raise LwFehler("Das ist keine Noten-Datei der Lernwerkstatt.")
    eintraege = []
    try:
        for e in d.get("eintraege", []):
            erg = []
            for r in e.get("ergebnisse", []):
                if r.get("prozent") is None:
                    continue
                p = float(r["prozent"])
                if not 0 <= p <= 100:
                    raise LwFehler(f"Ungültiger Prozentwert {p}.")
                note = str(r.get("note") or "").strip()
                if note:
                    try:
                        Note.lies(note)
                    except (ValueError, KeyError):
                        raise LwFehler(f"Ungültige Note „{note}“.")
                erg.append(LwErgebnis(normal_code(r["code"]), str(r.get("name") or "").strip(), p, float(r.get("punkte", 0)),
                                      float(r.get("max", 0)), int(r.get("offen", 0)), note))
            bez = " ".join(str(e.get("bezeichnung", "LW")).split())[:20]
            gewicht = float(e.get("gewicht", 1) or 1)
            if not 0 < gewicht <= 10:
                raise LwFehler("Das Gewicht liegt zwischen 0,5 und 10.")
            eintraege.append(LwEintrag(str(e["schluessel"]), bez, str(e.get("titel", bez)), date.fromisoformat(e["datum"]),
                                       gewicht, bool(e.get("zusatz")), tuple(erg)))
    except (KeyError, TypeError, ValueError) as ex:
        if isinstance(ex, LwFehler):
            raise
        raise LwFehler(f"Die Datei ist unvollständig ({ex}).") from ex
    if not eintraege:
        raise LwFehler("Die Datei enthält keine Einträge.")
    q = d.get("quelle") or {}
    return LwDatei(str(q.get("seite", "Lernwerkstatt")), str(q.get("gruppe", "")), tuple(eintraege))


# ---- Personen zuordnen ---------------------------------------------------------------------------
_ERSATZ = str.maketrans({"ä": "ae", "ö": "oe", "ü": "ue", "ß": "ss", "-": " ", ",": " ", "é": "e", "è": "e"})


def _woerter(s: str) -> list[tuple[str, bool]]:
    """Wörter eines Namens (klein, ä → ae), je mit „abgekürzt“ (endet auf Punkt: „M.“, „Mü.“)."""
    aus = []
    for w in unicodedata.normalize("NFC", s).casefold().translate(_ERSATZ).split():
        kurz = w.endswith(".")
        w = w.strip(".'")
        if w:
            aus.append((w, kurz))
    return aus


def passt(name: str, mitglied) -> int:
    """0 = passt nicht; 3 = alle Wörter gleich (sicher); 2 = alle Wörter passen, mit Abkürzungen („Lena M.“)."""
    nw = _woerter(name)
    mw = [w for w, _ in _woerter(f"{mitglied.schueler.vorname} {mitglied.schueler.nachname}")]
    if not nw or not mw:
        return 0
    gleich = True
    for w, kurz in nw:
        if w in mw:
            continue
        gleich = False
        if not any(m.startswith(w) for m in mw) or (not kurz and len(w) < 3):
            return 0
    return 3 if gleich and len(nw) >= 2 else 2


def schlage_vor(personen: list[tuple[str, str]], mitglieder: list, gemerkt: dict[str, int]) -> list[tuple[str, str, object, str]]:
    """Je (Code, Name) → (Code, Name, Mitglied oder None, Art): „gemerkt“, „sicher“, „vorschlag“ oder „offen“.
    Vorgeschlagen wird nur bei eindeutigem Treffer; ein Mitglied höchstens einmal."""
    nach_id = {m.schueler.id: m for m in mitglieder}
    vergeben = {sid for c, sid in gemerkt.items() if sid in nach_id and c in {p[0] for p in personen}}
    aus = []
    for code, name in personen:
        if code in gemerkt and gemerkt[code] in nach_id:
            aus.append((code, name, nach_id[gemerkt[code]], "gemerkt"))
            continue
        werte = [(passt(name, m), m) for m in mitglieder if m.schueler.id not in vergeben] if name else []
        beste = max((w for w, _ in werte), default=0)
        kandidaten = [m for w, m in werte if w == beste and w > 0]
        if len(kandidaten) == 1:
            aus.append((code, name, kandidaten[0], "sicher" if beste == 3 else "vorschlag"))
            vergeben.add(kandidaten[0].schueler.id)
        else:
            aus.append((code, name, None, "offen"))
    return aus


# ---- Einlesen ------------------------------------------------------------------------------------
@dataclass
class Bericht:
    neue_spalten: int = 0
    geaenderte_spalten: int = 0
    neu: int = 0
    aktualisiert: int = 0
    gleich: int = 0
    von_hand: list[str] = field(default_factory=list)       # „Name: Spalte“ – Note wurde von Hand geändert, bleibt
    ohne_person: int = 0

    def text(self) -> str:
        teile = [f"{self.neue_spalten} neue Spalten" if self.neue_spalten else "",
                 f"{self.geaenderte_spalten} Spalten aktualisiert" if self.geaenderte_spalten else "",
                 f"{self.neu} Noten neu", f"{self.aktualisiert} geändert" if self.aktualisiert else "",
                 f"{self.gleich} unverändert" if self.gleich else ""]
        t = ", ".join(x for x in teile if x) + "."
        if self.von_hand:
            t += f" {len(self.von_hand)} von Hand geänderte Noten bleiben stehen: " + "; ".join(self.von_hand[:8]) + (
                " …" if len(self.von_hand) > 8 else "")
        if self.ohne_person:
            t += f" {self.ohne_person} Ergebnisse ohne zugeordnete Person wurden übersprungen."
        return t


class Lernwerkstatt:
    def __init__(self, verbindung: sqlite3.Connection) -> None:
        self.v = verbindung
        self.st = Stunden(verbindung)

    def gemerkte_personen(self, lerngruppe_id: int) -> dict[str, int]:
        return {c: s for c, s in self.v.execute("SELECT code, schueler_id FROM lw_person WHERE lerngruppe_id = ?", (lerngruppe_id,))}

    def bekannte_spalten(self, lerngruppe_id: int) -> dict[str, int]:
        return {k: e for k, e in self.v.execute("SELECT schluessel, erfassung_id FROM lw_spalte WHERE lerngruppe_id = ?", (lerngruppe_id,))}

    def _note(self, lerngruppe_id: int, prozent: float, fest: str = "") -> Note:
        system = self.v.execute("SELECT notensystem FROM lerngruppe WHERE id = ?", (lerngruppe_id,)).fetchone()[0] or "sek1"
        if fest and system == "sek1":                 # Projektnote aus dem Bewertungsbogen: genau diese Note
            return Note.lies(fest)
        return Arbeiten(self.v).standard_schluessel(system).note(prozent, 100)

    def einlesen(self, lerngruppe_id: int, datei: LwDatei, zuordnung: dict[str, int]) -> Bericht:
        """`zuordnung`: Code → schueler_id (nur zugeordnete werden übernommen; die Zuordnung wird gemerkt)."""
        b = Bericht()
        namen = {sid: n for sid, n in self.v.execute(
            "SELECT id, vorname || ' ' || nachname FROM schueler WHERE id IN (%s)" % ",".join("?" * len(zuordnung)),
            tuple(zuordnung.values()))} if zuordnung else {}
        with self.v:
            for code, sid in zuordnung.items():
                self.v.execute("INSERT INTO lw_person (lerngruppe_id, code, schueler_id) VALUES (?, ?, ?) "
                               "ON CONFLICT (lerngruppe_id, code) DO UPDATE SET schueler_id = excluded.schueler_id",
                               (lerngruppe_id, code, sid))
        bekannt = self.bekannte_spalten(lerngruppe_id)
        for e in datei.eintraege:
            sid_spalte = bekannt.get(e.schluessel)
            if sid_spalte is None:
                sp = self.st.lege_spalte_an(lerngruppe_id, e.datum, e.bezeichnung, e.gewicht, "note")
                with self.v:
                    self.v.execute("INSERT INTO lw_spalte (lerngruppe_id, schluessel, erfassung_id) VALUES (?, ?, ?)",
                                   (lerngruppe_id, e.schluessel, sp.id))
                b.neue_spalten += 1
            else:
                sp = self.st.spalte(sid_spalte)
                # Datum und Text folgen der Datei; Gewicht und Art bleiben, wie die Lehrkraft sie eingestellt hat
                if sp.datum != e.datum or sp.bezeichnung != e.bezeichnung:
                    sp = self.st.aendere_spalte(sp.id, e.datum, e.bezeichnung, sp.gewicht, sp.art)
                    b.geaenderte_spalten += 1
            eintraege = {s: beob for (s, sp_id), beob in self.st.eintraege(lerngruppe_id).items() if sp_id == sp.id}
            zuletzt = {s: n for s, n in self.v.execute("SELECT schueler_id, note FROM lw_wert WHERE erfassung_id = ?", (sp.id,))}
            for r in e.ergebnisse:
                schueler = zuordnung.get(r.code)
                if schueler is None:
                    b.ohne_person += 1
                    continue
                note = self._note(lerngruppe_id, r.prozent, r.note)
                jetzt = eintraege.get(schueler)
                if jetzt is not None and jetzt.note is not None and (schueler not in zuletzt or jetzt.note.speicher != zuletzt[schueler]):
                    if jetzt.note.speicher != note.speicher:
                        b.von_hand.append(f"{namen.get(schueler, '?')}: {e.bezeichnung}")
                    continue
                if jetzt is None:
                    b.neu += 1
                elif jetzt.note is not None and jetzt.note.speicher == note.speicher:
                    b.gleich += 1
                else:
                    b.aktualisiert += 1
                notiz = ("Bewertungsbogen der Lernwerkstatt" if r.note else
                         f"{r.prozent:g} % ({r.punkte:g}/{r.max:g} P.)".replace(".", ",") + (f", {r.offen} offen" if r.offen else ""))
                self.st.trage_ein(sp.id, schueler, note, notiz)
                with self.v:
                    self.v.execute("INSERT INTO lw_wert (erfassung_id, schueler_id, note, prozent) VALUES (?, ?, ?, ?) "
                                   "ON CONFLICT (erfassung_id, schueler_id) DO UPDATE SET note = excluded.note, prozent = excluded.prozent",
                                   (sp.id, schueler, note.speicher, r.prozent))
        return b
