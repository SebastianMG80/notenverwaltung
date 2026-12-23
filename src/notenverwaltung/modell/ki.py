"""KI-Paket: Prompt-Vorlage erzeugen und die Antwort einer KI (JSON) einlesen.

Das Programm selbst nimmt keinen Kontakt zu einer KI auf (offline!). Die Lehrkraft kopiert die Vorlage
zusammen mit ihrer Arbeit in ein KI-Werkzeug ihrer Wahl und fügt die Antwort hier wieder ein.
Die Vorlage enthält keine Schülerdaten.

Format 2 (`notenverwaltung-arbeit-2`) kommt nicht von einer KI, sondern vom lokalen Korrekturprogramm
„Kursarbeit-digital“: zusätzlich Datum und Ergebnisse (Punkte je Person, Zuordnung über Nachname + Vorname).
Die Punkte stehen als Liste in der Reihenfolge der Aufgaben (null = leer) – Bezeichnungen wie „b“ kommen in einer
Arbeit mehrfach vor (1b, 2b …) und taugen nicht als Schlüssel.
"""

from __future__ import annotations

import json
import re
import unicodedata
from dataclasses import dataclass, field, replace
from datetime import date
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from notenverwaltung.modell.arbeiten import Arbeit, Arbeiten

FORMAT = "notenverwaltung-arbeit-1"
FORMAT_ERGEBNISSE = "notenverwaltung-arbeit-2"
MAX_LAENGE = 500_000


class KiFehler(ValueError):
    pass


@dataclass(frozen=True)
class KiAufgabe:
    bezeichnung: str
    punkte: float
    thema: str = ""
    erwartung: str = ""
    zusatz: bool = False          # freiwillige Zusatzaufgabe: zählt nicht zur Gesamtpunktzahl


@dataclass(frozen=True)
class KiErgebnis:
    """Punkte einer Person aus Kursarbeit-digital (Format 2)."""
    nachname: str
    vorname: str
    klasse: str = ""
    status: str = ""                                          # "" oder "fehlt"
    punkte: list[float | None] = field(default_factory=list)  # je Aufgabe in deren Reihenfolge; None = leer
    namenshinweis: str = ""                                   # z. B. Moodle-Name und Name in der Datei (zum Zuordnen)
    gruppe: str = ""                                          # Parallelarbeit: A, B … (Rückmeldebogen zeigt nur deren Horizont)

    @property
    def name(self) -> str:
        return ", ".join(x for x in (self.nachname, self.vorname) if x) or "?"


@dataclass(frozen=True)
class KiArbeit:
    titel: str
    thema: str
    aufgaben: list[KiAufgabe] = field(default_factory=list)
    musterloesung: str = ""
    datum: date | None = None
    ergebnisse: list[KiErgebnis] = field(default_factory=list)

    @property
    def hoechstpunkte(self) -> float:
        """Ohne Zusatzaufgaben."""
        return sum(a.punkte for a in self.aufgaben if not a.zusatz)

    @property
    def zusatzpunkte(self) -> float:
        return sum(a.punkte for a in self.aufgaben if a.zusatz)


BEISPIEL = {
    "format": FORMAT,
    "titel": "2. Klassenarbeit",
    "thema": "Lineare Funktionen",
    "aufgaben": [
        {"bezeichnung": "1", "punkte": 4, "thema": "Steigung aus zwei Punkten",
         "erwartung": "m = (y2 − y1)/(x2 − x1) korrekt angesetzt (2 P.), Ergebnis m = 2 (2 P.)"},
        {"bezeichnung": "2a", "punkte": 3, "thema": "Wertetabelle", "erwartung": "…"},
        {"bezeichnung": "b", "punkte": 3, "thema": "Graph zeichnen", "erwartung": "…"},
        {"bezeichnung": "Z", "punkte": 2, "thema": "Zusatzaufgabe: Schnittpunkt", "erwartung": "…", "zusatz": True},
    ],
    "musterloesung": "Aufgabe 1: …\nAufgabe 2a: …",
}


def prompt_vorlage(fach: str = "", jahrgang: int | None = None, hoechstpunkte: float | None = None,
                   mit_erstellung: bool = False) -> str:
    """Text zum Kopieren in ein KI-Werkzeug. Enthält keine personenbezogenen Daten."""
    rahmen = []
    if fach:
        rahmen.append(f"Fach: {fach}")
    if jahrgang:
        rahmen.append(f"Jahrgang: {jahrgang} (Sekundarstufe I, NRW)")
    if hoechstpunkte:
        rahmen.append(f"Gewünschte Gesamtpunktzahl: etwa {hoechstpunkte:g}")
    auftrag = (
        "Erstelle eine Klassenarbeit zu dem unten beschriebenen Thema." if mit_erstellung else
        "Unten steht eine Klassenarbeit. Bitte bewerte sie für die Korrektur."
    )
    return f"""{auftrag}

{chr(10).join(rahmen) if rahmen else ""}

Liefere:
1. eine Aufteilung in Aufgaben und Teilaufgaben mit einem Vorschlag zur Bepunktung (ganze oder halbe Punkte),
2. je Aufgabe ein kurzes Thema (höchstens 6 Wörter) und einen Erwartungshorizont (was für volle Punktzahl nötig ist,
   wofür es Teilpunkte gibt),
3. eine vollständige Musterlösung.

Teilaufgaben werden wie in einer Punkteliste bezeichnet: „3a“, dann „b“, „c“ (nicht „3b“).

Antworte ausschließlich mit einem JSON-Objekt in genau diesem Format (keine weiteren Erläuterungen):

{json.dumps(BEISPIEL, ensure_ascii=False, indent=2)}

Regeln: "punkte" ist eine Zahl; "format" bleibt genau "{FORMAT}"; Zeilenumbrüche in Texten als \\n.
"zusatz": true nur bei einer freiwilligen Zusatzaufgabe (ihre Punkte zählen nicht zur Gesamtpunktzahl), sonst weglassen.

--- Hier folgt die Arbeit bzw. die Beschreibung ---
""".replace("\n\n\n", "\n\n")


def _json_ausschnitt(text: str) -> str:
    """Holt das JSON-Objekt aus einer KI-Antwort, auch wenn es in ```json … ``` steht oder Text drumherum hat."""
    if len(text) > MAX_LAENGE:
        raise KiFehler("Die Antwort ist zu lang.")
    zaun = re.search(r"```(?:json)?\s*(\{.*?\})\s*```", text, re.DOTALL)
    if zaun:
        return zaun.group(1)
    start = text.find("{")
    if start < 0:
        raise KiFehler("In der Antwort wurde kein JSON-Objekt gefunden.")
    tiefe, im_text, maskiert = 0, False, False
    for i in range(start, len(text)):
        z = text[i]
        if im_text:
            if maskiert:
                maskiert = False
            elif z == "\\":
                maskiert = True
            elif z == '"':
                im_text = False
        elif z == '"':
            im_text = True
        elif z == "{":
            tiefe += 1
        elif z == "}":
            tiefe -= 1
            if tiefe == 0:
                return text[start:i + 1]
    raise KiFehler("Das JSON-Objekt in der Antwort ist unvollständig.")


def _zahl(wert, wo: str) -> float:
    if isinstance(wert, bool):
        raise KiFehler(f"{wo}: Punkte sind keine Zahl.")
    if isinstance(wert, (int, float)):
        z = float(wert)
    elif isinstance(wert, str):
        try:
            z = float(wert.strip().replace(",", "."))
        except ValueError:
            raise KiFehler(f"{wo}: „{wert}“ ist keine Punktzahl.") from None
    else:
        raise KiFehler(f"{wo}: Punkte fehlen.")
    if not 0 <= z <= 1000 or abs(z * 4 - round(z * 4)) > 1e-9:
        raise KiFehler(f"{wo}: {z:g} Punkte sind nicht zulässig (0–1000, Viertelschritte).")
    return z


def lies_antwort(text: str) -> KiArbeit:
    try:
        daten = json.loads(_json_ausschnitt(text))
    except json.JSONDecodeError as e:
        raise KiFehler(f"Die Antwort ist kein gültiges JSON (Zeile {e.lineno}, Spalte {e.colno}).") from None
    except RecursionError:
        raise KiFehler("Die Antwort ist zu tief verschachtelt.") from None
    if not isinstance(daten, dict):
        raise KiFehler("Die Antwort ist kein JSON-Objekt.")
    if daten.get("format") not in (FORMAT, FORMAT_ERGEBNISSE, None):
        raise KiFehler(f"Unbekanntes Format „{daten.get('format')}“.")
    aufgaben_roh = daten.get("aufgaben")
    if not isinstance(aufgaben_roh, list) or not aufgaben_roh:
        raise KiFehler("Die Antwort enthält keine Aufgaben.")
    if len(aufgaben_roh) > 200:
        raise KiFehler("Zu viele Aufgaben.")
    aufgaben = []
    for i, a in enumerate(aufgaben_roh, 1):
        if not isinstance(a, dict):
            raise KiFehler(f"Aufgabe {i} ist kein Objekt.")
        bez = str(a.get("bezeichnung", "")).strip()[:20]
        if not bez:
            raise KiFehler(f"Aufgabe {i} hat keine Bezeichnung.")
        zusatz = a.get("zusatz", False)
        if zusatz not in (True, False, None, 0, 1):
            raise KiFehler(f"Aufgabe {bez}: „zusatz“ muss true oder false sein.")
        aufgaben.append(KiAufgabe(bez, _zahl(a.get("punkte"), f"Aufgabe {bez}"),
                                  str(a.get("thema", "") or "").strip()[:200],
                                  str(a.get("erwartung", "") or "").strip()[:5000], bool(zusatz)))
    if all(a.zusatz for a in aufgaben):
        raise KiFehler("Mindestens eine Aufgabe muss zur Gesamtpunktzahl zählen (nicht alle sind Zusatzaufgaben).")
    datum = None
    if daten.get("datum"):
        try:
            datum = date.fromisoformat(str(daten["datum"]))
        except ValueError:
            raise KiFehler(f"„{daten['datum']}“ ist kein Datum (JJJJ-MM-TT).") from None
    return KiArbeit(str(daten.get("titel", "") or "").strip()[:100], str(daten.get("thema", "") or "").strip()[:200],
                    aufgaben, str(daten.get("musterloesung", "") or "").strip()[:100_000], datum,
                    _ergebnisse(daten.get("ergebnisse"), aufgaben))


def _ergebnisse(roh, aufgaben: list[KiAufgabe]) -> list[KiErgebnis]:
    if roh is None:
        return []
    if not isinstance(roh, list) or len(roh) > 500:
        raise KiFehler("„ergebnisse“ ist keine Liste (höchstens 500 Personen).")
    erg = []
    for i, e in enumerate(roh, 1):
        if not isinstance(e, dict):
            raise KiFehler(f"Ergebnis {i} ist kein Objekt.")
        nach, vor = str(e.get("nachname", "") or "").strip()[:100], str(e.get("vorname", "") or "").strip()[:100]
        status = str(e.get("status", "") or "")
        if status not in ("", "fehlt"):
            raise KiFehler(f"{nach}, {vor}: unbekannter Status „{status}“.")
        roh_p = e.get("punkte") or []
        if not isinstance(roh_p, list) or (roh_p and len(roh_p) != len(aufgaben)):
            raise KiFehler(f"{nach}, {vor}: „punkte“ muss eine Liste mit einem Wert je Aufgabe sein ({len(aufgaben)}).")
        punkte = []
        for a, wert in zip(aufgaben, roh_p):
            if wert is None:
                punkte.append(None)
                continue
            z = _zahl(wert, f"{nach}, {vor}, Aufgabe {a.bezeichnung}")
            if z > a.punkte:
                raise KiFehler(f"{nach}, {vor}: Aufgabe {a.bezeichnung} hat höchstens {a.punkte:g} Punkte.")
            punkte.append(z)
        if not nach and not vor:
            raise KiFehler(f"Ergebnis {i} hat keinen Namen.")
        gruppe = str(e.get("gruppe", "") or "").strip()
        if not re.fullmatch(r"[A-Za-z0-9]{0,10}", gruppe):
            raise KiFehler(f"{nach}, {vor}: ungültige Gruppe „{gruppe}“.")
        erg.append(KiErgebnis(nach, vor, str(e.get("klasse", "") or "").strip()[:20], status, punkte,
                              str(e.get("namenshinweis", "") or "").strip()[:300], gruppe))
    return erg


def _norm(s: str) -> str:
    return re.sub(r"\s+", " ", unicodedata.normalize("NFC", s).strip()).casefold()


def ordne_zu(ergebnisse: list[KiErgebnis], mitglieder: list) -> tuple[list[tuple[KiErgebnis, object]], list[KiErgebnis]]:
    """Ergebnisse den Mitgliedern der Lerngruppe zuordnen (Nachname + Vorname, Groß-/Kleinschreibung egal).
    Rückgabe: (zugeordnet [(ergebnis, mitglied)], nicht gefunden)."""
    nach_name: dict[str, list] = {}
    for m in mitglieder:
        nach_name.setdefault(_norm(m.schueler.nachname) + "|" + _norm(m.schueler.vorname), []).append(m)
    zu, fehlt = [], []
    for e in ergebnisse:
        treffer = nach_name.get(_norm(e.nachname) + "|" + _norm(e.vorname), [])
        if len(treffer) > 1 and e.klasse:
            treffer = [m for m in treffer if _norm(m.klasse) == _norm(e.klasse)] or treffer
        (zu.append((e, treffer[0])) if len(treffer) == 1 else fehlt.append(e))
    return zu, fehlt


# ---- Zuordnung mit Vorschlägen (Namen in der Datei weichen oft ab: nur ein Vorname, Nachname fehlt, Bindestrich …)
_ERSATZ = str.maketrans({"ä": "ae", "ö": "oe", "ü": "ue", "ß": "ss", "-": " ", ".": " ", "'": " ", "é": "e", "è": "e",
                         "ı": "i", "ş": "s", "ç": "c", "ğ": "g", "ł": "l", "ø": "oe", "å": "aa"})
_TEILCHEN = {"von", "van", "de", "der", "den", "zu", "da", "di", "el", "al", "ten", "ter", "vom", "zum"}


def _woerter(s: str) -> set[str]:
    return {w for w in unicodedata.normalize("NFC", s).casefold().translate(_ERSATZ).split() if w}


def _passt(e: KiErgebnis, m) -> int:
    """Wie gut passt ein Ergebnis zu einem Mitglied? 0 = gar nicht, höher = besser (nur für Vorschläge)."""
    en, ev = _woerter(e.nachname), _woerter(e.vorname)
    mn, mv = _woerter(m.schueler.nachname), _woerter(m.schueler.vorname)
    en_kern, mn_kern = en - _TEILCHEN, mn - _TEILCHEN
    nach_gleich = bool(en_kern) and (en_kern <= mn_kern or mn_kern <= en_kern)
    vor_passt = bool(ev) and (ev & mv or any(a.startswith(b) or b.startswith(a) for a in ev for b in mv if min(len(a), len(b)) >= 3))
    if nach_gleich and vor_passt:
        return 3
    if (en_kern & mv) and (ev & mn_kern):             # Vor- und Nachname vertauscht
        return 3
    if nach_gleich and not ev:                         # Vorname fehlt
        return 2
    if vor_passt and not en:                           # Nachname fehlt
        return 2
    if not en and ev and ev & mn_kern:                 # nur ein Name, und der ist der Nachname
        return 1
    return 0


def schlage_zuordnung_vor(ergebnisse: list[KiErgebnis], mitglieder: list) -> list[tuple[KiErgebnis, object, str]]:
    """Je Ergebnis (ergebnis, mitglied oder None, art) mit art „sicher“ (Name gleich), „vorschlag“ (eindeutig
    ähnlich – bitte prüfen) oder „offen“. Ein Mitglied wird höchstens einmal vorgeschlagen."""
    zu, _ = ordne_zu(ergebnisse, mitglieder)
    sicher = {id(e): m for e, m in zu}
    vergeben = {m.schueler.id for m in sicher.values()}
    erg = []
    for e in ergebnisse:
        if id(e) in sicher:
            erg.append((e, sicher[id(e)], "sicher"))
            continue
        # Kandidaten unter ALLEN Mitgliedern: nur eindeutige Ähnlichkeit wird vorgeschlagen (nichts durch Ausschluss raten)
        werte = [(_passt(e, m), m) for m in mitglieder]
        beste = max((w for w, _ in werte), default=0)
        kandidaten = [m for w, m in werte if w == beste and w > 0]
        if len(kandidaten) > 1 and e.klasse:
            kandidaten = [m for m in kandidaten if _norm(m.klasse) == _norm(e.klasse)] or kandidaten
        if len(kandidaten) == 1 and kandidaten[0].schueler.id not in vergeben:
            erg.append((e, kandidaten[0], "vorschlag"))
            vergeben.add(kandidaten[0].schueler.id)
        else:
            erg.append((e, None, "offen"))
    return erg


# ---- Übernehmen --------------------------------------------------------------------------------------
def uebernimm(ar: Arbeiten, lerngruppe_id: int, ki: KiArbeit, zuordnung: list[tuple[KiErgebnis, int | None]], datum: date,
              arbeit: Arbeit | None = None) -> Arbeit:
    """Legt aus `ki` eine Arbeit an oder schreibt in die vorhandene `arbeit`: Aufgaben, Musterlösung, Punkte je Person.

    `zuordnung`: [(Ergebnis, schueler_id oder None)]. Aufgaben einer vorhandenen Arbeit werden der Reihe nach
    weiterverwendet, ihre Punkte bleiben also erhalten; Punkte aus der Datei überschreiben sie."""
    if arbeit is None:
        ziel = ar.lege_arbeit_an(lerngruppe_id, ki.titel or ar.titel_vorschlag(lerngruppe_id), datum, thema=ki.thema)
        alt: list = []
        musterloesung, thema = ki.musterloesung, ziel.thema
    else:
        ziel, alt = arbeit, ar.aufgaben(arbeit.id)
        musterloesung, thema = ki.musterloesung or arbeit.musterloesung, arbeit.thema or ki.thema
    ar.setze_aufgaben(ziel.id, [(alt[i].id if i < len(alt) else None, a.bezeichnung, a.punkte, a.thema, a.erwartung, a.zusatz)
                                for i, a in enumerate(ki.aufgaben)])
    ar.aendere_arbeit(replace(ar.arbeit(ziel.id), musterloesung=musterloesung, thema=thema))
    _trage_ergebnisse_ein(ar, ziel.id, zuordnung)
    return ar.arbeit(ziel.id)


def _trage_ergebnisse_ein(ar: Arbeiten, arbeit_id: int, zuordnung: list[tuple[KiErgebnis, int | None]]) -> None:
    aufgaben = ar.aufgaben(arbeit_id)            # gleiche Reihenfolge wie in der Datei
    bisher = {x.mitglied.schueler.id: x.status for x in ar.ergebnisse(arbeit_id)}
    for e, sid in zuordnung:
        if sid is None:
            continue
        for aufgabe, wert in zip(aufgaben, e.punkte):
            if wert is not None:
                ar.setze_punkte(aufgabe.id, sid, wert)
        status = None                            # None = unverändert lassen
        if e.status == "fehlt":
            status = "fehlt"
        elif any(w is not None for w in e.punkte) and bisher.get(sid) in ("fehlt", "nachschreiben"):
            status = ""                          # hat nachgeschrieben (z. B. Gruppe C) → „fehlt“ aufheben
        if status is not None or e.gruppe:
            ar.setze_teilnahme(arbeit_id, sid, status=status, gruppe=e.gruppe or None)
