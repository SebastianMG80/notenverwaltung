"""Bewertungsraster: Person bewerten (Raster als anklickbare Tabelle) und Vorlagen bearbeiten."""

from __future__ import annotations

from PySide6.QtCore import QEvent, Qt, Signal
from PySide6.QtGui import QColor, QFont, QKeySequence, QShortcut
from PySide6.QtWidgets import (
    QAbstractItemView,
    QCheckBox,
    QDialog,
    QDialogButtonBox,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QLineEdit,
    QListWidget,
    QListWidgetItem,
    QPlainTextEdit,
    QPushButton,
    QSpinBox,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)

from notenverwaltung.modell.noten import Notensystem, zahl_text
from notenverwaltung.modell.raster import MAX_KRITERIEN, MAX_STUFEN, Kriterium, Raster, RasterFehler, Stufe, Vorlagen
from notenverwaltung.modell.rueckmeldung import Textbausteine, aufzaehlung, fuelle
from notenverwaltung.modell.stammdaten import Mitglied
from notenverwaltung.modell.stunden import Spalte, Stunden, StundenFehler
from notenverwaltung.ui.bausteine import Hinweis, aktuelle_farben, frage


def _zahl(text: str) -> float:
    return float(text.strip().replace(",", "."))


# ---- Bewerten -------------------------------------------------------------------------------------------------

class RasterTabelle(QTableWidget):
    """Zeilen = Kriterien, Spalten = Stufen (schwächste links). Klick oder Ziffer wählt die Stufe."""

    gewaehlt = Signal()

    def __init__(self, raster: Raster, parent: QWidget | None = None) -> None:
        n = max(len(k.stufen) for k in raster.kriterien)
        super().__init__(len(raster.kriterien), 1 + n, parent)
        self.raster = raster
        self.wahl: list[int | None] = [None] * len(raster.kriterien)
        kopf = ["Kriterium"]
        for j in range(n):
            punkte = {k.stufen[j].punkte for k in raster.kriterien if j < len(k.stufen)}
            kopf.append(f"{zahl_text(punkte.pop())} P." if len(punkte) == 1 else f"Stufe {j + 1}")
        self.setHorizontalHeaderLabels(kopf)
        self.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.setSelectionMode(QAbstractItemView.SelectionMode.NoSelection)
        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        self.setWordWrap(True)
        self.verticalHeader().setVisible(False)
        self.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        self.horizontalHeader().setSectionResizeMode(0, QHeaderView.ResizeMode.Fixed)
        self.setColumnWidth(0, 170)
        fett = QFont()
        fett.setBold(True)
        for r, k in enumerate(raster.kriterien):
            titel = QTableWidgetItem(k.titel + (f"\n×{zahl_text(k.gewicht)}" if k.gewicht != 1 else ""))
            titel.setFont(fett)
            titel.setToolTip(f"{k.titel}: Gewicht {zahl_text(k.gewicht)}, höchstens {zahl_text(k.hoechstpunkte)} Punkte")
            self.setItem(r, 0, titel)
            for j in range(n):
                if j < len(k.stufen):
                    s = k.stufen[j]
                    item = QTableWidgetItem(s.text or f"{zahl_text(s.punkte)} P.")
                    item.setToolTip(f"{zahl_text(s.punkte)} Punkte (× {zahl_text(k.gewicht)}) – Taste {j + 1}")
                else:
                    item = QTableWidgetItem("")
                    item.setFlags(Qt.ItemFlag.NoItemFlags)
                self.setItem(r, 1 + j, item)
        self.cellClicked.connect(self._klick)
        self.resizeRowsToContents()
        self.setCurrentCell(0, 1)

    def setze(self, wahl) -> None:
        self.wahl = list(wahl)
        self._faerben()

    def _waehle(self, r: int, j: int | None) -> None:
        if not 0 <= r < len(self.raster.kriterien):
            return
        if j is not None and not 0 <= j < len(self.raster.kriterien[r].stufen):
            return
        self.wahl[r] = j
        self._faerben()
        self.gewaehlt.emit()

    def _klick(self, r: int, c: int) -> None:
        if c == 0:
            return
        j = c - 1
        self._waehle(r, None if self.wahl[r] == j else j)

    def _faerben(self) -> None:
        f = aktuelle_farben()
        for r, k in enumerate(self.raster.kriterien):
            for j in range(len(k.stufen)):
                item = self.item(r, 1 + j)
                an = self.wahl[r] == j
                item.setBackground(QColor(f.akzent) if an else QColor(0, 0, 0, 0))
                item.setForeground(QColor("#ffffff") if an else QColor(f.text))
                schrift = item.font()
                schrift.setBold(an)
                item.setFont(schrift)
            titel = self.item(r, 0)
            titel.setForeground(QColor(f.text if self.wahl[r] is not None else f.warnung))

    def keyPressEvent(self, ereignis) -> None:  # noqa: N802
        r = max(0, self.currentRow())
        text = ereignis.text()
        if text.isdigit() and text != "0":
            self._waehle(r, int(text) - 1)
            if r + 1 < self.rowCount():
                self.setCurrentCell(r + 1, self.currentColumn())
            return
        if ereignis.key() in (Qt.Key.Key_Delete, Qt.Key.Key_Backspace):
            self._waehle(r, None)
            return
        if ereignis.key() in (Qt.Key.Key_Left, Qt.Key.Key_Right):
            neu = (self.wahl[r] if self.wahl[r] is not None else -1) + (1 if ereignis.key() == Qt.Key.Key_Right else -1)
            if 0 <= neu < len(self.raster.kriterien[r].stufen):
                self._waehle(r, neu)
            return
        super().keyPressEvent(ereignis)


class UebertragenDialog(QDialog):
    """Bewertung auf weitere Personen übertragen (z. B. Gruppenarbeit)."""

    def __init__(self, personen: list[tuple[Mitglied, bool]], parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setWindowTitle("Bewertung übertragen")
        self.liste = QListWidget()
        for m, bewertet in personen:
            item = QListWidgetItem(f"{m.schueler.nachname}, {m.schueler.vorname}" + ("  (schon bewertet)" if bewertet else ""))
            item.setFlags(item.flags() | Qt.ItemFlag.ItemIsUserCheckable)
            item.setCheckState(Qt.CheckState.Unchecked)
            item.setData(Qt.ItemDataRole.UserRole, m.schueler.id)
            self.liste.addItem(item)
        self.kommentar = QCheckBox("Kommentar mit übertragen")
        self.kommentar.setChecked(True)
        lay = QVBoxLayout(self)
        lay.addWidget(QLabel("Dieselben Stufen (und die festgesetzte Note) für diese Personen eintragen.\n"
                             "Vorhandene Bewertungen werden ersetzt."))
        lay.addWidget(self.liste, 1)
        lay.addWidget(self.kommentar)
        box = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel)
        box.button(QDialogButtonBox.StandardButton.Ok).setText("Übertragen")
        box.accepted.connect(self.accept)
        box.rejected.connect(self.reject)
        lay.addWidget(box)
        self.resize(420, 480)

    def gewaehlt(self) -> list[int]:
        return [self.liste.item(i).data(Qt.ItemDataRole.UserRole) for i in range(self.liste.count())
                if self.liste.item(i).checkState() == Qt.CheckState.Checked]


class RasterBewertenDialog(QDialog):
    """Eine Person nach der anderen im Raster bewerten. Speichert beim Weiterblättern und beim Schließen."""

    def __init__(self, st: Stunden, spalte: Spalte, personen: list[Mitglied], index: int, system: Notensystem,
                 fach: str = "", parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.st, self.spalte, self.personen, self.system, self.fach = st, spalte, personen, system, fach
        self.raster = spalte.raster
        self.tb = Textbausteine(st.v)
        self.index = index
        self._geaendert = False
        self.gespeichert = False
        self.setWindowTitle(f"Bewerten – {spalte.bezeichnung or self.raster.name or 'Bewertungsraster'}")
        self.resize(1080, 700)

        self.name = QLabel()
        groß = QFont()
        groß.setPointSizeF(groß.pointSizeF() * 1.5)
        groß.setBold(True)
        self.name.setFont(groß)
        self.fortschritt = QLabel(objectName="leise")
        self.tabelle = RasterTabelle(self.raster)
        self.tabelle.gewaehlt.connect(self._geaendert_setzen)
        self.summe = QLabel()
        self.summe.setTextFormat(Qt.TextFormat.RichText)
        self.note = QLineEdit()
        self.note.setPlaceholderText("leer = berechnet")
        self.note.setMaximumWidth(120)
        self.note.setToolTip("Note festsetzen statt der berechneten, z. B. " + system.beispiele)
        self.note.textEdited.connect(self._geaendert_setzen)
        self.kommentar = QPlainTextEdit()
        self.kommentar.setPlaceholderText("Kommentar für den Rückmeldezettel – Kürzel + Strg+Leertaste setzt einen "
                                          "Textbaustein ein ({Stärken} und {Übungsbedarf} kommen aus dem Raster)")
        self.kommentar.setMaximumHeight(110)
        self.kommentar.textChanged.connect(self._geaendert_setzen)
        self.kommentar.installEventFilter(self)
        self.meldung = Hinweis()

        zurueck = self.k_zurueck = QPushButton("◀ Vorherige")
        zurueck.clicked.connect(self.vorherige)
        uebertragen = QPushButton("Übertragen auf …")
        uebertragen.setToolTip("Dieselbe Bewertung für weitere Personen eintragen (z. B. Gruppenarbeit)")
        uebertragen.clicked.connect(self.uebertragen)
        zu = QPushButton("Schließen")
        zu.clicked.connect(self.close)
        weiter = self.k_weiter = QPushButton("Speichern und weiter ▶", objectName="primaer")
        weiter.setDefault(True)
        weiter.clicked.connect(self.weiter)
        QShortcut(QKeySequence("Ctrl+Return"), self, activated=self.weiter)
        QShortcut(QKeySequence("Alt+Right"), self, activated=self.weiter)
        QShortcut(QKeySequence("Alt+Left"), self, activated=self.vorherige)

        kopf = QHBoxLayout()
        kopf.addWidget(self.name)
        kopf.addStretch(1)
        kopf.addWidget(self.fortschritt)
        notenzeile = QHBoxLayout()
        notenzeile.addWidget(self.summe, 1)
        notenzeile.addWidget(QLabel("Note festsetzen:"))
        notenzeile.addWidget(self.note)
        unten = QHBoxLayout()
        unten.addWidget(zurueck)
        unten.addWidget(uebertragen)
        unten.addStretch(1)
        unten.addWidget(zu)
        unten.addWidget(weiter)
        lay = QVBoxLayout(self)
        lay.addLayout(kopf)
        lay.addWidget(QLabel("Stufe anklicken (nochmals = abwählen) · Ziffern wählen die Stufe der markierten Zeile "
                             "(1 = linke Spalte) · ←/→ verschieben · Strg+Enter: speichern und weiter", objectName="leise"))
        lay.addWidget(self.tabelle, 1)
        lay.addLayout(notenzeile)
        lay.addWidget(self.kommentar)
        lay.addWidget(self.meldung)
        lay.addLayout(unten)
        self._lade(index)

    # ---- Laden und Anzeigen
    @property
    def person(self) -> Mitglied:
        return self.personen[self.index]

    def _lade(self, index: int) -> None:
        self.index = index
        m = self.person
        b = self.st.bewertung(self.spalte.id, m.schueler.id)
        self.name.setText(f"{m.schueler.vorname} {m.schueler.nachname}")
        self.fortschritt.setText(f"Person {index + 1} von {len(self.personen)} · {self.spalte.beschreibung}")
        self.tabelle.setze(b.wahl if b else [None] * len(self.raster.kriterien))
        self.note.setText(b.note_manuell.kurz.rstrip("P") if b and b.note_manuell else "")
        self.kommentar.blockSignals(True)
        self.kommentar.setPlainText(b.kommentar if b else "")
        self.kommentar.blockSignals(False)
        self.k_zurueck.setEnabled(index > 0)
        self.k_weiter.setText("Speichern und weiter ▶" if index + 1 < len(self.personen) else "Speichern und fertig")
        self.meldung.setze("")
        self._geaendert = False
        self._summe()
        self.tabelle.setFocus()
        self.tabelle.setCurrentCell(0, max(1, self.tabelle.currentColumn()))

    def _geaendert_setzen(self, *_) -> None:
        self._geaendert = True
        self._summe()

    def _summe(self) -> None:
        wahl = self.tabelle.wahl
        hoechst = self.raster.hoechstpunkte
        offen = sum(w is None for w in wahl)
        if offen:
            erreicht, moeglich = self.raster.teilpunkte(wahl)
            text = (f"Bisher {zahl_text(erreicht)} von {zahl_text(moeglich)} Punkten · noch {offen} "
                    f"{'Kriterium' if offen == 1 else 'Kriterien'} offen – noch keine Note")
        else:
            p = self.raster.punkte(wahl)
            note = self.raster.note(wahl, self.system)
            text = (f"<b>{zahl_text(p)} von {zahl_text(hoechst)} Punkten</b> ({p / hoechst * 100:.0f} %) → "
                    f"Note <b>{note.kurz}</b>")
        if self.note.text().strip():
            text += " · <b>festgesetzt</b>"
        self.summe.setText(text)

    # ---- Speichern und Blättern
    def _speichern(self) -> bool:
        if not self._geaendert:
            return True
        try:
            manuell = self.system.eingabe(self.note.text())
        except ValueError as e:
            self.meldung.setze(str(e), "fehler")
            self.note.setFocus()
            return False
        try:
            self.st.bewerte(self.spalte.id, self.person.schueler.id, self.tabelle.wahl,
                            self.kommentar.toPlainText(), manuell)
        except StundenFehler as e:
            self.meldung.setze(str(e), "fehler")
            return False
        self._geaendert = False
        self.gespeichert = True
        return True

    def weiter(self) -> None:
        if not self._speichern():
            return
        if self.index + 1 < len(self.personen):
            self._lade(self.index + 1)
        else:
            self.accept()

    def vorherige(self) -> None:
        if self.index > 0 and self._speichern():
            self._lade(self.index - 1)

    def closeEvent(self, ereignis) -> None:  # noqa: N802
        if self._speichern():
            ereignis.accept()
        else:
            ereignis.ignore()

    def reject(self) -> None:  # Esc
        if self._speichern():
            super().reject()

    def uebertragen(self) -> None:
        if not self._speichern():
            return
        b = self.st.bewertung(self.spalte.id, self.person.schueler.id)
        if b is None:
            self.meldung.setze("Erst diese Person bewerten, dann übertragen.", "warnung")
            return
        vorhanden = self.st.bewertungen(self.spalte.lerngruppe_id)
        andere = [(m, (m.schueler.id, self.spalte.id) in vorhanden) for m in self.personen if m is not self.person]
        d = UebertragenDialog(andere, self)
        self._uebertragen_dialog = d     # für Tests
        if not d.exec():
            return
        ziele = d.gewaehlt()
        for sid in ziele:
            self.st.bewerte(self.spalte.id, sid, list(b.wahl), b.kommentar if d.kommentar.isChecked() else "",
                            b.note_manuell)
        self.gespeichert = self.gespeichert or bool(ziele)
        self.meldung.setze(f"Auf {len(ziele)} {'Person' if len(ziele) == 1 else 'Personen'} übertragen.", "ok")

    # ---- Textbausteine im Kommentar
    def _platzhalter(self) -> dict[str, str]:
        wahl = self.tabelle.wahl
        stark = [k.titel for k, w in zip(self.raster.kriterien, wahl) if w is not None and w == len(k.stufen) - 1]
        schwach = [k.titel for k, w in zip(self.raster.kriterien, wahl) if w is not None and w < (len(k.stufen) - 1) / 2]
        m = self.person.schueler
        return {"Vorname": m.vorname, "Nachname": m.nachname, "Stärken": aufzaehlung(stark) or "…",
                "Übungsbedarf": aufzaehlung(schwach) or "…", "Fach": self.fach}

    def eventFilter(self, objekt, ereignis) -> bool:  # noqa: N802
        if (objekt is self.kommentar and ereignis.type() == QEvent.Type.KeyPress
                and ereignis.key() == Qt.Key.Key_Space and ereignis.modifiers() & Qt.KeyboardModifier.ControlModifier):
            self._kuerzel()
            return True
        return super().eventFilter(objekt, ereignis)

    def _kuerzel(self) -> None:
        c = self.kommentar.textCursor()
        davor = self.kommentar.toPlainText()[:c.position()]
        wort = davor.split()[-1] if davor.strip() and not davor[-1].isspace() else ""
        b = self.tb.finde(wort, self.fach) if wort else None
        if b is None:
            self.meldung.setze(f"Kein Textbaustein mit dem Kürzel „{wort}“." if wort else
                               "Erst ein Kürzel tippen, dann Strg+Leertaste.", "warnung")
            return
        for _ in wort:
            c.deletePreviousChar()
        c.insertText(fuelle(b.text, self._platzhalter()))
        self.kommentar.setTextCursor(c)
        self.meldung.setze("")


# ---- Vorlagen bearbeiten ----------------------------------------------------------------------------------------

class VorlagenDialog(QDialog):
    """Vorlagen für Bewertungsraster: Kriterien, Gewichte, Stufen mit Text und Punkten."""

    def __init__(self, vorlagen: Vorlagen, parent: QWidget | None = None, waehle: int | None = None) -> None:
        super().__init__(parent)
        self.vl = vorlagen
        self.aktuell: int | None = None
        self._geaendert = False
        self._laedt = False
        self.setWindowTitle("Bewertungsraster – Vorlagen")
        self.resize(1180, 640)

        self.liste = QListWidget()
        self.liste.setMaximumWidth(260)
        self.liste.currentRowChanged.connect(self._gewaehlt)
        neu = QPushButton("Neu")
        neu.clicked.connect(self.neu)
        kopie = QPushButton("Kopieren")
        kopie.clicked.connect(self.kopieren)
        loeschen = QPushButton("Löschen")
        loeschen.clicked.connect(self.loeschen)
        links = QVBoxLayout()
        links.addWidget(self.liste, 1)
        knoepfe = QHBoxLayout()
        for k in (neu, kopie, loeschen):
            knoepfe.addWidget(k)
        links.addLayout(knoepfe)

        self.name = QLineEdit()
        self.name.setMaxLength(60)
        self.name.textEdited.connect(self._markiere)
        self.stufen = QSpinBox()
        self.stufen.setRange(2, MAX_STUFEN)
        self.stufen.valueChanged.connect(self._stufenzahl)
        self.tabelle = QTableWidget(0, 0)
        self.tabelle.setWordWrap(True)
        self.tabelle.verticalHeader().setVisible(False)
        self.tabelle.itemChanged.connect(self._markiere)
        plus = QPushButton("+ Kriterium")
        plus.clicked.connect(self.kriterium_hinzu)
        minus = QPushButton("Kriterium entfernen")
        minus.clicked.connect(self.kriterium_weg)
        hoch = QPushButton("▲")
        hoch.clicked.connect(lambda: self._verschiebe(-1))
        runter = QPushButton("▼")
        runter.clicked.connect(lambda: self._verschiebe(1))
        speichern = self.k_speichern = QPushButton("Speichern", objectName="primaer")
        speichern.clicked.connect(self.speichern)
        self.meldung = Hinweis()
        zu = QPushButton("Schließen")
        zu.clicked.connect(self.close)

        oben = QHBoxLayout()
        oben.addWidget(QLabel("Name:"))
        oben.addWidget(self.name, 1)
        oben.addSpacing(16)
        oben.addWidget(QLabel("Stufen:"))
        oben.addWidget(self.stufen)
        mitte = QHBoxLayout()
        for k in (plus, minus, hoch, runter):
            mitte.addWidget(k)
        mitte.addStretch(1)
        mitte.addWidget(speichern)
        rechts = QVBoxLayout()
        rechts.addLayout(oben)
        rechts.addWidget(QLabel("Erste Zeile: Punkte je Stufe (gilt für alle Kriterien). Darunter je Kriterium "
                                "Name, Gewicht und eine kurze Beschreibung je Stufe – schwächste links.",
                                objectName="leise"))
        rechts.addWidget(self.tabelle, 1)
        rechts.addLayout(mitte)
        rechts.addWidget(self.meldung)
        haupt = QHBoxLayout()
        haupt.addLayout(links)
        haupt.addLayout(rechts, 1)
        lay = QVBoxLayout(self)
        lay.addLayout(haupt, 1)
        unten = QHBoxLayout()
        unten.addStretch(1)
        unten.addWidget(zu)
        lay.addLayout(unten)
        self._liste_laden(waehle)

    # ---- Liste
    def _liste_laden(self, waehle: int | None = None) -> None:
        self.vorlagen = self.vl.alle()
        self.liste.blockSignals(True)
        self.liste.clear()
        for v in self.vorlagen:
            self.liste.addItem(v.name)
        self.liste.blockSignals(False)
        ids = [v.id for v in self.vorlagen]
        zeile = ids.index(waehle) if waehle in ids else (0 if ids else -1)
        self.liste.setCurrentRow(zeile)
        if zeile < 0:
            self._zeige(None, "", Raster((Kriterium("Inhalt", 1, (Stufe("", 0), Stufe("", 1), Stufe("", 2), Stufe("", 3))),)))

    def _gewaehlt(self, zeile: int) -> None:
        if self._geaendert:
            if frage(self, "Vorlage", "Die Änderungen an der Vorlage speichern?", ja="Speichern", nein="Verwerfen"):
                if not self.speichern(neu_laden=False):
                    return
        if 0 <= zeile < len(self.vorlagen):
            v = self.vorlagen[zeile]
            self._zeige(v.id, v.name, v.raster)

    def _zeige(self, vid: int | None, name: str, raster: Raster) -> None:
        self._laedt = True
        self.aktuell = vid
        self.name.setText(name)
        n = max(len(k.stufen) for k in raster.kriterien)
        self.stufen.blockSignals(True)
        self.stufen.setValue(n)
        self.stufen.blockSignals(False)
        self.tabelle.clear()
        self.tabelle.setRowCount(1 + len(raster.kriterien))
        self.tabelle.setColumnCount(2 + n)
        self._kopf(n)
        erste = raster.kriterien[0]
        self._punktzeile([erste.stufen[j].punkte if j < len(erste.stufen) else j for j in range(n)])
        for r, k in enumerate(raster.kriterien, start=1):
            self.tabelle.setItem(r, 0, QTableWidgetItem(k.titel))
            self.tabelle.setItem(r, 1, QTableWidgetItem(zahl_text(k.gewicht)))
            for j in range(n):
                self.tabelle.setItem(r, 2 + j, QTableWidgetItem(k.stufen[j].text if j < len(k.stufen) else ""))
        self._breiten()
        self._laedt = False
        self._geaendert = False
        self.meldung.setze("")

    def _kopf(self, n: int) -> None:
        self.tabelle.setHorizontalHeaderLabels(["Kriterium", "Gewicht"] + [f"Stufe {j + 1}" for j in range(n)])

    def _punktzeile(self, punkte: list[float]) -> None:
        f = aktuelle_farben()
        for c, text in enumerate(["Punkte je Stufe →", ""]):
            item = QTableWidgetItem(text)
            item.setFlags(Qt.ItemFlag.ItemIsEnabled)
            item.setForeground(QColor(f.text_leise))
            self.tabelle.setItem(0, c, item)
        for j, p in enumerate(punkte):
            item = QTableWidgetItem(zahl_text(p))
            item.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
            schrift = item.font()
            schrift.setBold(True)
            item.setFont(schrift)
            self.tabelle.setItem(0, 2 + j, item)

    def _breiten(self) -> None:
        k = self.tabelle.horizontalHeader()
        k.setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        k.setSectionResizeMode(0, QHeaderView.ResizeMode.Interactive)
        k.setSectionResizeMode(1, QHeaderView.ResizeMode.Fixed)
        self.tabelle.setColumnWidth(0, 180)
        self.tabelle.setColumnWidth(1, 70)
        self.tabelle.resizeRowsToContents()

    def _markiere(self, *_) -> None:
        if not self._laedt:
            self._geaendert = True

    def _text(self, r: int, c: int) -> str:
        item = self.tabelle.item(r, c)
        return item.text().strip() if item else ""

    # ---- Bearbeiten
    def _stufenzahl(self, n: int) -> None:
        alt = self.tabelle.columnCount() - 2
        self._laedt = True
        self.tabelle.setColumnCount(2 + n)
        self._kopf(n)
        for j in range(alt, n):
            vorher = self._text(0, 2 + j - 1)
            try:
                p = _zahl(vorher) + 1
            except ValueError:
                p = j
            self._punktzeile_zelle(j, p)
            for r in range(1, self.tabelle.rowCount()):
                self.tabelle.setItem(r, 2 + j, QTableWidgetItem(""))
        self._breiten()
        self._laedt = False
        self._geaendert = True

    def _punktzeile_zelle(self, j: int, p: float) -> None:
        item = QTableWidgetItem(zahl_text(p))
        item.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
        self.tabelle.setItem(0, 2 + j, item)

    def kriterium_hinzu(self) -> None:
        if self.tabelle.rowCount() - 1 >= MAX_KRITERIEN:
            self.meldung.setze(f"Höchstens {MAX_KRITERIEN} Kriterien.", "warnung")
            return
        r = self.tabelle.rowCount()
        self.tabelle.insertRow(r)
        self.tabelle.setItem(r, 0, QTableWidgetItem(""))
        self.tabelle.setItem(r, 1, QTableWidgetItem("1"))
        for j in range(self.tabelle.columnCount() - 2):
            self.tabelle.setItem(r, 2 + j, QTableWidgetItem(""))
        self.tabelle.setCurrentCell(r, 0)
        self.tabelle.editItem(self.tabelle.item(r, 0))
        self._geaendert = True

    def kriterium_weg(self) -> None:
        r = self.tabelle.currentRow()
        if r >= 1 and self.tabelle.rowCount() > 2:
            self.tabelle.removeRow(r)
            self._geaendert = True

    def _verschiebe(self, schritt: int) -> None:
        r = self.tabelle.currentRow()
        z = r + schritt
        if r < 1 or not 1 <= z < self.tabelle.rowCount():
            return
        self._laedt = True
        for c in range(self.tabelle.columnCount()):
            a, b = self.tabelle.takeItem(r, c), self.tabelle.takeItem(z, c)
            self.tabelle.setItem(r, c, b)
            self.tabelle.setItem(z, c, a)
        self._laedt = False
        self.tabelle.setCurrentCell(z, self.tabelle.currentColumn())
        self._geaendert = True

    def raster_aus_tabelle(self) -> Raster:
        n = self.tabelle.columnCount() - 2
        try:
            punkte = [_zahl(self._text(0, 2 + j)) for j in range(n)]
        except ValueError:
            raise RasterFehler("In der ersten Zeile stehen die Punkte je Stufe als Zahlen (z. B. 0, 1, 2, 3).") from None
        kriterien = []
        for r in range(1, self.tabelle.rowCount()):
            titel = self._text(r, 0)
            texte = [self._text(r, 2 + j) for j in range(n)]
            if not titel and not any(texte):
                continue                       # leere Zeile übergehen
            try:
                gewicht = _zahl(self._text(r, 1) or "1")
            except ValueError:
                raise RasterFehler(f"„{titel or f'Zeile {r}'}“: Das Gewicht ist keine Zahl.") from None
            kriterien.append(Kriterium(titel, gewicht, tuple(sorted(
                (Stufe(t, p) for t, p in zip(texte, punkte)), key=lambda s: s.punkte))))
        r = Raster(tuple(kriterien))
        r.pruefe()
        return r

    def speichern(self, neu_laden: bool = True) -> bool:
        try:
            raster = self.raster_aus_tabelle()
            vid = self.vl.speichere(self.aktuell, self.name.text(), raster)
        except RasterFehler as e:
            self.meldung.setze(str(e), "fehler")
            return False
        self.aktuell = vid
        self._geaendert = False
        if neu_laden:
            self._liste_laden(vid)
            self.meldung.setze("Gespeichert. Neue Spalten nutzen die Vorlage; bestehende Spalten behalten ihre Kopie.",
                               "ok")
        return True

    def neu(self) -> None:
        self._gewaehlt(-1)
        self.liste.blockSignals(True)
        self.liste.setCurrentRow(-1)
        self.liste.blockSignals(False)
        self._zeige(None, "", Raster((Kriterium("Inhalt", 1, tuple(Stufe("", p) for p in range(4))),)))
        self.name.setFocus()

    def kopieren(self) -> None:
        if self.aktuell is None:
            return
        try:
            raster = self.raster_aus_tabelle()
        except RasterFehler as e:
            self.meldung.setze(str(e), "fehler")
            return
        name = self.name.text().strip() + " (Kopie)"
        self._zeige(None, name[:60], raster)
        self._geaendert = True
        self.liste.blockSignals(True)
        self.liste.setCurrentRow(-1)
        self.liste.blockSignals(False)

    def loeschen(self) -> None:
        if self.aktuell is None:
            return
        if not frage(self, "Vorlage löschen", f"Die Vorlage „{self.name.text()}“ löschen? Spalten, die sie schon "
                     "nutzen, behalten ihre Kopie.", ja="Löschen"):
            return
        self.vl.loesche(self.aktuell)
        self._geaendert = False
        self.aktuell = None
        self._liste_laden()

    def reject(self) -> None:  # Esc: wie Schließen (fragt nach ungespeicherten Änderungen)
        self.close()

    def closeEvent(self, ereignis) -> None:  # noqa: N802
        if self._geaendert and frage(self, "Vorlage", "Die Änderungen an der Vorlage speichern?", ja="Speichern",
                                     nein="Verwerfen") and not self.speichern(neu_laden=False):
            ereignis.ignore()
            return
        ereignis.accept()
