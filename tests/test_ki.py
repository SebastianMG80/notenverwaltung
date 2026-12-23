"""KI-Paket: Prompt-Vorlage, Einlesen der Antwort, Übernahme als Arbeit."""

import json
from datetime import date

import pytest

from notenverwaltung.modell.arbeiten import Arbeiten
from notenverwaltung.modell.ki import BEISPIEL, FORMAT, KiFehler, lies_antwort, prompt_vorlage
from notenverwaltung.modell.stammdaten import Lerngruppe, Stammdaten
from notenverwaltung.speicher.datenbank import Datenbank


def test_prompt_ohne_schuelerdaten():
    p = prompt_vorlage("Mathematik", 9, 40)
    assert "Mathematik" in p and "Jahrgang: 9" in p and "etwa 40" in p and FORMAT in p
    assert "Nachname" not in p and "Vorname" not in p   # keine Felder für Personendaten
    assert "erstelle" in prompt_vorlage(mit_erstellung=True).lower()


def test_antwort_mit_text_und_zaun():
    text = "Gern! Hier ist das Ergebnis:\n```json\n" + json.dumps(BEISPIEL, ensure_ascii=False) + "\n```\nViel Erfolg!"
    k = lies_antwort(text)
    assert k.titel == "2. Klassenarbeit" and [a.bezeichnung for a in k.aufgaben] == ["1", "2a", "b", "Z"]
    assert k.hoechstpunkte == 10 and k.zusatzpunkte == 2 and k.aufgaben[0].thema == "Steigung aus zwei Punkten"
    assert [a.zusatz for a in k.aufgaben] == [False, False, False, True]
    assert k.musterloesung.startswith("Aufgabe 1")


def test_antwort_ohne_zaun_mit_klammern_im_text():
    d = dict(BEISPIEL, musterloesung="Menge {1, 2} und \"Zitat\"")
    k = lies_antwort("Antwort: " + json.dumps(d) + " – Ende")
    assert k.musterloesung == 'Menge {1, 2} und "Zitat"'


@pytest.mark.parametrize("text,meldung", [
    ("nur Text", "kein JSON"),
    ('{"aufgaben": []}', "keine Aufgaben"),
    ('{"aufgaben": [{"bezeichnung": "1", "punkte": "viele"}]}', "keine Punktzahl"),
    ('{"aufgaben": [{"bezeichnung": "1", "punkte": 1.3}]}', "nicht zulässig"),
    ('{"aufgaben": [{"punkte": 2}]}', "keine Bezeichnung"),
    ('{"format": "anderes", "aufgaben": [{"bezeichnung": "1", "punkte": 2}]}', "Unbekanntes Format"),
    ('{"aufgaben": [', "unvollständig"),
])
def test_fehlerhafte_antworten(text, meldung):
    with pytest.raises(KiFehler, match=meldung):
        lies_antwort(text)


def test_punkte_als_text_mit_komma():
    k = lies_antwort('{"aufgaben": [{"bezeichnung": "1", "punkte": "2,5"}]}')
    assert k.aufgaben[0].punkte == 2.5


@pytest.fixture
def umgebung(app, tmp_path, schnelle_kdf):
    db, _ = Datenbank.neu(tmp_path / "k", "Testpasswort1")
    sd = Stammdaten(db.verbindung)
    jahr = sd.lege_schuljahr_an("2026/27", date(2026, 8, 1), date(2027, 2, 1), date(2027, 7, 31))
    g = sd.lege_lerngruppe_an(Lerngruppe(0, jahr.id, "M9.3E", "Mathematik", "kurs", 9, "M", "E"))
    sid = sd.lege_schueler_an(jahr.id, "Muster", "Hans", "9.1").id
    sd.fuege_hinzu(g.id, [sid])
    yield Arbeiten(db.verbindung), jahr, g, sid
    db.schliessen(speichern=False)


def test_dialog_neue_arbeit(umgebung):
    from notenverwaltung.ui.ki_dialog import KiDialog

    ar, jahr, g, sid = umgebung
    d = KiDialog(ar, jahr, g)
    assert "Mathematik" in d.prompt.toPlainText()
    assert not d.k_neu.isEnabled()
    d.antwort.setPlainText(json.dumps(BEISPIEL))
    assert d.k_neu.isEnabled() and d.vorschau.rowCount() == 4
    assert d.vorschau.item(3, 1).text() == "+2" and "dazu 2 Zusatzpunkte" in d.meldung.text()
    d.datum.setze(date(2026, 11, 20))
    d._neu()
    a = d.ergebnis
    assert a.titel == "2. Klassenarbeit" and a.thema == "Lineare Funktionen" and a.musterloesung.startswith("Aufgabe 1")
    assert [x.erwartung[:5] for x in ar.aufgaben(a.id)][0] == "m = ("
    assert [x.zusatz for x in ar.aufgaben(a.id)] == [False, False, False, True] and ar.hoechstpunkte(a.id) == 10


def test_dialog_in_vorhandene_arbeit(umgebung, monkeypatch):
    from notenverwaltung.ui import ki_dialog

    ar, jahr, g, sid = umgebung
    a = ar.lege_arbeit_an(g.id, "KA", date(2026, 11, 10), [("1", 5), ("2", 5), ("3", 5), ("4", 5)])
    ar.setze_punkte(ar.aufgaben(a.id)[0].id, sid, 3)
    d = ki_dialog.KiDialog(ar, jahr, g, a)
    d.antwort.setPlainText(json.dumps(BEISPIEL))
    monkeypatch.setattr(ki_dialog, "frage", lambda *x, **k: True)
    d._uebernehmen()
    assert [x.bezeichnung for x in ar.aufgaben(a.id)] == ["1", "2a", "b", "Z"]
    assert ar.ergebnisse(a.id)[0].summe == 3          # Punkte der ersten Aufgabe bleiben erhalten
    assert ar.arbeit(a.id).musterloesung


def test_dialog_konflikt_mit_punkten(umgebung):
    from notenverwaltung.ui.ki_dialog import KiDialog

    ar, jahr, g, sid = umgebung
    a = ar.lege_arbeit_an(g.id, "KA", date(2026, 11, 10), [("1", 10)])
    ar.setze_punkte(ar.aufgaben(a.id)[0].id, sid, 8)
    d = KiDialog(ar, jahr, g, a)
    d.antwort.setPlainText(json.dumps(BEISPIEL))   # Aufgabe 1 hätte nur noch 4 Punkte
    d._uebernehmen()
    assert "über der neuen" in d.meldung.text()
    assert ar.aufgaben(a.id)[0].max_punkte == 10    # nichts verändert


# ---- Format 2: Datei aus Kursarbeit-digital mit Punkten je Person -------------------------------
FORMAT2 = {
    "format": "notenverwaltung-arbeit-2", "quelle": "Kursarbeit-digital", "titel": "1. Kursarbeit", "thema": "Schleifen",
    "datum": "2026-11-20",
    "aufgaben": [{"bezeichnung": "1a", "punkte": 2, "thema": "for", "erwartung": "…"},
                 {"bezeichnung": "b", "punkte": 3, "thema": "while", "erwartung": "…"}],
    "musterloesung": "Aufgabe 1a: …",
    "ergebnisse": [{"nachname": "muster", "vorname": "HANS", "klasse": "9.1", "status": "", "punkte": [1.5, 3]},
                   {"nachname": "Erfunden", "vorname": "Ella", "status": "", "punkte": [2, None]}],
}


def test_format2_lesen():
    k = lies_antwort(json.dumps(FORMAT2))
    assert k.datum == date(2026, 11, 20) and len(k.ergebnisse) == 2
    assert k.ergebnisse[0].punkte == [1.5, 3]


@pytest.mark.parametrize("aenderung,meldung", [
    ({"punkte": [1]}, "einem Wert je Aufgabe"),
    ({"punkte": [5, 1]}, "höchstens 2"),
    ({"status": "krank"}, "unbekannter Status"),
    ({"nachname": "", "vorname": ""}, "keinen Namen"),
])
def test_format2_fehler(aenderung, meldung):
    d = json.loads(json.dumps(FORMAT2))
    d["ergebnisse"][0].update(aenderung)
    with pytest.raises(KiFehler, match=meldung):
        lies_antwort(json.dumps(d))


def test_format2_gleiche_bezeichnungen():
    """„b“ kommt in einer Arbeit mehrfach vor (1b, 2b) – die Punkte gehen trotzdem an die richtige Aufgabe."""
    d = json.loads(json.dumps(FORMAT2))
    d["aufgaben"] += [{"bezeichnung": "2a", "punkte": 1}, {"bezeichnung": "b", "punkte": 4}]
    for e in d["ergebnisse"]:
        e["punkte"] = e["punkte"] + [None, 4] if len(e["punkte"]) == 2 else e["punkte"]
    k = lies_antwort(json.dumps(d))
    assert [a.bezeichnung for a in k.aufgaben] == ["1a", "b", "2a", "b"] and k.ergebnisse[0].punkte == [1.5, 3, None, 4]


def test_format1_ohne_ergebnisse_unveraendert():
    k = lies_antwort(json.dumps(BEISPIEL))
    assert k.ergebnisse == [] and k.datum is None


def test_dialog_format2_traegt_punkte_ein(umgebung, monkeypatch):
    from notenverwaltung.ui import ki_dialog

    ar, jahr, g, sid = umgebung
    d = ki_dialog.KiDialog(ar, jahr, g)
    d.antwort.setPlainText(json.dumps(FORMAT2))
    assert d.unterreiter.isTabVisible(1) and d.personen.rowCount() == 2
    assert [x for _, x in d.zuordnung()] == [sid, None]          # „muster, HANS“ sicher, „Erfunden, Ella“ offen
    assert "1 von 2 Personen zugeordnet" in d.personen_hinweis.text()
    assert d.datum.wert() == date(2026, 11, 20)
    monkeypatch.setattr(ki_dialog, "frage", lambda *x, **k: True)   # „nicht zugeordnet – trotzdem fortfahren?“
    d._neu()
    e = ar.ergebnisse(d.ergebnis.id)[0]
    assert e.summe == 4.5 and e.mitglied.schueler.id == sid


def test_dialog_format2_fehlt(umgebung):
    from notenverwaltung.ui.ki_dialog import KiDialog

    ar, jahr, g, sid = umgebung
    d2 = json.loads(json.dumps(FORMAT2))
    d2["ergebnisse"] = [dict(d2["ergebnisse"][0], status="fehlt", punkte=[])]
    d = KiDialog(ar, jahr, g)
    d.antwort.setPlainText(json.dumps(d2))
    d._neu()
    e = ar.ergebnisse(d.ergebnis.id)[0]
    assert e.status == "fehlt" and e.summe is None


@pytest.fixture
def klasse(app, tmp_path, schnelle_kdf):
    """Lerngruppe mit Namen, die in Dateien gern abweichend geschrieben werden."""
    db, _ = Datenbank.neu(tmp_path / "k2", "Testpasswort1")
    sd = Stammdaten(db.verbindung)
    jahr = sd.lege_schuljahr_an("2026/27", date(2026, 8, 1), date(2027, 2, 1), date(2027, 7, 31))
    g = sd.lege_lerngruppe_an(Lerngruppe(0, jahr.id, "IF9", "Informatik", "kurs", 9, "IF", ""))
    namen = [("von Thiel", "Anna-Lena Marie"), ("Yılmaz", "Emre"), ("Böhm", "Clara"), ("Böhm", "Jonas"),
             ("Petersen", "Jonte"), ("Graf", "Ole")]
    ids = {f"{n}, {v}": sd.lege_schueler_an(jahr.id, n, v, "9a").id for n, v in namen}
    sd.fuege_hinzu(g.id, list(ids.values()))
    yield Arbeiten(db.verbindung), jahr, g, ids
    db.schliessen(speichern=False)


def test_zuordnung_vorschlaege(klasse):
    from notenverwaltung.modell.ki import KiErgebnis, schlage_zuordnung_vor

    ar, jahr, g, ids = klasse
    E = lambda n, v: KiErgebnis(n, v, "9a")
    erg = schlage_zuordnung_vor([E("Graf", "Ole"), E("Thiel", "Anna Lena"), E("Boehm", "Clara"), E("", "Jonte"),
                                 E("Emre", "Yılmaz"), E("Böhm", ""), E("Unbekannt", "Kim")], ar.sd.mitglieder(g.id))
    art = {e.name: (m and f"{m.schueler.nachname}, {m.schueler.vorname}", a) for e, m, a in erg}
    assert art["Graf, Ole"] == ("Graf, Ole", "sicher")
    assert art["Thiel, Anna Lena"] == ("von Thiel, Anna-Lena Marie", "vorschlag")   # Teilchen, Bindestrich, 2. Vorname
    assert art["Boehm, Clara"] == ("Böhm, Clara", "vorschlag")                      # oe statt ö
    assert art["Jonte"] == ("Petersen, Jonte", "vorschlag")                         # Nachname fehlt
    assert art["Emre, Yılmaz"] == ("Yılmaz, Emre", "vorschlag")                     # vertauscht
    erg2 = schlage_zuordnung_vor([E("Yilmaz", "Emre")], ar.sd.mitglieder(g.id))
    assert erg2[0][2] == "vorschlag" and erg2[0][1].schueler.nachname == "Yılmaz"   # ı ohne Punkt = i
    assert art["Böhm"] == (None, "offen")                                            # zwei Böhms → nicht raten
    assert art["Unbekannt, Kim"] == (None, "offen")


def test_dialog_zuordnung_von_hand(klasse, monkeypatch):
    from notenverwaltung.ui import ki_dialog

    ar, jahr, g, ids = klasse
    d2 = json.loads(json.dumps(FORMAT2))
    d2["ergebnisse"] = [{"nachname": "", "vorname": "Clara", "punkte": [2, 3], "namenshinweis": "Moodle: Clara B."},
                        {"nachname": "Graf", "vorname": "Ole", "punkte": [1, 1]}]
    d = ki_dialog.KiDialog(ar, jahr, g)
    d.antwort.setPlainText(json.dumps(d2))
    assert d.unterreiter.currentIndex() == 1 and "Moodle: Clara B." in d.personen.item(0, 1).text()
    wahl = d.personen.cellWidget(0, 3)
    assert wahl.currentData() == ids["Böhm, Clara"]                  # Vorschlag (einziger passender Vorname)
    wahl.setCurrentIndex(wahl.findData(ids["Graf, Ole"]))            # versehentlich doppelt …
    assert not d.k_neu.isEnabled() and "Doppelt" in d.personen_hinweis.text()
    wahl.setCurrentIndex(wahl.findData(ids["Böhm, Jonas"]))          # … von Hand richtig gestellt
    assert d.k_neu.isEnabled()
    d._neu()
    summen = {f"{e.mitglied.schueler.nachname}, {e.mitglied.schueler.vorname}": e.summe for e in ar.ergebnisse(d.ergebnis.id)}
    assert summen["Böhm, Jonas"] == 5 and summen["Graf, Ole"] == 2 and summen["Böhm, Clara"] is None


def test_digital_einlesen_oeffnet_datei(umgebung, monkeypatch, tmp_path):
    from PySide6.QtWidgets import QApplication

    from notenverwaltung.ui import ki_dialog

    ar, jahr, g, sid = umgebung
    pfad = tmp_path / "export.json"
    pfad.write_text(json.dumps(FORMAT2))
    monkeypatch.setattr(ki_dialog.QFileDialog, "getOpenFileName", staticmethod(lambda *a, **k: (str(pfad), "")))
    d = ki_dialog.KiDialog(ar, jahr, g, digital=True)
    QApplication.processEvents()
    assert d.windowTitle() == "Digitale Arbeit einlesen" and d.reiter.currentIndex() == 1 and d.ki is not None


def test_gruppe_und_rueckmeldebogen(klasse, tmp_path):
    """Parallelarbeit: Gruppe je Person wird gespeichert; der Rückmeldebogen zeigt nur den Horizont der eigenen Gruppe."""
    import subprocess

    from notenverwaltung.ausgabe.rueckmeldebogen import Rueckmeldebogen, erwartung_fuer
    from notenverwaltung.ausgabe.seite import als_pdf
    from notenverwaltung.ui.ki_dialog import KiDialog

    assert erwartung_fuer("Gruppe A: aaa\nGruppe B: bbb", "B") == "bbb"
    assert erwartung_fuer("Gruppe A: aaa\nGruppe B: bbb", "") == "Gruppe A: aaa\nGruppe B: bbb"
    assert erwartung_fuer("für alle", "A") == "für alle"
    ar, jahr, g, ids = klasse
    d2 = json.loads(json.dumps(FORMAT2))
    d2["aufgaben"][0]["erwartung"] = "Gruppe A: Waschmaschine richtig\nGruppe B: Mikrowelle richtig"
    d2["ergebnisse"] = [{"nachname": "Graf", "vorname": "Ole", "punkte": [2, 3], "gruppe": "B"},
                        {"nachname": "Petersen", "vorname": "Jonte", "punkte": [1, 3], "gruppe": "A"}]
    d = KiDialog(ar, jahr, g)
    d.antwort.setPlainText(json.dumps(d2))
    assert "Gruppe B" in d.personen.item(0, 0).text()
    d._neu()
    erg = {e.mitglied.schueler.nachname: e for e in ar.ergebnisse(d.ergebnis.id)}
    assert erg["Graf"].gruppe == "B" and erg["Petersen"].gruppe == "A" and erg["Graf"].summe == 5
    text = subprocess.run(["pdftotext", "-enc", "UTF-8", str(als_pdf(Rueckmeldebogen(ar, d.ergebnis, schueler_ids=[ids["Graf, Ole"]]),
                                                                   tmp_path / "b.pdf")), "-"], capture_output=True, text=True).stdout
    assert "Mikrowelle richtig" in text and "Waschmaschine" not in text and "Gruppe B" in text


def test_nachschreiben_in_vorhandene_arbeit(klasse):
    """Nachschreiber:innen (Gruppe C) kommen später per „In … übernehmen“ dazu: Punkte, Gruppe, „fehlt“ wird aufgehoben."""
    from notenverwaltung.ui.ki_dialog import KiDialog

    ar, jahr, g, ids = klasse
    d2 = json.loads(json.dumps(FORMAT2))
    d2["ergebnisse"] = [{"nachname": "Graf", "vorname": "Ole", "punkte": [2, 3], "gruppe": "A"},
                        {"nachname": "Petersen", "vorname": "Jonte", "punkte": [None, None], "status": "fehlt"},
                        {"nachname": "Yılmaz", "vorname": "Emre", "punkte": [None, None], "status": "fehlt"}]
    d = KiDialog(ar, jahr, g)
    d.antwort.setPlainText(json.dumps(d2))
    d._neu()
    arbeit_id = d.ergebnis.id
    ar.setze_teilnahme(arbeit_id, ids["Yılmaz, Emre"], status="nachschreiben")
    erg = {e.mitglied.schueler.nachname: e for e in ar.ergebnisse(arbeit_id)}
    assert erg["Petersen"].status == "fehlt" and erg["Yılmaz"].status == "nachschreiben"
    # Später: vollständiger Export mit Gruppe C für beide Nachschreiber:innen
    d2["ergebnisse"][1:] = [{"nachname": "Petersen", "vorname": "Jonte", "punkte": [1, 2], "gruppe": "C"},
                            {"nachname": "Yılmaz", "vorname": "Emre", "punkte": [0, 1], "gruppe": "C"}]
    d = KiDialog(ar, jahr, g, arbeit=ar.arbeit(arbeit_id))
    d.antwort.setPlainText(json.dumps(d2))
    d._uebernehmen()
    assert d.ergebnis.id == arbeit_id and len(ar.arbeiten(g.id)) == 1
    erg = {e.mitglied.schueler.nachname: e for e in ar.ergebnisse(arbeit_id)}
    assert erg["Petersen"].status == "" and erg["Petersen"].gruppe == "C" and erg["Petersen"].summe == 3
    assert erg["Yılmaz"].status == "" and erg["Yılmaz"].summe == 1
    assert erg["Graf"].summe == 5 and erg["Graf"].gruppe == "A"
