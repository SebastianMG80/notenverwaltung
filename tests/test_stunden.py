"""Schnellerfassung je Stunde (Format 10): Eingabe, Durchschnitt, Vorschlag, Reiter, Übernahme ins Mündliche."""

import shutil
from datetime import date
from pathlib import Path

import pytest
from PySide6.QtCore import Qt

from notenverwaltung.modell.muendlich import Muendlich
from notenverwaltung.modell.noten import SEK1, SEK2, Note
from notenverwaltung.modell.stammdaten import Lerngruppe, Stammdaten
from notenverwaltung.modell.stunden import Schnitt, Stunden, StundenFehler, vorschlag, wert_aus_eingabe
from notenverwaltung.speicher.datenbank import Datenbank
from notenverwaltung.speicher.krypto import KdfParameter

D1, D2, D3 = date(2026, 9, 1), date(2026, 9, 8), date(2026, 9, 15)


@pytest.fixture
def welt(tmp_path):
    db, _ = Datenbank.neu(tmp_path / "st", "Testpasswort1", KdfParameter(1, 1, 1024))
    sd = Stammdaten(db.verbindung)
    jahr = sd.lege_schuljahr_an("2026/27", date(2026, 8, 1), date(2027, 2, 1), date(2027, 7, 31))
    g = sd.lege_lerngruppe_an(Lerngruppe(0, jahr.id, "EK 9", "Erdkunde", "klasse", 9, "EK", schriftlich=False))
    ids = [sd.lege_schueler_an(jahr.id, n, "V", "9a").id for n in ("Adler", "Becker", "Celik")]
    sd.fuege_hinzu(g.id, ids)
    yield db, sd, jahr, g, ids
    db.schliessen(speichern=False)


def test_eingabe():
    assert [wert_aus_eingabe(t) for t in ("++", "+", "o", "O", "-", "–", "--", "––", "1", "5", " ", "+ +")] == \
        [1, 2, 3, 3, 4, 4, 5, 5, 1, 5, None, 1]
    for falsch in ("+++", "6", "gut", "-+"):
        with pytest.raises(StundenFehler):
            wert_aus_eingabe(falsch)


def test_vorschlag_sek1_und_sek2():
    s = Schnitt(2.4, 5, {})
    assert vorschlag(s, SEK1).kurz == "2-" and vorschlag(s, SEK2).punkte == 10        # 17 − 7,2 = 9,8 → 10
    assert vorschlag(Schnitt(1.0, 1, {}), SEK2).punkte == 14
    assert vorschlag(Schnitt(5.0, 1, {}), SEK2).punkte == 2
    assert vorschlag(Schnitt(3.0, 1, {}), SEK1) == Note.aus_kurz("3")
    assert vorschlag(Schnitt(None, 0, {}), SEK1) is None


def test_speichern_schnitt_und_rueckgaengig(welt):
    db, sd, jahr, g, ids = welt
    st = Stunden(db.verbindung)
    st.setze(g.id, ids[0], D1, 1, "Referat")
    st.setze(g.id, ids[0], D2, 2)
    st.setze(g.id, ids[0], D3, 4)
    st.setze(g.id, ids[1], D1, 3)
    st.setze(g.id, ids[0], D1, 2)                                # ändern: Notiz bleibt
    e = st.am_tag(g.id, D1)
    assert e[ids[0]].wert == 2 and e[ids[0]].notiz == "Referat" and e[ids[0]].symbol == "+"
    assert st.daten(g.id) == [D1, D2, D3]
    s = st.schnitt(g.id, ids[0], D1, D3)
    assert s.anzahl == 3 and round(s.wert, 3) == 2.667 and s.verteilung[2] == 2
    assert s.text() == "Ø 2,7 aus 3 Stunden (+ 2×, – 1×)"
    assert st.schnitt(g.id, ids[0], D2, D2).anzahl == 1
    st.setze_notiz(g.id, ids[0], D2, "  ruhig  ")
    assert st.am_tag(g.id, D2)[ids[0]].notiz == "ruhig"
    with pytest.raises(StundenFehler):
        st.setze_notiz(g.id, ids[2], D2, "x")
    with pytest.raises(StundenFehler):
        st.setze(g.id, ids[0], D2, 7)
    db.verlauf.abschliessen()
    st.setze(g.id, ids[0], D3, None)
    assert ids[0] not in st.am_tag(g.id, D3)
    db.verlauf.rueckgaengig()
    assert st.am_tag(g.id, D3)[ids[0]].wert == 4
    sd.loesche_lerngruppe(g.id)                                     # Kaskade
    assert db.verbindung.execute("SELECT COUNT(*) FROM beobachtung").fetchone()[0] == 0


def test_altdatei_bekommt_tabelle(tmp_path):
    quelle = Path(__file__).parent / "daten" / "version_0_7_0.nvdb"
    ziel = tmp_path / quelle.name
    shutil.copy2(quelle, ziel)
    db = Datenbank.oeffnen(ziel, "passwort", "Versionsprüfung 2026 – Ärger vermeiden")
    try:
        assert db.verbindung.execute("SELECT COUNT(*) FROM beobachtung").fetchone()[0] == 0
    finally:
        db.schliessen(speichern=False)


# ---- Oberfläche --------------------------------------------------------------------------------------

def _tab(welt):
    from notenverwaltung.ui.seiten.stunden_tab import StundenTab

    db, sd, jahr, g, ids = welt
    t = StundenTab()
    t.resize(1100, 500)
    t.show()
    t.zeige(sd, jahr, g)
    return t


def test_reiter_eingabe_und_uebernahme(app, welt, monkeypatch):
    from test_ui_arbeiten import tippe

    from notenverwaltung.ui.seiten import stunden_tab
    from notenverwaltung.ui.seiten.stunden_tab import FEST

    db, sd, jahr, g, ids = welt
    t = _tab(welt)
    m = t.modell
    t.zeitraum.setCurrentIndex(0)                                   # 1. Quartal
    assert m.tage == [] and "Noch keine Stunde" in t.meldung.text()
    t.datum.setze(D1)
    t.stunde_hinzufuegen()
    assert m.tage == [D1] and t.raster.currentIndex().column() == FEST
    tippe(t.raster, "++")
    tippe(t.raster, "o")
    assert t.raster.currentIndex().row() == 2                       # nach unten
    tippe(t.raster, "x")
    assert "verstehe ich nicht" in t.meldung.text()
    t.datum.setze(D2)
    t.stunde_hinzufuegen()
    t.raster.setCurrentIndex(m.index(0, FEST + 1))
    tippe(t.raster, "2")
    assert m.data(m.index(0, FEST)) == "++" and m.data(m.index(0, FEST + 1)) == "+"
    assert m.data(m.index(0, 3)) == "1,5 → 1-"          # Gleichstand → die bessere and m.data(m.index(1, 3)) == "3,0 → 3"
    assert "Ø 1,5 aus 2 Stunden" in m.data(m.index(0, 3), Qt.ItemDataRole.ToolTipRole)
    # Stunde in einem anderen Quartal: Zeitraum wechselt mit
    t.datum.setze(date(2026, 12, 1))
    t.stunde_hinzufuegen()
    assert t.aktueller_zeitraum().beginn.month in (10, 11) and m.tage == [date(2026, 12, 1)]
    t.zeitraum.setCurrentIndex(0)
    # Übernehmen: Becker hat schon eine mündliche Note → bleibt
    mu = Muendlich(db.verbindung)
    z = t.aktueller_zeitraum()
    mu.setze_note(z.id, ids[1], Note.aus_kurz("4"))
    assert [(x.schueler.id, n.kurz) for x, n in t.vorschlaege()] == [(ids[0], "1-")]
    monkeypatch.setattr(stunden_tab, "frage", lambda *a, **k: True)
    t.uebernehmen()
    noten = mu.noten(g.id)
    assert noten[(z.id, ids[0])][0].kurz == "1-" and noten[(z.id, ids[1])][0].kurz == "4"
    assert "1 mündliche Noten übernommen" in t.meldung.text()
    t.uebernehmen()
    assert "Niemand" in t.meldung.text()
    # „ganzes Schuljahr“: kein Übernehmen
    t.zeitraum.setCurrentIndex(t.zeitraum.count() - 1)
    assert not t.k_uebernehmen.isEnabled() and len(m.tage) == 3
    # Entf löscht
    t.raster.setCurrentIndex(m.index(0, FEST))
    from PySide6.QtTest import QTest
    QTest.keyClick(t.raster, Qt.Key.Key_Delete)
    assert m.data(m.index(0, FEST)) == ""


def test_vorschlag_im_reiter_muendlich(app, welt):
    from notenverwaltung.ui.seiten.muendlich_tab import FEST, MuendlichTab

    db, sd, jahr, g, ids = welt
    st = Stunden(db.verbindung)
    st.setze(g.id, ids[0], D1, 2)
    st.setze(g.id, ids[0], D2, 3)
    t = MuendlichTab()
    t.zeige(sd, jahr, g)
    m = t.modell
    zeile = [x.schueler.id for x in m.mitglieder].index(ids[0])
    zelle = m.index(zeile, FEST)
    assert m.data(zelle) == "(2-)" and m.data(zelle, Qt.ItemDataRole.EditRole) == ""
    assert "Vorschlag aus der Schnellerfassung: 2-" in m.data(zelle, Qt.ItemDataRole.ToolTipRole)
    assert m.data(zelle, Qt.ItemDataRole.FontRole).italic()
    assert m.data(m.index(zeile, FEST + 1)) == ""                   # 2. Quartal: keine Einträge
    z = m.zeitraeume[0]
    t._vorschlag_setzen([(z, m.mitglieder[zeile], m.vorschlag(z, m.mitglieder[zeile])[0])])
    assert m.data(zelle) == "2-"


def test_reiter_in_der_lerngruppe(app, welt):
    from notenverwaltung.ui.seiten.stammdaten_seiten import LerngruppeSeite

    db, sd, jahr, g, ids = welt
    s = LerngruppeSeite()
    s.zeige(sd, jahr, g)
    assert s.reiter.tabText(s.reiter.indexOf(s.stunden)) == "Schnellerfassung"
    assert s.reiter.isTabVisible(s.reiter.indexOf(s.stunden))


# ---- Spalten mit Text, Gewicht und Art (Format 12) ------------------------------------------------

def test_spalten_text_gewicht_und_noten(welt):
    from notenverwaltung.modell.stunden import rechenwert, schnitt_aus

    db, sd, jahr, g, ids = welt
    st = Stunden(db.verbindung)
    a1 = st.lege_spalte_an(g.id, D1, "  a1 ", 2)
    a2 = st.lege_spalte_an(g.id, D1, "a2", art="note")                   # zweite Spalte am selben Tag
    stunde = st.tagesspalte(g.id, D2, anlegen=True)
    assert a1.bezeichnung == "a1" and a1.kopf == "a1 ×2\nDi 01.09." and a2.kopf == "a2\nDi 01.09."
    assert stunde.kopf == "Di\n08.09." and [s.id for s in st.spalten(g.id)] == [a1.id, a2.id, stunde.id]
    st.trage_ein(a1.id, ids[0], 1)                                       # ++ mit Gewicht 2
    st.trage_ein(a2.id, ids[0], st.eingabe(a2, "4-", SEK1))              # Note 4- = 4,3
    st.trage_ein(stunde.id, ids[0], 3)
    s = st.schnitt(g.id, ids[0], D1, D3)
    assert round(s.wert, 3) == round((2 * 1 + 4.3 + 3) / 4, 3) and s.anzahl == 3 and s.gewichtet
    assert s.noten == ("4-",) and s.text() == "Ø 2,3 aus 3 Einträgen, gewichtet (++ 1×, o 1×; Noten 4-)"
    assert vorschlag(s, SEK1).kurz == "2-"
    # falsche Werte je Art
    with pytest.raises(StundenFehler):
        st.trage_ein(a1.id, ids[1], Note.aus_kurz("2"))
    with pytest.raises(StundenFehler):
        st.trage_ein(a2.id, ids[1], 2)
    with pytest.raises(StundenFehler):
        st.eingabe(a2, "7", SEK1)
    with pytest.raises(StundenFehler):
        st.lege_spalte_an(g.id, D1, "x" * 21)
    with pytest.raises(StundenFehler):
        st.lege_spalte_an(g.id, D1, gewicht=0)
    # Art nur bei leerer Spalte änderbar, Datum wandert mit den Einträgen
    with pytest.raises(StundenFehler):
        st.aendere_spalte(a1.id, D1, "a1", 2, "note")
    neu = st.aendere_spalte(a1.id, D3, "A1", 1.5, "symbol")
    assert neu.datum == D3 and st.eintraege(g.id)[(ids[0], a1.id)].datum == D3
    assert db.verbindung.execute("SELECT datum FROM beobachtung WHERE erfassung_id = ?",
                                 (a1.id,)).fetchone()[0] == D3.isoformat()
    # Sek II: Punkte, Rechenwert (17 − p) / 3
    assert rechenwert(SEK2.eingabe("11")) == 2.0 and rechenwert(SEK2.eingabe("15")) == pytest.approx(2 / 3)
    # Löschen samt Einträgen, Rückgängig holt beides zurück
    db.verlauf.abschliessen()
    st.loesche_spalte(a2.id)
    assert (ids[0], a2.id) not in st.eintraege(g.id)
    db.verlauf.rueckgaengig()
    assert st.eintraege(g.id)[(ids[0], a2.id)].note.kurz == "4-"
    assert schnitt_aus([]).wert is None


def test_sek2_notenspalte_rechnet_in_punkten(tmp_path):
    db, _ = Datenbank.neu(tmp_path / "s2", "Testpasswort1", KdfParameter(1, 1, 1024))
    try:
        sd = Stammdaten(db.verbindung)
        jahr = sd.lege_schuljahr_an("2026/27", date(2026, 8, 1), date(2027, 2, 1), date(2027, 7, 31))
        g = sd.lege_lerngruppe_an(Lerngruppe(0, jahr.id, "TC Q1", "Technik", "kurs", 12, "TC",
                                             notensystem="sek2", kursart="GK"))
        sid = sd.lege_schueler_an(jahr.id, "Adler", "A", "Q1").id
        sd.fuege_hinzu(g.id, [sid])
        st = Stunden(db.verbindung)
        sp = st.lege_spalte_an(g.id, D1, "a1", art="note")
        with pytest.raises(StundenFehler):
            st.trage_ein(sp.id, sid, Note.aus_kurz("2"))
        st.trage_ein(sp.id, sid, st.eingabe(sp, "11", SEK2))
        st.setze(g.id, sid, D2, 1)                                       # ++ → 14 P.
        s = st.schnitt(g.id, sid, D1, D3)
        assert s.wert == 1.5 and vorschlag(s, SEK2).punkte == 13             # (11 + 14) / 2 = 12,5 → 13
    finally:
        db.schliessen(speichern=False)


def test_alte_stunden_werden_spalten(tmp_path):
    quelle = Path(__file__).parent / "daten" / "version_0_9_0.nvdb"
    ziel = tmp_path / quelle.name
    shutil.copy2(quelle, ziel)
    db = Datenbank.oeffnen(ziel, "passwort", "Versionsprüfung 2026 – Ärger vermeiden")
    try:
        v = db.verbindung
        tage = v.execute("SELECT COUNT(DISTINCT lerngruppe_id || datum) FROM beobachtung").fetchone()[0]
        assert tage > 0 and v.execute("SELECT COUNT(*) FROM erfassung").fetchone()[0] == tage
        assert v.execute("SELECT COUNT(*) FROM erfassung WHERE bezeichnung = '' AND gewicht = 1 "
                         "AND art = 'symbol'").fetchone()[0] == tage
        assert v.execute("SELECT COUNT(*) FROM beobachtung b JOIN erfassung e ON e.id = b.erfassung_id "
                         "WHERE e.datum <> b.datum OR e.lerngruppe_id <> b.lerngruppe_id").fetchone()[0] == 0
    finally:
        db.schliessen(speichern=False)


def test_reiter_spalte_mit_text_und_noten(app, welt, monkeypatch):
    from test_ui_arbeiten import tippe

    from notenverwaltung.ui.seiten import stunden_tab
    from notenverwaltung.ui.seiten.stunden_tab import FEST, SpaltenDialog

    db, sd, jahr, g, ids = welt
    t = _tab(welt)
    m = t.modell
    t.zeitraum.setCurrentIndex(0)
    t.datum.setze(D1)
    ausgefuehrt = []

    def ausfuehren(d):
        ausgefuehrt.append(d)
        d.text.setText("a1")
        d.art.setCurrentIndex(d.art.findData("note"))
        d.gewicht.setValue(2)
        d._ok()
        return True

    monkeypatch.setattr(SpaltenDialog, "exec", ausfuehren)
    t.spalte_hinzufuegen()
    assert m.headerData(FEST, Qt.Orientation.Horizontal) == "a1 ×2\nDi 01.09."
    assert t.raster.currentIndex().column() == FEST
    tippe(t.raster, "2-")
    tippe(t.raster, "++")
    assert "keine Note" in t.meldung.text()
    assert m.data(m.index(0, FEST)) == "2-" and m.data(m.index(1, FEST)) == ""
    t.stunde_hinzufuegen()                                           # gleicher Tag: zweite Spalte (Stunde)
    assert len(m.spalten) == 2 and m.headerData(FEST + 1, Qt.Orientation.Horizontal) == "Di\n01.09."
    t.raster.setCurrentIndex(m.index(0, FEST + 1))
    tippe(t.raster, "o")
    assert m.data(m.index(0, 3)) == "2,5 → 3+"                       # (2 × 2,3 + 3) / 3 ≈ 2,53
    # Überschrift ändern: Gewicht 1 → (2,3 + 3) / 2 = 2,65 → 3+
    def aendern(d):
        d.gewicht.setValue(1)
        assert not d.art.isEnabled()                                 # Spalte hat Einträge
        d._ok()
        return True
    monkeypatch.setattr(SpaltenDialog, "exec", aendern)
    t.spalte_bearbeiten(FEST)
    assert m.data(m.index(0, 3)) == "2,6 → 3+" and m.headerData(FEST, Qt.Orientation.Horizontal) == "a1\nDi 01.09."
    # Spalte löschen (mit Rückfrage)
    monkeypatch.setattr(stunden_tab, "frage", lambda *a, **k: True)
    t.spalte_loeschen(FEST)
    assert len(m.spalten) == 1 and m.data(m.index(0, 3)) == "3,0 → 3"
