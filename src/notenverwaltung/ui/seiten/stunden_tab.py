"""Reiter „Schnellerfassung“: kurze Bewertungen je Person in Spalten, sporadisch.

Spalten = Stunden oder Aufgaben im gewählten Zeitraum, dazu der (gewichtete) Durchschnitt. Eine Spalte hat ein Datum,
auf Wunsch einen kurzen Text („a1“), ein Gewicht und eine Art (++ bis –– oder Noten). „Ø als mündliche Note
übernehmen“ setzt für alle ohne mündliche Note in diesem Zeitraum den Vorschlag – festgesetzte Noten bleiben.
"""

from __future__ import annotations

from datetime import date

from PySide6.QtCore import QAbstractTableModel, QEvent, QModelIndex, Qt, Signal
from PySide6.QtGui import QBrush, QColor, QFont
from PySide6.QtWidgets import (
    QComboBox,
    QDialog,
    QDialogButtonBox,
    QDoubleSpinBox,
    QFormLayout,
    QHBoxLayout,
    QHeaderView,
    QInputDialog,
    QLabel,
    QLineEdit,
    QMenu,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from notenverwaltung.modell.muendlich import Muendlich, Zeitraum
from notenverwaltung.modell.noten import Notensystem
from notenverwaltung.modell.stammdaten import Lerngruppe, Mitglied, Schuljahr, Stammdaten
from notenverwaltung.modell.noten import zahl_text
from notenverwaltung.modell.raster import Vorlagen
from notenverwaltung.modell.stunden import SYMBOLE, Spalte, Stunden, StundenFehler, vorschlag
from notenverwaltung.ui.bausteine import Datumsfeld, Hinweis, aktuelle_farben, frage
from notenverwaltung.ui.seiten.arbeiten_tab import EingabeRaster

FEST = 4   # Nr., Name, Kl., Ø


class SpaltenDialog(QDialog):
    """Neue Spalte anlegen oder eine vorhandene ändern: Datum, Text, Art, Gewicht."""

    def __init__(self, st: Stunden, gruppe: Lerngruppe, jahr: Schuljahr, datum: date,
                 spalte: Spalte | None = None, parent: QWidget | None = None, raster: bool = False) -> None:
        super().__init__(parent)
        self.st, self.gruppe, self.spalte_alt = st, gruppe, spalte
        self.vl = Vorlagen(st.v)
        self.ergebnis: Spalte | None = None
        self.setWindowTitle("Spalte ändern" if spalte else "Spalte hinzufügen")
        self.setMinimumWidth(420)
        self.datum = Datumsfeld()
        self.datum.begrenze(jahr.beginn, jahr.ende)
        self.datum.setze(spalte.datum if spalte else datum)
        self.text = QLineEdit(spalte.bezeichnung if spalte else "")
        self.text.setPlaceholderText("z. B. a1, Referat, HA – leer: nur das Datum")
        self.text.setMaxLength(20)
        self.art = QComboBox()
        self.art.addItem("++  +  o  –  ––", "symbol")
        self.art.addItem("Punkte (0–15)" if gruppe.sek2 else "Noten (1–6 mit Tendenz)", "note")
        self.art.addItem("Bewertungsraster (Referat, Projekt …)", "raster")
        aktuell = ("raster" if spalte.ist_raster else spalte.art) if spalte else ("raster" if raster else "symbol")
        self.art.setCurrentIndex(self.art.findData(aktuell))
        self.belegt = bool(spalte and (st.anzahl(spalte.id) or any(
            sp == spalte.id for _, sp in st.bewertungen(gruppe.id))))
        if self.belegt:
            self.art.setEnabled(False)
            self.art.setToolTip("Die Art lässt sich nur bei einer leeren Spalte ändern.")
        self.vorlage = QComboBox()
        self.vorlage.setMinimumWidth(260)
        if spalte and spalte.ist_raster:
            self.vorlage.addItem(f"bisheriges Raster: {spalte.raster.name or 'ohne Namen'}", None)
        for v in self.vl.alle():
            self.vorlage.addItem(v.name, v.id)
        if self.belegt:
            self.vorlage.setEnabled(False)
            self.vorlage.setToolTip("Das Raster lässt sich nur ändern, solange noch niemand bewertet ist.")
        self.vorlage.currentIndexChanged.connect(self._vorlage_gewaehlt)
        vorlagen_knopf = QPushButton("Vorlagen …")
        vorlagen_knopf.setToolTip("Vorlagen für Bewertungsraster anlegen und ändern")
        vorlagen_knopf.clicked.connect(self._vorlagen)
        self.vorlage_zeile = QWidget()
        vz = QHBoxLayout(self.vorlage_zeile)
        vz.setContentsMargins(0, 0, 0, 0)
        vz.addWidget(self.vorlage, 1)
        vz.addWidget(vorlagen_knopf)
        self.vorlage_info = QLabel(objectName="leise")
        self.vorlage_info.setWordWrap(True)
        self.art.currentIndexChanged.connect(self._art_gewaehlt)
        self.gewicht = QDoubleSpinBox()
        self.gewicht.setRange(0.5, 10)
        self.gewicht.setSingleStep(0.5)
        self.gewicht.setDecimals(1)
        self.gewicht.setValue(spalte.gewicht if spalte else 1.0)
        form = QFormLayout(self)
        form.addRow("Datum:", self.datum)
        form.addRow("Text:", self.text)
        form.addRow("Eintragen als:", self.art)
        self.vorlage_label = QLabel("Raster:")
        form.addRow(self.vorlage_label, self.vorlage_zeile)
        form.addRow(self.vorlage_info)
        form.addRow("Gewicht:", self.gewicht)
        erkl = QLabel("Das Gewicht zählt im Durchschnitt: Eine Spalte mit Gewicht 2 zählt doppelt. "
                      "Noten und ++ bis –– werden zusammen gerechnet (++ = 1 … –– = 5).", objectName="leise")
        erkl.setWordWrap(True)
        form.addRow(erkl)
        self.meldung = Hinweis()
        form.addRow(self.meldung)
        box = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel)
        box.button(QDialogButtonBox.StandardButton.Ok).setText("Speichern" if spalte else "Anlegen")
        box.accepted.connect(self._ok)
        box.rejected.connect(self.reject)
        form.addRow(box)
        self._art_gewaehlt()
        if raster and not spalte:
            self._vorlage_gewaehlt()
        self.text.setFocus()

    def _art_gewaehlt(self, *_) -> None:
        r = self.art.currentData() == "raster"
        for w in (self.vorlage_label, self.vorlage_zeile, self.vorlage_info):
            w.setVisible(r)
        if r and not self.text.text().strip():
            self._vorlage_gewaehlt()
        self._info()
        self.adjustSize()

    def _vorlage_gewaehlt(self, *_) -> None:
        # leerer Text: kurzer Name aus der Vorlage (z. B. „Referat“)
        if self.vorlage.currentData() is not None and not self.text.text().strip():
            self.text.setText(self.vorlage.currentText().split(" ")[0].split("/")[0].strip()[:20])
        self._info()

    def _info(self) -> None:
        r = self.gewaehltes_raster()
        self.vorlage_info.setText(r.beschreibung() + " · Note über den Standard-Notenschlüssel" if r else "")

    def _vorlagen(self) -> None:
        from notenverwaltung.ui.raster_dialoge import VorlagenDialog

        bisher = self.vorlage.currentData()
        d = VorlagenDialog(self.vl, self, waehle=bisher)
        self._vorlagen_dialog = d
        d.exec()
        self.vorlage.blockSignals(True)
        while self.vorlage.count() and self.vorlage.itemData(self.vorlage.count() - 1) is not None:
            self.vorlage.removeItem(self.vorlage.count() - 1)
        for v in self.vl.alle():
            self.vorlage.addItem(v.name, v.id)
        i = self.vorlage.findData(bisher)
        self.vorlage.setCurrentIndex(i if i >= 0 else 0)
        self.vorlage.blockSignals(False)
        self._vorlage_gewaehlt()

    def gewaehltes_raster(self):
        # Das Raster, das die Spalte bekommt (mit Kopie des Standard-Notenschlüssels), oder None
        if self.art.currentData() != "raster":
            return None
        vid = self.vorlage.currentData()
        if vid is None:
            return self.spalte_alt.raster if self.spalte_alt and self.spalte_alt.ist_raster else None
        from notenverwaltung.modell.arbeiten import Arbeiten

        v = self.vl.hole(vid)
        return v.raster.mit_schluessel(Arbeiten(self.st.v).standard_schluessel(self.gruppe.notensystem), v.name)

    def _ok(self) -> None:
        art = self.art.currentData()
        try:
            raster = self.gewaehltes_raster()
            if art == "raster" and raster is None:
                raise StundenFehler("Bitte eine Vorlage für das Raster wählen (oder unter „Vorlagen …“ anlegen).")
            art = "note" if art == "raster" else art
            if self.spalte_alt:
                self.ergebnis = self.st.aendere_spalte(self.spalte_alt.id, self.datum.wert(), self.text.text(),
                                                       self.gewicht.value(), art, raster)
            else:
                self.ergebnis = self.st.lege_spalte_an(self.gruppe.id, self.datum.wert(), self.text.text(),
                                                       self.gewicht.value(), art, raster)
        except StundenFehler as e:
            self.meldung.setze(str(e), "fehler")
            return
        self.accept()


class StundenModell(QAbstractTableModel):
    fehler = Signal(str)
    neu_berechnet = Signal()

    def __init__(self, st: Stunden, sd: Stammdaten) -> None:
        super().__init__()
        self.st, self.sd = st, sd
        self.gruppe: Lerngruppe | None = None
        self.system = Notensystem.von("sek1")
        self.von = self.bis = date.today()
        self.spalten: list[Spalte] = []
        self.mitglieder: list[Mitglied] = []
        self.eintraege: dict = {}
        self.bewertungen: dict = {}             # Bewertungsraster: (Schüler-ID, Spalten-ID) → Bewertung
        self.klasse: str | None = None          # Klassenfilter (None = alle)

    def lade(self, gruppe: Lerngruppe, von: date, bis: date) -> None:
        self.beginResetModel()
        self.gruppe, self.von, self.bis = gruppe, von, bis
        self.system = Notensystem.von(gruppe.notensystem)
        self.eintraege = self.st.eintraege(gruppe.id)
        self.bewertungen = self.st.bewertungen(gruppe.id)
        self.spalten = [s for s in self.st.spalten(gruppe.id) if von <= s.datum <= bis]
        alle = self.sd.mitglieder(gruppe.id)
        self.mitglieder = [m for m in alle if (m.ende is None or m.ende >= von) and (m.beginn is None or m.beginn <= bis)
                           and (self.klasse is None or m.klasse == self.klasse)]
        self.endResetModel()
        self.neu_berechnet.emit()

    @property
    def tage(self) -> list[date]:
        return [s.datum for s in self.spalten]

    def aktualisiere(self) -> None:
        self.eintraege = self.st.eintraege(self.gruppe.id)
        self.bewertungen = self.st.bewertungen(self.gruppe.id)
        self.dataChanged.emit(self.index(0, 0), self.index(self.rowCount() - 1, self.columnCount() - 1))
        self.neu_berechnet.emit()

    def eingabe_bereich(self) -> tuple[int, int, int]:
        return FEST, FEST + len(self.spalten) - 1, len(self.mitglieder)

    def spalte(self, spalte: int) -> Spalte | None:
        return self.spalten[spalte - FEST] if FEST <= spalte < FEST + len(self.spalten) else None

    def tag(self, spalte: int) -> date | None:
        s = self.spalte(spalte)
        return s.datum if s else None

    def rowCount(self, parent=QModelIndex()) -> int:  # noqa: N802
        return 0 if parent.isValid() else len(self.mitglieder)

    def columnCount(self, parent=QModelIndex()) -> int:  # noqa: N802
        return 0 if parent.isValid() or self.gruppe is None else FEST + len(self.spalten)

    def headerData(self, abschnitt, ausrichtung, rolle=Qt.ItemDataRole.DisplayRole):  # noqa: N802
        if ausrichtung != Qt.Orientation.Horizontal:
            return None
        sp = self.spalte(abschnitt)
        if rolle == Qt.ItemDataRole.DisplayRole:
            return ["Nr.", "Name", "Kl.", "Ø"][abschnitt] if sp is None else sp.kopf
        if rolle == Qt.ItemDataRole.ToolTipRole and sp is not None:
            extra = ("\n" + sp.raster.beschreibung() + "\nZelle: Doppelklick oder Enter = bewerten · "
                     "Rechtsklick auf die Überschrift: Rückmeldezettel drucken") if sp.ist_raster else ""
            return sp.beschreibung + extra + "\nDoppelklick oder Rechtsklick: Spalte ändern oder löschen"
        return None

    def _erlaubt(self, index) -> bool:
        d = self.tag(index.column())
        return d is not None and 0 <= index.row() < len(self.mitglieder) and self.mitglieder[index.row()].aktiv_am(d)

    def flags(self, index):
        f = Qt.ItemFlag.ItemIsEnabled | Qt.ItemFlag.ItemIsSelectable
        sp = self.spalte(index.column())
        if self._erlaubt(index) and not (sp is not None and sp.ist_raster):   # Raster: Bewerten-Dialog
            f |= Qt.ItemFlag.ItemIsEditable
        return f

    def bewertung(self, index):
        sp = self.spalte(index.column())
        if sp is None or not sp.ist_raster or not 0 <= index.row() < len(self.mitglieder):
            return None
        return self.bewertungen.get((self.mitglieder[index.row()].schueler.id, sp.id))

    def schnitt(self, m: Mitglied):
        return self.st.schnitt(self.gruppe.id, m.schueler.id, self.von, self.bis, self.eintraege)

    def eintrag(self, index):
        sp = self.spalte(index.column())
        if sp is None or not 0 <= index.row() < len(self.mitglieder):
            return None
        return self.eintraege.get((self.mitglieder[index.row()].schueler.id, sp.id))

    def data(self, index, rolle=Qt.ItemDataRole.DisplayRole):
        if not index.isValid():
            return None
        m = self.mitglieder[index.row()]
        s = index.column()
        sp = self.spalte(s)
        b = self.eintrag(index)
        farben = aktuelle_farben()
        if rolle in (Qt.ItemDataRole.DisplayRole, Qt.ItemDataRole.EditRole):
            if s == 0:
                return str(m.nummer)
            if s == 1:
                return f"{m.schueler.nachname}, {m.schueler.vorname}"
            if s == 2:
                return m.klasse
            if s == 3:
                sch = self.schnitt(m)
                if sch.wert is None:
                    return ""
                note = vorschlag(sch, self.system)
                return f"{sch.wert:.1f}".replace(".", ",") + f" → {note.kurz}"
            rb = self.bewertung(index)
            if b is None:
                if rb is not None and rolle == Qt.ItemDataRole.DisplayRole:
                    return f"{rb.bewertet}/{len(rb.wahl)}"
                return "" if self._erlaubt(index) or rolle == Qt.ItemDataRole.EditRole else "—"
            if rolle == Qt.ItemDataRole.EditRole and b.note is not None:
                return b.note.kurz.rstrip("P")
            notiz = b.notiz or (rb is not None and rb.kommentar)
            return b.symbol + (" ✎" if notiz and rolle == Qt.ItemDataRole.DisplayRole else "")
        if rolle == Qt.ItemDataRole.TextAlignmentRole and s != 1:
            return int(Qt.AlignmentFlag.AlignCenter)
        if rolle == Qt.ItemDataRole.ForegroundRole:
            if b is None and self.bewertung(index) is not None:
                return QBrush(QColor(farben.warnung))           # Raster angefangen, noch ohne Note
            if b is not None:
                r = b.rechen
                return QBrush(QColor(farben.akzent if r < 2.5 else farben.fehler if r > 3.5 else farben.text))
            if sp is not None and not self._erlaubt(index):
                return QBrush(QColor(farben.text_leise))
        if rolle == Qt.ItemDataRole.FontRole and (b is not None or s == 3):
            f = QFont()
            f.setBold(True)
            return f
        if rolle == Qt.ItemDataRole.BackgroundRole and s == 3:
            return QBrush(QColor(farben.flaeche_hoch))
        if rolle == Qt.ItemDataRole.ToolTipRole:
            if s == 3:
                sch = self.schnitt(m)
                return (sch.text() + " – Vorschlag für die mündliche Note") if sch.wert is not None else None
            rb = self.bewertung(index)
            if rb is not None:
                return self._raster_tipp(sp, rb)
            if b is not None:
                titel = f"„{sp.bezeichnung}“ am " if sp.bezeichnung else "am "
                return f"{b.symbol} {titel}{b.datum:%d.%m.%Y}" + (f"\n{b.notiz}" if b.notiz else "")
            if sp is not None and sp.ist_raster and self._erlaubt(index):
                return "Doppelklick oder Enter: mit dem Raster bewerten"
            if sp is not None and not self._erlaubt(index):
                return "An diesem Tag nicht in der Lerngruppe."
            if sp is not None and sp.noten:
                return "Note eintragen: " + self.system.beispiele
        return None

    def _raster_tipp(self, sp: Spalte, rb) -> str:
        zeilen = []
        for k, w in zip(sp.raster.kriterien, rb.wahl):
            if w is None:
                zeilen.append(f"{k.titel}: –")
            else:
                zeilen.append(f"{k.titel}: {k.stufen[w].text} ({zahl_text(k.gewicht * k.stufen[w].punkte)} P.)")
        p = sp.raster.punkte(list(rb.wahl))
        kopf = (f"{zahl_text(p)} von {zahl_text(sp.raster.hoechstpunkte)} Punkten" if p is not None
                else f"{rb.bewertet} von {len(rb.wahl)} Kriterien bewertet – noch keine Note")
        if rb.note_manuell is not None:
            kopf += f" · Note festgesetzt: {rb.note_manuell.kurz}"
        return "\n".join([kopf] + zeilen + ([f"\n{rb.kommentar}"] if rb.kommentar else []))

    def setData(self, index, wert, rolle=Qt.ItemDataRole.EditRole):  # noqa: N802
        if rolle != Qt.ItemDataRole.EditRole or not self._erlaubt(index):
            return False
        sp = self.spalte(index.column())
        try:
            w = self.st.eingabe(sp, str(wert), self.system)
            self.st.trage_ein(sp.id, self.mitglieder[index.row()].schueler.id, w)
        except StundenFehler as e:
            self.fehler.emit(str(e))
            return False
        self.fehler.emit("")
        self.aktualisiere()
        return True

    def leere(self, indizes) -> None:
        for i in indizes:
            if self._erlaubt(i):
                self.st.trage_ein(self.spalte(i.column()).id, self.mitglieder[i.row()].schueler.id, None)
        self.aktualisiere()


class StundenTab(QWidget):
    geaendert = Signal()
    klasse: str | None = None          # Klassenfilter der Lerngruppe (None = alle)

    def __init__(self) -> None:
        super().__init__()
        self.sd: Stammdaten | None = None
        self.jahr: Schuljahr | None = None
        self.gruppe: Lerngruppe | None = None
        self.modell: StundenModell | None = None
        self.zeitraum = QComboBox()
        self.zeitraum.setMinimumWidth(200)
        self.zeitraum.currentIndexChanged.connect(self._laden)
        self.datum = Datumsfeld()
        neu = QPushButton("Stunde hinzufügen")
        neu.setToolTip("Legt eine Spalte für diesen Tag an (++ bis ––, ohne Text) – Einträge folgen per Tastatur.")
        neu.clicked.connect(self.stunde_hinzufuegen)
        spalte = self.k_spalte = QPushButton("Spalte …")
        spalte.setToolTip("Spalte mit kurzem Text (z. B. „a1“), Gewicht und Art (++ bis –– oder Noten)")
        spalte.clicked.connect(self.spalte_hinzufuegen)
        raster = self.k_raster = QPushButton("Raster …")
        raster.setToolTip("Spalte mit Bewertungsraster für Referat, Projekt, Plakat … – Kriterien anklicken, "
                          "die Note wird berechnet (Vorlagen: Bearbeiten → Vorlagen für Bewertungsraster)")
        raster.clicked.connect(lambda: self.spalte_hinzufuegen(raster=True))
        lw = self.k_lernwerkstatt = QPushButton("Lernwerkstatt …")
        lw.setToolTip("Noten aus der Lernwerkstatt einlesen (Datei aus dem Bewertungsprogramm). Wiederholtes Einlesen "
                      "aktualisiert dieselben Spalten.")
        lw.clicked.connect(self.lernwerkstatt)
        self.k_uebernehmen = QPushButton("Ø als Note übernehmen …")
        self.k_uebernehmen.setToolTip("Für alle ohne mündliche Note in diesem Zeitraum den Vorschlag aus der "
                                      "Schnellerfassung eintragen. Vorhandene Noten bleiben.")
        self.k_uebernehmen.clicked.connect(self.uebernehmen)
        oben = QHBoxLayout()
        oben.addWidget(QLabel("Zeitraum:"))
        oben.addWidget(self.zeitraum)
        oben.addSpacing(4)
        oben.addWidget(self.datum)
        oben.addWidget(neu)
        oben.addWidget(spalte)
        oben.addWidget(raster)
        oben.addStretch(1)
        oben.addWidget(self.k_uebernehmen)
        self.raster = EingabeRaster()
        self.raster.nach_rechts = False
        self.raster.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
        self.raster.customContextMenuRequested.connect(self._kontextmenue)
        kopf = self.raster.horizontalHeader()
        kopf.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
        kopf.customContextMenuRequested.connect(self._kopfmenue)
        kopf.sectionDoubleClicked.connect(self.spalte_bearbeiten)
        self.raster.doubleClicked.connect(self._doppelklick)
        self.raster.installEventFilter(self)
        self.meldung = Hinweis()
        self.hilfe = QLabel("Eingabe: ++  +  o  -  --  (oder 1 bis 5), in Notenspalten die Note · Entf löscht · "
                            "Rechtsklick: Notiz · Doppelklick auf die Überschrift: Text, Gewicht, Datum ändern · "
                            "Rasterspalten: Doppelklick oder Enter = bewerten · "
                            "Ø → Vorschlag für die mündliche Note (++ = 1 … –– = 5)", objectName="leise")
        self.hilfe.setWordWrap(True)
        lay = QVBoxLayout(self)
        lay.setContentsMargins(0, 8, 0, 0)
        lay.addLayout(oben)
        lay.addWidget(self.raster, 1)
        lay.addWidget(self.meldung)
        unten = QHBoxLayout()
        unten.addWidget(self.hilfe, 1)
        unten.addWidget(lw, 0, Qt.AlignmentFlag.AlignBottom)
        lay.addLayout(unten)

    # ---- Anzeige ---------------------------------------------------------------------------------
    def zeige(self, sd: Stammdaten, jahr: Schuljahr, gruppe: Lerngruppe) -> None:
        if self.sd is not sd or self.modell is None:
            self.sd = sd
            self.mu = Muendlich(sd.v)
            self.st = Stunden(sd.v)
            self.modell = StundenModell(self.st, sd)
            self.modell.fehler.connect(lambda t: self.meldung.setze(t, "fehler"))
            self.raster.setModel(self.modell)
        self.modell.klasse = self.klasse
        self.jahr, self.gruppe = jahr, gruppe
        self.datum.begrenze(jahr.beginn, jahr.ende)
        heute = date.today()
        self.datum.setze(min(max(heute, jahr.beginn), jahr.ende))
        bisher = self.zeitraum.currentData()
        self.zeitraum.blockSignals(True)
        self.zeitraum.clear()
        self.zeitraeume: list[Zeitraum] = self.mu.zeitraeume(gruppe.id)
        for z in self.zeitraeume:
            self.zeitraum.addItem(f"{z.bezeichnung} ({z.beginn:%d.%m.}–{z.ende:%d.%m.})", z.id)
        self.zeitraum.addItem("ganzes Schuljahr", None)
        idx = self.zeitraum.findData(bisher) if bisher is not None else -1
        if idx < 0:
            idx = next((i for i, z in enumerate(self.zeitraeume) if z.beginn <= heute <= z.ende), 0)
        self.zeitraum.setCurrentIndex(idx)
        self.zeitraum.blockSignals(False)
        self._laden()

    def aktueller_zeitraum(self) -> Zeitraum | None:
        zid = self.zeitraum.currentData()
        return next((z for z in self.zeitraeume if z.id == zid), None)

    def _laden(self, *_) -> None:
        if self.gruppe is None:
            return
        z = self.aktueller_zeitraum()
        von, bis = (z.beginn, z.ende) if z else (self.jahr.beginn, self.jahr.ende)
        self.modell.lade(self.gruppe, von, bis)
        self.k_uebernehmen.setEnabled(z is not None)
        k = self.raster.horizontalHeader()
        k.setMinimumHeight(44)
        k.setSectionResizeMode(QHeaderView.ResizeMode.Fixed)
        for s, b in ((0, 34), (1, 200), (2, 42), (3, 84)):
            self.raster.setColumnWidth(s, b)
        for s in range(FEST, self.modell.columnCount()):
            self.raster.setColumnWidth(s, 84 if self.modell.spalte(s).ist_raster else 64)
        self.meldung.setze("" if self.modell.spalten else
                           "Noch keine Stunde in diesem Zeitraum – Datum wählen und „Stunde hinzufügen“.", "info")
        if self.modell.spalten:      # zur neuesten Spalte
            self.raster.setCurrentIndex(self.modell.index(0, FEST + len(self.modell.spalten) - 1))

    def _zeige_spalte(self, sp: Spalte) -> None:
        """Lädt neu (bei Bedarf im passenden Zeitraum) und setzt den Cursor in die Spalte."""
        z = self.aktueller_zeitraum()
        if z is not None and not z.beginn <= sp.datum <= z.ende:     # Tag liegt woanders: passenden Zeitraum zeigen
            passend = next((i for i, x in enumerate(self.zeitraeume) if x.beginn <= sp.datum <= x.ende), None)
            self.zeitraum.setCurrentIndex(passend if passend is not None else self.zeitraum.count() - 1)
        else:
            self._laden()
        ids = [s.id for s in self.modell.spalten]
        if sp.id in ids:
            self.raster.setCurrentIndex(self.modell.index(0, FEST + ids.index(sp.id)))
            self.raster.setFocus()

    def stunde_hinzufuegen(self) -> None:
        sp = self.st.tagesspalte(self.gruppe.id, self.datum.wert(), anlegen=True)
        self._zeige_spalte(sp)
        self.geaendert.emit()

    def spalte_hinzufuegen(self, raster: bool = False) -> None:
        d = SpaltenDialog(self.st, self.gruppe, self.jahr, self.datum.wert(), parent=self, raster=raster)
        self._spaltendialog = d       # für Tests erreichbar
        if d.exec() and d.ergebnis:
            self._zeige_spalte(d.ergebnis)
            self.geaendert.emit()

    def spalte_bearbeiten(self, abschnitt: int) -> None:
        sp = self.modell.spalte(abschnitt)
        if sp is None:
            return
        d = SpaltenDialog(self.st, self.gruppe, self.jahr, sp.datum, sp, parent=self)
        self._spaltendialog = d
        if d.exec() and d.ergebnis:
            self._zeige_spalte(d.ergebnis)
            self.geaendert.emit()

    def spalte_loeschen(self, abschnitt: int) -> None:
        sp = self.modell.spalte(abschnitt)
        if sp is None:
            return
        n = self.st.anzahl(sp.id)
        if n and not frage(self, "Spalte löschen", f"Die Spalte {sp.beschreibung} mit {n} "
                           f"{'Eintrag' if n == 1 else 'Einträgen'} löschen? (Bearbeiten → Rückgängig holt sie zurück.)",
                           ja="Löschen"):
            return
        self.st.loesche_spalte(sp.id)
        self._laden()
        self.geaendert.emit()

    def _kopfmenue(self, pos) -> None:
        abschnitt = self.raster.horizontalHeader().logicalIndexAt(pos)
        if self.modell.spalte(abschnitt) is None:
            return
        sp = self.modell.spalte(abschnitt)
        menue = QMenu(self)
        aendern = menue.addAction("Spalte ändern …")
        loeschen = menue.addAction("Spalte löschen …")
        zettel = None
        if sp.ist_raster:
            menue.addSeparator()
            zettel = menue.addAction("Rückmeldezettel drucken …")
        aktion = menue.exec(self.raster.horizontalHeader().mapToGlobal(pos))
        if aktion is aendern:
            self.spalte_bearbeiten(abschnitt)
        elif aktion is loeschen:
            self.spalte_loeschen(abschnitt)
        elif aktion is not None and aktion is zettel:
            self.rueckmeldezettel(sp)

    def aktuelle_person(self) -> int | None:
        r = self.raster.currentIndex().row()
        return self.modell.mitglieder[r].schueler.id if self.modell and 0 <= r < len(self.modell.mitglieder) else None

    def markiere_person(self, sid: int) -> None:
        ids = [m.schueler.id for m in self.modell.mitglieder] if self.modell else []
        if sid in ids:
            spalte = max(FEST, self.raster.currentIndex().column())
            self.raster.setCurrentIndex(self.modell.index(ids.index(sid), spalte))
            self.raster.setFocus()

    # ---- Aktionen --------------------------------------------------------------------------------
    def _kontextmenue(self, pos) -> None:
        index = self.raster.indexAt(pos)
        if not self.modell._erlaubt(index):
            return
        m = self.modell.mitglieder[index.row()]
        sp = self.modell.spalte(index.column())
        b = self.modell.eintrag(index)
        menue = QMenu(self)
        if sp.ist_raster:
            bewerten = menue.addAction("Bewerten …")
            bewerten.triggered.connect(lambda: self.bewerten(index))
            weg = menue.addAction("Bewertung löschen")
            weg.setEnabled(b is not None or self.modell.bewertung(index) is not None)
            weg.triggered.connect(lambda: self._setze(m, sp, None))
            menue.exec(self.raster.viewport().mapToGlobal(pos))
            return
        if not sp.noten:
            for w, symbol in SYMBOLE.items():
                a = menue.addAction(symbol)
                a.setCheckable(True)
                a.setChecked(b is not None and b.wert == w)
                a.triggered.connect(lambda _=False, w=w: self._setze(m, sp, w))
            menue.addSeparator()
        notiz = menue.addAction("Notiz …")
        notiz.setEnabled(b is not None)
        loeschen = menue.addAction("Löschen")
        loeschen.setEnabled(b is not None)
        loeschen.triggered.connect(lambda: self._setze(m, sp, None))
        aktion = menue.exec(self.raster.viewport().mapToGlobal(pos))
        if aktion is notiz and b is not None:
            titel = f"„{sp.bezeichnung}“, " if sp.bezeichnung else ""
            text, ok = QInputDialog.getText(self, "Notiz", f"{m.schueler.vorname} {m.schueler.nachname}, "
                                                           f"{titel}{sp.datum:%d.%m.%Y}:", text=b.notiz)
            if ok:
                self.st.setze_notiz_in(sp.id, m.schueler.id, text)
                self.modell.aktualisiere()

    # ---- Bewertungsraster
    def _doppelklick(self, index) -> None:
        sp = self.modell.spalte(index.column())
        if sp is not None and sp.ist_raster:
            self.bewerten(index)

    def eventFilter(self, objekt, ereignis) -> bool:  # noqa: N802
        if (objekt is self.raster and ereignis.type() == QEvent.Type.KeyPress
                and ereignis.key() in (Qt.Key.Key_Return, Qt.Key.Key_Enter, Qt.Key.Key_Space)
                and self.raster.state() != self.raster.State.EditingState and self.modell is not None):
            index = self.raster.currentIndex()
            sp = self.modell.spalte(index.column())
            if sp is not None and sp.ist_raster:
                self.bewerten(index)
                return True
        return super().eventFilter(objekt, ereignis)

    def bewerten(self, index) -> None:
        """Bewerten-Dialog bei der Person dieser Zeile; blättert durch alle, die am Tag dabei sind."""
        from notenverwaltung.ui.raster_dialoge import RasterBewertenDialog

        sp = self.modell.spalte(index.column())
        if sp is None or not sp.ist_raster:
            return
        personen = [m for m in self.modell.mitglieder if m.aktiv_am(sp.datum)]
        if not personen:
            return
        zeile = index.row() if 0 <= index.row() < len(self.modell.mitglieder) else 0
        m = self.modell.mitglieder[zeile] if self.modell.mitglieder else None
        start = personen.index(m) if m in personen else 0
        d = RasterBewertenDialog(self.st, sp, personen, start, self.modell.system, self.gruppe.fach, self)
        self._bewerten_dialog = d        # für Tests erreichbar
        d.exec()
        self.modell.aktualisiere()
        if d.gespeichert:
            self.geaendert.emit()
        ids = [x.schueler.id for x in self.modell.mitglieder]
        if d.person.schueler.id in ids:
            self.raster.setCurrentIndex(self.modell.index(ids.index(d.person.schueler.id), index.column()))

    def rueckmeldezettel(self, sp: Spalte) -> None:
        from PySide6.QtWidgets import QCheckBox

        from notenverwaltung.ausgabe.rasterzettel import Rasterzettel
        from notenverwaltung.ui.vorschau_dialog import VorschauDialog

        optionen = QWidget()
        lay = QVBoxLayout(optionen)
        lay.setContentsMargins(0, 0, 0, 0)
        punkte = QCheckBox("Punkte zeigen")
        punkte.setChecked(True)
        tendenz = QCheckBox("Note mit Tendenz (gut (+))")
        zwei = QCheckBox("Zwei Zettel je Seite, wenn sie passen")
        zwei.setChecked(True)
        offen = QCheckBox("Auch unvollständig Bewertete")
        for w in (punkte, tendenz, zwei, offen):
            lay.addWidget(w)
        hinweis = QLabel("Zettel gibt es für alle, die in diesem Raster eine Note haben – in der Reihenfolge der "
                         "Tabelle (Klassenfilter gilt).", objectName="leise")
        hinweis.setWordWrap(True)
        lay.addWidget(hinweis)

        def baue():
            bew = self.st.bewertungen(self.gruppe.id)
            liste = [(m, bew[(m.schueler.id, sp.id)]) for m in self.modell.mitglieder
                     if (m.schueler.id, sp.id) in bew
                     and (bew[(m.schueler.id, sp.id)].note is not None or offen.isChecked())]
            return Rasterzettel(sp, self.gruppe.bezeichnung, liste, self.modell.system, punkte.isChecked(),
                                tendenz.isChecked(), zwei.isChecked())

        name = f"Rückmeldung {sp.bezeichnung or 'Raster'} {self.gruppe.bezeichnung} {sp.datum:%Y-%m-%d}.pdf"
        d = VorschauDialog(f"Rückmeldezettel – {sp.bezeichnung or sp.raster.name}", baue, optionen, self.sd.v,
                           name, self)
        for w in (punkte, tendenz, zwei, offen):
            w.toggled.connect(d.aktualisieren)
        d.aktualisieren()
        self._zettel_dialog = d
        d.exec()

    def _setze(self, m: Mitglied, sp: Spalte, wert) -> None:
        self.st.trage_ein(sp.id, m.schueler.id, wert)
        self.modell.aktualisiere()

    def vorschlaege(self) -> list[tuple[Mitglied, object]]:
        """(Person, Note) für alle ohne mündliche Note im gewählten Zeitraum, die Einträge haben."""
        z = self.aktueller_zeitraum()
        if z is None:
            return []
        noten = self.mu.noten(self.gruppe.id)
        system = Notensystem.von(self.gruppe.notensystem)
        liste = []
        for m in self.modell.mitglieder:
            if not z.erfasst(m) or (z.id, m.schueler.id) in noten:
                continue
            note = vorschlag(self.modell.schnitt(m), system)
            if note is not None:
                liste.append((m, note))
        return liste

    def lernwerkstatt(self, pfad: str | None = None) -> None:
        if self.gruppe is None or self.sd is None:
            return
        from notenverwaltung.ui.lernwerkstatt_dialog import LernwerkstattDialog
        d = LernwerkstattDialog(self.sd, self.gruppe, self, pfad)
        if d.exec() and d.bericht is not None:
            self._laden()
            self.meldung.setze("Lernwerkstatt: " + d.bericht.text(), "warnung" if d.bericht.von_hand else "ok")
            self.geaendert.emit()

    def uebernehmen(self) -> None:
        z = self.aktueller_zeitraum()
        liste = self.vorschlaege()
        if z is None:
            return
        if not liste:
            self.meldung.setze("Niemand ohne mündliche Note hat in diesem Zeitraum Einträge.", "info")
            return
        namen = ", ".join(f"{m.schueler.vorname} {m.schueler.nachname[:1]}. {n.kurz}" for m, n in liste[:8])
        if not frage(self, "Vorschläge übernehmen",
                     f"Für {len(liste)} {'Person' if len(liste) == 1 else 'Personen'} ohne mündliche Note in "
                     f"„{z.bezeichnung}“ den Durchschnitt der Schnellerfassung als Note eintragen?\n\n{namen}"
                     + (" …" if len(liste) > 8 else "") + "\n\nVorhandene Noten bleiben unverändert.",
                     ja="Übernehmen"):
            return
        for m, note in liste:
            self.mu.setze_note(z.id, m.schueler.id, note)
        self.meldung.setze(f"{len(liste)} mündliche Noten übernommen.", "ok")
        self.geaendert.emit()
