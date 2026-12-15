"""Bewertungsraster in der Oberfläche: Spalte anlegen, bewerten, übertragen, Zettel drucken, Vorlagen bearbeiten,
Liste für die Werkzeugkiste."""

import json
from datetime import date

import pytest
from PySide6.QtCore import Qt
from PySide6.QtTest import QTest

from notenverwaltung.modell.raster import STANDARD_VORLAGEN, Vorlagen
from notenverwaltung.modell.stammdaten import Lerngruppe, Stammdaten
from notenverwaltung.modell.stunden import Stunden
from notenverwaltung.speicher.datenbank import Datenbank
from notenverwaltung.speicher.krypto import KdfParameter

D1 = date(2026, 9, 1)


@pytest.fixture
def welt(tmp_path):
    db, _ = Datenbank.neu(tmp_path / "ui", "Testpasswort1", KdfParameter(1, 1, 1024))
    sd = Stammdaten(db.verbindung)
    jahr = sd.lege_schuljahr_an("2026/27", date(2026, 8, 1), date(2027, 2, 1), date(2027, 7, 31))
    g = sd.lege_lerngruppe_an(Lerngruppe(0, jahr.id, "IF 9", "Informatik", "kurs", 9, "IF", schriftlich=False))
    ids = [sd.lege_schueler_an(jahr.id, n, v, "9a").id
           for n, v in (("Adler", "Ada"), ("Becker", "Ben"), ("Celik", "Cem"), ("Demir", "Ada"))]
    sd.fuege_hinzu(g.id, ids)
    yield db, sd, jahr, g, ids
    db.schliessen(speichern=False)


def _tab(welt):
    from notenverwaltung.ui.seiten.stunden_tab import StundenTab

    db, sd, jahr, g, ids = welt
    t = StundenTab()
    t.resize(1200, 500)
    t.show()
    t.zeige(sd, jahr, g)
    t.zeitraum.setCurrentIndex(t.zeitraum.count() - 1)          # ganzes Schuljahr
    t.datum.setze(D1)
    return t


def _rasterspalte(t, monkeypatch, vorlage="Referat / Präsentation"):
    from notenverwaltung.ui.seiten.stunden_tab import SpaltenDialog

    def ausfuehren(d):
        assert d.art.currentData() == "raster" and d.vorlage_zeile.isVisibleTo(d)
        d.vorlage.setCurrentIndex(d.vorlage.findText(vorlage))
        d.text.setText("")
        d._vorlage_gewaehlt()
        assert "Punkte" in d.vorlage_info.text()
        d._ok()
        return True

    monkeypatch.setattr(SpaltenDialog, "exec", ausfuehren)
    t.k_raster.click()


def test_spalte_bewerten_und_anzeige(app, welt, monkeypatch):
    from notenverwaltung.ui import raster_dialoge
    from notenverwaltung.ui.seiten.stunden_tab import FEST

    db, sd, jahr, g, ids = welt
    t = _tab(welt)
    m = t.modell
    _rasterspalte(t, monkeypatch)
    sp = m.spalten[0]
    assert sp.ist_raster and sp.bezeichnung == "Referat" and sp.raster.name == "Referat / Präsentation"
    assert m.headerData(FEST, Qt.Orientation.Horizontal) == "Referat\nDi 01.09."
    assert not (m.flags(m.index(0, FEST)) & Qt.ItemFlag.ItemIsEditable)
    n = len(sp.raster.kriterien)

    def bewerten(d):
        assert d.name.text() == "Ada Adler" and "Person 1 von 4" in d.fortschritt.text()
        d.tabelle.setFocus()
        d.tabelle.setCurrentCell(0, 1)
        QTest.keyClicks(d.tabelle, "4" * n)                          # überall die beste Stufe
        assert "Note <b>1+</b>" in d.summe.text() or "Note <b>1</b>" in d.summe.text()
        d.weiter()
        assert d.name.text() == "Ben Becker"
        d.tabelle._klick(0, 2)                                       # Inhalt: Stufe 2
        d.tabelle._klick(0, 2)                                       # nochmals = abwählen
        assert d.tabelle.wahl[0] is None
        for r in range(n):
            d.tabelle._klick(r, 2)
        d.note.setText("3-")
        d.kommentar.setPlainText("Vortrag frei üben")
        d.weiter()
        d.tabelle._klick(0, 4)
        d.tabelle._klick(1, 3)                                       # nur 2 Kriterien → unvollständig
        d.weiter()
        d.note.setText("quatsch")
        d.note.textEdited.emit("quatsch")
        d.weiter()
        assert "keine Note" in d.meldung.text() and d.name.text() == "Ada Demir"
        d.note.setText("")
        d.note.textEdited.emit("")
        d.close()
        return 0

    monkeypatch.setattr(raster_dialoge.RasterBewertenDialog, "exec", bewerten)
    t.raster.setCurrentIndex(m.index(0, FEST))
    t.raster.setFocus()
    QTest.keyClick(t.raster, Qt.Key.Key_Return)                      # Enter öffnet den Dialog
    assert m.data(m.index(0, FEST)).startswith("1")
    assert m.data(m.index(1, FEST)) == "3- ✎"
    assert m.data(m.index(2, FEST)) == f"2/{n}"
    assert m.data(m.index(3, FEST)) == ""
    tipp = m.data(m.index(1, FEST), Qt.ItemDataRole.ToolTipRole)
    assert "Note festgesetzt: 3-" in tipp and "Vortrag frei üben" in tipp and "Inhalt:" in tipp
    assert "noch keine Note" in m.data(m.index(2, FEST), Qt.ItemDataRole.ToolTipRole)
    # Durchschnitt nutzt die Note
    assert m.data(m.index(1, 3)).endswith("→ 3-")
    # Entf löscht Note und Stufen
    t.raster.setCurrentIndex(m.index(2, FEST))
    QTest.keyClick(t.raster, Qt.Key.Key_Delete)
    assert m.data(m.index(2, FEST)) == "" and Stunden(db.verbindung).bewertung(sp.id, ids[2]) is None


def test_uebertragen_und_zettel(app, welt, monkeypatch, tmp_path):
    from notenverwaltung.ausgabe.seite import als_pdf, vorschau
    from notenverwaltung.ui import raster_dialoge, vorschau_dialog
    from notenverwaltung.ui.seiten.stunden_tab import FEST

    db, sd, jahr, g, ids = welt
    t = _tab(welt)
    m = t.modell
    _rasterspalte(t, monkeypatch, "Projekt (Gruppenarbeit)")
    sp = m.spalten[0]

    def uebertragen_exec(d):
        for i in range(d.liste.count()):
            d.liste.item(i).setCheckState(Qt.CheckState.Checked)
        return True

    def bewerten(d):
        for r in range(len(sp.raster.kriterien)):
            d.tabelle._klick(r, 3)
        d.kommentar.setPlainText("Gut zusammengearbeitet")
        d.uebertragen()
        assert "Auf 3 Personen übertragen" in d.meldung.text()
        d.close()
        return 0

    monkeypatch.setattr(raster_dialoge.UebertragenDialog, "exec", uebertragen_exec)
    monkeypatch.setattr(raster_dialoge.RasterBewertenDialog, "exec", bewerten)
    t.bewerten(m.index(0, FEST))
    bew = Stunden(db.verbindung).bewertungen(g.id)
    assert all(bew[(sid, sp.id)].kommentar == "Gut zusammengearbeitet" for sid in ids)
    assert len({bew[(sid, sp.id)].note for sid in ids}) == 1

    monkeypatch.setattr(vorschau_dialog.VorschauDialog, "exec", lambda self: 0)
    t.rueckmeldezettel(sp)
    a = t._zettel_dialog.ausgabe
    assert a.seitenzahl() == 2                                       # 4 Zettel, je 2 auf einer Seite
    assert not vorschau(a, 1).isNull()
    pdf = als_pdf(a, tmp_path / "zettel.pdf")
    assert pdf.stat().st_size > 5000
    # einzeln je Seite
    from PySide6.QtWidgets import QCheckBox

    zwei = next(c for c in t._zettel_dialog.findChildren(QCheckBox) if c.text().startswith("Zwei"))
    zwei.setChecked(False)
    assert t._zettel_dialog.ausgabe.seitenzahl() == 4


def test_vorlagen_dialog(app, welt, monkeypatch):
    from notenverwaltung.ui import raster_dialoge
    from notenverwaltung.ui.raster_dialoge import VorlagenDialog

    db, *_ = welt
    vl = Vorlagen(db.verbindung)
    d = VorlagenDialog(vl)
    assert d.liste.count() == len(STANDARD_VORLAGEN) and d.name.text() == STANDARD_VORLAGEN[0][0]
    monkeypatch.setattr(raster_dialoge, "frage", lambda *a, **k: False)
    d.neu()
    d.name.setText("Lesetagebuch")
    d.stufen.setValue(3)
    assert d.tabelle.columnCount() == 5
    d.tabelle.item(1, 0).setText("Vollständigkeit")
    for j, t in enumerate(("fehlt", "teilweise", "vollständig")):
        d.tabelle.item(1, 2 + j).setText(t)
    d.kriterium_hinzu()
    d.tabelle.item(2, 0).setText("Gestaltung")
    d.tabelle.item(2, 1).setText("0,5")
    d.tabelle.item(0, 2).setText("x")
    assert not d.speichern() and "Punkte je Stufe" in d.meldung.text()
    d.tabelle.item(0, 2).setText("0")
    assert d.speichern()
    neu = next(v for v in vl.alle() if v.name == "Lesetagebuch")
    assert [k.titel for k in neu.raster.kriterien] == ["Vollständigkeit", "Gestaltung"]
    assert neu.raster.kriterien[1].gewicht == 0.5 and [s.punkte for s in neu.raster.kriterien[0].stufen] == [0, 1, 2]
    # verschieben und löschen
    d.tabelle.setCurrentCell(2, 0)
    d._verschiebe(-1)
    assert d.speichern() and [k.titel for k in vl.hole(neu.id).raster.kriterien] == ["Gestaltung", "Vollständigkeit"]
    monkeypatch.setattr(raster_dialoge, "frage", lambda *a, **k: True)
    d.loeschen()
    assert "Lesetagebuch" not in [v.name for v in vl.alle()]
    d.close()


def test_liste_fuer_werkzeugkiste(app, welt, monkeypatch, tmp_path):
    from PySide6.QtWidgets import QDialog, QFileDialog

    from notenverwaltung.ui.seiten.stammdaten_seiten import LerngruppeSeite

    db, sd, jahr, g, ids = welt
    seite = LerngruppeSeite()
    seite.zeige(sd, jahr, g)
    ziel = tmp_path / "liste.json"
    monkeypatch.setattr(QDialog, "exec", lambda self: 1)
    monkeypatch.setattr(QFileDialog, "getSaveFileName", staticmethod(lambda *a, **k: (str(ziel), "")))
    seite.liste_fuer_werkzeugkiste()
    daten = json.loads(ziel.read_text(encoding="utf-8"))
    assert daten["format"] == "werkzeugkiste-liste-1" and daten["name"] == "IF 9"
    assert sorted(p["name"] for p in daten["personen"]) == ["Ada A.", "Ada D.", "Ben B.", "Cem C."]
    assert "note" not in ziel.read_text(encoding="utf-8").lower()
