"""Anschlussstellen für Programme, die diese Bausteine mitbenutzen – und: Ohne Erweiterung bleibt alles, wie es war."""

import sqlite3

import pytest

from notenverwaltung import APP_NAME, __version__, programm
from notenverwaltung.speicher import schema, verlauf
from notenverwaltung.speicher.datenbank import Datenbank, sicherungsordner

PW = "Testpasswort 1"
EINS = """CREATE TABLE probe_wert (schueler_id INTEGER PRIMARY KEY REFERENCES schueler(id) ON DELETE CASCADE, wert TEXT NOT NULL);"""
ZWEI = """ALTER TABLE probe_wert ADD COLUMN stand TEXT NOT NULL DEFAULT 'alt';"""


@pytest.fixture
def erweiterung():
    yield
    schema.entferne_erweiterung("probe")


def _mit_person(tmp_path):
    from datetime import date

    from notenverwaltung.modell.stammdaten import Stammdaten

    db, _ = Datenbank.neu(tmp_path / "Noten", PW)
    sd = Stammdaten(db.verbindung)
    j = sd.lege_schuljahr_an("2026/27", date(2026, 8, 1), date(2027, 2, 1), date(2027, 7, 31))
    sid = sd.lege_schueler_an(j.id, "Adler", "Mia", "9a").id
    return db, sd, sid


def test_ohne_anmeldung_ist_alles_beim_alten():
    p = programm.aktuell()
    assert (p.name, p.version, p.einstellungen) == (APP_NAME, __version__, APP_NAME)


def test_anderes_programm_meldet_sich_an(app):
    from notenverwaltung.einstellungen import design_name, setze_design_name
    from notenverwaltung.ui.hauptfenster import Hauptfenster

    vorher = programm.aktuell()
    try:
        programm.setze(programm.Programm(name="Probe", version="9.9", einstellungen="Probe", netz="mit Netz", hinweis="Hallo."))
        setze_design_name("hell")
        f = Hauptfenster()
        assert f.windowTitle() == "Probe" and f.statusBar().currentMessage() == "Hallo."
        programm.setze(vorher)
        assert design_name() == "dunkel"               # die eigenen Einstellungen blieben unberührt
    finally:
        programm.setze(vorher)


def test_erweiterung_legt_tabellen_an_und_sichert(schnelle_kdf, tmp_path, erweiterung):
    db, _, sid = _mit_person(tmp_path)
    db.schliessen()
    schema.registriere_erweiterung("probe", [EINS])
    db = Datenbank.oeffnen(tmp_path / "Noten.nvdb", "passwort", PW)
    assert schema.schema_version(db.verbindung) == schema.SCHEMA_VERSION       # Dateiformat unverändert
    assert schema.erweiterung_version(db.verbindung, "probe") == 1
    with db.verbindung:
        db.verbindung.execute("INSERT INTO probe_wert VALUES (?, 'x')", (sid,))
    db.schliessen()
    namen = [p.name for p in sicherungsordner(tmp_path / "Noten.nvdb").iterdir()]
    assert any(n.endswith("_vor-Umstellung-probe-0-auf-1.nvdb") for n in namen)

    # Die Notenverwaltung ohne diese Erweiterung öffnet die Datei, ändert und speichert: nichts geht verloren
    schema.entferne_erweiterung("probe")
    db = Datenbank.oeffnen(tmp_path / "Noten.nvdb", "passwort", PW)
    db.setze_meta("etwas", "neu")
    db.schliessen()
    schema.registriere_erweiterung("probe", [EINS, ZWEI])
    db = Datenbank.oeffnen(tmp_path / "Noten.nvdb", "passwort", PW)
    assert db.verbindung.execute("SELECT wert, stand FROM probe_wert").fetchall() == [("x", "alt")]
    # Rückgängig kennt auch die neue Spalte
    db.verlauf.leeren()
    with db.verbindung:
        db.verbindung.execute("UPDATE probe_wert SET stand = 'neu'")
    db.verlauf.rueckgaengig()
    assert db.verbindung.execute("SELECT stand FROM probe_wert").fetchone()[0] == "alt"
    db.schliessen()


def test_person_loeschen_nimmt_erweiterungsdaten_mit_und_rueckgaengig_holt_sie(schnelle_kdf, tmp_path, erweiterung):
    schema.registriere_erweiterung("probe", [EINS])
    db, sd, sid = _mit_person(tmp_path)
    with db.verbindung:
        db.verbindung.execute("INSERT INTO probe_wert VALUES (?, 'x')", (sid,))
    db.verlauf.abschliessen()
    sd.loesche_schueler(sid)
    assert db.verbindung.execute("SELECT COUNT(*) FROM probe_wert").fetchone()[0] == 0
    db.verlauf.rueckgaengig()
    assert db.verbindung.execute("SELECT wert FROM probe_wert").fetchall() == [("x",)]
    db.schliessen()


def test_neuere_erweiterung_wird_abgelehnt_und_nichts_geaendert(schnelle_kdf, tmp_path, erweiterung):
    schema.registriere_erweiterung("probe", [EINS, ZWEI])
    db, _, _ = _mit_person(tmp_path)
    db.schliessen()
    vorher = (tmp_path / "Noten.nvdb").read_bytes()
    schema.registriere_erweiterung("probe", [EINS])
    with pytest.raises(schema.SchemaFehler):
        Datenbank.oeffnen(tmp_path / "Noten.nvdb", "passwort", PW)
    assert (tmp_path / "Noten.nvdb").read_bytes() == vorher


def test_erweiterung_darf_keine_fremden_tabellen_anlegen(erweiterung):
    v = sqlite3.connect(":memory:")
    schema.migriere(v)
    schema.registriere_erweiterung("probe", ["CREATE TABLE noten (id INTEGER);"])
    with pytest.raises(schema.SchemaFehler):
        schema.migriere_erweiterungen(v)
    assert "noten" not in {z[0] for z in v.execute("SELECT name FROM sqlite_master")}
    with pytest.raises(ValueError):
        schema.registriere_erweiterung("Böse Tabelle", [])


def test_bezeichnungen_fuer_rueckgaengig():
    vorher = dict(verlauf.BEZEICHNUNG)
    try:
        verlauf.ergaenze_bezeichnungen({"probe_wert": "Probe"})
        assert list(verlauf.BEZEICHNUNG)[-2:] == ["probe_wert", "meta"]
    finally:
        verlauf.BEZEICHNUNG.clear()
        verlauf.BEZEICHNUNG.update(vorher)


def test_weitere_seite_in_der_leiste(app, schnelle_kdf, tmp_path):
    from PySide6.QtWidgets import QLabel

    from notenverwaltung.ui.hauptfenster import Hauptfenster

    class Fenster(Hauptfenster):
        def __init__(self):
            super().__init__()
            self.probe = QLabel("Probe")
            self.stapel.addWidget(self.probe)

        def zusatz_navigation(self, eintrag):
            eintrag(self.navigation, "Probe", ("probe", 7))

        def zusatz_gewaehlt(self, art, wert):
            self.gewaehlt = (art, wert)
            self.stapel.setCurrentWidget(self.probe)

    db, _, _ = _mit_person(tmp_path)
    f = Fenster()
    f.setze_datenbank(db)
    f._navigation_fuellen(("probe", 7))
    assert f.gewaehlt == ("probe", 7) and f.stapel.currentWidget() is f.probe
    f.schliesse_datenbank()


def test_hilfeseiten_ergaenzen():
    from notenverwaltung.hilfe import texte

    themen, thema, je = list(texte.THEMEN), dict(texte.THEMA), dict(texte.JE_KLASSE)
    try:
        for _ in range(2):
            texte.ergaenze([texte.Thema("probe", "Probe", "<h2>Probe</h2>")], {"ProbeSeite": "probe"})
        assert [t.schluessel for t in texte.THEMEN].count("probe") == 1 and texte.JE_KLASSE["ProbeSeite"] == "probe"
    finally:
        texte.THEMEN[:] = themen
        texte.THEMA.clear(); texte.THEMA.update(thema)
        texte.JE_KLASSE.clear(); texte.JE_KLASSE.update(je)
