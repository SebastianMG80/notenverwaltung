"""Noten aus der Lernwerkstatt (Format 15): Datei lesen, Personen zuordnen, Einlesen mit Gedächtnis."""

import json
from datetime import date

import pytest

from notenverwaltung.modell.lernwerkstatt import FORMAT, Lernwerkstatt, LwFehler, lies_datei, passt, schlage_vor
from notenverwaltung.modell.noten import Note, Punkte
from notenverwaltung.modell.stammdaten import Lerngruppe, Stammdaten
from notenverwaltung.modell.stunden import Stunden
from notenverwaltung.speicher.datenbank import Datenbank
from notenverwaltung.speicher.krypto import KdfParameter


@pytest.fixture
def welt(tmp_path):
    db, _ = Datenbank.neu(tmp_path / "lw", "Testpasswort1", KdfParameter(1, 1, 1024))
    sd = Stammdaten(db.verbindung)
    jahr = sd.lege_schuljahr_an("2026/27", date(2026, 8, 1), date(2027, 2, 1), date(2027, 7, 31))
    g = sd.lege_lerngruppe_an(Lerngruppe(0, jahr.id, "WP 9", "Informatik", "kurs", 9, "IF"))
    g2 = sd.lege_lerngruppe_an(Lerngruppe(0, jahr.id, "IF Q1", "Informatik", "kurs", 11, "IF", notensystem="sek2"))
    ids = [sd.lege_schueler_an(jahr.id, n, v, "9a").id for n, v in (("Müller", "Lena"), ("Meier", "Lena"), ("Kaya", "Tom"))]
    sd.fuege_hinzu(g.id, ids)
    sd.fuege_hinzu(g2.id, ids)
    yield db, sd, g, g2, ids
    db.schliessen(speichern=False)


def datei(prozente: dict[str, float], schluessel="lw|LW|g2|reihe|ki", bez="LW ki", datum="2026-12-17") -> str:
    return json.dumps({"format": FORMAT, "quelle": {"seite": "Lernwerkstatt", "gruppe": "WP 9b"}, "eintraege": [
        {"schluessel": schluessel, "bezeichnung": bez, "titel": "Wie Maschinen lernen", "datum": datum, "gewicht": 1,
         "zusatz": False, "ergebnisse": [{"code": c, "name": n, "punkte": p / 10, "max": 10, "prozent": p}
                                        for (c, n), p in prozente.items()]}]})


def test_datei_lesen():
    d = lies_datei(datei({("K7M-4PQ", "Lena Mü."): 80}))
    assert d.eintraege[0].ergebnisse[0].code == "K7M4PQ" and d.personen == [("K7M4PQ", "Lena Mü.")]
    for falsch in ("x", '{"format":"anders"}', json.dumps({"format": FORMAT, "eintraege": []})):
        with pytest.raises(LwFehler):
            lies_datei(falsch)
    with pytest.raises(LwFehler):
        lies_datei(datei({("A", "x"): 120}))


def test_namen_zuordnen(welt):
    db, sd, g, _, ids = welt
    m = sd.mitglieder(g.id)
    lena_mue = next(x for x in m if x.schueler.nachname == "Müller")
    assert passt("Lena Müller", lena_mue) == 3 and passt("Müller, Lena", lena_mue) == 3
    assert passt("Lena Mü.", lena_mue) == 2 and passt("Lena M.", lena_mue) == 2 and passt("Lena Meier", lena_mue) == 0
    vor = schlage_vor([("A", "Lena M."), ("B", "Lena Mü."), ("C", "Tom K."), ("D", "")], m, {})
    arten = {c: (x.schueler.nachname if x else None, art) for c, _, x, art in vor}
    assert arten["A"] == (None, "offen")                 # Lena M. passt auf zwei → nichts raten
    assert arten["B"] == ("Müller", "vorschlag") and arten["C"] == ("Kaya", "vorschlag") and arten["D"] == (None, "offen")
    vor = schlage_vor([("A", "Lena M.")], m, {"A": ids[1]})
    assert vor[0][2].schueler.nachname == "Meier" and vor[0][3] == "gemerkt"


def test_einlesen_mit_gedaechtnis(welt):
    db, sd, g, _, ids = welt
    lw = Lernwerkstatt(db.verbindung)
    st = Stunden(db.verbindung)
    d1 = lies_datei(datei({("AAA-111", "Lena Mü."): 95, ("BBB-222", "Tom K."): 50}))
    b = lw.einlesen(g.id, d1, {"AAA111": ids[0], "BBB222": ids[2]})
    assert (b.neue_spalten, b.neu) == (1, 2)
    sp = st.spalten(g.id)
    assert len(sp) == 1 and sp[0].noten and sp[0].bezeichnung == "LW ki"
    e = st.eintraege(g.id)
    assert e[(ids[0], sp[0].id)].note == Note.lies("1") and "95 %" in e[(ids[0], sp[0].id)].notiz
    assert lw.gemerkte_personen(g.id) == {"AAA111": ids[0], "BBB222": ids[2]}
    # zweites Einlesen: dieselbe Spalte, eine Note besser, eine gleich – keine neue Spalte
    d2 = lies_datei(datei({("AAA-111", "Lena Mü."): 95, ("BBB-222", "Tom K."): 70}, datum="2026-12-20"))
    b = lw.einlesen(g.id, d2, lw.gemerkte_personen(g.id))
    assert (b.neue_spalten, b.geaenderte_spalten, b.aktualisiert, b.gleich) == (0, 1, 1, 1)
    assert len(st.spalten(g.id)) == 1 and st.spalten(g.id)[0].datum == date(2026, 12, 20)
    # von Hand geändert → bleibt stehen und wird gemeldet
    st.trage_ein(sp[0].id, ids[2], Note.lies("5"))
    b = lw.einlesen(g.id, lies_datei(datei({("BBB-222", "Tom K."): 90}, datum="2026-12-20")), lw.gemerkte_personen(g.id))
    assert b.von_hand and st.eintraege(g.id)[(ids[2], sp[0].id)].note == Note.lies("5")
    # Spalte gelöscht → wird beim nächsten Mal neu angelegt
    st.loesche_spalte(sp[0].id)
    b = lw.einlesen(g.id, d1, lw.gemerkte_personen(g.id))
    assert b.neue_spalten == 1 and len(st.spalten(g.id)) == 1


def test_feste_note_aus_bewertungsbogen(welt):
    db, sd, g, g2, ids = welt
    lw = Lernwerkstatt(db.verbindung)
    st = Stunden(db.verbindung)
    roh = json.loads(datei({("AAA-111", "Lena Mü."): 70.5}, schluessel="lw|LW|g2|bogen|technik-projekt", bez="LW Projekt"))
    roh["eintraege"][0]["ergebnisse"][0]["note"] = "2-"
    d = lies_datei(json.dumps(roh))
    assert d.eintraege[0].ergebnisse[0].note == "2-"
    lw.einlesen(g.id, d, {"AAA111": ids[0]})
    sp = st.spalten(g.id)[0]
    e = st.eintraege(g.id)[(ids[0], sp.id)]
    assert e.note == Note.lies("2-") and "Bewertungsbogen" in e.notiz
    # Sek II: feste Sek-I-Note gilt nicht, dort zählen die Prozente
    lw.einlesen(g2.id, d, {"AAA111": ids[0]})
    assert isinstance(st.eintraege(g2.id)[(ids[0], st.spalten(g2.id)[0].id)].note, Punkte)
    roh["eintraege"][0]["ergebnisse"][0]["note"] = "7+"
    with pytest.raises(LwFehler):
        lies_datei(json.dumps(roh))


def test_sek2_punkte(welt):
    db, sd, _, g2, ids = welt
    lw = Lernwerkstatt(db.verbindung)
    lw.einlesen(g2.id, lies_datei(datei({("AAA-111", "x"): 95})), {"AAA111": ids[0]})
    st = Stunden(db.verbindung)
    sp = st.spalten(g2.id)[0]
    assert st.eintraege(g2.id)[(ids[0], sp.id)].note == Punkte.aus_punkte(15)


def test_rueckgaengig(welt):
    db, sd, g, _, ids = welt
    db.verlauf.abschliessen()
    Lernwerkstatt(db.verbindung).einlesen(g.id, lies_datei(datei({("AAA-111", "x"): 80})), {"AAA111": ids[0]})
    db.verlauf.abschliessen()
    assert "Lernwerkstatt" in db.verlauf.text_rueckgaengig() or "Schnellerfassung" in db.verlauf.text_rueckgaengig()
    db.verlauf.rueckgaengig()
    assert Stunden(db.verbindung).spalten(g.id) == []
    assert db.verbindung.execute("SELECT COUNT(*) FROM lw_spalte").fetchone()[0] == 0


def test_dialog(welt, app, tmp_path, monkeypatch):
    from notenverwaltung.ui import lernwerkstatt_dialog as modul
    from notenverwaltung.ui.seiten.stunden_tab import StundenTab
    db, sd, g, _, ids = welt
    pfad = tmp_path / "noten.json"
    pfad.write_text(datei({("AAA-111", "Lena Mü."): 80, ("BBB-222", "Lena M."): 60}), encoding="utf-8")
    d = modul.LernwerkstattDialog(sd, g, None, str(pfad))
    z = d.zuordnung()
    assert z == {"AAA111": ids[0]}                                     # „Lena M.“ ist mehrdeutig → offen
    d.personen.cellWidget(d._codes.index("BBB222"), 2).setCurrentIndex(2)   # Meier, Lena
    assert d.k_ok.isEnabled()
    d._einlesen()
    assert d.bericht.neu == 2
    # beim nächsten Mal sind beide gemerkt
    d2 = modul.LernwerkstattDialog(sd, g, None, str(pfad))
    assert d2.zuordnung() == {"AAA111": ids[0], "BBB222": ids[1]}
    assert d2.personen.item(0, 1).text() == "schon zugeordnet"
    # Knopf im Reiter Schnellerfassung
    tab = StundenTab()
    jahr = sd.schuljahre()[0]
    tab.zeige(sd, jahr, g)
    monkeypatch.setattr(modul.LernwerkstattDialog, "exec", lambda self: (self._einlesen(), 1)[1])
    tab.lernwerkstatt(str(pfad))
    assert "Lernwerkstatt" in tab.meldung.text()
