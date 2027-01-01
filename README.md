# LunaCommander 0.8.4

LunaCommander ist ein zweispaltiger Dateimanager auf Basis von Python und Qt 6. Zielsystem ist Debian 13 (Trixie) beziehungsweise Raspberry Pi OS auf ARM64. Das Programm kann auch auf anderen Debian-basierten Linux-Systemen mit den genannten Abhängigkeiten laufen.

![LunaCommander](lunacommander1.png)

[Github Seite](https://github.com/Angonikro/LunaCommander/)

## Funktionen

- Eigenschaften-Dialog für Dateien und Ordner mit Inhaltsübersicht, rekursiver Gesamtgröße und belegtem Speicherplatz; Analyse läuft im Hintergrund.
- POSIX-Berechtigungen für Besitzer, Gruppe und Andere (Lesen/Schreiben/Ausführen) mit Oktalanzeige; Änderungen optional rekursiv auf Unterordner und Dateien anwenden.
- Besitzer und Gruppe können bei vorhandenen Systemrechten ebenfalls geändert werden.
- Komfortable Dateisuche im eigenen Dialog; die Suche läuft im Hintergrund, Treffer erscheinen laufend, mit Fortschrittsanzeige und Abbruchfunktion.
- Komfortabler Suchdialog mit Pfadauswahl, Unterordnersuche, versteckten Dateien, Dateityp- und Größenfiltern sowie Ergebnisliste.
- Duplikatfinder für lokale Ordner: Größen-Vorsortierung und SHA-256-Prüfung laufen im Hintergrund; identische Dateien werden gruppiert angezeigt. Ein Original pro Gruppe ist geschützt, Löschen erfolgt nur nach Auswahl und Bestätigung.
- Die Archivfunktionen sind weiterhin über das Menü und die Kontextmenüs erreichbar; der separate Archiv-Button wurde aus der oberen Symbolleiste entfernt.
- Zwei Dateifenster mit unabhängiger Navigation und eigener Zurück-/Vorwärts-Historie; unterstützt auch die seitlichen Maus-Back-/Forward-Tasten.
- Mehrfachauswahl mit **STRG + Linksklick** und **SHIFT + Linksklick**.
- Markierte lokale Dateien und Ordner lassen sich per gedrückter linker Maustaste aus dem Dateifenster in den Desktop oder andere Dateimanager ziehen; mehrere ausgewählte Einträge werden gemeinsam als Datei-URLs übergeben.
- Dateien und Ordner erstellen, kopieren, verschieben, löschen, umbenennen und deren Eigenschaften anzeigen.
- Über das Rechtsklick-Kontextmenü symbolische Verknüpfungen zu lokalen Dateien und Ordnern erstellen; vorhandene Einträge werden nicht überschrieben.
- Symbolische Verknüpfungen sind in der Dateiliste durch ein Pfeil-Overlay am Symbol gekennzeichnet. Ihre Eigenschaften zeigen das gespeicherte Verknüpfungsziel, bei Bedarf den aufgelösten Pfad sowie Zielstatus und Zieltyp; auch defekte Verknüpfungen bleiben nachvollziehbar.
- FTP-, FTPS- und SFTP-Verbindungen.
- Archive erstellen: ZIP, RAR, 7z, TAR, TAR.GZ, TAR.XZ und TAR.BZ2; unterstützte Archive lassen sich im Dateifenster durchsuchen. Beim Entpacken von TAR-Archiven werden sichere interne symbolische Links und Hardlinks unterstützt; Links nach außerhalb des Zielverzeichnisses werden blockiert.
- Dateityp-Symbole für Audio, Video, Bilder, PDF, Dokumente, Tabellen, Präsentationen, Datenträger-Images, Quellcode, Untertitel, Pakete und Torrents.
- Optionale Bild-Miniaturen direkt in der Dateiliste; Hintergrundverarbeitung hält die Oberfläche bedienbar.
- Kontextmenü **Öffnen mit**: LunaCommander schlägt passende installierte Programme abhängig vom Dateityp vor (zum Beispiel VLC/MPV für Video und Audio, Bildbetrachter für Bilder, PDF-Viewer für PDF, LibreOffice für Office-Dateien und Archivmanager für Archive).
- Gewählte Programme werden pro Dateiendung gespeichert und beim nächsten Mal zuerst vorgeschlagen. Die Zuordnung bleibt in `~/.config/lunacommander/settings.json` und ändert nicht die systemweiten Dateizuordnungen.
- Weitere Programme können über **Andere Anwendung auswählen…** gewählt werden.
- Dunkles/helles Farbschema sowie Deutsch, Englisch, Französisch, Italienisch und Niederländisch.
- Einzel- oder Doppelklick zum Öffnen, getrennte Startordner und F1–F10-Funktionstasten.


## Drag & Drop und Einfügen in Zielordner (0.8.1)

- Ziehen mit der linken Maustaste verwendet die aktuelle Mehrfachauswahl; markierte Dateien und Ordner können gemeinsam übertragen werden.
- Beim Ablegen auf einen Ordner in LunaCommander erscheint die Auswahl **Kopieren**, **Verschieben** oder **Abbrechen** erst nach dem Loslassen.
- Wird auf eine freie Fläche des Dateifensters abgelegt, ist der aktuell angezeigte Ordner das Ziel.
- Beim Rechtsklick auf einen Ordner führt **Einfügen** direkt in diesen Ordner; auf einer freien Fläche wird in den angezeigten Ordner eingefügt.
- Ordner können nicht in sich selbst oder in einen ihrer Unterordner kopiert bzw. verschoben werden.
- Dateiübertragungen laufen über die vorhandene Hintergrund-Warteschlange.
- Beim Ziehen auf den Desktop werden Kopieren und Verschieben als mögliche XDND-Aktionen angeboten. Die konkrete Auswahloberfläche und die Standardaktion bestimmt der jeweilige Desktop-Dateimanager.

## Zwischenablage – Nachbesserung für MATE/Caja (0.8.1)

- Beim Einfügen wird die interne LunaCommander-Auswahl anhand der gespeicherten Quellpfade wiedererkannt, auch wenn ein MATE-/Caja-Zwischenablage-Manager das private LunaCommander-MIME-Format entfernt, aber die Datei-URLs beibehält.
- Dadurch bleiben **Kopieren** und **Ausschneiden** samt Quellfenster und Verschiebe-Kennzeichen erhalten.
- Eine fremde Zwischenablage mit anderen Datei-URLs wird weiterhin als externe Auswahl behandelt.
- Bei einem abgebrochenen oder nicht gestarteten Verschiebevorgang bleibt die interne Ausschneiden-Auswahl erhalten.

## Zwischenablage und MATE/Caja

LunaCommander unterstützt den System-Datei-Clipboard unter MATE/Caja für lokale Dateien und Ordner. Dadurch können Dateien aus LunaCommander über **Kopieren** oder **Ausschneiden** in Caja oder auf dem MATE-Desktop eingefügt werden.

- **Kopieren:** Die Quelldatei bleibt erhalten und kann im Ziel eingefügt werden.
- **Ausschneiden:** Die Datei wird als Verschiebevorgang an das Ziel übergeben und erst beim Einfügen verschoben.
- Die Zwischenablage verwendet das MATE-kompatible Dateiformat; normaler Klartext bleibt für Programme erhalten, die einen Dateipfad einfügen.

## RAR-Hinweis

Für das Erstellen von RAR-Archiven wird das externe RARLAB-Programm `rar` benötigt. Es wird nicht automatisch installiert. Wenn `rar` vorhanden ist, wird es erkannt; andernfalls kann der Programmpfad in **Einstellungen → Archivprogramme → RAR** angegeben werden. Zum Entpacken werden die installierten Debian-Werkzeuge verwendet.

## Dauerhafter Größen-Cache der Statusleiste

LunaCommander speichert rekursiv berechnete Ordnergrößen jetzt dauerhaft in einer SQLite-Datenbank unter `~/.config/lunacommander/size_cache.db`. Bereits bekannte Werte werden nach einem Neustart sofort wieder angezeigt. Einträge werden im Hintergrund nach spätestens fünf Minuten neu berechnet; währenddessen bleibt der zuletzt gespeicherte Wert sichtbar. So blockiert die Berechnung die Dateifenster nicht und bereits besuchte Ordner müssen nicht bei jedem Wechsel erneut vollständig gescannt werden.

Im Dateisystem-Stammverzeichnis `/` wird keine rekursive Vollplatten-Suche gestartet. Die Größenanzeige verwendet dort stattdessen den vom Dateisystem gemeldeten belegten Speicherplatz. Dadurch wird ein unnötiger Scan des gesamten Datenträgers vermieden.

## Einstellungen und gespeicherte Öffnen-mit-Zuordnungen

Die persönlichen Einstellungen befinden sich hier:

```text
~/.config/lunacommander/settings.json
```

Dort speichert LunaCommander unter anderem Sprache, Farbschema, Klickverhalten, Startordner und die selbst gewählten **Öffnen mit**-Programme pro Dateiendung. Diese gespeicherten Zuordnungen überschreiben nicht die systemweiten Standardprogramme.

## Hilfe

Die integrierte Hilfe öffnest du mit **F1** oder über das Menü **Hilfe**. Sie ist in Deutsch, Englisch, Französisch, Italienisch und Niederländisch verfügbar.


## FTP-/FTPS-Stabilität

- Zugriffe auf eine gemeinsame FTP-/FTPS-Steuerverbindung werden serialisiert, damit parallele Dateiaktionen und Verzeichnisaktualisierungen keine FTP-Befehle gleichzeitig über dieselbe Verbindung ausführen.
- Ein vollständiger Kopier- oder Verschiebeauftrag hält die beteiligte FTP-/FTPS-Verbindung exklusiv. Verzeichnisaktualisierungen und weitere Übertragungen können dadurch nicht mitten in einer laufenden Übertragung dazwischenfunken.
- Auch das Löschen einzelner Dateien und ganzer Ordner hält die FTP-/FTPS-Verbindung während Zählung und rekursivem Löschvorgang exklusiv. So können Navigation und Aktualisierungen den Löschablauf nicht unterbrechen.
- Die FTP-Verzeichnisauflistung verwendet `MLSD` direkt mit dem vollständigen Pfad, ohne für normale Ordnerwechsel das sitzungsweite Arbeitsverzeichnis mit `CWD` umzuschalten. Bei erkannten abgebrochenen oder abgelaufenen Steuerverbindungen wird die FTP-/FTPS-Verbindung für die nächste Verzeichnisauflistung einmal automatisch neu aufgebaut.
- Die Verzeichnisauflistung hält den FTP-Steuerkanal während des gesamten Vorgangs exklusiv. Das reduziert Konflikte beim Navigieren und wiederholten Aktualisieren der Dateiliste.
- Beim Fallback von `MLSD` auf `NLST` wird nach der Prüfung eines Eintrags gezielt in das angeforderte Verzeichnis zurückgekehrt, statt sich auf einen relativen Wechsel mit `..` zu verlassen.
- Die SFTP-Verarbeitung und die übrigen Dateimanager-Funktionen bleiben davon unberührt.

## Voraussetzungen und Abhängigkeiten

Für Debian 13 / Raspberry Pi OS (ARM64):

```bash
sudo apt update
sudo apt install -y python3 python3-pyside6.qtwidgets python3-paramiko xdg-utils zip tar gzip xz-utils bzip2 7zip unar unrar-free
```

Optionale Programme für **Öffnen mit** werden nur angeboten, wenn sie installiert und im PATH verfügbar sind. Beispiele:

```bash
sudo apt install vlc mpv ristretto evince atril okular mousepad geany libreoffice engrampa file-roller xarchiver
```

Du musst nicht alle optionalen Programme installieren. Verwende nur die Anwendungen, die du tatsächlich benötigst.

## Installation aus dem ZIP (ohne DEB)

1. ZIP-Archiv herunterladen und entpacken.
2. Terminal im entpackten Ordner `lunacommander` öffnen.
3. Starten mit:

```bash
python3 main.py
```

Beispiel, wenn das ZIP im Download-Ordner liegt:

```bash
mkdir -p ~/Programme
unzip ~/Downloads/LunaCommander_0.8.4_GITHUB.zip -d ~/Programme
cd ~/Programme/lunacommander
python3 main.py
```

## Installation mit Debian-Paket

Im Download-Ordner ausführen:

```bash
sudo apt update
sudo apt install ./lunacommander_0.8.4_all.deb
```

Danach über das Anwendungsmenü **LunaCommander** oder im Terminal mit folgendem Befehl starten:

```bash
lunacommander
```

Das DEB installiert die Anwendung nach `/usr/share/lunacommander` und legt den Programmstarter im Anwendungsmenü an. Die Paketarchitektur ist `all`; es wird keine virtuelle Python-Umgebung angelegt und während der Installation wird kein `pip` ausgeführt.

## Projektinformationen

- Projekt: LunaCommander
- Version: 0.8.4
- Maintainer: LunaProject
- Zielplattform: Debian 13 / Raspberry Pi OS, ARM64
- Lizenz: siehe Projekt-/Quellcodehinweise im Repository.

73 de DO2QG Andreas