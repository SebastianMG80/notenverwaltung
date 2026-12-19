"""Zusatzaufgaben (Format 16): Punkte zählen zur Summe, nicht zur Höchstpunktzahl."""

import shutil
import subprocess
from datetime import date
from pathlib import Path

import pytest

from notenverwaltung.ausgabe.abschnitte import AVERY_3424, Notenabschnitte
from notenverwaltung.ausgabe.punkteliste import Punkteliste
from notenverwaltung.ausgabe.rueckmeldebogen import Rueckmeldebogen
from notenverwaltung.ausgabe.seite import als_pdf, vorschau
from notenverwaltung.modell.arbeiten import ArbeitFehler, Arbeiten, hoechstpunkte_von
from notenverwaltung.modell.noten import Notenschluessel
from notenverwaltung.modell.rueckmeldung import staerken_und_uebungsbedarf
from notenverwaltung.modell.stammdaten import Lerngruppe, Stammdaten
from notenverwaltung.speicher.datenbank import Datenbank

PDFTEXT = shutil.which("pdftotext")


def text(pfad) -> str:
    roh = subprocess.run(["pdftotext", "-enc", "UTF-8", "-layout", str(pfad), "-"],
                         capture_output=True).stdout.decode("utf-8", "replace")
    return " ".join(roh.split())


@pytest.fixture
def arbeit(app, tmp_path, schnelle_kdf):
    """Mathe 6: Aufgaben 1 und 2 (je 10 Punkte) und Zusatzaufgabe Z (4 Punkte)."""
    db, _ = Datenbank.neu(tmp_path / "z", "Testpasswort1")
    sd = Stammdaten(db.verbindung)
    jahr = sd.lege_schuljahr_an("2026/27", date(2026, 8, 1), date(2027, 2, 1), date(2027, 7, 31))
    g = sd.lege_lerngruppe_an(Lerngruppe(0, jahr.id, "M 6a", "Mathematik", "klasse", 6, "M"))
    ids = [sd.lege_schueler_an(jahr.id, n, "V", "6a").id for n in ("Adler", "Brandt", "Celik", "Dorn")]
    sd.fuege_hinzu(g.id, ids)
    ar = Arbeiten(db.verbindung)
    a = ar.lege_arbeit_an(g.id, "Klassenarbeit Dezimalzahlen", date(2026, 12, 14), rueckgabe=date(2026, 12, 18))
    ar.setze_aufgaben(a.id, [(None, "1", 10, "Schriftlich rechnen", ""), (None, "2", 10, "Winkel messen", ""),
                             (None, "Z", 4, "Einkauf für die Klassenfahrt", "6,75 € · 24 = 162,00 €", True)])
    x1, x2, z = ar.aufgaben(a.id)
    for sid, (p1, p2, pz) in zip(ids, ((10, 8, 4), (9, 3, 3), (6, 6, None), (2, None, 4))):
        ar.setze_punkte(x1.id, sid, p1)
        if p2 is not None:
            ar.setze_punkte(x2.id, sid, p2)
        if pz is not None:
            ar.setze_punkte(z.id, sid, pz)
    yield db, ar, a, ids
    db.schliessen(speichern=False)


def test_hoechstpunkte_summe_und_note(arbeit):
    db, ar, a, ids = arbeit
    aufgaben = ar.aufgaben(a.id)
    assert [x.zusatz for x in aufgaben] == [False, False, True] and aufgaben[2].kopf == "+4"
    assert ar.hoechstpunkte(a.id) == 20 == hoechstpunkte_von(aufgaben)
    e = {x.mitglied.schueler.nachname: x for x in ar.ergebnisse(a.id)}
    k = Notenschluessel.standard("sek1")
    assert k.note(20, 20).kurz == "1" and e["Adler"].summe == 22
    assert e["Adler"].note.kurz == "1+"                     # 110 %: die „1+“ des Standardschlüssels (ab 105 %) ist erreichbar
    assert e["Brandt"].summe == 15 and e["Brandt"].note == k.note(15, 20)               # Zusatz hebt die Note
    assert e["Celik"].summe == 12 and not e["Celik"].unvollstaendig                     # Zusatz leer ist keine Lücke
    assert e["Dorn"].unvollstaendig                                                     # Aufgabe 2 fehlt
    # Zusatzpunkte begrenzt auf ihre eigenen Höchstpunkte
    with pytest.raises(ArbeitFehler):
        ar.setze_punkte(aufgaben[2].id, ids[2], 5)
    # nur Zusatzaufgaben geht nicht
    with pytest.raises(ArbeitFehler):
        ar.setze_aufgaben(a.id, [(x.id, x.bezeichnung, x.max_punkte, x.thema, x.erwartung, True) for x in aufgaben])
    # ohne sechsten Wert bleibt es eine normale Aufgabe; Umschalten auf normal erhöht die Höchstpunktzahl
    ar.setze_aufgaben(a.id, [(x.id, x.bezeichnung, x.max_punkte, x.thema, x.erwartung) for x in aufgaben])
    assert ar.hoechstpunkte(a.id) == 24


def test_rueckmeldung_zusatz_nie_uebungsbedarf(arbeit):
    db, ar, a, ids = arbeit
    aufgaben = ar.aufgaben(a.id)
    brandt = next(x for x in ar.ergebnisse(a.id) if x.mitglied.schueler.id == ids[1])
    gut, ueben = staerken_und_uebungsbedarf(brandt, aufgaben, 80, 50)
    assert "Einkauf für die Klassenfahrt" not in ueben          # 3 von 4 = 75 %: weder stark noch Übungsbedarf
    dorn = next(x for x in ar.ergebnisse(a.id) if x.mitglied.schueler.id == ids[3])
    gut, ueben = staerken_und_uebungsbedarf(dorn, aufgaben, 80, 50)
    assert "Einkauf für die Klassenfahrt" in gut                 # volle Zusatzpunkte: Stärke


def test_ausdrucke(arbeit, tmp_path):
    db, ar, a, ids = arbeit
    liste = Punkteliste(ar, a)
    assert liste.hoechst == 20
    bogen = Rueckmeldebogen(ar, a, nur_mit_note=False)
    assert bogen.hoechst == 20
    for ausgabe in (liste, bogen, Notenabschnitte(ar, a, AVERY_3424, nur_mit_note=False)):
        vorschau(ausgabe, 0, 30)
    if not PDFTEXT:
        return
    t = text(als_pdf(liste, tmp_path / "p.pdf"))
    assert "(+4)" in t
    adler = text(als_pdf(Rueckmeldebogen(ar, a, schueler_ids=[ids[0]]), tmp_path / "a.pdf"))
    celik = text(als_pdf(Rueckmeldebogen(ar, a, schueler_ids=[ids[2]]), tmp_path / "c.pdf"))
    assert "Einkauf für die Klassenfahrt" in adler and "Gesamt 20 22 110 %" in adler
    assert "Einkauf für die Klassenfahrt" not in celik            # Zusatz nur mit Punkten
    zettel = text(als_pdf(Notenabschnitte(ar, a, AVERY_3424, schueler_ids=[ids[2]]), tmp_path / "n.pdf"))
    assert " Z " not in f" {zettel} " and "20" in zettel


def test_aufgaben_editor(app):
    from notenverwaltung.ui.arbeit_dialoge import AufgabenEditor

    ed = AufgabenEditor()
    ed.setze([(None, "1", 10, "", ""), (None, "2", 6, "", "")])
    ed.neue_zusatzaufgabe()
    ed.neue_zusatzaufgabe()
    zeilen = ed.zeilen()
    assert [(z[1], z[5]) for z in zeilen] == [("1", False), ("2", False), ("Z", True), ("Z2", True)]
    assert ed.gesamt.text() == "Gesamt: 16 Punkte (dazu 2 Zusatzpunkte)"
    ed.tabelle.setCurrentCell(2, 0)
    ed._schiebe(-1)                                              # verschieben nimmt das Häkchen mit
    assert [(z[1], z[5]) for z in ed.zeilen()][1] == ("Z", True)


def test_arbeit_dialog_nur_zusatz_abgelehnt(arbeit):
    from notenverwaltung.ui.arbeit_dialoge import ArbeitDialog

    db, ar, a, ids = arbeit
    g = ar.sd.lerngruppe(a.lerngruppe_id)
    jahr = ar.sd.schuljahr(g.schuljahr_id)
    d = ArbeitDialog(ar, jahr, g)
    d.aufgaben.setze([(None, "Z", 4, "", "", True)])
    anzahl = len(ar.arbeiten(g.id))
    d._ok()
    assert "Mindestens eine Aufgabe" in d.meldung.text() and len(ar.arbeiten(g.id)) == anzahl


def test_alte_dateien_ohne_zusatz(tmp_path):
    quelle = Path(__file__).parent / "daten" / "version_1_7_0.nvdb"
    ziel = tmp_path / quelle.name
    shutil.copy2(quelle, ziel)
    db = Datenbank.oeffnen(ziel, "passwort", "Versionsprüfung 2026 – Ärger vermeiden")
    try:
        v = db.verbindung
        assert v.execute("SELECT COUNT(*) FROM aufgabe").fetchone()[0] > 0
        assert v.execute("SELECT COUNT(*) FROM aufgabe WHERE zusatz <> 0").fetchone()[0] == 0
    finally:
        db.schliessen(speichern=False)
