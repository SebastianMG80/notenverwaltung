# Fortschritt Notenverwaltung

> Ablage: Quellcode hier (`~/Cloud/Claude/Code/Programme/Notenverwaltung`), fertige Fassung für Sebastian nach jedem Release
> nach `~/Cloud/Claude/Ergebnisse/Programme/Notenverwaltung/` kopieren (Linux-ZIP aus `dist/` + `handbuch/Handbuch.pdf`).

## Auftrag
Sebastian: Lastenheft in `LASTENHEFT.md` prüfen, Plan vorlegen (`PLAN.md`), am 12.11.2026 mit „Ja, starten“ freigegeben.
12.11.2026 abends: „mach einfach weiter, bis du wieder von mir hörst“ – Etappen selbstständig abarbeiten, je Etappe committen und pushen.
Rückfragen sind geklärt (Abschnitt „Klärungen“ im Lastenheft) – ab jetzt selbst entscheiden, Entscheidungen hier festhalten.

## Etappen (Details in PLAN.md)
- [x] 0 Fundament (12.11.2026)
- [x] 1 Verschlüsselte Datenbank (12.11.2026)
- [x] 2 Stammdaten (12.11.2026)
- [x] 3 Klassenarbeiten (12.11.2026)
- [x] 4 Druck / PDF, Teil 1 (12.11.2026)
- [x] 5 Windows-Build → **Meilenstein A** (12.11.2026, Release v0.1.0)
- [x] 6 Import (12.11.2026) – SchILD/Untis noch mit echten Beispiel-Exporten von Sebastian gegenprüfen
- [x] 7 Mündliche Noten (12.11.2026), Druck der mündlichen Noten (12.11.2026, Version 0.3.2)
- [x] 8 Notenberechnung → **Meilenstein B** (12.11.2026, Release v0.2.0)
- [x] 9 Schuljahreswechsel (12.11.2026)
- [x] 10 Rückmeldebogen (12.11.2026)
- [x] 11 KI-Paket (12.11.2026)
- [x] 12 Darstellung → **Meilenstein C** (12.11.2026, Version 0.3.0)

Runde 2 (15.11.2026, nach Sebastians Linux-Test; „Ja, starten“ für Etappen 13 und 14):
- [x] 13 Absicherung der Dateien (15.11.2026) – `tests/daten/version_0_3_2.nvdb/.json`, dauerhafte Sicherung vor Format-Umstellung; nebenbei Fehler im Schuljahreswechsel behoben (Klassengruppe „D 8.4“ bekam keine Mitglieder)
- [x] 14 Etiketten-Rand, Note ohne Punkte → Version 0.3.3 (15.11.2026)
- [x] 15 Quartalsnoten (15.11.2026) – Schema 7: Quartalswechsel je Schuljahr, Notenarten q1/q3
- [x] 16 Einzelnoten im Reiter „Noten“ → Version 0.4.0 (15.11.2026)
- [x] 17 Sek II → Version 0.5.0 (15.11.2026) – Schema 8: Kursart GK/LK, Klausurschlüssel Sek II; Punkte als „11P“
- [x] 18 Hilfe im Programm → Version 0.6.0 (15.11.2026)

Nach Runde 2:
- [x] Rückmeldebögen liefen bei langen Erwartungshorizonten (KI-Antwort) über Note und Unterschriften → Version 0.6.1 (15.11.2026)

Runde 3 (15.11.2026, Plan in PLAN.md; Sebastian: alle Etappen am Stück, letzte Version 1.0.0):
- [x] 19 Rückgängig / Wiederholen (15.11.2026)
- [x] 20 Aufgabenweise korrigieren, Nachschreibliste (15.11.2026)
- [x] 21 Textbausteine, Rückmeldungs-Vorschlag, Aufgabenanalyse → Version 0.7.0 (15.11.2026) – Schema 9: Tabelle textbaustein
- [x] 22 Automatisch sperren, zweiter Sicherungsort (15.11.2026)
- [x] 23 Schnellsuche, Übersicht „Offene Punkte“ → Version 0.8.0 (15.11.2026)
- [x] 24 Schnellerfassung je Stunde (15.11.2026) – Schema 10: Tabelle beobachtung
- [x] 25 Sitzplan → Version 0.9.0 (15.11.2026) – Schema 11: Tabellen sitzplan, sitzplatz
- [x] 26 Schüler:innen-Bogen → Version 1.0.0 (15.11.2026)

Runde 4 (17.11.2026, Wünsche nach dem Praxiseinsatz; **Upload-Pause bis 01.12.2026: nur lokal committen/taggen, nicht pushen**):
Sebastians Antworten: Klassentrennung für Ausdrucke + Filter am Bildschirm; Notenspiegel auf Klassenseiten nur
aus der Klasse; Schnellerfassung je Spalte wählbar (++ … –– oder echte Noten); Arbeitenübersicht Zeitraum wählbar.
- [x] 27 Schnellerfassung: Spalten mit Datum, Text (z. B. „a1“), Gewicht, Art (++/–– oder Note) – Schema 12 (17.11.2026)
- [x] 28 Notenübersicht als PDF mit Einzelnoten (17.11.2026)
- [x] 29 Arbeitenübersicht (A4 hoch): eine Spalte je Arbeit, darunter Notenspiegel, Anzahl/Anteil unter 4- (17.11.2026)
- [x] 30 Kurse nach Klassen: Klassenfilter am Bildschirm, Ausdrucke „nur Klasse …“ / „je Klasse eigene Seiten“ (17.11.2026)
- [x] 31 Handbuch (45 Seiten, 4 neue Bilder), Versionsdatei 1.3.0, Version 1.3.0 (17.11.2026; ohne eigenes Release, steckt in 1.4.0)
- [x] 32 Klassenübersicht für die Klassenleitung (alle Fächer einer Klasse) → Version 1.4.0, Tag nur lokal (18.11.2026)

Runde 5 (15.12.2026, Bewertungsraster; Antworten im Lastenheft „Klärungen Runde 5“; zuvor wurde die Werkzeugkiste
gebaut, `../Werkzeugkiste/FORTSCHRITT.md`):
- [x] 33 Bewertungsraster → **Version 1.6.0**, Format 14 (Tabellen `raster_vorlage`, `rasterbewertung`, Spalte
  `erfassung.raster`; vier mitgelieferte Vorlagen). Rasterspalte = Notenspalte mit Kopie des Rasters und des
  Standard-Notenschlüssels; Note steht wie immer in `beobachtung`. Bewerten-Dialog (Tabelle anklicken, Ziffern,
  Übertragen auf Gruppenmitglieder, Kommentar mit Textbausteinen inkl. {Stärken}/{Übungsbedarf}), Vorlagen-Editor
  (Bearbeiten → Vorlagen für Bewertungsraster), Rückmeldezettel (zwei je Seite, wenn sie passen).
- [x] 34 „Für Werkzeugkiste …“ in der Lerngruppe: Namensliste `werkzeugkiste-liste-1` (Vorname + Anfangsbuchstabe).
- [x] Hilfe, Handbuch (Kapitel 6, 11, 20; drei neue Bilder, 50 Seiten), Versionsdatei `tests/daten/version_1_6_0`,
  Tests `test_raster.py`, `test_ui_raster.py` (387 Tests grün), Linux-Paket gebaut (Selbsttest bestanden) und nach
  `Ergebnisse/Programme/Notenverwaltung/Notenverwaltung-linux.zip` (1.5.0 → `_alt/`). Lokal committet, kein Tag.
- [x] 35 (17.12.2026, **Version 1.7.0**) Noten aus der Lernwerkstatt einlesen (Format `lernwerkstatt-noten-1`
  aus dem Bewertungsprogramm in `Code/wp-informatik/bewertung/`): Knopf „Lernwerkstatt …“ unten rechts in der
  Schnellerfassung, `modell/lernwerkstatt.py`, `ui/lernwerkstatt_dialog.py`, **Migration 15** (`lw_spalte`,
  `lw_person`, `lw_wert`), Versionsdatei `tests/daten/version_1_7_0`, Hilfe + Handbuch (Abschnitt in Kapitel 11,
  Bild 20 neu), `tests/test_lernwerkstatt.py` (395 Tests grün). Lokal committet, kein Tag, Linux-Paket noch nicht gebaut.

- [x] 36 (19.12.2026, **Version 1.8.0**) Zusatzaufgaben bei Klassenarbeiten – Sebastians Fehlermeldung: 1.7.1 kam mit
  einer Zusatzaufgabe nicht zurecht (jede Aufgabe zählte zur Höchstpunktzahl, mehr Punkte als vorgesehen wurden abgelehnt;
  die Mathe-6-Arbeit hatte die Zusatzaufgabe deshalb nur in der Musterlösung). **Migration 16** (`aufgabe.zusatz`),
  `hoechstpunkte_von` überall (Raster, Punkteliste, Abschnitte, Rückmeldebogen, Analyse, Personenbogen, Rückmeldungen),
  Aufgaben-Dialog mit Spalte „Zusatz“ und „+ Zusatzaufgabe“ („Z“, „Z2“ …), KI-/Digital-Format `"zusatz": true`
  (auch im KI-Beispiel), Kursarbeit-digital passend angepasst (eigener Commit dort), Versionsdatei `version_1_8_0`,
  Hilfe, Handbuch (Kapitel 7, 21, Bild 11; 50 Seiten), Kurzanleitung, `tests/test_zusatzaufgabe.py` (403 Tests grün).

- [x] 37 (19.12.2026, **Version 1.9.0**) Ergebnisspiegel (Formular „Ergebnisse der schriftlichen Arbeiten/Klausuren“ der
  Schule, Vorlage `~/Cloud/Claude/Quellen/ErgebnisspiegelKlausuren.pdf`) im Druckdialog einer Arbeit:
  `ausgabe/ergebnisspiegel.py` (Maße aus der Vorlage gemessen, Calibri/Carlito, schwarz-weiß, eine Arbeit je Blatt),
  `ui/angaben_dialog.py` (Name auf Formularen, Kopfbild als PNG/Base64 in `meta`), graues Kopfbild aus der Vorlage
  vorbereitet in `~/Cloud/Claude/Ergebnisse/Programme/Notenverwaltung/Kopfbild/` (nicht im Repo, Logo/Wappen gehören
  der Schule), Versionsdatei `version_1_9_0`, Hilfe, Handbuch (Kapitel 9, Bild 46; 52 Seiten), Tests
  `tests/test_ergebnisspiegel.py` (409 Tests grün).

- [x] 38 (21.12.2026, **Version 2.1.0**) Übernahmen aus ChatGPTs „2.0.0“ (lokale Fassung auf Basis 1.9.0, Quellcode
  `~/Cloud/ChatGPT/Ergebnisse/Programme/Notenverwaltung/Notenverwaltung-2.0.0-Quellcode.zip`, nur gelesen):
  offene Punkte mit Kategorie-Knöpfen, Textfilter, „Eintrag öffnen“ und Sprung zum ersten fehlenden Wert (Arbeit:
  erste Lücke, Mündlich: Person + Zeitraum, Noten: Person + Notenart; Klassenfilter wird aufgehoben); F8/Umschalt+F8
  und Knopf „Nächste Lücke (n)“ im Punkteraster; Schnellsuche mit Suchindex (Name + Klasse/Fach, Arbeiten über Datum
  und Thema, „nur Personen“ für den Schüler:innen-Bogen); Seitenleiste mit Name, Version, Schnellsuche, Sperren;
  überarbeitete Farben; Kleinigkeiten (kein doppelter Seitenaufbau, PlainText-Titel, Thema gekürzt, Schülersuche
  mit Klasse, Dialoge werden freigegeben). Tests von ChatGPT übernommen (416 grün). Handbuch-Texte übernommen,
  Kapitel 1 und 3 angepasst, alle Bilder neu (53 Seiten).

- [x] 39 (23.12.2026, **Version 2.1.1**) Neutrale Anschlussstellen für Programme, die diese Bausteine mitbenutzen; für die
  Notenverwaltung selbst ändert sich nichts Sichtbares, das Dateiformat bleibt 16: `programm.py` (Name, Version, Hinweistexte,
  eigene Einstellungsdatei), `schema.registriere_erweiterung()` (Tabellen `<name>_…` mit eigenem Stand in `meta`, dauerhafte
  Sicherung vor der ersten Änderung), `Hauptfenster.zusatz_navigation()`/`zusatz_gewaehlt()`, `app.main(…, fenster_klasse)`,
  `ki.uebernimm()` (Eintragen einer digitalen Arbeit, vorher im Dialog), `hilfe.texte.ergaenze()`. Tests `tests/test_anschluss.py`
  (425 Tests grün). Mit dem Quellcode des Tags v2.1.0 geprüft: Die veröffentlichte Version öffnet, ändert und speichert Dateien
  mit solchen Tabellen, ohne dass etwas verloren geht.
- [x] 40 (25.12.2026, **Version 2.1.2**) Sitzplan: neutrale Anschlussstelle `SitzplanTab.setze_zusatz()` für eine weitere Zeile unter dem Namen (Bildschirm mit
  Häkchen, Ausdruck nur auf Wunsch). Ohne Anmeldung ist der Sitzplan genau wie vorher. Dateiformat unverändert, nichts Sichtbares.

Entscheidungen Lernwerkstatt (1.7.0):
| Thema | Entscheidung | Begründung |
|---|---|---|
| Ziel | je Eintrag eine Notenspalte der Schnellerfassung | Sebastian wollte die SoMi-Note für einen Zeitraum oder feiner; Spalten zählen gewichtet im Ø → Vorschlag für die mündliche Note, die Note setzt weiter die Lehrkraft |
| Umrechnung | Prozent → Standard-Notenschlüssel des Notensystems (Sek II Punkte) | wie Klassenarbeiten und Raster; Prozent und Punkte in der Notiz |
| Gedächtnis | fester Schlüssel je Eintrag (`lw_spalte`), Code → Person (`lw_person`) | „merkt sich, was bereits importiert wurde, korrigiert und ergänzt“ (Sebastian) |
| Von Hand geändert | bleibt stehen, wird gemeldet (`lw_wert` = zuletzt eingelesene Note) | Lehrkraft hat das letzte Wort |
| Spalte | Datum und Text folgen der Datei; Gewicht und Art bleiben, wie die Lehrkraft sie einstellt | Gewicht ist pädagogische Entscheidung |
| Namen | Vorschläge nach dem Namen aus der Zuordnungsdatei, auch abgekürzt („Lena M.“, „Lena Mü.“), nur bei eindeutigem Treffer | Zugangskarten nutzen „Vorname + Anfangsbuchstabe“ aus der Werkzeugkiste-Liste |
| Netz | Notenverwaltung bleibt offline; die Datei bringt die Lehrkraft vom Bewertungsprogramm mit | Grundregel des Programms |
| Knopf | unten rechts neben dem Hilfetext, nicht in der oberen Zeile | obere Zeile wurde bei 1120 px abgeschnitten |

Entscheidungen Runde 5:
| Thema | Entscheidung | Begründung |
|---|---|---|
| Speicherort Raster | Spalte der Schnellerfassung (Art „note“) + Kopie des Rasters als JSON | Durchschnitt, Vorschlag, Ausdrucke, Rückgängig funktionieren unverändert; spätere Vorlagenänderungen verschieben keine Noten |
| Note | über den Standard-Notenschlüssel des Notensystems (Kopie in der Spalte), festsetzbar | wie bei Klassenarbeiten; Sek II automatisch Punkte |
| Unvollständig | keine Note, Stufen bleiben gespeichert, Zelle zeigt „2/6“ | Bewerten in mehreren Durchgängen (z. B. erst Vortrag, dann Fragen) |
| Vorlagen | vier Vorschläge per Migration 14 (Referat, Projekt, Plakat, Programmierprojekt), Stufen 0–3 | sofort nutzbar; Migration wird nie mehr verändert |
| Editor | Punkte je Stufe gelten für alle Kriterien einer Vorlage | einfache Bedienung; das Datenformat erlaubt trotzdem Punkte je Kriterium |
| Übertragen | dieselbe Bewertung auf mehrere Personen (Kommentar wahlweise) | Gruppenarbeit ohne Mehrfacheingabe |
| Zettel | Note ohne Tendenz (Schalter), zwei je Seite mit Schnittlinie, wenn ausgemessen passend | wie Rückmeldebögen; Papier sparen |
| Knopfleiste | „Spalte mit Text …“ heißt jetzt „Spalte …“, neuer Knopf „Raster …“ | sonst wurden Knöpfe bei 1120 px Breite abgeschnitten |
| Werkzeugkiste | Export nur Anzeigenamen (Standard „Lena M.“), keine Noten, nur am Stichtag Anwesende | Datensparsamkeit am Beamer |

## Prüfung auf Bugs und Sicherheit (15.11.2026)
Bericht: `pruefung/BERICHT.md`, Stand der Prüfung: `pruefung/FORTSCHRITT.md`. Zwei schwere Lücken (Sperre per
Dateitausch umgehbar, Klartext im Temp-Ordner) und weitere Funde sind behoben, Tests in `tests/test_pruefung.py`.
Die Korrekturen sind committet und gepusht (`2fa74f3`), CI unter Linux und Windows grün; freigegeben als
**Version 1.1.0** (15.11.2026, auf Sebastians Wunsch; Dateiformat unverändert, deshalb keine neue Versionsdatei). Offene Entscheidungen stehen in
Abschnitt 6 des Berichts (u. a. Hauptschlüssel beim Passwortwechsel erneuern, Notenschlüssel unter 10 Punkten).

## Nächster Schritt
23.12.2026: **Version 2.1.1** (nur Anschlussstellen, nichts Sichtbares) lokal committet, kein Paket, kein Tag, nicht gepusht.
21.12.2026: **Release v2.1.0 veröffentlicht** (Push durch Sebastian; CI grün: Tests, Builds Linux/Windows, Gegenprobe, Release mit beiden Zips): https://github.com/SebastianMG80/notenverwaltung/releases/tag/v2.1.0
21.12.2026: **Version 2.1.0** (Übernahmen aus ChatGPTs 2.0.0) lokal committet, Linux-Paket in den Ergebnissen (1.9.0 → `_alt/`). Freigabe: `git push origin main`, Tag `v2.1.0` → ein Release mit 1.6.0–2.1.0.
19.12.2026: **Version 1.9.0** (Ergebnisspiegel) lokal committet, Linux-Paket in den Ergebnissen (1.8.0 → `_alt/`). Kopfbild einmal unter Datei → Angaben für Ausdrucke laden (Datei liegt in `Ergebnisse/Programme/Notenverwaltung/Kopfbild/`). Freigabe: `git push origin main`, Tag `v1.9.0` → ein Release mit 1.6.0–1.9.0.
19.12.2026: **Version 1.8.0** (Zusatzaufgaben) lokal committet; Linux-Paket gebaut (Selbsttest bestanden) und nach `Ergebnisse/Programme/Notenverwaltung/` gelegt (1.6.0 → `_alt/`). Freigabe durch Sebastian: `git push origin main`, Tag `v1.8.0` setzen und pushen → ein Release mit den Neuerungen aus 1.6.0–1.8.0.
17.12.2026: **Version 1.7.1** – Projektnote aus dem Bewertungsbogen der Lernwerkstatt (Feld „note“ in `lernwerkstatt-noten-1`, nur Sek I; Dateiformat der Notenverwaltung unverändert, keine Migration). Davor **Version 1.7.0** (Noten aus der Lernwerkstatt) lokal committet. Freigabe wie bei 1.6.0 durch Sebastian
(`git push origin main`, Tag `v1.7.0`); 1.6.0 ist noch nicht gepusht – ein gemeinsames Release mit beiden Neuerungen genügt.
15.12.2026: **Version 1.6.0** (Bewertungsraster, Liste für die Werkzeugkiste) lokal committet, Linux-Paket in den
Ergebnissen. Für die Freigabe (Sebastian): `git push origin main`, dann Tag `v1.6.0` setzen und pushen → Cloud-Build
Linux + Windows und Release. Danach Rückmeldung aus dem Unterricht abwarten.
Runde 3 ist abgeschlossen (Etappen 19–26, Version 1.0.0), danach Sicherheitsprüfung → Version 1.1.0.
16.11.2026: Absturz beim Schließen behoben → Version 1.1.1 (siehe Entscheidungstabelle „Absturz beim Beenden“).
16.11.2026: Vorbereitung der Veröffentlichung → Version 1.2.0: O1 behoben (neuer Schlüssel beim Passwortwechsel), GPL-3.0 mit Lizenzen der mitgelieferten Software, Handbuch (Markdown + PDF, 41 Seiten, 37 Bilder), Qt-Knöpfe deutsch, Strg+Q auch unter Windows. Repo auf öffentlich stellt Sebastian selbst.
17.11.2026: Runde 4 → Version 1.3.0 (Schnellerfassung-Spalten, Einzelnoten im Ausdruck, Arbeitenübersicht, Kurse nach Klassen). 18.11.2026: Version 1.3.1 – mündliche Zeiträume wandern mit geänderten Quartalen mit (Sebastians Fehlermeldung). 18.11.2026: Version 1.4.0 – Klassenübersicht für die Klassenleitung. **Nur lokal committet und getaggt – Upload-Pause bis 01.12.2026.** Sebastian (18.11.): 1.3.0 und 1.3.1 bekommen kein eigenes Release, lokale Tags gelöscht. Am 01.12. nach Sebastians Bestätigung: `git push origin main` und `git push origin v1.4.0` (ein Cloud-Build, ein Release); Release-Text mit den Neuerungen aus 1.3.0, 1.3.1 und 1.4.0.
30.11.2026: **Version 1.5.0** – Digitale Arbeit einlesen (Kursarbeit-digital), Personen zuordnen, Gruppe je Person
(Migration 13), Rückmeldebogen je Gruppe. Versionsdatei `tests/daten/version_1_5_0` erzeugt (enthält Gruppen).
Linux-Paket lokal gebaut: `dist/Notenverwaltung-1.5.0-linux.zip` (Selbsttest bestanden). **Kein Tag, kein Upload**
(Pause bis 01.12.). Neuer Plan für die Freigabe (nach Sebastians Bestätigung): `git push origin main`, Tag `v1.5.0`
setzen und pushen → ein Cloud-Build (Linux + Windows), ein Release mit den Neuerungen aus 1.3.0–1.5.0; der lokale
Tag v1.4.0 wird dann nicht mehr gebraucht.
Warten auf Sebastians Testrunde und seine Entscheidungen zu Abschnitt 6 des Prüfberichts.
Später: freier Layout-Editor.

**Bei jeder Freigabe (Tag vX.Y.Z):** mit genau diesem Stand `python werkzeuge/versionsdatei.py erzeuge
tests/daten/version_X_Y_Z` ausführen und die beiden Dateien committen – aber nur, wenn sich das Dateiformat
oder die Daten-Arten geändert haben. Bestehende Versionsdateien nie neu erzeugen.

Offen / Rückfragen an Sebastian:
- Beispiel-Exporte aus SchILD-NRW und Untis (erfundene Namen) zum Gegenprüfen des Imports

Bestätigt von Sebastian (12.11.2026): Standard Anteil 1. Halbjahr 10 %; beim Übernehmen genau ,5 → bessere Note (2,5 → 2).
Bestätigt (15.11.2026): Quartalsnote nur aus dem Quartal, mit Tendenz; Dateien dürfen nach Umstellung mit alten Versionen inkompatibel sein.
Bestätigt (15.11.2026): Sek II mit NRW-Klausurschlüssel, nur Kursführung (ohne Abitur), 50/50 als Standard.
Bestätigt (15.11.2026, Runde 3): Schnellerfassung ++ = 1 … –– = 5 als Vorschlag, keine Abwesenheit; Sitzplan mit Tisch-Raster, dann Personen setzen; Schüler:innen-Bogen für die Lehrkraft mit Weglass-Häkchen; Sperre nach 15 min (einstellbar); am Stück, letzte Version 1.0.0.

## Entscheidungen
| Punkt | Entscheidung |
|---|---|
| Oberfläche | PySide6-Essentials 6.12 (LGPL), Stil „Fusion“ – sieht unter KDE und Windows gleich aus |
| Python-Umgebung | `~/.venvs/notenverwaltung` (außerhalb des Cloud-Ordners, PySide6 ist groß) |
| Einstellungen | `QSettings` im INI-Format im Benutzerprofil – nur Bedienkomfort, nie Schülerdaten |
| Dateiendung Datenbank | `.nvdb` (in `.gitignore`) |
| Offline-Garantie | `tests/test_offline.py`: statische Prüfung aller Importe + echter Programmstart in frischem Prozess mit gesperrtem Netzwerk |
| Dateiformat | `NVDB` + Version + ASCII-JSON-Kopf + AES-256-GCM(zlib(SQLite)); Kopf ist AAD. Hauptschlüssel verpackt je Zugang (Passwort/Code: Argon2id 64 MiB×3×4; Schlüsseldatei: HKDF) |
| Wiederherstellungscode | 24 Zeichen Crockford-Base32 (120 Bit), Gruppen à 4, O→0, I/L→1 beim Eintippen |
| Sicherungen | Ordner `<Name>-Sicherungen` neben der Datenbank, einmal pro Sitzung vor dem ersten Speichern, max. 20; bei Zugangsänderung werden sie neu verpackt (altes Passwort gilt dort nicht mehr) |
| Sperre | `<Datei>.sperre` (Rechnername, PID); verwaiste eigene Sperre wird übernommen; unter Windows keine PID-Prüfung → Nachfrage |
| Anrede in der Oberfläche | „du“ (freundlich, wie in den übrigen Projekten) |
| Notfallblatt | Drucken direkt oder als PDF (mit Hinweis: PDF enthält den Code, nach dem Drucken löschen); Bestätigung „gesichert“ ist Pflicht, Abbruch nur nach Warnung |
| Passwort | mindestens 10 Zeichen, Unicode-NFC-normalisiert |
| Autospeichern | alle 2 Minuten bei Änderungen, außerdem beim Schließen |
| Navigation | links: Schuljahr, Schüler:innen, Lerngruppen (+ Neue Lerngruppe); Wechsel des Schuljahres unter Datei → Schuljahr |
| Zu-/Abgang | Schulabgang an der Klassenzuordnung, Kurswechsel per Ein-/Austritt an der Mitgliedschaft; wirksames Ende = früheres Datum |
| Eigene Reihenfolge | startet mit der aktuell angezeigten; später Hinzugekommene ans Ende |
| Punkteraster | Spalten Nr., Name, Kl., Summe, Note vorne (immer sichtbar), dann Aufgaben, Vermerk; Enter springt nach rechts (umschaltbar: nach unten), Tab seitlich, Entf leert; Punkte in Viertelschritten; unvollständige Zeilen gelb |
| Notenspiegel | wie ODS ohne Tendenz gezählt; Schnitt ganze Noten + Schnitt mit Tendenz; Anteil unter 4 |
| Festgesetzte Note | per Rechtsklick, Anzeige mit * |
| Avery-Etiketten | 3424: 105×48, 2×6, oben/unten 4,5 mm; 3425: 105×57, 2×5, oben/unten 6 mm (Grundmaße laut Hersteller/Händlern, Ränder rechnerisch, seitlich randlos) + Druckversatz X/Y in den Einstellungen |
| Notenabschnitte | Note ohne Tendenz; Schrift 9…6 pt nach Platz, sonst zweizeilig; Datum = Rückgabedatum der Arbeit oder heute; Startplatz für angebrochene Bögen |
| Punkteliste | A4 quer, Note mit Tendenz (abschaltbar), Hervorhebungen 5/6 und Lücken, Zebra, Durchschnitt je Aufgabe, Notenspiegel + Notenschlüssel |
| Import | ohne Zusatzbibliotheken (XLSX/ODS per ZIP+XML), Synonyme für Spaltennamen, Abgleich ID → Name+Klasse → früheres Jahr; gleichnamig in anderer Klasse wird nicht geraten; alles oder nichts über Speicher-Schnappschuss |
| Mündliche Noten | Zeiträume je Lerngruppe, Standard vier Quartale (Halbjahre in der Mitte geteilt), teilbar, nie über den Halbjahreswechsel; Noten mit Tendenz, Zahl wird zur nächsten Stufe (Gleichstand → bessere); gesperrt außerhalb der Mitgliedschaft |
| Druck mündlich | Hochformat, solange Spalten ≥ 16 mm breit sind, sonst quer; Restbreite ≥ 20 mm wird Spalte „Notizen“; Bemerkungen mit * markiert und unter der Tabelle (Umbruch über Seiten); „Liste zum Eintragen“ ohne Noten mit 8-mm-Zeilen |
| Etiketten-Rand | Inhalt hält am Papierrand mindestens 7 mm Abstand (einstellbar 0–15 mm, Druckversatz eingerechnet), zur Etikettenmitte weiter 4 mm Innenrand; Grund: Etiketten reichen seitlich bis an den Blattrand, Drucker bedrucken dort 4–6 mm nicht |
| Note ohne Punkte | Note direkt in die Notenspalte tippen = Festsetzung (*); gleich der berechneten Note → keine Festsetzung; eingetippte Note löscht den Vermerk fehlt/schreibt nach/befreit; Entf hebt Festsetzung auf; Abschnitt/Bogen ohne Punkte zeigen „ohne Einzelpunkte bewertet“ statt leerer Tabelle |
| Versionsdateien | Pro Freigabe mit geändertem Format eine Testdatenbank `tests/daten/version_X_Y_Z` (+ JSON); nie neu erzeugen; vor jeder Format-Umstellung bleibt die alte Datei als dauerhafte Sicherung („_vor-Umstellung-Format-a-auf-b“), die nicht rotiert |
| Quartale | Quartalswechsel je Schuljahr (Standard Mitte des Halbjahres = bisherige mündliche Quartale); Arbeit zählt zum Quartal ihres Datums, mündlicher Zeitraum zum Quartal seines Beginns; Quartalsnote = Halbjahresgewichtung nur über das Quartal, ohne Anteil anderer Zeiträume; Übernehmen mit Tendenz |
| Noten-Reiter | Reihenfolge Q1 – 1. Hj. – Q3 – 2. Hj.; Zeitraum-Auswahl (Standard: laufendes Halbjahr); Ansicht „mit Einzelnoten“: Leistungen des 1./3. Quartals vor den Quartalsspalten, des 2./4. vor den Halbjahresspalten |
| Notenübersicht-Druck | wählt die ausführlichste Spaltenauswahl, die passt: erst Quartals-Teilnoten weg, dann Halbjahres-Teilnoten, dann Vorschläge ohne Zahl, zuletzt schmalere Namensspalte; festgesetzte Noten bleiben immer |
| Sek II – Punkte | `Punkte` ist eine Unterart von `Note` (stufe/tendenz = Sek-I-Entsprechung, 11 P = 2), Rechenwert = Punktzahl; Speicherung „11P“; `Notensystem` (sek1/sek2) bündelt Eingabe, Runden (,5 → besser), Liste, Standardschlüssel; Typprüfung beim Speichern (keine Noten in Sek-II-Kursen und umgekehrt) |
| Sek II – Lerngruppe | Notensystem folgt dem Jahrgang (11–13 = Punkte), Wechsel nur ohne vorhandene Noten; Kursart GK/LK (eigene Spalte, E/G nur Sek I); Anteil 1. Hj. = 0 (Halbjahre getrennt); keine ZP10 |
| Sek II – Notenspiegel | Anzahl je Punktzahl 15–0, Schnitt in Punkten, „unter 5 P.“ = Defizite (0–4 Punkte); Notenübersicht bündelt 15–13/12–10/…/0 |
| Sek II – Wechsel | Klassen 10.x → EF, EF → Q1 → Q2; Q2 standardmäßig „endet“ (Abitur); übernommene Lerngruppen mit Jahrgang ≥ 11 werden zu Punkte-Gruppen (ohne E/G, Anteil 1. Hj. 0) |
| Schlüssel-Vorlagen | je Notensystem eigener Standard; Vorlage „Standard Sek II (NRW)“ per Migration 8 |
| Hilfe | Texte als HTML im Python-Modul `hilfe/texte.py` (kein Datei-Nachladen, PyInstaller-sicher, offline); Fenster mit Themenliste, Volltextsuche, internen Verweisen (externe werden ignoriert); F1 anwendungsweit per Ereignisfilter, Thema vom Fokus-Widget aufwärts (`JE_KLASSE`, `hilfe_thema()`); bei modalem Dialog gehört das Hilfefenster zum Dialog; Test: jede Dialog-/Assistentenklasse hat ein Thema, alle Verweise gültig, alle Seiten erreichbar |
| Rückmeldebogen-Umbruch | Bogen wird vorher ausgemessen (600 dpi, Schrift ohne Hinting → Vorschau und Druck brechen gleich um). Erwartungshorizont über die ganze Tabellenbreite, Teilaufgaben „a) … b) …“ als eigene Absätze. Stufen 8,5 → 8 → 7,5 → 7 pt, eine Größe für alle Bögen eines Ausdrucks; reicht 7 pt nicht, Folgeseite mit 8,5 pt, Tabellenkopf wiederholt, Note + Rückmeldung + Unterschriften zusammen am Ende. Unterschriften kompakt in einer Zeile, unterer Rand 14 mm. Option „beidseitig“ fügt leere Rückseiten ein. Titel wird verkleinert statt abgeschnitten |
| Rückgängig | TEMP-Trigger protokollieren je Änderung den Umkehrbefehl (Verfahren von sqlite.org), `speicher/verlauf.py`; kein neues Dateiformat, Verlauf endet beim Schließen; ein Schritt = alles zwischen zwei Eingaben (Ereignisfilter auf Taste/Mausklick), max. 200; Umkehren mit `defer_foreign_keys`; vom Programm selbst angelegte Standard-Zeiträume ohne Verlauf; nach Rückgängig bleiben Ansicht, Arbeit und Zelle erhalten; Strg+Z, Strg+Y und Strg+Umschalt+Z |
| Aufgabenweise | Umschalter „Enter springt nach unten“ gab es schon; neu: am Spaltenende zur ersten Person der nächsten Aufgabe, gesperrte Felder übersprungen, am Rasterende stehen bleiben, Wahl je Reiter gemerkt (QSettings), Fortschritt „Aufgabe 3a: 17 von 28 eingetragen“ (ohne fehlt/schreibt nach/befreit) |
| Nachschreibliste | Menü „Übersichten“; Status fehlt/schreibt nach aus allen Gruppen des Schuljahrs; erledigt = Punkte oder Note; Ausdruck ohne Noten mit Spalten Termin/Raum/erledigt (für die Aufsicht); Doppelklick öffnet die Arbeit |
| Textbausteine | In der Datenbank (Schema 9), damit sie auf allen Rechnern gleich sind; 6 Startbausteine per Migration; Kürzel eindeutig je Fach (fachbezogen vor allgemein); Platzhalter {Vorname} {Nachname} {Note} {Punkte} {Höchstpunkte} {Prozent} {Arbeit} {Fach} {Stärken} {Übungsbedarf}, unbekannte bleiben stehen |
| Rückmeldungsfenster | Ersetzt das einfache Textfeld: Person für Person mit Vorige/Nächste (speichert), Bausteinliste mit Suche, Kürzel + Strg+Leertaste; Knopf „Rückmeldungen …“ im Reiter |
| Vorschlag / Analyse | Opt-in unter Bearbeiten → Einstellungen (QSettings, je Rechner); Stärke ab 80 %, Übungsbedarf unter 50 % (einstellbar); Thema der Aufgabe, sonst „Aufgabe 3a“; Analyse neben dem Notenspiegel (Balken, rot/grün) und als Ausdruck ohne Namen |
| Automatisch sperren | 15 min ohne Taste/Mausklick/Mausrad (einstellbar, 0 = nie), Strg+Umschalt+L; vorher speichern; undurchsichtiger Schirm über jedem sichtbaren Fenster, Passwortfeld auf dem obersten modalen Dialog (sonst Hauptfenster), Dialoginhalte bleiben; Ereignisfilter lässt Eingaben nur zum Schirm durch und nimmt ShortcutOverride an (keine Kürzel); Prüfung mit `pruefe_passwort` (Argon2) |
| Zweiter Sicherungsort | Ordner je Rechner (QSettings); beim Schließen und von Hand eine verschlüsselte Kopie `<name>_<zeit>.nvdb` (über .teil-Datei), neueste 10 bleiben (einstellbar); nicht erreichbar → nur Hinweis; nie die Schlüsseldatei; nicht der Datenbankordner selbst; Cloud-Hinweis im Dialog |
| Schnellsuche | Strg+F: Personen (mit allen Lerngruppen), Lerngruppen, Arbeiten (Titel/Thema) im aktuellen Schuljahr; ohne Akzente und Groß/klein (casefold, ß = ss); Person+Gruppe öffnet die Gruppe im aktuellen Reiter und markiert die Zeile |
| Offene Punkte | Auf der Schuljahrsseite (Startansicht): geschriebene Arbeiten mit Lücken, Nachschreiben (eine Zeile), vorbeie mündliche Zeiträume ohne Note (solange die Quartals-/Halbjahresnote fehlt), Q1/HJ1/Q3/HJ2 ab 21 Tagen vor dem Stichtag (Ende des Zeitraums), ⚠ ab 7 Tagen/überfällig; HJ2 nicht bei ZP10-Gruppen; Personen zählen, wenn sie am Stichtag (bzw. heute) da sind |
| Schnellerfassung | Reiter „Schnellerfassung“ je Lerngruppe; eine Bewertung je Person und Tag (Format 10, PK Gruppe/Person/Datum); Eingabe ++ + o - -- oder 1–5; Spalten = Tage im gewählten mündlichen Zeitraum, „Stunde hinzufügen“ legt eine leere Spalte an; Ø → Note (Sek I nächste mit Tendenz, Gleichstand besser; Sek II 17 − 3·Ø); Vorschlag grau in Klammern in leeren Feldern des Reiters Mündlich, übernehmen per Rechtsklick oder „Ø als mündliche Note übernehmen“ (nur ohne Note); keine Abwesenheit (Sebastian) |
| Sitzplan | Mehrere Pläne je Lerngruppe (Format 11), Raster bis 12 × 12 (Standard 8 × 6: drei 2er-Tische je Reihe), Koordinaten aus Sicht der Klasse, „Sicht vom Pult“ dreht; Modi Tische (Klick/Ziehen, Vorlagen; Besetzte bleiben), Personen (Ziehen aus der Liste, Platz→Platz tauscht, Klick-Name-dann-Platz, Doppelklick macht frei, alphabetisch/zufällig verteilen), Bewerten (Platz antippen → Schnellerfassung am gewählten Tag); Ausdruck quer, nur Namen; gelöschte Person → Platz frei (ON DELETE SET NULL) |
| Schüler:innen-Bogen | Je Person über alle Schuljahre (neueste zuerst) und alle eigenen Lerngruppen: Zeugnisnoten, Arbeiten (Punkte/Note/Vermerk/Rückmeldung), mündliche Noten mit Bemerkung, Schnellerfassung mit Notizen; Ausdruck fließend über Seiten, Überschriften bleiben beim Inhalt; Häkchen: Tendenzen, Punkte, Rückmeldungen, Bemerkungen, Schnellerfassung, frühere Jahre; „Für Eltern“ = ohne Tendenzen, Bemerkungen, Schnellerfassung; Strg+B nimmt die gewählte Person (jeder Reiter kennt `aktuelle_person`), sonst Suche |
| Version 1.0.0 | Sebastian: letzte Version der Runde 3 heißt 1.0 (produktiv einsetzbar); keine neue Versionsdatei, Format seit 0.9.0 (11) unverändert |
| Version 1.1.0 | Sebastian (15.11.2026): Korrekturen der Sicherheitsprüfung als 1.1.0 freigeben; keine neue Versionsdatei, Format (11) unverändert; Dateien bekommen unter Linux die Rechte 600, Sperre prüft das Passwort im Arbeitsspeicher |
| Absturz beim Beenden | Ursache: PySide löscht beim Beenden von Python (`destroyQCoreApplication`) alle Objekte, die es Python zuordnet – auch Widgets mit Qt-Eltern (z. B. Druckdialog unter dem Reiter). War das Elternobjekt schon weg, doppelte Freigabe (SIGABRT/SIGSEGV, je nach Reihenfolge). Nachgestellt (4/6 Läufe), Core-Dump passt (gleiche Stelle `QtWidgets.abi3.so+0x256852`). Lösung: `app.abbauen()` löscht nach `app.exec()` alle Fenster selbst (deleteLater + DeferredDelete + gc), danach 0/10; Hauptfenster schließt beim Beenden offene Nebenfenster (Hilfe hielt das Programm unsichtbar am Laufen). Test in eigenem Prozess (`tests/test_beenden.py`) |
| Passwortwechsel (O1) | Sebastian: immer neuer Hauptschlüssel. `Tresor.erneuere`: neues Passwort + neuer Wiederherstellungscode, Schlüsseldatei verfällt; Sicherungen (Ordner + zweiter Sicherungsort) mit altem Schlüssel entschlüsselt und neu verschlüsselt; Speicherfehler → alter Tresor bleibt; danach sofort neues Notfallblatt (auch bei „Passwort vergessen?“) |
| Lizenz | Sebastian: GPL-3.0; umgesetzt als GPL-3.0-or-later (übliche Form), Copyright „SebastianMG80“; `lizenzen/` mit Texten der Python-Pakete, LGPL für Qt; `werkzeuge/lizenzen_sammeln.py` legt beim Bauen LICENSE, lizenzen/, Python-Lizenz und unter Linux die Ubuntu-Copyright-Dateien aller mitgelieferten Systembibliotheken (~124) ins Paket; README mit Hinweis „Issues ohne echte Schülerdaten“ |
| Handbuch | Sebastian: PDF mit Bildern. `handbuch/HANDBUCH.md` (lesbar auf GitHub) → `werkzeuge/handbuch_pdf.py` setzt es mit Qts Textsatz (kein pandoc nötig) als A4-PDF; `werkzeuge/handbuch_bilder.py` erzeugt 37 Bilder mit Beispieldatenbank (erfundene Namen), hellem Design und nummerierten Markierungen; PDF wird committet und von `lizenzen_sammeln.py` ins Paket gelegt; CLAUDE.md: Handbuch bei jeder sichtbaren Änderung mitpflegen |
| Übersetzung Qt | Standardknöpfe waren englisch („Cancel“); `qtbase_de.qm` wird beim Start geladen (liegt im PyInstaller-Paket) |
| Jahreswechsel-Fehler | Klassengruppen „D 8.4“ bekamen keine Mitglieder (Klasse aus erstem Wort); jetzt aus den Mitgliedern abgeleitet (gefunden in Etappe 13) |
| Windows-Build | GitHub Actions, PyInstaller onedir als Zip, Selbsttest `--selbsttest`, Tests unter Windows mit QT_QPA_PLATFORM=windows (offscreen kennt dort keine Schriften) |
| Notenvorschlag | nächstgelegene Note mit Tendenz (Gleichstand → bessere), Herleitung als Tooltip; „Vorschläge übernehmen“ setzt ganze Noten (Zeugnis ohne Tendenz), genau ,5 → bessere |
| Gewichtung | je Lerngruppe: Anteil schriftlich (automatisch 50 %/0 %), Anteil 1. Hj. an 2. Hj. (Standard 10 %), ZP10 automatisch für D/E/M Jahrgang 10 (abschaltbar) |
| ZP10 | Vornote = Ganzjahresnote aus allen Leistungen, Endnote = 50 % Vornote (festgesetzt oder Vorschlag) + 50 % ZP10 |
| Schuljahreswechsel | Assistent unter Datei → Schuljahr; Klassen hochsetzen (erste Jahrgangszahl +1), je Klasse „endet“, je Person versetzen/wiederholen/Abgang; Klassen-Lerngruppen bekommen alle der neuen Klasse, Kurse nur versetzte bisherige Mitglieder; Gewichtung/Sortierung/eigene Reihenfolge werden übernommen; altes Jahr bleibt unverändert |
| Rückmeldebogen | dritte Ausgabe im Druckdialog; eine Seite pro Person: Aufgabe/Thema/möglich/erreicht/Anteil, Erwartungshorizont kursiv (abschaltbar), Note ohne Tendenz, Rückmeldung (Rechtsklick im Raster), Unterschriftszeilen (abschaltbar) |
| KI-Paket | Programm bleibt offline: Prompt-Vorlage (ohne Schülerdaten) zum Kopieren, Antwort als JSON (Format `notenverwaltung-arbeit-1`) wird eingefügt – auch mit Text/Code-Zaun drumherum; neue Arbeit oder Übernahme in vorhandene (Aufgaben der Reihe nach weiterverwendet, Punkte bleiben); Musterlösung als Feld der Arbeit (Migration 6) |
| Darstellung | Ansicht: dunkel/hell, Schrift wählen, größer/kleiner (Strg+Plus/Minus), Standard; Druckschrift im Druckdialog; Kopfzeile „Schule · Lehrkraft“ aus Datei → Angaben für Ausdrucke (in der Datenbank) |
| Notenübersicht | Reiter „Noten“ → Drucken / PDF: A4 quer, Zeitraum 1./2. Halbjahr oder ganzes Jahr, Vorschläge abschaltbar, Notenspiegel der festgesetzten Noten je Halbjahr (2. Hj. = Jahresnote); allgemeiner `VorschauDialog` für weitere Listen |
| Schnellerfassung-Spalten (Format 12) | Tabelle `erfassung` (Datum, Text ≤ 20 Zeichen, Gewicht 0,5–10, Art symbol/note); `beobachtung` bekommt `erfassung_id` + `note`, behält `lerngruppe_id`/`datum` als Kopie (alte Versionsdateien bleiben vergleichbar); jede alte Stunde = Spalte ohne Text. „Stunde hinzufügen“ = erste Spalte ohne Text mit ++/–– an dem Tag (Sitzplan nutzt dieselbe). Ø gewichtet auf der Symbolskala 1–5: Note = Rechenwert, Punkte → (17 − p)/3 – dadurch bleiben alte Vorschläge exakt gleich. Art nur bei leerer Spalte änderbar; Datum ändern verschiebt die Einträge mit |
| Notenübersicht mit Einzelnoten | Häkchen im Druckdialog (vorbelegt aus der Ansicht im Reiter); Spalten wie am Bildschirm vor der Note, zu der sie zählen; Spaltenköpfe gekürzt („1. KA“, „2. Qu.“ + Datum bzw. „mdl.“); passt es nicht: erst Teilnoten weg, dann Bemerkung, dann Vorschläge, zuletzt alle Spalten außer Namen schmaler; Legende unter der Tabelle |
| Arbeitenübersicht | Knopf „Alle Arbeiten …“ im Reiter Klassenarbeiten; A4 hoch; Zeitraum wählbar (Sebastian); Zellen wie Einzelnoten (Status, *, grau = zählt nicht); darunter je Arbeit Notenspiegel (Sek II gebündelt 15–13 …), Noten insgesamt, Durchschnitt (abschaltbar), Anzahl und Anteil schlechter als 4- (Sek II: unter 5 Punkten); Personen: alle, die in mindestens einer Arbeit vorkommen |
| Kurse nach Klassen | Sebastian: Ausdrucke + Filter, Notenspiegel nur aus der Klasse. `ausgabe/klassen.py`: jede Ausgabe mit Namen nimmt `klasse`; „je Klasse eigene Seiten“ = Ausgaben hintereinander mit eigenen Seitenzahlen (`Zusammen`); gilt für Notenübersicht, Arbeitenübersicht, mündliche Liste, Punkteliste, Notenabschnitte (Startplatz nur beim ersten Bogen), Rückmeldebögen – nicht für die Aufgabenanalyse (ohne Namen). Filter oben in der Lerngruppe nur bei mehr als einer Klasse; wirkt auf Klassenarbeiten, Mündlich, Schnellerfassung, Noten (Sitzplan, Schüler:innen bleiben vollständig); Druckdialoge übernehmen ihn als Vorgabe; beim Gruppenwechsel wieder „alle“ |
| Quartale ändern (1.3.1) | Bis 1.3.0 blieben die mündlichen Zeiträume beim Ändern der Quartalsdaten stehen (bewusst, mit Hinweis) – Sebastian hielt es für einen Fehler. Jetzt `Muendlich.an_quartale_angleichen`: „n. Quartal“ → Daten von Quartal n; Grenzen auf einer alten Quartalsgrenze wandern mit (geteilte Zeiträume); passt eine Gruppe danach nicht, bleibt sie; Ids bleiben. Beim Speichern des Schuljahres automatisch (mit Meldung), für ältere Datenbanken einmal beim Öffnen (Meta `quartale_angeglichen`, ohne Rückgängig-Schritt). Format unverändert → keine Versionsdatei |
| Klassenübersicht (1.4.0) | Sebastian: Inhalt wählbar (Zeugnisnoten, Häkchen Einzelnoten), Aufbau „Blöcke je Fach“. Menü Übersichten → „Klassenübersicht (alle Fächer) …“; je Lerngruppe des Schuljahres mit Personen der Klasse ein Block (nach Fach sortiert) = Notenübersicht mit `klasse`, Notenspiegel nur der Klasse; A4 quer; Blöcke fließen: passt ein Block ganz auf eine neue Seite, beginnt er dort, sonst Umbruch mit wiederholtem Kopf und mind. 3 Zeilen je Teil; Vorgabe der Klasse aus der offenen Lerngruppe. Format unverändert → keine Versionsdatei |
| Import aus Kursarbeit-digital (29.11.2026, noch ohne Version) | Format `notenverwaltung-arbeit-2` = Format 1 + `datum` + `ergebnisse` (Nachname, Vorname, Klasse, Status ""/„fehlt“, Punkte als Liste in Aufgabenreihenfolge, null = leer – Bezeichnungen wie „b“ wiederholen sich); kommt vom lokalen Korrekturprogramm `Code/kursarbeit-digital` (ohne KI). Eingelesen im KI-Dialog (Reiter 2, „Datei öffnen …“); Zuordnung über Nachname + Vorname (Groß-/Kleinschreibung egal, bei Doppelten die Klasse); nicht Gefundene werden gemeldet und nicht übernommen; „fehlt“ → Teilnahme-Status. Keine Bemerkungen (bleiben im Schüler-PDF), keine Noten. Format der Datenbank unverändert → keine Versionsdatei |
| Digitale Arbeit einlesen (29.11.2026, noch ohne Version) | Sebastian: Arbeit mit allem für die Rückmeldebögen direkt einlesen; Namen müssen zugeordnet werden können (nicht alle schreiben beide Vornamen, manche keinen Nachnamen). Menü „Neue Arbeit ▾ → Digitale Arbeit importieren …“ (Knopfzeile entlastet, Sebastian 30.11.; öffnet den KI-Dialog gleich mit „Datei öffnen“); Unterreiter „Personen zuordnen“: je Person Auswahl aus der Lerngruppe, vorbelegt mit sicher (Name gleich, weiß) / Vorschlag (ähnlich, gelb: Teilmengen der Vornamen, Namensteilchen, ä↔ae, Bindestrich, nur Vor- oder Nachname, vertauscht – nur bei eindeutigem Treffer unter allen Mitgliedern) / offen (rot); doppelte Wahl gesperrt; Rückfrage bei nicht Zugeordneten; Namenshinweis (Moodle-Name, Name in der Datei, Gruppe). **Migration 13:** `teilnahme.gruppe` (Parallelarbeiten A/B); Rückmeldebogen zeigt bei „Gruppe X: …“-Zeilen im Erwartungshorizont nur die eigene Gruppe und „Gruppe X“ neben der Klasse. **Bei der nächsten Freigabe Versionsdatei erzeugen** (Format geändert). |
| Zusatzaufgaben (1.8.0) | Sebastian: Summe wie erreicht („58 von 56“, 104 %), auf Bögen einfach als Aufgabe „Z“, auf Rückmeldebogen und Notenabschnitt nur mit Punkten, Kursarbeit-digital mit anpassen. Eigene Entscheidungen: Spaltenkopf „(+4)“ im Raster und in der Punkteliste; leere Zusatzaufgabe ist keine Lücke; Zusatzaufgabe nie „Übungsbedarf“, volle Punkte zählen als Stärke; nur Zusatzaufgaben = Fehler; über 100 % wird die 1+ des Standardschlüssels (ab 105 %) erreichbar – so in `Punkteliste.ods` angelegt; Punkte je Zusatzaufgabe höchstens ihre eigenen Höchstpunkte |
| Ergebnisspiegel (1.9.0) | Sebastian: Kopf als Bild in der Datenbank (Datei vorbereitet, außerhalb des Repos), eigenes Feld „Name auf Formularen“, laufende Nummer nur zählende Arbeiten, INFO nur Namen. Fach: Informatik → „WP Informatik“; Kurs: Mathe ab Jg. 7 Kursniveau, Informatik „WP Inf“, Mathe 5/6 leer, sonst Niveau bzw. Kursart; Klassen aller Teilnehmenden („9.1 / 9.2 / 9.10“, natürlich sortiert); Mitgeschrieben = Anzahl Noten; INFO = ohne Punkte und Note, am Tag dabei, nicht ausgetreten (Ende nach heute); ø = Mittel der ganzen Noten; Defizite Jg 5–11 ab 5+ (Sek II ≤ 3 P.), Jg 12–13 ab 4- (≤ 4 P.); Schrift immer Calibri (Carlito), Ligaturen aus (sonst fehlt „ft“/„ti“ im PDF-Text); Klassenwahl und Druckschrift beim Formular aus |
| ChatGPT-2.0.0 (2.1.0) | Übernommen: alle Code-Änderungen an Oberfläche, Suche, offenen Punkten, Design, Hilfe, Tests, `handbuch_bilder.py`. Nicht übernommen: README/Kurzanleitung/Handbuch Kap. 1 ohne Windows und GitHub-Releases, „Über“-Text „Quelltext im beiliegenden Quellpaket“ (GitHub-Link bleibt), `PRUEFBERICHT.md`, Versionsdatei 2.0.0 (Format unverändert bei 16 → keine neue Versionsdatei), eigene FORTSCHRITT-Fassung. Versionsnummer 2.1.0, damit sie sich von ChatGPTs Paket unterscheidet |
| Repo | Repo `SebastianMG80/notenverwaltung`, seit 12.11.2026 öffentlich (am 18.11. bestätigt: bleibt öffentlich); im Repo `lernspiele-it` per `.gitignore` ausgeschlossen |
| Artefakt-Speicher (18.11.2026) | Der Artefakt-Speicher zählt auch im öffentlichen Repo gegen das Free-Kontingent (500 MB über den Monat ≈ 335 GB-Stunden); die 30-Tage-Zips (~6 GB) hatten es am 16.11. gesprengt. Jetzt: Zip-Artefakte nur bei Tag `v*` oder Handstart, Aufbewahrung 1 Tag (auch Kompatibilitätsdateien). Release-Zips zählen nicht. Alle 204 alten Artefakte (8,3 GB) hat Sebastian am 18.11. per Befehl gelöscht (Claude darf `gh api -X` wegen der Sperrregel nicht). Wirksam online erst mit dem nächsten Push (Upload-Pause bis 01.12.) |

## Fallstricke
- `.gitignore`-Regeln für erzeugte Ordner immer mit `/` verankern – `ausgabe/` hatte `src/notenverwaltung/ausgabe/` ausgeschlossen (jetzt durch `tests/test_repo.py` abgesichert).
- Excel speichert Klassen wie „9.10“ gern als Zahl → „9.1“. Beim Import ggf. Klassenspalte prüfen.
- Windows-`pdftotext` gibt Latin-1 aus → in Tests `-enc UTF-8`.
- Qt übernimmt Enter im Zelleneditor verzögert (QueuedConnection): in Tests `QApplication.processEvents()` nach Enter; geschlossene Editoren existieren bis zum nächsten Event-Durchlauf weiter (sichtbaren nehmen).
- `segno` (QR) lädt über `xml.sax.saxutils` das ungenutzte `urllib.request` – deshalb erst in `notfallblatt._qr` importieren.
- UI-Tests: `schnelle_kdf`-Fixture benutzen (Argon2id sonst 0,3 s pro Öffnen); Meldungsfenster sind in `conftest.py` stummgeschaltet, `frage` per monkeypatch im jeweiligen Modul setzen.
- Netzwerk-Laufzeittest muss in eigenem Prozess laufen: pytest selbst lädt `ssl`.
- Tests setzen `QSettings.setPath` auf einen Wegwerf-Ordner – nie die echten Einstellungen benutzen.
