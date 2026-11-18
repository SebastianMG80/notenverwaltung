"""Runde 4: Notenübersicht mit Einzelnoten, Arbeitenübersicht (A4 hoch), Kurse nach Klassen (Ausdrucke und Filter)."""

import shutil
import subprocess
from dataclasses import replace
from datetime import date

import pytest

from notenverwaltung.ausgabe.arbeitenuebersicht import ArbeitenOptionen, Arbeitenuebersicht
from notenverwaltung.ausgabe.klassen import JE_KLASSE, Zusammen, klassen, klassen_schluessel, nach_klassen
from notenverwaltung.ausgabe.muendliche_liste import MuendlicheListe
from notenverwaltung.ausgabe.notenuebersicht import Notenuebersicht, UebersichtOptionen, kurztitel
from notenverwaltung.ausgabe.punkteliste import Punkteliste
from notenverwaltung.ausgabe.seite import als_pdf, vorschau
from notenverwaltung.modell.arbeiten import Arbeiten
from notenverwaltung.modell.muendlich import Muendlich
from notenverwaltung.modell.noten import Note
from notenverwaltung.modell.stammdaten import Lerngruppe, Stammdaten
from notenverwaltung.modell.zeugnis import Zeugnis
from notenverwaltung.speicher.datenbank import Datenbank

PDFTEXT = shutil.which("pdftotext")


def text(pfad) -> str:
    roh = subprocess.run(["pdftotext", "-enc", "UTF-8", "-layout", str(pfad), "-"],
                         capture_output=True).stdout.decode("utf-8", "replace")
    return " ".join(roh.split())


@pytest.fixture
def kurs(app, tmp_path, schnelle_kdf):
    """Kurs aus 9.2 (4 Personen) und 9.10 (3 Personen), zwei Arbeiten im 1. Hj., eine im 2. Hj. (zählt nicht)."""
    db, _ = Datenbank.neu(tmp_path / "k", "Testpasswort1")
    sd = Stammdaten(db.verbindung)
    jahr = sd.lege_schuljahr_an("2026/27", date(2026, 8, 1), date(2027, 2, 1), date(2027, 7, 31))
    g = sd.lege_lerngruppe_an(Lerngruppe(0, jahr.id, "TC 9", "Technik", "kurs", 9, "TC"))
    ids = [sd.lege_schueler_an(jahr.id, n, "V", k).id for n, k in
           (("Adler", "9.2"), ("Brandt", "9.10"), ("Celik", "9.2"), ("Dorn", "9.10"), ("Ernst", "9.2"),
            ("Fuchs", "9.10"), ("Graf", "9.2"))]
    sd.fuege_hinzu(g.id, ids)
    ar = Arbeiten(db.verbindung)
    a1 = ar.lege_arbeit_an(g.id, "1. Klassenarbeit", date(2026, 9, 29), [("1", 20)])
    a2 = ar.lege_arbeit_an(g.id, "2. Klassenarbeit", date(2026, 11, 24), [("1", 20)])
    a3 = ar.lege_arbeit_an(g.id, "Test", date(2027, 3, 2), [("1", 20)])
    ar.aendere_arbeit(replace(a3, zaehlt=False))
    # Punkte: 20 → 1, 15 → 2/3, 9 → 4/5, 3 → 6 (Standardschlüssel)
    for a, punkte in ((a1, (20, 3, 15, 9, 3, 18, 12)), (a2, (19, 4, 14, 2, 11, None, 17)),
                      (a3, (10, 10, 10, 10, 10, 10, 10))):
        x = ar.aufgaben(a.id)[0]
        for sid, p in zip(ids, punkte):
            if p is not None:
                ar.setze_punkte(x.id, sid, p)
    ar.setze_teilnahme(a2.id, ids[5], status="nachschreiben")
    mu = Muendlich(db.verbindung)
    z = mu.zeitraeume(g.id)
    for sid, n in zip(ids, ("2", "3", "2-", "4", "1", "3+", "2")):
        mu.setze_note(z[0].id, sid, Note.aus_kurz(n))
    yield db, sd, jahr, g, ids, ar, (a1, a2, a3)
    db.schliessen(speichern=False)


def test_klassen_sortierung():
    assert sorted(["9.10", "9.2", "10a", "9b", "9a"], key=klassen_schluessel) == ["9.2", "9.10", "9a", "9b", "10a"]
    assert kurztitel("1. Klassenarbeit") == "1. KA" and kurztitel("2. Quartal") == "2. Qu."


def test_nach_klassen_und_zusammen(kurs):
    db, sd, jahr, g, ids, ar, (a1, a2, a3) = kurs
    alle = klassen(sd.mitglieder(g.id))
    assert alle == ["9.2", "9.10"]
    fabrik = lambda kl: Punkteliste(ar, a1, klasse=kl)               # noqa: E731
    assert nach_klassen(fabrik, None, alle).titel == "Punkteliste TC 9 – 1. Klassenarbeit"
    nur = nach_klassen(fabrik, "9.10", alle)
    assert nur.titel.endswith("– Klasse 9.10") and len(nur.zeilen) == 3 and nur.spiegel.gesamt == 3
    je = nach_klassen(fabrik, JE_KLASSE, alle)
    assert isinstance(je, Zusammen) and je.seitenzahl() == 2 and je.quer
    assert je.teil_und_seite(1)[0].klasse == "9.10"
    je.schrift, je.kopfzeile = "DejaVu Sans", "Schule · Lehrkraft"
    vorschau(je, 1, 30)
    assert je.teile[1].kopfzeile == "Schule · Lehrkraft"            # Einstellungen gehen an die Teile
    assert nach_klassen(fabrik, JE_KLASSE, ["9.2"]).titel.endswith("– Klasse 9.2")   # eine Klasse: kein Umweg


def test_notenuebersicht_mit_einzelnoten(kurs, tmp_path):
    db, sd, jahr, g, ids, ar, arbeiten = kurs
    zg = Zeugnis(db.verbindung)
    ohne = Notenuebersicht(zg, g.id, UebersichtOptionen(halbjahr=1))
    mit = Notenuebersicht(zg, g.id, UebersichtOptionen(halbjahr=1, einzelnoten=True))
    assert not any(k.startswith("e:") for _, k, _ in ohne.spalten)
    einzel = [k for _, k, _ in mit.spalten if k.startswith("e:")]
    assert len(einzel) == 4                                        # 2 Arbeiten + 2 mündliche Zeiträume des 1. Hj.
    # Reihenfolge: Einzelnoten des 1. Quartals vor Q1, die des 2. Quartals vor dem Halbjahr
    keys = [k for _, k, _ in mit.spalten]
    assert keys.index(f"e:arbeit:{arbeiten[0].id}") < keys.index("f:q1") < keys.index(f"e:arbeit:{arbeiten[1].id}")
    assert keys.index(f"e:arbeit:{arbeiten[1].id}") < keys.index("f:hj1")
    zeile = next(z for z in mit.zeilen if z.mitglied.schueler.id == ids[5])
    assert mit._wert(zeile, f"e:arbeit:{arbeiten[1].id}") == ("n. s.", False)
    assert sum(b for _, _, b in mit.spalten) <= 273.01
    # ganzes Jahr: die nicht zählende Arbeit des 2. Hj. erscheint grau
    jahr_ = Notenuebersicht(zg, g.id, UebersichtOptionen(einzelnoten=True))
    e = jahr_.einzelwerte[(f"arbeit:{arbeiten[2].id}", ids[0])]
    assert e.leise and sum(b for _, _, b in jahr_.spalten) <= 273.01
    vorschau(jahr_, 0, 30)
    if PDFTEXT:
        t = text(als_pdf(mit, tmp_path / "n.pdf"))
        assert "1. KA" in t and "Einzelnoten:" in t


def test_notenuebersicht_sehr_viele_einzelnoten_passt(kurs):
    db, sd, jahr, g, ids, ar, arbeiten = kurs
    for i in range(14):
        ar.lege_arbeit_an(g.id, f"Test {i + 1}", date(2026, 9, 1 + i), [("1", 10)])
    zg = Zeugnis(db.verbindung)
    u = Notenuebersicht(zg, g.id, UebersichtOptionen(einzelnoten=True))
    assert sum(b for _, _, b in u.spalten) <= 273.01 and not any(k == "bem" for _, k, _ in u.spalten)
    vorschau(u, 0, 30)


def test_notenuebersicht_je_klasse(kurs):
    db, sd, jahr, g, ids, ar, arbeiten = kurs
    zg = Zeugnis(db.verbindung)
    zg.uebernimm_vorschlaege(g.id, "q1")
    o = UebersichtOptionen(halbjahr=1)
    je = nach_klassen(lambda kl: Notenuebersicht(zg, g.id, o, kl), JE_KLASSE, ["9.2", "9.10"])
    a, b = je.teile
    assert [z.mitglied.klasse for z in a.zeilen] == ["9.2"] * 4 and len(b.zeilen) == 3
    assert a.titel == "Notenübersicht TC 9 – 1. Halbjahr – Klasse 9.2"
    assert je.seitenzahl() == a.seitenzahl() + b.seitenzahl()


def test_arbeitenuebersicht(kurs, tmp_path):
    db, sd, jahr, g, ids, ar, (a1, a2, a3) = kurs
    u = Arbeitenuebersicht(ar, g.id)
    assert not u.quer and [a.id for a in u.arbeiten] == [a1.id, a2.id, a3.id]
    assert u.zellen[(ids[5], a2.id)] == ("n. s.", True)
    assert u.zellen[(ids[0], a3.id)][1]                                  # zählt nicht → grau
    s1 = u.spiegel[a1.id]
    noten = [e.note for e in ar.ergebnisse(a1.id)]
    unter = sum(1 for n in noten if n.stufe >= 5)
    assert s1.gesamt == 7 and u._unter(a1) == unter and round(s1.anteil_unter_4) == round(unter / 7 * 100)
    assert u.seitenzahl() == 1
    # Halbjahr und Klasse
    h1 = Arbeitenuebersicht(ar, g.id, ArbeitenOptionen(halbjahr=1), "9.10")
    assert [a.id for a in h1.arbeiten] == [a1.id, a2.id] and len(h1.mitglieder) == 3
    assert h1.spiegel[a1.id].gesamt == 3 and h1.spiegel[a2.id].gesamt == 2      # Fuchs schreibt nach
    assert h1.titel == "Arbeitenübersicht TC 9 – 1. Halbjahr – Klasse 9.10"
    vorschau(h1, 0, 30)
    if PDFTEXT:
        t = text(als_pdf(u, tmp_path / "a.pdf"))
        for erwartet in ("Notenspiegel", "Note 1 (sehr gut)", "Anzahl schlechter als 4-", "Anteil schlechter als 4-",
                         "zählt nicht", "Adler, V"):
            assert erwartet in t, erwartet


def test_arbeitenuebersicht_ohne_arbeiten_und_viele(kurs):
    db, sd, jahr, g, ids, ar, arbeiten = kurs
    leer = Arbeitenuebersicht(ar, g.id, ArbeitenOptionen(halbjahr=2), "9.2")
    assert len(leer.arbeiten) == 1
    for i in range(20):
        ar.lege_arbeit_an(g.id, f"Vokabeltest {i + 1}", date(2026, 10, 1 + i), [("1", 10)])
    viele = Arbeitenuebersicht(ar, g.id)
    assert viele.breite <= 186.01 and viele.spalte_b >= 5.5                # 23 Arbeiten passen noch
    vorschau(viele, 0, 30)


def test_muendliche_liste_nach_klasse(kurs):
    db, sd, jahr, g, ids, ar, arbeiten = kurs
    m = MuendlicheListe(Muendlich(db.verbindung), g.id, klasse="9.2")
    assert [x.klasse for x in m.mitglieder] == ["9.2"] * 4 and m.titel.endswith("– Klasse 9.2")


# ---- Oberfläche --------------------------------------------------------------------------------------

def test_klassenfilter_in_der_lerngruppe(kurs):
    from notenverwaltung.ui.seiten.stammdaten_seiten import LerngruppeSeite

    db, sd, jahr, g, ids, ar, arbeiten = kurs
    s = LerngruppeSeite()
    s.show()
    s.zeige(sd, jahr, g)
    assert s.klasse_wahl.isVisible() and [s.klasse_wahl.itemText(i) for i in range(s.klasse_wahl.count())] == \
        ["alle", "9.2", "9.10"]
    assert len(s.noten.zeilen) == 7
    s.klasse_wahl.setCurrentIndex(2)                                   # 9.10
    assert [z.mitglied.klasse for z in s.noten.zeilen] == ["9.10"] * 3
    assert len(s.muendlich.modell.mitglieder) == 3 and len(s.stunden.modell.mitglieder) == 3
    assert {e.mitglied.klasse for e in s.arbeiten.modell.ergebnisse} == {"9.10"}
    assert s.arbeiten.klasse == "9.10"
    s.zeige(sd, jahr, g)                                               # gleiche Gruppe: Filter bleibt
    assert s.klasse_wahl.currentData() == "9.10"
    # Klassengruppe (nur eine Klasse): kein Filter
    k = sd.lege_lerngruppe_an(Lerngruppe(0, jahr.id, "D 9.2", "Deutsch", "klasse", 9, "D"))
    sd.uebernimm_klasse(k.id, "9.2")
    s.zeige(sd, jahr, k)
    assert not s.klasse_wahl.isVisible() and s.noten.klasse is None


def test_druckdialoge_mit_klassenwahl(kurs, monkeypatch):
    from notenverwaltung.ui.druck import DruckDialog
    from notenverwaltung.ui.seiten.arbeiten_tab import ArbeitenTab
    from notenverwaltung.ui.vorschau_dialog import VorschauDialog

    db, sd, jahr, g, ids, ar, (a1, a2, a3) = kurs
    d = DruckDialog(ar, a1, klasse="9.2")
    assert d.klassenwahl.noetig and d.klassenwahl.wert() == "9.2"
    assert d.baue_ausgabe().titel.endswith("– Klasse 9.2") and "9.2" in d._dateiname()
    d.klassenwahl.setCurrentIndex(d.klassenwahl.findData(JE_KLASSE))
    d.art_abschnitte.setChecked(True)
    d.startplatz.setValue(3)
    je = d.baue_ausgabe()
    assert isinstance(je, Zusammen) and je.teile[0].startplatz == 2 and je.teile[1].startplatz == 0
    assert "je Klasse" in d._dateiname()
    d.art_analyse.setVisible(True)
    d.art_analyse.setChecked(True)
    assert not isinstance(d.baue_ausgabe(), Zusammen)                 # Analyse ohne Namen: nicht getrennt
    # Arbeitenübersicht aus dem Reiter
    monkeypatch.setattr(VorschauDialog, "exec", lambda self: 0)
    t = ArbeitenTab()
    t.klasse = "9.10"
    t.zeige(sd, jahr, g)
    t.uebersicht()
    v = t._uebersichtdialog
    assert v.ausgabe.titel == "Arbeitenübersicht TC 9 – ganzes Schuljahr – Klasse 9.10"
    assert v.dateiname() == "Arbeiten TC 9 9.10 2026-27.pdf"


def test_noten_druck_mit_einzelnoten_aus_ansicht(kurs, monkeypatch):
    from notenverwaltung.ui.seiten.noten_tab import NotenTab
    from notenverwaltung.ui.vorschau_dialog import VorschauDialog

    db, sd, jahr, g, ids, ar, arbeiten = kurs
    monkeypatch.setattr(VorschauDialog, "exec", lambda self: 0)
    t = NotenTab()
    t.zeige(sd, jahr, g)
    t.ansicht.setCurrentIndex(t.ansicht.findData(True))
    t.drucken()
    a = t._druckdialog.ausgabe
    assert a.o.einzelnoten and a.einzel
    assert t._druckdialog.dateiname() == "Notenübersicht TC 9 2026-27.pdf"


# ---- Klassenübersicht (alle Fächer einer Klasse, Blöcke je Fach) ------------------------------------------

def test_klassenuebersicht_bloecke_je_fach(kurs, tmp_path):
    from notenverwaltung.ausgabe.klassenuebersicht import BLOCKKOPF, Klassenuebersicht, klassen_im_jahr
    from notenverwaltung.ausgabe.notenuebersicht import HOEHE, RAND

    db, sd, jahr, g, ids, ar, arbeiten = kurs
    d = sd.lege_lerngruppe_an(Lerngruppe(0, jahr.id, "D 9.2", "Deutsch", "klasse", 9, "D"))
    sd.uebernimm_klasse(d.id, "9.2")
    zg = Zeugnis(db.verbindung)
    assert klassen_im_jahr(zg, jahr.id) == ["9.2", "9.10"]
    k = Klassenuebersicht(zg, jahr.id, "9.2", UebersichtOptionen(halbjahr=1, einzelnoten=True))
    assert [b.gruppe.bezeichnung for b in k.bloecke] == ["D 9.2", "TC 9"]          # nach Fach sortiert
    assert all(z.mitglied.klasse == "9.2" for b in k.bloecke for z in b.zeilen)
    assert len(k.bloecke[1].zeilen) == 4 and k.einzel and k.seitenzahl() == 1
    assert k.titel == "Klassenübersicht 9.2 – 1. Halbjahr"
    nur = Klassenuebersicht(zg, jahr.id, "9.10")
    assert [b.gruppe.bezeichnung for b in nur.bloecke] == ["TC 9"]
    leer = Klassenuebersicht(zg, jahr.id, "5a")
    assert leer.bloecke == [] and leer.seitenzahl() == 1
    vorschau(leer, 0, 30)
    # viele Personen: Blöcke laufen über Seiten, nichts ragt über den unteren Rand
    neue = [sd.lege_schueler_an(jahr.id, f"Zusatz{i:02d}", "V", "9.2").id for i in range(40)]
    sd.fuege_hinzu(d.id, neue)
    gross = Klassenuebersicht(Zeugnis(db.verbindung), jahr.id, "9.2", UebersichtOptionen(einzelnoten=True))
    assert gross.seitenzahl() >= 2
    unten = RAND + HOEHE
    for seite in gross._seiten:
        for teil in seite:
            if teil.art == "tabelle":
                assert teil.y + teil.block.tkopf + len(teil.zeilen) * 6.0 <= unten + 0.01
                assert len(teil.zeilen) >= 3                          # keine einzelnen Namen auf einer Seite
            if teil.art == "kopf":
                assert teil.y + BLOCKKOPF <= unten
    zeilen = [z.mitglied.schueler.id for s in gross._seiten for t in s if t.art == "tabelle" and t.block.gruppe.id == d.id
              for z in t.zeilen]
    assert len(zeilen) == len(set(zeilen)) == 44                    # jede Person genau einmal
    for i in range(gross.seitenzahl()):
        vorschau(gross, i, 30)
    if PDFTEXT:
        t = text(als_pdf(k, tmp_path / "k.pdf"))
        assert "Deutsch" in t and "Technik" in t and "nur Schüler:innen der Klasse 9.2" in t


def test_klassenuebersicht_aus_dem_menue(kurs, monkeypatch):
    from notenverwaltung.ui.hauptfenster import Hauptfenster
    from notenverwaltung.ui.vorschau_dialog import VorschauDialog

    db, sd, jahr, g, ids, ar, arbeiten = kurs
    monkeypatch.setattr(VorschauDialog, "exec", lambda self: 0)
    f = Hauptfenster()
    f.setze_datenbank(db)
    f.wechsle_schuljahr(jahr)
    f.oeffne_gruppe(g.id, "noten")
    f.seite_gruppe.show()
    f.seite_gruppe.klasse_wahl.setCurrentIndex(f.seite_gruppe.klasse_wahl.findData("9.10"))
    f.a_klasse.trigger()
    d = f._klassendialog
    assert d.ausgabe.klasse == "9.10" and d.dateiname() == "Klassenübersicht 9.10 2026-27.pdf"
    f.db = None
