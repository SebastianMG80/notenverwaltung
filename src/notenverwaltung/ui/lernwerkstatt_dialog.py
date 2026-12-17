"""Noten aus der Lernwerkstatt einlesen: Datei wählen, Codes den Personen zuordnen (wird gemerkt), übernehmen."""

from __future__ import annotations

from pathlib import Path

from PySide6.QtGui import QBrush, QColor
from PySide6.QtWidgets import (QComboBox, QDialog, QFileDialog, QHBoxLayout, QHeaderView, QLabel, QPushButton,
                               QTableWidget, QTableWidgetItem, QVBoxLayout)

from notenverwaltung.modell.lernwerkstatt import Lernwerkstatt, LwDatei, LwFehler, lies_datei, schlage_vor
from notenverwaltung.modell.stammdaten import Lerngruppe, Stammdaten
from notenverwaltung.ui.bausteine import Hinweis, frage

FARBE = {"gemerkt": None, "sicher": None, "vorschlag": "#fff3c4", "offen": "#fbd9d3"}
TEXT = {"gemerkt": "schon zugeordnet", "sicher": "Name gleich", "vorschlag": "ähnlicher Name – bitte prüfen",
        "offen": "nicht gefunden – bitte wählen"}


class LernwerkstattDialog(QDialog):
    def __init__(self, sd: Stammdaten, gruppe: Lerngruppe, parent=None, pfad: str | None = None) -> None:
        super().__init__(parent)
        self.setWindowTitle(f"Lernwerkstatt einlesen – {gruppe.bezeichnung}")
        self.sd, self.gruppe = sd, gruppe
        self.lw = Lernwerkstatt(sd.v)
        self.mitglieder = sd.mitglieder(gruppe.id)
        self.datei: LwDatei | None = None
        self.bericht = None
        lay = QVBoxLayout(self)
        erklaerung = QLabel("Die Datei kommt aus dem Bewertungsprogramm der Lernwerkstatt („Noten exportieren“). Jeder Eintrag wird "
                            "eine Notenspalte der Schnellerfassung; die Prozente rechnet der Standard-Notenschlüssel um. "
                            "Liest du später eine neuere Datei ein, werden dieselben Spalten aktualisiert. Von Hand geänderte "
                            "Noten bleiben stehen.")
        erklaerung.setWordWrap(True)
        lay.addWidget(erklaerung)
        zeile = QHBoxLayout()
        oeffnen = QPushButton("Datei öffnen …")
        oeffnen.clicked.connect(self._oeffnen)
        self.dateiname = QLabel("Noch keine Datei.")
        zeile.addWidget(oeffnen)
        zeile.addWidget(self.dateiname, 1)
        lay.addLayout(zeile)
        self.eintraege = QLabel()
        self.eintraege.setWordWrap(True)
        lay.addWidget(self.eintraege)
        self.personen = QTableWidget(0, 3)
        self.personen.setHorizontalHeaderLabels(["Name / Code (Lernwerkstatt)", "Hinweis", "Person"])
        self.personen.verticalHeader().hide()
        lay.addWidget(self.personen, 1)
        self.hinweis = Hinweis()
        lay.addWidget(self.hinweis)
        knoepfe = QHBoxLayout()
        knoepfe.addStretch(1)
        self.k_ok = QPushButton("Einlesen")
        self.k_ok.setDefault(True)
        self.k_ok.setEnabled(False)
        self.k_ok.clicked.connect(self._einlesen)
        abbrechen = QPushButton("Abbrechen")
        abbrechen.clicked.connect(self.reject)
        knoepfe.addWidget(self.k_ok)
        knoepfe.addWidget(abbrechen)
        lay.addLayout(knoepfe)
        self.resize(820, 560)
        if pfad:
            self.lade(pfad)

    def _oeffnen(self) -> None:
        pfad, _ = QFileDialog.getOpenFileName(self, "Noten aus der Lernwerkstatt", "", "Lernwerkstatt-Noten (*.json)")
        if pfad:
            self.lade(pfad)

    def lade(self, pfad: str) -> None:
        try:
            self.datei = lies_datei(Path(pfad).read_text(encoding="utf-8"))
        except (OSError, UnicodeDecodeError, LwFehler) as e:
            self.hinweis.setze(str(e), "fehler")
            return
        self.dateiname.setText(f"{Path(pfad).name} · {self.datei.seite}" + (f" · {self.datei.gruppe}" if self.datei.gruppe else ""))
        bekannt = self.lw.bekannte_spalten(self.gruppe.id)
        neu = sum(1 for e in self.datei.eintraege if e.schluessel not in bekannt)
        self.eintraege.setText(f"{len(self.datei.eintraege)} Einträge: " + ", ".join(e.bezeichnung for e in self.datei.eintraege[:10])
                               + (" …" if len(self.datei.eintraege) > 10 else "")
                               + f" – davon {neu} neu, {len(self.datei.eintraege) - neu} schon eingelesen (werden aktualisiert).")
        vorschlaege = schlage_vor(self.datei.personen, self.mitglieder, self.lw.gemerkte_personen(self.gruppe.id))
        self.personen.setRowCount(len(vorschlaege))
        self._codes = []
        for r, (code, name, m, art) in enumerate(vorschlaege):
            self._codes.append(code)
            anzeige = f"{name} ({code[:3]}-{code[3:]})" if name else f"{code[:3]}-{code[3:]}"
            for c, it in enumerate((QTableWidgetItem(anzeige), QTableWidgetItem(TEXT[art]))):
                if FARBE[art]:
                    it.setBackground(QBrush(QColor(FARBE[art])))
                self.personen.setItem(r, c, it)
            wahl = QComboBox()
            wahl.addItem("– nicht übernehmen –", None)
            for mm in self.mitglieder:
                wahl.addItem(f"{mm.schueler.nachname}, {mm.schueler.vorname} ({mm.klasse})", mm.schueler.id)
            if m is not None:
                wahl.setCurrentIndex(wahl.findData(m.schueler.id))
            wahl.currentIndexChanged.connect(self._pruefen)
            self.personen.setCellWidget(r, 2, wahl)
        self.personen.resizeColumnsToContents()
        self.personen.horizontalHeader().setSectionResizeMode(1, QHeaderView.ResizeMode.Stretch)
        self._pruefen()

    def zuordnung(self) -> dict[str, int]:
        return {c: self.personen.cellWidget(r, 2).currentData() for r, c in enumerate(self._codes)
                if self.personen.cellWidget(r, 2).currentData() is not None}

    def _pruefen(self, *_) -> None:
        z = self.zuordnung()
        werte = list(z.values())
        doppelt = len(werte) != len(set(werte))
        ohne = len(self._codes) - len(z)
        if doppelt:
            self.hinweis.setze("Eine Person ist doppelt gewählt – bitte korrigieren.", "fehler")
        else:
            self.hinweis.setze(f"{len(z)} von {len(self._codes)} zugeordnet" + (f", {ohne} werden nicht übernommen" if ohne else "")
                               + ". Gelb = ähnlicher Name, rot = nicht gefunden. Die Zuordnung wird gemerkt.", "warnung" if ohne else "ok")
        self.k_ok.setEnabled(self.datei is not None and not doppelt)

    def _einlesen(self) -> None:
        if self.datei is None:
            return
        z = self.zuordnung()
        ohne = len(self._codes) - len(z)
        if ohne and not frage(self, "Nicht zugeordnet", f"{ohne} Personen aus der Datei sind niemandem zugeordnet; ihre Noten "
                                                         "werden nicht übernommen. Trotzdem einlesen?", ja="Einlesen"):
            return
        try:
            self.bericht = self.lw.einlesen(self.gruppe.id, self.datei, z)
        except Exception as e:                         # noqa: BLE001 – Fehler der Datenschicht verständlich melden
            self.hinweis.setze(f"Einlesen fehlgeschlagen: {e}", "fehler")
            return
        self.accept()
