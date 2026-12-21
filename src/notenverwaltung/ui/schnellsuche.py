"""Schnellsuche (Strg+F): Namen über alle Lerngruppen des Schuljahrs, dazu Lerngruppen und Arbeiten.

Tippen filtert sofort; Pfeiltasten wählen, Enter öffnet. Eine Person in einer Lerngruppe öffnet die Gruppe im
aktuellen Reiter und markiert dort ihre Zeile.
"""

from __future__ import annotations

import unicodedata
from dataclasses import dataclass

from PySide6.QtCore import QEvent, Qt
from PySide6.QtWidgets import QDialog, QLabel, QLineEdit, QListWidget, QListWidgetItem, QVBoxLayout, QWidget

from notenverwaltung.modell.arbeiten import Arbeiten
from notenverwaltung.modell.stammdaten import Schuljahr, Stammdaten

MAX_TREFFER = 60


def _norm(text: str) -> str:
    """Klein, ohne Akzente: „Öztürk“ findet man auch mit „oztu“ (und mit „öztü“)."""
    zerlegt = unicodedata.normalize("NFKD", text.casefold())
    return "".join(z for z in zerlegt if not unicodedata.combining(z))


@dataclass(frozen=True)
class Treffer:
    art: str                  # "person", "person_gruppe", "gruppe", "arbeit"
    text: str
    schueler_id: int | None = None
    gruppe_id: int | None = None
    arbeit_id: int | None = None


class Suchindex:
    """Lokaler Schnappschuss für einen Dialog. Tippen löst keine weiteren SQL-Abfragen aus."""

    def __init__(self, sd: Stammdaten, jahr: Schuljahr):
        self.personen = []
        self.gruppen = []
        self.arbeiten = []
        mitgliedschaften = {}
        ar = Arbeiten(sd.v)
        for g in sd.lerngruppen(jahr.id):
            gruppe = _norm(f"{g.bezeichnung} {g.fach}")
            self.gruppen.append((gruppe, Treffer("gruppe", f"Lerngruppe {g.bezeichnung} ({g.fach})", None, g.id)))
            for m in sd.mitglieder(g.id):
                sid = m.schueler.id
                ziel = Treffer("person_gruppe", f"      → {g.bezeichnung} ({g.fach})", sid, g.id)
                mitgliedschaften.setdefault(sid, []).append((gruppe, ziel))
            if g.schriftlich:
                for a in ar.arbeiten(g.id):
                    text = f"„{a.titel}“ vom {a.datum:%d.%m.%Y} · {g.bezeichnung}"
                    self.arbeiten.append((_norm(f"{a.titel} {a.thema} {a.datum:%d.%m.%Y}"), gruppe,
                                          Treffer("arbeit", text, None, g.id, a.id)))
        for e in sd.schueler_im_jahr(jahr.id):
            s = e.schueler
            text = f"{s.nachname}, {s.vorname} · {e.klasse}"
            self.personen.append((_norm(text), Treffer("person", text, s.id), mitgliedschaften.get(s.id, [])))

    def suche(self, begriff: str, nur_personen: bool = False) -> list[Treffer]:
        worte = _norm(begriff).replace(",", " ").split()
        if not worte:
            return []
        treffer = []
        for name, person, gruppen in self.personen:
            rest = [w for w in worte if w not in name]
            if len(rest) == len(worte):
                continue
            passend = [ziel for g, ziel in gruppen if all(w in g for w in rest)]
            if not rest or passend:
                treffer.append(person)
                if not nur_personen:
                    treffer.extend(passend)
        if nur_personen:
            return treffer
        # Eine ganze Klasse kann schon allein die 60 sichtbaren Zeilen belegen.
        # Passende Gruppen und Arbeiten müssen trotzdem direkt erreichbar bleiben.
        weitere = [ziel for g, ziel in self.gruppen if all(w in g for w in worte)]
        for arbeit, g, ziel in self.arbeiten:
            if any(w in arbeit for w in worte) and all(w in arbeit or w in g for w in worte):
                weitere.append(ziel)
        if len(treffer) + len(weitere) > MAX_TREFFER:
            vorn = min(len(weitere), MAX_TREFFER // 2)
            return weitere[:vorn] + treffer + weitere[vorn:]
        return treffer + weitere


def suche(sd: Stammdaten, jahr: Schuljahr, begriff: str) -> list[Treffer]:
    return Suchindex(sd, jahr).suche(begriff)[:MAX_TREFFER] if begriff.strip() else []


class SchnellsucheDialog(QDialog):
    def __init__(self, sd: Stammdaten, jahr: Schuljahr, parent: QWidget | None = None, *, nur_personen=False) -> None:
        super().__init__(parent)
        self.sd, self.jahr = sd, jahr
        self.index = Suchindex(sd, jahr)
        self.nur_personen = nur_personen
        self.gewaehlt: Treffer | None = None
        self.setWindowTitle("Schnellsuche")
        self.resize(560, 460)
        self.feld = QLineEdit()
        self.feld.setPlaceholderText("Name oder Klasse …" if nur_personen else "Name, Klasse, Fach oder Arbeit …")
        self.feld.setAccessibleName("Schnellsuche")
        self.feld.setClearButtonEnabled(True)
        self.feld.textChanged.connect(self._suchen)
        self.feld.installEventFilter(self)
        self.liste = QListWidget()
        self.liste.itemActivated.connect(self._oeffnen)
        self.hinweis = QLabel(f"Schuljahr {jahr.bezeichnung} · ↑ ↓ wählen, Enter öffnet", objectName="leise")
        self.hinweis.setTextFormat(Qt.TextFormat.PlainText)
        lay = QVBoxLayout(self)
        lay.setContentsMargins(18, 18, 18, 16)
        lay.addWidget(QLabel("Person wählen" if nur_personen else "Schnellsuche", objectName="abschnitt"))
        lay.addWidget(self.feld)
        lay.addWidget(self.liste, 1)
        lay.addWidget(self.hinweis)
        self._suchen("")
        self.feld.setFocus()

    def _suchen(self, text: str) -> None:
        self.liste.clear()
        treffer = self.index.suche(text, self.nur_personen)
        zahl = len(treffer)
        stand = f"{zahl} Treffer" if zahl <= MAX_TREFFER else f"Erste {MAX_TREFFER} von {zahl} · Suche eingrenzen"
        self.hinweis.setText(f"{stand}   ·   ↑ ↓ wählen, Enter öffnet" if text.strip()
                            else f"Schuljahr {self.jahr.bezeichnung} · Mehrere Wörter kombinieren, z. B. „Müller 9a“")
        for t in treffer[:MAX_TREFFER]:
            item = QListWidgetItem(t.text)
            item.setData(Qt.ItemDataRole.UserRole, t)
            if t.art == "person":
                f = item.font()
                f.setBold(True)
                item.setFont(f)
            self.liste.addItem(item)
        if self.liste.count():
            self.liste.setCurrentRow(0)
        elif text.strip():
            self.liste.addItem(QListWidgetItem("Nichts gefunden."))

    def eventFilter(self, objekt, ereignis) -> bool:  # noqa: N802
        if objekt is self.feld and ereignis.type() == QEvent.Type.KeyPress:
            if ereignis.key() in (Qt.Key.Key_Down, Qt.Key.Key_Up):
                schritt = 1 if ereignis.key() == Qt.Key.Key_Down else -1
                self.liste.setCurrentRow(max(0, min(self.liste.count() - 1, self.liste.currentRow() + schritt)))
                return True
            if ereignis.key() in (Qt.Key.Key_Return, Qt.Key.Key_Enter):
                if self.liste.currentItem() is not None:
                    self._oeffnen(self.liste.currentItem())
                return True
        return super().eventFilter(objekt, ereignis)

    def _oeffnen(self, item: QListWidgetItem) -> None:
        t = item.data(Qt.ItemDataRole.UserRole)
        if t is None:
            return
        self.gewaehlt = t
        self.accept()
