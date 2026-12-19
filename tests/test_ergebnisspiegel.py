"""Ergebnisspiegel (Formular „Ergebnisse der schriftlichen Arbeiten/Klausuren“) – Inhalt, Kopfbild, Druckdialog."""

import shutil
import subprocess
from dataclasses import replace
from datetime import date

import pytest
from PySide6.QtGui import QColor, QImage

from notenverwaltung.ausgabe.ergebnisspiegel import Ergebnisspiegel, daten, ist_defizit
from notenverwaltung.ausgabe.seite import als_pdf, vorschau
from notenverwaltung.modell.arbeiten import Arbeiten
from notenverwaltung.modell.noten import Note, Punkte
from notenverwaltung.modell.stammdaten import Lerngruppe, Stammdaten
from notenverwaltung.speicher.datenbank import Datenbank

PDFTEXT = shutil.which("pdftotext")
HEUTE = date(2026, 12, 19)


def text(pfad) -> str:
    roh = subprocess.run(["pdftotext", "-enc", "UTF-8", "-layout", str(pfad), "-"],
                         capture_output=True).stdout.decode("utf-8", "replace")
    return " ".join(roh.split())


@pytest.fixture
def welt(app, tmp_path, schnelle_kdf):
    db, _ = Datenbank.neu(tmp_path / "e", "Testpasswort1")
    sd = Stammdaten(db.verbindung)
    jahr = sd.lege_schuljahr_an("2026/27", date(2026, 8, 1), date(2027, 2, 1), date(2027, 7, 31))
    ar = Arbeiten(db.verbindung)
    yield db, sd, jahr, ar
    db.schliessen(speichern=False)


def _kurs(sd, jahr, fach, jahrgang, niveau="", namen_klassen=(("A", "9.1"), ("B", "9.2"), ("C", "9.10"), ("D", "9.1"),
                                                             ("E", "9.2"))):
    g = sd.lege_lerngruppe_an(Lerngruppe(0, jahr.id, f"{fach[:2]} {jahrgang}", fach, "kurs", jahrgang,
                                         fach[:1], niveau))
    ids = [sd.lege_schueler_an(jahr.id, n, "V", k).id for n, k in namen_klassen]
    sd.fuege_hinzu(g.id, ids)
    return g, ids


def test_inhalt_mathematik_e_kurs(welt):
    db, sd, jahr, ar = welt
    g, ids = _kurs(sd, jahr, "Mathematik", 9, "E")
    uebung = ar.lege_arbeit_an(g.id, "Übung", date(2026, 9, 1), [("1", 10)])
    ar.aendere_arbeit(replace(uebung, zaehlt=False))
    ar.lege_arbeit_an(g.id, "1. KA", date(2026, 9, 20), [("1", 10)])
    a = ar.lege_arbeit_an(g.id, "2. KA", date(2026, 11, 10), [("1", 20)], thema="Lineare Funktionen")
    x = ar.aufgaben(a.id)[0]
    for sid, p in zip(ids, (19, 9, 3)):          # Noten 1, 5, 6 (Standardschlüssel)
        ar.setze_punkte(x.id, sid, p)
    ar.setze_teilnahme(a.id, ids[3], status="nachschreiben")        # D: keine Punkte → INFO
    sd.abgang(ids[4], jahr.id, date(2026, 12, 1))                  # E: ausgetreten → nicht in INFO
    d = daten(ar, a, "Muster", HEUTE)
    assert (d.fach, d.fachlehrer, d.kurs, d.klassen) == ("Mathematik", "Muster", "E", "9.1 / 9.2 / 9.10")
    assert (d.unterrichtseinheit, d.termin, d.nummer) == ("Lineare Funktionen", "10.11.2026", "2")   # Übung zählt nicht
    assert d.mitgeschrieben == 3 and d.fehlende == ["D, V"]
    noten = [e.note for e in ar.ergebnisse(a.id) if e.note is not None]
    assert sum(d.anzahl.values()) == 3 and d.anzahl[1] == 1 and d.anzahl[6] == 1
    assert d.schnitt == sum(n.stufe for n in noten) / 3
    assert d.defizite == pytest.approx(sum(1 for n in noten if n.stufe >= 5) / 3 * 100)
    assert daten(ar, uebung, "", HEUTE).nummer == ""


def test_fach_und_kurs_regeln(welt):
    db, sd, jahr, ar = welt
    m6, _ = _kurs(sd, jahr, "Mathematik", 6, "", (("F", "6.1"),))
    inf, _ = _kurs(sd, jahr, "Informatik", 9, "", (("G", "9.3"), ("H", "9.4")))
    a6 = ar.lege_arbeit_an(m6.id, "KA", date(2026, 10, 1), [("1", 10)])
    ai = ar.lege_arbeit_an(inf.id, "KA", date(2026, 10, 1), [("1", 10)])
    assert (daten(ar, a6).fach, daten(ar, a6).kurs, daten(ar, a6).klassen) == ("Mathematik", "", "6.1")
    d = daten(ar, ai)
    assert (d.fach, d.kurs, d.klassen) == ("WP Informatik", "WP Inf", "9.3 / 9.4")
    assert d.mitgeschrieben == 0 and d.schnitt is None and d.fehlende == ["G, V", "H, V"]


def test_defizite_nach_jahrgang():
    assert ist_defizit(Note.aus_kurz("5+"), 9) and not ist_defizit(Note.aus_kurz("4-"), 9)
    assert ist_defizit(Punkte.aus_punkte(3), 11) and not ist_defizit(Punkte.aus_punkte(4), 11)
    assert ist_defizit(Punkte.aus_punkte(4), 12) and not ist_defizit(Punkte.aus_punkte(5), 13)


def test_formular_mit_und_ohne_kopfbild(welt, tmp_path):
    from notenverwaltung.ui.angaben_dialog import AngabenDialog

    db, sd, jahr, ar = welt
    g, ids = _kurs(sd, jahr, "Informatik", 9)
    a = ar.lege_arbeit_an(g.id, "1. Kursarbeit", date(2026, 11, 10), [("1", 10)], thema="Automaten mit Kara")
    ar.setze_punkte(ar.aufgaben(a.id)[0].id, ids[0], 9)
    db.setze_meta("druck_schule", "Gesamtschule Musterstadt")
    db.setze_meta("druck_lehrkraft", "Herr Muster (MU)")
    ohne = Ergebnisspiegel(ar, a)
    assert ohne.kopfbild is None and ohne.d.fachlehrer == "Herr Muster (MU)"
    vorschau(ohne, 0, 30)
    # Kopfbild und Name auf Formularen über den Dialog
    bild = QImage(400, 60, QImage.Format.Format_RGB32)
    bild.fill(QColor("#3050d0"))
    pfad = tmp_path / "kopf.png"
    bild.save(str(pfad))
    dlg = AngabenDialog(db)
    assert not dlg.lade_bild(str(tmp_path / "fehlt.png"))
    assert dlg.lade_bild(str(pfad)) and dlg.k_weg.isEnabled()
    dlg.formularname.setText(" Muster ")
    dlg._ok()
    assert db.meta("druck_formularname") == "Muster" and db.meta("druck_kopfbild")
    mit = Ergebnisspiegel(ar, a)
    assert mit.kopfbild is not None and mit.d.fachlehrer == "Muster"
    bild_seite = vorschau(mit, 0, 30)
    if PDFTEXT:
        t = text(als_pdf(mit, tmp_path / "e.pdf"))
        for erwartet in ("Ergebnisse der schriftlichen Arbeiten/Klausuren", "WP Informatik", "Muster", "WP Inf",
                         "Automaten mit Kara", "10.11.2026", "9.1 / 9.2 / 9.10", "Notenspiegel", "Defizite",
                         "in Klasse 12 – 13"):
            assert erwartet in t, erwartet
        assert "Gesamtschule Musterstadt" not in t            # mit Bild steht der Name nicht zusätzlich da
    assert bild_seite is not None
    # Entfernen
    dlg2 = AngabenDialog(db)
    dlg2._entfernen()
    dlg2._ok()
    assert db.meta("druck_kopfbild") == "" and Ergebnisspiegel(ar, a).kopfbild is None


def test_druckdialog(welt):
    from notenverwaltung.ui.druck import DruckDialog

    db, sd, jahr, ar = welt
    g, ids = _kurs(sd, jahr, "Mathematik", 7, "G")
    a = ar.lege_arbeit_an(g.id, "1. KA", date(2026, 10, 6), [("1", 10)])
    d = DruckDialog(ar, a)
    d.art_spiegel.setChecked(True)
    assert isinstance(d.baue_ausgabe(), Ergebnisspiegel) and not d.klassenwahl.isEnabled()
    assert d._dateiname().startswith("Ergebnisspiegel Ma 7 ")
    assert d.baue_ausgabe().d.kurs == "G"
