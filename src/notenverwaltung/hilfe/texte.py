"""Hilfetexte: eine Seite je Thema, als einfaches HTML (wird im Programm mitgeliefert, nichts wird geladen).

Verweise zwischen Seiten: <a href="#schluessel">. Keine Verweise ins Internet – das Programm bleibt offline.
"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class Thema:
    schluessel: str
    titel: str
    html: str


THEMEN: list[Thema] = [
    Thema("start", "Erste Schritte", """
<h2>Erste Schritte</h2>
<p>Die Notenverwaltung führt deine Noten für ein ganzes Schuljahr: Klassenarbeiten und Klausuren mit Punkten,
mündliche Noten (Sonstige Mitarbeit), Quartals- und Halbjahresnoten mit Vorschlägen – alles in <b>einer
verschlüsselten Datei</b>, die nur auf deinem Rechner liegt.</p>
<ol>
<li><b>Datenbank anlegen</b> (Datei → Neue Datenbank): Datenschutzhinweis lesen, Speicherort wählen, Passwort
festlegen und das <b>Notfallblatt drucken</b>. → <a href="#datenbank">Datenbank und Passwort</a></li>
<li><b>Schuljahr anlegen</b> – es wird passend vorgeschlagen. → <a href="#schuljahr">Schuljahr und Quartale</a></li>
<li><b>Schüler:innen</b> eintragen oder importieren. → <a href="#schueler">Schüler:innen</a>,
<a href="#import">Listen importieren</a></li>
<li><b>Lerngruppen</b> anlegen (Strg+L): eine Klasse in einem Fach oder einen Kurs.
→ <a href="#lerngruppen">Lerngruppen</a></li>
<li>In der Lerngruppe: <a href="#arbeiten">Klassenarbeiten</a>, <a href="#muendlich">mündliche Noten</a>,
<a href="#schnellerfassung">Schnellerfassung</a>, <a href="#sitzplan">Sitzplan</a> und
<a href="#noten">Noten fürs Zeugnis</a>.</li>
</ol>
<p><b>Im Alltag:</b> <b>Strg + Z</b> nimmt jede Änderung zurück. <b>Strg + F</b> findet Namen, Gruppen und
Arbeiten, die Seite Schuljahr zeigt die <a href="#uebersichten">offenen Punkte</a>, <b>Strg + B</b> öffnet den
<a href="#personenbogen">Schüler:innen-Bogen</a>. Rückmeldungen mit <a href="#rueckmeldungen">Textbausteinen</a>,
Sperre und zweiter Sicherungsort unter <a href="#einstellungen">Einstellungen</a>.</p>
<p>Links in der Leiste wählst du Schuljahr, Schüler:innen oder eine Lerngruppe. Das Programm speichert
automatisch (alle 2 Minuten und beim Schließen).</p>
<p><b>Tipp:</b> <b>F1</b> öffnet überall die Hilfe zu der Ansicht, in der du gerade bist.
Hell oder dunkel, Schriftgröße, Kopfzeile der Ausdrucke: → <a href="#darstellung">Darstellung</a></p>
"""),
    Thema("datenbank", "Datenbank und Passwort", """
<h2>Datenbank und Passwort</h2>
<p>Alle Daten stehen in einer Datei mit der Endung <b>.nvdb</b>. Sie ist mit deinem Passwort verschlüsselt
(AES-256). Ohne Passwort, Wiederherstellungscode oder Schlüsseldatei kann niemand sie lesen – auch du nicht.</p>
<h3>Anlegen</h3>
<ul>
<li><b>Datenschutz:</b> Für Schülerdaten auf privaten Geräten brauchst du in NRW die Genehmigung der
Schulleitung (VO-DV I). Der Hinweis steht auch auf dem Notfallblatt.</li>
<li><b>Speicherort:</b> nicht in einem synchronisierten Cloud-Ordner (Nextcloud, OneDrive, Dropbox …). Das
Programm warnt, wenn es einen erkennt.</li>
<li><b>Passwort:</b> mindestens 10 Zeichen. Ein Satz aus mehreren Wörtern ist gut zu merken und sicher.</li>
<li><b>Notfallblatt:</b> enthält den 24-stelligen Wiederherstellungscode (auch als QR-Code). Ausdrucken und
sicher aufbewahren – nicht neben dem Rechner.</li>
</ul>
<h3>Öffnen</h3>
<p>Beim Start erscheint die zuletzt benutzte Datenbank. Mit „Andere Datenbank …“ wählst du eine andere Datei.
Die Datei lässt sich auf einen anderen Rechner kopieren (Linux oder Windows) und dort normal öffnen.</p>
<p>Ist die Datenbank schon woanders geöffnet, warnt das Programm. Öffne sie nie auf zwei Rechnern gleichzeitig.</p>
<h3>Rückgängig</h3>
<p><b>Strg + Z</b> (Menü Bearbeiten) nimmt die letzte Änderung zurück – eine Zelle, ein „OK“ in einem Dialog,
auch ein Löschen oder einen ganzen Schuljahreswechsel. <b>Strg + Y</b> stellt sie wieder her. Das geht für alle
Änderungen seit dem Öffnen der Datenbank (bis zu 200 Schritte); nach dem Schließen beginnt der Verlauf neu.
Beim Tippen in einem Textfeld wirkt Strg + Z zuerst auf den Text darin.</p>
<h3>Neue Programmversionen</h3>
<p>Neue Versionen öffnen alle älteren Dateien und stellen sie auf das neue Format um. Vorher legt das Programm
die alte Datei als dauerhafte Sicherung ab (<i>…_vor-Umstellung-…</i> im Ordner mit den Sicherungen).
Eine umgestellte Datei lässt sich mit älteren Programmversionen nicht mehr öffnen.</p>
<p>→ <a href="#sicherheit">Sicherheit, Sicherungen und Notfall</a></p>
"""),
    Thema("sicherheit", "Sicherheit, Sicherungen und Notfall", """
<h2>Sicherheit, Sicherungen und Notfall</h2>
<p>Im Menü <b>Datei → Sicherheit</b>:</p>
<ul>
<li><b>Passwort ändern …</b> – Die Datenbank bekommt dabei einen neuen inneren Schlüssel. So lässt sich eine
spätere Fassung auch dann nicht öffnen, wenn jemand das alte Passwort und eine alte Kopie der Datei hat. Danach
erscheint sofort ein <b>neues Notfallblatt</b> (der alte Code gilt nicht mehr), eine Schlüsseldatei muss neu
angelegt werden. Alle Sicherungen – auch auf dem zweiten Sicherungsort, wenn er erreichbar ist – werden
umgestellt. Dasselbe gilt für „Passwort vergessen?“ im Startdialog.</li>
<li><b>Neues Notfallblatt …</b> – erzeugt einen neuen Wiederherstellungscode; der alte gilt dann nicht mehr.</li>
<li><b>Schlüsseldatei anlegen …</b> – eine zusätzliche Datei (z. B. auf einem USB-Stick), mit der sich die
Datenbank ohne Passwort öffnen lässt. Bewahre sie getrennt vom Rechner auf.</li>
<li><b>Ordner mit Sicherungen anzeigen</b> – Bei jeder Sitzung legt das Programm vor dem ersten Speichern eine
Sicherung an (die letzten 20 bleiben). Eine Sicherung öffnest du wie jede andere Datenbank.</li>
<li><b>Zweiter Sicherungsort</b> (z. B. USB-Stick) und <b>automatisch sperren</b> stellst du unter
<a href="#einstellungen">Bearbeiten → Einstellungen</a> ein. <b>Jetzt sperren:</b> Strg + Umschalt + L.</li>
</ul>
<h3>Passwort vergessen?</h3>
<p>Im Startdialog auf <b>„Passwort vergessen?“</b> klicken und den Wiederherstellungscode vom Notfallblatt
eintippen (Groß-/Kleinschreibung und Bindestriche sind egal) oder die Schlüsseldatei wählen. Danach legst du ein
neues Passwort fest.</p>
<p>Ohne Passwort, Code und Schlüsseldatei sind die Daten verloren – es gibt bewusst keine Hintertür.</p>
"""),
    Thema("schuljahr", "Schuljahr und Quartale", """
<h2>Schuljahr und Quartale</h2>
<p>Jedes Schuljahr hat einen Beginn, einen <b>Halbjahreswechsel</b> (erster Tag des 2. Halbjahres) und ein Ende.
Der Halbjahreswechsel entscheidet, welche Noten zum 1. und welche zum 2. Halbjahr zählen.</p>
<h3>Quartale</h3>
<p>Standardmäßig liegt der Quartalswechsel in der Mitte jedes Halbjahres. Unter <b>Datei → Schuljahr →
Schuljahr bearbeiten …</b> kannst du bei „Quartale“ den Haken „automatisch“ entfernen und eigene Daten für den
Beginn des 2. und 4. Quartals eintragen.</p>
<ul>
<li>Eine Arbeit zählt zum Quartal ihres Datums.</li>
<li>Ein mündlicher Zeitraum zählt zum Quartal, in dem er beginnt.</li>
<li>Die mündlichen Zeiträume der Lerngruppen wandern beim Speichern mit: „1. Quartal“ bis „4. Quartal“ bekommen
die neuen Daten, selbst geteilte Zeiträume verschieben ihre Grenze, wenn sie auf der alten Quartalsgrenze lag.
Die Noten bleiben bei ihrem Zeitraum.</li>
</ul>
<p>Zwischen den Schuljahren wechselst du über <b>Datei → Schuljahr</b>. Ein neues Schuljahr kannst du leer anlegen
oder aus dem bisherigen übernehmen. → <a href="#jahreswechsel">Schuljahreswechsel</a></p>
"""),
    Thema("schueler", "Schüler:innen", """
<h2>Schüler:innen</h2>
<p>Unter <b>Schüler:innen</b> (links in der Leiste) stehen alle Schüler:innen des Schuljahres mit ihrer Klasse.
Der Jahrgang ergibt sich aus der Klasse: „8.4“ → 8, „10b“ → 10, Oberstufe „EF“ → 11, „Q1“ → 12, „Q2“ → 13.</p>
<ul>
<li><b>Neu …</b> – einzeln eintragen. Mit „Zugang im laufenden Schuljahr“ kommt jemand später dazu; für die Zeit
davor wird keine Note erwartet.</li>
<li><b>Importieren …</b> – Listen aus CSV, Excel, ODS, SchILD-NRW oder Untis. → <a href="#import">Listen
importieren</a></li>
<li><b>Abgang …</b> – Wer die Schule verlässt, bekommt ein Abgangsdatum. Die Noten bleiben erhalten, danach wird
keine Eingabe mehr erwartet (graue Felder).</li>
</ul>
<p>Die Zuordnung zu Lerngruppen mit Ein- und Austrittsdatum regelst du in der Lerngruppe im Reiter
„Schüler:innen“. → <a href="#lerngruppen">Lerngruppen</a></p>
"""),
    Thema("import", "Listen importieren", """
<h2>Listen importieren</h2>
<p>Der Import-Assistent liest <b>CSV</b>, <b>Excel (.xlsx)</b>, <b>ODS</b> sowie Exporte aus <b>SchILD-NRW</b>
und <b>Untis</b>.</p>
<ol>
<li><b>Datei wählen</b> – Zeichensatz und Trennzeichen werden erkannt.</li>
<li><b>Spalten zuordnen</b> – Nachname, Vorname, Klasse usw. werden anhand der Spaltennamen vorgeschlagen; du
kannst jede Zuordnung ändern. Die Vorschau zeigt, was ankommt.</li>
<li><b>Abgleich</b> – Wer schon da ist, wird erkannt (über die ID aus SchILD bzw. Name und Klasse) und nicht doppelt
angelegt. Gleiche Namen in anderer Klasse werden zur Prüfung übersprungen.</li>
</ol>
<p>Den Import gibt es auch direkt in einer Lerngruppe („Liste importieren …“): Dann landen die Schüler:innen
zusätzlich in dieser Gruppe.</p>
"""),
    Thema("lerngruppen", "Lerngruppen", """
<h2>Lerngruppen</h2>
<p>Eine Lerngruppe ist entweder eine <b>Klasse in einem Fach</b> (z. B. „8.4 Deutsch“) oder ein
<b>klassenübergreifender Kurs</b> (z. B. „M9.3E“). Neu anlegen: Datei → Neue Lerngruppe (Strg+L).</p>
<ul>
<li><b>Kursniveau</b> (Sek I): E- oder G-Kurs – wird nur vermerkt.</li>
<li><b>Kursart</b> (Oberstufe): GK oder LK. Ab Jahrgang 11 (EF) gibt es Punkte statt Noten.
→ <a href="#oberstufe">Oberstufe</a></li>
<li><b>Fachart:</b> schriftlich (mit Klassenarbeiten/Klausuren) oder nur mündlich.</li>
<li>Bei einer Klasse kannst du gleich alle Schüler:innen der Klasse aufnehmen.</li>
</ul>
<h3>Kurse aus mehreren Klassen</h3>
<p>Oben neben „Bearbeiten …“ steht dann die Auswahl <b>Klasse</b>: Mit einer Klasse zeigen Klassenarbeiten,
Mündlich, Schnellerfassung und Noten nur diese Klasse – auch Notenspiegel und Durchschnitte. In allen Ausdrucken
mit Namen wählst du „alle zusammen“, „je Klasse eigene Seiten“ (z. B. für die Klassenleitungen; Notenspiegel je
Klasse, eigene Seitenzahlen) oder „nur Klasse …“.</p>
<h3>Reiter „Schüler:innen“</h3>
<ul>
<li><b>Hinzufügen …</b> – weitere Schüler:innen aufnehmen (Mehrfachauswahl mit Strg oder Umschalt).</li>
<li><b>Eintritt / Austritt …</b> – Wer später dazukommt oder die Gruppe verlässt, bekommt ein Datum. Vorher bzw.
danach wird keine Note erwartet.</li>
<li><b>Sortierung:</b> Klasse, dann Alphabet (Standard), nur Alphabet oder eine eigene Reihenfolge
(mit ▲ ▼ verschieben). Die Sortierung gilt für alle Listen und Ausdrucke der Gruppe.</li>
</ul>
"""),
    Thema("arbeiten", "Klassenarbeiten und Klausuren", """
<h2>Klassenarbeiten und Klausuren</h2>
<p><b>Neue Arbeit</b> (über den Pfeil ▾ auch mit KI-Vorlage oder als digitale Arbeit importieren): Titel, Datum, Aufgaben mit Höchstpunkten (auch Teilaufgaben wie 3a, b, c), Thema und
Erwartungshorizont je Aufgabe, Musterlösung. Das Datum bestimmt Halbjahr, Quartal und wer teilnimmt.
<b>Zusatzaufgabe</b> („+ Zusatzaufgabe“ oder Häkchen „Zusatz“): Ihre Punkte zählen zur Summe, aber nicht zur
Höchstpunktzahl – über 100 % gibt es die beste Note (Standardschlüssel: 1+ ab 105 %). Im Raster steht „(+4)“; auf
Rückmeldebogen und Notenabschnitt erscheint sie nur bei denen, die darin Punkte haben.
Unter „Bearbeiten“ (Aufgaben und Einstellungen) änderst du das später, auch ob die Arbeit zur Note zählt und mit welchem
Gewicht.</p>
<h3>Punkte eintragen</h3>
<ul>
<li>Einfach lostippen: <b>Enter</b> übernimmt und springt weiter – je nach Einstellung nach rechts (Person für
Person) oder nach unten (Aufgabe für Aufgabe). <b>Tab</b> geht seitlich, <b>Entf</b> leert markierte Felder.</li>
<li><b>F8</b> springt zum nächsten leeren Pflichtfeld der sichtbaren Klasse, <b>Umschalt+F8</b> zum vorigen.
Die Suche folgt der Enter-Richtung und beginnt am Ende wieder von vorn. Zusatzaufgaben, festgesetzte Noten,
Abwesenheiten und Personen außerhalb ihrer Teilnahmezeit werden übersprungen.</li>
<li><b>Aufgabe für Aufgabe korrigieren:</b> oben „Enter: nach unten“ wählen. Nach der letzten Person geht es mit
der ersten Person der nächsten Aufgabe weiter; die Wahl bleibt gespeichert. Neben der Auswahl steht, wie viele
schon eingetragen sind („Aufgabe 3a: 17 von 28 eingetragen“) – ohne „fehlt“, „schreibt nach“ und „befreit“.</li>
<li>Halbe und Viertelpunkte gehen (2,5 oder 2,25). Zu viele Punkte werden abgelehnt.</li>
<li>Summe und Note erscheinen sofort, rechts der Notenspiegel. Farbig hinterlegt: noch nicht alle Aufgaben eingetragen.</li>
</ul>
<h3>Note ohne Punkte, Vermerke</h3>
<ul>
<li><b>Note direkt eintippen:</b> in die Spalte „Note“ (z. B. 2, 3+ oder 4-; Oberstufe: Punkte 0–15) – etwa bei
Nachschreiber:innen. Ein <b>*</b> markiert eine festgesetzte Note; <b>Entf</b> hebt die Festsetzung auf.</li>
<li><b>Rechtsklick</b> auf eine Zeile: fehlt, schreibt nach, befreit, Note festsetzen, Rückmeldung an die Person
(erscheint auf dem Rückmeldebogen). → <a href="#rueckmeldungen">Rückmeldungen und Textbausteine</a></li>
</ul>
<h3>Nachschreibliste</h3>
<p>Menü <b>Übersichten → Nachschreibliste</b>: alle mit „fehlt“ oder „schreibt nach“ aus allen Lerngruppen des
Schuljahrs. Doppelklick öffnet die Arbeit. Gedruckt ohne Noten, mit Spalten für Termin, Raum und „erledigt“ –
zum Mitgeben an die Aufsicht. Erledigt ist, wer Punkte oder eine Note hat.</p>
<p>Schüler:innen sehen bei Klassenarbeiten die Note <b>ohne Tendenz</b> („gut“). Intern wird mit Tendenz gerechnet
(2+ = 1,7; 2- = 2,3).</p>
<p>→ <a href="#schluessel">Notenschlüssel</a> · <a href="#drucken">Drucken</a> · <a href="#ki">KI-Vorlage</a></p>
"""),
    Thema("rueckmeldungen", "Rückmeldungen, Textbausteine, Aufgabenanalyse", """
<h2>Rückmeldungen, Textbausteine, Aufgabenanalyse</h2>
<p><b>„Rückmeldungen …“</b> (oder Rechtsklick → „Rückmeldung an die Person …“) öffnet ein Fenster, in dem du
Person für Person schreibst: <b>Vorige / Nächste</b> (Strg + Bild auf / ab) speichert und blättert. Die Rückmeldung
erscheint auf dem <a href="#drucken">Rückmeldebogen</a>.</p>
<h3>Textbausteine</h3>
<ul>
<li>Rechts stehen deine Bausteine: <b>Doppelklick</b> setzt einen an der Schreibmarke ein.</li>
<li>Schneller: <b>Kürzel tippen und Strg + Leertaste</b> – z. B. „stark“ wird zu „Besonders gut gelungen: …“.</li>
<li><b>Platzhalter</b> werden für die jeweilige Person ersetzt: {Vorname}, {Nachname}, {Note}, {Punkte},
{Höchstpunkte}, {Prozent}, {Arbeit}, {Fach}, {Stärken}, {Übungsbedarf}. Stärken und Übungsbedarf nennen die
Themen der Aufgaben mit vielen bzw. wenigen Punkten (sonst „Aufgabe 3a“).</li>
<li>Verwalten: im Fenster „Bausteine verwalten …“ oder Menü Bearbeiten → Textbausteine. Ein Baustein kann nur für
ein Fach gelten. Die Bausteine stehen in der Datenbank – auf jedem Rechner dieselben.</li>
</ul>
<h3>Vorschlag aus den Punkten (opt-in)</h3>
<p>Unter <a href="#einstellungen">Bearbeiten → Einstellungen</a> einschalten. Dann erzeugt der Knopf „Vorschlag
aus den Punkten“ einen Satz aus den Aufgabenergebnissen, z. B. „Besonders gut gelungen: Halbaddierer. Übe noch
einmal: Volladdierer.“ Das ist nur ein Vorschlag zum Weiterschreiben.</p>
<h3>Aufgabenanalyse (opt-in)</h3>
<p>Ebenfalls unter Einstellungen. Neben dem Notenspiegel steht dann je Aufgabe die <b>Lösungsquote</b> (mittlerer
Anteil der Höchstpunkte), wie viele die volle Punktzahl und wie viele 0 Punkte haben. Niedrige Quoten sind rot.
Im Druckdialog gibt es sie als eigenen Ausdruck – ohne Namen, z. B. für die Fachkonferenz.</p>
"""),
    Thema("schnellerfassung", "Schnellerfassung", """
<h2>Schnellerfassung</h2>
<p>Im Reiter <b>Schnellerfassung</b> notierst du nebenbei, wie jemand in einer Stunde mitgearbeitet hat – so oft
oder selten du willst:</p>
<table cellpadding="3">
<tr><td><b>++</b></td><td>sehr gut (1)</td><td><b>+</b></td><td>gut (2)</td><td><b>o</b></td><td>befriedigend (3)</td></tr>
<tr><td><b>–</b></td><td>schwach (4)</td><td><b>––</b></td><td>sehr schwach (5)</td><td></td><td></td></tr>
</table>
<ul>
<li>Datum wählen, <b>Stunde hinzufügen</b>, dann tippen: <b>++ + o - --</b> oder <b>1</b> bis <b>5</b>. Enter springt
nach unten. Entf löscht, Rechtsklick: Auswahl per Maus und eine Notiz (✎).</li>
<li><b>Spalte …</b> legt eine Spalte mit kurzem Text an, z. B. „a1“ für die erste Aufgabe, dazu ein
<b>Gewicht</b> (2 = zählt doppelt) und die Art: <b>++ bis ––</b> oder echte <b>Noten</b> (1–6 mit Tendenz, in der
Oberstufe Punkte). Am selben Tag gehen beliebig viele Spalten. Doppelklick auf die Überschrift ändert Text, Datum
und Gewicht; Rechtsklick auf die Überschrift löscht die Spalte.</li>
<li>Oben wählst du den mündlichen <b>Zeitraum</b>; die Spalte <b>Ø</b> zeigt den gewichteten Durchschnitt und die
Note, die daraus folgt (z. B. „2,4 → 2-“). Noten und Symbole zählen zusammen: ++ = 1, + = 2, o = 3, – = 4, –– = 5,
eine 2- zählt 2,3. In der Oberstufe wird umgerechnet: Punkte = 17 − 3 × Ø (++ = 14, o = 8, –– = 2), eingetragene
Punkte zählen genau mit ihrem Wert.</li>
<li>Der Durchschnitt ist nur ein <b>Vorschlag</b>: Im Reiter <a href="#muendlich">Mündlich</a> steht er grau in
Klammern in leeren Feldern; Rechtsklick → übernehmen. Oder hier „Ø als Note übernehmen …“ für alle
ohne Note. Vorhandene Noten bleiben immer unverändert.</li>
<li>Schneller per <a href="#sitzplan">Sitzplan</a>: Platz antippen, Bewertung wählen.</li>
</ul>
<h3>Bewertungsraster (Referat, Projekt, Plakat …)</h3>
<ul>
<li><b>Raster …</b> legt eine Spalte mit einem Raster an: Kriterien mit Gewicht und beschriebenen Stufen
(z. B. 0–3 Punkte). Mitgeliefert sind Vorlagen für Referat, Projekt, Plakat und Programmierprojekt; eigene Vorlagen
unter <b>Bearbeiten → Vorlagen für Bewertungsraster …</b> (erste Zeile: Punkte je Stufe, darunter je Kriterium Name,
Gewicht und kurze Beschreibungen).</li>
<li><b>Doppelklick oder Enter</b> auf eine Zelle öffnet das Raster: Stufe anklicken (oder Ziffer tippen),
Punkte und Note stehen darunter. Die Note entsteht über den Standard-Notenschlüssel – wie bei einer Klassenarbeit
– und lässt sich festsetzen. Kommentar mit Textbausteinen (Strg+Leertaste; {Stärken} und {Übungsbedarf} kommen aus
dem Raster). „Speichern und weiter“ geht zur nächsten Person, <b>Übertragen auf …</b> trägt dieselbe Bewertung bei
weiteren Personen ein (Gruppenarbeit).</li>
<li>In der Zelle steht die Note (✎ = Kommentar); „2/6“ heißt: 2 von 6 Kriterien bewertet, noch keine Note. Die Note
zählt wie jede andere mit dem Gewicht der Spalte im Durchschnitt.</li>
<li><b>Rechtsklick auf die Überschrift → Rückmeldezettel drucken …</b>: je Person das Raster mit markierter Stufe,
Punkten, Note und Kommentar – zwei Zettel je Seite, wenn sie passen.</li>
<li>Die Spalte behält eine Kopie des Rasters: Spätere Änderungen an der Vorlage verändern keine Bewertungen.</li>
</ul>
<h3>Noten aus der Lernwerkstatt</h3>
<p>Das Bewertungsprogramm der Lernwerkstatt speichert unter „Noten exportieren“ eine Datei – eine SoMi-Note für einen
Zeitraum oder feiner je Reihe, Abschnitt oder Aufgabe. <b>„Lernwerkstatt …“</b> (unten rechts) liest sie ein:</p>
<ul>
<li>Jeder Eintrag wird eine Notenspalte (Text wie „LW ki“, Datum, Gewicht aus der Datei). Die Prozente rechnet der
Standard-Notenschlüssel um (Sek II: Punkte); in der Notiz stehen Prozent und Punkte. Die Projektnote aus dem
Bewertungsbogen („LW Projekt“) bringt ihre Note fertig mit und wird in Sek I genau so übernommen.</li>
<li>Codes der Lernwerkstatt ordnest du einmal den Schüler:innen zu (Vorschläge nach dem Namen aus der
Zuordnungsdatei: gelb = bitte prüfen, rot = nicht gefunden). Die Zuordnung wird gemerkt.</li>
<li>Liest du später eine neuere Datei ein, werden <b>dieselben Spalten aktualisiert</b> – nichts kommt doppelt.
Noten, die du in einer solchen Spalte von Hand geändert hast, bleiben stehen und werden gemeldet.</li>
<li>Gewicht und Art einer eingelesenen Spalte kannst du ändern; löschst du sie, wird sie beim nächsten Einlesen neu
angelegt.</li>
</ul>
"""),
    Thema("sitzplan", "Sitzplan", """
<h2>Sitzplan</h2>
<p>Im Reiter <b>Sitzplan</b> legst du einen oder mehrere Pläne je Lerngruppe an (z. B. je Raum). Die Tafel ist
oben; „Sicht vom Pult“ dreht den Plan so, wie du vorne stehend auf die Klasse schaust.</p>
<ol>
<li><b>Tische:</b> Vorlage wählen (Reihen mit 2er-Tischen, Gruppentische, U-Form) und anwenden; dann einzelne
Plätze per Klick setzen oder entfernen – Ziehen mit gedrückter Maus geht über mehrere Felder. Breite und Reihen
bis 12 × 12.</li>
<li><b>Personen:</b> Namen aus der Liste „Ohne Platz“ auf einen Platz ziehen – oder Namen anklicken, dann den
Platz. Von Platz zu Platz ziehen tauscht die beiden. Doppelklick macht einen Platz frei. „Alphabetisch“ oder
„Zufällig verteilen“ füllt die freien Plätze von vorne.</li>
<li><b>Bewerten:</b> Tag wählen, Platz antippen, ++ + o – –– wählen. Das landet in der
<a href="#schnellerfassung">Schnellerfassung</a>; die Marke auf dem Platz zeigt die Bewertung des Tages.</li>
</ol>
<p><b>Drucken / PDF …</b> gibt den Plan im Querformat aus – nur Namen, ohne Noten, z. B. für Vertretungskräfte.</p>
"""),
    Thema("uebersichten", "Schnellsuche, offene Punkte, Klassenübersicht", """
<h2>Schnellsuche, offene Punkte, Klassenübersicht</h2>
<h3>Schnellsuche (Strg + F)</h3>
<p>Kombiniere Name und Klasse oder Fach („Müller 9a“, „Müller Mathe“). Arbeiten findest du auch über
Datum und Thema. Bei mehr als 60 Treffern grenze die Suche mit einem weiteren Wort ein.</p>
<p>Einen Teil des Namens tippen – auch ohne Akzente („oztu“ findet „Öztürk“), mehrere Wörter grenzen ein. Die Liste
zeigt die Person mit allen ihren Lerngruppen, dazu passende Lerngruppen und Arbeiten. <b>↑ ↓</b> wählen,
<b>Enter</b> öffnet: eine Person in einer Lerngruppe öffnet die Gruppe im aktuellen Reiter und markiert ihre
Zeile; die Person allein öffnet die Liste der Schüler:innen.</p>
<h3>Offene Punkte</h3>
<p>Auf der Seite <b>Schuljahr</b> (links ganz oben; Menü Übersichten → Offene Punkte) steht, was noch zu tun ist:</p>
<ul>
<li>Arbeiten, die schon geschrieben sind, aber noch Lücken haben (ohne „fehlt“, „schreibt nach“, „befreit“),</li>
<li>Nachschreiber:innen ohne Ergebnis (öffnet die <a href="#arbeiten">Nachschreibliste</a>),</li>
<li>mündliche Zeiträume, die vorbei sind, ohne Note – solange die Note des Quartals noch nicht steht,</li>
<li>fehlende Quartals- und Halbjahresnoten ab drei Wochen vor dem Ende des Zeitraums. Mit ⚠ markiert ist,
was in der nächsten Woche fällig oder schon überfällig ist.</li>
</ul>
<p>Die Zahlen über der Liste zählen Einträge. Die Nachschreibliste zählt als ein Eintrag.
Klicke auf eine Kategorie oder tippe eine Lerngruppe ins Filterfeld. „Zurücksetzen“ zeigt alles.
Mit „Eintrag öffnen“ oder Enter springst du zum ersten fehlenden Wert. Dabei wird der Klassenfilter aufgehoben.</p>
<h3>Klassenübersicht (alle Fächer)</h3>
<p>Menü <b>Übersichten → Klassenübersicht (alle Fächer) …</b>: Klasse wählen – das Programm sammelt alle deine
Lerngruppen des Schuljahres, in denen Schüler:innen dieser Klasse sitzen (Klassen-Fächer und Kurse), und druckt
je Fach einen Block mit den Noten nur dieser Klasse und dem Notenspiegel der Klasse. Wahlweise mit Einzelnoten
(jede Arbeit, jeder mündliche Zeitraum). Gedacht zum Weitergeben an die Klassenleitung. Aus einer Lerngruppe
heraus ist deren Klasse (bzw. die oben gewählte) schon eingestellt.</p>
"""),
    Thema("personenbogen", "Schüler:innen-Bogen", """
<h2>Schüler:innen-Bogen</h2>
<p>Alles zu einer Person auf einem Bogen – für Elternsprechtag, Zeugniskonferenz oder Beratung: aus allen deinen
Lerngruppen die Zeugnisnoten (Q1, 1. Hj., Q3, 2. Hj., ZP10), Klassenarbeiten mit Punkten, Note, Vermerk und
Rückmeldung, mündliche Noten mit Bemerkungen und die Schnellerfassung mit Notizen. Frühere Schuljahre folgen
darunter – so siehst du den Verlauf.</p>
<ul>
<li><b>Öffnen:</b> Person in einer Tabelle auswählen und <b>Strg + B</b> (Übersichten → Schüler:innen-Bogen), oder
in der Liste der Schüler:innen „Schüler:innen-Bogen …“. Ist niemand gewählt, fragt das Programm nach einem
Namen.</li>
<li><b>Weglassen:</b> Links stehen Häkchen für Tendenzen, Punkte, Rückmeldungen, Bemerkungen, Schnellerfassung
und frühere Schuljahre. „Für die Weitergabe an Eltern“ nimmt Tendenzen, Bemerkungen und Schnellerfassung heraus.</li>
<li>Drucken oder als PDF speichern wie jeder Ausdruck. Der Bogen enthält Noten – nicht offen liegen lassen.</li>
</ul>
"""),
    Thema("einstellungen", "Einstellungen", """
<h2>Einstellungen</h2>
<p>Menü <b>Bearbeiten → Einstellungen</b>. Sie gelten für diesen Rechner und enthalten keine Notendaten.</p>
<ul>
<li><b>Klassenarbeiten:</b> Rückmeldungs-Vorschlag und Aufgabenanalyse ein- oder ausschalten; ab wie viel Prozent
eine Aufgabe als Stärke gilt und unter wie viel Prozent als Übungsbedarf (Standard 80 % und 50 %).
→ <a href="#rueckmeldungen">Rückmeldungen</a></li>
<li><b>Automatisch sperren:</b> nach 15 Minuten ohne Eingabe (einstellbar, 0 = nie). Alle Fenster werden
abgedeckt; vorher wird gespeichert, auch ein offener Dialog bleibt erhalten. Weiter geht es mit dem Passwort der
Datenbank. Sofort sperren: <b>Strg + Umschalt + L</b> (Datei → Sicherheit → Jetzt sperren).</li>
<li><b>Zweiter Sicherungsort:</b> ein Ordner, z. B. auf einem USB-Stick. Beim Schließen der Datenbank legt das
Programm dort eine verschlüsselte Kopie mit Datum ab und behält die neuesten 10 (einstellbar). Ist der Stick
nicht eingesteckt, wird nur diese Kopie übersprungen. Die Schlüsseldatei wird nie mitkopiert.
→ <a href="#sicherheit">Sicherheit</a></li>
</ul>
"""),
    Thema("schluessel", "Notenschlüssel", """
<h2>Notenschlüssel</h2>
<p>Der Schlüssel legt fest, ab welchem Anteil der Höchstpunkte es welche Note gibt. Standard ist die
Prozenttabelle aus der Punkteliste (z. B. ab 85 % eine 1, ab 72 % eine 2). Die Punktgrenzen werden wie in der
Tabellenkalkulation gerundet; auf Wunsch auf halbe oder Viertelpunkte.</p>
<ul>
<li>Jede Arbeit hat ihre <b>eigene Kopie</b> des Schlüssels: Spätere Änderungen an Vorlagen verändern keine
alten Noten.</li>
<li><b>Notenschlüssel …</b> in der Arbeit: Stufen ändern, hinzufügen oder entfernen; die Punktgrenzen siehst du
sofort.</li>
<li><b>Als Vorlage speichern …</b> – für weitere Arbeiten; eine Vorlage kann der Standard für neue Arbeiten
sein.</li>
<li>In der Oberstufe gibt es einen eigenen Standard: den Klausurschlüssel nach NRW-Tabelle.
→ <a href="#oberstufe">Oberstufe</a></li>
</ul>
"""),
    Thema("drucken", "Drucken: Punkteliste, Abschnitte, Rückmeldebogen, alle Arbeiten", """
<h2>Drucken: Punkteliste, Abschnitte, Rückmeldebogen, alle Arbeiten</h2>
<p>In den Klassenarbeiten öffnet <b>„Drucken / PDF“</b> die Druckvorschau. Links wählst du, was gedruckt wird,
rechts siehst du das Ergebnis. „Als PDF speichern …“ legt eine PDF-Datei an – sie enthält Noten, also bitte
nicht in einer Cloud ablegen.</p>
<ul>
<li><b>Punkteliste</b> (quer): alle Punkte, Summe, Note, Notenspiegel und Schlüssel. Optionen: leere Zeilen
ausblenden, Lücken hervorheben, Tendenz zeigen.</li>
<li><b>Notenabschnitte</b> zum Ausschneiden oder auf Etiketten (Avery Zweckform 3424/3425).
→ <a href="#etiketten">Etiketten</a></li>
<li><b>Rückmeldebögen:</b> ein Bogen pro Person mit Aufgaben, Punkten, Erwartungshorizont, Note (ohne Tendenz),
Rückmeldung und auf Wunsch Unterschriftenfeldern. Teilaufgaben im Erwartungshorizont („a) … b) …“) stehen in
eigenen Zeilen. Ist der Text lang (z. B. aus der <a href="#ki">KI-Hilfe</a>), wird seine Schrift etwas kleiner
(bis 7 pt, für alle Bögen gleich). Reicht das nicht, geht der Bogen auf einer Folgeseite weiter; Note, Rückmeldung und
Unterschriften stehen dann zusammen am Ende. Für beidseitigen Druck gibt es die Option „jeder Bogen beginnt auf
einem neuen Blatt“. Kürzer wird der Bogen, wenn du den Erwartungshorizont abwählst.</li>
<li><b>Klassen</b> (Kurse aus mehreren Klassen): alle zusammen, je Klasse eigene Seiten oder nur eine Klasse.</li>
<li><b>Ergebnisspiegel:</b> das Formular „Ergebnisse der schriftlichen Arbeiten/Klausuren“ der Schule für diese
Arbeit – Fach, Klassen, Kurs, laufende Nummer, Anzahl, fehlende Schüler:innen und Notenspiegel trägt das Programm
ein. Kopfbild (Logo, Schulname) und „Name auf Formularen“ unter Datei → Angaben für Ausdrucke; das Bild liegt
verschlüsselt in der Datenbank.</li>
</ul>
<h3>Alle Arbeiten</h3>
<p><b>„Drucken / PDF ▾ → Übersicht aller Arbeiten …“</b> im Reiter Klassenarbeiten: Übersicht im Hochformat, eine Spalte je Arbeit mit den Noten.
Darunter je Arbeit Notenspiegel, Zahl der Noten, Durchschnitt, Anzahl und Anteil schlechter als 4- (Oberstufe: unter
5 Punkten). Zeitraum (Halbjahr oder ganzes Jahr) und Klassen sind wählbar.</p>
<p>Weitere Ausdrucke: <a href="#muendlich">Liste der mündlichen Noten</a> und
<a href="#noten">Notenübersicht</a>. Schule und Lehrkraft in der Kopfzeile: Datei → Angaben für Ausdrucke.
Die Schrift der Ausdrucke wählst du im Druckdialog. → <a href="#darstellung">Darstellung</a></p>
"""),
    Thema("etiketten", "Notenabschnitte und Etiketten", """
<h2>Notenabschnitte und Etiketten</h2>
<p>Jeder Abschnitt zeigt Name, Aufgaben mit Höchst- und erreichten Punkten, Summe, Datum und die Note ohne
Tendenz. Die Spalten passen sich der Zahl der Aufgaben an; bei sehr vielen Aufgaben wird zweizeilig gedruckt.</p>
<ul>
<li><b>Avery Zweckform 3424</b> (105 × 48 mm, 12 je Bogen) und <b>3425</b> (105 × 57 mm, 10 je Bogen).</li>
<li><b>Frei:</b> eigene Größe auf Normalpapier, mit Schneidelinien.</li>
<li><b>Start bei Etikett:</b> Bei einem angebrochenen Bogen das erste freie Etikett (zeilenweise gezählt).</li>
<li><b>Druckversatz:</b> Trifft der Drucker die Etiketten nicht genau, verschiebst du den Druck in mm
(positiv = nach rechts bzw. unten).</li>
<li><b>Abstand zum Blattrand:</b> Die Etiketten reichen bis an den Papierrand, viele Drucker bedrucken dort aber
4–6 mm nicht. Der Inhalt hält deshalb mindestens 7 mm Abstand. <b>Wird am Rand etwas abgeschnitten, den Wert
erhöhen.</b></li>
</ul>
<p>Tipp: Erst einen Probedruck auf Normalpapier machen und gegen den Etikettenbogen ins Licht halten.</p>
"""),
    Thema("muendlich", "Mündliche Noten (Sonstige Mitarbeit)", """
<h2>Mündliche Noten (Sonstige Mitarbeit)</h2>
<p>Im Reiter <b>Mündlich</b> trägst du Noten je Zeitraum ein. Standard sind die vier Quartale des Schuljahres.</p>
<ul>
<li><b>Eingabe:</b> 2, 2+, 2- oder als Zahl (1,7 → 2+). Oberstufe: Punkte 0–15 (10,5 → 11).
Enter springt nach unten oder nach rechts – oben umschaltbar.</li>
<li><b>Graue Felder:</b> In diesem Zeitraum war die Person nicht in der Gruppe – keine Note nötig.</li>
<li><b>Rechtsklick → Bemerkung:</b> eine Notiz zur Note (✎ in der Zelle).</li>
<li>Rechts stehen die Halbjahresmittel.</li>
</ul>
<h3>Zeiträume</h3>
<p><b>„Zeiträume …“</b>: umbenennen, Grenzen verschieben, in gleich lange Abschnitte teilen, entfernen oder auf die
Quartale zurücksetzen. Ein Zeitraum darf nicht über den Halbjahreswechsel gehen. Beim Entfernen gehen seine Noten
verloren (das Programm fragt vorher).</p>
<h3>Drucken</h3>
<p><b>„Drucken / PDF …“</b>: Liste der mündlichen Noten (mit oder ohne Tendenz, Halbjahresmittel, Bemerkungen) oder
eine <b>leere Liste zum Eintragen</b> von Hand. Bei vielen Zeiträumen automatisch im Querformat.</p>
"""),
    Thema("noten", "Noten: Quartale, Halbjahre, Zeugnis", """
<h2>Noten: Quartale, Halbjahre, Zeugnis</h2>
<p>Der Reiter <b>Noten</b> zeigt die Noten in der Reihenfolge der Abgabe: <b>1. Quartal – 1. Halbjahr –
3. Quartal – 2. Halbjahr</b>. Je Abschnitt: schriftlicher und mündlicher Schnitt, ein <b>Vorschlag</b> und die
Note, die du festsetzt.</p>
<h3>Wie der Vorschlag entsteht</h3>
<ul>
<li>Halbjahr: Anteil schriftlich × Schnitt der Arbeiten + Rest × Schnitt der mündlichen Noten. Standard 50 % in
schriftlichen Fächern, 0 % in mündlichen.</li>
<li>2. Halbjahr: Die Note des 1. Halbjahres zählt mit (Standard 10 %).</li>
<li>Quartal: nur die Leistungen dieses Quartals, gewichtet wie das Halbjahr.</li>
<li>Fahre mit der Maus über einen Vorschlag, um die vollständige Herleitung zu sehen.</li>
<li><b>Gewichtung …</b> ändert die Anteile für diese Lerngruppe.</li>
</ul>
<h3>Festsetzen</h3>
<ul>
<li>In die fett gedruckten Spalten tippen (z. B. 2 oder 2-), <b>Entf</b> löscht. Weicht eine Note deutlich vom
Vorschlag ab, wird sie farbig markiert.</li>
<li><b>Vorschläge übernehmen ▾</b>: Quartalsnoten mit Tendenz, Halbjahresnoten als ganze Note (genau ,5 wird
zur besseren Note: 2,5 → 2). Wahlweise nur leere Felder.</li>
</ul>
<h3>Ansicht</h3>
<ul>
<li><b>Zeitraum:</b> ganzes Jahr oder ein Halbjahr (Standard: das laufende).</li>
<li><b>Ansicht „mit Einzelnoten“:</b> jede Arbeit und jeder mündliche Zeitraum als eigene Spalte, jeweils vor der
Note, zu der sie zählen. Graue Einträge zählen nicht (fehlt, befreit, Arbeit zählt nicht).</li>
</ul>
<h3>ZP10</h3>
<p>Deutsch, Englisch und Mathematik in Jahrgang 10: Vornote aus dem ganzen Jahr, die ZP10-Note trägst du ein,
Endnote = 50 % Vornote + 50 % ZP10.</p>
<h3>Notenübersicht drucken</h3>
<p><b>„Drucken / PDF …“</b>: Übersicht im Querformat mit Notenspiegeln je Abschnitt. Mit dem Häkchen
<b>Einzelnoten</b> steht jede Arbeit und jeder mündliche Zeitraum als eigene Spalte davor (vorbelegt, wenn die Ansicht
„mit Einzelnoten“ gewählt ist). Bei Kursen auch je Klasse. Passt nicht alles auf die Seite, lässt das Programm
zuerst Teilnoten weg, dann Bemerkung und Vorschläge – die festgesetzten Noten stehen immer drauf.</p>
"""),
    Thema("oberstufe", "Oberstufe (EF, Q1, Q2)", """
<h2>Oberstufe (EF, Q1, Q2)</h2>
<p>Lerngruppen mit Jahrgang 11–13 (EF, Q1, Q2) arbeiten mit <b>Punkten von 0 bis 15</b>. Das Notensystem ergibt
sich aus dem Jahrgang und lässt sich nicht mehr ändern, sobald Noten eingetragen sind.</p>
<ul>
<li><b>Kursart:</b> GK oder LK; schriftlich oder mündlich belegt.</li>
<li><b>Klausuren:</b> wie Klassenarbeiten. Standardschlüssel nach NRW-Tabelle: ab 95 % 15 Punkte, je 5 % weniger
ein Punkt bis 50 % = 6 Punkte, darunter 45 % = 5, 39 % = 4, 33 % = 3, 27 % = 2, 20 % = 1 Punkt. Pro Klausur
änderbar, eigene Vorlagen möglich.</li>
<li><b>Sonstige Mitarbeit:</b> im Reiter „Mündlich“ in Punkten.</li>
<li><b>Noten:</b> Quartals- und Halbjahresnoten in Punkten. Standard 50 % Klausuren / 50 % Sonstige Mitarbeit;
die Halbjahre werden getrennt bewertet. Schnitte werden auf ganze Punkte gerundet (,5 → mehr Punkte).</li>
<li><b>Notenspiegel</b> zählt Punkte; „unter 5 P.“ ist der Anteil der Defizite.</li>
</ul>
<p>Nicht enthalten: Abiturzulassung und Abiturprüfungen.</p>
<p>Beim <a href="#jahreswechsel">Schuljahreswechsel</a> wird aus allen 10. Klassen die EF, dann Q1 und Q2; die Q2
endet mit dem Abitur.</p>
"""),
    Thema("jahreswechsel", "Schuljahreswechsel", """
<h2>Schuljahreswechsel</h2>
<p><b>Datei → Schuljahr → „Neues Schuljahr aus bisherigem übernehmen …“</b> führt durch vier Schritte:</p>
<ol>
<li><b>Neues Schuljahr</b> mit Beginn, Halbjahreswechsel und Ende.</li>
<li><b>Klassen:</b> Jede Klasse wird hochgesetzt (8.4 → 9.4, 10.x → EF, EF → Q1 → Q2). Neue Klasse änderbar;
mit „endet“ verlassen alle die Schule (z. B. Abschlussklassen, die Q2 ist vorausgewählt).</li>
<li><b>Schüler:innen:</b> Ausnahmen festlegen – wiederholt, verlässt die Schule oder eine andere Klasse.</li>
<li><b>Lerngruppen:</b> welche übernommen werden, mit neuer Bezeichnung. Klassengruppen bekommen alle aus der
neuen Klasse, Kurse nur die versetzten Mitglieder. Gewichtung und Sortierung werden mitgenommen.</li>
</ol>
<p>Das alte Schuljahr bleibt unverändert und ist über Datei → Schuljahr erreichbar. Neue Schüler:innen trägst du
danach wie gewohnt ein oder importierst sie.</p>
"""),
    Thema("ki", "KI-Vorlage", """
<h2>KI-Vorlage</h2>
<p>Für Arbeiten, die du mit einer KI erstellst, liefert das Programm eine fertige Anweisung (Prompt). Die KI
antwortet in einem festen Format; das Programm liest daraus Aufgaben, Punkte, Erwartungshorizont und Musterlösung.</p>
<ol>
<li>Klassenarbeiten → <b>„Neue Arbeit ▾ → Mit KI-Vorlage …“</b> → Prompt kopieren („In die Zwischenablage kopieren“).</li>
<li>In der KI deiner Wahl einfügen und die Arbeit beschreiben bzw. die Arbeit mitgeben.</li>
<li>Die Antwort der KI zurück ins Programm einfügen und prüfen.</li>
<li>„Als neue Arbeit anlegen“ oder in die gewählte Arbeit übernehmen.</li>
</ol>
<p>Das Programm selbst sendet nichts – du kopierst von Hand. <b>Gib der KI keine Schülerdaten</b>; die Vorlage
enthält keine.</p>
"""),
    Thema("darstellung", "Darstellung und Ausdrucke", """
<h2>Darstellung und Ausdrucke</h2>
<ul>
<li><b>Ansicht → Design:</b> dunkel oder hell.</li>
<li><b>Ansicht → Schrift …</b>, größer (Strg + Plus), kleiner (Strg + Minus), Standardschrift.</li>
<li><b>Datei → Angaben für Ausdrucke …:</b> Schule und Lehrkraft für die Kopfzeile aller Ausdrucke. Die Angaben
stehen in der (verschlüsselten) Datenbank.</li>
<li>Die Schrift der Ausdrucke wählst du im Druckdialog; sie gilt für alle Ausdrucke.</li>
</ul>
"""),
    Thema("tasten", "Tastenkürzel", """
<h2>Tastenkürzel</h2>
<table cellpadding="4">
<tr><td><b>F1</b></td><td>Hilfe zur aktuellen Ansicht</td></tr>
<tr><td><b>Strg + N</b></td><td>Neue Datenbank</td></tr>
<tr><td><b>Strg + O</b></td><td>Datenbank öffnen</td></tr>
<tr><td><b>Strg + S</b></td><td>Speichern</td></tr>
<tr><td><b>Strg + W</b></td><td>Datenbank schließen</td></tr>
<tr><td><b>Strg + L</b></td><td>Neue Lerngruppe</td></tr>
<tr><td><b>Strg + Z</b></td><td>Rückgängig (jede Änderung seit dem Öffnen, bis zu 200 Schritte)</td></tr>
<tr><td><b>Strg + Y / Strg + Umschalt + Z</b></td><td>Wiederholen</td></tr>
<tr><td><b>F8 / Umschalt + F8</b></td><td>Nächste / vorige Lücke im Punkteraster</td></tr>
<tr><td><b>Strg + F</b></td><td>Schnellsuche: Namen, Lerngruppen, Arbeiten</td></tr>
<tr><td><b>Strg + B</b></td><td>Schüler:innen-Bogen der gewählten Person</td></tr>
<tr><td><b>Strg + Umschalt + L</b></td><td>Programm sofort sperren</td></tr>
<tr><td><b>Strg + Leertaste</b></td><td>im Rückmeldungsfenster: Kürzel durch Textbaustein ersetzen</td></tr>
<tr><td><b>Strg + Bild auf / ab</b></td><td>im Rückmeldungsfenster: vorige / nächste Person</td></tr>
<tr><td><b>Strg + Plus / Minus</b></td><td>Schrift größer / kleiner</td></tr>
<tr><td><b>Strg + Q</b></td><td>Beenden</td></tr>
</table>
<h3>In den Eingabetabellen</h3>
<table cellpadding="4">
<tr><td><b>Zahl tippen</b></td><td>Eingabe beginnt sofort</td></tr>
<tr><td><b>Enter</b></td><td>übernehmen und weiter (Richtung oben einstellbar)</td></tr>
<tr><td><b>Tab / Umschalt + Tab</b></td><td>seitlich weiter / zurück</td></tr>
<tr><td><b>Entf</b></td><td>markierte Felder leeren bzw. Festsetzung aufheben</td></tr>
<tr><td><b>Esc</b></td><td>Eingabe abbrechen</td></tr>
<tr><td><b>Rechtsklick</b></td><td>Vermerke, Note festsetzen, Bemerkung</td></tr>
</table>
"""),
    Thema("probleme", "Häufige Fragen", """
<h2>Häufige Fragen</h2>
<h3>Auf den Etiketten wird rechts oder links etwas abgeschnitten.</h3>
<p>Im Druckdialog „Abstand zum Blattrand“ erhöhen (z. B. auf 9 mm). Sitzt alles verschoben, den Druckversatz
anpassen. → <a href="#etiketten">Etiketten</a></p>
<h3>„Die Datenbank ist bereits geöffnet“</h3>
<p>Sie ist auf einem anderen Rechner offen – oder das Programm wurde dort nicht ordentlich beendet. Erst dort
schließen. Bist du sicher, dass sie nirgends offen ist, kannst du sie trotzdem öffnen.</p>
<h3>Ich habe mein Passwort vergessen.</h3>
<p>Startdialog → „Passwort vergessen?“ → Wiederherstellungscode vom Notfallblatt oder Schlüsseldatei.
→ <a href="#sicherheit">Sicherheit</a></p>
<h3>Eine ältere Programmversion öffnet meine Datei nicht mehr.</h3>
<p>Die Datei wurde von einer neueren Version umgestellt. Nimm die neue Version – oder für die alte Version die
Sicherung „…_vor-Umstellung-…“. → <a href="#datenbank">Datenbank</a></p>
<h3>Eine Person bekommt keine Note / das Feld ist grau.</h3>
<p>Sie war zu diesem Zeitpunkt nicht in der Gruppe (Eintritt, Austritt oder Abgang). Prüfen im Reiter
„Schüler:innen“ → „Eintritt / Austritt …“.</p>
<h3>Der Vorschlag passt nicht zu meiner Erwartung.</h3>
<p>Maus über den Vorschlag halten: Die Herleitung zeigt jede Note und jeden Anteil. Prüfe Gewichtung, ob jede
Arbeit „zählt“ und ihr Gewicht, und welchem Quartal/Halbjahr Arbeiten und Zeiträume zugeordnet sind.</p>
<h3>Sendet das Programm Daten ins Internet?</h3>
<p>Nein. Es stellt keine Verbindung her – weder für Updates noch für Statistik.</p>
"""),
]

THEMA = {t.schluessel: t for t in THEMEN}


def ergaenze(themen: list[Thema], je_klasse: dict[str, str]) -> None:
    """Weitere Hilfeseiten (hinter den vorhandenen) und ihre Zuordnung zu Ansichten. Mehrfaches Aufrufen schadet nicht."""
    for t in themen:
        if t.schluessel not in THEMA:
            THEMEN.append(t)
        THEMA[t.schluessel] = t
    JE_KLASSE.update(je_klasse)


# F1: welche Hilfeseite zu welcher Ansicht bzw. welchem Dialog gehört (Klassenname → Thema)
JE_KLASSE: dict[str, str] = {
    "Willkommen": "start", "DatenbankUebersicht": "start",
    "SchuljahrSeite": "schuljahr", "SchuljahrDialog": "schuljahr",
    "SchuelerSeite": "schueler", "SchuelerDialog": "schueler", "AbgangDialog": "schueler",
    "LerngruppeDialog": "lerngruppen", "MitgliederDialog": "lerngruppen", "ZeitraumDialog": "lerngruppen",
    "MitgliederTab": "lerngruppen",
    "ArbeitenTab": "arbeiten", "ArbeitDialog": "arbeiten", "NachschreibDialog": "arbeiten",
    "SchnellsucheDialog": "uebersichten",
    "RueckmeldungDialog": "rueckmeldungen", "TextbausteineDialog": "rueckmeldungen",
    "EinstellungenDialog": "einstellungen", "SchluesselDialog": "schluessel",
    "DruckDialog": "drucken", "AngabenDialog": "drucken",
    "MuendlichTab": "muendlich", "ZeitraeumeDialog": "muendlich", "StundenTab": "schnellerfassung", "SpaltenDialog": "schnellerfassung",
    "RasterBewertenDialog": "schnellerfassung", "VorlagenDialog": "schnellerfassung", "UebertragenDialog": "schnellerfassung",
    "LernwerkstattDialog": "schnellerfassung",
    "SitzplanTab": "sitzplan",
    "NotenTab": "noten", "GewichtungDialog": "noten",
    "ImportAssistent": "import", "JahreswechselAssistent": "jahreswechsel", "KiDialog": "ki",
    "StartDialog": "datenbank", "NeueDatenbankAssistent": "datenbank",
    "WiederherstellenDialog": "sicherheit", "PasswortAendernDialog": "sicherheit", "NotfallDialog": "sicherheit",
}
