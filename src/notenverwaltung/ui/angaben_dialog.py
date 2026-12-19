"""Datei → Angaben für Ausdrucke: Schule, Lehrkraft, Name auf Formularen, Kopfbild für Formulare.

Alles liegt in der (verschlüsselten) Datenbank, nichts im Programm: das Kopfbild als PNG (Base64) in `meta`.
"""

from __future__ import annotations

import base64

from PySide6.QtCore import QBuffer, QByteArray, QIODevice, Qt
from PySide6.QtGui import QImage, QPixmap
from PySide6.QtWidgets import (
    QDialog,
    QDialogButtonBox,
    QFileDialog,
    QFormLayout,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QPushButton,
    QWidget,
)

from notenverwaltung.ui.bausteine import Hinweis

MAX_BREITE = 2400          # größere Bilder werden verkleinert (genügt für 300 dpi auf 185 mm)


def bild_als_text(bild: QImage) -> str:
    """Bild → PNG (Base64), höchstens MAX_BREITE Pixel breit."""
    if bild.width() > MAX_BREITE:
        bild = bild.scaledToWidth(MAX_BREITE, Qt.TransformationMode.SmoothTransformation)
    daten = QByteArray()
    puffer = QBuffer(daten)
    puffer.open(QIODevice.OpenModeFlag.WriteOnly)
    bild.save(puffer, "PNG")
    puffer.close()
    return base64.b64encode(bytes(daten)).decode("ascii")


class AngabenDialog(QDialog):
    def __init__(self, db, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.db = db
        self.setWindowTitle("Angaben für Ausdrucke")
        self.setMinimumWidth(560)
        self.schule = QLineEdit(db.meta("druck_schule", ""))
        self.schule.setPlaceholderText("z. B. Gesamtschule Musterstadt")
        self.lehrkraft = QLineEdit(db.meta("druck_lehrkraft", ""))
        self.lehrkraft.setPlaceholderText("z. B. Herr Muster (MU)")
        self.formularname = QLineEdit(db.meta("druck_formularname", ""))
        self.formularname.setPlaceholderText("z. B. Muster – leer: wie „Lehrkraft“")
        self.kopfbild = db.meta("druck_kopfbild", "") or ""
        self.vorschau = QLabel()
        self.vorschau.setMinimumHeight(70)
        self.vorschau.setAlignment(Qt.AlignmentFlag.AlignCenter)
        laden = QPushButton("Bild wählen …")
        laden.clicked.connect(self._laden)
        self.k_weg = QPushButton("Entfernen")
        self.k_weg.clicked.connect(self._entfernen)
        knoepfe = QHBoxLayout()
        knoepfe.addWidget(laden)
        knoepfe.addWidget(self.k_weg)
        knoepfe.addStretch(1)
        self.meldung = Hinweis()
        form = QFormLayout(self)
        form.addRow("Schule:", self.schule)
        form.addRow("Lehrkraft:", self.lehrkraft)
        form.addRow(QLabel("Erscheint oben auf Punktelisten und Rückmeldebögen.", objectName="leise"))
        form.addRow("Name auf Formularen:", self.formularname)
        form.addRow("Kopfbild für Formulare:", self.vorschau)
        form.addRow("", knoepfe)
        hinweis = QLabel("Name und Kopfbild (z. B. Schullogo, Name der Schule, Wappen als ein Bild) stehen auf dem "
                         "Ergebnisspiegel. Das Bild wird in Graustufen gedruckt und liegt verschlüsselt in dieser "
                         "Datenbank.", objectName="leise")
        hinweis.setWordWrap(True)
        form.addRow(hinweis)
        form.addRow(self.meldung)
        box = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel)
        box.accepted.connect(self._ok)
        box.rejected.connect(self.reject)
        form.addRow(box)
        self._vorschau()

    def _vorschau(self) -> None:
        self.k_weg.setEnabled(bool(self.kopfbild))
        if not self.kopfbild:
            self.vorschau.setText("(kein Bild – auf Formularen steht dann der Name der Schule)")
            self.vorschau.setPixmap(QPixmap())
            return
        bild = QImage.fromData(QByteArray(base64.b64decode(self.kopfbild)))
        self.vorschau.setPixmap(QPixmap.fromImage(bild.convertToFormat(QImage.Format.Format_Grayscale8))
                                .scaledToWidth(420, Qt.TransformationMode.SmoothTransformation))

    def lade_bild(self, pfad: str) -> bool:
        bild = QImage(pfad)
        if bild.isNull():
            self.meldung.setze("Das Bild ließ sich nicht öffnen (PNG oder JPEG).", "fehler")
            return False
        self.kopfbild = bild_als_text(bild)
        self.meldung.setze("")
        self._vorschau()
        return True

    def _laden(self) -> None:
        pfad, _ = QFileDialog.getOpenFileName(self, "Kopfbild wählen", "", "Bilder (*.png *.jpg *.jpeg)")
        if pfad:
            self.lade_bild(pfad)

    def _entfernen(self) -> None:
        self.kopfbild = ""
        self._vorschau()

    def _ok(self) -> None:
        self.db.setze_meta("druck_schule", self.schule.text().strip())
        self.db.setze_meta("druck_lehrkraft", self.lehrkraft.text().strip())
        self.db.setze_meta("druck_formularname", self.formularname.text().strip())
        self.db.setze_meta("druck_kopfbild", self.kopfbild)
        self.accept()
