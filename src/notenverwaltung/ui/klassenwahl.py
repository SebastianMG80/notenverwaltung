"""Auswahl „alle zusammen / je Klasse eigene Seiten / nur Klasse …“ für Ausdrucke eines Kurses."""

from __future__ import annotations

from PySide6.QtWidgets import QComboBox, QWidget

from notenverwaltung.ausgabe.klassen import JE_KLASSE


class Klassenwahl(QComboBox):
    """Nur sinnvoll bei mehr als einer Klasse – sonst `noetig` False (Dialoge blenden die Zeile dann aus)."""

    def __init__(self, klassen: list[str], vorgabe: str | None = None, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.klassen = klassen
        self.addItem("alle zusammen", None)
        self.addItem("je Klasse eigene Seiten", JE_KLASSE)
        for k in klassen:
            self.addItem(f"nur Klasse {k}", k)
        self.setToolTip("Für Kurse aus mehreren Klassen: je Klasse eigene Seiten (z. B. für die Klassenleitungen) "
                        "oder nur eine Klasse. Notenspiegel und Anteile zählen dann nur diese Klasse.")
        i = self.findData(vorgabe)
        self.setCurrentIndex(i if i >= 0 else 0)

    @property
    def noetig(self) -> bool:
        return len(self.klassen) > 1

    def wert(self) -> str | None:
        return self.currentData() if self.noetig else None
