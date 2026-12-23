"""Datenbankschema mit fortlaufenden Migrationen.

Jede Migration hebt `PRAGMA user_version` um eins. Neue Etappen hängen hier nur an,
bereits ausgelieferte Migrationen werden nie verändert.

Erweiterungen: Ein Programm, das diese Bausteine mitbenutzt, kann mit `registriere_erweiterung()` eigene Tabellen anmelden.
Ihr Stand steht in `meta` („erweiterung:<name>“), `user_version` bleibt unberührt. Die Notenverwaltung selbst kennt solche
Tabellen nicht, öffnet die Datei trotzdem und behält sie beim Speichern unverändert. Deshalb gilt für neue Migrationen hier:
Tabellen, auf die Erweiterungen verweisen können (schueler, lerngruppe, zeitraum, arbeit, aufgabe), nie löschen und neu
anlegen – das Löschen nähme über die Fremdschlüssel deren Zeilen mit.
"""

from __future__ import annotations

import re
import sqlite3

from notenverwaltung.modell.raster import vorlagen_sql

MIGRATIONEN: list[str] = [
    # 1 – Grundlage: Metadaten der Datenbank
    """
    CREATE TABLE meta (
        schluessel TEXT PRIMARY KEY,
        wert       TEXT NOT NULL
    );
    """,
    # 2 – Stammdaten: Schuljahre, Schüler:innen, Klassen, Lerngruppen (Klassen-Fächer und Kurse)
    """
    CREATE TABLE schuljahr (
        id                 INTEGER PRIMARY KEY,
        bezeichnung        TEXT NOT NULL UNIQUE,          -- z. B. "2026/27"
        beginn             TEXT NOT NULL,                 -- ISO-Datum
        halbjahreswechsel  TEXT NOT NULL,                 -- erster Tag des 2. Halbjahres
        ende               TEXT NOT NULL,
        CHECK (beginn < halbjahreswechsel AND halbjahreswechsel <= ende)
    );
    CREATE TABLE schueler (
        id            INTEGER PRIMARY KEY,
        nachname      TEXT NOT NULL,
        vorname       TEXT NOT NULL,
        geburtsdatum  TEXT,                               -- optional, hilft beim Import-Abgleich
        extern_id     TEXT,                               -- Kennung aus SchILD/Untis
        bemerkung     TEXT NOT NULL DEFAULT ''
    );
    CREATE TABLE klassenzuordnung (
        schueler_id   INTEGER NOT NULL REFERENCES schueler(id) ON DELETE CASCADE,
        schuljahr_id  INTEGER NOT NULL REFERENCES schuljahr(id) ON DELETE CASCADE,
        jahrgang      INTEGER NOT NULL,
        klasse        TEXT NOT NULL,                      -- z. B. "8.4"
        zugang        TEXT,                               -- NULL = seit Schuljahresbeginn
        abgang        TEXT,                               -- NULL = bis Schuljahresende
        PRIMARY KEY (schueler_id, schuljahr_id)
    );
    CREATE INDEX klassenzuordnung_jahr ON klassenzuordnung (schuljahr_id, klasse);
    CREATE TABLE lerngruppe (
        id            INTEGER PRIMARY KEY,
        schuljahr_id  INTEGER NOT NULL REFERENCES schuljahr(id) ON DELETE CASCADE,
        bezeichnung   TEXT NOT NULL,                      -- z. B. "M9.3E" oder "8.4 Deutsch"
        fach          TEXT NOT NULL,
        fach_kuerzel  TEXT NOT NULL DEFAULT '',
        art           TEXT NOT NULL CHECK (art IN ('klasse', 'kurs')),
        jahrgang      INTEGER NOT NULL,
        niveau        TEXT NOT NULL DEFAULT '' CHECK (niveau IN ('', 'E', 'G')),
        schriftlich   INTEGER NOT NULL DEFAULT 1,
        notensystem   TEXT NOT NULL DEFAULT 'sek1' CHECK (notensystem IN ('sek1', 'sek2')),
        sortierung    TEXT NOT NULL DEFAULT 'klasse' CHECK (sortierung IN ('klasse', 'alphabet', 'eigene')),
        UNIQUE (schuljahr_id, bezeichnung)
    );
    CREATE TABLE mitglied (
        lerngruppe_id INTEGER NOT NULL REFERENCES lerngruppe(id) ON DELETE CASCADE,
        schueler_id   INTEGER NOT NULL REFERENCES schueler(id) ON DELETE CASCADE,
        von           TEXT,                               -- NULL = seit Schuljahresbeginn
        bis           TEXT,                               -- NULL = bis Schuljahresende
        position      INTEGER,                            -- für die eigene Reihenfolge
        PRIMARY KEY (lerngruppe_id, schueler_id)
    );
    CREATE INDEX mitglied_schueler ON mitglied (schueler_id);
    """,
    # 3 – Klassenarbeiten: Notenschlüssel-Vorlagen, Arbeiten, Aufgaben, Punkte, Teilnahme
    """
    CREATE TABLE notenschluessel (
        id        INTEGER PRIMARY KEY,
        name      TEXT NOT NULL UNIQUE,
        daten     TEXT NOT NULL,                          -- JSON: Stufen (Prozent → Note) und Raster
        standard  INTEGER NOT NULL DEFAULT 0
    );
    INSERT INTO notenschluessel (name, daten, standard) VALUES ('Standard (Punkteliste)',
        '{"stufen":[[0,"6"],[20,"5-"],[21,"5"],[38,"5+"],[40,"4-"],[42,"4"],[53,"4+"],[55,"3-"],[57,"3"],[68,"3+"],[70,"2-"],[72,"2"],[81,"2+"],[83,"1-"],[85,"1"],[105,"1+"]],"raster":1.0}',
        1);
    CREATE TABLE arbeit (
        id              INTEGER PRIMARY KEY,
        lerngruppe_id   INTEGER NOT NULL REFERENCES lerngruppe(id) ON DELETE CASCADE,
        titel           TEXT NOT NULL,                    -- z. B. "1. Klassenarbeit"
        datum           TEXT NOT NULL,                    -- Tag der Arbeit (bestimmt Halbjahr und Teilnehmende)
        rueckgabe       TEXT,                             -- Datum auf Notenabschnitten (Korrektur/Rückgabe)
        schluessel      TEXT NOT NULL,                    -- Kopie des Notenschlüssels als JSON
        art             TEXT NOT NULL DEFAULT 'klassenarbeit',
        zaehlt          INTEGER NOT NULL DEFAULT 1,       -- zählt zur schriftlichen Note
        gewicht         REAL NOT NULL DEFAULT 1,
        thema           TEXT NOT NULL DEFAULT '',
        bemerkung       TEXT NOT NULL DEFAULT ''
    );
    CREATE INDEX arbeit_lerngruppe ON arbeit (lerngruppe_id, datum);
    CREATE TABLE aufgabe (
        id              INTEGER PRIMARY KEY,
        arbeit_id       INTEGER NOT NULL REFERENCES arbeit(id) ON DELETE CASCADE,
        position        INTEGER NOT NULL,
        bezeichnung     TEXT NOT NULL,                    -- "1", "3a", "b"
        max_punkte      REAL NOT NULL CHECK (max_punkte >= 0),
        thema           TEXT NOT NULL DEFAULT '',         -- Kurzbeschreibung für den Rückmeldebogen
        erwartung       TEXT NOT NULL DEFAULT ''          -- Erwartungshorizont / Musterlösung
    );
    CREATE INDEX aufgabe_arbeit ON aufgabe (arbeit_id, position);
    CREATE TABLE punkte (
        aufgabe_id      INTEGER NOT NULL REFERENCES aufgabe(id) ON DELETE CASCADE,
        schueler_id     INTEGER NOT NULL REFERENCES schueler(id) ON DELETE CASCADE,
        punkte          REAL NOT NULL CHECK (punkte >= 0),
        PRIMARY KEY (aufgabe_id, schueler_id)
    );
    CREATE TABLE teilnahme (
        arbeit_id       INTEGER NOT NULL REFERENCES arbeit(id) ON DELETE CASCADE,
        schueler_id     INTEGER NOT NULL REFERENCES schueler(id) ON DELETE CASCADE,
        status          TEXT NOT NULL DEFAULT '' CHECK (status IN ('', 'fehlt', 'nachschreiben', 'befreit')),
        note_manuell    TEXT,                             -- festgesetzte Note (z. B. bei Täuschung), sonst NULL
        kommentar       TEXT NOT NULL DEFAULT '',         -- Rückmeldung an die Person
        PRIMARY KEY (arbeit_id, schueler_id)
    );
    """,
    # 4 – Mündliche Noten (Sonstige Mitarbeit) je Zeitraum
    """
    CREATE TABLE zeitraum (
        id              INTEGER PRIMARY KEY,
        lerngruppe_id   INTEGER NOT NULL REFERENCES lerngruppe(id) ON DELETE CASCADE,
        bezeichnung     TEXT NOT NULL,                    -- z. B. "1. Quartal"
        beginn          TEXT NOT NULL,
        ende            TEXT NOT NULL,
        CHECK (beginn <= ende)
    );
    CREATE INDEX zeitraum_lerngruppe ON zeitraum (lerngruppe_id, beginn);
    CREATE TABLE muendlich (
        zeitraum_id     INTEGER NOT NULL REFERENCES zeitraum(id) ON DELETE CASCADE,
        schueler_id     INTEGER NOT NULL REFERENCES schueler(id) ON DELETE CASCADE,
        note            TEXT NOT NULL,                    -- Kurzform mit Tendenz, z. B. "2-"
        bemerkung       TEXT NOT NULL DEFAULT '',
        PRIMARY KEY (zeitraum_id, schueler_id)
    );
    """,
    # 5 – Notenberechnung: Gewichtung je Lerngruppe, festgesetzte Zeugnisnoten, ZP10
    """
    ALTER TABLE lerngruppe ADD COLUMN anteil_schriftlich REAL;      -- NULL = automatisch (50 % bzw. 0 %)
    ALTER TABLE lerngruppe ADD COLUMN anteil_hj1 REAL NOT NULL DEFAULT 10;
    ALTER TABLE lerngruppe ADD COLUMN zp10 INTEGER;                 -- NULL = automatisch (D/E/M in Jahrgang 10)
    CREATE TABLE zeugnisnote (
        lerngruppe_id   INTEGER NOT NULL REFERENCES lerngruppe(id) ON DELETE CASCADE,
        schueler_id     INTEGER NOT NULL REFERENCES schueler(id) ON DELETE CASCADE,
        art             TEXT NOT NULL CHECK (art IN ('hj1', 'hj2', 'vornote', 'zp10')),
        note            TEXT NOT NULL,                    -- Kurzform, z. B. "2" oder "2-"
        bemerkung       TEXT NOT NULL DEFAULT '',
        PRIMARY KEY (lerngruppe_id, schueler_id, art)
    );
    """,
    # 6 – Musterlösung je Arbeit (z. B. aus dem KI-Paket)
    """
    ALTER TABLE arbeit ADD COLUMN musterloesung TEXT NOT NULL DEFAULT '';
    """,
    # 7 – Quartalsnoten (Version 0.4): Quartalswechsel je Schuljahr, Notenarten q1/q3
    #     SQLite kann CHECK-Bedingungen nicht ändern → Tabelle zeugnisnote neu anlegen und umkopieren.
    """
    ALTER TABLE schuljahr ADD COLUMN quartal2_ab TEXT;   -- erster Tag des 2. Quartals, NULL = Mitte des 1. Hj.
    ALTER TABLE schuljahr ADD COLUMN quartal4_ab TEXT;   -- erster Tag des 4. Quartals, NULL = Mitte des 2. Hj.
    CREATE TABLE zeugnisnote_neu (
        lerngruppe_id   INTEGER NOT NULL REFERENCES lerngruppe(id) ON DELETE CASCADE,
        schueler_id     INTEGER NOT NULL REFERENCES schueler(id) ON DELETE CASCADE,
        art             TEXT NOT NULL CHECK (art IN ('q1', 'hj1', 'q3', 'hj2', 'vornote', 'zp10')),
        note            TEXT NOT NULL,                    -- Kurzform, z. B. "2" oder "2-"
        bemerkung       TEXT NOT NULL DEFAULT '',
        PRIMARY KEY (lerngruppe_id, schueler_id, art)
    );
    INSERT INTO zeugnisnote_neu (lerngruppe_id, schueler_id, art, note, bemerkung)
        SELECT lerngruppe_id, schueler_id, art, note, bemerkung FROM zeugnisnote;
    DROP TABLE zeugnisnote;
    ALTER TABLE zeugnisnote_neu RENAME TO zeugnisnote;
    """,
    # 8 – Sekundarstufe II (Version 0.5): Kursart GK/LK, Klausurschlüssel in Punkten (NRW).
    #     Punkte werden als „11P“ gespeichert (Sek-I-Noten unverändert als „2-“).
    """
    ALTER TABLE lerngruppe ADD COLUMN kursart TEXT NOT NULL DEFAULT '' CHECK (kursart IN ('', 'GK', 'LK'));
    INSERT OR IGNORE INTO notenschluessel (name, daten, standard) VALUES ('Standard Sek II (NRW)',
        '{"stufen":[[0.0,"0P"],[20.0,"1P"],[27.0,"2P"],[33.0,"3P"],[39.0,"4P"],[45.0,"5P"],[50.0,"6P"],[55.0,"7P"],[60.0,"8P"],[65.0,"9P"],[70.0,"10P"],[75.0,"11P"],[80.0,"12P"],[85.0,"13P"],[90.0,"14P"],[95.0,"15P"]],"raster":1.0}', 1);
    """,
    # 9 (Version 0.7): Textbausteine für Rückmeldungen – in der Datei, damit sie auf jedem Rechner da sind
    """
    CREATE TABLE textbaustein (
        id              INTEGER PRIMARY KEY,
        kuerzel         TEXT NOT NULL DEFAULT '',          -- z. B. „stark“; Strg+Leertaste setzt den Text ein
        text            TEXT NOT NULL,                     -- mit Platzhaltern wie {Vorname}
        fach            TEXT NOT NULL DEFAULT '',          -- leer = alle Fächer
        position        INTEGER NOT NULL DEFAULT 0
    );
    INSERT INTO textbaustein (kuerzel, text, position) VALUES
        ('stark', 'Besonders gut gelungen: {Stärken}.', 1),
        ('üben', 'Übe noch einmal: {Übungsbedarf}.', 2),
        ('weiter', 'Weiter so, {Vorname}!', 3),
        ('sorgfalt', 'Achte auf eine sorgfältige und vollständige Darstellung deiner Lösungswege.', 4),
        ('zeit', 'Teile dir die Zeit besser ein, damit du alle Aufgaben bearbeiten kannst.', 5),
        ('gespräch', 'Lass uns gemeinsam besprechen, wie du dich verbessern kannst.', 6);
    """,
    # 10 (Version 0.9): Schnellerfassung je Stunde – ++ = 1, + = 2, o = 3, – = 4, –– = 5
    """
    CREATE TABLE beobachtung (
        lerngruppe_id   INTEGER NOT NULL REFERENCES lerngruppe(id) ON DELETE CASCADE,
        schueler_id     INTEGER NOT NULL REFERENCES schueler(id) ON DELETE CASCADE,
        datum           TEXT NOT NULL,                     -- eine Bewertung je Person und Tag
        wert            INTEGER NOT NULL CHECK (wert BETWEEN 1 AND 5),
        notiz           TEXT NOT NULL DEFAULT '',
        PRIMARY KEY (lerngruppe_id, schueler_id, datum)
    );
    """,
    # 11 (Version 0.9): Sitzpläne – Raster aus Plätzen, auf denen Schüler:innen sitzen
    """
    CREATE TABLE sitzplan (
        id              INTEGER PRIMARY KEY,
        lerngruppe_id   INTEGER NOT NULL REFERENCES lerngruppe(id) ON DELETE CASCADE,
        name            TEXT NOT NULL DEFAULT 'Sitzplan',
        spalten         INTEGER NOT NULL DEFAULT 8 CHECK (spalten BETWEEN 1 AND 12),
        zeilen          INTEGER NOT NULL DEFAULT 6 CHECK (zeilen BETWEEN 1 AND 12),
        position        INTEGER NOT NULL DEFAULT 0
    );
    CREATE TABLE sitzplatz (
        sitzplan_id     INTEGER NOT NULL REFERENCES sitzplan(id) ON DELETE CASCADE,
        x               INTEGER NOT NULL,                  -- Spalte von links (aus Sicht der Klasse)
        y               INTEGER NOT NULL,                  -- Reihe von vorne (Tafel)
        schueler_id     INTEGER REFERENCES schueler(id) ON DELETE SET NULL,
        PRIMARY KEY (sitzplan_id, x, y)
    );
    """,
    # 12 (Version 1.3): Schnellerfassung in Spalten – Datum, kurzer Text („a1“), Gewicht, Art (++/–– oder Note).
    # Mehrere Spalten am selben Tag sind möglich. Jede bisherige Stunde wird eine Spalte ohne Text.
    # lerngruppe_id und datum bleiben in `beobachtung` (Kopie der Spalte), damit ältere Auswertungen gleich bleiben.
    """
    CREATE TABLE erfassung (
        id              INTEGER PRIMARY KEY,
        lerngruppe_id   INTEGER NOT NULL REFERENCES lerngruppe(id) ON DELETE CASCADE,
        datum           TEXT NOT NULL,
        bezeichnung     TEXT NOT NULL DEFAULT '',
        gewicht         REAL NOT NULL DEFAULT 1 CHECK (gewicht > 0 AND gewicht <= 10),
        art             TEXT NOT NULL DEFAULT 'symbol' CHECK (art IN ('symbol', 'note'))
    );
    INSERT INTO erfassung (lerngruppe_id, datum)
        SELECT DISTINCT lerngruppe_id, datum FROM beobachtung ORDER BY lerngruppe_id, datum;
    CREATE TABLE beobachtung_neu (
        lerngruppe_id   INTEGER NOT NULL REFERENCES lerngruppe(id) ON DELETE CASCADE,
        schueler_id     INTEGER NOT NULL REFERENCES schueler(id) ON DELETE CASCADE,
        datum           TEXT NOT NULL,                     -- Kopie aus der Spalte
        wert            INTEGER CHECK (wert BETWEEN 1 AND 5),   -- Art „symbol“: ++ = 1 … –– = 5
        notiz           TEXT NOT NULL DEFAULT '',
        erfassung_id    INTEGER NOT NULL REFERENCES erfassung(id) ON DELETE CASCADE,
        note            TEXT,                              -- Art „note“: „2-“ bzw. „11P“
        CHECK ((wert IS NULL) <> (note IS NULL)),
        PRIMARY KEY (erfassung_id, schueler_id)
    );
    INSERT INTO beobachtung_neu (lerngruppe_id, schueler_id, datum, wert, notiz, erfassung_id)
        SELECT b.lerngruppe_id, b.schueler_id, b.datum, b.wert, b.notiz, e.id
        FROM beobachtung b JOIN erfassung e ON e.lerngruppe_id = b.lerngruppe_id AND e.datum = b.datum;
    DROP TABLE beobachtung;
    ALTER TABLE beobachtung_neu RENAME TO beobachtung;
    CREATE INDEX beobachtung_gruppe ON beobachtung (lerngruppe_id);
    CREATE INDEX erfassung_gruppe ON erfassung (lerngruppe_id, datum);
    """,
    # 13: Gruppe (A, B …) je Person bei Parallelarbeiten – kommt aus Kursarbeit-digital; der Rückmeldebogen zeigt
    # dann nur den Erwartungshorizont der eigenen Gruppe. Leer = keine Gruppe (wie bisher).
    """
    ALTER TABLE teilnahme ADD COLUMN gruppe TEXT NOT NULL DEFAULT '';
    """,
    # 14 (Version 1.6): Bewertungsraster – Vorlagen, Kopie des Rasters in der Spalte der Schnellerfassung (Art
    # „note“), gewählte Stufen je Person. Die Note selbst steht wie immer in `beobachtung`.
    """
    CREATE TABLE raster_vorlage (
        id              INTEGER PRIMARY KEY,
        name            TEXT NOT NULL UNIQUE,
        daten           TEXT NOT NULL,                     -- JSON: Kriterien mit Gewicht und Stufen (Text, Punkte)
        position        INTEGER NOT NULL DEFAULT 0
    );
    ALTER TABLE erfassung ADD COLUMN raster TEXT;          -- NULL = normale Spalte, sonst Kopie des Rasters (JSON)
    CREATE TABLE rasterbewertung (
        erfassung_id    INTEGER NOT NULL REFERENCES erfassung(id) ON DELETE CASCADE,
        schueler_id     INTEGER NOT NULL REFERENCES schueler(id) ON DELETE CASCADE,
        stufen          TEXT NOT NULL,                     -- JSON: je Kriterium Index der Stufe oder null
        kommentar       TEXT NOT NULL DEFAULT '',
        note_manuell    TEXT,                              -- festgesetzte Note statt der berechneten
        PRIMARY KEY (erfassung_id, schueler_id)
    );
    """ + vorlagen_sql(),
    # 15 (Version 1.7): Noten aus der Lernwerkstatt – Gedächtnis für wiederholtes Einlesen
    """
    CREATE TABLE lw_spalte (                               -- Eintrag der Lernwerkstatt → Spalte der Schnellerfassung
        lerngruppe_id   INTEGER NOT NULL REFERENCES lerngruppe(id) ON DELETE CASCADE,
        schluessel      TEXT NOT NULL,
        erfassung_id    INTEGER NOT NULL REFERENCES erfassung(id) ON DELETE CASCADE,
        PRIMARY KEY (lerngruppe_id, schluessel)
    );
    CREATE TABLE lw_person (                               -- Code der Lernwerkstatt → Schüler:in
        lerngruppe_id   INTEGER NOT NULL REFERENCES lerngruppe(id) ON DELETE CASCADE,
        code            TEXT NOT NULL,
        schueler_id     INTEGER NOT NULL REFERENCES schueler(id) ON DELETE CASCADE,
        PRIMARY KEY (lerngruppe_id, code)
    );
    CREATE TABLE lw_wert (                                 -- zuletzt eingelesene Note (erkennt Änderungen von Hand)
        erfassung_id    INTEGER NOT NULL REFERENCES erfassung(id) ON DELETE CASCADE,
        schueler_id     INTEGER NOT NULL REFERENCES schueler(id) ON DELETE CASCADE,
        note            TEXT NOT NULL,
        prozent         REAL,
        PRIMARY KEY (erfassung_id, schueler_id)
    );
    """,
    # 16 (Version 1.8): Zusatzaufgaben – ihre Punkte zählen zur Summe, aber nicht zur Höchstpunktzahl
    """
    ALTER TABLE aufgabe ADD COLUMN zusatz INTEGER NOT NULL DEFAULT 0 CHECK (zusatz IN (0, 1));
    """,
]

SCHEMA_VERSION = len(MIGRATIONEN)


class SchemaFehler(Exception):
    pass


def schema_version(verbindung: sqlite3.Connection) -> int:
    return verbindung.execute("PRAGMA user_version").fetchone()[0]


def migriere(verbindung: sqlite3.Connection) -> int:
    """Bringt die Datenbank auf den aktuellen Stand. Gibt die Anzahl ausgeführter Migrationen zurück."""
    stand = schema_version(verbindung)
    if stand > SCHEMA_VERSION:
        raise SchemaFehler(
            f"Die Datenbank wurde mit einer neueren Programmversion bearbeitet (Schema {stand}). "
            "Bitte das Programm aktualisieren."
        )
    for nummer in range(stand + 1, SCHEMA_VERSION + 1):
        with verbindung:
            verbindung.executescript("BEGIN;" + MIGRATIONEN[nummer - 1] + f"PRAGMA user_version = {nummer};COMMIT;")
    return SCHEMA_VERSION - stand


# ---- Erweiterungen -----------------------------------------------------------------------------------
_ERWEITERUNGEN: dict[str, list[str]] = {}


def registriere_erweiterung(name: str, migrationen: list[str]) -> None:
    """Meldet zusätzliche Tabellen an (vor dem Öffnen einer Datenbank). `migrationen` wächst wie MIGRATIONEN nur am Ende.
    Alle Tabellen der Erweiterung heißen `<name>_…`, damit sie nie mit denen der Notenverwaltung zusammenstoßen."""
    if not re.fullmatch(r"[a-z][a-z0-9]*", name):
        raise ValueError(f"Ungültiger Name einer Erweiterung: {name!r}")
    _ERWEITERUNGEN[name] = list(migrationen)


def entferne_erweiterung(name: str) -> None:
    """Meldet eine Erweiterung ab. Ihre Tabellen in vorhandenen Dateien bleiben unverändert."""
    _ERWEITERUNGEN.pop(name, None)


def _tabellen(verbindung: sqlite3.Connection) -> set[str]:
    return {z[0] for z in verbindung.execute("SELECT name FROM main.sqlite_master WHERE type = 'table'")}


def erweiterung_version(verbindung: sqlite3.Connection, name: str) -> int:
    z = verbindung.execute("SELECT wert FROM meta WHERE schluessel = ?", (f"erweiterung:{name}",)).fetchone()
    return int(z[0]) if z else 0


def pruefe_erweiterungen(verbindung: sqlite3.Connection) -> None:
    """Wirft SchemaFehler, wenn eine angemeldete Erweiterung in der Datei neuer ist als dieses Programm."""
    for name, migrationen in _ERWEITERUNGEN.items():
        stand = erweiterung_version(verbindung, name)
        if stand > len(migrationen):
            raise SchemaFehler(f"Die Datenbank wurde mit einer neueren Programmversion bearbeitet (Erweiterung „{name}“ {stand}). "
                               "Bitte das Programm aktualisieren.")


def migriere_erweiterungen(verbindung: sqlite3.Connection) -> list[tuple[str, int, int]]:
    """Bringt die Tabellen aller angemeldeten Erweiterungen auf den aktuellen Stand → [(Name, alter Stand, neuer Stand)]."""
    pruefe_erweiterungen(verbindung)
    umgestellt = []
    for name, migrationen in _ERWEITERUNGEN.items():
        stand, ziel = erweiterung_version(verbindung, name), len(migrationen)
        for nummer in range(stand + 1, ziel + 1):
            vorher = _tabellen(verbindung)
            try:
                verbindung.executescript(
                    "BEGIN;" + migrationen[nummer - 1]
                    + f"INSERT INTO meta (schluessel, wert) VALUES ('erweiterung:{name}', '{nummer}') "
                      "ON CONFLICT (schluessel) DO UPDATE SET wert = excluded.wert;")
                fremd = sorted(t for t in _tabellen(verbindung) ^ vorher if not t.startswith(f"{name}_"))
                if fremd:
                    raise SchemaFehler(f"Erweiterung „{name}“ ändert fremde Tabellen: {', '.join(fremd)}")
            except BaseException:
                if verbindung.in_transaction:
                    verbindung.rollback()
                raise
            verbindung.commit()
        if ziel > stand:
            umgestellt.append((name, stand, ziel))
    return umgestellt
