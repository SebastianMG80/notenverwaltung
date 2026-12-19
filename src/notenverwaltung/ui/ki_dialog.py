"""KI-Paket: Prompt-Vorlage kopieren, KI-Antwort einfügen, als Arbeit übernehmen.

Auch für Dateien aus Kursarbeit-digital (Format 2 mit Punkten je Person): „Datei öffnen …“."""

from __future__ import annotations

from dataclasses import replace
from datetime import date
from pathlib import Path

from PySide6.QtCore import QTimer
from PySide6.QtGui import QBrush, QColor, QFont, QGuiApplication
from PySide6.QtWidgets import (
    QButtonGroup,
    QComboBox,
    QDialog,
    QDoubleSpinBox,
    QFileDialog,
    QFormLayout,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QPlainTextEdit,
    QPushButton,
    QRadioButton,
    QTabWidget,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)

from notenverwaltung.modell.arbeiten import Arbeit, ArbeitFehler, Arbeiten
from notenverwaltung.modell.ki import MAX_LAENGE, KiArbeit, KiFehler, lies_antwort, prompt_vorlage, schlage_zuordnung_vor
from notenverwaltung.modell.noten import zahl_text
from notenverwaltung.modell.stammdaten import Lerngruppe, Schuljahr
from notenverwaltung.ui.bausteine import Datumsfeld, Hinweis, frage


class KiDialog(QDialog):
    def __init__(self, ar: Arbeiten, jahr: Schuljahr, gruppe: Lerngruppe, arbeit: Arbeit | None = None,
                 parent: QWidget | None = None, digital: bool = False) -> None:
        """digital=True: gleich „Datei öffnen …“ für eine Arbeit aus Kursarbeit-digital."""
        super().__init__(parent)
        self.ar, self.jahr, self.gruppe, self.arbeit = ar, jahr, gruppe, arbeit
        self.ergebnis: Arbeit | None = None
        self.ki: KiArbeit | None = None
        self.mitglieder = ar.sd.mitglieder(gruppe.id)
        self.setWindowTitle("Digitale Arbeit einlesen" if digital else "KI-Vorlage für eine Arbeit")
        self.resize(900, 720)

        # ---- Reiter 1: Prompt
        self.art_bewerten = QRadioButton("Ich habe eine fertige Arbeit – bitte Bepunktung und Musterlösung vorschlagen")
        self.art_erstellen = QRadioButton("Bitte eine Arbeit zu einem Thema erstellen")
        g = QButtonGroup(self)
        g.addButton(self.art_bewerten)
        g.addButton(self.art_erstellen)
        self.art_bewerten.setChecked(True)
        self.punkte = QDoubleSpinBox()
        self.punkte.setRange(0, 500)
        self.punkte.setDecimals(0)
        self.punkte.setSpecialValueText("egal")
        self.prompt = QPlainTextEdit()
        self.prompt.setReadOnly(True)
        self.prompt.setFont(QFont("Monospace", 9))
        kopieren = QPushButton("In die Zwischenablage kopieren", objectName="primaer")
        kopieren.clicked.connect(self._kopieren)
        self.kopiert = Hinweis()
        datenschutz = Hinweis("Wichtig: Gib in das KI-Werkzeug keine Namen oder sonstigen Daten von Schüler:innen ein – "
                              "nur die Aufgaben. Das Programm selbst sendet nichts.", "warnung")
        r1 = QWidget()
        l1 = QVBoxLayout(r1)
        l1.addWidget(self.art_bewerten)
        l1.addWidget(self.art_erstellen)
        f1 = QFormLayout()
        f1.addRow("Gesamtpunktzahl:", self.punkte)
        l1.addLayout(f1)
        l1.addWidget(QLabel("So gehst du vor: Text kopieren, im KI-Werkzeug einfügen, darunter deine Arbeit bzw. das "
                            "Thema ergänzen, Antwort im zweiten Reiter einfügen."))
        l1.addWidget(self.prompt, 1)
        zeile = QHBoxLayout()
        zeile.addWidget(kopieren)
        zeile.addWidget(self.kopiert, 1)
        l1.addLayout(zeile)
        l1.addWidget(datenschutz)
        for w in (self.art_bewerten, self.art_erstellen):
            w.toggled.connect(self._prompt)
        self.punkte.valueChanged.connect(self._prompt)

        # ---- Reiter 2: Antwort
        self.antwort = QPlainTextEdit()
        self.antwort.setPlaceholderText("Antwort der KI hier einfügen (das JSON, gern mit dem Text drumherum) …")
        self.antwort.setFont(QFont("Monospace", 9))
        self.antwort.textChanged.connect(self._pruefen)
        self.vorschau = QTableWidget(0, 4)
        self.vorschau.setHorizontalHeaderLabels(["Aufgabe", "Punkte", "Thema", "Erwartungshorizont"])
        self.vorschau.verticalHeader().setVisible(False)
        self.vorschau.horizontalHeader().setSectionResizeMode(3, QHeaderView.ResizeMode.Stretch)
        self.meldung = Hinweis()
        self.datum = Datumsfeld(date.today() if jahr.enthaelt(date.today()) else jahr.beginn)
        self.datum.begrenze(jahr.beginn, jahr.ende)
        self.k_neu = QPushButton("Als neue Arbeit anlegen", objectName="primaer")
        self.k_neu.clicked.connect(self._neu)
        self.k_uebernehmen = QPushButton(f"In „{arbeit.titel}“ übernehmen" if arbeit else "In aktuelle Arbeit übernehmen")
        self.k_uebernehmen.setVisible(arbeit is not None)
        self.k_uebernehmen.clicked.connect(self._uebernehmen)
        datei = QPushButton("Datei öffnen …")
        datei.setToolTip("Datei aus Kursarbeit-digital (mit Punkten je Person) oder eine gespeicherte KI-Antwort")
        datei.clicked.connect(self._datei)
        r2 = QWidget()
        l2 = QVBoxLayout(r2)
        z_datei = QHBoxLayout()
        z_datei.addWidget(QLabel("Antwort der KI einfügen – oder eine Datei aus Kursarbeit-digital öffnen:"), 1)
        z_datei.addWidget(datei)
        l2.addLayout(z_datei)
        l2.addWidget(self.antwort, 2)
        l2.addWidget(self.meldung)
        # Personen aus Kursarbeit-digital: Zuordnung prüfen und ändern
        self.personen = QTableWidget(0, 4)
        self.personen.setHorizontalHeaderLabels(["In der Datei", "Hinweis", "Punkte", "Person in dieser Lerngruppe"])
        self.personen.verticalHeader().setVisible(False)
        self.personen.horizontalHeader().setSectionResizeMode(1, QHeaderView.ResizeMode.Stretch)
        self.personen_hinweis = Hinweis()
        p_seite = QWidget()
        lp = QVBoxLayout(p_seite)
        lp.setContentsMargins(0, 0, 0, 0)
        lp.addWidget(self.personen_hinweis)
        lp.addWidget(self.personen, 1)
        self.unterreiter = QTabWidget()
        self.unterreiter.addTab(self.vorschau, "Aufgaben")
        self.unterreiter.addTab(p_seite, "Personen zuordnen")
        self.unterreiter.setTabVisible(1, False)
        l2.addWidget(self.unterreiter, 3)
        unten = QHBoxLayout()
        unten.addWidget(QLabel("Geschrieben am:"))
        unten.addWidget(self.datum)
        unten.addStretch(1)
        unten.addWidget(self.k_uebernehmen)
        unten.addWidget(self.k_neu)
        l2.addLayout(unten)

        self.reiter = QTabWidget()
        self.reiter.addTab(r1, "1. Vorlage kopieren")
        self.reiter.addTab(r2, "2. Antwort einfügen")
        schliessen = QPushButton("Schließen")
        schliessen.clicked.connect(self.reject)
        lay = QVBoxLayout(self)
        lay.addWidget(self.reiter, 1)
        z = QHBoxLayout()
        z.addStretch(1)
        z.addWidget(schliessen)
        lay.addLayout(z)
        self._prompt()
        self._pruefen()
        if digital:
            self.reiter.setCurrentIndex(1)
            QTimer.singleShot(0, self._datei)

    def _prompt(self, *_) -> None:
        self.prompt.setPlainText(prompt_vorlage(self.gruppe.fach, self.gruppe.jahrgang, self.punkte.value() or None,
                                                self.art_erstellen.isChecked()))
        self.kopiert.setze("")

    def _kopieren(self) -> None:
        QGuiApplication.clipboard().setText(self.prompt.toPlainText())
        self.kopiert.setze("Kopiert. Jetzt im KI-Werkzeug einfügen und deine Arbeit darunter setzen.", "ok")

    def _datei(self) -> None:
        pfad = QFileDialog.getOpenFileName(self, "Datei öffnen", str(Path.home()), "JSON (*.json);;Alle Dateien (*)")[0]
        if not pfad:
            return
        try:
            if Path(pfad).stat().st_size > MAX_LAENGE:
                raise OSError("Die Datei ist zu groß.")
            text = Path(pfad).read_text(encoding="utf-8")
        except (OSError, UnicodeDecodeError) as e:
            self.meldung.setze(f"Datei nicht lesbar: {e}", "fehler")
            return
        self.reiter.setCurrentIndex(1)
        self.antwort.setPlainText(text)

    def _pruefen(self) -> None:
        text = self.antwort.toPlainText()
        self.ki = None
        self.vorschau.setRowCount(0)
        if not text.strip():
            self.meldung.setze("")
        else:
            try:
                self.ki = lies_antwort(text)
            except KiFehler as e:
                self.meldung.setze(str(e), "fehler")
            else:
                self.vorschau.setRowCount(len(self.ki.aufgaben))
                for r, a in enumerate(self.ki.aufgaben):
                    for c, w in enumerate([a.bezeichnung, ("+" if a.zusatz else "") + zahl_text(a.punkte),
                                           ("Zusatz: " if a.zusatz else "") + a.thema, a.erwartung]):
                        self.vorschau.setItem(r, c, QTableWidgetItem(w))
                self.vorschau.resizeColumnsToContents()
                self.vorschau.horizontalHeader().setSectionResizeMode(3, QHeaderView.ResizeMode.Stretch)
                text = (f"{len(self.ki.aufgaben)} Aufgaben, zusammen {zahl_text(self.ki.hoechstpunkte)} Punkte"
                        + (f" (dazu {zahl_text(self.ki.zusatzpunkte)} Zusatzpunkte)" if self.ki.zusatzpunkte else "")
                        + (" · mit Musterlösung" if self.ki.musterloesung else ""))
                art = "ok"
                if self.ki.ergebnisse:
                    text += f" · Punkte für {len(self.ki.ergebnisse)} Personen – Zuordnung im Reiter „Personen zuordnen“ prüfen"
                if self.ki.datum and self.jahr.enthaelt(self.ki.datum):
                    self.datum.setze(self.ki.datum)
                self.meldung.setze(text, art)
        self._personen_fuellen()
        self.k_neu.setEnabled(self.ki is not None)
        self.k_uebernehmen.setEnabled(self.ki is not None)

    # ---- Personen zuordnen
    FARBE = {"sicher": None, "vorschlag": "#fff3c4", "offen": "#fbd9d3"}

    def _personen_fuellen(self) -> None:
        ergebnisse = self.ki.ergebnisse if self.ki else []
        self.personen.setRowCount(0)
        self.unterreiter.setTabVisible(1, bool(ergebnisse))
        if not ergebnisse:
            return
        vorschlaege = schlage_zuordnung_vor(ergebnisse, self.mitglieder)
        self.personen.setRowCount(len(vorschlaege))
        self._zeilen_ergebnis = []
        for r, (e, m, art) in enumerate(vorschlaege):
            self._zeilen_ergebnis.append(e)
            summe = sum(w for w in e.punkte if w is not None)
            name = QTableWidgetItem(e.name + (f" ({e.klasse})" if e.klasse else "") + (f" · Gruppe {e.gruppe}" if e.gruppe else ""))
            hinweis = QTableWidgetItem({"sicher": "Name gleich", "vorschlag": "ähnlicher Name – bitte prüfen",
                                        "offen": "nicht gefunden – bitte wählen"}[art]
                                       + (f" · {e.namenshinweis}" if e.namenshinweis else ""))
            punkte = QTableWidgetItem("fehlt" if e.status == "fehlt" else zahl_text(summe))
            for c, it in enumerate((name, hinweis, punkte)):
                if self.FARBE[art]:
                    it.setBackground(QBrush(QColor(self.FARBE[art])))
                self.personen.setItem(r, c, it)
            wahl = QComboBox()
            wahl.addItem("– nicht übernehmen –", None)
            for mm in self.mitglieder:
                wahl.addItem(f"{mm.schueler.nachname}, {mm.schueler.vorname} ({mm.klasse})", mm.schueler.id)
            if m is not None:
                wahl.setCurrentIndex(wahl.findData(m.schueler.id))
            wahl.currentIndexChanged.connect(self._zuordnung_geaendert)
            self.personen.setCellWidget(r, 3, wahl)
        self.personen.resizeColumnsToContents()
        self.personen.horizontalHeader().setSectionResizeMode(1, QHeaderView.ResizeMode.Stretch)
        if any(a != "sicher" for _, _, a in vorschlaege):
            self.unterreiter.setCurrentIndex(1)
        self._zuordnung_geaendert()

    def zuordnung(self) -> list[tuple]:
        """[(ergebnis, schueler_id oder None)] wie in der Tabelle gewählt."""
        if not self.ki or not self.ki.ergebnisse:
            return []
        return [(e, self.personen.cellWidget(r, 3).currentData()) for r, e in enumerate(self._zeilen_ergebnis)]

    def _zuordnung_geaendert(self, *_) -> None:
        z = self.zuordnung()
        gewaehlt = [sid for _, sid in z if sid is not None]
        doppelt = {sid for sid in gewaehlt if gewaehlt.count(sid) > 1}
        ohne = sum(1 for _, sid in z if sid is None)
        nicht_in_datei = [m for m in self.mitglieder if m.schueler.id not in gewaehlt]
        if doppelt:
            namen = [f"{m.schueler.nachname}, {m.schueler.vorname}" for m in self.mitglieder if m.schueler.id in doppelt]
            self.personen_hinweis.setze("Doppelt zugeordnet: " + "; ".join(namen) + " – bitte korrigieren.", "fehler")
        else:
            text = f"{len(gewaehlt)} von {len(z)} Personen zugeordnet"
            if ohne:
                text += f", {ohne} " + ("wird" if ohne == 1 else "werden") + " nicht übernommen"
            if nicht_in_datei:
                text += (" · ohne Ergebnis in der Datei: "
                         + "; ".join(f"{m.schueler.nachname}, {m.schueler.vorname}" for m in nicht_in_datei))
            self.personen_hinweis.setze(text + ". Gelb = ähnlicher Name, rot = nicht gefunden.",
                                        "warnung" if ohne else "ok")
        self.k_neu.setEnabled(self.ki is not None and not doppelt)
        self.k_uebernehmen.setEnabled(self.ki is not None and not doppelt)

    def _zeilen(self, vorhanden: list | None = None) -> list[tuple]:
        """Aufgaben der KI; vorhandene Aufgaben werden der Reihe nach weiterverwendet (Punkte bleiben erhalten)."""
        alt = vorhanden or []
        return [(alt[i].id if i < len(alt) else None, a.bezeichnung, a.punkte, a.thema, a.erwartung, a.zusatz)
                for i, a in enumerate(self.ki.aufgaben)]

    def _zuordnung_ok(self) -> bool:
        z = self.zuordnung()
        gewaehlt = [sid for _, sid in z if sid is not None]
        if len(gewaehlt) != len(set(gewaehlt)):
            self.meldung.setze("Eine Person ist doppelt zugeordnet – Reiter „Personen zuordnen“.", "fehler")
            return False
        ohne = [e.name for e, sid in z if sid is None]
        return not ohne or frage(self, "Nicht zugeordnet",
                                 f"Für {len(ohne)} Person(en) aus der Datei ist niemand gewählt; ihre Punkte werden nicht "
                                 "übernommen:\n" + "\n".join(ohne) + "\n\nTrotzdem fortfahren?", ja="Fortfahren")

    def _neu(self) -> None:
        if self.ki is None or not self._zuordnung_ok():
            return
        try:
            a = self.ar.lege_arbeit_an(self.gruppe.id, self.ki.titel or self.ar.titel_vorschlag(self.gruppe.id),
                                       self.datum.wert(), thema=self.ki.thema)
            self.ar.setze_aufgaben(a.id, self._zeilen())
            self.ar.aendere_arbeit(replace(self.ar.arbeit(a.id), musterloesung=self.ki.musterloesung))
            self._ergebnisse_eintragen(a.id)
        except ArbeitFehler as e:
            self.meldung.setze(str(e), "fehler")
            return
        self.ergebnis = self.ar.arbeit(a.id)
        self.accept()

    def _uebernehmen(self) -> None:
        if self.ki is None or self.arbeit is None or not self._zuordnung_ok():
            return
        alt = self.ar.aufgaben(self.arbeit.id)
        if len(alt) > len(self.ki.aufgaben) and not frage(
                self, "Aufgaben entfallen",
                f"Die Arbeit hat {len(alt)} Aufgaben, die Vorlage nur {len(self.ki.aufgaben)}. Die übrigen Aufgaben "
                "werden samt eingetragener Punkte gelöscht. Fortfahren?", ja="Fortfahren", warnung=True):
            return
        try:
            self.ar.setze_aufgaben(self.arbeit.id, self._zeilen(alt))
            neu = replace(self.ar.arbeit(self.arbeit.id), musterloesung=self.ki.musterloesung or self.arbeit.musterloesung,
                          thema=self.arbeit.thema or self.ki.thema)
            self.ar.aendere_arbeit(neu)
            self._ergebnisse_eintragen(self.arbeit.id)
        except ArbeitFehler as e:
            self.meldung.setze(str(e), "fehler")
            return
        self.ergebnis = self.ar.arbeit(self.arbeit.id)
        self.accept()

    def _ergebnisse_eintragen(self, arbeit_id: int) -> None:
        """Punkte je Person aus Kursarbeit-digital übernehmen (vorhandene Werte dieser Aufgaben werden überschrieben)."""
        if not self.ki or not self.ki.ergebnisse:
            return
        aufgaben = self.ar.aufgaben(arbeit_id)       # gleiche Reihenfolge wie in der Datei
        bisher = {x.mitglied.schueler.id: x.status for x in self.ar.ergebnisse(arbeit_id)}
        for e, sid in self.zuordnung():
            if sid is None:
                continue
            for aufgabe, wert in zip(aufgaben, e.punkte):
                if wert is not None:
                    self.ar.setze_punkte(aufgabe.id, sid, wert)
            status = None                            # None = unverändert lassen
            if e.status == "fehlt":
                status = "fehlt"
            elif any(w is not None for w in e.punkte) and bisher.get(sid) in ("fehlt", "nachschreiben"):
                status = ""                          # hat nachgeschrieben (z. B. Gruppe C) → „fehlt“ aufheben
            if status is not None or e.gruppe:
                self.ar.setze_teilnahme(arbeit_id, sid, status=status, gruppe=e.gruppe or None)
