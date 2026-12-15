"""Bewertungsraster (Format 14): Vorlagen, Rasterspalten, Bewertung, Note, Rückgängig, Sek II."""

from datetime import date

import pytest

from notenverwaltung.modell.noten import SEK1, SEK2, Note, Notenschluessel, Punkte
from notenverwaltung.modell.raster import STANDARD_VORLAGEN, Raster, RasterFehler, Vorlagen
from notenverwaltung.modell.stammdaten import Lerngruppe, Stammdaten
from notenverwaltung.modell.stunden import Stunden, StundenFehler
from notenverwaltung.speicher.datenbank import Datenbank
from notenverwaltung.speicher.krypto import KdfParameter

D1 = date(2026, 10, 5)


def raster_einfach() -> Raster:
    return Raster.aus_daten({"kriterien": [
        {"titel": "Inhalt", "gewicht": 2, "stufen": [{"text": "a", "punkte": 0}, {"text": "b", "punkte": 1},
                                                     {"text": "c", "punkte": 2}, {"text": "d", "punkte": 3}]},
        {"titel": "Vortrag", "gewicht": 1, "stufen": [{"text": "x", "punkte": 0}, {"text": "y", "punkte": 1},
                                                      {"text": "z", "punkte": 2}, {"text": "w", "punkte": 3}]},
    ]})


@pytest.fixture
def welt(tmp_path):
    db, _ = Datenbank.neu(tmp_path / "ra", "Testpasswort1", KdfParameter(1, 1, 1024))
    sd = Stammdaten(db.verbindung)
    jahr = sd.lege_schuljahr_an("2026/27", date(2026, 8, 1), date(2027, 2, 1), date(2027, 7, 31))
    g = sd.lege_lerngruppe_an(Lerngruppe(0, jahr.id, "IF 9", "Informatik", "kurs", 9, "IF", schriftlich=True))
    g2 = sd.lege_lerngruppe_an(Lerngruppe(0, jahr.id, "IF Q1", "Informatik", "kurs", 11, "IF", notensystem="sek2"))
    ids = [sd.lege_schueler_an(jahr.id, n, "V", "9a").id for n in ("Adler", "Becker", "Celik")]
    sd.fuege_hinzu(g.id, ids)
    sd.fuege_hinzu(g2.id, ids)
    yield db, sd, g, g2, ids
    db.schliessen(speichern=False)


def test_rechnen():
    r = raster_einfach()
    assert r.hoechstpunkte == 9
    assert r.punkte([3, 3]) == 9 and r.punkte([2, 1]) == 5 and r.punkte([2, None]) is None
    assert r.teilpunkte([2, None]) == (4, 6)
    # volle Punktzahl: 1+ (wie bei Klassenarbeiten: Grenze 105 % wird auf ganze Punkte gerundet)
    assert r.note([3, 3], SEK1) == Notenschluessel.standard().note(9, 9) and r.note([0, 0], SEK1).kurz == "6"
    assert r.note([2, 2], SEK1) == Notenschluessel.standard().note(6, 9)       # 67 % → 3+
    assert isinstance(r.note([3, 2], SEK2), Punkte)
    assert r.note([None, 1], SEK1) is None
    with pytest.raises(RasterFehler):
        r.pruefe_wahl([4, 0])
    assert r.pruefe_wahl([1]) == [1, None]


def test_json_und_schluessel():
    r = raster_einfach().mit_schluessel(Notenschluessel.aus_liste([(0, "6"), (50, "4"), (90, "1")]), "Mein Raster")
    zurueck = Raster.aus_json(r.als_json())
    assert zurueck == r and zurueck.name == "Mein Raster"
    assert zurueck.note([2, 1], SEK1).kurz == "4"             # 5/9 = 56 % → 4 im eigenen Schlüssel
    assert zurueck.schluessel_fuer(SEK2) == SEK2.standard_schluessel()   # passt nicht → Standard
    with pytest.raises(RasterFehler):
        Raster.aus_json("{kaputt")
    with pytest.raises(RasterFehler):
        Raster.aus_daten({"kriterien": []})


@pytest.mark.parametrize("kaputt, meldung", [
    ([{"titel": "", "gewicht": 1, "stufen": [{"punkte": 0}, {"punkte": 1}]}], "Namen"),
    ([{"titel": "A", "gewicht": 0, "stufen": [{"punkte": 0}, {"punkte": 1}]}], "Gewicht"),
    ([{"titel": "A", "gewicht": 1, "stufen": [{"punkte": 0}]}], "Stufen"),
    ([{"titel": "A", "gewicht": 1, "stufen": [{"punkte": 0}, {"punkte": 0}]}], "Punkte"),
    ([{"titel": "A", "gewicht": 1, "stufen": [{"punkte": 1}, {"punkte": 1}]}], "dieselbe"),
    ([{"titel": "A", "gewicht": 1, "stufen": [{"punkte": 0}, {"punkte": 1}]},
      {"titel": "a", "gewicht": 1, "stufen": [{"punkte": 0}, {"punkte": 1}]}], "gleich"),
])
def test_pruefung(kaputt, meldung):
    with pytest.raises(RasterFehler, match=meldung):
        Raster.aus_daten({"kriterien": kaputt})


def test_mitgelieferte_vorlagen_sind_gueltig():
    for name, d in STANDARD_VORLAGEN:
        r = Raster.aus_daten(d)
        assert r.hoechstpunkte > 0 and all(len(k.stufen) == 4 for k in r.kriterien), name


def test_vorlagen_in_der_datenbank(welt):
    db, *_ = welt
    vl = Vorlagen(db.verbindung)
    alle = vl.alle()
    assert [v.name for v in alle] == [n for n, _ in STANDARD_VORLAGEN]
    neu = vl.speichere(None, "  Lesetagebuch ", raster_einfach())
    assert vl.hole(neu).name == "Lesetagebuch" and vl.hole(neu).raster.hoechstpunkte == 9
    with pytest.raises(RasterFehler, match="gibt es schon"):
        vl.speichere(None, "Lesetagebuch", raster_einfach())
    vl.speichere(neu, "Lesetagebuch 2", raster_einfach())
    assert vl.hole(neu).name == "Lesetagebuch 2"
    vl.loesche(neu)
    assert len(vl.alle()) == len(STANDARD_VORLAGEN)
    with pytest.raises(RasterFehler):
        vl.hole(neu)


def test_spalte_bewerten_note_und_schnitt(welt):
    db, sd, g, g2, ids = welt
    st = Stunden(db.verbindung)
    sp = st.lege_spalte_an(g.id, D1, "Referat", 2, raster=raster_einfach().mit_schluessel(
        Notenschluessel.standard(), "Referat / Präsentation"))
    assert sp.noten and sp.ist_raster and sp.raster.name == "Referat / Präsentation"
    assert "Bewertungsraster „Referat / Präsentation“" in sp.beschreibung
    # unvollständig: keine Note, aber die Stufen bleiben
    b = st.bewerte(sp.id, ids[0], [3, None], "  guter Einstieg ")
    assert b.note is None and b.bewertet == 1 and b.kommentar == "guter Einstieg"
    assert (ids[0], sp.id) not in st.eintraege(g.id)
    assert st.bewertung(sp.id, ids[0]).wahl == (3, None)
    # vollständig → Note in der Zelle, zählt im Schnitt mit Gewicht 2
    b = st.bewerte(sp.id, ids[0], [3, 3], "guter Einstieg")
    assert b.note.stufe == 1 and b.vollstaendig
    e = st.eintraege(g.id)[(ids[0], sp.id)]
    assert e.note.stufe == 1 and e.gewicht == 2
    st.setze(g.id, ids[0], date(2026, 10, 6), 3)                 # o = 3
    s = st.schnitt(g.id, ids[0], D1, date(2026, 10, 31))
    assert s.wert == pytest.approx((2 * e.note.wert + 3) / 3)
    # festgesetzte Note
    b = st.bewerte(sp.id, ids[1], [1, 1], "", Note.aus_kurz("3-"))
    assert b.note.kurz == "3-" and b.note_berechnet.kurz != "3-"
    assert st.eintraege(g.id)[(ids[1], sp.id)].note.kurz == "3-"
    assert st.bewertungen(g.id)[(ids[1], sp.id)].note_manuell.kurz == "3-"
    # ganz leer → gelöscht
    assert st.bewerte(sp.id, ids[1], [None, None]) is None
    assert (ids[1], sp.id) not in st.bewertungen(g.id) and (ids[1], sp.id) not in st.eintraege(g.id)
    # Entf in der Tabelle löscht Note und Stufen
    st.trage_ein(sp.id, ids[0], None)
    assert st.bewertung(sp.id, ids[0]) is None


def test_fehler_und_aenderungen(welt):
    db, sd, g, g2, ids = welt
    st = Stunden(db.verbindung)
    normal = st.lege_spalte_an(g.id, D1, "HA", 1, "note")
    with pytest.raises(StundenFehler, match="kein Bewertungsraster"):
        st.bewerte(normal.id, ids[0], [1])
    sp = st.lege_spalte_an(g.id, D1, "Plakat", 1, raster=raster_einfach())
    with pytest.raises(StundenFehler):
        st.bewerte(sp.id, ids[0], [9, 0])
    with pytest.raises(StundenFehler, match="Oberstufe"):
        st.bewerte(sp.id, ids[0], [1, 1], "", Punkte.aus_punkte(10))
    # leere Spalte: Raster darf wechseln, Text/Gewicht bleiben änderbar
    anderes = Raster.aus_daten(STANDARD_VORLAGEN[0][1])
    sp = st.aendere_spalte(sp.id, D1, "Plakat", 1, "note", anderes)
    assert len(sp.raster.kriterien) == len(anderes.kriterien)
    st.bewerte(sp.id, ids[0], [0] * len(anderes.kriterien))
    with pytest.raises(StundenFehler, match="niemand bewertet"):
        st.aendere_spalte(sp.id, D1, "Plakat", 1, "note", raster_einfach())
    with pytest.raises(StundenFehler):
        st.aendere_spalte(sp.id, D1, "Plakat", 1, "symbol", None)
    sp2 = st.aendere_spalte(sp.id, date(2026, 10, 7), "Plakat neu", 3, "note")      # Raster bleibt
    assert sp2.raster == sp.raster and sp2.gewicht == 3
    assert st.eintraege(g.id)[(ids[0], sp.id)].datum == date(2026, 10, 7)
    # nur ein Kommentar zählt auch bei unbewerteter Spalte: ändern der Art dann gesperrt
    sp3 = st.lege_spalte_an(g.id, D1, "Leer", 1, raster=raster_einfach())
    st.bewerte(sp3.id, ids[0], [None, None], "fehlt noch")
    with pytest.raises(StundenFehler):
        st.aendere_spalte(sp3.id, D1, "Leer", 1, "note", None)
    # Löschen der Spalte entfernt alles
    st.loesche_spalte(sp.id)
    assert (ids[0], sp.id) not in st.bewertungen(g.id)


def test_sek2(welt):
    db, sd, g, g2, ids = welt
    st = Stunden(db.verbindung)
    sp = st.lege_spalte_an(g2.id, D1, "Referat", 1, raster=raster_einfach().mit_schluessel(Notenschluessel.standard("sek2")))
    b = st.bewerte(sp.id, ids[0], [3, 2])
    assert isinstance(b.note, Punkte) and b.note.punkte == 14          # 8/9 = 89 % → 14 P.
    assert st.eintraege(g2.id)[(ids[0], sp.id)].note == Punkte.aus_punkte(14)
    b = st.bewerte(sp.id, ids[1], [0, 0], "", Punkte.aus_punkte(5))
    assert b.note == Punkte.aus_punkte(5)


def test_rueckgaengig(welt):
    db, sd, g, g2, ids = welt
    st = Stunden(db.verbindung)
    sp = st.lege_spalte_an(g.id, D1, "Referat", 1, raster=raster_einfach())
    db.verlauf.abschliessen()
    st.bewerte(sp.id, ids[0], [3, 3], "toll")
    db.verlauf.abschliessen()
    assert db.verlauf.rueck[-1].text in ("Bewertungsraster", "Schnellerfassung")
    db.verlauf.rueckgaengig()
    assert st.bewertung(sp.id, ids[0]) is None and (ids[0], sp.id) not in st.eintraege(g.id)
    db.verlauf.wiederholen()
    assert st.bewertung(sp.id, ids[0]).kommentar == "toll"
