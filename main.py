#!/usr/bin/python3
"""LunaCommander Qt6 edition."""
import os, sys, json, shutil, stat, ftplib, posixpath, threading, zipfile, tarfile, subprocess, mimetypes, io, sqlite3, time, shlex
from pathlib import Path
from PySide6.QtCore import Qt, QTimer, QSize, QObject, Signal, QRunnable, QThreadPool, QEvent, QPoint, QProcess, QMimeData, QUrl, QStandardPaths
from PySide6.QtGui import QAction, QKeySequence, QIcon, QCursor, QPixmap, QImage, QPainter, QColor, QPen, QFont, QDrag
from PySide6.QtWidgets import (QApplication,QMainWindow,QWidget,QVBoxLayout,QHBoxLayout,QSplitter,QLineEdit,QPushButton,QTreeWidget,QTreeWidgetItem,QMenu,QInputDialog,QMessageBox,QFileDialog,QLabel,QProgressBar,QToolBar,QToolButton,QSizePolicy,QDialog,QFormLayout,QComboBox,QDialogButtonBox,QCheckBox,QStyle,QProgressBar,QHBoxLayout,QVBoxLayout,QAbstractItemView,QTextBrowser,QPlainTextEdit,QTabWidget,QListWidget,QListWidgetItem,QSpinBox,QGroupBox,QGridLayout,QFormLayout,QScrollArea,QHeaderView)




def format_file_size(size, unit='auto'):
    """Format a byte count using the configured display unit."""
    try:
        size = int(size)
    except (TypeError, ValueError):
        size = 0
    unit = str(unit or 'auto').lower()
    factors = {'b': 1, 'kb': 1024, 'mb': 1024**2, 'gb': 1024**3, 'tb': 1024**4}
    labels = {'b': 'B', 'kb': 'KB', 'mb': 'MB', 'gb': 'GB', 'tb': 'TB'}
    if unit == 'auto':
        chosen = 'b'
        for candidate in ('tb', 'gb', 'mb', 'kb'):
            if size >= factors[candidate]:
                chosen = candidate
                break
        unit = chosen
    if unit not in factors:
        unit = 'b'
    value = size / factors[unit]
    if unit == 'b':
        return f'{size:,} B'
    if value >= 100:
        # Integer formatting may legitimately end in zero (110, 1,000).
        # Stripping those zeroes caused 110 KB to be displayed as 11 KB.
        text = f'{value:,.0f}'
    elif value >= 10:
        text = f'{value:,.1f}'.rstrip('0').rstrip('.')
    else:
        text = f'{value:,.2f}'.rstrip('0').rstrip('.')
    return f'{text} {labels[unit]}'

APP_DIR = Path(__file__).resolve().parent
try:
    APP_VERSION = (APP_DIR / 'VERSION').read_text(encoding='utf-8').strip()
except OSError:
    APP_VERSION = '0.8.4'
ICON_SIZES = (24, 32, 40, 48, 64)


def tinted_standard_icon(style, standard_pixmap, color):
    """Keep the platform's original standard icon shape, changing only its foreground color."""
    source = style.standardIcon(standard_pixmap).pixmap(QSize(32, 32)).toImage().convertToFormat(QImage.Format_ARGB32)
    target = QImage(source.size(), QImage.Format_ARGB32)
    target.fill(Qt.transparent)
    tint = QColor(color)
    for y in range(source.height()):
        for x in range(source.width()):
            pixel = source.pixelColor(x, y)
            if pixel.alpha() > 0:
                target.setPixelColor(x, y, QColor(tint.red(), tint.green(), tint.blue(), pixel.alpha()))
    return QIcon(QPixmap.fromImage(target))

def icon_category(filename, is_dir=False):
    if is_dir: return 'folder'
    name=str(filename).lower(); ext=Path(name).suffix
    if name.endswith('.deb'): return 'deb'
    if name.endswith('.zip'): return 'zip'
    if name.endswith('.rar'): return 'rar'
    if name.endswith('.7z'): return '7z'
    if name.endswith(('.tar','.tar.gz','.tgz','.tar.xz','.txz','.tar.bz2','.tbz2','.tbz','.tar.zst','.tzst')): return 'tar'
    groups={
      'audio': {'.mp3','.wav','.flac','.ogg','.opus','.m4a','.aac','.wma','.aiff','.aif'},
      'video': {'.mp4','.mkv','.avi','.mov','.wmv','.webm','.mpeg','.mpg','.m4v'},
      'pdf': {'.pdf'}, 'document': {'.doc','.docx','.odt','.rtf','.txt','.md','.epub'},
      'sheet': {'.xls','.xlsx','.ods','.csv'}, 'slide': {'.ppt','.pptx','.odp'},
      'code': {'.py','.sh','.desktop','.js','.html','.css','.json','.xml','.yml','.yaml'},
      'subtitle': {'.srt','.ass','.ssa','.sub','.idx'}, 'package': {'.rpm','.appimage','.exe'},
    }
    return next((k for k,v in groups.items() if ext in v), 'file')

def bundled_icon(category, size):
    size = min(ICON_SIZES, key=lambda x: abs(x-int(size)))
    path = APP_DIR / 'icons' / str(size) / f'{category}.svg'
    return QIcon(str(path)) if path.exists() else QIcon()


def archive_icon(filename):
    """Return a distinctive built-in icon for supported archive formats."""
    name=str(filename).lower()
    if name.endswith('.deb'):
        kind, color = 'DEB', QColor('#b83232')
    elif name.endswith('.zip'):
        kind, color = 'ZIP', QColor('#2878c8')
    elif name.endswith('.rar'):
        kind, color = 'RAR', QColor('#7852a9')
    elif name.endswith('.7z'):
        kind, color = '7z', QColor('#278b67')
    elif name.endswith(('.tar', '.tar.gz', '.tgz', '.tar.xz', '.txz',
                        '.tar.bz2', '.tbz2', '.tbz', '.tar.zst', '.tzst')):
        kind, color = 'TAR', QColor('#bd782c')
    else:
        return QIcon()

    pix = QPixmap(28, 28)
    pix.fill(Qt.transparent)
    painter = QPainter(pix)
    painter.setRenderHint(QPainter.Antialiasing, True)
    painter.setPen(QPen(QColor('#d9e5ef'), 1))
    if kind == 'RAR':
        # Three offset archive books with a visible binding strap.
        painter.setBrush(QColor('#563b83'))
        painter.drawRoundedRect(4, 4, 19, 7, 2, 2)
        painter.setBrush(QColor('#8b65b5'))
        painter.drawRoundedRect(3, 10, 21, 7, 2, 2)
        painter.setBrush(QColor('#b18ad2'))
        painter.drawRoundedRect(5, 16, 19, 7, 2, 2)
        painter.setPen(QPen(QColor('#f5e8c8'), 2))
        painter.drawLine(10, 4, 10, 23)
        painter.setPen(QPen(QColor('#38264f'), 1))
        painter.drawLine(10, 4, 10, 23)
    else:
        painter.setBrush(color)
        painter.drawRoundedRect(4, 2, 20, 24, 3, 3)
        painter.setPen(QPen(QColor('#ffffff'), 1))
        painter.drawLine(8, 7, 20, 7)
        painter.drawLine(8, 10, 20, 10)
        if kind == 'DEB':
            # Distinct Debian package: red package face with a clear DEB label.
            painter.setPen(QPen(QColor('#ffe7e7'), 1))
            painter.setFont(QFont('Sans', 6, QFont.Bold))
            painter.drawText(5, 21, 'DEB')
            painter.setPen(QPen(QColor('#ffd0d0'), 1))
            painter.drawLine(8, 13, 20, 13)
        elif kind == 'ZIP':
            painter.setPen(QPen(QColor('#f5d76e'), 2))
            painter.drawLine(14, 12, 14, 23)
            painter.setPen(QPen(QColor('#fff2b8'), 1))
            for y in (13, 17, 21):
                painter.drawPoint(14, y)
        elif kind == '7z':
            painter.setPen(QPen(QColor('#ffffff'), 1))
            painter.setFont(QFont('Sans', 7, QFont.Bold))
            painter.drawText(6, 21, '7z')
        else:
            painter.setPen(QPen(QColor('#fff1d7'), 1))
            painter.setFont(QFont('Sans', 6, QFont.Bold))
            painter.drawText(6, 21, 'TAR')
    painter.end()
    return QIcon(pix)


def filetype_icon(filename):
    """Draw a recognizable, compact icon for common non-image file types."""
    ext=Path(str(filename).lower()).suffix
    groups={
      'audio': {'.mp3','.wav','.flac','.ogg','.opus','.m4a','.aac','.wma','.aiff','.aif','.ape','.alac','.mid','.midi','.amr','.ac3','.dts','.dsf','.wv'},
      'video': {'.mp4','.mkv','.avi','.mov','.wmv','.webm','.mpeg','.mpg','.m4v','.ts','.mts','.m2ts','.flv','.vob','.ogv','.3gp'},
      'pdf': {'.pdf'},
      'document': {'.doc','.docx','.odt','.rtf','.txt','.md','.epub','.mobi'},
      'sheet': {'.xls','.xlsx','.ods','.csv'},
      'slide': {'.ppt','.pptx','.odp'},
      'disc': {'.iso','.img','.cue','.bin'},
      'code': {'.py','.sh','.desktop','.js','.html','.css','.json','.xml','.yml','.yaml'},
      'subtitle': {'.srt','.ass','.ssa','.sub','.idx'},
      'package': {'.rpm','.appimage','.exe'},
      'torrent': {'.torrent'},
    }
    kind=next((k for k,v in groups.items() if ext in v),None)
    if not kind: return QIcon()
    colors={'audio':'#2479bd','video':'#8b4bb5','pdf':'#c43b3b','document':'#3978b9','sheet':'#27845b','slide':'#c47732','disc':'#64748b','code':'#397f83','subtitle':'#6574a8','package':'#a45d32','torrent':'#558b45'}
    labels={'audio':'♪','video':'▶','pdf':'PDF','document':'DOC','sheet':'XLS','slide':'PPT','disc':'ISO','code':'</>','subtitle':'SUB','package':'PKG','torrent':'TOR'}
    pix=QPixmap(32,32); pix.fill(Qt.transparent)
    q=QPainter(pix); q.setRenderHint(QPainter.Antialiasing,True)
    q.setPen(QPen(QColor('#e8edf2'),1)); q.setBrush(QColor(colors[kind])); q.drawRoundedRect(3,2,26,28,4,4)
    q.setPen(QColor('white'))
    if kind=='audio':
        q.setPen(QPen(QColor('white'),2.5)); q.drawLine(18,7,18,22); q.drawLine(18,8,25,6); q.setBrush(QColor('white')); q.drawEllipse(10,19,9,7); q.drawEllipse(18,17,9,7)
    elif kind=='video':
        q.setBrush(QColor('white')); q.setPen(Qt.NoPen); q.drawPolygon([QPoint(11,8),QPoint(24,16),QPoint(11,24)])
    else:
        q.setFont(QFont('Sans',6 if len(labels[kind])>3 else 8,QFont.Bold)); q.drawText(pix.rect(),Qt.AlignCenter,labels[kind])
    q.end(); return QIcon(pix)


TRANSLATIONS = {
'de': {'drop_title':'Dateien ablegen','drop_question':'Wie sollen die Elemente nach „{destination}“ übertragen werden?','open_with':'Öffnen mit','choose_application':'Andere Anwendung auswählen…','application_filter':'Programme','app_launch_error':'Die ausgewählte Anwendung konnte nicht gestartet werden.','rar_binary': 'RAR-Programm (rar)','rar_auto': 'Automatisch gefunden','rar_browse': 'RAR-Datei auswählen…','rar_missing': 'RAR-Programm nicht gefunden. Bitte in den Einstellungen den Pfad zu rar eintragen.','create_rar': 'RAR-Archiv erstellen','open':'Öffnen','back':'Zurück','up':'Eine Ebene höher','home':'Eigener Startordner','name':'Name','type':'Typ','size':'Größe','folder':'Ordner','file':'Datei','ready':'Bereit','queue':'Übertragungswarteschlange','new':'Neu','copy':'Kopieren','move':'Verschieben','delete':'Löschen','rename':'Umbenennen','properties':'Eigenschaften','refresh':'Aktualisieren','archive':'Archiv','ftp':'FTP','sftp':'SFTP','ftps':'FTPS','disconnect':'Trennen','search':'Suchen','settings':'Einstellungen','help':'Hilfe','menu':'Menü','view':'Anzeigen','edit':'Bearbeiten','new_folder':'Neuer Ordner','exit':'Beenden','file_menu':'Datei','connection':'Verbindung','view_menu':'Ansicht','theme':'Design wechseln','about':'Über LunaCommander','single':'Einfachklick zum Öffnen','double':'Doppelklick zum Öffnen','open_mode':'Dateien und Ordner öffnen','language':'Sprache','scheme':'Farbschema','dark':'Dunkel','light':'Hell','ok':'OK','cancel':'Abbrechen','connect':'Verbinden','server':'Server','port':'Port','user':'Benutzer','password':'Passwort','open_other':'In anderem Fenster öffnen','move_other':'In anderes Fenster verschieben','cut':'Ausschneiden','paste':'Einfügen','new_file':'Neue Datei','pack':'Packen','create_zip':'ZIP-Archiv erstellen','create_targz':'TAR.GZ-Archiv erstellen','create_tarxz':'TAR.XZ-Archiv erstellen','create_tarbz2':'TAR.BZ2-Archiv erstellen','create_7z':'7z-Archiv erstellen','create_link':'Verknüpfung erstellen','link_name':'Name der Verknüpfung','remember_dirs':'Letzte Ordner beim Start wiederherstellen','default_left':'Standardordner links','default_right':'Standardordner rechts','browse':'Durchsuchen…','start_folders':'Startordner','show_hidden':'Versteckte Dateien und Ordner anzeigen','photo_preview':'Bild-Miniaturansichten in der Dateiliste anzeigen','no_photo_preview':'Kein Foto ausgewählt','watch_folders':'Ordner automatisch auf Änderungen überwachen','file_icon_size':'Datei-/Ordner-Icongröße','font_size':'Schriftgröße','sort':'Sortieren','sort_by':'Sortieren nach','sort_name':'Name','sort_date':'Datum','sort_size':'Größe','sort_type':'Typ','ascending':'Aufsteigend','descending':'Absteigend','left_stats':'Links','right_stats':'Rechts','files_stats':'Dateien','folders_stats':'Ordner','selected_stats':'Markiert','free_stats':'Frei','remote_stats':'Remote','duplicates':'Duplikate','duplicates_title':'Duplikatfinder','duplicates_folder':'Ordner durchsuchen','duplicates_recursive':'Unterordner einbeziehen','duplicates_start':'Suche starten','duplicates_running':'Suche läuft…','duplicates_stop':'Suche abbrechen','duplicates_groups':'Duplikatgruppen','duplicates_original':'Original (geschützt)','duplicates_mark':'Zum Löschen markieren','duplicates_delete':'Ausgewählte Duplikate löschen','duplicates_none':'Keine Duplikate gefunden.','duplicates_confirm':'Duplikate löschen?','duplicates_confirm_text':'Die markierten Dateien werden endgültig gelöscht.','duplicates_done':'Duplikatsuche abgeschlossen','duplicates_error':'Duplikatsuche fehlgeschlagen'},
'en': {'drop_title':'Drop files','drop_question':'How should the items be transferred to “{destination}”?','open_with':'Open with','choose_application':'Choose another application…','application_filter':'Applications','app_launch_error':'The selected application could not be started.','rar_binary': 'RAR executable','rar_auto': 'Automatically detected','rar_browse': 'Select RAR executable…','rar_missing': 'RAR executable not found. Set the path to rar in Settings.','create_rar': 'Create RAR archive','open':'Open','back':'Back','up':'Up one level','home':'Pane start folder','name':'Name','type':'Type','size':'Size','folder':'Folder','file':'File','ready':'Ready','queue':'Transfer queue','new':'New','copy':'Copy','move':'Move','delete':'Delete','rename':'Rename','properties':'Properties','refresh':'Refresh','archive':'Archive','ftp':'FTP','sftp':'SFTP','ftps':'FTPS','disconnect':'Disconnect','search':'Search','settings':'Settings','help':'Help','menu':'Menu','view':'View','edit':'Edit','new_folder':'New folder','exit':'Exit','file_menu':'File','connection':'Connection','view_menu':'View','theme':'Toggle theme','about':'About LunaCommander','single':'Single-click to open','double':'Double-click to open','open_mode':'Open files and folders','language':'Language','scheme':'Color scheme','dark':'Dark','light':'Light','ok':'OK','cancel':'Cancel','connect':'Connect','server':'Server','port':'Port','user':'User','password':'Password','open_other':'Open in other pane','move_other':'Move to other pane','cut':'Cut','paste':'Paste','new_file':'New file','pack':'Create archive','create_zip':'Create ZIP archive','create_targz':'Create TAR.GZ archive','create_tarxz':'Create TAR.XZ archive','create_tarbz2':'Create TAR.BZ2 archive','create_7z':'Create 7z archive','create_link':'Create link','link_name':'Link name','remember_dirs':'Restore last folders at startup','default_left':'Default folder (left)','default_right':'Default folder (right)','browse':'Browse…','start_folders':'Startup folders','show_hidden':'Show hidden files and folders','photo_preview':'Show image thumbnails in the file list','no_photo_preview':'No photo selected','watch_folders':'Automatically monitor folders for changes','file_icon_size':'File/folder icon size','font_size':'Font size','sort':'Sort','sort_by':'Sort by','sort_name':'Name','sort_date':'Date','sort_size':'Size','sort_type':'Type','ascending':'Ascending','descending':'Descending','left_stats':'Left','right_stats':'Right','files_stats':'files','folders_stats':'folders','selected_stats':'Selected','free_stats':'Free','remote_stats':'Remote','duplicates':'Duplicates','duplicates_title':'Duplicate finder','duplicates_folder':'Folder to scan','duplicates_recursive':'Include subfolders','duplicates_start':'Start scan','duplicates_running':'Scanning…','duplicates_stop':'Stop scan','duplicates_groups':'Duplicate groups','duplicates_original':'Original (protected)','duplicates_mark':'Mark for deletion','duplicates_delete':'Delete selected duplicates','duplicates_none':'No duplicates found.','duplicates_confirm':'Delete duplicates?','duplicates_confirm_text':'The selected files will be permanently deleted.','duplicates_done':'Duplicate scan complete','duplicates_error':'Duplicate scan failed'},
'fr': {'drop_title':'Déposer les fichiers','drop_question':'Comment transférer les éléments vers « {destination} » ?','open_with':'Ouvrir avec','choose_application':'Choisir une autre application…','application_filter':'Applications','app_launch_error':'Impossible de démarrer l’application sélectionnée.','rar_binary': 'Exécutable RAR','rar_auto': 'Détecté automatiquement','rar_browse': 'Choisir l’exécutable RAR…','rar_missing': 'Exécutable RAR introuvable. Indiquez son chemin dans les paramètres.','create_rar': 'Créer une archive RAR','open':'Ouvrir','back':'Retour','up':'Niveau supérieur','home':'Dossier de démarrage du panneau','name':'Nom','type':'Type','size':'Taille','folder':'Dossier','file':'Fichier','ready':'Prêt','queue':'File de transferts','new':'Nouveau','copy':'Copier','move':'Déplacer','delete':'Supprimer','rename':'Renommer','properties':'Propriétés','refresh':'Actualiser','archive':'Archive','ftp':'FTP','sftp':'SFTP','ftps':'FTPS','disconnect':'Déconnecter','search':'Rechercher','settings':'Paramètres','help':'Aide','menu':'Menu','view':'Afficher','edit':'Modifier','new_folder':'Nouveau dossier','exit':'Quitter','file_menu':'Fichier','connection':'Connexion','view_menu':'Affichage','theme':'Changer le thème','about':'À propos de LunaCommander','single':'Clic simple pour ouvrir','double':'Double-clic pour ouvrir','open_mode':'Ouvrir fichiers et dossiers','language':'Langue','scheme':'Thème de couleurs','dark':'Sombre','light':'Clair','ok':'OK','cancel':'Annuler','connect':'Connecter','server':'Serveur','port':'Port','user':'Utilisateur','password':'Mot de passe','open_other':'Ouvrir dans l’autre panneau','move_other':'Déplacer vers l’autre panneau','cut':'Couper','paste':'Coller','new_file':'Nouveau fichier','pack':'Compresser','create_zip':'Créer une archive ZIP','create_targz':'Créer une archive TAR.GZ','create_tarxz':'Créer une archive TAR.XZ','create_tarbz2':'Créer une archive TAR.BZ2','create_7z':'Créer une archive 7z','create_link':'Créer un lien','link_name':'Nom du lien','remember_dirs':'Restaurer les derniers dossiers au démarrage','default_left':'Dossier par défaut (gauche)','default_right':'Dossier par défaut (droite)','browse':'Parcourir…','start_folders':'Dossiers de démarrage','show_hidden':'Afficher les fichiers et dossiers cachés','photo_preview':'Afficher les miniatures dans la liste des fichiers','no_photo_preview':'Aucune photo sélectionnée','watch_folders':'Surveiller automatiquement les modifications des dossiers','file_icon_size':'Taille des icônes de fichiers/dossiers','font_size':'Taille de police','sort':'Trier','sort_by':'Trier par','sort_name':'Nom','sort_date':'Date','sort_size':'Taille','sort_type':'Type','ascending':'Croissant','descending':'Décroissant','left_stats':'Gauche','right_stats':'Droite','files_stats':'fichiers','folders_stats':'dossiers','selected_stats':'Sélectionnés','free_stats':'Libre','remote_stats':'Distant','duplicates':'Doublons','duplicates_title':'Recherche de doublons','duplicates_folder':'Dossier à analyser','duplicates_recursive':'Inclure les sous-dossiers','duplicates_start':'Lancer l’analyse','duplicates_running':'Analyse en cours…','duplicates_stop':'Arrêter','duplicates_groups':'Groupes de doublons','duplicates_original':'Original (protégé)','duplicates_mark':'Marquer pour suppression','duplicates_delete':'Supprimer les doublons sélectionnés','duplicates_none':'Aucun doublon trouvé.','duplicates_confirm':'Supprimer les doublons ?','duplicates_confirm_text':'Les fichiers sélectionnés seront définitivement supprimés.','duplicates_done':'Analyse des doublons terminée','duplicates_error':'Échec de l’analyse'},
'it': {'drop_title':'Rilascia file','drop_question':'Come trasferire gli elementi in “{destination}”?','open_with':'Apri con','choose_application':'Scegli un’altra applicazione…','application_filter':'Applicazioni','app_launch_error':'Impossibile avviare l’applicazione selezionata.','rar_binary': 'Eseguibile RAR','rar_auto': 'Rilevato automaticamente','rar_browse': 'Seleziona eseguibile RAR…','rar_missing': 'Eseguibile RAR non trovato. Imposta il percorso nelle impostazioni.','create_rar': 'Crea archivio RAR','open':'Apri','back':'Indietro','up':'Livello superiore','home':'Cartella iniziale del pannello','name':'Nome','type':'Tipo','size':'Dimensione','folder':'Cartella','file':'File','ready':'Pronto','queue':'Coda trasferimenti','new':'Nuovo','copy':'Copia','move':'Sposta','delete':'Elimina','rename':'Rinomina','properties':'Proprietà','refresh':'Aggiorna','archive':'Archivio','ftp':'FTP','sftp':'SFTP','ftps':'FTPS','disconnect':'Disconnetti','search':'Cerca','settings':'Impostazioni','help':'Aiuto','menu':'Menu','view':'Visualizza','edit':'Modifica','new_folder':'Nuova cartella','exit':'Esci','file_menu':'File','connection':'Connessione','view_menu':'Visualizza','theme':'Cambia tema','about':'Informazioni su LunaCommander','single':'Clic singolo per aprire','double':'Doppio clic per aprire','open_mode':'Apri file e cartelle','language':'Lingua','scheme':'Schema colori','dark':'Scuro','light':'Chiaro','ok':'OK','cancel':'Annulla','connect':'Connetti','server':'Server','port':'Porta','user':'Utente','password':'Password','open_other':'Apri nell’altro pannello','move_other':'Sposta nell’altro pannello','cut':'Taglia','paste':'Incolla','new_file':'Nuovo file','pack':'Crea archivio','create_zip':'Crea archivio ZIP','create_targz':'Crea archivio TAR.GZ','create_tarxz':'Crea archivio TAR.XZ','create_tarbz2':'Crea archivio TAR.BZ2','create_7z':'Crea archivio 7z','create_link':'Crea collegamento','link_name':'Nome del collegamento','remember_dirs':'Ripristina le ultime cartelle all’avvio','default_left':'Cartella predefinita (sinistra)','default_right':'Cartella predefinita (destra)','browse':'Sfoglia…','start_folders':'Cartelle iniziali','show_hidden':'Mostra file e cartelle nascosti','photo_preview':'Mostra miniature delle immagini nell’elenco file','no_photo_preview':'Nessuna foto selezionata','watch_folders':'Monitora automaticamente le modifiche alle cartelle','file_icon_size':'Dimensione icone file/cartelle','font_size':'Dimensione carattere','sort':'Ordina','sort_by':'Ordina per','sort_name':'Nome','sort_date':'Data','sort_size':'Dimensione','sort_type':'Tipo','ascending':'Crescente','descending':'Decrescente','left_stats':'Sinistra','right_stats':'Destra','files_stats':'file','folders_stats':'cartelle','selected_stats':'Selezionati','free_stats':'Libero','remote_stats':'Remoto','duplicates':'Duplicati','duplicates_title':'Ricerca duplicati','duplicates_folder':'Cartella da analizzare','duplicates_recursive':'Includi sottocartelle','duplicates_start':'Avvia scansione','duplicates_running':'Scansione in corso…','duplicates_stop':'Interrompi','duplicates_groups':'Gruppi di duplicati','duplicates_original':'Originale (protetto)','duplicates_mark':'Seleziona per eliminare','duplicates_delete':'Elimina duplicati selezionati','duplicates_none':'Nessun duplicato trovato.','duplicates_confirm':'Eliminare i duplicati?','duplicates_confirm_text':'I file selezionati saranno eliminati definitivamente.','duplicates_done':'Scansione duplicati completata','duplicates_error':'Scansione duplicati non riuscita'},
'nl': {'drop_title':'Bestanden neerzetten','drop_question':'Hoe moeten de items naar “{destination}” worden overgezet?','open_with':'Openen met','choose_application':'Andere toepassing kiezen…','application_filter':'Toepassingen','app_launch_error':'De geselecteerde toepassing kon niet worden gestart.','rar_binary': 'RAR-programma','rar_auto': 'Automatisch gevonden','rar_browse': 'RAR-programma selecteren…','rar_missing': 'RAR-programma niet gevonden. Stel het pad in bij Instellingen.','create_rar': 'RAR-archief maken','open':'Openen','back':'Terug','up':'Een niveau omhoog','home':'Startmap van dit paneel','name':'Naam','type':'Type','size':'Grootte','folder':'Map','file':'Bestand','ready':'Gereed','queue':'Overdrachtwachtrij','new':'Nieuw','copy':'Kopiëren','move':'Verplaatsen','delete':'Verwijderen','rename':'Hernoemen','properties':'Eigenschappen','refresh':'Vernieuwen','archive':'Archief','ftp':'FTP','sftp':'SFTP','ftps':'FTPS','disconnect':'Verbinding verbreken','search':'Zoeken','settings':'Instellingen','help':'Help','menu':'Menu','view':'Weergeven','edit':'Bewerken','new_folder':'Nieuwe map','exit':'Afsluiten','file_menu':'Bestand','connection':'Verbinding','view_menu':'Beeld','theme':'Thema wisselen','about':'Over LunaCommander','single':'Enkele klik om te openen','double':'Dubbelklik om te openen','open_mode':'Bestanden en mappen openen','language':'Taal','scheme':'Kleurenschema','dark':'Donker','light':'Licht','ok':'OK','cancel':'Annuleren','connect':'Verbinden','server':'Server','port':'Poort','user':'Gebruiker','password':'Wachtwoord','open_other':'Openen in ander venster','move_other':'Verplaatsen naar ander venster','cut':'Knippen','paste':'Plakken','new_file':'Nieuw bestand','pack':'Archiveren','create_zip':'ZIP-archief maken','create_targz':'TAR.GZ-archief maken','create_tarxz':'TAR.XZ-archief maken','create_tarbz2':'TAR.BZ2-archief maken','create_7z':'7z-archief maken','create_link':'Snelkoppeling maken','link_name':'Naam van snelkoppeling','remember_dirs':'Vorige mappen herstellen bij opstarten','default_left':'Standaardmap (links)','default_right':'Standaardmap (rechts)','browse':'Bladeren…','start_folders':'Startmappen','show_hidden':'Verborgen bestanden en mappen tonen','photo_preview':'Afbeeldingsminiaturen in de bestandslijst tonen','no_photo_preview':'Geen foto geselecteerd','watch_folders':'Mappen automatisch op wijzigingen controleren','file_icon_size':'Bestands-/map-pictogramgrootte','font_size':'Lettergrootte','sort':'Sorteren','sort_by':'Sorteren op','sort_name':'Naam','sort_date':'Datum','sort_size':'Grootte','sort_type':'Type','ascending':'Oplopend','descending':'Aflopend','left_stats':'Links','right_stats':'Rechts','files_stats':'bestanden','folders_stats':'mappen','selected_stats':'Geselecteerd','free_stats':'Vrij','remote_stats':'Extern','duplicates':'Duplicaten','duplicates_title':'Duplicatenzoeker','duplicates_folder':'Te doorzoeken map','duplicates_recursive':'Submappen meenemen','duplicates_start':'Scan starten','duplicates_running':'Bezig met scannen…','duplicates_stop':'Stoppen','duplicates_groups':'Duplicaatgroepen','duplicates_original':'Origineel (beschermd)','duplicates_mark':'Markeren voor verwijderen','duplicates_delete':'Geselecteerde duplicaten verwijderen','duplicates_none':'Geen duplicaten gevonden.','duplicates_confirm':'Duplicaten verwijderen?','duplicates_confirm_text':'De geselecteerde bestanden worden definitief verwijderd.','duplicates_done':'Duplicatenscan voltooid','duplicates_error':'Duplicatenscan mislukt'},
}


# File size display unit labels.
for _lang, _entries in {
    'de': {'size_unit': 'Größenanzeige', 'bytes': 'Byte'},
    'en': {'size_unit': 'Size display unit', 'bytes': 'Bytes'},
    'fr': {'size_unit': 'Unité d’affichage', 'bytes': 'Octets'},
    'it': {'size_unit': 'Unità di visualizzazione', 'bytes': 'Byte'},
    'nl': {'size_unit': 'Weergave-eenheid', 'bytes': 'Bytes'},
}.items():
    TRANSLATIONS[_lang].update(_entries)



# Extended translations for every visible dialog, prompt and archive action.
for _lang, _entries in {'de': {'extract_here': 'Hier entpacken', 'extract_to': 'In Ordner entpacken …', 'installed': 'Verwendete Programme und Dateiverwaltung', 'text_files': 'Textdateien', 'rar_support': 'RAR-Unterstützung', 'delete_title': 'Löschen', 'delete_confirm': '{name} wirklich löschen?', 'no': 'Nein', 'yes': 'Ja', 'deleting': 'Lösche: ', 'done': 'Fertig: ', 'error': 'Fehler: ', 'deleted': 'Gelöscht: ', 'delete_error': 'Löschfehler: ', 'size_bytes': 'Größe: {size:,} Bytes', 'path': 'Pfad: {path}', 'same_source': "'Quelle und Ziel sind identisch.'", 'server_copy_unavailable': "'Server-zu-Server-Kopieren ist nicht verfügbar.'", 'archive_local_only': 'Archivverwaltung ist derzeit nur für lokale Dateien verfügbar.', 'archive_exists': "'Archiv existiert'", 'archive_replace': "'Das Archiv existiert bereits. Ersetzen?'", 'pack_error': "'Packfehler'", 'extract_error': "'Entpackfehler'", 'open_archive_error': "'Datei im Archiv öffnen'", 'search_prompt': "'Dateiname enthält:'", 'remote_search_unavailable': "'Die Suche auf entfernten Servern ist noch nicht verfügbar.'", 'search_results': "'Suchergebnisse'", 'no_matches': "'Keine Treffer.'", 'search_error': "'Suchfehler'", 'connection_error': "'Verbindungsfehler'", 'generic_error': "'Fehler'", 'folder_name': "'Ordnername:'", 'file_name': "'Dateiname:'", 'new_name': "'Neuer Name:'", 'target_folder': "'Zielordner auswählen'", 'unsafe_archive': 'Unsicherer Archivpfad wurde blockiert.', 'unsupported_archive': 'Dieses Archivformat wird nicht unterstützt.', 'archive_missing_tool': 'Archivprogramm fehlt. Installiere unter Debian: sudo apt install 7zip unar unrar-free.', 'archive_created': 'Archiv erstellt: ', 'extracted': 'Entpackt: ', 'delete_archive_self': 'Das Archiv selbst kann hier nicht gelöscht werden.', 'delete_confirm_title': 'Löschen', 'source_target_same': "'Quelle und Ziel sind identisch.'", 'target_exists': "'Ziel existiert bereits'", 'target_exists_question': '„{name}“ ist im Ziel bereits vorhanden. Was soll passieren?', 'merge': "'Zusammenführen'", 'replace': "'Ersetzen'", 'skip': "'Überspringen'", 'cancel': 'Abbrechen', 'already_in_archive': 'Dieser Eintrag ist bereits im Archiv vorhanden. Bitte entferne ihn zuerst oder wähle einen anderen Namen.', 'remote_to_archive': 'Kopieren von FTP/SFTP direkt in ein Archiv wird derzeit nicht unterstützt.', 'archive_duplicate': 'Dieser Eintrag ist bereits im Archiv vorhanden. Bitte entferne ihn zuerst oder wähle einen anderen Namen.', 'select_entry': 'Bitte zuerst eine Datei oder einen Ordner im aktiven Fenster markieren.', 'moved': 'Verschoben: ', 'copied': 'Kopiert: ', 'transfer_error': "'Übertragungsfehler: '", 'about_version': f'LunaCommander {APP_VERSION} – Qt6', 'about_help': 'Hilfe'}, 'en': {'extract_here': 'Extract here', 'extract_to': 'Extract to folder…', 'installed': 'Installed programs and file handling', 'text_files': 'Text files', 'rar_support': 'RAR support', 'delete_title': 'Delete', 'delete_confirm': 'Really delete {name}?', 'no': 'No', 'yes': 'Yes', 'deleting': 'Deleting: ', 'done': 'Done: ', 'error': 'Error: ', 'deleted': 'Deleted: ', 'delete_error': 'Delete error: ', 'size_bytes': 'Size: {size:,} bytes', 'path': 'Path: {path}', 'same_source': 'Source and destination are identical.', 'server_copy_unavailable': 'Server-to-server copying is not available.', 'archive_local_only': 'Archive management is currently available for local files only.', 'archive_exists': 'Archive exists', 'archive_replace': 'The archive already exists. Replace it?', 'pack_error': 'Archive creation error', 'extract_error': 'Extraction error', 'open_archive_error': 'Open file in archive', 'search_prompt': 'Filename contains:', 'remote_search_unavailable': 'Searching remote servers is not available yet.', 'search_results': 'Search results', 'no_matches': 'No matches.', 'search_error': 'Search error', 'connection_error': 'Connection error', 'generic_error': 'Error', 'folder_name': 'Folder name:', 'file_name': 'File name:', 'new_name': 'New name:', 'target_folder': 'Select destination folder', 'unsafe_archive': 'Unsafe archive path was blocked.', 'unsupported_archive': 'This archive format is not supported.', 'archive_missing_tool': 'Archive utility missing. On Debian install: sudo apt install 7zip unar unrar-free.', 'archive_created': 'Archive created: ', 'extracted': 'Extracted: ', 'delete_archive_self': 'The archive itself cannot be deleted here.', 'delete_confirm_title': 'Delete', 'source_target_same': 'Source and destination are identical.', 'target_exists': 'Destination already exists', 'target_exists_question': '“{name}” already exists at the destination. What should happen?', 'merge': 'Merge', 'replace': 'Replace', 'skip': 'Skip', 'cancel': 'Cancel', 'already_in_archive': 'This entry already exists in the archive. Remove it first or choose another name.', 'remote_to_archive': 'Copying directly from FTP/SFTP into an archive is not supported yet.', 'archive_duplicate': 'This entry already exists in the archive. Choose another name or remove the existing entry first.', 'select_entry': 'Please select a file or folder in the active pane first.', 'moved': 'Moved: ', 'copied': 'Copied: ', 'transfer_error': 'Transfer error: ', 'about_version': f'LunaCommander {APP_VERSION} – Qt6', 'about_help': 'Help'}, 'fr': {'extract_here': 'Extraire ici', 'extract_to': 'Extraire dans un dossier…', 'installed': 'Programmes installés et gestion des fichiers', 'text_files': 'Fichiers texte', 'rar_support': 'Prise en charge RAR', 'delete_title': 'Supprimer', 'delete_confirm': 'Voulez-vous vraiment supprimer {name}\xa0?', 'no': 'Non', 'yes': 'Oui', 'deleting': 'Suppression\xa0: ', 'done': 'Terminé\xa0: ', 'error': 'Erreur\xa0: ', 'deleted': 'Supprimé\xa0: ', 'delete_error': 'Erreur de suppression\xa0: ', 'size_bytes': 'Taille\xa0: {size:,} octets', 'path': 'Chemin\xa0: {path}', 'same_source': 'La source et la destination sont identiques.', 'server_copy_unavailable': 'La copie de serveur à serveur n’est pas disponible.', 'archive_local_only': 'La gestion des archives est uniquement disponible pour les fichiers locaux.', 'archive_exists': 'L’archive existe', 'archive_replace': 'Cette archive existe déjà. La remplacer\xa0?', 'pack_error': 'Erreur de création d’archive', 'extract_error': 'Erreur d’extraction', 'open_archive_error': 'Ouvrir un fichier dans l’archive', 'search_prompt': 'Le nom contient\xa0:', 'remote_search_unavailable': 'La recherche sur les serveurs distants n’est pas encore disponible.', 'search_results': 'Résultats de recherche', 'no_matches': 'Aucun résultat.', 'search_error': 'Erreur de recherche', 'connection_error': 'Erreur de connexion', 'generic_error': 'Erreur', 'folder_name': 'Nom du dossier\xa0:', 'file_name': 'Nom du fichier\xa0:', 'new_name': 'Nouveau nom\xa0:', 'target_folder': 'Choisir le dossier de destination', 'unsafe_archive': 'Chemin d’archive non sûr bloqué.', 'unsupported_archive': 'Ce format d’archive n’est pas pris en charge.', 'archive_missing_tool': 'Utilitaire d’archive manquant. Sous Debian\xa0: sudo apt install 7zip unar unrar-free.', 'archive_created': 'Archive créée\xa0: ', 'extracted': 'Extrait\xa0: ', 'delete_archive_self': 'Impossible de supprimer l’archive elle-même ici.', 'delete_confirm_title': 'Supprimer', 'source_target_same': 'La source et la destination sont identiques.', 'target_exists': 'La destination existe déjà', 'target_exists_question': '«\xa0{name}\xa0» existe déjà à destination. Que faire\xa0?', 'merge': 'Fusionner', 'replace': 'Remplacer', 'skip': 'Ignorer', 'cancel': 'Annuler', 'already_in_archive': 'Cette entrée existe déjà dans l’archive. Supprimez-la ou choisissez un autre nom.', 'remote_to_archive': 'La copie directe de FTP/SFTP vers une archive n’est pas prise en charge.', 'archive_duplicate': 'Cette entrée existe déjà dans l’archive. Choisissez un autre nom ou supprimez l’entrée existante.', 'select_entry': 'Veuillez d’abord sélectionner un fichier ou un dossier dans le panneau actif.', 'moved': 'Déplacé\xa0: ', 'copied': 'Copié\xa0: ', 'transfer_error': 'Erreur de transfert\xa0: ', 'about_version': f'LunaCommander {APP_VERSION} – Qt6', 'about_help': 'Aide'}, 'it': {'extract_here': 'Estrai qui', 'extract_to': 'Estrai in una cartella…', 'installed': 'Programmi installati e gestione file', 'text_files': 'File di testo', 'rar_support': 'Supporto RAR', 'delete_title': 'Elimina', 'delete_confirm': 'Eliminare davvero {name}?', 'no': 'No', 'yes': 'Sì', 'deleting': 'Eliminazione: ', 'done': 'Completato: ', 'error': 'Errore: ', 'deleted': 'Eliminato: ', 'delete_error': 'Errore di eliminazione: ', 'size_bytes': 'Dimensione: {size:,} byte', 'path': 'Percorso: {path}', 'same_source': 'Origine e destinazione sono identiche.', 'server_copy_unavailable': 'La copia da server a server non è disponibile.', 'archive_local_only': 'La gestione degli archivi è disponibile solo per i file locali.', 'archive_exists': 'Archivio esistente', 'archive_replace': 'L’archivio esiste già. Sostituirlo?', 'pack_error': 'Errore di creazione archivio', 'extract_error': 'Errore di estrazione', 'open_archive_error': 'Apri file nell’archivio', 'search_prompt': 'Il nome contiene:', 'remote_search_unavailable': 'La ricerca sui server remoti non è ancora disponibile.', 'search_results': 'Risultati della ricerca', 'no_matches': 'Nessun risultato.', 'search_error': 'Errore di ricerca', 'connection_error': 'Errore di connessione', 'generic_error': 'Errore', 'folder_name': 'Nome cartella:', 'file_name': 'Nome file:', 'new_name': 'Nuovo nome:', 'target_folder': 'Seleziona cartella di destinazione', 'unsafe_archive': 'Percorso archivio non sicuro bloccato.', 'unsupported_archive': 'Questo formato di archivio non è supportato.', 'archive_missing_tool': 'Programma per archivi mancante. Su Debian: sudo apt install 7zip unar unrar-free.', 'archive_created': 'Archivio creato: ', 'extracted': 'Estratto: ', 'delete_archive_self': 'Non è possibile eliminare qui l’archivio stesso.', 'delete_confirm_title': 'Elimina', 'source_target_same': 'Origine e destinazione sono identiche.', 'target_exists': 'La destinazione esiste già', 'target_exists_question': '“{name}” esiste già nella destinazione. Cosa fare?', 'merge': 'Unisci', 'replace': 'Sostituisci', 'skip': 'Ignora', 'cancel': 'Annulla', 'already_in_archive': 'Questa voce è già presente nell’archivio. Rimuovila o scegli un altro nome.', 'remote_to_archive': 'La copia diretta da FTP/SFTP in un archivio non è supportata.', 'archive_duplicate': 'Questa voce è già presente nell’archivio. Scegli un altro nome o rimuovi quella esistente.', 'select_entry': 'Seleziona prima un file o una cartella nel pannello attivo.', 'moved': 'Spostato: ', 'copied': 'Copiato: ', 'transfer_error': 'Errore di trasferimento: ', 'about_version': f'LunaCommander {APP_VERSION} – Qt6', 'about_help': 'Aiuto'}, 'nl': {'extract_here': 'Hier uitpakken', 'extract_to': 'Uitpakken naar map…', 'installed': 'Geïnstalleerde programma’s en bestandsbeheer', 'text_files': 'Tekstbestanden', 'rar_support': 'RAR-ondersteuning', 'delete_title': 'Verwijderen', 'delete_confirm': '{name} echt verwijderen?', 'no': 'Nee', 'yes': 'Ja', 'deleting': 'Verwijderen: ', 'done': 'Voltooid: ', 'error': 'Fout: ', 'deleted': 'Verwijderd: ', 'delete_error': 'Verwijderfout: ', 'size_bytes': 'Grootte: {size:,} bytes', 'path': 'Pad: {path}', 'same_source': 'Bron en bestemming zijn hetzelfde.', 'server_copy_unavailable': 'Kopiëren van server naar server is niet beschikbaar.', 'archive_local_only': 'Archiefbeheer is alleen beschikbaar voor lokale bestanden.', 'archive_exists': 'Archief bestaat', 'archive_replace': 'Het archief bestaat al. Vervangen?', 'pack_error': 'Fout bij archief maken', 'extract_error': 'Uitpakfout', 'open_archive_error': 'Bestand in archief openen', 'search_prompt': 'Bestandsnaam bevat:', 'remote_search_unavailable': 'Zoeken op externe servers is nog niet beschikbaar.', 'search_results': 'Zoekresultaten', 'no_matches': 'Geen resultaten.', 'search_error': 'Zoekfout', 'connection_error': 'Verbindingsfout', 'generic_error': 'Fout', 'folder_name': 'Mapnaam:', 'file_name': 'Bestandsnaam:', 'new_name': 'Nieuwe naam:', 'target_folder': 'Doelmap selecteren', 'unsafe_archive': 'Onveilig archiefpad is geblokkeerd.', 'unsupported_archive': 'Dit archiefformaat wordt niet ondersteund.', 'archive_missing_tool': 'Archiefprogramma ontbreekt. Installeer op Debian: sudo apt install 7zip unar unrar-free.', 'archive_created': 'Archief gemaakt: ', 'extracted': 'Uitgepakt: ', 'delete_archive_self': 'Het archief zelf kan hier niet worden verwijderd.', 'delete_confirm_title': 'Verwijderen', 'source_target_same': 'Bron en bestemming zijn hetzelfde.', 'target_exists': 'Bestemming bestaat al', 'target_exists_question': '“{name}” bestaat al op de bestemming. Wat moet er gebeuren?', 'merge': 'Samenvoegen', 'replace': 'Vervangen', 'skip': 'Overslaan', 'cancel': 'Annuleren', 'already_in_archive': 'Dit item staat al in het archief. Verwijder het eerst of kies een andere naam.', 'remote_to_archive': 'Rechtstreeks kopiëren van FTP/SFTP naar een archief wordt niet ondersteund.', 'archive_duplicate': 'Dit item staat al in het archief. Kies een andere naam of verwijder het bestaande item.', 'select_entry': 'Selecteer eerst een bestand of map in het actieve deelvenster.', 'moved': 'Verplaatst: ', 'copied': 'Gekopieerd: ', 'transfer_error': 'Overdrachtsfout: ', 'about_version': f'LunaCommander {APP_VERSION} – Qt6', 'about_help': 'Help'}}.items():
    TRANSLATIONS[_lang].update(_entries)


# Duplicate-handling and rename-conflict prompts.
for _lang, _entries in {
    'de': {'remember_conflict':'Für alle weiteren Konflikte diese Aktion übernehmen','rename_exists':'„{name}“ ist in diesem Ordner bereits vorhanden. Bitte einen anderen Namen wählen.'},
    'en': {'remember_conflict':'Apply this action to all further conflicts','rename_exists':'“{name}” already exists in this folder. Please choose a different name.'},
    'fr': {'remember_conflict':'Appliquer cette action à tous les conflits suivants','rename_exists':'« {name} » existe déjà dans ce dossier. Choisissez un autre nom.'},
    'it': {'remember_conflict':'Applica questa azione a tutti i conflitti successivi','rename_exists':'“{name}” esiste già in questa cartella. Scegli un altro nome.'},
    'nl': {'remember_conflict':'Deze actie toepassen op alle volgende conflicten','rename_exists':'“{name}” bestaat al in deze map. Kies een andere naam.'},
}.items():
    TRANSLATIONS[_lang].update(_entries)


SEARCH_TRANSLATIONS = {
'de': {'search_title':'Suchen – LunaCommander','search_subtitle':'Dateien und Ordner schnell finden – mit praktischen Filtern.','search_path':'Suchpfad:','browse':'Durchsuchen …','search_term':'Suchbegriff:','search_placeholder':'Datei- oder Ordnername …','search_case':'Groß-/Kleinschreibung beachten','search_whole':'Nur ganze Wörter','search_recursive':'In Unterordnern suchen','search_hidden':'Versteckte Dateien und Ordner einbeziehen','search_tab_general':'Allgemein','search_tab_types':'Dateityp','search_tab_size':'Größe','search_filetypes':'Dateimuster:','search_min_size':'Mindestgröße:','search_max_size':'Höchstgröße:','search_size_note':'0 bedeutet keine Begrenzung. Größenfilter gelten für Dateien.','search_presets':'Vorgaben …','search_preset_documents':'Dokumente','search_preset_images':'Bilder','search_preset_archives':'Archive','search_run':'Suchen','search_invalid_path':'Der Suchpfad ist kein gültiger Ordner.','search_size_invalid':'Die Mindestgröße darf nicht größer als die Höchstgröße sein.','search_open_folder':'Ordner öffnen','search_copy_path':'Pfad kopieren'},
'en': {'search_title':'Search – LunaCommander','search_subtitle':'Find files and folders quickly with practical filters.','search_path':'Search path:','browse':'Browse …','search_term':'Search for:','search_placeholder':'File or folder name …','search_case':'Match case','search_whole':'Whole words only','search_recursive':'Search subfolders','search_hidden':'Include hidden files and folders','search_tab_general':'General','search_tab_types':'File type','search_tab_size':'Size','search_filetypes':'File patterns:','search_min_size':'Minimum size:','search_max_size':'Maximum size:','search_size_note':'0 means no limit. Size filters apply to files.','search_presets':'Presets …','search_preset_documents':'Documents','search_preset_images':'Images','search_preset_archives':'Archives','search_run':'Search','search_invalid_path':'The search path is not a valid folder.','search_size_invalid':'Minimum size cannot exceed maximum size.','search_open_folder':'Open folder','search_copy_path':'Copy path'},
'fr': {'search_title':'Rechercher – LunaCommander','search_subtitle':'Retrouvez rapidement des fichiers et dossiers grâce aux filtres.','search_path':'Dossier :','browse':'Parcourir …','search_term':'Recherche :','search_placeholder':'Nom du fichier ou dossier …','search_case':'Respecter la casse','search_whole':'Mots entiers uniquement','search_recursive':'Rechercher dans les sous-dossiers','search_hidden':'Inclure les fichiers et dossiers cachés','search_tab_general':'Général','search_tab_types':'Type de fichier','search_tab_size':'Taille','search_filetypes':'Motifs :','search_min_size':'Taille minimale :','search_max_size':'Taille maximale :','search_size_note':'0 signifie aucune limite. Le filtre s’applique aux fichiers.','search_presets':'Préréglages …','search_preset_documents':'Documents','search_preset_images':'Images','search_preset_archives':'Archives','search_run':'Rechercher','search_invalid_path':'Le dossier indiqué est invalide.','search_size_invalid':'La taille minimale dépasse la taille maximale.','search_open_folder':'Ouvrir le dossier','search_copy_path':'Copier le chemin'},
'it': {'search_title':'Cerca – LunaCommander','search_subtitle':'Trova rapidamente file e cartelle con filtri pratici.','search_path':'Percorso:','browse':'Sfoglia …','search_term':'Cerca:','search_placeholder':'Nome file o cartella …','search_case':'Distingui maiuscole/minuscole','search_whole':'Solo parole intere','search_recursive':'Cerca nelle sottocartelle','search_hidden':'Includi file e cartelle nascosti','search_tab_general':'Generale','search_tab_types':'Tipo file','search_tab_size':'Dimensione','search_filetypes':'Modelli file:','search_min_size':'Dimensione minima:','search_max_size':'Dimensione massima:','search_size_note':'0 significa nessun limite. Il filtro vale per i file.','search_presets':'Preimpostazioni …','search_preset_documents':'Documenti','search_preset_images':'Immagini','search_preset_archives':'Archivi','search_run':'Cerca','search_invalid_path':'Il percorso non è una cartella valida.','search_size_invalid':'La dimensione minima supera quella massima.','search_open_folder':'Apri cartella','search_copy_path':'Copia percorso'},
'nl': {'search_title':'Zoeken – LunaCommander','search_subtitle':'Vind snel bestanden en mappen met handige filters.','search_path':'Zoekpad:','browse':'Bladeren …','search_term':'Zoeken naar:','search_placeholder':'Bestands- of mapnaam …','search_case':'Hoofdlettergevoelig','search_whole':'Alleen hele woorden','search_recursive':'Zoeken in submappen','search_hidden':'Verborgen bestanden en mappen opnemen','search_tab_general':'Algemeen','search_tab_types':'Bestandstype','search_tab_size':'Grootte','search_filetypes':'Bestandspatronen:','search_min_size':'Minimumgrootte:','search_max_size':'Maximumgrootte:','search_size_note':'0 betekent geen limiet. Groottefilter geldt voor bestanden.','search_presets':'Voorinstellingen …','search_preset_documents':'Documenten','search_preset_images':'Afbeeldingen','search_preset_archives':'Archieven','search_run':'Zoeken','search_invalid_path':'Het zoekpad is geen geldige map.','search_size_invalid':'Minimumgrootte mag niet groter zijn dan maximumgrootte.','search_open_folder':'Map openen','search_copy_path':'Pad kopiëren'}
}
for _lang, _entries in SEARCH_TRANSLATIONS.items():
    TRANSLATIONS[_lang].update(_entries)
for _lang, _entries in {'de': {'file_properties_title': 'Dateieigenschaften', 'properties_general_tab': 'Allgemein', 'properties_permissions_tab': 'Berechtigungen', 'properties_type': 'Typ:', 'properties_size': 'Dateigröße:', 'properties_modified': 'Geändert:', 'properties_created': 'Metadaten geändert:', 'properties_owner': 'Besitzer:', 'properties_group': 'Gruppe:', 'properties_current_owner': 'Aktueller Besitzer:', 'properties_current_group': 'Aktuelle Gruppe:', 'properties_change_owner': 'Besitzer ändern zu:', 'properties_change_group': 'Gruppe ändern zu:', 'properties_owner_hint': 'Leer lassen = unverändert', 'properties_group_hint': 'Leer lassen = unverändert', 'properties_read': 'Lesen', 'properties_write': 'Schreiben', 'properties_execute': 'Ausführen', 'properties_owner_permissions': 'Besitzer', 'properties_group_permissions': 'Gruppe', 'properties_other_permissions': 'Andere', 'properties_octal': 'Oktalberechtigung:', 'properties_apply_recursive': 'Auf alle Dateien und Unterordner anwenden', 'properties_permissions_note': 'Hinweis: Besitzer- und Gruppenwechsel benötigen entsprechende Systemrechte. Nicht zugängliche Einträge werden als Fehler gezählt.', 'properties_apply': 'Übernehmen', 'properties_apply_running': 'Berechtigungen werden angewendet …', 'properties_apply_done': 'Geändert: {changed} · Fehler: {errors}', 'properties_apply_error': 'Fehler beim Ändern der Berechtigungen', 'properties_permission_tooltip': '{group}: {permission}', 'properties_disk_size': 'Belegter Speicherplatz:', 'symbolic_link': 'Symbolische Verknüpfung', 'link_target': 'Verknüpfungsziel:', 'link_resolved_target': 'Aufgelöster Zielpfad:', 'link_target_status': 'Zielstatus:', 'link_target_type': 'Zieltyp:', 'link_target_exists': 'Vorhanden', 'link_target_missing': 'Nicht vorhanden (defekte Verknüpfung)', 'link_target_unknown': 'Unbekannt', 'link_target_unreadable': 'Ziel konnte nicht gelesen werden'}, 'en': {'file_properties_title': 'File properties', 'properties_general_tab': 'General', 'properties_permissions_tab': 'Permissions', 'properties_type': 'Type:', 'properties_size': 'File size:', 'properties_modified': 'Modified:', 'properties_created': 'Metadata changed:', 'properties_owner': 'Owner:', 'properties_group': 'Group:', 'properties_current_owner': 'Current owner:', 'properties_current_group': 'Current group:', 'properties_change_owner': 'Change owner to:', 'properties_change_group': 'Change group to:', 'properties_owner_hint': 'Leave blank to keep unchanged', 'properties_group_hint': 'Leave blank to keep unchanged', 'properties_read': 'Read', 'properties_write': 'Write', 'properties_execute': 'Execute', 'properties_owner_permissions': 'Owner', 'properties_group_permissions': 'Group', 'properties_other_permissions': 'Others', 'properties_octal': 'Octal permissions:', 'properties_apply_recursive': 'Apply to all files and subfolders', 'properties_permissions_note': 'Note: changing owner or group requires appropriate system privileges. Inaccessible entries are counted as errors.', 'properties_apply': 'Apply', 'properties_apply_running': 'Applying permissions …', 'properties_apply_done': 'Changed: {changed} · Errors: {errors}', 'properties_apply_error': 'Could not change permissions', 'properties_permission_tooltip': '{group}: {permission}', 'properties_disk_size': 'Space used on disk:', 'symbolic_link': 'Symbolic link', 'link_target': 'Link target:', 'link_resolved_target': 'Resolved target path:', 'link_target_status': 'Target status:', 'link_target_type': 'Target type:', 'link_target_exists': 'Available', 'link_target_missing': 'Missing (broken link)', 'link_target_unknown': 'Unknown', 'link_target_unreadable': 'Could not read target'}, 'fr': {'file_properties_title': 'Propriétés du fichier', 'properties_general_tab': 'Général', 'properties_permissions_tab': 'Autorisations', 'properties_type': 'Type :', 'properties_size': 'Taille du fichier :', 'properties_modified': 'Modifié :', 'properties_created': 'Métadonnées modifiées :', 'properties_owner': 'Propriétaire :', 'properties_group': 'Groupe :', 'properties_current_owner': 'Propriétaire actuel :', 'properties_current_group': 'Groupe actuel :', 'properties_change_owner': 'Changer le propriétaire :', 'properties_change_group': 'Changer le groupe :', 'properties_owner_hint': 'Laisser vide pour conserver', 'properties_group_hint': 'Laisser vide pour conserver', 'properties_read': 'Lecture', 'properties_write': 'Écriture', 'properties_execute': 'Exécution', 'properties_owner_permissions': 'Propriétaire', 'properties_group_permissions': 'Groupe', 'properties_other_permissions': 'Autres', 'properties_octal': 'Permissions octales :', 'properties_apply_recursive': 'Appliquer à tous les fichiers et sous-dossiers', 'properties_permissions_note': 'La modification du propriétaire ou du groupe nécessite les droits système appropriés. Les éléments inaccessibles sont comptés comme erreurs.', 'properties_apply': 'Appliquer', 'properties_apply_running': 'Application des autorisations …', 'properties_apply_done': 'Modifiés : {changed} · Erreurs : {errors}', 'properties_apply_error': 'Impossible de modifier les autorisations', 'properties_permission_tooltip': '{group} : {permission}', 'properties_disk_size': 'Espace disque utilisé :', 'symbolic_link': 'Lien symbolique', 'link_target': 'Cible du lien :', 'link_resolved_target': 'Chemin de cible résolu :', 'link_target_status': 'État de la cible :', 'link_target_type': 'Type de cible :', 'link_target_exists': 'Disponible', 'link_target_missing': 'Introuvable (lien cassé)', 'link_target_unknown': 'Inconnu', 'link_target_unreadable': 'Impossible de lire la cible'}, 'it': {'file_properties_title': 'Proprietà file', 'properties_general_tab': 'Generale', 'properties_permissions_tab': 'Permessi', 'properties_type': 'Tipo:', 'properties_size': 'Dimensione file:', 'properties_modified': 'Modificato:', 'properties_created': 'Metadati modificati:', 'properties_owner': 'Proprietario:', 'properties_group': 'Gruppo:', 'properties_current_owner': 'Proprietario attuale:', 'properties_current_group': 'Gruppo attuale:', 'properties_change_owner': 'Cambia proprietario in:', 'properties_change_group': 'Cambia gruppo in:', 'properties_owner_hint': 'Lascia vuoto per non modificare', 'properties_group_hint': 'Lascia vuoto per non modificare', 'properties_read': 'Lettura', 'properties_write': 'Scrittura', 'properties_execute': 'Esecuzione', 'properties_owner_permissions': 'Proprietario', 'properties_group_permissions': 'Gruppo', 'properties_other_permissions': 'Altri', 'properties_octal': 'Permessi ottali:', 'properties_apply_recursive': 'Applica a tutti i file e le sottocartelle', 'properties_permissions_note': 'La modifica del proprietario o del gruppo richiede i privilegi di sistema appropriati. Gli elementi non accessibili vengono conteggiati come errori.', 'properties_apply': 'Applica', 'properties_apply_running': 'Applicazione dei permessi …', 'properties_apply_done': 'Modificati: {changed} · Errori: {errors}', 'properties_apply_error': 'Impossibile modificare i permessi', 'properties_permission_tooltip': '{group}: {permission}', 'properties_disk_size': 'Spazio occupato su disco:', 'symbolic_link': 'Collegamento simbolico', 'link_target': 'Destinazione del collegamento:', 'link_resolved_target': 'Percorso di destinazione risolto:', 'link_target_status': 'Stato destinazione:', 'link_target_type': 'Tipo destinazione:', 'link_target_exists': 'Disponibile', 'link_target_missing': 'Non disponibile (collegamento interrotto)', 'link_target_unknown': 'Sconosciuto', 'link_target_unreadable': 'Impossibile leggere la destinazione'}, 'nl': {'file_properties_title': 'Bestandseigenschappen', 'properties_general_tab': 'Algemeen', 'properties_permissions_tab': 'Machtigingen', 'properties_type': 'Type:', 'properties_size': 'Bestandsgrootte:', 'properties_modified': 'Gewijzigd:', 'properties_created': 'Metadata gewijzigd:', 'properties_owner': 'Eigenaar:', 'properties_group': 'Groep:', 'properties_current_owner': 'Huidige eigenaar:', 'properties_current_group': 'Huidige groep:', 'properties_change_owner': 'Eigenaar wijzigen in:', 'properties_change_group': 'Groep wijzigen in:', 'properties_owner_hint': 'Leeg laten om niet te wijzigen', 'properties_group_hint': 'Leeg laten om niet te wijzigen', 'properties_read': 'Lezen', 'properties_write': 'Schrijven', 'properties_execute': 'Uitvoeren', 'properties_owner_permissions': 'Eigenaar', 'properties_group_permissions': 'Groep', 'properties_other_permissions': 'Anderen', 'properties_octal': 'Octale machtigingen:', 'properties_apply_recursive': 'Toepassen op alle bestanden en submappen', 'properties_permissions_note': 'Voor het wijzigen van eigenaar of groep zijn de juiste systeemrechten nodig. Niet-toegankelijke items tellen als fouten.', 'properties_apply': 'Toepassen', 'properties_apply_running': 'Machtigingen toepassen …', 'properties_apply_done': 'Gewijzigd: {changed} · Fouten: {errors}', 'properties_apply_error': 'Machtigingen konden niet worden gewijzigd', 'properties_permission_tooltip': '{group}: {permission}', 'properties_disk_size': 'Gebruikte schijfruimte:', 'symbolic_link': 'Symbolische koppeling', 'link_target': 'Doel van koppeling:', 'link_resolved_target': 'Opgelost doelpad:', 'link_target_status': 'Doelstatus:', 'link_target_type': 'Doeltype:', 'link_target_exists': 'Beschikbaar', 'link_target_missing': 'Ontbreekt (gebroken koppeling)', 'link_target_unknown': 'Onbekend', 'link_target_unreadable': 'Doel kon niet worden gelezen'}}.items():
    TRANSLATIONS[_lang].update(_entries)
for _lang, _entries in {'de': {'folder_properties_title': 'Ordnereigenschaften', 'folder_properties_scanning': 'Ordnerinhalt wird analysiert …', 'folder_properties_contents': 'Inhalt dieses Ordners', 'folder_properties_summary': 'Direkt enthalten: {direct_dirs} Ordner und {direct_files} Dateien\nGesamt einschließlich Unterordner: {total_dirs} Unterordner und {total_files} Dateien\nGesamtgröße: {total_size}', 'folder_properties_error': 'Ordner konnte nicht vollständig gelesen werden: {error}', 'folder_properties_failed': 'Analyse fehlgeschlagen', 'folder_properties_done': 'Analyse abgeschlossen · Lesefehler: {errors}', 'folder_properties_empty': 'Dieser Ordner ist leer.', 'close': 'Schließen'}, 'en': {'folder_properties_title': 'Folder properties', 'folder_properties_scanning': 'Analyzing folder contents …', 'folder_properties_contents': 'Contents of this folder', 'folder_properties_summary': 'Directly contains: {direct_dirs} folders and {direct_files} files\nIncluding subfolders: {total_dirs} folders and {total_files} files\nTotal size: {total_size}', 'folder_properties_error': 'Could not read folder completely: {error}', 'folder_properties_failed': 'Analysis failed', 'folder_properties_done': 'Analysis complete · Read errors: {errors}', 'folder_properties_empty': 'This folder is empty.', 'close': 'Close'}, 'fr': {'folder_properties_title': 'Propriétés du dossier', 'folder_properties_scanning': 'Analyse du contenu du dossier …', 'folder_properties_contents': 'Contenu de ce dossier', 'folder_properties_summary': 'Contenu direct : {direct_dirs} dossiers et {direct_files} fichiers\nAvec les sous-dossiers : {total_dirs} dossiers et {total_files} fichiers\nTaille totale : {total_size}', 'folder_properties_error': 'Lecture incomplète du dossier : {error}', 'folder_properties_failed': 'Échec de l’analyse', 'folder_properties_done': 'Analyse terminée · Erreurs de lecture : {errors}', 'folder_properties_empty': 'Ce dossier est vide.', 'close': 'Fermer'}, 'it': {'folder_properties_title': 'Proprietà cartella', 'folder_properties_scanning': 'Analisi del contenuto della cartella …', 'folder_properties_contents': 'Contenuto di questa cartella', 'folder_properties_summary': 'Contenuto diretto: {direct_dirs} cartelle e {direct_files} file\nIncluse le sottocartelle: {total_dirs} cartelle e {total_files} file\nDimensione totale: {total_size}', 'folder_properties_error': 'Impossibile leggere completamente la cartella: {error}', 'folder_properties_failed': 'Analisi non riuscita', 'folder_properties_done': 'Analisi completata · Errori di lettura: {errors}', 'folder_properties_empty': 'Questa cartella è vuota.', 'close': 'Chiudi'}, 'nl': {'folder_properties_title': 'Mapeigenschappen', 'folder_properties_scanning': 'Mapinhoud analyseren …', 'folder_properties_contents': 'Inhoud van deze map', 'folder_properties_summary': 'Direct aanwezig: {direct_dirs} mappen en {direct_files} bestanden\nInclusief submappen: {total_dirs} mappen en {total_files} bestanden\nTotale grootte: {total_size}', 'folder_properties_error': 'Map kon niet volledig worden gelezen: {error}', 'folder_properties_failed': 'Analyse mislukt', 'folder_properties_done': 'Analyse voltooid · Leesfouten: {errors}', 'folder_properties_empty': 'Deze map is leeg.', 'close': 'Sluiten'}}.items():
    TRANSLATIONS[_lang].update(_entries)
    TRANSLATIONS[_lang]['folder_properties_summary'] += '\n' + {'de': 'Belegter Speicherplatz: {allocated_size}', 'en': 'Space used on disk: {allocated_size}', 'fr': 'Espace disque utilisé : {allocated_size}', 'it': 'Spazio occupato su disco: {allocated_size}', 'nl': 'Gebruikte schijfruimte: {allocated_size}'}[_lang]

for _lang, _entries in {'de': {'search_running': 'Suche läuft …', 'search_stopping': 'Suche wird abgebrochen …', 'search_cancelled': 'Suche abgebrochen', 'search_complete': 'Suche abgeschlossen', 'search_stop': 'Abbrechen'}, 'en': {'search_running': 'Searching …', 'search_stopping': 'Stopping search …', 'search_cancelled': 'Search cancelled', 'search_complete': 'Search complete', 'search_stop': 'Stop'}, 'fr': {'search_running': 'Recherche en cours …', 'search_stopping': 'Arrêt de la recherche …', 'search_cancelled': 'Recherche annulée', 'search_complete': 'Recherche terminée', 'search_stop': 'Arrêter'}, 'it': {'search_running': 'Ricerca in corso …', 'search_stopping': 'Interruzione della ricerca …', 'search_cancelled': 'Ricerca annullata', 'search_complete': 'Ricerca completata', 'search_stop': 'Interrompi'}, 'nl': {'search_running': 'Zoeken …', 'search_stopping': 'Zoeken stoppen …', 'search_cancelled': 'Zoeken geannuleerd', 'search_complete': 'Zoeken voltooid', 'search_stop': 'Stoppen'}}.items():
    TRANSLATIONS[_lang].update(_entries)

for _lang, _entries in {'de': {'archive_label': 'Archiv', 'insert': 'Einfügen', 'archive_duplicate': 'Dieser Eintrag ist bereits im Archiv vorhanden. Bitte entferne ihn zuerst oder wähle einen anderen Namen.', 'remote_to_archive': 'Kopieren von FTP/SFTP direkt in ein Archiv wird derzeit nicht unterstützt.', 'select_entry': 'Bitte zuerst eine Datei oder einen Ordner im aktiven Fenster markieren.', 'archive_entries': 'Einträge', 'connected': 'verbunden', 'archive_created': 'Archiv erstellt: ', 'extracted': 'Entpackt: ', 'moved': 'Verschoben: ', 'copied': 'Kopiert: '}, 'en': {'archive_label': 'Archive', 'insert': 'Paste', 'archive_duplicate': 'This entry already exists in the archive. Remove it first or choose another name.', 'remote_to_archive': 'Copying directly from FTP/SFTP into an archive is not supported yet.', 'select_entry': 'Please select a file or folder in the active pane first.', 'archive_entries': 'entries', 'connected': 'connected', 'archive_created': 'Archive created: ', 'extracted': 'Extracted: ', 'moved': 'Moved: ', 'copied': 'Copied: '}, 'fr': {'archive_label': 'Archive', 'insert': 'Coller', 'archive_duplicate': 'Cette entrée existe déjà dans l’archive. Supprimez-la ou choisissez un autre nom.', 'remote_to_archive': 'La copie directe de FTP/SFTP vers une archive n’est pas prise en charge.', 'select_entry': 'Veuillez d’abord sélectionner un fichier ou un dossier dans le panneau actif.', 'archive_entries': 'entrées', 'connected': 'connecté', 'archive_created': 'Archive créée\xa0: ', 'extracted': 'Extrait\xa0: ', 'moved': 'Déplacé\xa0: ', 'copied': 'Copié\xa0: '}, 'it': {'archive_label': 'Archivio', 'insert': 'Incolla', 'archive_duplicate': 'Questa voce è già presente nell’archivio. Rimuovila o scegli un altro nome.', 'remote_to_archive': 'La copia diretta da FTP/SFTP in un archivio non è supportata.', 'select_entry': 'Seleziona prima un file o una cartella nel pannello attivo.', 'archive_entries': 'elementi', 'connected': 'connesso', 'archive_created': 'Archivio creato: ', 'extracted': 'Estratto: ', 'moved': 'Spostato: ', 'copied': 'Copiato: '}, 'nl': {'archive_label': 'Archief', 'insert': 'Plakken', 'archive_duplicate': 'Dit item staat al in het archief. Verwijder het eerst of kies een andere naam.', 'remote_to_archive': 'Rechtstreeks kopiëren van FTP/SFTP naar een archief wordt niet ondersteund.', 'select_entry': 'Selecteer eerst een bestand of map in het actieve deelvenster.', 'archive_entries': 'items', 'connected': 'verbonden', 'archive_created': 'Archief gemaakt: ', 'extracted': 'Uitgepakt: ', 'moved': 'Verplaatst: ', 'copied': 'Gekopieerd: '}}.items():
    TRANSLATIONS[_lang].update(_entries)

def folder_sort_key(row):
    n,d,_=row
    if n=='..': return (0,n.casefold())
    if d and not n.startswith('.'): return (1,n.casefold())
    if d: return (2,n.casefold())
    return (3,n.casefold())

class _LockedFTPClient:
    """Serialize commands on one FTP control connection."""
    def __init__(self, client, lock):
        self._client = client
        self._lock = lock

    def __getattr__(self, name):
        value = getattr(self._client, name)
        if not callable(value):
            return value
        def locked_call(*args, **kwargs):
            with self._lock:
                return value(*args, **kwargs)
        return locked_call


class Remote:
    def __init__(self, proto, host, port, user, password):
        self.proto=proto
        self.lock = threading.RLock()
        self._ftp_config = (host, int(port), user, password) if proto in ('FTP','FTPS') else None
        if proto in ('FTP','FTPS'):
            self._connect_ftp()
        else:
            import paramiko
            self.ssh=paramiko.SSHClient(); self.ssh.load_system_host_keys(); self.ssh.set_missing_host_key_policy(paramiko.AutoAddPolicy())
            self.ssh.connect(hostname=host,port=port,username=user,password=password,timeout=20); self.client=self.ssh.open_sftp()

    def _connect_ftp(self):
        host, port, user, password = self._ftp_config
        cls=ftplib.FTP_TLS if self.proto=='FTPS' else ftplib.FTP
        raw=cls()
        raw.connect(host,port,timeout=20)
        raw.login(user,password)
        if self.proto=='FTPS':
            raw.prot_p()
        self._raw_client=raw
        self.client=_LockedFTPClient(raw,self.lock)

    def _reconnect_ftp(self):
        """Replace a stale FTP control connection while keeping the Remote object."""
        with self.lock:
            old=getattr(self,'_raw_client',None)
            if old is not None:
                try: old.close()
                except Exception: pass
            self._connect_ftp()

    def _ftp_list_once(self,path):
        rows=[]
        # Kompatible Variante: erst in das Zielverzeichnis wechseln und MLSD
        # ohne Pfadangabe ausführen. Viele FTP-Server erwarten genau dieses
        # Verhalten und lehnen MLSD mit absolutem Pfad ab.
        old=self.client.pwd()
        try:
            self.client.cwd(path)
            try:
                for name,facts in self.client.mlsd():
                    if name not in ('.','..'):
                        rows.append((name,facts.get('type')=='dir',int(facts.get('size',0) or 0)))
            except Exception:
                # Fallback für Server ohne MLSD-Unterstützung.
                for name in self.client.nlst():
                    name=posixpath.basename(str(name).rstrip('/')) or str(name)
                    if name in ('.','..'):
                        continue
                    isdir=False
                    size=0
                    try:
                        self.client.cwd(name)
                        self.client.cwd('..')
                        isdir=True
                    except Exception:
                        try:
                            size=self.client.size(name) or 0
                        except Exception:
                            pass
                    rows.append((name,isdir,size))
        finally:
            try:
                self.client.cwd(old)
            except Exception:
                pass
        return rows

    def list(self,path):
        if self.proto=='SFTP':
            rows=[]
            for a in self.client.listdir_attr(path): rows.append((a.filename,stat.S_ISDIR(a.st_mode),a.st_size or 0))
            return sorted(rows,key=folder_sort_key)
        with self.lock:
            try:
                rows=self._ftp_list_once(path)
            except (OSError, EOFError, TimeoutError, ConnectionError, ftplib.error_proto, ftplib.error_temp):
                # FTP servers can expire the control channel after a period of use.
                # Reconnect transparently for the safe, read-only listing operation.
                self._reconnect_ftp()
                rows=self._ftp_list_once(path)
        return sorted(rows,key=folder_sort_key)

    def read_file(self,path):
        if self.proto=='SFTP':
            with self.client.open(path,'rb') as stream: return stream.read()
        data=io.BytesIO()
        self.client.retrbinary('RETR '+path,data.write)
        return data.getvalue()
    def write_file(self,path,data):
        if self.proto=='SFTP':
            with self.client.open(path,'wb') as stream: stream.write(data)
        else:
            self.client.storbinary('STOR '+path,io.BytesIO(data))
    def mkdir(self,path):
        if self.proto=='SFTP':self.client.mkdir(path)
        else:self.client.mkd(path)
    def rmdir(self,path):
        if self.proto=='SFTP':self.client.rmdir(path)
        else:self.client.rmd(path)
    def count_objects(self, path, is_dir=True):
        """Count a remote entry and all descendants without following links."""
        if self.proto in ('FTP', 'FTPS'):
            with self.lock:
                return self._count_objects_locked(path, is_dir)
        return self._count_objects_locked(path, is_dir)

    def _count_objects_locked(self, path, is_dir=True):
        count = 1
        if not is_dir:
            return count
        for name, is_child_dir, _size in self.list(path):
            if name in ('.', '..'):
                continue
            child = posixpath.join(path.rstrip('/'), name)
            count += self.count_objects(child, is_child_dir)
        return count
    def delete_tree(self, path, is_dir=True):
        """Delete a remote tree bottom-up for FTP, FTPS and SFTP."""
        if self.proto in ('FTP', 'FTPS'):
            with self.lock:
                return self._delete_tree_locked(path, is_dir)
        return self._delete_tree_locked(path, is_dir)

    def _delete_tree_locked(self, path, is_dir=True):
        if not is_dir:
            if self.proto == 'SFTP':
                self.client.remove(path)
            else:
                self.client.delete(path)
            return
        for name, is_child_dir, _size in self.list(path):
            if name in ('.', '..'):
                continue
            child = posixpath.join(path.rstrip('/'), name)
            self.delete_tree(child, is_child_dir)
        self.rmdir(path)
    def close(self):
        if self.proto in ('FTP','FTPS'):
            with self.lock:
                try: self._raw_client.quit()
                except Exception:
                    try: self._raw_client.close()
                    except Exception: pass
        else:
            try: self.client.close(); self.ssh.close()
            except Exception: pass


HELP_CONTENT = {'de': '<h1>LunaCommander – Hilfe</h1><p>Dieser Dateimanager zeigt zwei Verzeichnisse nebeneinander. So kannst du Dateien zwischen beiden Fenstern verwalten.</p>\n<h2>1. Die zwei Dateifenster</h2><ul><li>Links und rechts wird jeweils ein eigener Ordner angezeigt.</li><li>Klicke auf einen Ordner, um ihn zu öffnen. Mit „..“ gehst du eine Ebene zurück.</li><li>Über das Pfadfeld kannst du einen Pfad direkt eingeben. Die Schaltflächen daneben dienen zum Zurückgehen, eine Ebene nach oben und zum Home-Ordner.</li><li>Das aktive Fenster ist die Quelle für Dateiaktionen; das andere Fenster ist häufig das Ziel.</li></ul>\n<h2>2. Dateien und Ordner markieren</h2><ul><li>Einfacher Linksklick markiert einen Eintrag.</li><li><b>STRG + Linksklick</b>: einzelne Einträge zur Auswahl hinzufügen oder aus ihr entfernen.</li><li><b>SHIFT + Linksklick</b>: einen zusammenhängenden Bereich auswählen.</li><li>Mehrere markierte Einträge können gemeinsam über das Archiv-Menü gepackt werden. Beim Rechtsklick auf einen bereits markierten Eintrag bleibt die Auswahl erhalten.</li></ul>\n<h2>3. Dateien verwalten</h2><ul><li><b>Kopieren / Verschieben</b>: überträgt den ausgewählten Eintrag in das jeweils andere Dateifenster.</li><li><b>Ausschneiden, Kopieren, Einfügen</b>: verwendet die Zwischenablage innerhalb des Dateimanagers.</li><li><b>Neu</b>: erstellt eine Datei oder einen Ordner.</li><li><b>Umbenennen</b>: benennt den ausgewählten Eintrag um.</li><li><b>Löschen</b>: entfernt den ausgewählten Eintrag nach Rückfrage.</li><li><b>Eigenschaften</b>: zeigt Informationen zum ausgewählten Eintrag.</li><li><b>Suchen</b>: sucht im aktiven lokalen Ordner.</li></ul>\n<h2>4. Archive erstellen und entpacken</h2><ul><li>Über <b>Archiv → Packen</b> kannst du ZIP, RAR, 7z, TAR, TAR.GZ, TAR.XZ oder TAR.BZ2 erstellen.</li><li>Markiere vor dem Packen mehrere Dateien oder Ordner, um sie gemeinsam zu archivieren.</li><li>Zum Erstellen werden die externen Programme verwendet, deren Pfade unter <b>Einstellungen → Archivprogramme</b> hinterlegt sind.</li><li>TAR, TAR.GZ, TAR.XZ und TAR.BZ2 verwenden gemeinsam den Programmeintrag „TAR“.</li><li>Über „Hier entpacken“ oder „In Ordner entpacken“ kannst du unterstützte Archive extrahieren.</li><li>Ein unterstütztes Archiv kann durch Öffnen im Dateifenster durchsucht werden.</li></ul>\n<h2>5. FTP, FTPS und SFTP</h2><ul><li>Wähle FTP, FTPS oder SFTP in der oberen Leiste, um eine Serververbindung einzurichten.</li><li>Gib Serveradresse, Port und – falls erforderlich – Benutzername und Passwort ein.</li><li>Nach erfolgreicher Verbindung kannst du entfernte Dateien im aktiven Fenster durchsuchen und Dateien übertragen.</li><li>Mit „Trennen“ beendest du die Verbindung.</li></ul>\n<h2>6. Einstellungen</h2><ul><li><b>Sprache</b>: Deutsch, Englisch, Französisch, Italienisch oder Niederländisch.</li><li><b>Farbschema</b>: Dunkel oder Hell.</li><li><b>Öffnen</b>: Einfach- oder Doppelklick zum Öffnen von Dateien und Ordnern.</li><li><b>Schriftgröße</b>: Legt die Größe der Schrift in LunaCommander fest.</li><li><b>Datei-/Ordner-Icongröße</b>: Wähle die Größe der Icons in den beiden Dateifenstern. Die Symbolleiste oben bleibt unverändert.</li><li><b>Ordnerüberwachung</b>: Aktualisiert geöffnete Ordner automatisch, wenn Dateien oder Ordner hinzugefügt, gelöscht oder umbenannt werden.</li><li><b>Startordner</b>: Lege den Standardordner für jedes Fenster fest und stelle bei Bedarf die zuletzt verwendeten Ordner beim Start wieder her.</li><li><b>Archivprogramme</b>: Programme automatisch erkennen oder ihren Pfad auswählen. Beim Erstellen eines Archivs kannst du einen eigenen Archivnamen eingeben.</li></ul><h2>7. Funktionstasten</h2><ul><li><b>F1</b> Hilfe</li><li><b>F2</b> Menü</li><li><b>F3</b> Eigenen Textbetrachter (nur Lesen) öffnen</li><li><b>F4</b> Eigenen Texteditor öffnen</li><li><b>F5</b> In das andere Fenster kopieren</li><li><b>F6</b> In das andere Fenster verschieben</li><li><b>F7</b> Neuen Ordner erstellen</li><li><b>F8</b> Löschen</li><li><b>F9</b> Einstellungen</li><li><b>F10</b> LunaCommander beenden</li></ul>\n<p><i>Tipp:</i> Wenn eine Aktion nicht verfügbar ist, prüfe zuerst, ob im aktiven Dateifenster ein passender Eintrag ausgewählt ist.</p>', 'en': "<h1>LunaCommander – Help</h1><p>This file manager displays two folders side by side, making it easy to manage and transfer files between them.</p>\n<h2>1. The two file panes</h2><ul><li>The left and right panes each display a separate folder.</li><li>Open a folder by clicking it. Select “..” to go up one level.</li><li>Type a path directly into the path field. The nearby buttons navigate back, up one level, or to the home folder.</li><li>The active pane is the source for file operations; the other pane is commonly the destination.</li></ul>\n<h2>2. Selecting files and folders</h2><ul><li>A normal left-click selects an item.</li><li><b>CTRL + left-click</b>: add an individual item to the selection or remove it.</li><li><b>SHIFT + left-click</b>: select a continuous range.</li><li>Multiple selected items can be archived together. Right-clicking an already selected item keeps the current selection.</li></ul>\n<h2>3. Managing files</h2><ul><li><b>Copy / Move</b>: transfer the selected item to the other file pane.</li><li><b>Cut, Copy, Paste</b>: use the file manager's clipboard.</li><li><b>New</b>: create a file or folder.</li><li><b>Rename</b>: rename the selected item.</li><li><b>Delete</b>: remove the selected item after confirmation.</li><li><b>Properties</b>: display information about the selected item.</li><li><b>Search</b>: search the active local folder.</li></ul>\n<h2>4. Creating and extracting archives</h2><ul><li>Use <b>Archive → Pack</b> to create ZIP, RAR, 7z, TAR, TAR.GZ, TAR.XZ, or TAR.BZ2 archives.</li><li>Select multiple files or folders first to put them into one archive.</li><li>Archive creation uses the external programs configured under <b>Settings → Archive programs</b>.</li><li>TAR, TAR.GZ, TAR.XZ, and TAR.BZ2 share one “TAR” program entry.</li><li>Use “Extract here” or “Extract to folder” to extract supported archives.</li><li>Open a supported archive in the file pane to browse its contents.</li></ul>\n<h2>5. FTP, FTPS, and SFTP</h2><ul><li>Choose FTP, FTPS, or SFTP in the top bar to configure a server connection.</li><li>Enter the server address, port, and username and password when required.</li><li>After connecting, browse remote files in the active pane and transfer files.</li><li>Choose “Disconnect” to close the connection.</li></ul>\n<h2>6. Settings</h2><ul><li><b>Language</b>: German, English, French, Italian or Dutch.</li><li><b>Color scheme</b>: Dark or light.</li><li><b>Opening</b>: Single-click or double-click to open files and folders.</li><li><b>Font size</b>: Sets the text size used in LunaCommander.</li><li><b>File/folder icon size</b>: Choose the icon size used in the two file panes. The top toolbar is not changed.</li><li><b>Folder monitoring</b>: Automatically refreshes open folders when files or folders are added, removed or renamed.</li><li><b>Startup folders</b>: Set the default folder for each pane and optionally restore the last used folders at startup.</li><li><b>Archive programs</b>: Detect executables automatically or choose their path. When creating an archive, you can enter your own archive name.</li></ul><h2>7. Function keys</h2><ul><li><b>F1</b> Help</li><li><b>F2</b> Menu</li><li><b>F3</b> Open the built-in read-only text viewer</li><li><b>F4</b> Open the built-in text editor</li><li><b>F5</b> Copy to the other pane</li><li><b>F6</b> Move to the other pane</li><li><b>F7</b> Create a new folder</li><li><b>F8</b> Delete</li><li><b>F9</b> Settings</li><li><b>F10</b> Exit LunaCommander</li></ul>\n<p><i>Tip:</i> If an action is unavailable, first check that a suitable item is selected in the active file pane.</p>", 'fr': '<h1>LunaCommander – Aide</h1><p>Ce gestionnaire de fichiers affiche deux dossiers côte à côte pour faciliter la gestion et le transfert des fichiers.</p>\n<h2>1. Les deux panneaux</h2><ul><li>Les panneaux gauche et droit affichent chacun un dossier différent.</li><li>Cliquez sur un dossier pour l’ouvrir. Choisissez « .. » pour remonter d’un niveau.</li><li>Saisissez directement un chemin dans le champ correspondant. Les boutons voisins permettent de revenir en arrière, de monter d’un niveau ou d’ouvrir le dossier personnel.</li><li>Le panneau actif sert de source pour les opérations ; l’autre panneau sert généralement de destination.</li></ul>\n<h2>2. Sélectionner des fichiers et dossiers</h2><ul><li>Un clic gauche normal sélectionne un élément.</li><li><b>CTRL + clic gauche</b> : ajouter un élément à la sélection ou le désélectionner.</li><li><b>MAJ + clic gauche</b> : sélectionner une plage continue.</li><li>Plusieurs éléments sélectionnés peuvent être archivés ensemble. Un clic droit sur un élément déjà sélectionné conserve la sélection.</li></ul>\n<h2>3. Gérer les fichiers</h2><ul><li><b>Copier / Déplacer</b> : transférer l’élément sélectionné vers l’autre panneau.</li><li><b>Couper, Copier, Coller</b> : utiliser le presse-papiers du gestionnaire.</li><li><b>Nouveau</b> : créer un fichier ou un dossier.</li><li><b>Renommer</b> : renommer l’élément sélectionné.</li><li><b>Supprimer</b> : supprimer l’élément après confirmation.</li><li><b>Propriétés</b> : afficher les informations de l’élément sélectionné.</li><li><b>Rechercher</b> : rechercher dans le dossier local actif.</li></ul>\n<h2>4. Créer et extraire des archives</h2><ul><li>Utilisez <b>Archive → Compresser</b> pour créer des archives ZIP, RAR, 7z, TAR, TAR.GZ, TAR.XZ ou TAR.BZ2.</li><li>Sélectionnez plusieurs fichiers ou dossiers avant de les regrouper dans une archive.</li><li>La création utilise les programmes externes configurés dans <b>Paramètres → Programmes d’archivage</b>.</li><li>TAR, TAR.GZ, TAR.XZ et TAR.BZ2 partagent une seule entrée de programme « TAR ».</li><li>Utilisez « Extraire ici » ou « Extraire vers un dossier » pour extraire les archives prises en charge.</li><li>Ouvrez une archive prise en charge dans le panneau pour parcourir son contenu.</li></ul>\n<h2>5. FTP, FTPS et SFTP</h2><ul><li>Choisissez FTP, FTPS ou SFTP dans la barre supérieure pour configurer une connexion serveur.</li><li>Saisissez l’adresse du serveur, le port et, si nécessaire, le nom d’utilisateur et le mot de passe.</li><li>Après la connexion, parcourez les fichiers distants dans le panneau actif et transférez-les.</li><li>Choisissez « Déconnecter » pour fermer la connexion.</li></ul>\n<h2>6. Paramètres</h2><ul><li><b>Langue</b> : allemand, anglais, français, italien ou néerlandais.</li><li><b>Thème</b> : sombre ou clair.</li><li><b>Ouverture</b> : simple ou double clic pour ouvrir les fichiers et dossiers.</li><li><b>Taille de police</b> : définit la taille du texte dans LunaCommander.</li><li><b>Taille des icônes de fichiers/dossiers</b> : choisissez la taille des icônes dans les deux panneaux. La barre d’outils supérieure n’est pas modifiée.</li><li><b>Surveillance des dossiers</b> : actualise automatiquement les dossiers ouverts lorsque des fichiers ou dossiers sont ajoutés, supprimés ou renommés.</li><li><b>Dossiers de démarrage</b> : définir le dossier par défaut de chaque panneau et restaurer éventuellement les derniers dossiers utilisés.</li><li><b>Programmes d’archivage</b> : détecter automatiquement les exécutables ou choisir leur chemin. Lors de la création d’une archive, vous pouvez saisir votre propre nom d’archive.</li></ul><h2>7. Touches de fonction</h2><ul><li><b>F1</b> Aide</li><li><b>F2</b> Menu</li><li><b>F3</b> Ouvrir le lecteur de texte intégré (lecture seule)</li><li><b>F4</b> Ouvrir l’éditeur de texte intégré</li><li><b>F5</b> Copier vers l’autre panneau</li><li><b>F6</b> Déplacer vers l’autre panneau</li><li><b>F7</b> Créer un dossier</li><li><b>F8</b> Supprimer</li><li><b>F9</b> Paramètres</li><li><b>F10</b> Quitter LunaCommander</li></ul>\n<p><i>Conseil :</i> Si une action n’est pas disponible, vérifiez qu’un élément approprié est sélectionné dans le panneau actif.</p>', 'it': '<h1>LunaCommander – Guida</h1><p>Questo file manager mostra due cartelle affiancate e consente di gestire e trasferire facilmente i file tra i due pannelli.</p>\n<h2>1. I due pannelli</h2><ul><li>Il pannello sinistro e quello destro mostrano cartelle separate.</li><li>Fai clic su una cartella per aprirla. Seleziona « .. » per salire di un livello.</li><li>Puoi inserire direttamente un percorso nel campo del percorso. I pulsanti vicini consentono di tornare indietro, salire di un livello o aprire la cartella Home.</li><li>Il pannello attivo è la sorgente delle operazioni; l’altro pannello è normalmente la destinazione.</li></ul>\n<h2>2. Selezionare file e cartelle</h2><ul><li>Un normale clic sinistro seleziona un elemento.</li><li><b>CTRL + clic sinistro</b>: aggiunge un elemento alla selezione oppure lo deseleziona.</li><li><b>MAIUSC + clic sinistro</b>: seleziona un intervallo continuo.</li><li>Più elementi selezionati possono essere archiviati insieme. Il clic destro su un elemento già selezionato mantiene la selezione.</li></ul>\n<h2>3. Gestire i file</h2><ul><li><b>Copia / Sposta</b>: trasferisce l’elemento selezionato nell’altro pannello.</li><li><b>Taglia, Copia, Incolla</b>: usa gli appunti del file manager.</li><li><b>Nuovo</b>: crea un file o una cartella.</li><li><b>Rinomina</b>: rinomina l’elemento selezionato.</li><li><b>Elimina</b>: rimuove l’elemento dopo la conferma.</li><li><b>Proprietà</b>: mostra le informazioni sull’elemento selezionato.</li><li><b>Cerca</b>: cerca nella cartella locale attiva.</li></ul>\n<h2>4. Creare ed estrarre archivi</h2><ul><li>Usa <b>Archivio → Comprimi</b> per creare archivi ZIP, RAR, 7z, TAR, TAR.GZ, TAR.XZ o TAR.BZ2.</li><li>Seleziona prima più file o cartelle per inserirli nello stesso archivio.</li><li>La creazione usa i programmi esterni configurati in <b>Impostazioni → Programmi di archiviazione</b>.</li><li>TAR, TAR.GZ, TAR.XZ e TAR.BZ2 condividono un’unica voce di programma «TAR».</li><li>Usa «Estrai qui» o «Estrai in una cartella» per estrarre gli archivi supportati.</li><li>Apri un archivio supportato nel pannello per esplorarne il contenuto.</li></ul>\n<h2>5. FTP, FTPS e SFTP</h2><ul><li>Scegli FTP, FTPS o SFTP nella barra superiore per configurare una connessione al server.</li><li>Inserisci indirizzo del server, porta e, se richiesti, nome utente e password.</li><li>Dopo la connessione puoi esplorare i file remoti nel pannello attivo e trasferirli.</li><li>Seleziona «Disconnetti» per chiudere la connessione.</li></ul>\n<h2>6. Impostazioni</h2><ul><li><b>Lingua</b>: tedesco, inglese, francese, italiano o olandese.</li><li><b>Tema</b>: scuro o chiaro.</li><li><b>Apertura</b>: clic singolo o doppio per aprire file e cartelle.</li><li><b>Dimensione carattere</b>: imposta la dimensione del testo in LunaCommander.</li><li><b>Dimensione icone file/cartelle</b>: scegli la dimensione delle icone nei due pannelli. La barra degli strumenti superiore non viene modificata.</li><li><b>Monitoraggio cartelle</b>: aggiorna automaticamente le cartelle aperte quando file o cartelle vengono aggiunti, eliminati o rinominati.</li><li><b>Cartelle iniziali</b>: imposta la cartella predefinita per ciascun pannello e, se vuoi, ripristina all’avvio le ultime cartelle utilizzate.</li><li><b>Programmi di archiviazione</b>: rileva automaticamente gli eseguibili o seleziona manualmente il percorso. Durante la creazione di un archivio puoi inserire un nome personalizzato.</li></ul><h2>7. Tasti funzione</h2><ul><li><b>F1</b> Guida</li><li><b>F2</b> Menu</li><li><b>F3</b> Apri il visualizzatore di testo integrato (sola lettura)</li><li><b>F4</b> Apri l’editor di testo integrato</li><li><b>F5</b> Copia nell’altro pannello</li><li><b>F6</b> Sposta nell’altro pannello</li><li><b>F7</b> Crea nuova cartella</li><li><b>F8</b> Elimina</li><li><b>F9</b> Impostazioni</li><li><b>F10</b> Esci da LunaCommander</li></ul>\n<p><i>Suggerimento:</i> Se un’azione non è disponibile, verifica prima che nel pannello attivo sia selezionato un elemento adatto.</p>', 'nl': '<h1>LunaCommander – Help</h1><p>Deze bestandsbeheerder toont twee mappen naast elkaar. Zo kun je bestanden tussen beide vensters beheren en overzetten.</p>\n<h2>1. De twee bestandspanelen</h2><ul><li>Het linker- en rechterpaneel tonen elk een eigen map.</li><li>Klik op een map om deze te openen. Kies „..” om één niveau omhoog te gaan.</li><li>Je kunt een pad rechtstreeks in het padveld invoeren. De knoppen ernaast gaan terug, één niveau omhoog of naar de thuismap.</li><li>Het actieve paneel is de bron voor bestandsacties; het andere paneel is meestal de bestemming.</li></ul>\n<h2>2. Bestanden en mappen selecteren</h2><ul><li>Een gewone linkermuisklik selecteert een item.</li><li><b>CTRL + linkermuisklik</b>: voeg afzonderlijke items toe aan de selectie of verwijder ze eruit.</li><li><b>SHIFT + linkermuisklik</b>: selecteer een aaneengesloten bereik.</li><li>Meerdere geselecteerde items kunnen samen worden gearchiveerd. Rechtsklikken op een al geselecteerd item behoudt de selectie.</li></ul>\n<h2>3. Bestanden beheren</h2><ul><li><b>Kopiëren / Verplaatsen</b>: zet het geselecteerde item over naar het andere paneel.</li><li><b>Knippen, Kopiëren, Plakken</b>: gebruik het klembord van de bestandsbeheerder.</li><li><b>Nieuw</b>: maak een bestand of map.</li><li><b>Hernoemen</b>: wijzig de naam van het geselecteerde item.</li><li><b>Verwijderen</b>: verwijder het geselecteerde item na bevestiging.</li><li><b>Eigenschappen</b>: toon informatie over het geselecteerde item.</li><li><b>Zoeken</b>: zoek in de actieve lokale map.</li></ul>\n<h2>4. Archieven maken en uitpakken</h2><ul><li>Gebruik <b>Archief → Inpakken</b> om ZIP-, RAR-, 7z-, TAR-, TAR.GZ-, TAR.XZ- of TAR.BZ2-archieven te maken.</li><li>Selecteer eerst meerdere bestanden of mappen om ze samen in één archief te plaatsen.</li><li>Voor het maken worden de externe programma’s gebruikt die zijn ingesteld onder <b>Instellingen → Archiveringsprogramma’s</b>.</li><li>TAR, TAR.GZ, TAR.XZ en TAR.BZ2 delen één programma-instelling „TAR”.</li><li>Gebruik „Hier uitpakken” of „Uitpakken naar map” om ondersteunde archieven uit te pakken.</li><li>Open een ondersteund archief in het bestandspaneel om de inhoud te bekijken.</li></ul>\n<h2>5. FTP, FTPS en SFTP</h2><ul><li>Kies FTP, FTPS of SFTP in de bovenste balk om een serververbinding in te stellen.</li><li>Voer het serveradres, de poort en indien nodig de gebruikersnaam en het wachtwoord in.</li><li>Na het verbinden kun je externe bestanden in het actieve paneel bekijken en overzetten.</li><li>Kies „Verbreken” om de verbinding te sluiten.</li></ul>\n<h2>6. Instellingen</h2><ul><li><b>Taal</b>: Duits, Engels, Frans, Italiaans of Nederlands.</li><li><b>Kleurenschema</b>: donker of licht.</li><li><b>Openen</b>: enkel- of dubbelklik om bestanden en mappen te openen.</li><li><b>Lettergrootte</b>: stelt de tekstgrootte in LunaCommander in.</li><li><b>Bestands-/map-icoongrootte</b>: kies de grootte van de pictogrammen in de twee bestandspanelen. De bovenste werkbalk wordt niet gewijzigd.</li><li><b>Mapbewaking</b>: vernieuwt geopende mappen automatisch wanneer bestanden of mappen worden toegevoegd, verwijderd of hernoemd.</li><li><b>Startmappen</b>: stel de standaardmap voor elk paneel in en herstel desgewenst de laatst gebruikte mappen bij het starten.</li><li><b>Archiveringsprogramma’s</b>: laat uitvoerbare programma’s automatisch detecteren of kies handmatig een programmapad. Bij het maken van een archief kun je zelf een archiefnaam invoeren.</li></ul><h2>7. Functietoetsen</h2><ul><li><b>F1</b> Help</li><li><b>F2</b> Menu</li><li><b>F3</b> Open de ingebouwde tekstviewer (alleen-lezen)</li><li><b>F4</b> Open de ingebouwde teksteditor</li><li><b>F5</b> Kopiëren naar het andere paneel</li><li><b>F6</b> Verplaatsen naar het andere paneel</li><li><b>F7</b> Nieuwe map maken</li><li><b>F8</b> Verwijderen</li><li><b>F9</b> Instellingen</li><li><b>F10</b> LunaCommander afsluiten</li></ul>\n<p><i>Tip:</i> Als een actie niet beschikbaar is, controleer dan eerst of in het actieve bestandspaneel een geschikt item is geselecteerd.</p>'}


# Localized text-field context menus.  Qt's built-in QLineEdit menu follows
# the desktop/Qt locale, while LunaCommander has its own language setting.
# Use this widget wherever the user edits text inside LunaCommander.
_LINE_EDIT_CONTEXT_TRANSLATIONS = {
    'de': {'undo':'Rückgängig','redo':'Wiederholen','cut':'Ausschneiden','copy':'Kopieren','paste':'Einfügen','delete_text':'Löschen','select_all':'Alles auswählen'},
    'en': {'undo':'Undo','redo':'Redo','cut':'Cut','copy':'Copy','paste':'Paste','delete_text':'Delete','select_all':'Select All'},
    'fr': {'undo':'Annuler','redo':'Rétablir','cut':'Couper','copy':'Copier','paste':'Coller','delete_text':'Supprimer','select_all':'Tout sélectionner'},
    'it': {'undo':'Annulla','redo':'Ripeti','cut':'Taglia','copy':'Copia','paste':'Incolla','delete_text':'Elimina','select_all':'Seleziona tutto'},
    'nl': {'undo':'Ongedaan maken','redo':'Opnieuw','cut':'Knippen','copy':'Kopiëren','paste':'Plakken','delete_text':'Verwijderen','select_all':'Alles selecteren'},
}

class LocalizedLineEdit(QLineEdit):
    """QLineEdit whose context menu follows LunaCommander's language."""
    def __init__(self, app, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._luna_app = app

    def _ctx(self, key):
        lang = getattr(self._luna_app, 'language', 'de')
        return _LINE_EDIT_CONTEXT_TRANSLATIONS.get(lang, _LINE_EDIT_CONTEXT_TRANSLATIONS['de'])[key]

    def contextMenuEvent(self, event):
        menu = QMenu(self)
        undo = menu.addAction(self._ctx('undo'))
        undo.setEnabled(self.isUndoAvailable())
        undo.triggered.connect(self.undo)
        redo = menu.addAction(self._ctx('redo'))
        redo.setEnabled(self.isRedoAvailable())
        redo.triggered.connect(self.redo)
        menu.addSeparator()
        cut = menu.addAction(self._ctx('cut'))
        cut.setEnabled(not self.isReadOnly() and self.hasSelectedText())
        cut.triggered.connect(self.cut)
        copy = menu.addAction(self._ctx('copy'))
        copy.setEnabled(self.hasSelectedText())
        copy.triggered.connect(self.copy)
        paste = menu.addAction(self._ctx('paste'))
        paste.setEnabled(not self.isReadOnly() and QApplication.clipboard().mimeData().hasText())
        paste.triggered.connect(self.paste)
        delete = menu.addAction(self._ctx('delete_text'))
        delete.setEnabled(not self.isReadOnly() and self.hasSelectedText())
        delete.triggered.connect(lambda: self.del_())
        menu.addSeparator()
        select_all = menu.addAction(self._ctx('select_all'))
        select_all.setEnabled(bool(self.text()))
        select_all.triggered.connect(self.selectAll)
        menu.exec(event.globalPos())



class FileTreeWidget(QTreeWidget):
    """Tree view that exports selected local files as standard file URLs."""
    def __init__(self, pane=None, parent=None):
        super().__init__(parent)
        self.pane = pane
        self.setAcceptDrops(True)

    def supportedDropActions(self):
        return Qt.CopyAction | Qt.MoveAction

    def startDrag(self, supported_actions):
        """Drag the complete selection; ask for the action after a Caja desktop drop."""
        if self.pane is None or self.pane.remote or self.pane.archive_file:
            return
        items = self.selectedItems()
        if not items:
            return
        mime = self.mimeData(items)
        if not mime.hasUrls():
            return

        paths = [Path(url.toLocalFile()).resolve() for url in mime.urls() if url.isLocalFile()]
        desktop = self._desktop_directory()
        before = set()
        if desktop is not None:
            try:
                before = {entry.name for entry in desktop.iterdir()}
            except OSError:
                desktop = None

        drag = QDrag(self)
        drag.setMimeData(mime)
        # Keep the originals until the user chooses what to do after dropping
        # onto Caja's desktop. Caja receives ordinary file URLs via XDND.
        result = drag.exec(Qt.CopyAction | Qt.MoveAction, Qt.CopyAction)
        if result == Qt.IgnoreAction or desktop is None or drag.target() is not None:
            return

        # Caja writes desktop drops into the XDG Desktop directory. Only exact
        # names that did not exist before this drag are considered our payload.
        targets = []
        for source in paths:
            target = desktop / source.name
            try:
                if source.exists() and source.name not in before and target.exists():
                    targets.append((source, target))
            except OSError:
                continue
        if not paths or len(targets) != len(paths):
            return

        operation = self.pane.app.ask_drop_action(str(desktop))
        if operation == 'copy':
            return
        # For Move, remove the originals only after confirmation. For Cancel,
        # remove only the newly-created desktop copies, leaving the sources intact.
        self._finish_desktop_drop(targets, remove_sources=(operation == 'move'))

    @staticmethod
    def _desktop_directory():
        """Resolve MATE/Caja's XDG Desktop directory without assuming ~/Desktop."""
        try:
            value = subprocess.run(['xdg-user-dir', 'DESKTOP'], capture_output=True,
                                   text=True, timeout=2, check=False).stdout.strip()
            if value:
                path = Path(value).expanduser()
                if path.is_dir():
                    return path.resolve()
        except (OSError, subprocess.SubprocessError):
            pass
        value = QStandardPaths.writableLocation(QStandardPaths.DesktopLocation)
        path = Path(value).expanduser() if value else Path.home() / 'Desktop'
        return path.resolve() if path.is_dir() else None

    def _finish_desktop_drop(self, pairs, remove_sources):
        """Finalize a confirmed Caja desktop drop off the GUI thread."""
        bridge = ImportSignals(self)
        def finished(result):
            errors, removed = result
            if removed:
                self.pane.load(self.pane.path, remember=False)
            if errors:
                self.pane.app.statusBar().showMessage('; '.join(errors))
            bridge.deleteLater()
        bridge.finished.connect(finished)

        def work():
            errors, removed = [], []
            for source, target in pairs:
                path = source if remove_sources else target
                try:
                    if path.is_symlink() or path.is_file():
                        path.unlink()
                    elif path.is_dir():
                        shutil.rmtree(path)
                    if remove_sources:
                        removed.append(str(source))
                except Exception as exc:
                    errors.append(f'{path.name}: {exc}')
            bridge.finished.emit((errors, removed))
        threading.Thread(target=work, daemon=True).start()

    def dragEnterEvent(self, event):
        if event.mimeData().hasUrls():
            event.acceptProposedAction()
        else:
            event.ignore()

    def dragMoveEvent(self, event):
        if event.mimeData().hasUrls(): event.acceptProposedAction()
        else: event.ignore()

    def dropEvent(self, event):
        if self.pane is None or not event.mimeData().hasUrls():
            event.ignore()
            return
        paths = [u.toLocalFile() for u in event.mimeData().urls() if u.isLocalFile()]
        if not paths:
            event.ignore()
            return

        # A drop on a folder targets that folder; an empty area targets the
        # directory currently displayed in this pane. The question is shown
        # only now, after the user has released the left mouse button.
        pos = event.position().toPoint() if hasattr(event, 'position') else event.pos()
        target_item = self.itemAt(pos)
        destination = self.pane.path
        if target_item is not None:
            row = target_item.data(0, Qt.UserRole)
            if row and row[0] == '..':
                destination = str(Path(self.pane.path).parent)
            elif row and row[1]:
                destination = str(Path(self.pane.path) / row[0])

        operation = self.pane.app.ask_drop_action(destination)
        if operation is None:
            event.ignore()
            return
        move = operation == 'move'

        mime = event.mimeData()
        internal = None
        if mime.hasFormat('application/x-lunacommander-internal'):
            try:
                internal = json.loads(bytes(mime.data('application/x-lunacommander-internal')).decode('utf-8'))
            except (ValueError, UnicodeDecodeError, TypeError):
                internal = None

        source_pane = None
        if internal and internal.get('side') in ('left', 'right'):
            source_pane = getattr(self.pane.app, internal['side'], None)
        if source_pane is not None:
            self.pane.app.copy_transfer(
                move, source_pane=source_pane, destination_pane=self.pane,
                source_paths=paths, destination_path=destination)
        else:
            # For external drag sources, the XDND MoveAction tells the source
            # application to remove its originals after our destination copy.
            self.pane.import_urls(paths, move=False, destination_path=destination)
        event.setDropAction(Qt.MoveAction if move else Qt.CopyAction)
        event.accept()

    def viewportEvent(self, event):
        # QTreeWidget receives pointer events through its viewport. Set the
        # cursor there (and on the view) so Qt styles cannot leave an I-beam
        # or arrow over a file row.
        if event.type() in (QEvent.MouseMove, QEvent.HoverMove):
            pos = event.position().toPoint() if hasattr(event, 'position') else event.pos()
            cursor = Qt.PointingHandCursor if self.itemAt(pos) is not None else Qt.ArrowCursor
            self.viewport().setCursor(cursor)
            self.setCursor(cursor)
        elif event.type() in (QEvent.Leave, QEvent.HoverLeave):
            self.viewport().setCursor(Qt.ArrowCursor)
            self.setCursor(Qt.ArrowCursor)
        return super().viewportEvent(event)

    def mimeData(self, items):
        mime = QMimeData()
        pane = self.pane
        urls = []
        if pane is not None and not pane.remote and pane.archive_file is None:
            seen = set()
            for item in items:
                row = item.data(0, Qt.UserRole)
                if not row:
                    continue
                name = row[0]
                if not name or name == '..':
                    continue
                path = Path(pane.path) / name
                try:
                    resolved = path.resolve(strict=True)
                except (OSError, RuntimeError):
                    continue
                key = str(resolved)
                if key in seen:
                    continue
                seen.add(key)
                urls.append(QUrl.fromLocalFile(key))
        mime.setUrls(urls)
        if urls and pane is not None:
            # Mark LunaCommander-originated drags so the receiving pane can
            # route them through the same visible batch queue as F5.
            mime.setData('application/x-lunacommander-internal',
                         json.dumps({'side': pane.side}).encode('utf-8'))
        return mime


class Pane(QWidget):
    def __init__(self,app,side='left'):
        super().__init__(); self.app=app; self.side=side; self.remote=None; self.path=str(Path.home()); self.rows=[]; self.history=[]; self.forward_history=[]; self.archive_file=None; self.archive_inner=''; self._thumbnail_generation=0; self.sort_field='name'; self.sort_descending=False 
        v=QVBoxLayout(self); v.setContentsMargins(3,3,3,3)
        nav=QHBoxLayout(); nav.setContentsMargins(0,0,0,0); nav.setSpacing(4)
        self.path_edit=LocalizedLineEdit(app, self.path); nav.addWidget(self.path_edit,1)
        self.nav_buttons=[]
        nav_defs=[('back','SP_ArrowBack',self.back),('up','SP_ArrowUp',self.up),('home','SP_DirHomeIcon',self.home)]
        for key,icon_name,fn in nav_defs:
            b=QPushButton(); b.setIcon(QApplication.style().standardIcon(getattr(QStyle,icon_name))); b.setIconSize(QSize(18,18)); b.setFixedSize(34,32); b.setToolTip(app.tr(key)); b.setAccessibleName(app.tr(key)); b.clicked.connect(fn); nav.addWidget(b); self.nav_buttons.append(b)
        self.drive_buttons=[]
        self.nav_layout=nav
        v.addLayout(nav)
        self.tree=FileTreeWidget(self); self.tree.setDragEnabled(True); self.tree.setAcceptDrops(True); self.tree.setMouseTracking(True); self.tree.viewport().setMouseTracking(True); self.tree.viewport().setAcceptDrops(True); self.tree.setDragDropMode(QAbstractItemView.DragDrop); self.tree.setDefaultDropAction(Qt.CopyAction); self.tree.setSelectionMode(QAbstractItemView.ExtendedSelection); self.tree.setSelectionBehavior(QAbstractItemView.SelectRows); self._modifier_selection_click=False; self.tree.setColumnCount(3); self.tree.setHeaderLabels([self.app.tr('name'),self.app.tr('type'),self.app.tr('size')]); header=self.tree.header(); header.setStretchLastSection(False); header.setSectionResizeMode(0,QHeaderView.Stretch); header.setSectionResizeMode(1,QHeaderView.Fixed); header.setSectionResizeMode(2,QHeaderView.Fixed); self.tree.setColumnWidth(0,530); self.tree.setColumnWidth(1,105); self.tree.setColumnWidth(2,105); initial_icon_size=int(self.app.config.get('file_icon_size', 32)); self.tree.setIconSize(QSize(initial_icon_size, initial_icon_size)); self.tree.setUniformRowHeights(False); self.tree.setContextMenuPolicy(Qt.CustomContextMenu); self.tree.customContextMenuRequested.connect(self.context_menu); self.tree.itemDoubleClicked.connect(self.activate); self.tree.itemClicked.connect(self.on_item_clicked); self.tree.currentItemChanged.connect(self.on_current_item_changed); self.tree.installEventFilter(self); self.tree.viewport().installEventFilter(self); self.path_edit.installEventFilter(self); self.tree.setExpandsOnDoubleClick(False); v.addWidget(self.tree,1)
        self._watch_snapshot=None; self._context_menu_open=False
        self._watch_timer=QTimer(self); self._watch_timer.setInterval(1500); self._watch_timer.timeout.connect(self.check_folder_changes); self._watch_timer.start()
        self.path_edit.returnPressed.connect(self.go); self.load(self.path)
    def on_current_item_changed(self, *_):
        self.app.active=self

    def set_thumbnail_mode(self, enabled):
        self.apply_file_icon_size(reload_items=True)

    def item_icon(self, name, is_dir, full_path=None):
        size=int(self.app.config.get('file_icon_size', 32))
        icon=bundled_icon(icon_category(name, is_dir), size)
        if icon.isNull():
            icon=QApplication.style().standardIcon(QStyle.SP_DirIcon if is_dir else QStyle.SP_FileIcon)
        # Show the familiar shortcut arrow on symbolic links (including links to folders).
        try:
            is_link = bool(full_path is not None and full_path.is_symlink())
        except OSError:
            is_link = False
        if is_link:
            pixmap = icon.pixmap(QSize(size, size))
            painter = QPainter(pixmap)
            painter.setRenderHint(QPainter.Antialiasing, True)
            badge_size = max(13, int(size * 0.48))
            x, y = 0, size - badge_size
            painter.setPen(QPen(QColor('#ffffff'), max(1, size // 24)))
            painter.setBrush(QColor('#173b59'))
            painter.drawRoundedRect(x + 1, y + 1, badge_size - 2, badge_size - 2, 3, 3)
            painter.setPen(QPen(QColor('#ffffff'), max(2, size // 12), Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin))
            painter.drawLine(x + 4, y + badge_size - 5, x + badge_size - 5, y + 4)
            painter.drawLine(x + badge_size - 5, y + 4, x + badge_size - 5, y + 10)
            painter.drawLine(x + badge_size - 5, y + 4, x + badge_size - 11, y + 4)
            painter.end()
            icon = QIcon(pixmap)
        return icon

    def apply_file_icon_size(self, reload_items=True):
        size=int(self.app.config.get('file_icon_size', 32))
        self.tree.setIconSize(QSize(size,size))
        self.tree.setUniformRowHeights(False)
        if reload_items:
            self.load(self.path, remember=False)

    def queue_thumbnail(self, name, full_path):
        if not self.app.config.get('photo_preview', False) or not full_path:
            return
        if Path(name).suffix.lower() not in {'.jpg','.jpeg','.png','.gif','.bmp','.webp','.tif','.tiff','.jfif','.avif'}:
            return
        worker=ThumbnailWorker(self._thumbnail_generation,name,full_path)
        worker.signals.ready.connect(self.on_thumbnail_ready)
        QThreadPool.globalInstance().start(worker)

    def on_thumbnail_ready(self, generation, name, image):
        if generation != self._thumbnail_generation or not self.app.config.get('photo_preview', False):
            return
        for index in range(self.tree.topLevelItemCount()):
            item=self.tree.topLevelItem(index)
            data=item.data(0,Qt.UserRole)
            if data and data[0] == name and not data[1]:
                pix=QPixmap.fromImage(image)
                thumb_size=max(64,int(self.app.config.get('file_icon_size',32))); canvas=QPixmap(thumb_size,thumb_size); canvas.fill(Qt.transparent)
                painter=QPainter(canvas)
                painter.drawPixmap((thumb_size-pix.width())//2,(thumb_size-pix.height())//2,pix)
                painter.end()
                item.setIcon(0,QIcon(canvas))
                break

    def eventFilter(self,obj,event):
        # Show a pointing hand only while the pointer is over an actual file/folder row.
        if obj is self.tree.viewport():
            if event.type() == QEvent.MouseMove:
                self.tree.viewport().setCursor(Qt.PointingHandCursor if self.tree.itemAt(event.position().toPoint()) else Qt.ArrowCursor)
            elif event.type() == QEvent.Leave:
                self.tree.viewport().setCursor(Qt.ArrowCursor)
        # Keep the active pane in sync even when focus changes without a row click.
        if event.type() in (QEvent.FocusIn,QEvent.MouseButtonPress):
            self.app.active=self
            if hasattr(self.app, 'update_status_stats'): self.app.update_status_stats()
        # Handle right-click explicitly on the viewport. This keeps the file
        # context menu reliable even when another event filter consumes the event.
        if (obj is self.tree.viewport() and event.type()==QEvent.MouseButtonPress
                and event.button()==Qt.RightButton):
            self.app.active=self
            self.context_menu(event.position().toPoint())
            return True
        # Remember modifier state before QTreeWidget emits itemClicked.
        if event.type()==QEvent.MouseButtonPress and obj in (self.tree, self.tree.viewport(), self.path_edit):
            # Browser-style thumb buttons navigate the history of this pane only.
            if event.button() == Qt.BackButton:
                self.app.active=self
                self.back()
                return True
            if event.button() == Qt.ForwardButton:
                self.app.active=self
                self.forward()
                return True
            if obj in (self.tree, self.tree.viewport()):
                self._modifier_selection_click=bool(event.modifiers() & (Qt.ControlModifier|Qt.ShiftModifier))
        # QTreeWidget reserves F2 for inline rename and can swallow function keys.
        # Handle the file-manager bindings before the widget processes them.
        if event.type()==QEvent.KeyPress:
            key=event.key()
            if key in (Qt.Key_F2,Qt.Key_F5,Qt.Key_F6):
                self.app.active=self
                if key==Qt.Key_F2: self.app.show_menu()
                elif key==Qt.Key_F5: self.app.copy_other()
                elif key==Qt.Key_F6: self.app.move_other()
                return True
        return super().eventFilter(obj,event)
    def _folder_snapshot(self):
        if self.remote or self.archive_file or not self.path:
            return None
        try:
            p=Path(self.path)
            show_hidden=bool(self.app.config.get('show_hidden', False))
            snapshot=[]
            with os.scandir(p) as scan:
                for entry in scan:
                    # The watcher is responsible for detecting changes to the
                    # visible directory listing (new, removed or renamed rows).
                    # File mtimes/sizes can change frequently in a home folder
                    # (desktop metadata, thumbnails, browser state, etc.). They
                    # do not change the row set, and must never trigger a full
                    # tree rebuild that interrupts Ctrl/Shift multi-selection.
                    if not show_hidden and entry.name.startswith('.'):
                        continue
                    try:
                        is_dir=entry.is_dir(follow_symlinks=False)
                    except OSError:
                        is_dir=False
                    snapshot.append((entry.name, is_dir))
            return tuple(sorted(snapshot))
        except (OSError, PermissionError):
            return None

    def check_folder_changes(self):
        if (not self.app.config.get('watch_folders', True) or self.remote
                or self.archive_file or self._context_menu_open):
            return
        snapshot=self._folder_snapshot()
        if self._watch_snapshot is not None and snapshot is not None and snapshot != self._watch_snapshot:
            # Preserve selection and both scroll axes when an external change requires a reload.
            selected_names=[]
            for index in range(self.tree.topLevelItemCount()):
                item=self.tree.topLevelItem(index)
                if item.isSelected():
                    selected_names.append(item.text(0))
            current_name=self.tree.currentItem().text(0) if self.tree.currentItem() else None
            vertical=self.tree.verticalScrollBar().value()
            horizontal=self.tree.horizontalScrollBar().value()
            self.load(self.path, remember=False)
            for name in selected_names:
                matches=self.tree.findItems(name, Qt.MatchExactly, 0)
                if matches:
                    matches[0].setSelected(True)
            if current_name:
                matches=self.tree.findItems(current_name, Qt.MatchExactly, 0)
                if matches:
                    self.tree.setCurrentItem(matches[0])
            # Restore after Qt has completed the tree layout; do not scroll to the current item.
            QTimer.singleShot(0, lambda v=vertical, h=horizontal:
                (self.tree.verticalScrollBar().setValue(v),
                 self.tree.horizontalScrollBar().setValue(h)))
        self._watch_snapshot=snapshot

    def load(self,path,remember=True):
        self._thumbnail_generation += 1
        self.tree.setDragEnabled(not bool(self.remote))
        self.archive_file=None; self.archive_inner=''
        try:
            if remember and path!=self.path:
                self.history.append(self.path)
                self.forward_history.clear()
            if self.remote: path=posixpath.normpath(path or '/'); rows=self.remote.list(path)
            else:
                p=Path(path).expanduser().resolve(); path=str(p); rows=[('..',True,0)] if p.parent!=p else []
                mtime_by_name={}
                entries=[]
                with os.scandir(p) as scan:
                    for entry in scan:
                        try:
                            info=entry.stat(follow_symlinks=True)
                            is_dir=entry.is_dir(follow_symlinks=True)
                            entries.append((entry.name,is_dir,0 if is_dir else info.st_size))
                            mtime_by_name[entry.name]=info.st_mtime
                        except (OSError, PermissionError):
                            # Keep the name visible even if its target/metadata cannot be read.
                            try: is_dir=entry.is_dir(follow_symlinks=False)
                            except OSError: is_dir=False
                            entries.append((entry.name,is_dir,0))
                            mtime_by_name[entry.name]=0
                rows+=sorted(entries,key=folder_sort_key)
            if not self.app.config.get('show_hidden', False):
                rows=[row for row in rows if row[0]=='..' or not row[0].startswith('.')]
            self.path=path; self.path_edit.setText(path); self.rows=rows; self.tree.clear(); self.app.store_pane_path(self, path)
            for n,d,s in rows:
                it=QTreeWidgetItem([n,self.app.tr('folder') if d else self.app.tr('file'),'' if d else format_file_size(s,self.app.config.get('size_unit','auto'))]); it.setData(0,Qt.UserRole,(n,d,s))
                it.setData(0,Qt.UserRole+1,mtime_by_name.get(n,0) if not self.remote else 0)
                full_path=(Path(path)/n) if not self.remote and n!='..' else None
                it.setIcon(0,self.item_icon(n,d,full_path)); self.tree.addTopLevelItem(it)
                if full_path and not d:
                    self.queue_thumbnail(n,full_path)
            # Keep this pane's selected sort mode when refreshing or reopening a folder.
            self._apply_sort()
            self._watch_snapshot=self._folder_snapshot()
            self.app.update_status_stats()
        except Exception as e:self.app.statusBar().showMessage(f'Fehler: {e}')
    def sort_entries(self, field, descending=False):
        # Remember the selected mode independently for each file pane.
        self.sort_field=field
        self.sort_descending=descending
        # Persist the sort mode for this pane so it survives an application restart.
        if hasattr(self.app, 'left') and hasattr(self.app, 'right'):
            side = 'left' if self is self.app.left else ('right' if self is self.app.right else None)
            if side:
                self.app.config[f'sort_{side}_field'] = self.sort_field
                self.app.config[f'sort_{side}_descending'] = self.sort_descending
                self.app.save_config()
        self._apply_sort()

    def _apply_sort(self):
        field=self.sort_field
        descending=self.sort_descending
        items=[self.tree.takeTopLevelItem(0) for _ in range(self.tree.topLevelItemCount())]
        def key(item):
            data=item.data(0,Qt.UserRole) or ('',False,0,0)
            name, is_dir, size = data[:3]
            mtime = item.data(0, Qt.UserRole + 1) or 0
            if name == '..': return (0, 0)
            if field == 'name': value=name.casefold()
            elif field == 'date': value=float(mtime)
            elif field == 'size': value=int(size or 0)
            elif field == 'type': value=('folder' if is_dir else Path(name).suffix.casefold(), name.casefold())
            else: value=name.casefold()
            return (1, value)
        if field == 'name':
            # Name sorting keeps directories grouped before files. Within the
            # directory group, visible folders come before dot-folders; dot-folders
            # remain ahead of files, matching the default pane order.
            parent = [x for x in items if (x.data(0, Qt.UserRole) or ('',))[0] == '..']
            rest = [x for x in items if (x.data(0, Qt.UserRole) or ('',))[0] != '..']
            def name_group(item):
                data = item.data(0, Qt.UserRole) or ('', False, 0)
                name, is_dir = data[0], bool(data[1])
                if is_dir and not name.startswith('.'):
                    return 0
                if is_dir:
                    return 1
                return 2
            groups = []
            for group_id in range(3):
                group = [x for x in rest if name_group(x) == group_id]
                group.sort(key=lambda x: (x.data(0, Qt.UserRole) or ('',))[0].casefold(), reverse=descending)
                groups.extend(group)
            ordered = parent + groups
        else:
            items.sort(key=key, reverse=descending)
            # Keep the parent entry at the top in either direction.
            parent=[x for x in items if (x.data(0,Qt.UserRole) or ('',))[0]=='..']
            rest=[x for x in items if (x.data(0,Qt.UserRole) or ('',))[0]!='..']
            ordered = parent + rest
        for item in ordered: self.tree.addTopLevelItem(item)

    def selected(self):
        it=self.tree.currentItem(); return it.data(0,Qt.UserRole) if it else None
    def on_item_clicked(self,it,col):
        self.app.active=self
        # Ctrl/Shift clicks are always selection gestures, even in single-click-open mode.
        modifiers=QApplication.keyboardModifiers()
        modifier_click=self._modifier_selection_click or bool(modifiers & (Qt.ControlModifier|Qt.ShiftModifier))
        self._modifier_selection_click=False
        if modifier_click:
            return
        if self.app.click_mode=='single':
            row=it.data(0,Qt.UserRole) if it else None
            if self.remote and row and not row[1]:
                self.app.show_remote_file_actions(self,it)
            else:
                self.activate(it,col)
    def target(self,n): return posixpath.join(self.path,n) if self.remote else str(Path(self.path)/n)
    def load_archive(self, archive, inner='', remember=True):
        self.tree.setDragEnabled(False)
        archive=Path(archive).resolve()
        if remember and self.archive_file is None and str(archive)!=self.path:
            self.history.append(self.path)
        self.archive_file=archive; self.archive_inner=inner.strip('/')
        prefix=self.archive_inner+'/' if self.archive_inner else ''
        entries={}
        name=archive.name.lower()
        if name.endswith('.zip'):
            with zipfile.ZipFile(archive) as z:
                for info in z.infolist():
                    raw=info.filename.replace('\\','/').strip('/')
                    if not raw or not raw.startswith(prefix): continue
                    rest=raw[len(prefix):]
                    if not rest: continue
                    first=rest.split('/',1)[0]
                    if '/' in rest or info.is_dir(): entries[first]=[True,0]
                    else: entries[first]=[False,info.file_size]
        elif name.endswith(('.tar','.tar.gz','.tgz','.tar.xz','.txz','.tar.bz2','.tbz2','.tar.zst')):
            with tarfile.open(archive,'r:*') as t:
                for member in t.getmembers():
                    raw=member.name.strip('/')
                    if not raw or not raw.startswith(prefix): continue
                    rest=raw[len(prefix):]
                    if not rest: continue
                    first=rest.split('/',1)[0]
                    if '/' in rest or member.isdir(): entries[first]=[True,0]
                    elif member.isfile(): entries[first]=[False,member.size]
        else:
            tool=shutil.which('7zz') or shutil.which('7z')
            if not tool: raise RuntimeError('Für die interne Archivansicht dieses Formats wird 7zip benötigt.')
            result=subprocess.run([tool,'l','-slt',str(archive)],capture_output=True,text=True)
            if result.returncode: raise RuntimeError(result.stderr or 'Archivinhalt konnte nicht gelesen werden.')
            current={}
            for line in result.stdout.splitlines()+['']:
                if not line.strip():
                    raw=current.get('Path','').replace('\\','/').strip('/')
                    if raw and raw.startswith(prefix):
                        rest=raw[len(prefix):]
                        if rest:
                            first=rest.split('/',1)[0]
                            isdir='/' in rest or current.get('Folder')=='+'
                            size=int(current.get('Size','0') or 0) if not isdir else 0
                            entries[first]=[isdir,size]
                    current={}
                elif ' = ' in line:
                    k,v=line.split(' = ',1); current[k]=v
        rows=[]
        if self.archive_inner: rows.append(('..',True,0))
        rows += [(n,v[0],v[1]) for n,v in entries.items()]
        self.path=str(archive)+'!/'+self.archive_inner
        self.path_edit.setText(self.path)
        self.rows=sorted(rows,key=folder_sort_key); self.tree.clear()
        for n,d,size in self.rows:
            it=QTreeWidgetItem([n,'Ordner' if d else 'Datei','' if d else format_file_size(size,self.app.config.get('size_unit','auto'))])
            it.setData(0,Qt.UserRole,(n,d,size)); it.setIcon(0,self.item_icon(n,d,None)); self.tree.addTopLevelItem(it)
        self.app.statusBar().showMessage(f"{self.app.tr('archive_label')}: {archive.name}  |  {len(entries)} {self.app.tr('archive_entries')}")
    def activate(self,it,col=0):
        if not it:return
        r=it.data(0,Qt.UserRole); n,d,_=r
        if self.archive_file:
            if n=='..': self.load_archive(self.archive_file,self.archive_inner.rsplit('/',1)[0] if '/' in self.archive_inner else '',False); return
            inner='/'.join(x for x in (self.archive_inner,n) if x)
            if d: self.load_archive(self.archive_file,inner,False); return
            self.app.open_archive_member(self.archive_file,inner)
            return
        if d:self.load(posixpath.normpath(posixpath.join(self.path,n)) if self.remote else str(Path(self.path)/n))
        elif self.remote:
            self.app.show_remote_file_actions(self,it)
        elif not self.remote:
            archive_suffixes=('.zip','.tar','.tar.gz','.tgz','.tar.xz','.txz','.tar.bz2','.tbz2','.7z','.rar')
            target=Path(self.target(n))
            if target.name.lower().endswith(archive_suffixes):
                try:self.load_archive(target)
                except Exception as e:QMessageBox.warning(self,self.app.tr('archive_label'),str(e))
                return
            self.app.open_with_external_program(target)
    def import_urls(self, paths, move=False, destination_path=None):
        """Import external local files into the pane, including FTP/SFTP destinations."""
        if self.archive_file or not paths:
            return
        if self.remote:
            # External desktop/file-manager drops have no LunaCommander source
            # pane. Wrap each local path in a minimal source-pane adapter so the
            # normal TransferWorker can perform its existing local-to-remote
            # upload path (including recursive directories and move semantics).
            from types import SimpleNamespace
            remote_destination = str(destination_path or self.path)
            jobs = []
            remembered_conflict = None
            for raw_path in paths:
                source = Path(raw_path).expanduser()
                if not source.exists():
                    continue
                target = posixpath.join(remote_destination.rstrip('/') or '/', source.name)
                conflict = 'merge'
                if self.app.target_exists_for_pane(self, target):
                    if remembered_conflict is None:
                        conflict, remember = self.app.ask_conflict(source.name)
                        if remember and conflict in ('merge', 'replace', 'skip'):
                            remembered_conflict = conflict
                    else:
                        conflict = remembered_conflict
                    if conflict is None:
                        break
                    if conflict == 'skip':
                        continue
                source_pane = SimpleNamespace(
                    app=self.app, remote=None, archive_file=None, archive_inner='',
                    path=str(source.parent), load=lambda *_args, **_kwargs: None
                )
                worker = TransferWorker(source_pane, self, str(source), target,
                                        source.is_dir(), move, conflict)
                label = QLabel(source.name)
                progress = self.app.add_queue_label(label)
                if progress is not None:
                    worker.signals.progress.connect(progress.setValue)
                worker.signals.finished.connect(
                    lambda name, ok, error, w=worker, l=label, src=source_pane, dst=self:
                        self.app.transfer_finished(name, ok, error, w, l, src, dst)
                )
                jobs.append(worker)
            if jobs:
                self.app.transfer_queue.extend(jobs)
                self.app.statusBar().showMessage(
                    f'{len(jobs)} Einträge werden übertragen.' if self.app.language == 'de'
                    else f'{len(jobs)} items queued for transfer.'
                )
                self.app.start_next_transfer()
            return
        dst=Path(destination_path or self.path).expanduser().resolve()
        valid=[Path(x) for x in paths if x and Path(x).exists()]
        if not valid:
            return
        jobs=[]
        remembered_conflict=None
        for src in valid:
            target=dst/src.name
            try:
                if src.resolve() == target.resolve():
                    continue
            except OSError:
                pass
            conflict='merge'
            if target.exists():
                if remembered_conflict is None:
                    conflict, remember=self.app.ask_conflict(src.name)
                    if remember and conflict in ('merge','replace','skip'):
                        remembered_conflict=conflict
                else:
                    conflict=remembered_conflict
                if conflict is None:
                    break
                if conflict=='skip':
                    continue
            jobs.append((src,target,conflict))
        if not jobs:
            return
        # Keep a GUI-thread signal bridge alive for the complete background job.
        # QTimer.singleShot() called from a plain threading.Thread may target a
        # thread without a Qt event loop, leaving the completion callback unrun.
        import_signals = ImportSignals(self)

        def finish_import(result):
            cache_deltas, removed_paths, errors, moved_sources = result
            if cache_deltas or removed_paths:
                self.app._apply_size_cache_deltas(cache_deltas, removed_paths=removed_paths)

            # Refresh the destination pane and, for a cut/move, every pane that
            # currently displays a source directory. This also refreshes the
            # other pane if both panes happen to show the same directory.
            panes = (self.app.left, self.app.right)
            refreshed = set()
            for pane in panes:
                pane_path = os.path.realpath(pane.path) if not pane.remote and not pane.archive_file else None
                should_refresh = pane is self or (pane_path and pane_path in moved_sources)
                if should_refresh and pane_path not in refreshed:
                    pane.load(pane.path, remember=False)
                    if pane_path:
                        refreshed.add(pane_path)

            if errors:
                self.app.statusBar().showMessage('; '.join(errors))
            else:
                self.app.statusBar().showMessage(self.app.tr('ready'))
            import_signals.deleteLater()

        import_signals.finished.connect(finish_import)

        def work():
            errors=[]
            cache_deltas={}
            removed_paths=[]
            for src,target,conflict in jobs:
                source_before=TransferWorker.local_bytes(src)
                target_before=0
                merge_overwritten=0
                if conflict=='replace' and target.exists():
                    target_before=TransferWorker.local_bytes(target)
                elif conflict=='merge' and target.exists():
                    merge_overwritten=TransferWorker.matching_target_bytes(src,target)
                try:
                    if conflict=='replace' and target.exists():
                        shutil.rmtree(target) if target.is_dir() and not target.is_symlink() else target.unlink()
                    if move:
                        if src.is_dir() and target.exists() and conflict=='merge':
                            shutil.copytree(src,target,dirs_exist_ok=True)
                            shutil.rmtree(src)
                        else:
                            shutil.move(str(src), str(target))
                    elif src.is_dir():
                        shutil.copytree(src,target,dirs_exist_ok=True)
                    else:
                        shutil.copy2(src,target)
                    if conflict=='merge' and target.exists():
                        target_delta=source_before-merge_overwritten
                    else:
                        target_delta=source_before-target_before
                    if target_delta:
                        cache_deltas[str(target)]=cache_deltas.get(str(target),0)+target_delta
                    if move:
                        cache_deltas[str(src)]=cache_deltas.get(str(src),0)-source_before
                        if not src.exists() and source_before:
                            removed_paths.append(str(src))
                except Exception as e:
                    errors.append(f"{src.name}: {e}")
                    # A failed transfer can leave partial output. Reconcile only
                    # this target, not unrelated cached directories.
                    actual_delta=TransferWorker.local_bytes(target)-target_before
                    if actual_delta:
                        cache_deltas[str(target)]=cache_deltas.get(str(target),0)+actual_delta
                    if move:
                        source_after=TransferWorker.local_bytes(src)
                        source_delta=source_after-source_before
                        if source_delta:
                            cache_deltas[str(src)]=cache_deltas.get(str(src),0)+source_delta
                        if not src.exists() and source_before:
                            removed_paths.append(str(src))
            moved_sources = set()
            if move:
                for source in valid:
                    try:
                        moved_sources.add(os.path.realpath(str(source.parent)))
                    except OSError:
                        pass
            import_signals.finished.emit((cache_deltas, removed_paths, errors, moved_sources))
        threading.Thread(target=work, daemon=True).start()

    def context_menu(self,pos):
        self.app.active=self; it=self.tree.itemAt(pos)
        if it and not it.isSelected():
            self.tree.clearSelection()
            self.tree.setCurrentItem(it)
        m=QMenu(self)
        actions=[(self.app.tr('open'),lambda:self.activate(self.tree.currentItem()) if self.tree.currentItem() else None)]
        if it and not self.remote and not self.archive_file:
            row=it.data(0,Qt.UserRole)
            if row and row[0] != '..':
                link_action=m.addAction(self.app.tr('create_link'))
                link_action.triggered.connect(lambda checked=False,item=it:self.create_link(item))
            if row and not row[1]:
                open_with=m.addMenu(self.app.tr('open_with'))
                target=Path(self.target(row[0]))
                suggestions=self.app.open_with_suggestions(target)
                for app_name, program, remembered in suggestions:
                    label=(app_name + ('  ★' if remembered else ''))
                    action=open_with.addAction(label)
                    action.setToolTip(program)
                    action.triggered.connect(lambda checked=False,item=it,exe=program:self.launch_with_application(item,exe,True))
                if suggestions:
                    open_with.addSeparator()
                choose=open_with.addAction(self.app.tr('choose_application'))
                choose.triggered.connect(lambda checked=False,item=it:self.open_with_application(item))
        actions += [(self.app.tr('copy')+' → '+self.app.tr('open_other'),self.app.copy_other),(self.app.tr('move')+' → '+self.app.tr('move_other'),self.app.move_other),(self.app.tr('rename'),self.app.rename),(self.app.tr('delete'),self.app.delete),(self.app.tr('properties'),self.app.properties),(self.app.tr('new_folder'),self.app.new_folder),(self.app.tr('new_file'),self.app.new_file),(self.app.tr('cut'),self.app.cut),(self.app.tr('copy'),self.app.copy),(self.app.tr('paste'),lambda checked=False, dest=(str(Path(self.path).parent) if it and it.data(0,Qt.UserRole) and it.data(0,Qt.UserRole)[0]=='..' else (str(Path(self.path)/it.data(0,Qt.UserRole)[0]) if it and it.data(0,Qt.UserRole) and it.data(0,Qt.UserRole)[1] else self.path)), pane=self:self.app.paste(destination_path=dest,destination_pane=pane)),(self.app.tr('refresh'),lambda:self.load(self.path))]
        for label,fn in actions:
            a=m.addAction(label); a.triggered.connect(fn)
        m.addSeparator()
        archive_menu=m.addMenu(self.app.tr('archive'))
        pack_menu=archive_menu.addMenu(self.app.tr('pack'))
        for label,fmt in [(self.app.tr('create_zip'),'zip'),('TAR-Archiv erstellen','tar'),(self.app.tr('create_targz'),'tar.gz'),(self.app.tr('create_tarxz'),'tar.xz'),(self.app.tr('create_tarbz2'),'tar.bz2'),(self.app.tr('create_7z'),'7z'),(self.app.tr('create_rar'),'rar')]:
            a=pack_menu.addAction(label); a.triggered.connect(lambda checked=False,f=fmt:self.app.pack_selected(f))
        extract=archive_menu.addAction(self.app.tr('extract_here'))
        extract.triggered.connect(self.app.extract_selected)
        extract_to=archive_menu.addAction(self.app.tr('extract_to'))
        extract_to.triggered.connect(self.app.extract_selected_to)
        m.addSeparator()
        sort_menu=m.addMenu(self.app.tr('sort_by'))
        for field,key in [('name','sort_name'),('date','sort_date'),('size','sort_size'),('type','sort_type')]:
            field_menu=sort_menu.addMenu(self.app.tr(key))
            asc=field_menu.addAction(self.app.tr('ascending'))
            asc.triggered.connect(lambda checked=False,f=field:self.sort_entries(f,False))
            desc=field_menu.addAction(self.app.tr('descending'))
            desc.triggered.connect(lambda checked=False,f=field:self.sort_entries(f,True))
        self._context_menu_open=True
        try:
            m.exec(self.tree.viewport().mapToGlobal(pos))
        finally:
            self._context_menu_open=False
            # Ignore changes that happened while the menu was open; the next external
            # change will still be detected by the regular watcher.
            self._watch_snapshot=self._folder_snapshot()
    def create_link(self, item):
        """Create a symbolic link beside the selected local file or folder."""
        if not item or self.remote or self.archive_file or not self.path:
            return
        row=item.data(0,Qt.UserRole)
        if not row or row[0] == '..':
            return
        source=Path(self.target(row[0]))
        if not source.exists() and not source.is_symlink():
            QMessageBox.warning(self, self.app.tr('create_link'), self.app.tr('not_found'))
            return
        default_name=source.name + ' (Verknüpfung)'
        name=self.app.ask_name(self.app.tr('create_link'), self.app.tr('link_name'), default_name)
        if not name:
            return
        destination=Path(self.path) / name
        if destination.exists() or destination.is_symlink():
            QMessageBox.warning(self, self.app.tr('create_link'), self.app.tr('already_exists'))
            return
        try:
            os.symlink(os.path.abspath(source), destination, target_is_directory=source.is_dir())
            self.load(self.path)
        except OSError as exc:
            QMessageBox.critical(self, self.app.tr('create_link'), str(exc))

    def open_with_application(self, item):
        """Choose an executable, remember it for this extension and launch it."""
        if not item or self.remote or self.archive_file:
            return
        row=item.data(0,Qt.UserRole)
        if not row or row[1]:
            return
        target=Path(self.target(row[0]))
        program,_=QFileDialog.getOpenFileName(self, self.app.tr('open_with'), '/usr/bin', self.app.tr('application_filter')+' (*)')
        if program:
            self.launch_with_application(item,program,True)

    def launch_with_application(self, item, program, remember=True):
        if not item or self.remote or self.archive_file:
            return
        row=item.data(0,Qt.UserRole)
        if not row or row[1]:
            return
        target=Path(self.target(row[0])).resolve()
        try:
            parts=shlex.split(str(program))
            if not parts:
                raise ValueError('Leerer Programmaufruf')
            executable=shutil.which(parts[0]) or (parts[0] if os.path.isabs(parts[0]) else None)
            if not executable or not os.path.isfile(executable) or not os.access(executable,os.X_OK):
                raise FileNotFoundError(parts[0])
            args=parts[1:]
            # LunaPaket needs its explicit DEB-open mode.
            if target.suffix.lower()=='.deb' and Path(executable).name=='lunapaket' and '--open-deb' not in args:
                args.append('--open-deb')
            self.app.start_external_application(target, program)
            if remember:
                self.app.remember_open_with(target, program)
        except Exception as exc:
            QMessageBox.warning(self,self.app.tr('open_with'),
                self.app.tr('app_launch_error')+'\n'+str(exc))

    def back(self):
        if not self.history:
            return
        current = self.path
        previous = self.history.pop()
        self.forward_history.append(current)
        self.load(previous, False)

    def forward(self):
        if not self.forward_history:
            return
        current = self.path
        next_path = self.forward_history.pop()
        self.history.append(current)
        self.load(next_path, False)
    def up(self):
        if self.archive_file:
            if self.archive_inner:self.load_archive(self.archive_file,self.archive_inner.rsplit('/',1)[0] if '/' in self.archive_inner else '',False)
            else:self.back()
        else:self.load(posixpath.dirname(self.path.rstrip('/')) or '/' if self.remote else str(Path(self.path).parent))
    def home(self):
        # Each pane returns to its own configured startup folder, never the
        # left pane's folder (or the generic account home directory).
        self.archive_file = None
        self.archive_inner = ''
        if self.remote:
            self.load('/')
            return
        side = 'left' if self is self.app.left else 'right'
        start_folder = self.app.configured_folder('default_' + side)
        self.load(start_folder)
    def go(self):self.load(self.path_edit.text())



class ThumbnailSignals(QObject):
    ready = Signal(int, str, QImage)

class ThumbnailWorker(QRunnable):
    """Decode and scale image thumbnails off the GUI thread."""
    def __init__(self, generation, name, path):
        super().__init__()
        self.generation=generation
        self.name=name
        self.path=str(path)
        self.signals=ThumbnailSignals()

    def run(self):
        try:
            image=QImage(self.path)
            if not image.isNull():
                image=image.scaled(72,72,Qt.KeepAspectRatio,Qt.SmoothTransformation)
                self.signals.ready.emit(self.generation,self.name,image)
        except Exception:
            pass


class DuplicateScanSignals(QObject):
    progress = Signal(int, int)
    finished = Signal(list, bool, str)


class DuplicateScanWorker(QRunnable):
    """Find byte-identical regular files off the GUI thread using size + SHA-256."""
    def __init__(self, base, recursive=True, include_hidden=False, type_filter=''):
        super().__init__()
        self.base = str(base)
        self.recursive = bool(recursive)
        self.include_hidden = bool(include_hidden)
        # Accept extensions or shell-style patterns, separated by commas/semicolons/spaces.
        self.type_patterns = [part.strip().lower() for part in str(type_filter or '').replace(';', ',').replace(' ', ',').split(',') if part.strip()]
        self.cancel_event = threading.Event()
        self.signals = DuplicateScanSignals()

    def cancel(self):
        self.cancel_event.set()

    def run(self):
        import hashlib
        by_size = {}
        groups = []
        visited = 0
        try:
            def onerror(_error):
                return
            if self.recursive:
                walker = os.walk(self.base, onerror=onerror, followlinks=False)
            else:
                try:
                    entries = list(Path(self.base).iterdir())
                except OSError:
                    entries = []
                walker = [(self.base, [], [e.name for e in entries if e.is_file()])]
            for folder, dirs, files in walker:
                if self.cancel_event.is_set():
                    break
                if not self.include_hidden:
                    dirs[:] = [d for d in dirs if not d.startswith('.')]
                    files = [f for f in files if not f.startswith('.')]
                for name in files:
                    if self.cancel_event.is_set():
                        break
                    path = Path(folder) / name
                    try:
                        if self.type_patterns:
                            suffix = path.suffix.lower()
                            patterns = [p if p.startswith('*') else ('*' + p if p.startswith('.') else '*.' + p.lstrip('*')) for p in self.type_patterns]
                            if not any(__import__('fnmatch').fnmatch(name.lower(), pattern) for pattern in patterns):
                                continue
                        if path.is_symlink() or not path.is_file():
                            continue
                        size = path.stat().st_size
                        if size == 0:
                            # Empty files are valid duplicates and hash normally below.
                            pass
                        by_size.setdefault(size, []).append(str(path))
                        visited += 1
                        if visited % 100 == 0:
                            self.signals.progress.emit(visited, 0)
                    except OSError:
                        continue
            candidates = [paths for paths in by_size.values() if len(paths) > 1]
            for paths in candidates:
                if self.cancel_event.is_set():
                    break
                hashes = {}
                for path in paths:
                    if self.cancel_event.is_set():
                        break
                    try:
                        digest = hashlib.sha256()
                        with open(path, 'rb') as stream:
                            for chunk in iter(lambda: stream.read(1024 * 1024), b''):
                                if self.cancel_event.is_set():
                                    break
                                digest.update(chunk)
                        if not self.cancel_event.is_set():
                            hashes.setdefault(digest.hexdigest(), []).append(path)
                    except OSError:
                        continue
                for same in hashes.values():
                    if len(same) > 1:
                        groups.append(same)
            self.signals.finished.emit(groups, self.cancel_event.is_set(), '')
        except Exception as exc:
            self.signals.finished.emit([], self.cancel_event.is_set(), str(exc))


class SearchSignals(QObject):
    batch = Signal(list)
    finished = Signal(int, bool, str)


class SearchWorker(QRunnable):
    """Search the filesystem in a pool thread and stream result batches to the GUI."""
    def __init__(self, base, query, case_sensitive, whole_word, recursive,
                 include_hidden, masks, min_bytes, max_bytes, limit=1000):
        super().__init__()
        self.base = str(base)
        self.query = query
        self.case_sensitive = case_sensitive
        self.whole_word = whole_word
        self.recursive = recursive
        self.include_hidden = include_hidden
        self.masks = list(masks)
        self.min_bytes = min_bytes
        self.max_bytes = max_bytes
        self.limit = limit
        self.cancel_event = threading.Event()
        self.signals = SearchSignals()

    def cancel(self):
        self.cancel_event.set()

    def run(self):
        import fnmatch, re
        count = 0
        batch = []
        try:
            needle = self.query if self.case_sensitive else self.query.casefold()
            def matches_name(name):
                candidate = name if self.case_sensitive else name.casefold()
                if self.whole_word:
                    return re.search(r'(?<![\\w])' + re.escape(needle) + r'(?![\\w])', candidate) is not None
                if '*' in needle or '?' in needle:
                    return fnmatch.fnmatch(candidate, needle)
                return needle in candidate

            def walk_error(_error):
                # Permission-denied folders are skipped; the rest of the search continues.
                return

            if self.recursive:
                walker = os.walk(self.base, onerror=walk_error)
            else:
                try:
                    entries = list(Path(self.base).iterdir())
                except OSError:
                    entries = []
                walker = [(self.base,
                           [x.name for x in entries if x.is_dir()],
                           [x.name for x in entries if x.is_file()])]
            for folder, dirs, files in walker:
                if self.cancel_event.is_set():
                    break
                if not self.include_hidden:
                    dirs[:] = [name for name in dirs if not name.startswith('.')]
                    files = [name for name in files if not name.startswith('.')]
                for name, is_dir in [(name, True) for name in dirs] + [(name, False) for name in files]:
                    if self.cancel_event.is_set() or count >= self.limit:
                        break
                    if not matches_name(name):
                        continue
                    if not any(fnmatch.fnmatch(name.casefold(), mask.casefold()) for mask in self.masks):
                        continue
                    full = Path(folder) / name
                    try:
                        size = full.stat().st_size if not is_dir else 0
                    except OSError:
                        continue
                    if not is_dir and (size < self.min_bytes or
                                       (self.max_bytes is not None and size > self.max_bytes)):
                        continue
                    batch.append(str(full))
                    count += 1
                    if len(batch) >= 25:
                        self.signals.batch.emit(batch)
                        batch = []
                if count >= self.limit:
                    break
            if batch:
                self.signals.batch.emit(batch)
            self.signals.finished.emit(count, self.cancel_event.is_set(), '')
        except Exception as exc:
            self.signals.finished.emit(count, self.cancel_event.is_set(), str(exc))


class TransferSignals(QObject):
    progress = Signal(int)
    finished = Signal(str, bool, str)


class ImportSignals(QObject):
    # Emitted by the clipboard worker; connected slots run in the GUI thread.
    finished = Signal(object)
class DeleteWorker(QRunnable):
    def __init__(self, pane, name, is_dir):
        super().__init__(); self.pane=pane; self.name=name; self.is_dir=is_dir; self.signals=TransferSignals()
    def run(self):
        remote = getattr(self.pane, 'remote', None)
        locked = remote is not None and remote.proto in ('FTP', 'FTPS')
        if locked:
            remote.lock.acquire()
        try:
            self._run_delete()
        finally:
            if locked:
                remote.lock.release()

    def _run_delete(self):
        try:
            p=self.pane; path=p.target(self.name)
            if p.archive_file:
                member='/'.join(x for x in (p.archive_inner,self.name) if x)
                p.app.delete_archive_member(p.archive_file,member,self.is_dir)
            elif p.remote:
                p.remote.delete_tree(path, self.is_dir)
            elif self.is_dir: shutil.rmtree(path)
            else: Path(path).unlink()
            self.signals.progress.emit(100); self.signals.finished.emit(self.name,True,'')
        except Exception as e: self.signals.finished.emit(self.name,False,str(e))

class DeleteBatchWorker(QRunnable):
    """Delete a captured selection in one worker, avoiding fragile per-item queue chaining."""
    def __init__(self, pane, rows):
        super().__init__()
        self.pane=pane
        self.rows=list(rows)
        self.signals=TransferSignals()
    @staticmethod
    def count_local_files(path):
        """Count regular files before deletion; never follow symlinks."""
        path = Path(path)
        if path.is_symlink():
            return 0
        if path.is_file():
            return 1
        count = 1  # selected directory itself
        for current, dirs, files in os.walk(path, followlinks=False):
            safe_dirs = []
            for name in dirs:
                candidate = Path(current) / name
                if not candidate.is_symlink():
                    safe_dirs.append(name)
                    count += 1
            dirs[:] = safe_dirs
            for name in files:
                file_path = Path(current) / name
                try:
                    if not file_path.is_symlink() and file_path.is_file():
                        count += 1
                except OSError:
                    continue
        return count

    @staticmethod
    def count_local_bytes(path):
        """Return logical bytes removed, without following symbolic links."""
        path = Path(path)
        try:
            if path.is_symlink():
                return 0
            if path.is_file():
                return int(path.stat().st_size)
            total = 0
            for current, dirs, files in os.walk(path, followlinks=False):
                dirs[:] = [name for name in dirs
                           if not (Path(current) / name).is_symlink()]
                for name in files:
                    candidate = Path(current) / name
                    try:
                        if not candidate.is_symlink():
                            total += int(candidate.stat().st_size)
                    except OSError:
                        continue
            return total
        except OSError:
            return 0

    @staticmethod
    def count_archive_objects(archive_path, member, is_dir):
        """Count files and directory objects in an archive subtree."""
        archive_name = Path(archive_path).name.lower()
        member = member.strip('/')
        prefix = member + '/' if is_dir else member
        try:
            if archive_name.endswith('.zip'):
                with zipfile.ZipFile(archive_path) as archive:
                    names = [info.filename.replace('\\\\', '/').strip('/')
                             for info in archive.infolist() if info.filename.strip('/')]
            elif archive_name.endswith(('.tar','.tar.gz','.tgz','.tar.xz','.txz','.tar.bz2','.tbz2','.tar.zst')):
                with tarfile.open(archive_path, 'r:*') as archive:
                    names = [item.name.replace('\\\\', '/').strip('/')
                             for item in archive.getmembers()
                             if item.isfile() or item.isdir()]
            else:
                return 1 if not is_dir else 0
            if not is_dir:
                return 1
            objects = {member}
            for name in names:
                if name == member or name.startswith(prefix):
                    relative = name[len(prefix):] if name.startswith(prefix) else ''
                    parts = [part for part in relative.split('/') if part]
                    current = member
                    for part in parts[:-1] if '/' in relative else parts:
                        current += '/' + part
                        objects.add(current)
                    if relative:
                        objects.add(member + '/' + relative)
            return len(objects)
        except (OSError, tarfile.TarError, zipfile.BadZipFile):
            return 0

    def run(self):
        remote = getattr(self.pane, 'remote', None)
        locked = remote is not None and remote.proto in ('FTP', 'FTPS')
        if locked:
            remote.lock.acquire()
        try:
            self._run_delete_batch()
        finally:
            if locked:
                remote.lock.release()

    def _run_delete_batch(self):
        errors=[]
        self.deleted_count=0
        self.deleted_files=0
        self.deleted_folders=0
        self.deleted_bytes_by_path = {}
        total=len(self.rows)
        for index,(name,is_dir,_size) in enumerate(self.rows,1):
            try:
                pane=self.pane
                path=pane.target(name)

                # Calculate the file count BEFORE deleting the directory or
                # rewriting its archive. Counting afterwards always returned 0.
                if pane.archive_file:
                    member='/'.join(x for x in (pane.archive_inner,name) if x)
                    file_count=self.count_archive_objects(pane.archive_file,member,is_dir)
                elif pane.remote:
                    file_count=pane.remote.count_objects(path, is_dir)
                else:
                    file_count=self.count_local_files(path)
                    self.deleted_bytes_by_path[os.path.abspath(os.path.expanduser(str(path)))] = self.count_local_bytes(path)

                if pane.archive_file:
                    member='/'.join(x for x in (pane.archive_inner,name) if x)
                    pane.app.delete_archive_member(pane.archive_file,member,is_dir)
                elif pane.remote:
                    pane.remote.delete_tree(path, is_dir)
                elif is_dir:
                    shutil.rmtree(path)
                else:
                    Path(path).unlink()

                self.deleted_count += 1
                self.deleted_files += file_count
                if is_dir:
                    self.deleted_folders += 1
            except Exception as exc:
                errors.append(f'{name}: {exc}')
            self.signals.progress.emit(int(index*100/total))
        summary=f'{total} Einträge'
        self.signals.finished.emit(summary,not errors,'; '.join(errors))

class TransferWorker(QRunnable):
    def __init__(self, src, dst, source_path, target_path, is_dir, move, conflict='merge'):
        super().__init__(); self.src=src; self.dst=dst; self.source_path=source_path; self.target_path=target_path; self.is_dir=is_dir; self.move=move; self.conflict=conflict; self.signals=TransferSignals(); self.total_bytes=0; self.done_bytes=0
        self.archive_file=src.archive_file if not src.remote else None
        self.archive_member='/'.join(x for x in (src.archive_inner, Path(source_path.split('!/')[-1]).name) if x) if self.archive_file else ''
    def count_source_objects(self):
        if not self.is_dir:
            return 1
        if self.archive_file:
            base = self.archive_member.strip('/')
            prefix = base + '/' if base else ''
            archive_name = self.archive_file.name.lower()
            count = 0
            try:
                if archive_name.endswith('.zip'):
                    with zipfile.ZipFile(self.archive_file) as archive:
                        for info in archive.infolist():
                            raw = info.filename.replace('\\\\', '/').strip('/')
                            if raw.startswith(prefix) and raw[len(prefix):] and not info.is_dir():
                                count += 1
                elif archive_name.endswith(('.tar','.tar.gz','.tgz','.tar.xz','.txz','.tar.bz2','.tbz2','.tar.zst')):
                    with tarfile.open(self.archive_file, 'r:*') as archive:
                        for member in archive.getmembers():
                            raw = member.name.replace('\\\\', '/').strip('/')
                            if raw.startswith(prefix) and raw[len(prefix):] and member.isfile():
                                count += 1
                else:
                    return 0
                return count
            except (OSError, tarfile.TarError, zipfile.BadZipFile):
                return 0
        if self.src.remote:
            # Remote directories must be counted too; returning zero made
            # successful FTP/FTPS/SFTP transfers leave the action status at
            # 'Bereit' even though the queue showed the item as finished.
            remote = self.src.remote
            def count_remote(path, is_root=False):
                total = 1 if is_root else 0
                for child_name, child_is_dir, _child_size in remote.list(path):
                    if child_name in ('.', '..'):
                        continue
                    total += 1
                    if child_is_dir:
                        total += count_remote(posixpath.join(path, child_name), False)
                return total
            if not self.is_dir:
                return 1
            return count_remote(self.source_path, True)
        count = 1  # the selected top-level directory itself
        for current, dirs, files in os.walk(self.source_path, followlinks=False):
            safe_dirs = []
            for name in dirs:
                candidate = Path(current) / name
                if not candidate.is_symlink():
                    safe_dirs.append(name)
                    count += 1
            dirs[:] = safe_dirs
            for name in files:
                try:
                    if not (Path(current) / name).is_symlink():
                        count += 1
                except OSError:
                    continue
        return count

    @staticmethod
    def local_bytes(path):
        path = Path(path)
        try:
            if path.is_symlink():
                return 0
            if path.is_file():
                return int(path.stat().st_size)
            if not path.is_dir():
                return 0
            total = 0
            for current, dirs, files in os.walk(path, followlinks=False):
                base = Path(current)
                dirs[:] = [name for name in dirs if not (base / name).is_symlink()]
                for filename in files:
                    item = base / filename
                    try:
                        if not item.is_symlink():
                            total += int(item.stat().st_size)
                    except OSError:
                        continue
            return total
        except OSError:
            return 0

    @staticmethod
    def matching_target_bytes(source, target):
        """Count only destination files that a local directory merge overwrites."""
        source = Path(source)
        target = Path(target)
        if source.is_file() and not source.is_symlink():
            candidate = target
            try:
                return int(candidate.stat().st_size) if candidate.is_file() and not candidate.is_symlink() else 0
            except OSError:
                return 0
        total = 0
        if not source.is_dir() or source.is_symlink():
            return 0
        for current, dirs, files in os.walk(source, followlinks=False):
            base = Path(current)
            dirs[:] = [name for name in dirs if not (base / name).is_symlink()]
            relative = base.relative_to(source)
            target_dir = target / relative
            for filename in files:
                incoming = base / filename
                if incoming.is_symlink():
                    continue
                existing = target_dir / filename
                try:
                    if existing.is_file() and not existing.is_symlink():
                        total += int(existing.stat().st_size)
                except OSError:
                    continue
        return total

    def finish_cache_metrics(self, source_bytes, target_before, target_was_local,
                             target_delta_hint=None, success=False):
        """Record only the changed source/target subtree, including partial writes."""
        self.cache_deltas = {}
        self.cache_removed_paths = []
        if target_was_local:
            target = Path(self.target_path)
            if success and target_delta_hint is not None:
                delta = int(target_delta_hint)
            else:
                delta = self.local_bytes(target) - int(target_before or 0)
            if delta:
                self.cache_deltas[str(target)] = delta
            if not target.exists() and target_before:
                self.cache_removed_paths.append(str(target))
        if self.move and not self.src.remote and not self.src.archive_file:
            source = Path(self.source_path)
            if success and not source.exists():
                source_delta = -int(source_bytes or 0)
            else:
                source_delta = self.local_bytes(source) - int(source_bytes or 0)
            if source_delta:
                self.cache_deltas[str(source)] = self.cache_deltas.get(str(source), 0) + source_delta
            if not source.exists() and source_bytes:
                self.cache_removed_paths.append(str(source))

    def run(self):
        # A complete FTP/FTPS transfer is one control-channel transaction.
        # Lock every participating remote for the entire job so folder refreshes
        # and other transfers cannot interleave between CWD/RETR/STOR/DELE calls.
        remotes = []
        for pane in (self.src, self.dst):
            remote = getattr(pane, 'remote', None)
            if remote is not None and remote.proto in ('FTP', 'FTPS') and remote not in remotes:
                remotes.append(remote)
        remotes.sort(key=id)
        acquired = []
        try:
            for remote in remotes:
                remote.lock.acquire()
                acquired.append(remote.lock)
            self._run_locked()
        finally:
            for lock in reversed(acquired):
                lock.release()

    def _run_locked(self):
        name=posixpath.basename(self.source_path.rstrip('/')) or Path(self.source_path).name
        source_bytes = 0
        target_was_local = not self.dst.remote and not self.dst.archive_file
        target_before = 0
        target_delta_hint = None
        if target_was_local:
            target = Path(self.target_path)
            if self.conflict == 'replace' and target.exists():
                target_before = self.local_bytes(target)
            elif target.exists() and self.conflict == 'merge' and not self.src.remote and not self.archive_file:
                target_before = 0
            elif target.exists():
                target_before = self.local_bytes(target)
        try:
            if self.src.remote and self.dst.remote: raise RuntimeError(self.tr('server_copy_unavailable'))
            self.object_count = self.count_source_objects()
            self.total_bytes = self.measure_total()
            source_bytes = int(self.total_bytes or 0)
            exists = self.target_exists()
            if target_was_local and not self.src.remote and not self.archive_file:
                if exists and self.conflict == 'merge':
                    overwritten = self.matching_target_bytes(self.source_path, self.target_path)
                    target_delta_hint = source_bytes - overwritten
                else:
                    target_delta_hint = source_bytes - int(target_before or 0)
            if exists and self.conflict == 'skip':
                self.signals.finished.emit(name, True, 'Übersprungen – Ziel existiert bereits.'); return
            if exists and self.conflict == 'replace':
                self.remove_target()
            if self.dst.archive_file and self.archive_file:
                self.copy_archive_to_archive()
                if self.move: self.src.app.delete_archive_member(self.archive_file,self.archive_member,self.is_dir)
            elif self.dst.archive_file:
                if self.move and self.src.remote: raise RuntimeError('Verschieben von einem entfernten Server in ein Archiv wird nicht unterstützt.')
                self.copy_into_archive()
                if self.move:
                    if self.src.archive_file:
                        self.src.app.delete_archive_member(self.archive_file,self.archive_member,self.is_dir)
                    else:
                        shutil.rmtree(self.source_path) if self.is_dir else os.unlink(self.source_path)
            elif self.archive_file:
                self.copy_from_archive()
                if self.move: self.src.app.delete_archive_member(self.archive_file,self.archive_member,self.is_dir)
            elif self.src.remote: self.remote_to_local(self.source_path,self.target_path,self.is_dir)
            elif self.dst.remote: self.local_to_remote(self.source_path,self.target_path,self.is_dir)
            elif self.is_dir:
                if exists and self.conflict == 'merge':
                    self.copy_local_tree(Path(self.source_path),Path(self.target_path),merge=True)
                else: self.copy_local_tree(Path(self.source_path),Path(self.target_path),merge=False)
            else:
                Path(self.target_path).parent.mkdir(parents=True,exist_ok=True); self.copy_local_file(Path(self.source_path),Path(self.target_path))
            if self.move and not self.archive_file and not self.dst.archive_file:
                if self.src.remote: self.remove_remote(self.source_path,self.is_dir)
                else: shutil.rmtree(self.source_path) if self.is_dir else os.unlink(self.source_path)
            self.finish_cache_metrics(source_bytes, target_before, target_was_local, target_delta_hint, True)
            self.signals.progress.emit(100)
            self.signals.finished.emit(name,True,'')
        except Exception as e:
            self.finish_cache_metrics(source_bytes, target_before, target_was_local, None, False)
            self.signals.finished.emit(name,False,str(e))
    def archive_entries(self):
        """Return (name, is_dir, size) entries relative to the selected archive folder."""
        archive=self.archive_file; base=self.archive_member.strip('/')
        prefix=base+'/' if base else ''
        name=archive.name.lower(); found={}
        if name.endswith('.zip'):
            with zipfile.ZipFile(archive) as z:
                for info in z.infolist():
                    raw=info.filename.replace('\\','/').strip('/')
                    if not raw.startswith(prefix): continue
                    rel=raw[len(prefix):]
                    if not rel: continue
                    first=rel.split('/',1)[0]
                    isdir='/' in rel or info.is_dir()
                    found[first]=(isdir,0 if isdir else info.file_size)
        elif name.endswith(('.tar','.tar.gz','.tgz','.tar.xz','.txz','.tar.bz2','.tbz2','.tar.zst')):
            with tarfile.open(archive,'r:*') as t:
                for m in t.getmembers():
                    raw=m.name.replace('\\','/').strip('/')
                    if not raw.startswith(prefix): continue
                    rel=raw[len(prefix):]
                    if not rel: continue
                    first=rel.split('/',1)[0]; isdir='/' in rel or m.isdir()
                    if isdir or m.isfile(): found[first]=(isdir,0 if isdir else m.size)
        else:
            tool=shutil.which('7zz') or shutil.which('7z')
            if not tool: raise RuntimeError('Für dieses Archiv wird 7zip benötigt.')
            r=subprocess.run([tool,'l','-slt',str(archive)],capture_output=True,text=True)
            if r.returncode: raise RuntimeError(r.stderr or 'Archiv kann nicht gelesen werden.')
            current={}
            for line in r.stdout.splitlines()+['']:
                if not line.strip():
                    raw=current.get('Path','').replace('\\','/').strip('/')
                    if raw.startswith(prefix):
                        rel=raw[len(prefix):]
                        if rel:
                            first=rel.split('/',1)[0]; d='/' in rel or current.get('Folder')=='+'
                            found[first]=(d,0 if d else int(current.get('Size','0') or 0))
                    current={}
                elif ' = ' in line:
                    k,v=line.split(' = ',1); current[k]=v
        return [(n,d,z) for n,(d,z) in found.items()]

    def archive_stream(self, member):
        """Yield a member's bytes without creating a bogus filesystem archive path."""
        low=self.archive_file.name.lower()
        if low.endswith('.zip'):
            with zipfile.ZipFile(self.archive_file) as z, z.open(member,'r') as f:
                while True:
                    b=f.read(1024*1024)
                    if not b: break
                    yield b
        elif low.endswith(('.tar','.tar.gz','.tgz','.tar.xz','.txz','.tar.bz2','.tbz2','.tar.zst')):
            with tarfile.open(self.archive_file,'r:*') as t:
                f=t.extractfile(member)
                if f is None: raise RuntimeError('Archivdatei kann nicht gelesen werden: '+member)
                with f:
                    while True:
                        b=f.read(1024*1024)
                        if not b: break
                        yield b
        else:
            tool=shutil.which('7zz') or shutil.which('7z')
            if not tool: raise RuntimeError('Für dieses Archiv wird 7zip benötigt.')
            proc=subprocess.Popen([tool,'x','-so',str(self.archive_file),member],stdout=subprocess.PIPE,stderr=subprocess.PIPE)
            try:
                while True:
                    b=proc.stdout.read(1024*1024)
                    if not b: break
                    yield b
                err=proc.stderr.read().decode(errors='replace')
                if proc.wait()!=0: raise RuntimeError(err or 'Datei konnte nicht aus dem Archiv gelesen werden.')
            finally:
                if proc.poll() is None: proc.kill()

    def write_archive_member(self, member, target):
        if self.dst.remote:
            if self.dst.remote.proto=='SFTP':
                target.parent if isinstance(target,Path) else None
                parent=posixpath.dirname(str(target))
                try: self.dst.remote.client.makedirs(parent,exist_ok=True)
                except Exception: pass
                with self.dst.remote.client.open(str(target),'wb') as out:
                    for block in self.archive_stream(member): out.write(block); self.report_bytes(len(block))
            else:
                parent,name=posixpath.split(str(target)); old=self.dst.remote.client.pwd()
                try:
                    self.dst.remote.client.cwd(parent or '/')
                    import io
                    data=b''.join(self.archive_stream(member))
                    self.dst.remote.client.storbinary('STOR '+name,io.BytesIO(data),1024*1024)
                    self.report_bytes(len(data))
                finally: self.dst.remote.client.cwd(old)
        else:
            target=Path(target); target.parent.mkdir(parents=True,exist_ok=True)
            with target.open('wb') as out:
                for block in self.archive_stream(member): out.write(block); self.report_bytes(len(block))

    def copy_into_archive(self):
        """Add a local file/folder to the currently opened destination archive."""
        archive=self.dst.archive_file
        low=archive.name.lower()
        source=Path(self.source_path)
        member=self.target_path.replace('\\','/').strip('/')
        if not source.exists(): raise FileNotFoundError(str(source))
        if low.endswith('.zip'):
            with zipfile.ZipFile(archive,'a',compression=zipfile.ZIP_DEFLATED,allowZip64=True) as z:
                if source.is_dir():
                    for root,dirs,files in os.walk(source):
                        rel=Path(root).relative_to(source).as_posix()
                        arc_root=member.rstrip('/')
                        folder_name=arc_root if rel=='.' else arc_root+'/'+rel
                        if not dirs and not files: z.writestr(folder_name.rstrip('/')+'/', '')
                        for d in dirs:
                            dp=folder_name+'/'+d
                            z.writestr(dp.rstrip('/')+'/', '')
                        for f in files:
                            fp=Path(root)/f; z.write(fp,folder_name+'/'+f)
                else: z.write(source,member)
        elif low.endswith(('.tar','.tar.gz','.tgz','.tar.xz','.txz','.tar.bz2','.tbz2','.tar.zst')):
            import tempfile
            suffix=''.join(archive.suffixes) or '.tar'
            fd,tmp=tempfile.mkstemp(prefix='lunacommander-archive-',suffix=suffix,dir=str(archive.parent)); os.close(fd)
            try:
                mode='w:gz' if low.endswith(('.tar.gz','.tgz')) else 'w:xz' if low.endswith(('.tar.xz','.txz')) else 'w:bz2' if low.endswith(('.tar.bz2','.tbz2')) else 'w' if low.endswith('.tar') else None
                if mode is None: raise RuntimeError('Das Hinzufügen zu diesem TAR-Kompressionsformat wird nicht unterstützt.')
                with tarfile.open(archive,'r:*') as old, tarfile.open(tmp,mode) as new:
                    for info in old.getmembers():
                        if info.isdir(): new.addfile(info)
                        elif info.isfile():
                            stream=old.extractfile(info)
                            if stream is not None:
                                with stream: new.addfile(info,stream)
                    new.add(source,arcname=member,recursive=True)
                os.replace(tmp,archive)
            finally:
                if os.path.exists(tmp): os.unlink(tmp)
        elif low.endswith(('.7z','.rar')):
            tool=shutil.which('7zz') or shutil.which('7z')
            if not tool: raise RuntimeError('Zum Schreiben dieses Archivs wird 7-Zip benötigt.')
            if low.endswith('.rar'): raise RuntimeError('RAR-Archive können mit den freien Debian-Werkzeugen nicht zuverlässig erweitert werden. Bitte ZIP, 7z oder TAR verwenden.')
            r=subprocess.run([tool,'a','-y',str(archive),str(source)],cwd=str(source.parent),capture_output=True,text=True)
            if r.returncode not in (0,1): raise RuntimeError(r.stderr or r.stdout or 'Datei konnte nicht ins Archiv übernommen werden.')
        else: raise RuntimeError('Dieses Archivformat unterstützt das Hinzufügen hier nicht.')
        self.signals.progress.emit(100)

    def copy_archive_to_archive(self):
        # Stage through a temporary folder; all archive I/O stays in this worker thread.
        import tempfile
        original_source=self.source_path; original_target=self.target_path
        with tempfile.TemporaryDirectory(prefix='lunacommander-archive-transfer-') as temp:
            staged=Path(temp)/Path(self.archive_member).name
            self.target_path=str(staged)
            self.copy_from_archive()
            self.source_path=str(staged)
            self.target_path=original_target
            self.copy_into_archive()
        self.source_path=original_source; self.target_path=original_target

    def copy_from_archive(self):
        base=self.archive_member.strip('/')
        if not self.is_dir:
            self.write_archive_member(base,self.target_path); return
        # Enumerate all descendants and recreate the selected folder tree at destination.
        low=self.archive_file.name.lower(); files=[]; dirs=set()
        if low.endswith('.zip'):
            with zipfile.ZipFile(self.archive_file) as z:
                items=[(i.filename.replace('\\','/').strip('/'),i.is_dir(),i.file_size) for i in z.infolist()]
        elif low.endswith(('.tar','.tar.gz','.tgz','.tar.xz','.txz','.tar.bz2','.tbz2','.tar.zst')):
            with tarfile.open(self.archive_file,'r:*') as t:
                items=[(m.name.replace('\\','/').strip('/'),m.isdir(),m.size) for m in t.getmembers() if m.isdir() or m.isfile()]
        else:
            tool=shutil.which('7zz') or shutil.which('7z')
            if not tool: raise RuntimeError('Für dieses Archiv wird 7zip benötigt.')
            r=subprocess.run([tool,'l','-slt',str(self.archive_file)],capture_output=True,text=True)
            if r.returncode: raise RuntimeError(r.stderr or 'Archiv kann nicht gelesen werden.')
            items=[]; cur={}
            for line in r.stdout.splitlines()+['']:
                if not line.strip():
                    n=cur.get('Path','').replace('\\','/').strip('/')
                    if n: items.append((n,cur.get('Folder')=='+',int(cur.get('Size','0') or 0)))
                    cur={}
                elif ' = ' in line:
                    k,v=line.split(' = ',1); cur[k]=v
        prefix=base+'/'
        for n,isdir,size in items:
            if n==base and isdir: continue
            if not n.startswith(prefix): continue
            rel=n[len(prefix):]
            if not rel: continue
            parts=rel.split('/')
            for i in range(1,len(parts)):
                dirs.add('/'.join(parts[:i]))
            if isdir: dirs.add(rel)
            else: files.append((n,rel,size))
        if self.dst.remote:
            root=str(self.target_path).rstrip('/')
            if self.dst.remote.proto=='SFTP':
                try:self.dst.remote.client.makedirs(root,exist_ok=True)
                except Exception:pass
            else:
                old=self.dst.remote.client.pwd()
                try:self.dst.remote.client.cwd(root)
                except Exception:self.dst.remote.client.mkd(root)
                finally:self.dst.remote.client.cwd(old)
            for rel in sorted(dirs,key=lambda x:x.count('/')):
                dest=posixpath.join(root,rel)
                if self.dst.remote.proto=='SFTP':
                    try:self.dst.remote.client.makedirs(dest,exist_ok=True)
                    except Exception:pass
                else:
                    old=self.dst.remote.client.pwd()
                    try:self.dst.remote.client.cwd(dest)
                    except Exception:
                        parent,name=posixpath.split(dest); self.dst.remote.client.cwd(parent or '/'); self.dst.remote.client.mkd(name)
                    finally:self.dst.remote.client.cwd(old)
            for full,rel,size in files:self.write_archive_member(full,posixpath.join(root,rel))
        else:
            root=Path(self.target_path); root.mkdir(parents=True,exist_ok=True)
            for rel in dirs:(root/rel).mkdir(parents=True,exist_ok=True)
            for full,rel,size in files:self.write_archive_member(full,root/rel)

    def copy_local_file(self,source,target):
        target.parent.mkdir(parents=True,exist_ok=True)
        with open(source,'rb') as inp, open(target,'wb') as out:
            while True:
                block=inp.read(1024*1024)
                if not block: break
                out.write(block); self.report_bytes(len(block))
        shutil.copystat(source,target,follow_symlinks=False)
    def copy_local_tree(self,source,target,merge=False):
        target.mkdir(parents=True,exist_ok=True)
        for child in source.iterdir():
            dest=target/child.name
            if child.is_dir() and not child.is_symlink():
                if dest.exists() and not dest.is_dir(): raise FileExistsError(str(dest))
                self.copy_local_tree(child,dest,merge=True)
            else:
                if dest.exists() and not merge: raise FileExistsError(str(dest))
                self.copy_local_file(child,dest)
    def measure_total(self):
        try:
            if self.src.remote:
                if not self.is_dir:
                    if self.src.remote.proto == 'SFTP': return int(self.src.remote.client.stat(self.source_path).st_size or 0)
                    return int(self.src.remote.client.size(self.source_path) or 0)
                total=0
                for name,is_dir,size in self.src.remote.list(self.source_path):
                    if name!='..':
                        child=posixpath.join(self.source_path,name)
                        total += self.measure_remote(child,is_dir)
                return total
            root=Path(self.source_path)
            if root.is_file(): return root.stat().st_size
            return sum(f.stat().st_size for f in root.rglob('*') if f.is_file() and not f.is_symlink())
        except Exception: return 0
    def measure_remote(self,path,is_dir):
        remote=self.src.remote
        if not is_dir:
            try: return int(remote.client.stat(path).st_size or 0) if remote.proto=='SFTP' else int(remote.client.size(path) or 0)
            except Exception: return 0
        total=0
        for name,d,size in remote.list(path):
            if name!='..': total += self.measure_remote(posixpath.join(path,name),d)
        return total
    def report_bytes(self,count):
        if self.total_bytes<=0: return
        self.done_bytes += max(0,int(count))
        self.signals.progress.emit(min(99,int(self.done_bytes*100/self.total_bytes)))
    def target_exists(self):
        if self.dst.remote:
            try:
                if self.dst.remote.proto == 'SFTP': self.dst.remote.client.stat(self.target_path)
                else:
                    parent,name=posixpath.split(self.target_path.rstrip('/'))
                    try:
                        old=self.dst.remote.client.pwd(); self.dst.remote.client.cwd(parent or '/')
                        try: self.dst.remote.client.sendcmd('MLST '+name)
                        finally: self.dst.remote.client.cwd(old)
                    except Exception:
                        return any(row[0] == name for row in self.dst.remote.list(parent or '/'))
            except Exception: return False
            return True
        if self.dst.archive_file:
            return self.archive_destination_exists()
        return Path(self.target_path).exists()
    def archive_destination_exists(self):
        archive=self.dst.archive_file; wanted=self.target_path.strip('/')
        low=archive.name.lower()
        if low.endswith('.zip'):
            with zipfile.ZipFile(archive) as z: return any(i.filename.rstrip('/')==wanted or i.filename.rstrip('/').startswith(wanted+'/') for i in z.infolist())
        if low.endswith(('.tar','.tar.gz','.tgz','.tar.xz','.txz','.tar.bz2','.tbz2','.tar.zst')):
            with tarfile.open(archive,'r:*') as t: return any(m.name.rstrip('/')==wanted or m.name.rstrip('/').startswith(wanted+'/') for m in t.getmembers())
        tool=shutil.which('7zz') or shutil.which('7z')
        if tool:
            r=subprocess.run([tool,'l','-slt',str(archive)],capture_output=True,text=True)
            return any(line.startswith('Path = ') and line[7:].strip('/')==wanted for line in r.stdout.splitlines())
        return False
    def remove_target(self):
        if self.dst.archive_file:
            raise RuntimeError('Einträge in Archiven werden nicht automatisch überschrieben. Bitte zuerst den vorhandenen Eintrag entfernen oder umbenennen.')
        if self.dst.remote:
            remote=self.dst.remote
            try:
                if remote.proto=='SFTP': mode=remote.client.stat(self.target_path).st_mode
                else:
                    parent,name=posixpath.split(self.target_path.rstrip('/')); old=remote.client.pwd(); remote.client.cwd(parent or '/')
                    try: isdir=False; remote.client.cwd(name); remote.client.cwd('..'); isdir=True
                    except Exception: pass
                    finally: remote.client.cwd(old)
                    mode=None
                if remote.proto=='SFTP':
                    import stat as statmod
                    if statmod.S_ISDIR(mode):
                        for item in remote.client.listdir_attr(self.target_path): self._remove_remote_path(posixpath.join(self.target_path,item.filename),statmod.S_ISDIR(item.st_mode))
                        remote.client.rmdir(self.target_path)
                    else: remote.client.remove(self.target_path)
                elif isdir:
                    for name2,d,_ in remote.list(self.target_path):
                        if name2!='..': self._remove_remote_path(posixpath.join(self.target_path,name2),d)
                    remote.rmdir(self.target_path)
                else: remote.client.delete(self.target_path)
            except Exception as exc: raise RuntimeError('Vorhandenes Ziel konnte nicht ersetzt werden: '+str(exc))
        else:
            target=Path(self.target_path)
            if target.is_dir() and not target.is_symlink(): shutil.rmtree(target)
            else: target.unlink()
    def _remove_remote_path(self,path,is_dir):
        remote=self.dst.remote
        if is_dir:
            for item in remote.client.listdir_attr(path):
                import stat as statmod
                self._remove_remote_path(posixpath.join(path,item.filename),statmod.S_ISDIR(item.st_mode))
            remote.client.rmdir(path)
        else: remote.client.remove(path)
    def remote_to_local(self,rpath,lpath,is_dir):
        remote=self.src.remote
        if is_dir:
            Path(lpath).mkdir(parents=True,exist_ok=True)
            for name,d,size in remote.list(rpath):
                if name!='..': self.remote_to_local(posixpath.join(rpath,name),str(Path(lpath)/name),d)
        else:
            Path(lpath).parent.mkdir(parents=True,exist_ok=True)
            if remote.proto=='SFTP':
                size=int(remote.client.stat(rpath).st_size or 0); remote.client.get(rpath,lpath,callback=lambda done,total:self.signals.progress.emit(min(99,int((self.done_bytes+done)*100/self.total_bytes))) if self.total_bytes else None); self.done_bytes+=size
            else:
                with open(lpath,'wb') as f:
                    def cb(block):
                        f.write(block); self.report_bytes(len(block))
                    remote.client.retrbinary('RETR '+rpath,cb,blocksize=65536)
    def _ftp_ensure_directory(self, path):
        """Create a remote FTP directory tree using cwd/mkd, not absolute MKD paths."""
        client=self.dst.remote.client
        path=str(path or '.')
        old=client.pwd()
        try:
            if path.startswith('/'):
                client.cwd('/')
            parts=[part for part in path.replace('\\','/').split('/') if part not in ('', '.')]
            for part in parts:
                if part=='..':
                    client.cwd('..')
                    continue
                try:
                    client.cwd(part)
                except Exception:
                    try: client.mkd(part)
                    except Exception:
                        # Another process may have created it between cwd and mkd.
                        client.cwd(part)
                    else:
                        client.cwd(part)
        finally:
            try: client.cwd(old)
            except Exception: pass

    def _ftp_store_file(self, local_path, remote_path):
        """Upload in the destination directory; many FTP servers reject absolute STOR paths."""
        client=self.dst.remote.client
        parent,name=posixpath.split(str(remote_path).rstrip('/'))
        if not name:
            raise RuntimeError('Ungültiger FTP-Zieldateiname: '+str(remote_path))
        old=client.pwd()
        try:
            client.cwd(parent or '.')
            with open(local_path,'rb') as stream:
                client.storbinary('STOR '+name,stream,blocksize=65536,
                                  callback=lambda block:self.report_bytes(len(block)))
        finally:
            try: client.cwd(old)
            except Exception: pass

    def local_to_remote(self,lpath,rpath,is_dir):
        remote=self.dst.remote
        if is_dir:
            if remote.proto=='SFTP':
                try: remote.client.mkdir(rpath)
                except Exception:
                    remote.client.stat(rpath)
            else:
                self._ftp_ensure_directory(rpath)
            for child in Path(lpath).iterdir():
                self.local_to_remote(str(child),posixpath.join(rpath,child.name),child.is_dir() and not child.is_symlink())
        elif remote.proto=='SFTP':
            size=Path(lpath).stat().st_size
            remote.client.put(lpath,rpath,callback=lambda done,total:self.signals.progress.emit(min(99,int((self.done_bytes+done)*100/self.total_bytes))) if self.total_bytes else None)
            self.done_bytes+=size
        else:
            parent=posixpath.dirname(str(rpath))
            self._ftp_ensure_directory(parent or '.')
            self._ftp_store_file(lpath,rpath)
    def remove_remote(self,rpath,is_dir):
        remote=self.src.remote
        if is_dir:
            for name,d,size in remote.list(rpath):
                if name!='..': self.remove_remote(posixpath.join(rpath,name),d)
            remote.rmdir(rpath)
        elif remote.proto=='SFTP': remote.client.remove(rpath)
        else: remote.client.delete(rpath)

class BatchTransferSignals(QObject):
    item_started = Signal(int)
    item_finished = Signal(int, str, bool, str)
    finished = Signal(str, bool, str)


class BatchTransferWorker(QRunnable):
    """Run a captured multi-selection as one sequential background job.

    Keeping the whole batch in one QRunnable avoids fragile re-queuing of
    individual QRunnables after each item finishes. Every item is attempted,
    even if an earlier item fails.
    """
    def __init__(self, entries):
        super().__init__()
        self.entries = entries
        self.signals = BatchTransferSignals()

    def run(self):
        all_ok = True
        failures = []
        for index, (worker, label) in enumerate(self.entries):
            self.signals.item_started.emit(index)
            result = []
            def relay(name, ok, error, i=index, result=result):
                result.append((name, ok, error))
                self.signals.item_finished.emit(i, name, ok, error)
            worker.signals.finished.connect(relay, Qt.DirectConnection)
            try:
                worker.run()
            except Exception as exc:
                result.append((label.text(), False, str(exc)))
                self.signals.item_finished.emit(index, label.text(), False, str(exc))
            if not result or not result[-1][1]:
                all_ok = False
                if result and result[-1][2]:
                    failures.append(result[-1][2])
        self.signals.finished.emit(
            'Mehrfachauswahl', all_ok,
            '; '.join(failures)
        )


class PaneFolderSizesSignals(QObject):
    finished = Signal(str, object, int, str)


class PaneFolderSizesWorker(QRunnable):
    """Calculate immediate subfolder sizes off the GUI thread."""
    def __init__(self, folder):
        super().__init__()
        self.folder = str(folder)
        self.signals = PaneFolderSizesSignals()

    def run(self):
        try:
            root = Path(self.folder)
            sizes = {}
            total_folder_bytes = 0
            for child in root.iterdir():
                try:
                    if child.is_dir() and not child.is_symlink():
                        sizes[child.name] = 0
                except OSError:
                    continue
            for current, dirs, files in os.walk(root, followlinks=False):
                current_path = Path(current)
                dirs[:] = [name for name in dirs
                           if not (current_path / name).is_symlink()]
                try:
                    relative = current_path.relative_to(root)
                except ValueError:
                    continue
                top_folder = relative.parts[0] if relative.parts else None
                if top_folder not in sizes:
                    continue
                for name in files:
                    try:
                        file_path = current_path / name
                        if file_path.is_symlink():
                            continue
                        byte_count = file_path.stat().st_size
                        sizes[top_folder] += byte_count
                        total_folder_bytes += byte_count
                    except OSError:
                        continue
            self.signals.finished.emit(self.folder, sizes, total_folder_bytes, '')
        except Exception as exc:
            self.signals.finished.emit(self.folder, {}, 0, str(exc))


class DirectoryStatsSignals(QObject):
    finished = Signal(object, str)


class DirectoryStatsWorker(QRunnable):
    """Collect directory contents and recursive size without blocking the GUI."""
    def __init__(self, folder):
        super().__init__()
        self.folder = str(folder)
        self.signals = DirectoryStatsSignals()

    def run(self):
        try:
            root = Path(self.folder)
            entries = []
            total_files = 0
            total_dirs = 0
            total_bytes = 0
            allocated_bytes = 0
            errors = 0

            try:
                children = sorted(root.iterdir(), key=lambda x: (not x.is_dir(), x.name.casefold()))
            except OSError as exc:
                self.signals.finished.emit({}, str(exc))
                return

            for child in children:
                try:
                    st = child.lstat()
                    is_dir = child.is_dir() and not child.is_symlink()
                    entries.append({
                        'name': child.name,
                        'is_dir': is_dir,
                        'size': st.st_size if not is_dir else 0,
                    })
                except OSError:
                    errors += 1

            for current, dirs, files in os.walk(root, followlinks=False):
                dirs[:] = [name for name in dirs if not (Path(current) / name).is_symlink()]
                total_dirs += len(dirs)
                total_files += len(files)
                for name in files:
                    try:
                        file_stat = (Path(current) / name).stat()
                        total_bytes += file_stat.st_size
                        allocated_bytes += getattr(file_stat, 'st_blocks', 0) * 512 or file_stat.st_size
                    except OSError:
                        errors += 1

            result = {
                'entries': entries,
                'direct_dirs': sum(1 for item in entries if item['is_dir']),
                'direct_files': sum(1 for item in entries if not item['is_dir']),
                'total_dirs': total_dirs,
                'total_files': total_files,
                'total_bytes': total_bytes,
                'allocated_bytes': allocated_bytes,
                'errors': errors,
            }
            self.signals.finished.emit(result, '')
        except Exception as exc:
            self.signals.finished.emit({}, str(exc))


class PermissionSignals(QObject):
    finished = Signal(int, int, str)


class PermissionWorker(QRunnable):
    """Apply POSIX permissions in the background, optionally recursively."""
    def __init__(self, target, mode, recursive=False, owner='', group=''):
        super().__init__()
        self.target = str(target)
        self.mode = int(mode)
        self.recursive = bool(recursive)
        self.owner = owner.strip()
        self.group = group.strip()
        self.signals = PermissionSignals()

    def run(self):
        import pwd, grp
        changed = 0
        errors = 0
        try:
            uid = -1
            gid = -1
            if self.owner:
                try:
                    uid = int(self.owner) if self.owner.isdigit() else pwd.getpwnam(self.owner).pw_uid
                except (KeyError, ValueError):
                    self.signals.finished.emit(0, 1, f'Unknown user: {self.owner}')
                    return
            if self.group:
                try:
                    gid = int(self.group) if self.group.isdigit() else grp.getgrnam(self.group).gr_gid
                except (KeyError, ValueError):
                    self.signals.finished.emit(0, 1, f'Unknown group: {self.group}')
                    return

            target = Path(self.target)
            paths = [target]
            if self.recursive and target.is_dir() and not target.is_symlink():
                for current, dirs, files in os.walk(target, followlinks=False):
                    dirs[:] = [name for name in dirs if not (Path(current) / name).is_symlink()]
                    paths.extend(Path(current) / name for name in dirs)
                    paths.extend(Path(current) / name for name in files
                                 if not (Path(current) / name).is_symlink())

            for item in paths:
                try:
                    if uid != -1 or gid != -1:
                        current = item.lstat()
                        desired_uid = current.st_uid if uid == -1 else uid
                        desired_gid = current.st_gid if gid == -1 else gid
                        if desired_uid != current.st_uid or desired_gid != current.st_gid:
                            os.chown(item, desired_uid, desired_gid, follow_symlinks=False)
                    if not item.is_symlink():
                        os.chmod(item, self.mode, follow_symlinks=False)
                    changed += 1
                except (OSError, NotImplementedError):
                    errors += 1
            self.signals.finished.emit(changed, errors, '')
        except Exception as exc:
            self.signals.finished.emit(changed, errors + 1, str(exc))


class Main(QMainWindow):
    # Bridge worker-thread notifications to GUI-thread slots before touching widgets.
    queue_item_started_bridge = Signal(int, object, bool)
    queue_item_finished_bridge = Signal(int, str, bool, str, object)
    queue_batch_finished_bridge = Signal(str, bool, str, object, object, object)
    def __init__(self):
        super().__init__()
        self.queue_item_started_bridge.connect(self.transfer_batch_item_started)
        self.queue_item_finished_bridge.connect(self.transfer_batch_item_finished)
        self.queue_batch_finished_bridge.connect(self.transfer_batch_finished)
        self.language='de'; self.setWindowTitle(self.tr('about_version')); self.resize(1532,900); self.setMinimumSize(1082,680); self.active=None; self.clip=None; self.clip_source_path=None; self.dark=True; self.click_mode='double'; self.config_path=Path.home()/'.config/lunacommander/settings.json'; self.config={}; self.load_config(); self.language=self.config.get('language','de')
        self._restoring_column_widths=True; self.left=Pane(self,'left'); self.right=Pane(self,'right'); self.active=self.left
        # Restore each pane's sort mode before loading the startup folders.
        for pane, side in ((self.left, 'left'), (self.right, 'right')):
            pane.sort_field = self.config.get(f'sort_{side}_field', 'name')
            pane.sort_descending = bool(self.config.get(f'sort_{side}_descending', False))
        self.restore_column_widths()
        for pane in (self.left, self.right):
            pane.tree.header().sectionResized.connect(
                lambda logical, old, new, p=pane: self.on_column_resized(p, logical, new))
        self._restoring_column_widths=False
        self.restore_start_folders(); self.thread_pool=QThreadPool.globalInstance(); self.transfer_busy=False; self.transfer_queue=[]; self.queue_labels=[]
        split=QSplitter(); split.addWidget(self.left); split.addWidget(self.right); split.setSizes([620,620])
        central=QWidget(); lay=QVBoxLayout(central); lay.setContentsMargins(8,8,8,8)
        # The top actions are placed in a normal horizontal layout instead of
        # QToolBar's size-hint based layout. Equal stretch factors make every
        # button share the full available width, with no unused strip at right.
        top_bar=QWidget(); top_bar.setObjectName('topActionBar')
        top_layout=QHBoxLayout(top_bar); top_layout.setContentsMargins(0,0,0,0); top_layout.setSpacing(2)
        toolbar_actions=[
            ('new_folder','SP_FileDialogNewFolder',self.new_folder),('copy','SP_FileIcon',self.copy_other),('move','SP_ArrowForward',self.move_other),('delete','SP_TrashIcon',self.delete),('refresh','SP_BrowserReload',self.refresh),('ftp','SP_DriveNetIcon',lambda:self.connect_remote('FTP')),('sftp','SP_DriveNetIcon',lambda:self.connect_remote('SFTP')),('ftps','SP_DriveNetIcon',lambda:self.connect_remote('FTPS')),('disconnect','SP_DialogCancelButton',self.disconnect),('search','SP_FileDialogContentsView',self.search_files),('duplicates','SP_FileDialogListView',self.find_duplicates),('settings','SP_FileDialogInfoView',self.settings_dialog)
        ]
        self.toolbar_actions=[]; self.toolbar_buttons=[]
        for key,icon_name,fn in toolbar_actions:
            base_icon = self.style().standardIcon(getattr(QStyle,icon_name))
            if key == 'rename':
                base_icon = tinted_standard_icon(self.style(), getattr(QStyle,icon_name), '#e8f2ff')
            elif key == 'disconnect':
                base_icon = tinted_standard_icon(self.style(), getattr(QStyle,icon_name), '#ff5555')
            a=QAction(base_icon,self.tr(key),self); a.triggered.connect(fn)
            b=QToolButton(); b.setDefaultAction(a); b.setToolButtonStyle(Qt.ToolButtonTextUnderIcon); b.setIconSize(QSize(24,24))
            b.setSizePolicy(QSizePolicy.Expanding,QSizePolicy.Preferred); b.setMinimumWidth(0); b.setMinimumHeight(52)
            b.setObjectName('topActionButton'); top_layout.addWidget(b,1); self.toolbar_actions.append((a,key)); self.toolbar_buttons.append(b)
        lay.addWidget(top_bar)
        lay.addWidget(split,1)
        split.setMinimumHeight(300)
        self.function_bar=QWidget(); self.function_layout=QHBoxLayout(self.function_bar)
        self.function_layout.setContentsMargins(0,5,0,5); self.function_layout.setSpacing(5)
        function_defs=[
            ('help','SP_DialogHelpButton',self.show_help),('properties','SP_MessageBoxInformation',self.properties),('view','SP_FileDialogContentsView',self.view_selected),('edit','SP_FileDialogDetailedView',self.edit_selected),('copy','SP_FileIcon',self.copy_other),('move','SP_ArrowForward',self.move_other),('new_folder','SP_FileDialogNewFolder',self.new_folder),('delete','SP_TrashIcon',self.delete),('rename','SP_FileDialogDetailedView',self.rename),('exit','SP_DialogCloseButton',self.close)
        ]
        self.function_buttons=[]
        for i,(key,icon_name,fn) in enumerate(function_defs,1):
            label=f'F{i} {self.tr(key)}'; b=QPushButton(label)
            function_icon = self.style().standardIcon(getattr(QStyle,icon_name))
            if key == 'rename':
                function_icon = tinted_standard_icon(self.style(), getattr(QStyle,icon_name), '#e8f2ff')
            b.setIcon(function_icon); b.setIconSize(QSize(20,20)); b.setObjectName('functionKey'); b.setMinimumHeight(44); b.setMinimumWidth(100); b.setToolTip(label)
            b.clicked.connect(fn); self.function_layout.addWidget(b,1); self.function_buttons.append(b)
            shortcut=QAction(self); shortcut.setShortcut(QKeySequence(f'F{i}')); shortcut.setShortcutContext(Qt.ApplicationShortcut)
            shortcut.triggered.connect(fn); self.addAction(shortcut)
        lay.addWidget(self.function_bar)
        self.queue_label=QLabel('📦  '+self.tr('queue')); lay.addWidget(self.queue_label)
        self.queue_area=QWidget(); self.queue_layout=QVBoxLayout(self.queue_area)
        self.queue_layout.setContentsMargins(0,0,0,0); self.queue_layout.setSpacing(3)
        self.queue_labels=[]; self.queue_next_index=0
        for slot in range(2):
            row=QWidget(); row.setFixedHeight(25); box=QHBoxLayout(row); box.setContentsMargins(4,0,4,0); box.setSpacing(8)
            title=QLabel(self.tr('ready')); title.setMinimumWidth(220); title.setMaximumWidth(420)
            progress=QProgressBar(); progress.setRange(0,100); progress.setValue(0); progress.setTextVisible(True); progress.setFormat('%p%'); progress.setFixedHeight(18)
            box.addWidget(title); box.addWidget(progress,1)
            self.queue_layout.addWidget(row); self.queue_labels.append((row,title,progress))
        self.queue_area.setMinimumHeight(58); self.queue_area.setMaximumHeight(58); lay.addWidget(self.queue_area)
        self.setCentralWidget(central); self.statusBar().showMessage('Bereit')
        self.last_action_status = self.tr('ready')
        self.status_stats_actions = QLabel()
        self.status_stats_actions.setMinimumWidth(0)
        self.status_stats_actions.setSizePolicy(QSizePolicy.Fixed, QSizePolicy.Preferred)
        self.status_stats_actions.setText(self._status_prefix() + self.last_action_status)
        self._fit_action_status_width()
        self.left.tree.itemSelectionChanged.connect(self.update_status_stats)
        self.right.tree.itemSelectionChanged.connect(self.update_status_stats)
        self.status_stats_left=QLabel(); self.status_stats_right=QLabel()
        for label in (self.status_stats_actions, self.status_stats_left, self.status_stats_right):
            label.setMinimumWidth(0)
            label.setTextInteractionFlags(Qt.TextSelectableByMouse)
        self.status_stats_left.setSizePolicy(QSizePolicy.Ignored, QSizePolicy.Preferred)
        self.status_stats_right.setSizePolicy(QSizePolicy.Ignored, QSizePolicy.Preferred)
        self.status_stats_left.setAlignment(Qt.AlignVCenter | Qt.AlignLeft)
        self.status_stats_right.setAlignment(Qt.AlignVCenter | Qt.AlignLeft)
        self.statusBar().addPermanentWidget(self.status_stats_actions, 0)
        self.statusBar().addPermanentWidget(self.status_stats_left, 1)
        self.statusBar().addPermanentWidget(self.status_stats_right, 1)
        self.statusBar().setSizeGripEnabled(False)
        self.update_status_stats()
        self._external_drives = []
        self._external_drive_timer = QTimer(self)
        self._external_drive_timer.setInterval(1800)
        self._external_drive_timer.timeout.connect(self.refresh_external_drives)
        self._external_drive_timer.start()
        QTimer.singleShot(250, self.refresh_external_drives)
        # Apply the saved file-icon size after both panes have been created.
        # This prevents the startup default from replacing the user's selection.
        self.left.apply_file_icon_size(reload_items=False)
        self.right.apply_file_icon_size(reload_items=False)
        self.make_menu(); self.setStyleSheet(self.stylesheet())
        self.click_mode=self.config.get('click_mode','double'); self.apply_language()
    def _status_prefix(self):
        return {'de': 'Status: ', 'en': 'Status: ', 'fr': 'État : ',
                'it': 'Stato: ', 'nl': 'Status: '}.get(self.language, 'Status: ')

    def _fit_action_status_width(self):
        label = getattr(self, 'status_stats_actions', None)
        if label is None:
            return
        # QLabel.sizeHint() can remain constrained by its previous fixed width.
        # Measure the text directly so even a short state such as "Bereit" is
        # never clipped after a longer rename message.
        metrics = label.fontMetrics()
        # Reserve enough room for a three-digit transfer count even when the
        # current message is shorter (for example, "11 Objekte verschoben").
        # This prevents the action text from being squeezed when the count grows.
        lang = self.language if self.language in ('de', 'en', 'fr', 'it', 'nl') else 'de'
        samples = {
            'de': 'Status: 100 Objekte verschoben',
            'en': 'Status: 100 objects moved',
            'fr': 'État : 100 objets déplacé(s)',
            'it': 'Stato: 100 oggetti spostati',
            'nl': 'Status: 100 objecten verplaatst',
        }
        current_width = metrics.horizontalAdvance(label.text())
        reserve_width = metrics.horizontalAdvance(samples[lang])
        width = max(82, current_width, reserve_width) + 18
        label.setMinimumWidth(width)
        label.setMaximumWidth(width)
        label.setFixedWidth(width)

    def set_action_status(self, action, files=0, folders=0, detail=''):
        """Show only the most recently completed file operation."""
        if action == 'ready':
            message = {'de': 'Bereit', 'en': 'Ready', 'fr': 'Prêt',
                       'it': 'Pronto', 'nl': 'Gereed'}.get(self.language, 'Bereit')
        elif action == 'rename':
            if files:
                message = {
                    'de': 'umbenannt',
                    'en': 'renamed',
                    'fr': 'renommé(s)',
                    'it': 'rinominato/i',
                    'nl': 'hernoemd'
                }.get(self.language, 'umbenannt')
                message = f"{files} {message}"
            else:
                message = {'de': 'Umbenannt', 'en': 'Renamed',
                           'fr': 'Renommé', 'it': 'Rinominato',
                           'nl': 'Hernoemd'}.get(self.language, 'Umbenannt')
        elif action in ('archive_pack', 'archive_extract'):
            messages = {
                'de': {'archive_pack': '1 Archiv gepackt', 'archive_extract': '1 Archiv entpackt'},
                'en': {'archive_pack': '1 archive packed', 'archive_extract': '1 archive extracted'},
                'fr': {'archive_pack': '1 archive compressée', 'archive_extract': '1 archive extraite'},
                'it': {'archive_pack': '1 archivio compresso', 'archive_extract': '1 archivio estratto'},
                'nl': {'archive_pack': '1 archief ingepakt', 'archive_extract': '1 archief uitgepakt'},
            }
            lang = self.language if self.language in messages else 'en'
            message = messages[lang][action]
        elif action in ('create_folder', 'create_file'):
            defaults = {
                'create_folder': {'de': 'Ordner erstellt', 'en': 'Folder created'},
                'create_file': {'de': 'Datei erstellt', 'en': 'File created'}
            }
            message = detail or defaults.get(action, {}).get(self.language, defaults.get(action, {}).get('en', 'Action completed'))
        elif action in ('copy', 'move', 'delete'):
            verbs = {
                'de': {'copy': 'kopiert', 'move': 'verschoben', 'delete': 'gelöscht'},
                'en': {'copy': 'copied', 'move': 'moved', 'delete': 'deleted'},
                'fr': {'copy': 'copié(s)', 'move': 'déplacé(s)', 'delete': 'supprimé(s)'},
                'it': {'copy': 'copiati', 'move': 'spostati', 'delete': 'eliminati'},
                'nl': {'copy': 'gekopieerd', 'move': 'verplaatst', 'delete': 'verwijderd'}
            }
            lang = self.language if self.language in verbs else 'en'
            noun = {'de': 'Objekt', 'en': 'object', 'fr': 'objet',
                    'it': 'oggetto', 'nl': 'object'}.get(lang, 'Objekt')
            noun_plural = {'de': 'Objekte', 'en': 'objects', 'fr': 'objets',
                           'it': 'oggetti', 'nl': 'objecten'}.get(lang, 'Objekte')
            count = int(files or 0) + int(folders or 0)
            message = (f"{count} {noun if count == 1 else noun_plural} "
                       f"{verbs[lang][action]}") if count else detail or 'Aktion abgeschlossen'
        self.last_action_status = message
        if hasattr(self, 'status_stats_actions'):
            self.status_stats_actions.setText(self._status_prefix() + message)
            # Keep the action field wide enough for the complete current message.
            # Both pane-statistic labels continue sharing the remaining space.
            self._fit_action_status_width()
            self.status_stats_actions.setToolTip(self.status_stats_actions.text())
            self.status_stats_actions.updateGeometry()
            self.statusBar().updateGeometry()

    def _size_cache_db(self):
        """Persistent cache for recursive folder sizes (survives restarts)."""
        path = Path.home() / '.config' / 'lunacommander' / 'size_cache.db'
        path.parent.mkdir(parents=True, exist_ok=True)
        with sqlite3.connect(path, timeout=5) as db:
            db.execute("""CREATE TABLE IF NOT EXISTS folder_sizes (
                path TEXT PRIMARY KEY, scanned_at REAL NOT NULL, root_mtime REAL,
                sizes_json TEXT NOT NULL, total_bytes INTEGER NOT NULL
            )""")
        return path

    def _read_size_cache(self, folder):
        try:
            db_path = self._size_cache_db()
            with sqlite3.connect(db_path, timeout=5) as db:
                row = db.execute(
                    'SELECT scanned_at, root_mtime, sizes_json, total_bytes FROM folder_sizes WHERE path=?',
                    (folder,)).fetchone()
            if not row:
                return None
            return {'scanned_at': float(row[0]), 'root_mtime': row[1],
                    'sizes': json.loads(row[2]), 'total': int(row[3])}
        except (OSError, sqlite3.Error, ValueError, TypeError):
            return None

    def _write_size_cache(self, folder, sizes, total_bytes):
        try:
            root_mtime = Path(folder).stat().st_mtime
            db_path = self._size_cache_db()
            with sqlite3.connect(db_path, timeout=5) as db:
                db.execute("""INSERT INTO folder_sizes(path, scanned_at, root_mtime, sizes_json, total_bytes)
                    VALUES(?,?,?,?,?) ON CONFLICT(path) DO UPDATE SET
                    scanned_at=excluded.scanned_at, root_mtime=excluded.root_mtime,
                    sizes_json=excluded.sizes_json, total_bytes=excluded.total_bytes""",
                    (folder, time.time(), root_mtime, json.dumps(sizes), int(total_bytes)))
        except (OSError, sqlite3.Error, TypeError):
            pass

    @staticmethod
    def _local_tree_bytes(path):
        """Measure one changed local item only; never walk unrelated cache roots."""
        path = Path(path)
        try:
            if path.is_symlink():
                return 0
            if path.is_file():
                return int(path.stat().st_size)
            if not path.is_dir():
                return 0
            total = 0
            for current, dirs, files in os.walk(path, followlinks=False):
                base = Path(current)
                dirs[:] = [name for name in dirs if not (base / name).is_symlink()]
                for name in files:
                    item = base / name
                    try:
                        if not item.is_symlink():
                            total += int(item.stat().st_size)
                    except OSError:
                        continue
            return total
        except OSError:
            return 0

    def _apply_size_cache_deltas(self, deltas=None, removed_paths=(), renamed_paths=None, created_paths=()):
        """Update only cache aggregates touched by completed filesystem operations.

        Each cache row stores recursive bytes per first-level directory plus a
        total. Deltas are applied to the matching first-level bucket and total;
        unrelated rows are left byte-for-byte untouched.
        """
        deltas = {str(Path(p).expanduser().resolve(strict=False)): int(v)
                  for p, v in (deltas or {}).items() if p and int(v or 0) != 0}
        removed = [str(Path(p).expanduser().resolve(strict=False)) for p in removed_paths if p]
        renamed_paths = renamed_paths or {}
        created = [str(Path(p).expanduser().resolve(strict=False)) for p in created_paths if p]
        if not deltas and not removed and not renamed_paths and not created:
            return
        try:
            db_path = self._size_cache_db()
            with sqlite3.connect(db_path, timeout=10) as db:
                rows = db.execute('SELECT path, sizes_json, total_bytes FROM folder_sizes').fetchall()
                for cached_path, sizes_json, total_bytes in rows:
                    root = Path(cached_path)
                    try:
                        sizes = json.loads(sizes_json)
                        total = int(total_bytes)
                    except (TypeError, ValueError):
                        continue
                    changed = False
                    purge = False
                    for removed_path in removed:
                        gone = Path(removed_path)
                        try:
                            rel = gone.relative_to(root)
                            if not rel.parts:
                                purge = True
                                continue
                            if rel.parts:
                                first = rel.parts[0]
                                if len(rel.parts) == 1:
                                    sizes.pop(first, None)
                                else:
                                    sizes[first] = max(0, int(sizes.get(first, 0)))
                                changed = True
                        except ValueError:
                            try:
                                root.relative_to(gone)
                                purge = True
                            except ValueError:
                                pass
                    if purge:
                        db.execute('DELETE FROM folder_sizes WHERE path=?', (cached_path,))
                        continue
                    for changed_path, delta in deltas.items():
                        item = Path(changed_path)
                        try:
                            root.relative_to(item)
                            if item.is_dir():
                                # A changed directory may contain this cached root,
                                # including a cache rooted at that exact directory.
                                # Purge only that affected subtree's row.
                                purge = True
                                continue
                        except ValueError:
                            pass
                        try:
                            rel = item.relative_to(root)
                        except ValueError:
                            continue
                        if not rel.parts:
                            # A cached root itself changed. Its contents cannot
                            # be represented by a simple child delta.
                            continue
                        first = rel.parts[0]
                        if len(rel.parts) == 1 and item.is_dir():
                            sizes[first] = max(0, int(sizes.get(first, 0)) + delta)
                        elif first in sizes:
                            sizes[first] = max(0, int(sizes[first]) + delta)
                        total = max(0, total + delta)
                        changed = True
                    for created_path in created:
                        item = Path(created_path)
                        try:
                            rel = item.relative_to(root)
                        except ValueError:
                            continue
                        if len(rel.parts) == 1:
                            if item.is_dir():
                                sizes.setdefault(item.name, 0)
                            changed = True
                    for old_path, new_path in renamed_paths.items():
                        old = Path(old_path)
                        newp = Path(new_path)
                        try:
                            rel = old.relative_to(root)
                            if len(rel.parts) == 1:
                                if rel.parts[0] in sizes:
                                    sizes[newp.name] = sizes.pop(rel.parts[0])
                                changed = True
                        except ValueError:
                            # Nested cache rows are migrated to the new path below.
                            pass
                    if purge:
                        db.execute('DELETE FROM folder_sizes WHERE path=?', (cached_path,))
                    elif changed:
                        try:
                            root_mtime = root.stat().st_mtime
                        except OSError:
                            root_mtime = None
                        db.execute('UPDATE folder_sizes SET scanned_at=?, root_mtime=?, sizes_json=?, total_bytes=? WHERE path=?',
                                   (time.time(), root_mtime, json.dumps(sizes), total, cached_path))
                # A rename changes cached path identities for nested roots.
                for old_path, new_path in renamed_paths.items():
                    old_text = str(Path(old_path).resolve(strict=False))
                    new_text = str(Path(new_path).resolve(strict=False))
                    exact = db.execute('SELECT 1 FROM folder_sizes WHERE path=?', (old_text,)).fetchone()
                    if exact:
                        db.execute('UPDATE OR REPLACE folder_sizes SET path=? WHERE path=?', (new_text, old_text))
                    nested = db.execute('SELECT path FROM folder_sizes WHERE path LIKE ?',
                                        (old_text.rstrip(os.sep) + os.sep + '%',)).fetchall()
                    for row in nested:
                        suffix = row[0][len(old_text):]
                        db.execute('UPDATE OR REPLACE folder_sizes SET path=? WHERE path=?', (new_text + suffix, row[0]))
        except (OSError, sqlite3.Error, ValueError, TypeError):
            pass

        # Update both live panes from the same deltas; never clear unrelated data.
        for pane in (getattr(self, 'left', None), getattr(self, 'right', None)):
            if pane is None or pane.remote or pane.archive_file or not pane.path:
                continue
            try:
                root = Path(pane.path).resolve()
            except (OSError, RuntimeError):
                continue
            # Keep a second pane open inside a renamed directory attached to
            # the new path instead of leaving it pointed at a stale location.
            renamed_pane = False
            for old_path, new_path in renamed_paths.items():
                old_root = Path(old_path)
                try:
                    suffix = root.relative_to(old_root)
                    new_root = Path(new_path) / suffix
                    if new_root.is_dir():
                        pane.load(str(new_root), remember=False)
                        root = new_root.resolve()
                        renamed_pane = True
                        break
                except ValueError:
                    continue
            if renamed_pane:
                continue
            sizes = dict(getattr(pane, '_folder_sizes', {}) or {})
            for removed_path in removed:
                gone = Path(removed_path)
                try:
                    rel = gone.relative_to(root)
                    if len(rel.parts) == 1:
                        sizes.pop(rel.parts[0], None)
                except ValueError:
                    pass
            for changed_path, delta in deltas.items():
                item = Path(changed_path)
                try:
                    rel = item.relative_to(root)
                except ValueError:
                    continue
                if rel.parts:
                    first = rel.parts[0]
                    if len(rel.parts) == 1 and item.is_dir():
                        sizes[first] = max(0, int(sizes.get(first, 0)) + delta)
                    elif first in sizes:
                        sizes[first] = max(0, int(sizes[first]) + delta)
            for created_path in created:
                item = Path(created_path)
                try:
                    rel = item.relative_to(root)
                    if len(rel.parts) == 1 and item.is_dir():
                        sizes.setdefault(item.name, 0)
                except ValueError:
                    pass
            for old_path, new_path in renamed_paths.items():
                try:
                    rel = Path(old_path).relative_to(root)
                    if len(rel.parts) == 1 and rel.parts[0] in sizes:
                        sizes[Path(new_path).name] = sizes.pop(rel.parts[0])
                except ValueError:
                    pass
            pane._folder_sizes = sizes
            pane._folder_size_generation = getattr(pane, '_folder_size_generation', 0) + 1
            pane._folder_size_scan_path = str(root)
            pane._folder_size_worker = None
            # If the pane itself is inside a changed directory, its own cached
            # aggregate may have changed; refresh only this displayed subtree.
            if any((root == Path(changed) or root.is_relative_to(Path(changed)))
                   for changed in list(deltas) + removed):
                pane._folder_sizes = {}
                pane._folder_size_scan_path = None
                if root.is_dir():
                    self._start_pane_folder_size_scan(pane)
        self.update_status_stats()

    def _apply_size_cache_delete_delta(self, deleted_bytes_by_path):
        """Subtract deleted byte counts from affected aggregates only."""
        if not deleted_bytes_by_path:
            return
        deltas = {path: -int(size or 0) for path, size in deleted_bytes_by_path.items()}
        self._apply_size_cache_deltas(deltas, removed_paths=deleted_bytes_by_path.keys())

    def _start_pane_folder_size_scan(self, pane):
        """Use persistent cached sizes immediately and refresh stale entries in background."""
        if pane.remote or pane.archive_file or not pane.path:
            return
        folder = str(Path(pane.path).resolve())
        # The filesystem root is special: recursively walking it would scan the
        # complete disk (including mounted devices). Its size is shown as the
        # filesystem's used space in update_status_stats() instead.
        if folder == str(Path(folder).anchor):
            pane._folder_sizes = {}
            pane._folder_size_total = 0
            pane._folder_size_scan_path = folder
            return
        try:
            if not Path(folder).is_dir():
                return
        except OSError:
            return

        cached = self._read_size_cache(folder)
        if cached:
            pane._folder_sizes = cached['sizes']
            pane._folder_size_total = cached['total']
            pane._folder_size_scan_path = folder
            # Refresh after five minutes; cached values remain visible while the
            # background scan runs. The cache is intentionally persistent.
            if time.time() - cached['scanned_at'] < 300:
                return
        elif getattr(pane, '_folder_size_scan_path', None) != folder:
            pane._folder_sizes = {}
            pane._folder_size_total = 0

        if getattr(pane, '_folder_size_worker', None) is not None:
            return
        pane._folder_size_scan_path = folder
        worker = PaneFolderSizesWorker(folder)
        pane._folder_size_worker = worker
        generation = getattr(pane, '_folder_size_generation', 0)
        def finished(scan_path, sizes, total_bytes, error, target=pane, scan_generation=generation, scan_worker=worker):
            # Discard results from scans that were overtaken by a filesystem mutation.
            if getattr(target, '_folder_size_generation', 0) != scan_generation:
                if getattr(target, '_folder_size_worker', None) is scan_worker:
                    target._folder_size_worker = None
                self.update_status_stats()
                return
            if not error:
                self._write_size_cache(scan_path, sizes, total_bytes)
            if str(Path(target.path).resolve()) == scan_path:
                if not error:
                    target._folder_sizes = sizes
                    target._folder_size_total = total_bytes
                target._folder_size_worker = None
                self.update_status_stats()
            else:
                target._folder_size_worker = None
        worker.signals.finished.connect(finished)
        QThreadPool.globalInstance().start(worker)

    def update_status_stats(self):
        """Show recursive folder sizes without blocking the file-manager interface."""
        def pane_text(pane, side):
            if not pane.remote and not pane.archive_file:
                self._start_pane_folder_size_scan(pane)
            files = folders = total = 0
            folder_sizes = getattr(pane, "_folder_sizes", {})
            for index in range(pane.tree.topLevelItemCount()):
                item = pane.tree.topLevelItem(index)
                data = item.data(0, Qt.UserRole)
                if not data or data[0] == '..':
                    continue
                if data[1]:
                    folders += 1
                    total += int(folder_sizes.get(data[0], 0))
                else:
                    files += 1
                    total += int(data[2] or 0)
            selected = pane.tree.selectedItems()
            sel_count = sel_size = 0
            for item in selected:
                data = item.data(0, Qt.UserRole)
                if not data or data[0] == '..':
                    continue
                sel_count += 1
                if data[1]:
                    sel_size += int(folder_sizes.get(data[0], 0))
                else:
                    sel_size += int(data[2] or 0)
            unit = self.config.get('size_unit', 'auto')
            if pane.remote:
                free_value = "Remote"
            else:
                try:
                    disk_usage = shutil.disk_usage(pane.path)
                    free_value = format_file_size(disk_usage.free, unit)
                    if str(Path(pane.path).resolve()) == str(Path(pane.path).anchor):
                        total = disk_usage.used
                except OSError:
                    free_value = "–"
            prefix = "Links" if side == "left" else "Rechts"
            result = (f"{prefix}: {files} Dateien · {folders} Ordner · "
                      f"{format_file_size(total, unit)}")
            if sel_count:
                result += (f" · Markiert: {sel_count} "
                           f"({format_file_size(sel_size, unit)})")
            result += f" · Frei: {free_value}"
            return result
        if not hasattr(self, 'status_stats_left'):
            return
        self.status_stats_left.setText(pane_text(self.left, 'left'))
        self.status_stats_right.setText(pane_text(self.right, 'right'))
        self.status_stats_left.setToolTip(
            f"{self.left.path} — {self.status_stats_left.text()}")
        self.status_stats_right.setToolTip(
            f"{self.right.path} — {self.status_stats_right.text()}")

    def _read_external_drives(self):
        """Return mounted removable/USB partitions, excluding system boot disks."""
        try:
            result = subprocess.run(
                ["lsblk", "--json", "-p", "-o",
                 "NAME,PATH,TYPE,RM,TRAN,LABEL,MOUNTPOINTS,PKNAME"],
                capture_output=True, text=True, timeout=5, check=True)
            tree = json.loads(result.stdout).get("blockdevices", [])
        except (OSError, subprocess.SubprocessError, ValueError, json.JSONDecodeError):
            return []

        def is_removable(value):
            # lsblk may encode RM as a string ("0"/"1"); bool("0") is True.
            if isinstance(value, bool):
                return value
            if isinstance(value, (int, float)):
                return value == 1
            return str(value or "").strip().lower() in {"1", "yes", "true"}

        # Protect the whole physical disk containing / or /boot/firmware.
        # This matters on Raspberry Pi systems booted from an SD card or USB SSD:
        # the kernel may report that system disk as removable (RM=1).
        system_mounts = {"/", "/boot/firmware"}
        protected_disks = set()

        def collect_system_disks(nodes, parent_disk=None):
            for node in nodes or []:
                kind = node.get("type", "")
                path = node.get("path") or node.get("name")
                disk = path if kind == "disk" else (parent_disk or node.get("pkname"))
                mounts = node.get("mountpoints") or []
                if any(m in system_mounts for m in mounts if isinstance(m, str)):
                    if disk:
                        protected_disks.add(
                            disk if str(disk).startswith("/dev/") else "/dev/" + str(disk))
                    elif path:
                        protected_disks.add(path)
                collect_system_disks(node.get("children", []), disk)

        collect_system_disks(tree)

        found = []
        def walk(nodes, inherited_removable=False, inherited_usb=False, parent_disk=None):
            for node in nodes or []:
                kind = node.get("type", "")
                path = node.get("path") or node.get("name")
                removable = is_removable(node.get("rm")) or inherited_removable
                usb = str(node.get("tran") or "").strip().lower() == "usb" or inherited_usb
                disk = path if kind == "disk" else (parent_disk or node.get("pkname"))
                disk_path = (disk if str(disk).startswith("/dev/") else
                             ("/dev/" + str(disk) if disk else path))
                mounts = node.get("mountpoints") or []
                mounts = [m for m in mounts if isinstance(m, str) and m and
                          m not in system_mounts and Path(m).is_dir()]
                if (kind == "part" and path and mounts and (removable or usb)
                        and disk_path not in protected_disks):
                    for mount in mounts:
                        label = node.get("label") or Path(path).name
                        found.append({
                            "device": path, "disk": disk_path,
                            "mountpoint": mount, "label": str(label),
                            "key": path + "|" + mount
                        })
                walk(node.get("children", []), removable, usb, disk)

        walk(tree)
        unique = {drive["key"]: drive for drive in found}
        return sorted(unique.values(), key=lambda d: (d["label"].casefold(), d["mountpoint"]))

    def refresh_external_drives(self):
        drives = self._read_external_drives()
        signature = tuple((d["key"], d["label"]) for d in drives)
        old_signature = tuple((d["key"], d["label"]) for d in getattr(self, "_external_drives", []))
        if signature == old_signature:
            return
        self._external_drives = drives
        for pane in (self.left, self.right):
            self._rebuild_drive_buttons(pane, drives)

    def _rebuild_drive_buttons(self, pane, drives):
        nav = pane.nav_layout
        # The drive controls follow the three navigation buttons in the path row.
        for button in getattr(pane, "drive_buttons", []):
            nav.removeWidget(button)
            button.deleteLater()
        pane.drive_buttons = []
        for drive in drives:
            button = QToolButton(pane)
            button.setAutoRaise(True)
            button.setFixedSize(28, 28)
            icon = QIcon.fromTheme("drive-removable-media")
            if icon.isNull():
                icon = self.style().standardIcon(QStyle.SP_DriveHDIcon)
            button.setIcon(icon)
            button.setIconSize(QSize(18, 18))
            button.setToolTip(f"{drive['label']} — {drive['mountpoint']}")
            button.setAccessibleName(drive["label"])
            button.setStyleSheet(
                "QToolButton{background:transparent;border:0;border-radius:4px;padding:2px}"
                "QToolButton:hover{background:rgba(80,150,220,55)}")
            button.clicked.connect(lambda checked=False, p=pane, d=drive: self.open_external_drive(p, d))
            button.setContextMenuPolicy(Qt.CustomContextMenu)
            button.customContextMenuRequested.connect(
                lambda pos, b=button, p=pane, d=drive:
                    self.show_external_drive_menu(p, d, b.mapToGlobal(pos)))
            nav.addWidget(button)
            pane.drive_buttons.append(button)

    def open_external_drive(self, pane, drive):
        mountpoint = drive.get("mountpoint")
        if mountpoint and Path(mountpoint).is_dir():
            pane.load(mountpoint)
        else:
            self.refresh_external_drives()

    def show_external_drive_menu(self, pane, drive, global_pos):
        menu = QMenu(self)
        open_action = menu.addAction(self.tr("open"))
        eject_action = menu.addAction("Auswerfen")
        chosen = menu.exec(global_pos)
        if chosen == open_action:
            self.open_external_drive(pane, drive)
        elif chosen == eject_action:
            self.eject_external_drive(drive)

    def eject_external_drive(self, drive):
        if getattr(self, "transfer_busy", False) or getattr(self, "transfer_queue", []):
            QMessageBox.warning(
                self, "Laufende Übertragung",
                "Das Laufwerk kann gerade nicht ausgeworfen werden. "
                "Bitte warte, bis alle Kopier- und Verschiebevorgänge abgeschlossen sind.")
            return
        disk = drive.get("disk") or drive["device"]
        same_disk = [d for d in self._external_drives if d.get("disk") == disk]
        confirm = QMessageBox(
            QMessageBox.Question,
            "Laufwerk auswerfen",
            f"Soll „{drive['label']}“ sicher ausgeworfen werden?",
            QMessageBox.Yes | QMessageBox.No,
            self)
        confirm.setButtonText(QMessageBox.Yes, "Ja")
        confirm.setButtonText(QMessageBox.No, "Nein")
        confirm.setDefaultButton(QMessageBox.No)
        answer = confirm.exec()
        if answer != QMessageBox.Yes:
            return
        try:
            for device in sorted({item["device"] for item in same_disk}):
                subprocess.run(["udisksctl", "unmount", "-b", device],
                               capture_output=True, text=True, timeout=30, check=True)
            subprocess.run(["udisksctl", "power-off", "-b", disk],
                           capture_output=True, text=True, timeout=30, check=True)
        except FileNotFoundError:
            QMessageBox.critical(self, "Auswerfen nicht möglich",
                                 "udisksctl ist nicht installiert. Bitte installiere das Paket udisks2.")
            return
        except subprocess.CalledProcessError as exc:
            detail = (exc.stderr or exc.stdout or str(exc)).strip()
            QMessageBox.critical(self, "Auswerfen fehlgeschlagen", detail)
            return
        except subprocess.TimeoutExpired:
            QMessageBox.critical(self, "Auswerfen fehlgeschlagen",
                                 "Der Vorgang hat zu lange gedauert.")
            return
        # After eject, restore each affected pane to its own configured folder.
        # Prefer its saved per-pane start folder (default_left/default_right);
        # if that folder is unavailable or lies on the ejected device, fall back
        # to the pane's last saved path, then to the home directory.
        mount_root = Path(drive["mountpoint"]).resolve()
        for pane, side in ((self.left, "left"), (self.right, "right")):
            try:
                current = Path(pane.path).resolve()
                if current != mount_root and mount_root not in current.parents:
                    continue

                candidates = (
                    self.config.get("default_" + side),
                    self.config.get("last_" + side),
                    str(Path.home()),
                )
                restore_path = str(Path.home())
                for candidate in candidates:
                    if not candidate:
                        continue
                    candidate_path = Path(candidate).expanduser()
                    try:
                        resolved = candidate_path.resolve()
                        if (resolved.is_dir() and resolved != mount_root
                                and mount_root not in resolved.parents):
                            restore_path = str(resolved)
                            break
                    except (OSError, RuntimeError, ValueError):
                        continue
                pane.load(restore_path, remember=False)
            except (OSError, RuntimeError, ValueError):
                # Do not prevent eject completion if a pane path vanished meanwhile.
                fallback = self.config.get("default_" + side) or str(Path.home())
                if Path(fallback).is_dir():
                    pane.load(fallback, remember=False)
        self.refresh_external_drives()

    def restore_column_widths(self):
        widths=self.config.get('column_widths', {})
        for pane, side in ((self.left, 'left'), (self.right, 'right')):
            saved=widths.get(side, {})
            try:
                name_width=int(saved.get('name', 530))
                type_width=int(saved.get('type', 105))
                size_width=int(saved.get('size', 105))
            except (TypeError, ValueError):
                name_width, type_width, size_width = 530, 105, 105
            pane.tree.setColumnWidth(0, max(180, min(name_width, 2000)))
            pane.tree.setColumnWidth(1, max(55, min(type_width, 600)))
            pane.tree.setColumnWidth(2, max(55, min(size_width, 600)))

    def on_column_resized(self, pane, logical_index, new_width):
        if getattr(self, '_restoring_column_widths', True) or logical_index == 0:
            return
        side=pane.side
        widths=self.config.setdefault('column_widths', {})
        current=widths.setdefault(side, {})
        key={0:'name', 1:'type', 2:'size'}.get(logical_index)
        if key:
            current[key]=int(new_width)
            self.save_config()

    def configured_folder(self, key):
        raw = self.config.get(key) or str(Path.home())
        path = Path(raw).expanduser()
        return str(path.resolve()) if path.is_dir() else str(Path.home())
    def restore_start_folders(self):
        defaults = {'default_left': str(Path.home()), 'default_right': str(Path.home())}
        use_last = bool(self.config.get('remember_last_dirs', True))
        for pane, side in ((self.left, 'left'), (self.right, 'right')):
            fallback = self.config.get('default_' + side, defaults['default_' + side])
            fallback_path = Path(fallback).expanduser()
            if not fallback_path.is_dir(): fallback_path = Path.home()
            candidate = self.config.get('last_' + side) if use_last else None
            candidate_path = Path(candidate).expanduser() if candidate else fallback_path
            if not candidate_path.is_dir(): candidate_path = fallback_path
            pane.load(str(candidate_path), remember=False)
    def store_pane_path(self, pane, path):
        if not hasattr(self, 'left') or not hasattr(self, 'right'): return
        if getattr(pane, 'remote', None) or getattr(pane, 'archive_file', None): return
        key = 'last_left' if pane is self.left else 'last_right'
        self.config[key] = str(path)
        self.save_config()
    def tr(self,key):
        return TRANSLATIONS.get(self.language,TRANSLATIONS['de']).get(key,TRANSLATIONS['de'].get(key,key))
    def apply_language(self):
        self.setWindowTitle(self.tr('about_version'))
        for action,key in getattr(self,'toolbar_actions',[]): action.setText(self.tr(key)); action.setToolTip(self.tr(key))
        keys=['help','properties','view','edit','copy','move','new_folder','delete','rename','exit']
        for i,(button,key) in enumerate(zip(getattr(self,'function_buttons',[]),keys),1):
            button.setText(f'F{i} {self.tr(key)}'); button.setToolTip(f'F{i} {self.tr(key)}')
        if hasattr(self,'queue_label'): self.queue_label.setText('📦  '+self.tr('queue'))
        for pane in (getattr(self,'left',None),getattr(self,'right',None)):
            if pane:
                pane.tree.setHeaderLabels([self.tr('name'),self.tr('type'),self.tr('size')])
                for button,key in zip(pane.nav_buttons[:3],('back','up','home')):
                    button.setToolTip(self.tr(key))
                    button.setAccessibleName(self.tr(key))
                for row in range(pane.tree.topLevelItemCount()):
                    item=pane.tree.topLevelItem(row); data=item.data(0,Qt.UserRole)
                    if data: item.setText(1,self.tr('folder') if data[1] else self.tr('file'))
        self.menuBar().clear(); self.make_menu()
        self.statusBar().showMessage(self.tr('ready'))
        self.status_stats_actions.setText(self._status_prefix() + self.last_action_status)
        self.update_status_stats()
    def make_menu(self):
        menus=[
            (self.tr('file_menu'),[(self.tr('new')+'…',self.new_file),(self.tr('new_folder'),self.new_folder),(self.tr('exit'),self.close)]),
            (self.tr('connection'),[(self.tr('ftp')+' '+self.tr('connect').lower(),lambda:self.connect_remote('FTP')),(self.tr('ftps')+' '+self.tr('connect').lower(),lambda:self.connect_remote('FTPS')),(self.tr('sftp')+' '+self.tr('connect').lower(),lambda:self.connect_remote('SFTP')),(self.tr('disconnect'),self.disconnect)]),
            (self.tr('view_menu'),[(self.tr('refresh'),self.refresh),(self.tr('theme'),self.toggle_theme)]),
            (self.tr('settings'),[(self.tr('settings'),self.settings_dialog)]),
            (self.tr('help'),[(self.tr('help'),self.show_help),(self.tr('about'),self.show_about)])
        ]
        for title,items in menus:
            m=self.menuBar().addMenu(title)
            for label,fn in items:
                a=m.addAction(label); a.triggered.connect(fn)
    def stylesheet(self):
        fs=int(self.config.get('font_size',14)); return f'QMainWindow,QWidget{{background:#091827;color:#e7f2ff;font-size:{fs}pt}}' + 'QTreeWidget{background:#102235;alternate-background-color:#132a40;selection-background-color:#0864b5;border:1px solid #245b8d} QHeaderView::section{background:#123454;color:white;padding:6px;border:0} QLineEdit{background:#102b43;color:white;padding:6px;border:1px solid #245b8d} QPushButton,QToolButton{background:#104574;color:white;padding:6px;border:1px solid #2677ad;border-radius:4px} QMenu{background:#102b43;color:white} QMenu::item:selected{background:#0864b5} QMenuBar{background:#0b1d2d;color:#e7f2ff} QMenuBar::item:selected{background:#0864b5} QPushButton#functionKey{background:qlineargradient(x1:0,y1:0,x2:0,y2:1,stop:0 #1264ae,stop:1 #073b78);color:white;border:1px solid #1686e6;border-radius:6px;padding:8px 4px;font-weight:bold;font-size:13px} QPushButton#functionKey:hover{background:#0874d1;border:1px solid #63c5ff} QWidget#topActionBar{background:#0b2034;border:0} QToolButton#topActionButton{background:qlineargradient(x1:0,y1:0,x2:0,y2:1,stop:0 #17496f,stop:1 #0c2c49);border:1px solid #286b99;border-radius:6px;padding:6px 6px;margin:1px;font-weight:bold} QProgressBar{background:#102b40;color:#f4f8fc;border:1px solid #315c7b;border-radius:5px;text-align:center;height:18px} QProgressBar::chunk{background:qlineargradient(x1:0,y1:0,x2:1,y2:0,stop:0 #1596e8,stop:1 #49c0ff);border-radius:4px} QToolButton#topActionButton:hover{background:#075ba2} QStatusBar{background:qlineargradient(x1:0,y1:0,x2:0,y2:1,stop:0 #1264ae,stop:1 #073b78);color:#f0f7ff;border-top:1px solid #1686e6} QStatusBar::item{border:0} QStatusBar QLabel{background:transparent;color:#f0f7ff;padding:2px 4px} QTreeWidget::item{padding:1px}  QHeaderView::section{padding:7px}'
    def show_menu(self):
        # F2 must open a menu, not merely move focus to the menu bar.
        self.menuBar().setVisible(True)
        actions=self.menuBar().actions()
        if actions and actions[0].menu():
            actions[0].menu().popup(QCursor.pos())
    def show_help(self):
        dialog=QDialog(self)
        dialog.setWindowTitle('LunaCommander – '+self.tr('help'))
        dialog.resize(820,700)
        layout=QVBoxLayout(dialog)
        browser=QTextBrowser(dialog)
        browser.setOpenExternalLinks(True)
        browser.setReadOnly(True)
        browser.setHtml('<html><head><meta charset="utf-8"><style>'
                        'body{font-family:sans-serif;font-size:10.5pt;line-height:1.45;padding:8px;}'
                        'h1{color:#238bd1;font-size:20pt;} h2{color:#238bd1;font-size:13pt;margin-top:22px;}'
                        'li{margin:5px 0;} p{margin:8px 0;}'
                        '</style></head><body>'+HELP_CONTENT.get(self.language,HELP_CONTENT['en'])+'</body></html>')
        layout.addWidget(browser,1)
        buttons=QDialogButtonBox(QDialogButtonBox.Close)
        buttons.rejected.connect(dialog.reject)
        buttons.accepted.connect(dialog.accept)
        close_button=buttons.button(QDialogButtonBox.Close)
        if close_button:
            close_button.setText({'de':'Schließen','en':'Close','fr':'Fermer','it':'Chiudi','nl':'Sluiten'}.get(self.language,'Close'))
        layout.addWidget(buttons)
        dialog.exec()
    def show_about(self):
        about_text=(f"<div style='text-align:center;'>"
                    f"<p><b>{self.tr('about_version')}</b></p>"
                    f"<p>Goldisoft 2026</p>"
                    f"</div>")
        QMessageBox.about(self,self.tr('about'),about_text)
    def _read_selected_bytes(self, pane, name):
        if pane.archive_file:
            archive=Path(pane.archive_file)
            member='/'.join(x for x in (pane.archive_inner,name) if x)
            if archive.name.lower().endswith('.zip'):
                with zipfile.ZipFile(archive) as zf: return zf.read(member)
            if archive.name.lower().endswith(('.tar','.tar.gz','.tgz','.tar.xz','.txz','.tar.bz2','.tbz2')):
                with tarfile.open(archive,'r:*') as tf:
                    stream=tf.extractfile(member)
                    if stream is None: raise RuntimeError('The selected archive entry cannot be read.')
                    return stream.read()
            tool=shutil.which('7zz') or shutil.which('7z')
            if not tool: raise RuntimeError('7-Zip is required to read this archive entry.')
            result=subprocess.run([tool,'x','-so',str(archive),member],capture_output=True)
            if result.returncode: raise RuntimeError(result.stderr.decode(errors='replace') or 'Archive entry could not be read.')
            return result.stdout
        path=pane.target(name)
        if pane.remote: return pane.remote.read_file(path)
        return Path(path).read_bytes()

    def _write_selected_bytes(self, pane, name, data):
        if pane.archive_file:
            raise RuntimeError('Files inside an archive cannot be overwritten directly. Use Save As.')
        path=pane.target(name)
        if pane.remote: pane.remote.write_file(path,data)
        else: Path(path).write_bytes(data)
        if not pane.remote: pane.load(pane.path,remember=False)

    def _text_dialog(self, editable):
        pane=self.active or self.left
        row=pane.selected() if pane else None
        prompt_lang=self.language
        prompt_title={'de':'Information','en':'Information','fr':'Information','it':'Informazione','nl':'Informatie'}.get(prompt_lang,'Information')
        prompt_text={'de':'Bitte wähle zuerst eine Datei aus.','en':'Please select a file first.','fr':'Veuillez d’abord sélectionner un fichier.','it':'Seleziona prima un file.','nl':'Selecteer eerst een bestand.'}.get(prompt_lang,'Please select a file first.')
        error_title={'de':'Fehler','en':'Error','fr':'Erreur','it':'Errore','nl':'Fout'}.get(prompt_lang,'Error')
        if not row or row[1]:
            QMessageBox.information(self,prompt_title,prompt_text)
            return
        name=row[0]
        try:
            raw=self._read_selected_bytes(pane,name)
        except Exception as exc:
            QMessageBox.warning(self,error_title,str(exc))
            return

        # Decode UTF-8 when possible; Latin-1 is a lossless fallback for arbitrary bytes.
        encoding='utf-8'
        try:
            content=raw.decode('utf-8-sig')
            if raw.startswith(b'\\xef\\xbb\\xbf'): encoding='utf-8-sig'
        except UnicodeDecodeError:
            encoding='latin-1'
            content=raw.decode(encoding)

        labels={
            'de': {'viewer':'Textbetrachter','editor':'Texteditor','close':'Schließen','save':'Speichern','save_as':'Speichern unter','saved':'Datei gespeichert.','save_error':'Datei konnte nicht gespeichert werden: {error}','select_file_first':'Bitte wähle zuerst eine Datei aus.','info':'Information','error':'Fehler','readonly':'Nur-Lesen-Modus'},
            'en': {'viewer':'Text Viewer','editor':'Text Editor','close':'Close','save':'Save','save_as':'Save As','saved':'File saved.','save_error':'Could not save file: {error}','select_file_first':'Please select a file first.','info':'Information','error':'Error','readonly':'Read-only mode'},
            'fr': {'viewer':'Visionneuse de texte','editor':'Éditeur de texte','close':'Fermer','save':'Enregistrer','save_as':'Enregistrer sous','saved':'Fichier enregistré.','save_error':'Impossible d’enregistrer le fichier : {error}','select_file_first':'Veuillez d’abord sélectionner un fichier.','info':'Information','error':'Erreur','readonly':'Mode lecture seule'},
            'it': {'viewer':'Visualizzatore di testo','editor':'Editor di testo','close':'Chiudi','save':'Salva','save_as':'Salva con nome','saved':'File salvato.','save_error':'Impossibile salvare il file: {error}','select_file_first':'Seleziona prima un file.','info':'Informazione','error':'Errore','readonly':'Modalità sola lettura'},
            'nl': {'viewer':'Tekstviewer','editor':'Teksteditor','close':'Sluiten','save':'Opslaan','save_as':'Opslaan als','saved':'Bestand opgeslagen.','save_error':'Bestand kon niet worden opgeslagen: {error}','select_file_first':'Selecteer eerst een bestand.','info':'Informatie','error':'Fout','readonly':'Alleen-lezen modus'}
        }
        tr=labels.get(self.language,labels['en'])
        dialog=QDialog(self)
        dialog.setWindowTitle(('F4 – ' if editable else 'F3 – ')+tr['editor' if editable else 'viewer']+' — '+name)
        dialog.resize(900,650)
        layout=QVBoxLayout(dialog)
        editor=QPlainTextEdit(dialog)
        editor.setPlainText(content)
        editor.setReadOnly(not editable)
        editor.setLineWrapMode(QPlainTextEdit.NoWrap)
        editor.setFont(QFont('Monospace',10))
        layout.addWidget(editor)
        buttons=QHBoxLayout()
        buttons.addStretch(1)
        if editable:
            save_button=QPushButton(tr['save'])
            save_as_button=QPushButton(tr['save_as'])
            buttons.addWidget(save_as_button)
            buttons.addWidget(save_button)
        close_button=QPushButton(tr['close'])
        buttons.addWidget(close_button)
        layout.addLayout(buttons)

        def save_to(path=None):
            try:
                text=editor.toPlainText()
                data=text.encode(encoding,errors='replace')
                if path is not None:
                    Path(path).write_bytes(data)
                else:
                    self._write_selected_bytes(pane,name,data)
                self.statusBar().showMessage(tr['saved'],4000)
                return True
            except Exception as exc:
                QMessageBox.warning(dialog,tr['error'],tr['save_error'].format(error=exc))
                return False

        if editable:
            def save_current():
                if pane.archive_file:
                    chosen,_=QFileDialog.getSaveFileName(dialog,tr['save_as'],name)
                    if chosen: save_to(chosen)
                else:
                    save_to()
            def save_as():
                chosen,_=QFileDialog.getSaveFileName(dialog,tr['save_as'],name)
                if chosen: save_to(chosen)
            save_button.clicked.connect(save_current)
            save_as_button.clicked.connect(save_as)
            editor.document().setModified(False)
        close_button.clicked.connect(dialog.close)
        dialog.exec()

    def view_selected(self):
        self._text_dialog(False)
    def edit_selected(self):
        self._text_dialog(True)
    def settings_dialog(self):
        d=QDialog(self); d.setWindowTitle(self.tr('settings')); d.setMinimumSize(960, 480); d.resize(1100, 700)
        outer=QVBoxLayout(d); outer.setContentsMargins(8,8,8,8); outer.setSpacing(6)
        scroll=QScrollArea(d); scroll.setWidgetResizable(True); scroll.setFrameShape(QScrollArea.NoFrame)
        content=QWidget(); f=QFormLayout(content); f.setContentsMargins(6,6,10,6); f.setVerticalSpacing(5); f.setHorizontalSpacing(10)
        scroll.setWidget(content); outer.addWidget(scroll,1)
        lang=QComboBox(); lang.addItem('Deutsch','de'); lang.addItem('English','en'); lang.addItem('Français','fr'); lang.addItem('Italiano','it'); lang.addItem('Nederlands','nl'); lang.setCurrentIndex(max(0,lang.findData(self.language))); f.addRow(self.tr('language'),lang)
        theme=QComboBox(); theme.addItems([self.tr('dark'),self.tr('light')]); theme.setCurrentIndex(0 if self.dark else 1)
        f.addRow(self.tr('scheme'),theme)
        click=QComboBox(); click.addItem(self.tr('double'),'double'); click.addItem(self.tr('single'),'single'); click.setCurrentIndex(0 if self.click_mode=='double' else 1)
        f.addRow(self.tr('open_mode'),click)
        f.addRow(QLabel('<b>'+self.tr('start_folders')+'</b>'))
        remember=QCheckBox(self.tr('remember_dirs')); remember.setChecked(bool(self.config.get('remember_last_dirs', True)))
        f.addRow(remember)
        show_hidden=QCheckBox(self.tr('show_hidden'))
        show_hidden.setChecked(bool(self.config.get('show_hidden', False)))
        f.addRow(show_hidden)
        watch_folders=QCheckBox(self.tr('watch_folders'))
        watch_folders.setChecked(bool(self.config.get('watch_folders', True)))
        f.addRow(watch_folders)
        size_unit=QComboBox()
        size_units=[('auto', self.tr('auto')), ('b', 'B'), ('kb', 'KB'), ('mb', 'MB'), ('gb', 'GB'), ('tb', 'TB')]
        for unit,label in size_units: size_unit.addItem(label,unit)
        current_unit=str(self.config.get('size_unit','auto')).lower()
        size_unit.setCurrentIndex(max(0,size_unit.findData(current_unit)))
        f.addRow(self.tr('size_unit'),size_unit)
        file_icon_size=QComboBox()
        for size,label in [(24,'24 px'),(32,'32 px'),(40,'40 px'),(48,'48 px'),(64,'64 px')]: file_icon_size.addItem(label,size)
        current_size=int(self.config.get('file_icon_size',32)); file_icon_size.setCurrentIndex(max(0,file_icon_size.findData(current_size)))
        f.addRow(self.tr('file_icon_size'),file_icon_size)
        font_size=QComboBox()
        for size in (9,10,11,12,13,14,16): font_size.addItem(f'{size} pt',size)
        current_font=int(self.config.get('font_size',14)); font_size.setCurrentIndex(max(0,font_size.findData(current_font)))
        f.addRow(self.tr('font_size'),font_size)
        photo_preview=QCheckBox(self.tr('photo_preview'))
        photo_preview.setChecked(bool(self.config.get('photo_preview', False)))
        f.addRow(photo_preview)
        left_row=QWidget(); left_layout=QHBoxLayout(left_row); left_layout.setContentsMargins(0,0,0,0)
        left_path=LocalizedLineEdit(self, str(self.config.get('default_left', str(Path.home())))); left_browse=QPushButton(self.tr('browse'))
        left_browse.clicked.connect(lambda: (lambda chosen: left_path.setText(chosen) if chosen else None)(QFileDialog.getExistingDirectory(d,self.tr('default_left'),left_path.text() or str(Path.home()))))
        left_layout.addWidget(left_path,1); left_layout.addWidget(left_browse); f.addRow(self.tr('default_left'),left_row)
        right_row=QWidget(); right_layout=QHBoxLayout(right_row); right_layout.setContentsMargins(0,0,0,0)
        right_path=LocalizedLineEdit(self, str(self.config.get('default_right', str(Path.home())))); right_browse=QPushButton(self.tr('browse'))
        right_browse.clicked.connect(lambda: (lambda chosen: right_path.setText(chosen) if chosen else None)(QFileDialog.getExistingDirectory(d,self.tr('default_right'),right_path.text() or str(Path.home()))))
        right_layout.addWidget(right_path,1); right_layout.addWidget(right_browse); f.addRow(self.tr('default_right'),right_row)
        f.addRow(QLabel('<b>Archivprogramme – externe Programme</b>'))
        archive_fields={}
        archive_defaults={
            'zip': ('zip', 'zip'),
            'rar': ('rar', 'rar'),
            '7z': ('7zz', '7z'),
            'tar': ('tar', 'tar'),
        }
        archive_labels={'zip':'ZIP','rar':'RAR','7z':'7-Zip','tar':'TAR','tar.gz':'TAR.GZ','tar.xz':'TAR.XZ','tar.bz2':'TAR.BZ2'}
        for fmt,(command,display) in archive_defaults.items():
            configured=(self.config.get('archive_binaries',{}).get(fmt,'') or '').strip()
            detected=configured or shutil.which(command) or (shutil.which('7z') if fmt=='7z' else '')
            row=QWidget(); row_layout=QHBoxLayout(row); row_layout.setContentsMargins(0,0,0,0)
            field=LocalizedLineEdit(self, detected or '')
            browse=QPushButton(self.tr('browse'))
            browse.clicked.connect(lambda checked=False, w=field: (lambda chosen: w.setText(chosen) if chosen else None)(choose_program_file(w)))
            status=QLabel('Installiert' if detected and Path(detected).is_file() and os.access(detected,os.X_OK) else 'Nicht gefunden')
            field.textChanged.connect(lambda value, label=status: label.setText('Installiert' if value and Path(value).is_file() and os.access(value,os.X_OK) else 'Nicht gefunden'))
            row_layout.addWidget(field,1); row_layout.addWidget(browse); row_layout.addWidget(status)
            f.addRow(archive_labels[fmt],row); archive_fields[fmt]=field
        # Use a Qt-owned file picker here so its controls follow LunaCommander's language,
        # rather than the desktop's native dialog language.
        def choose_program_file(field):
            dialog = QFileDialog(d, self.tr('choose_program'), field.text() or '/usr/bin')
            dialog.setOption(QFileDialog.Option.DontUseNativeDialog, True)
            dialog.setFileMode(QFileDialog.FileMode.ExistingFile)
            dialog.setNameFilter({'de':'Alle Dateien (*)','en':'All Files (*)','fr':'Tous les fichiers (*)','it':'Tutti i file (*)','nl':'Alle bestanden (*)'}.get(self.language, 'All Files (*)'))
            labels = {
                'de': ('Öffnen', 'Abbrechen', 'Suchen in:', 'Dateiname:', 'Dateityp:'),
                'en': ('Open', 'Cancel', 'Look in:', 'File name:', 'File type:'),
                'fr': ('Ouvrir', 'Annuler', 'Regarder dans :', 'Nom du fichier :', 'Type de fichier :'),
                'it': ('Apri', 'Annulla', 'Cerca in:', 'Nome file:', 'Tipo file:'),
                'nl': ('Openen', 'Annuleren', 'Zoeken in:', 'Bestandsnaam:', 'Bestandstype:'),
            }.get(self.language, ('Open', 'Cancel', 'Look in:', 'File name:', 'File type:'))
            for role, value in zip((QFileDialog.DialogLabel.Accept, QFileDialog.DialogLabel.Reject,
                                    QFileDialog.DialogLabel.LookIn, QFileDialog.DialogLabel.FileName,
                                    QFileDialog.DialogLabel.FileType), labels):
                dialog.setLabelText(role, value)
            if dialog.exec() == QDialog.DialogCode.Accepted:
                selected = dialog.selectedFiles()
                return selected[0] if selected else ''
            return ''

        # Central external application assignments. Empty path means use the OS default handler.
        f.addRow(QLabel('<b>Externe Programme – Dateizuordnungen</b>'))
        external_fields={}
        external_categories=[
            ('archive','Archive','engrampa'),('image','Bilder','ristretto'),
            ('pdf','PDF','evince'),('office','Dokumente / Tabellen / Präsentationen','libreoffice'),
            ('audio','Audio','vlc'),('video','Video','mpv'),('web','Webseiten / HTML',''),
            ('text','Text / Quellcode',''),('ebook','E-Books','foliate'),
            ('torrent','Torrent-Dateien','transmission-gtk'),('disk','ISO / Datenträger','')]
        for key,label,default_cmd in external_categories:
            current=str(self.config.get('external_programs',{}).get(key,'') or '')
            # Only show an explicitly saved application. Do not refill a cleared
            # System-default selection with an automatically detected program.
            detected=current
            row=QWidget(); row_layout=QHBoxLayout(row); row_layout.setContentsMargins(0,0,0,0)
            field=LocalizedLineEdit(self, detected); field.setPlaceholderText('System-Standardprogramm verwenden')
            browse=QPushButton(self.tr('browse'))
            browse.clicked.connect(lambda checked=False,w=field: (lambda chosen: w.setText(chosen) if chosen else None)(choose_program_file(w)))
            reset=QPushButton('System')
            reset.clicked.connect(lambda checked=False,w=field: w.clear())
            status=QLabel('System-Standard' if not detected else ('Installiert' if Path(detected).is_file() and os.access(detected,os.X_OK) else 'Nicht gefunden'))
            field.textChanged.connect(lambda value,l=status: l.setText('System-Standard' if not value.strip() else ('Installiert' if Path(value).is_file() and os.access(value,os.X_OK) else 'Nicht gefunden')))
            row_layout.addWidget(field,1); row_layout.addWidget(browse); row_layout.addWidget(reset); row_layout.addWidget(status)
            f.addRow(label,row); external_fields[key]=field
        f.addRow(QLabel('<b>'+self.tr('installed')+'</b>'))
        editor_info=self.default_app_for('text/plain')
        f.addRow(self.tr('text_files'),QLabel(editor_info))
        buttons=QDialogButtonBox(QDialogButtonBox.Ok|QDialogButtonBox.Cancel)
        # Set captions ourselves: Qt's standard labels can remain English on a German desktop.
        button_texts = {
            'de': ('OK', self.tr('cancel')), 'en': ('OK', 'Cancel'),
            'fr': ('Valider', 'Annuler'), 'it': ('OK', 'Annulla'),
            'nl': ('OK', 'Annuleren'),
        }
        ok_text, cancel_text = button_texts.get(self.language, button_texts['en'])
        buttons.button(QDialogButtonBox.Ok).setText(ok_text)
        buttons.button(QDialogButtonBox.Cancel).setText(cancel_text)
        outer.addWidget(buttons)
        buttons.accepted.connect(d.accept); buttons.rejected.connect(d.reject)
        if d.exec()==QDialog.Accepted:
            self.dark=(theme.currentIndex()==0); self.click_mode=click.currentData(); self.language=lang.currentData()
            self.config['click_mode']=self.click_mode; self.config['language']=self.language
            self.config['remember_last_dirs']=remember.isChecked()
            hidden_changed=bool(self.config.get('show_hidden', False)) != show_hidden.isChecked()
            self.config['show_hidden']=show_hidden.isChecked()
            self.config['watch_folders']=watch_folders.isChecked()
            self.config['size_unit']=str(size_unit.currentData())
            self.config['photo_preview']=photo_preview.isChecked()
            self.config['file_icon_size']=int(file_icon_size.currentData())
            self.config['font_size']=int(font_size.currentData())
            self.config['archive_binaries']={fmt: field.text().strip() for fmt,field in archive_fields.items()}
            self.config['external_programs']={key: field.text().strip() for key,field in external_fields.items()}
            self.config['rar_binary']=self.config['archive_binaries'].get('rar','')
            for key, field in (('default_left', left_path), ('default_right', right_path)):
                candidate=Path(field.text()).expanduser()
                self.config[key]=str(candidate.resolve()) if candidate.is_dir() else str(Path.home())
            self.save_config()
            self.setStyleSheet(self.stylesheet() if self.dark else 'QWidget{background:#edf3f8;color:#172b3d} QTreeWidget{background:white;color:#172b3d}')
            self.left.apply_file_icon_size(reload_items=True)
            self.right.apply_file_icon_size(reload_items=True)
            self.left.set_thumbnail_mode(photo_preview.isChecked())
            self.right.set_thumbnail_mode(photo_preview.isChecked())
            # Refresh both panes so the selected size unit is shown immediately.
            self.left.load(self.left.path, remember=False)
            self.right.load(self.right.path, remember=False)
            if hidden_changed:
                self.left.load(self.left.path, remember=False)
                self.right.load(self.right.path, remember=False)
            if not remember.isChecked():
                self.left.load(self.config['default_left'], remember=False)
                self.right.load(self.config['default_right'], remember=False)
            self.apply_language()
            self.setStyleSheet(self.stylesheet() if self.dark else 'QWidget{background:#edf3f8;color:#172b3d} QTreeWidget{background:white;color:#172b3d} QLineEdit{background:white;color:#172b3d}')
    def start_external_application(self, target, program):
        """Start the exact selected application for double-click and Open With."""
        try:
            parts=shlex.split(str(program))
            if not parts:
                raise RuntimeError('Leerer Programmaufruf')
            executable=shutil.which(parts[0])
            if not executable and Path(parts[0]).expanduser().is_file():
                executable=str(Path(parts[0]).expanduser().resolve())
            if not executable or not os.access(executable,os.X_OK):
                raise FileNotFoundError('Programm nicht gefunden oder nicht ausführbar: '+parts[0])
            args=parts[1:]
            if Path(target).suffix.lower()=='.deb' and Path(executable).name=='lunapaket' and '--open-deb' not in args:
                args.append('--open-deb')
            subprocess.Popen([executable]+args+[str(Path(target).resolve())],
                             start_new_session=True)
        except Exception as exc:
            QMessageBox.warning(self,self.tr('open_with'),
                                self.tr('app_launch_error')+'\n'+str(program)+'\n'+str(exc))

    def open_with_external_program(self, target):
        """Open a file with a configured category program, otherwise the OS default."""
        name=target.name.lower()
        ext=next((x for x in ('.tar.gz','.tar.xz','.tar.bz2') if name.endswith(x)),target.suffix.lower())
        groups={
            'image':('.jpg','.jpeg','.png','.gif','.bmp','.webp','.tif','.tiff','.avif','.svg'),
            'pdf':('.pdf',),
            'audio':('.mp3','.wav','.flac','.ogg','.opus','.m4a','.aac','.wma','.aiff','.ape','.alac','.mid','.midi','.amr','.ac3','.dts'),
            'video':('.mp4','.mkv','.avi','.mov','.wmv','.webm','.mpeg','.mpg','.m4v','.ts','.mts','.m2ts','.flv','.vob','.ogv','.3gp'),
            'web':('.html','.htm','.xhtml','.mhtml','.mht'),
            'text':('.txt','.md','.log','.csv','.json','.xml','.yaml','.yml','.ini','.conf','.py','.sh','.css','.js','.desktop'),
            'office':('.doc','.docx','.odt','.rtf','.xls','.xlsx','.ods','.ppt','.pptx','.odp'),
            'ebook':('.epub','.mobi'), 'torrent':('.torrent',),
            'archive':('.zip','.rar','.7z','.tar','.gz','.tgz','.xz','.bz2','.tar.gz','.tar.xz','.tar.bz2')}
        category=next((k for k,values in groups.items() if ext in values),None)
        # DEB files use the same remembered application as Favorites/Open With.
        # LunaPaket is only the default when the user has not selected a handler.
        if ext == '.deb':
            remembered=self.config.get('open_with_apps',{}).get(ext,{})
            program=(remembered.get('program') or 'lunapaket --open-deb').strip()
            self.start_external_application(target, program)
            return
        program=(self.config.get('external_programs',{}).get(category,'') or '').strip() if category else ''
        if program:
            # A configured handler must be used exactly; never fall back to a
            # different application. Accept executable paths (including paths
            # containing spaces), command names, arguments and .desktop files.
            try:
                configured=program.strip()
                if Path(configured).is_file() and configured.lower().endswith('.desktop'):
                    desktop_path=str(Path(configured).expanduser().resolve())
                    gio=shutil.which('gio')
                    if not gio:
                        raise RuntimeError('gio is not installed; cannot launch .desktop handler')
                    ok=subprocess.Popen([gio,'launch',desktop_path,QUrl.fromLocalFile(str(target)).toString()],
                                        stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,
                                        start_new_session=True)
                    return
                # Treat the complete input as one executable first. This is
                # important for paths such as /opt/Luna Surfer/lunasurfer.
                if Path(configured).expanduser().is_file():
                    executable=str(Path(configured).expanduser().resolve())
                    args=[]
                else:
                    command=shlex.split(configured)
                    if not command:
                        raise RuntimeError('Empty application command')
                    executable=shutil.which(command[0])
                    args=command[1:]
                    if not executable and Path(command[0]).expanduser().is_file():
                        executable=str(Path(command[0]).expanduser().resolve())
                    if not executable:
                        raise RuntimeError('Application not found: '+command[0])
                if not os.access(executable,os.X_OK):
                    raise RuntimeError('Application is not executable: '+executable)
                # Browsers are more reliable when given an explicit file:// URL.
                # Other application handlers continue to receive the normal path.
                launch_target=(QUrl.fromLocalFile(str(target.resolve())).toString()
                               if category=='web' else str(target))
                subprocess.Popen([executable]+args+[launch_target],
                                 stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,
                                 start_new_session=True)
                return
            except Exception as exc:
                QMessageBox.warning(self,self.tr('open_with'),
                                    self.tr('app_launch_error')+'\n'+program+'\n'+str(exc))
                return
        # For HTML, prefer the desktop's configured *web browser* rather than
        # the MIME handler for text/html (which may be a different app such as Falkon).
        if category=='web':
            try:
                browser=subprocess.run(['xdg-settings','get','default-web-browser'],
                                       capture_output=True,text=True,timeout=3).stdout.strip()
                if browser:
                    candidates=[Path.home()/'.local/share/applications'/browser,
                                Path('/usr/local/share/applications')/browser,
                                Path('/usr/share/applications')/browser]
                    desktop=next((x for x in candidates if x.is_file()),None)
                    gio=shutil.which('gio')
                    if desktop and gio:
                        subprocess.Popen([gio,'launch',str(desktop),
                                          QUrl.fromLocalFile(str(target.resolve())).toString()],
                                         stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,
                                         start_new_session=True)
                        return
            except Exception:
                pass
        # Last-resort desktop MIME handler for non-web files or missing browser metadata.
        try:
            subprocess.Popen(['xdg-open',str(target)],
                             stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,
                             start_new_session=True)
        except OSError:
            QMessageBox.warning(self,self.tr('open_with'),self.tr('app_launch_error')+'\nxdg-open')

    def default_app_for(self,mime):
        try:
            result=subprocess.run(['xdg-mime','query','default',mime],capture_output=True,text=True,timeout=3)
            desktop=result.stdout.strip()
            if desktop:
                return desktop
        except Exception: pass
        return 'System-Standardprogramm (QDesktopServices)'
    def detect_rar_binary(self):
        configured=(self.config.get('rar_binary') or '').strip()
        candidates=[configured, shutil.which('rar'), '/usr/local/bin/rar', '/usr/bin/rar', str(Path.home()/'.local/bin/rar')]
        for candidate in candidates:
            if candidate and Path(candidate).is_file() and os.access(candidate,os.X_OK): return str(Path(candidate).resolve())
        return ''
    def archive_tool(self, fmt):
        configured=(self.config.get('archive_binaries',{}).get(fmt,'') or '').strip()
        defaults={'zip':['zip'],'rar':['rar'],'7z':['7zz','7z'],'tar':['tar'],'tar.gz':['tar'],'tar.xz':['tar'],'tar.bz2':['tar']}
        candidates=[configured] if configured else []
        candidates += [shutil.which(x) for x in defaults.get(fmt,[])]
        for candidate in candidates:
            if candidate and Path(candidate).is_file() and os.access(candidate,os.X_OK):
                return str(Path(candidate).resolve())
        return ''

    def archive_backend_info(self):
        path=self.detect_rar_binary()
        if path:return f'RAR ({path})'
        for command in ('unar','unrar','7zz','7z'):
            found=shutil.which(command)
            if found:return f'{command} ({found}) – nur zum Entpacken/Lesen'
        return 'Kein RAR-Programm gefunden.'
    def archive_path(self):
        p=self.active; row=p.selected()
        if not row or row[0]=='..':return None
        if p.remote:
            QMessageBox.information(self,self.tr('archive_label'),self.tr('archive_local_only')); return None
        return Path(p.target(row[0]))
    def pack_selected(self,fmt):
        pane=self.active
        selected=[]
        if pane and not pane.remote and not pane.archive_file:
            for item in pane.tree.selectedItems():
                row=item.data(0,Qt.UserRole)
                if row and row[0]!='..':
                    selected.append(Path(pane.target(row[0])))
        if not selected:
            source=self.archive_path()
            if source is None:return
            selected=[source]
        parent=selected[0].parent
        if any(item.parent != parent for item in selected):
            QMessageBox.information(self,self.tr('archive_label'),'Bitte nur Dateien und Ordner aus demselben Verzeichnis markieren.')
            return
        suffix={'zip':'.zip','tar':'.tar','tar.gz':'.tar.gz','tar.xz':'.tar.xz','tar.bz2':'.tar.bz2','7z':'.7z','rar':'.rar'}[fmt]
        default_name=selected[0].name if len(selected)==1 else selected[0].stem+'_Auswahl'
        # Ask for a custom archive name before creating the file.  The suffix is
        # managed by LunaCommander so the selected archive format stays correct.
        prompt = 'Name für das Archiv:' if self.language == 'de' else 'Archive name:'
        title = self.tr('archive_label')
        # Use LunaCommander's localized QLineEdit here too.  QInputDialog creates
        # a plain Qt line edit whose standard context menu follows the desktop locale.
        dialog = QDialog(self)
        dialog.setWindowTitle(title)
        layout = QVBoxLayout(dialog)
        layout.addWidget(QLabel(prompt, dialog))
        name_field = LocalizedLineEdit(self, dialog)
        name_field.setText(default_name)
        name_field.selectAll()
        layout.addWidget(name_field)
        # Use ordinary buttons instead of platform-standard captions: some
        # desktop locales reset QDialogButtonBox labels to English after the
        # dialog is shown.
        buttons = QHBoxLayout()
        buttons.addStretch(1)
        cancel_button = QPushButton(self.tr('cancel'), dialog)
        ok_button = QPushButton(self.tr('ok'), dialog)
        cancel_button.clicked.connect(dialog.reject)
        ok_button.clicked.connect(dialog.accept)
        # Enter in the archive-name field must confirm the dialog just like
        # clicking OK. Make OK the default action as well for keyboard users.
        ok_button.setDefault(True)
        name_field.returnPressed.connect(dialog.accept)
        buttons.addWidget(cancel_button)
        buttons.addWidget(ok_button)
        layout.addLayout(buttons)
        name_field.setFocus()
        if dialog.exec() != QDialog.Accepted:
            return
        name=name_field.text().strip()
        if not name:
            QMessageBox.information(self, title, 'Bitte einen Namen eingeben.' if self.language == 'de' else 'Please enter a name.')
            return
        # Accept a name with the extension already typed, without adding it twice.
        if name.lower().endswith(suffix.lower()):
            name=name[:-len(suffix)]
        name=Path(name).name.strip()
        if not name:
            QMessageBox.information(self, title, 'Ungültiger Archivname.' if self.language == 'de' else 'Invalid archive name.')
            return
        target=parent/(name+suffix)
        target_before=self._local_tree_bytes(target)
        tool=self.archive_tool(fmt)
        if not tool:
            QMessageBox.warning(self,self.tr('pack_error'),f'Für {fmt.upper()} ist kein Programm eingerichtet. Bitte den Programmpfad in den Einstellungen eintragen.')
            return
        if target.exists():
            choice=QMessageBox.question(self,self.tr('archive_exists'),self.tr('archive_replace'),QMessageBox.Yes|QMessageBox.No)
            if choice!=QMessageBox.Yes:return
            target.unlink()
        try:
            names=[item.name for item in selected]
            if fmt=='zip':
                cmd=[tool,'-r','-q',str(target)]+names
            elif fmt=='rar':
                cmd=[tool,'a','-r','-y',target.name]+names
            elif fmt=='7z':
                cmd=[tool,'a','-t7z',str(target)]+names
            elif fmt=='tar':
                cmd=[tool,'-cf',str(target)]+names
            else:
                flag={'tar.gz':'-czf','tar.xz':'-cJf','tar.bz2':'-cjf'}[fmt]
                cmd=[tool,flag,str(target)]+names
            result=subprocess.run(cmd,cwd=str(parent),capture_output=True,text=True)
            if result.returncode:
                raise RuntimeError(result.stderr.strip() or result.stdout.strip() or f'{fmt.upper()}-Erstellung fehlgeschlagen.')
            target_delta=self._local_tree_bytes(target)-target_before
            if target_delta:
                self._apply_size_cache_deltas({str(target): target_delta})
            pane.load(pane.path)
            self.set_action_status('archive_pack')
            self.statusBar().showMessage(self.tr('archive_created')+target.name)
        except Exception as e:
            try: target.unlink(missing_ok=True)
            except Exception: pass
            target_delta=self._local_tree_bytes(target)-target_before
            if target_delta:
                self._apply_size_cache_deltas({str(target): target_delta},
                                               removed_paths=[str(target)] if not target.exists() and target_before else [])
            QMessageBox.warning(self,self.tr('pack_error'),str(e))
    def extract_selected(self):
        source=self.archive_path()
        if source is None:return
        self.extract_archive(source,source.parent)
    def extract_selected_to(self):
        source=self.archive_path()
        if source is None:return
        dest=QFileDialog.getExistingDirectory(self,self.tr('target_folder'),str(source.parent))
        if dest:self.extract_archive(source,Path(dest))
    def extract_archive(self,source,destination):
        name=source.name.lower()
        destination=Path(destination)
        before_sizes={}
        created_dirs=[]
        try:
            members=[]
            if name.endswith('.zip'):
                with zipfile.ZipFile(source) as z:
                    root=destination.resolve()
                    for member in z.infolist():
                        out=(destination/member.filename).resolve()
                        if root not in out.parents and out!=root:
                            raise RuntimeError('Unsicherer Archivpfad wurde blockiert.')
                        if member.is_dir():
                            created_dirs.append(str(out))
                        else:
                            members.append(out)
                    for out in members:
                        before_sizes[str(out)]=self._local_tree_bytes(out)
                    z.extractall(destination)
            elif name.endswith(('.tar','.tar.gz','.tgz','.tar.xz','.txz','.tar.bz2','.tbz2','.tar.zst')):
                with tarfile.open(source,'r:*') as t:
                    root=destination.resolve()
                    for member in t.getmembers():
                        out=(destination/member.name).resolve()
                        if root not in out.parents and out!=root:
                            raise RuntimeError('Unsicherer Archivpfad wurde blockiert.')
                        if member.isdir():
                            created_dirs.append(str(out))
                        elif member.isfile():
                            members.append(out)
                        elif member.issym() or member.islnk():
                            # Python's data filter permits safe links whose resolved
                            # targets remain inside the extraction directory and rejects
                            # links that could escape it.
                            pass
                        else:
                            raise RuntimeError('Nicht unterstützter oder potenziell gefährlicher Archiv-Eintrag.')
                    for out in members:
                        before_sizes[str(out)]=self._local_tree_bytes(out)
                    t.extractall(destination,filter='data')
            elif name.endswith(('.rar','.7z')):
                if name.endswith('.rar'):
                    tool=shutil.which('unar') or shutil.which('unrar') or shutil.which('7zz') or shutil.which('7z')
                else:
                    tool=shutil.which('7zz') or shutil.which('7z') or shutil.which('unar')
                if not tool:
                    raise RuntimeError('Archivprogramm fehlt. Installiere unter Debian: sudo apt install 7zip unar unrar-free.')
                if Path(tool).name in ('7z','7zz'):
                    listing=subprocess.run([tool,'l','-slt',str(source)],capture_output=True,text=True)
                    if listing.returncode:
                        raise RuntimeError(listing.stderr or listing.stdout or 'Archiv kann nicht gelesen werden.')
                    current={}
                    for line in listing.stdout.splitlines()+['']:
                        if not line.strip():
                            rel=current.get('Path','')
                            if rel and rel not in (str(source),):
                                out=(destination/rel).resolve()
                                if destination.resolve() not in out.parents and out!=destination.resolve():
                                    raise RuntimeError('Unsicherer Archivpfad wurde blockiert.')
                                if current.get('Folder')=='+':
                                    created_dirs.append(str(out))
                                else:
                                    members.append(out)
                                    try: before_sizes[str(out)]=self._local_tree_bytes(out)
                                    except Exception: before_sizes[str(out)]=0
                            current={}
                        elif ' = ' in line:
                            key,value=line.split(' = ',1); current[key]=value
                    cmd=[tool,'x','-y',f'-o{destination}',str(source)]
                elif Path(tool).name=='unar':
                    cmd=[tool,'-o',str(destination),str(source)]
                else:
                    cmd=[tool,'x','-o+',str(source),str(destination)]
                result=subprocess.run(cmd,capture_output=True,text=True)
                if result.returncode:
                    raise RuntimeError(result.stderr or result.stdout or 'Entpacken fehlgeschlagen.')
            else:
                raise RuntimeError('Dieses Archivformat wird nicht unterstützt.')

            deltas={}
            for out in members:
                delta=self._local_tree_bytes(out)-before_sizes.get(str(out),0)
                if delta:
                    deltas[str(out)]=delta
            if deltas or created_dirs:
                self._apply_size_cache_deltas(deltas, created_paths=created_dirs)
            self.active.load(self.active.path)
            self.set_action_status('archive_extract')
            self.statusBar().showMessage(self.tr('extracted')+source.name)
        except Exception as e:
            # A failed extraction may still have written some members. Reconcile
            # only the paths discovered before extraction, never the whole cache.
            deltas={}
            for out in members:
                delta=self._local_tree_bytes(out)-before_sizes.get(str(out),0)
                if delta:
                    deltas[str(out)]=delta
            if deltas or created_dirs:
                self._apply_size_cache_deltas(deltas, created_paths=created_dirs)
            QMessageBox.warning(self,self.tr('extract_error'),str(e))
    def open_archive_member(self, archive, member):
        try:
            import tempfile
            suffix=Path(member).suffix
            cache=Path.home()/'.cache/lunacommander/archive-open'
            cache.mkdir(parents=True,exist_ok=True)
            target=cache/(Path(member).name)
            if archive.name.lower().endswith('.zip'):
                with zipfile.ZipFile(archive) as z:
                    info=z.getinfo(member)
                    if info.file_size > 512*1024*1024: raise RuntimeError('Datei ist für das direkte Öffnen zu groß (über 512 MB).')
                    target.write_bytes(z.read(info))
            elif archive.name.lower().endswith(('.tar','.tar.gz','.tgz','.tar.xz','.txz','.tar.bz2','.tbz2','.tar.zst')):
                with tarfile.open(archive,'r:*') as t:
                    info=t.getmember(member)
                    if not info.isfile() or info.size > 512*1024*1024: raise RuntimeError('Datei kann nicht direkt geöffnet werden oder ist zu groß.')
                    stream=t.extractfile(info)
                    if stream is None: raise RuntimeError('Datei konnte nicht gelesen werden.')
                    target.write_bytes(stream.read())
            else:
                tool=shutil.which('7zz') or shutil.which('7z')
                if not tool: raise RuntimeError('7zip wird zum Öffnen dieser Archivdatei benötigt.')
                result=subprocess.run([tool,'e','-y',f'-o{cache}',str(archive),member],capture_output=True,text=True)
                if result.returncode: raise RuntimeError(result.stderr or result.stdout or 'Datei konnte nicht extrahiert werden.')
                target=cache/Path(member).name
            from PySide6.QtGui import QDesktopServices
            from PySide6.QtCore import QUrl
            QDesktopServices.openUrl(QUrl.fromLocalFile(str(target)))
        except Exception as e: QMessageBox.warning(self,self.tr('open_archive_error'),str(e))
    def find_duplicates(self):
        """Show duplicate groups; filesystem walking and hashing run in QThreadPool."""
        pane = self.active or self.left
        if pane.remote or pane.archive_file:
            QMessageBox.information(self, self.tr('duplicates_title'), self.tr('archive_local_only'))
            return
        dialog = QDialog(self)
        dialog.setWindowTitle(self.tr('duplicates_title'))
        dialog.resize(1000, 620)
        layout = QVBoxLayout(dialog)
        folder_row = QHBoxLayout()
        folder = QLineEdit(str(Path(pane.path).expanduser()))
        browse = QPushButton(self.tr('browse'))
        folder_row.addWidget(QLabel(self.tr('duplicates_folder')))
        folder_row.addWidget(folder, 1)
        folder_row.addWidget(browse)
        layout.addLayout(folder_row)
        filter_row = QHBoxLayout()
        filter_row.addWidget(QLabel(self.tr('type') + ':'))
        type_filter = QLineEdit()
        type_filter.setPlaceholderText('*.pdf; *.jpg; *.mp3  (leer = alle)')
        type_filter.setToolTip('Dateiendungen oder Muster, getrennt durch Leerzeichen oder Semikolon')
        filter_row.addWidget(type_filter, 1)
        layout.addLayout(filter_row)
        recursive = QCheckBox(self.tr('duplicates_recursive'))
        recursive.setChecked(True)
        layout.addWidget(recursive)
        tree = QTreeWidget()
        tree.setHeaderLabels([self.tr('name'), self.tr('size'), self.tr('type'), self.tr('duplicates_mark')])
        tree.setAlternatingRowColors(True)
        tree.setColumnWidth(1, 115)
        tree.setColumnWidth(2, 105)
        tree.setColumnWidth(3, 175)
        tree.header().setSectionResizeMode(0, QHeaderView.Stretch)
        tree.header().setSectionResizeMode(1, QHeaderView.ResizeToContents)
        tree.header().setSectionResizeMode(2, QHeaderView.ResizeToContents)
        tree.header().setSectionResizeMode(3, QHeaderView.ResizeToContents)
        tree.setColumnWidth(0, 650)
        tree.setSelectionMode(QAbstractItemView.ExtendedSelection)
        layout.addWidget(tree, 1)
        status_row = QHBoxLayout()
        progress = QProgressBar(); progress.setRange(0, 0); progress.hide()
        status = QLabel('')
        status_row.addWidget(progress, 1); status_row.addWidget(status)
        layout.addLayout(status_row)
        buttons = QHBoxLayout()
        start = QPushButton(self.tr('duplicates_start'))
        stop = QPushButton(self.tr('duplicates_stop')); stop.setEnabled(False)
        delete = QPushButton(self.tr('duplicates_delete')); delete.setEnabled(False)
        close = QPushButton(self.tr('close') if self.tr('close') != 'close' else self.tr('cancel'))
        buttons.addWidget(start); buttons.addWidget(stop); buttons.addStretch(1); buttons.addWidget(delete); buttons.addWidget(close)
        layout.addLayout(buttons)
        state = {'worker': None, 'groups': []}

        def browse_folder():
            chosen = QFileDialog.getExistingDirectory(dialog, self.tr('duplicates_folder'), folder.text())
            if chosen: folder.setText(chosen)

        def scan_finished(groups, cancelled, error):
            progress.hide(); start.setEnabled(True); stop.setEnabled(False); state['worker'] = None
            tree.clear(); state['groups'] = groups
            if error:
                status.setText(self.tr('duplicates_error'))
                QMessageBox.warning(dialog, self.tr('duplicates_error'), error)
                return
            for index, paths in enumerate(groups, 1):
                try: size = Path(paths[0]).stat().st_size
                except OSError: size = 0
                parent = QTreeWidgetItem([f"{self.tr('duplicates_groups')} {index} ({len(paths)})", format_file_size(size), '', ''])
                parent.setExpanded(True); tree.addTopLevelItem(parent)
                # Deterministic protected original: first path, never checkable.
                for pos, path in enumerate(sorted(paths)):
                    suffix = Path(path).suffix.lower() or '—'
                    item = QTreeWidgetItem([Path(path).name, format_file_size(size), suffix, self.tr('duplicates_original') if pos == 0 else self.tr('duplicates_mark')])
                    item.setToolTip(0, path); item.setData(0, Qt.UserRole, path)
                    if pos:
                        item.setFlags(item.flags() | Qt.ItemIsUserCheckable)
                        item.setCheckState(0, Qt.Unchecked)
                    else:
                        item.setFlags(item.flags() & ~Qt.ItemIsUserCheckable)
                    parent.addChild(item)
            delete.setEnabled(bool(groups))
            status.setText(self.tr('duplicates_done') if not cancelled else self.tr('search_cancelled'))
            if not groups and not cancelled: status.setText(self.tr('duplicates_none'))

        def start_scan():
            base = Path(folder.text()).expanduser()
            if not base.is_dir():
                QMessageBox.warning(dialog, self.tr('duplicates_error'), self.tr('search_invalid_path')); return
            old = state.get('worker')
            if old: old.cancel()
            tree.clear(); delete.setEnabled(False); status.setText(self.tr('duplicates_running'))
            progress.show(); start.setEnabled(False); stop.setEnabled(True)
            worker = DuplicateScanWorker(base, recursive.isChecked(), type_filter=type_filter.text())
            state['worker'] = worker
            worker.signals.finished.connect(scan_finished)
            QThreadPool.globalInstance().start(worker)

        def stop_scan():
            worker = state.get('worker')
            if worker:
                worker.cancel(); stop.setEnabled(False); status.setText(self.tr('search_stopping'))

        def delete_selected():
            paths = []
            for i in range(tree.topLevelItemCount()):
                parent = tree.topLevelItem(i)
                for j in range(parent.childCount()):
                    item = parent.child(j)
                    if item.checkState(0) == Qt.Checked:
                        paths.append(item.data(0, Qt.UserRole))
            if not paths: return
            answer = QMessageBox.question(dialog, self.tr('duplicates_confirm'), self.tr('duplicates_confirm_text') + '\n\n' + '\n'.join(paths[:8]), QMessageBox.Yes | QMessageBox.No, QMessageBox.No)
            if answer != QMessageBox.Yes: return
            removed = 0; errors = []
            for path in paths:
                try: os.remove(path); removed += 1
                except OSError as exc: errors.append(f'{path}: {exc}')
            start_scan()
            if errors:
                QMessageBox.warning(dialog, self.tr('duplicates_error'), f'{removed} gelöscht; {len(errors)} Fehler.\n' + '\n'.join(errors[:5]))

        browse.clicked.connect(browse_folder)
        start.clicked.connect(start_scan); stop.clicked.connect(stop_scan)
        delete.clicked.connect(delete_selected); close.clicked.connect(dialog.reject)
        dialog.finished.connect(lambda _=0: state['worker'].cancel() if state.get('worker') else None)
        dialog.exec()

    def search_files(self):
        """Open the integrated, filterable file search dialog."""
        pane = self.active or self.left
        if pane.remote:
            QMessageBox.information(self, self.tr('search'), self.tr('remote_search_unavailable'))
            return
        if pane.archive_file:
            QMessageBox.information(self, self.tr('search'), self.tr('archive_local_only'))
            return

        d = QDialog(self)
        d.setWindowTitle(self.tr('search_title'))
        d.setMinimumSize(690, 650)
        d.resize(760, 700)
        d.setObjectName('searchDialog')
        outer = QVBoxLayout(d)
        outer.setContentsMargins(18, 16, 18, 16)
        outer.setSpacing(12)

        intro = QLabel(self.tr('search_subtitle'))
        intro.setObjectName('searchIntro')
        outer.addWidget(intro)

        path_row = QHBoxLayout()
        path_label = QLabel(self.tr('search_path'))
        path_label.setMinimumWidth(105)
        path = QLineEdit(str(Path(pane.path).expanduser()))
        path.setClearButtonEnabled(True)
        browse = QPushButton(self.tr('browse'))
        path_row.addWidget(path_label)
        path_row.addWidget(path, 1)
        path_row.addWidget(browse)
        outer.addLayout(path_row)

        term_row = QHBoxLayout()
        term_label = QLabel(self.tr('search_term'))
        term_label.setMinimumWidth(105)
        term = QLineEdit()
        term.setPlaceholderText(self.tr('search_placeholder'))
        term.setClearButtonEnabled(True)
        term_row.addWidget(term_label)
        term_row.addWidget(term, 1)
        outer.addLayout(term_row)

        tabs = QTabWidget()
        tabs.setMinimumHeight(190)
        general = QWidget()
        general_layout = QVBoxLayout(general)
        general_layout.setContentsMargins(12, 10, 12, 10)
        general_layout.setSpacing(2)
        case_sensitive = QCheckBox(self.tr('search_case'))
        whole_word = QCheckBox(self.tr('search_whole'))
        recursive = QCheckBox(self.tr('search_recursive'))
        recursive.setChecked(True)
        hidden = QCheckBox(self.tr('search_hidden'))
        general_layout.addWidget(case_sensitive)
        general_layout.addWidget(whole_word)
        general_layout.addWidget(recursive)
        general_layout.addWidget(hidden)
        for option in (case_sensitive, whole_word, recursive, hidden):
            option.setMinimumHeight(30)
        general_layout.addStretch(1)
        tabs.addTab(general, self.tr('search_tab_general'))

        types = QWidget()
        types_layout = QFormLayout(types)
        patterns = QLineEdit()
        patterns.setPlaceholderText('*.pdf; *.jpg; *.zip')
        patterns.setText('*')
        types_layout.addRow(self.tr('search_filetypes'), patterns)
        tabs.addTab(types, self.tr('search_tab_types'))

        size_tab = QWidget()
        size_layout = QFormLayout(size_tab)
        min_size = QSpinBox(); min_size.setRange(0, 2_000_000); min_size.setSuffix(' MB')
        max_size = QSpinBox(); max_size.setRange(0, 2_000_000); max_size.setSuffix(' MB')
        size_layout.addRow(self.tr('search_min_size'), min_size)
        size_layout.addRow(self.tr('search_max_size'), max_size)
        size_note = QLabel(self.tr('search_size_note'))
        size_note.setWordWrap(True)
        size_layout.addRow(size_note)
        tabs.addTab(size_tab, self.tr('search_tab_size'))
        outer.addWidget(tabs, 1)

        result_header = QHBoxLayout()
        result_title = QLabel(self.tr('search_results'))
        result_title.setObjectName('searchResultTitle')
        count_label = QLabel('')
        count_label.setObjectName('searchCount')
        result_header.addWidget(result_title)
        result_header.addStretch(1)
        result_header.addWidget(count_label)
        outer.addLayout(result_header)

        results = QListWidget()
        results.setObjectName('searchResults')
        results.setAlternatingRowColors(True)
        results.setSelectionMode(QAbstractItemView.SingleSelection)
        results.setMinimumHeight(115)
        outer.addWidget(results, 1)

        progress_row = QHBoxLayout()
        progress = QProgressBar()
        progress.setRange(0, 0)
        progress.setTextVisible(False)
        progress.setFixedHeight(9)
        progress.hide()
        search_status = QLabel('')
        search_status.setObjectName('searchCount')
        progress_row.addWidget(progress, 1)
        progress_row.addWidget(search_status)
        outer.addLayout(progress_row)

        footer = QHBoxLayout()
        presets = QComboBox()
        presets.addItem(self.tr('search_presets'))
        presets.addItem(self.tr('search_preset_documents'))
        presets.addItem(self.tr('search_preset_images'))
        presets.addItem(self.tr('search_preset_archives'))
        footer.addWidget(presets)
        footer.addStretch(1)
        search_button = QPushButton(self.tr('search_run'))
        search_button.setObjectName('searchPrimary')
        cancel_button = QPushButton(self.tr('cancel'))
        footer.addWidget(search_button)
        footer.addWidget(cancel_button)
        outer.addLayout(footer)

        def browse_folder():
            chosen = QFileDialog.getExistingDirectory(d, self.tr('search_path'), path.text() or str(Path.home()))
            if chosen:
                path.setText(chosen)

        def apply_preset(index):
            values = {1: '*.pdf;*.odt;*.doc;*.docx;*.txt;*.rtf',
                      2: '*.png;*.jpg;*.jpeg;*.gif;*.webp;*.svg',
                      3: '*.zip;*.7z;*.rar;*.tar;*.tar.gz;*.tgz'}
            if index in values:
                patterns.setText(values[index])

        browse.clicked.connect(browse_folder)
        presets.currentIndexChanged.connect(apply_preset)
        active_worker = {'worker': None}

        found_paths = []
        def add_results(batch):
            for full in batch:
                found_paths.append(full)
                item = QListWidgetItem(full)
                item.setToolTip(full)
                results.addItem(item)
            count_label.setText(str(len(found_paths)) + ('+' if len(found_paths) >= 1000 else ''))

        def search_finished(count, was_cancelled, error):
            progress.hide()
            search_button.setEnabled(True)
            cancel_button.setText(self.tr('cancel'))
            cancel_button.setEnabled(True)
            active_worker['worker'] = None
            if error:
                search_status.setText(self.tr('search_error'))
                QMessageBox.warning(d, self.tr('search_error'), error)
            elif was_cancelled:
                search_status.setText(self.tr('search_cancelled'))
            else:
                search_status.setText(self.tr('search_complete'))
            if not found_paths:
                results.addItem(self.tr('no_matches'))
            count_label.setText(str(count) + ('+' if count >= 1000 else ''))

        def run_search():
            query = term.text().strip()
            base = Path(path.text()).expanduser()
            if not query:
                search_status.setText(self.tr('search_enter_term'))
                term.setFocus()
                return
            if not base.is_dir():
                QMessageBox.warning(d, self.tr('search_error'), self.tr('search_invalid_path'))
                path.setFocus()
                return
            if min_size.value() and max_size.value() and min_size.value() > max_size.value():
                QMessageBox.warning(d, self.tr('search_error'), self.tr('search_size_invalid'))
                return
            previous = active_worker.get('worker')
            if previous:
                previous.cancel()
            found_paths.clear()
            results.clear()
            count_label.clear()
            search_status.setText(self.tr('search_running'))
            progress.show()
            search_button.setEnabled(False)
            cancel_button.setText(self.tr('search_stop'))
            cancel_button.setEnabled(True)
            masks = [x.strip() for x in patterns.text().split(';') if x.strip()] or ['*']
            worker = SearchWorker(
                base=base, query=query,
                case_sensitive=case_sensitive.isChecked(),
                whole_word=whole_word.isChecked(),
                recursive=recursive.isChecked(),
                include_hidden=hidden.isChecked(),
                masks=masks,
                min_bytes=min_size.value() * 1024 * 1024,
                max_bytes=max_size.value() * 1024 * 1024 if max_size.value() else None)
            active_worker['worker'] = worker
            worker.signals.batch.connect(add_results)
            worker.signals.finished.connect(search_finished)
            QThreadPool.globalInstance().start(worker)

        def stop_or_close():
            worker = active_worker.get('worker')
            if worker:
                worker.cancel()
                search_status.setText(self.tr('search_stopping'))
                cancel_button.setEnabled(False)
            else:
                d.reject()

        cancel_button.clicked.connect(stop_or_close)

        def open_result(item=None):
            item = item or results.currentItem()
            if not item or item.text() == self.tr('no_matches'):
                return
            target = Path(item.text())
            try:
                from PySide6.QtGui import QDesktopServices
                from PySide6.QtCore import QUrl
                QDesktopServices.openUrl(QUrl.fromLocalFile(str(target)))
            except Exception as exc:
                QMessageBox.warning(d, self.tr('search_error'), str(exc))

        search_button.clicked.connect(run_search)
        results.itemDoubleClicked.connect(open_result)
        term.returnPressed.connect(run_search)
        results.setContextMenuPolicy(Qt.CustomContextMenu)
        def result_menu(pos):
            item = results.itemAt(pos)
            if not item or item.text() == self.tr('no_matches'):
                return
            menu = QMenu(results)
            open_action = menu.addAction(self.tr('search_open_folder'))
            copy_action = menu.addAction(self.tr('search_copy_path'))
            chosen = menu.exec(results.mapToGlobal(pos))
            if chosen == open_action:
                open_result(item)
            elif chosen == copy_action:
                QApplication.clipboard().setText(item.text())
        results.customContextMenuRequested.connect(result_menu)

        d.setStyleSheet(self.search_stylesheet())
        term.setFocus()
        d.exec()

    def search_stylesheet(self):
        return """
        QDialog#searchDialog { background:#0b192b; color:#eaf2ff; }
        QDialog#searchDialog QLabel { color:#eaf2ff; }
        QDialog#searchDialog QLabel#searchIntro { color:#b8c8e4; font-size:13px; padding:2px 2px 7px; }
        QDialog#searchDialog QLabel#searchResultTitle { font-size:14px; font-weight:700; }
        QDialog#searchDialog QLabel#searchCount { color:#c9a7ff; font-weight:700; }
        QDialog#searchDialog QLineEdit, QDialog#searchDialog QSpinBox, QDialog#searchDialog QComboBox {
            background:#102b45; color:#f4f7ff; border:1px solid #37658e; border-radius:7px;
            padding:8px 10px; selection-background-color:#7535d4; min-height:20px;
        }
        QDialog#searchDialog QLineEdit:focus, QDialog#searchDialog QSpinBox:focus {
            border:1px solid #bd75ff;
        }
        QDialog#searchDialog QTabWidget::pane { border:1px solid #315b88; border-radius:9px; background:#10243b; }
        QDialog#searchDialog QTabBar::tab {
            background:#142e4a; color:#dce8fb; border:1px solid #315b88; padding:10px 16px;
            margin-right:3px; border-top-left-radius:7px; border-top-right-radius:7px;
        }
        QDialog#searchDialog QTabBar::tab:selected { background:#5820a4; color:white; border-color:#b46cff; }
        QDialog#searchDialog QCheckBox { spacing:10px; padding:7px 4px; color:#edf3ff; }
        QDialog#searchDialog QCheckBox::indicator { width:18px; height:18px; }
        QDialog#searchDialog QCheckBox::indicator:unchecked { background:#102b45; border:1px solid #7190b2; border-radius:5px; }
        QDialog#searchDialog QCheckBox::indicator:checked { background:#a43cff; border:1px solid #d4a2ff; border-radius:5px; }
        QDialog#searchDialog QListWidget { background:#081727; color:#eaf2ff; border:1px solid #315b88; border-radius:8px; padding:5px; }
        QDialog#searchDialog QListWidget::item { padding:7px; border-radius:4px; }
        QDialog#searchDialog QListWidget::item:selected { background:#174e83; }
        QDialog#searchDialog QPushButton { background:#173c5d; color:white; border:1px solid #4a80b2; border-radius:8px; padding:9px 16px; min-width:90px; }
        QDialog#searchDialog QPushButton:hover { background:#245b87; border-color:#8dbfff; }
        QDialog#searchDialog QPushButton#searchPrimary { background:#7227c4; border:1px solid #d49aff; font-weight:700; min-width:125px; }
        QDialog#searchDialog QPushButton#searchPrimary:hover { background:#8d35e4; }
        QDialog#searchDialog QTabBar { background:transparent; }
        """
    def load_config(self):
        try:self.config=json.loads(self.config_path.read_text())
        except Exception:self.config={}
    def save_config(self):
        self.config_path.parent.mkdir(parents=True,exist_ok=True); self.config_path.write_text(json.dumps(self.config,indent=2)); os.chmod(self.config_path,0o600)
    def remember_open_with(self, target, program):
        name=target.name.lower()
        ext=next((x for x in ('.tar.gz','.tar.xz','.tar.bz2') if name.endswith(x)),target.suffix.lower()) or '[no-extension]'
        parts=shlex.split(str(program))
        if not parts:
            return
        executable=shutil.which(parts[0]) or (parts[0] if os.path.isabs(parts[0]) else None)
        if not executable:
            return
        # Keep arguments such as LunaPaket's --open-deb switch; otherwise
        # double-click would launch the wrong mode or fall back to xdg-open.
        stored=shlex.join([executable]+parts[1:])
        apps=self.config.setdefault('open_with_apps',{})
        entry=apps.get(ext,{})
        # Migrate the old single-favorite format without discarding it.
        if isinstance(entry,dict):
            favorites=list(entry.get('favorites',[]))
            legacy=entry.get('program')
            if legacy:
                favorites.append({'program':legacy,'name':entry.get('name') or Path(shlex.split(legacy)[0]).name})
        elif isinstance(entry,list):
            favorites=list(entry)
        else:
            favorites=[]
        identity=os.path.realpath(executable)
        updated=[]
        for favorite in favorites:
            if not isinstance(favorite,dict) or not favorite.get('program'):
                continue
            try:
                favorite_parts=shlex.split(favorite['program'])
                favorite_exe=shutil.which(favorite_parts[0]) or favorite_parts[0]
                if os.path.realpath(favorite_exe)==identity and favorite_parts[1:]==parts[1:]:
                    continue
            except Exception:
                continue
            updated.append(favorite)
        updated.append({'program':stored,'name':Path(executable).name})
        # Keep the most recently chosen handler as the double-click default,
        # while preserving every other favorite independently.
        apps[ext]={'program':stored,'name':Path(executable).name,'favorites':updated}
        self.save_config()

    def open_with_suggestions(self, target):
        """Return installed, sensible applications for a file type; remembered choice first."""
        name=target.name.lower()
        ext=next((x for x in ('.tar.gz','.tar.xz','.tar.bz2') if name.endswith(x)),target.suffix.lower())
        groups={
            'video': ('.mp4','.mkv','.avi','.mov','.wmv','.webm','.mpeg','.mpg','.m4v','.ts','.mts','.m2ts','.flv','.vob','.ogv','.3gp'),
            'audio': ('.mp3','.wav','.flac','.ogg','.opus','.m4a','.aac','.wma','.aiff','.aif','.ape','.alac','.mid','.midi','.amr','.ac3','.dts','.dsf','.wv'),
            'image': ('.jpg','.jpeg','.png','.gif','.bmp','.webp','.tif','.tiff','.avif','.svg'),
            'pdf': ('.pdf',),
            'text': ('.txt','.md','.log','.csv','.json','.xml','.yaml','.yml','.ini','.conf','.py','.sh','.html','.css','.js','.desktop'),
            'office': ('.doc','.docx','.odt','.rtf','.xls','.xlsx','.ods','.ppt','.pptx','.odp'),
            'archive': ('.zip','.rar','.7z','.tar','.gz','.tgz','.xz','.bz2','.tar.gz','.tar.xz','.tar.bz2'),
            'ebook': ('.epub','.mobi'),
            'package': ('.deb',),
        }
        candidates={
            'video': [('VLC','vlc'),('MPV','mpv')],
            'audio': [('VLC','vlc'),('MPV','mpv'),('Audacious','audacious')],
            'image': [('Bildbetrachter','loupe'),('Ristretto','ristretto'),('Eye of GNOME','eog'),('Gwenview','gwenview'),('Feh','feh')],
            'pdf': [('Document Viewer','evince'),('Atril','atril'),('Okular','okular'),('Xreader','xreader')],
            'text': [('Mousepad','mousepad'),('Geany','geany'),('Kate','kate'),('Gedit','gedit'),('Xed','xed')],
            'office': [('LibreOffice','libreoffice'),('OnlyOffice','onlyoffice-desktopeditors')],
            'archive': [('Engrampa','engrampa'),('File Roller','file-roller'),('Ark','ark'),('Xarchiver','xarchiver')],
            'ebook': [('Calibre','ebook-viewer'),('Foliate','foliate'),('Okular','okular')],
            'package': [('LunaPaket','lunapaket --open-deb')],
        }
        kind=next((k for k,extensions in groups.items() if ext in extensions),None)
        result=[]; seen=set()
        remembered=self.config.get('open_with_apps',{}).get(ext,{})
        if isinstance(remembered,dict):
            favorites=list(remembered.get('favorites',[]))
            # Include legacy/default favorite if it is not already in the list.
            if remembered.get('program'):
                favorites.append({'program':remembered['program'],'name':remembered.get('name','')})
        elif isinstance(remembered,list):
            favorites=list(remembered)
        else:
            favorites=[]
        for favorite in favorites:
            if not isinstance(favorite,dict) or not favorite.get('program'):
                continue
            try:
                parts=shlex.split(favorite['program'])
                if not parts:
                    continue
                executable=shutil.which(parts[0]) or (parts[0] if Path(parts[0]).is_file() else None)
            except Exception:
                parts=[]; executable=None
            if executable and os.access(executable,os.X_OK):
                identity=os.path.realpath(executable)
                # Keep distinct commands even when they use the same binary
                # with different arguments; avoid only exact duplicates.
                command=shlex.join([executable]+parts[1:])
                if command not in {item[1] for item in result}:
                    result.append((favorite.get('name') or Path(executable).name,command,True))
                seen.add(identity)
        for name,command in candidates.get(kind,[]):
            parts=shlex.split(command)
            program=shutil.which(parts[0]) if parts else None
            if program and os.path.realpath(program) not in seen:
                result.append((name,shlex.join([program]+parts[1:]),False)); seen.add(os.path.realpath(program))
        return result
    def connect_remote(self,proto):
        d=QDialog(self);d.setWindowTitle(proto+' '+self.tr('connect').lower());f=QFormLayout(d);last=self.config.get('last_connection',{}); host=QLineEdit(last.get('host',''));port=QLineEdit(str(last.get('port',{'FTP':21,'FTPS':21,'SFTP':22}[proto])));user=QLineEdit(last.get('user',''));pw=QLineEdit(last.get('password',''));pw.setEchoMode(QLineEdit.Password)
        for label,w in [('Server',host),('Port',port),('Benutzer',user),('Passwort',pw)]:f.addRow(label,w)
        buttons=QDialogButtonBox(); connect_btn=buttons.addButton('Verbinden',QDialogButtonBox.AcceptRole); cancel_btn=buttons.addButton(self.tr('cancel'),QDialogButtonBox.RejectRole); f.addRow(buttons); connect_btn.clicked.connect(d.accept); cancel_btn.clicked.connect(d.reject)
        if d.exec()!=QDialog.Accepted:return
        r=None
        try:
            # Login alone is not enough: verify that the server also accepts a
            # directory listing before replacing the pane's current connection.
            # Otherwise Pane.load() can swallow the listing error and the status
            # bar would incorrectly report a successful connection.
            r=Remote(proto,host.text(),int(port.text()),user.text(),pw.text())
            r.list('/')
            pane=self.active or self.left
            old_remote=pane.remote
            pane.remote=r
            pane.load('/')
            if pane.path != '/':
                raise RuntimeError('Die FTP-Verbindung wurde aufgebaut, aber das Startverzeichnis konnte nicht geladen werden.')
            if old_remote and old_remote is not r:
                old_remote.close()
            self.config['last_connection']={'host':host.text(),'port':int(port.text()),'user':user.text(),'password':pw.text(),'proto':proto}
            self.save_config()
            self.statusBar().showMessage(proto+' '+self.tr('connected'))
        except Exception as e:
            if r is not None:
                try: r.close()
                except Exception: pass
            QMessageBox.critical(self,self.tr('connection_error'),str(e))
    def disconnect(self):
        p=self.active or self.left
        if p.remote:p.remote.close();p.remote=None;p.load(str(Path.home()))
    def refresh(self):self.left.load(self.left.path);self.right.load(self.right.path)
    def other(self,p):return self.right if p is self.left else self.left
    def ask_name(self,title,label,default=''):
        # Use our own dialog so the right-click menu inside the name field
        # follows LunaCommander's selected language as well.
        d=QDialog(self); d.setWindowTitle(title)
        form=QFormLayout(d)
        field=LocalizedLineEdit(self, str(default)); field.selectAll()
        form.addRow(label, field)
        buttons=QDialogButtonBox(QDialogButtonBox.Ok|QDialogButtonBox.Cancel)
        buttons.button(QDialogButtonBox.Ok).setText(self.tr('ok'))
        buttons.button(QDialogButtonBox.Cancel).setText(self.tr('cancel'))
        buttons.accepted.connect(d.accept); buttons.rejected.connect(d.reject)
        form.addRow(buttons); field.setFocus()
        return field.text().strip() if d.exec()==QDialog.Accepted else None
    def new_folder(self):
        p=self.active;n=self.ask_name(self.tr('new_folder'),self.tr('folder_name'))
        if n:
            try:
                p.remote.mkdir(posixpath.join(p.path,n)) if p.remote else Path(p.path,n).mkdir()
                if not p.remote and not p.archive_file:
                    self._apply_size_cache_deltas({}, created_paths=[str(Path(p.path, n))])
                p.load(p.path)
                self.set_action_status('create_folder', detail='Ordner erstellt' if self.language == 'de' else 'Folder created')
            except Exception as e:QMessageBox.warning(self,self.tr('generic_error'),str(e))
    def new_file(self):
        p=self.active;n=self.ask_name(self.tr('new_file'),self.tr('file_name'))
        if n:
            try:
                if p.remote:
                    path=posixpath.join(p.path,n)
                    if p.remote.proto=='SFTP':p.remote.client.open(path,'wb').close()
                    else:
                        import io;p.remote.client.storbinary('STOR '+path,io.BytesIO(b''))
                else:Path(p.path,n).touch(exist_ok=False)
                if not p.remote and not p.archive_file:
                    self._apply_size_cache_deltas({}, created_paths=[str(Path(p.path, n))])
                p.load(p.path)
                self.set_action_status('create_file', detail='Datei erstellt' if self.language == 'de' else 'File created')
            except Exception as e:QMessageBox.warning(self,self.tr('generic_error'),str(e))
    def rename(self):
        p=self.active;r=p.selected()
        if not r or r[0]=='..':return
        n=self.ask_name(self.tr('rename'),self.tr('new_name'),r[0])
        if n:
            try:
                if n == r[0]:
                    return
                new_target=p.target(n)
                if self.target_exists_for_pane(p,new_target):
                    QMessageBox.warning(self,self.tr('target_exists'),self.tr('rename_exists').format(name=n))
                    return
                old_target = p.target(r[0])
                if p.remote:p.remote.client.rename(old_target,new_target)
                else:Path(old_target).rename(new_target)
                if not p.remote and not p.archive_file:
                    self._apply_size_cache_deltas({}, renamed_paths={old_target: new_target})
                p.load(p.path)
                self.set_action_status('rename', files=1)
            except Exception as e:QMessageBox.warning(self,self.tr('generic_error'),str(e))
    def delete_archive_member(self, archive, member, is_dir):
        """Remove one member or a complete directory subtree from an archive."""
        import tempfile
        archive=Path(archive); low=archive.name.lower(); member=member.strip('/')
        if not member: raise RuntimeError('Das Archiv selbst kann hier nicht gelöscht werden.')
        def selected(name):
            name=name.replace('\\','/').strip('/')
            return name==member or (is_dir and name.startswith(member+'/'))
        if low.endswith('.zip'):
            fd,tmp=tempfile.mkstemp(prefix='lunacommander-delete-',suffix='.zip',dir=str(archive.parent)); os.close(fd)
            try:
                with zipfile.ZipFile(archive,'r') as src, zipfile.ZipFile(tmp,'w') as dst:
                    for info in src.infolist():
                        if selected(info.filename): continue
                        dst.writestr(info,src.read(info.filename) if not info.is_dir() else b'')
                os.replace(tmp,archive)
            finally:
                if os.path.exists(tmp): os.unlink(tmp)
        elif low.endswith(('.tar','.tar.gz','.tgz','.tar.xz','.txz','.tar.bz2','.tbz2')):
            fd,tmp=tempfile.mkstemp(prefix='lunacommander-delete-',suffix=''.join(archive.suffixes) or '.tar',dir=str(archive.parent)); os.close(fd)
            try:
                mode='w:gz' if low.endswith(('.tar.gz','.tgz')) else 'w:xz' if low.endswith(('.tar.xz','.txz')) else 'w:bz2' if low.endswith(('.tar.bz2','.tbz2')) else 'w'
                with tarfile.open(archive,'r:*') as src, tarfile.open(tmp,mode) as dst:
                    for info in src.getmembers():
                        if selected(info.name): continue
                        stream=src.extractfile(info) if info.isfile() else None
                        if stream is None: dst.addfile(info)
                        else:
                            with stream: dst.addfile(info,stream)
                os.replace(tmp,archive)
            finally:
                if os.path.exists(tmp): os.unlink(tmp)
        elif low.endswith(('.7z','.rar')):
            tool=shutil.which('7zz') or shutil.which('7z')
            if not tool: raise RuntimeError('Zum Bearbeiten dieses Archivs wird 7-Zip benötigt.')
            if low.endswith('.rar'):
                raise RuntimeError('RAR-Archive können mit den freien Debian-Werkzeugen nicht zuverlässig bearbeitet werden.')
            cmd=[tool,'d',str(archive),member]
            if is_dir: cmd.append('-r')
            result=subprocess.run(cmd,capture_output=True,text=True)
            if result.returncode: raise RuntimeError(result.stderr or result.stdout or 'Eintrag konnte nicht aus dem Archiv gelöscht werden.')
        else: raise RuntimeError('Das Löschen wird für dieses Archivformat nicht unterstützt.')

    def delete(self):
        p=self.active
        if p is None:return
        rows=[]
        for item in p.tree.selectedItems():
            row=item.data(0,Qt.UserRole)
            if row and row[0] != '..':
                rows.append((row[0],bool(row[1]),row[2]))
        if not rows:
            row=p.selected()
            if row and row[0] != '..':
                rows=[(row[0],bool(row[1]),row[2])]
        if not rows:return
        # Avoid separately deleting children already covered by a selected directory.
        filtered=[]
        for name,is_dir,size in rows:
            if any(parent_is_dir and name.startswith(parent.rstrip('/')+'/')
                   for parent,parent_is_dir,_ in rows if parent != name):
                continue
            filtered.append((name,is_dir,size))
        rows=filtered
        if not rows:return
        if len(rows)==1:
            prompt=self.tr('delete_confirm').format(name=rows[0][0])
        else:
            count=len(rows)
            prompt={
                'de':f'{count} markierte Dateien und Ordner wirklich löschen?',
                'en':f'Really delete {count} selected files and folders?',
                'fr':f'Supprimer les {count} fichiers et dossiers sélectionnés ({count}) ?',
                'it':f'Eliminare i {count} file e cartelle selezionati?',
                'nl':f'{count} geselecteerde bestanden en mappen echt verwijderen?'
            }.get(self.language,f'Really delete {count} selected files and folders?')
        box=QMessageBox(self)
        box.setWindowTitle(self.tr('delete_title'))
        box.setText(prompt)
        no_btn=box.addButton(self.tr('no'),QMessageBox.RejectRole)
        yes_btn=box.addButton(self.tr('yes'),QMessageBox.DestructiveRole)
        box.setDefaultButton(no_btn)
        box.exec()
        if box.clickedButton() is not yes_btn:return
        worker=DeleteBatchWorker(p,rows)
        label=QLabel(self.tr('deleting')+f'{len(rows)} Einträge')
        progress=self.add_queue_label(label)
        if progress is not None:
            worker.signals.progress.connect(progress.setValue)
        worker.signals.finished.connect(
            lambda n,ok,error,w=worker,l=label,pane=p:self.delete_finished(n,ok,error,w,l,pane))
        self.transfer_queue.append(worker)
        self.statusBar().showMessage(self.tr('deleting')+f' ({len(rows)})')
        self.start_next_transfer()
    def delete_finished(self,name,ok,error,worker,label,pane):
        if getattr(worker, 'deleted_count', 0):
            self.set_action_status('delete', getattr(worker, 'deleted_files', 0), 0)
        label.setText((self.tr('done') if ok else self.tr('error'))+name+((' – '+error) if error else ''))
        if getattr(worker, 'deleted_count', 0) and not pane.archive_file and not pane.remote:
            self._apply_size_cache_delete_delta(getattr(worker, 'deleted_bytes_by_path', {}))
        if ok or getattr(worker, 'deleted_count', 0):
            if pane.archive_file: pane.load_archive(pane.archive_file,pane.archive_inner,False)
            else: pane.load(pane.path)
        if ok:
            self.statusBar().showMessage(self.tr('deleted')+name)
        else:self.statusBar().showMessage(self.tr('delete_error')+error)
        self.transfer_busy=False; QTimer.singleShot(0,self.start_next_transfer)

    def properties(self):
        pane = self.active
        selected_rows = []
        for item in pane.tree.selectedItems():
            row = item.data(0, Qt.UserRole)
            if row and row[0] != '..':
                selected_rows.append((row[0], bool(row[1]), int(row[2] or 0)))
        if not selected_rows:
            selected = pane.selected()
            if not selected:
                return
            selected_rows = [(selected[0], bool(selected[1]), int(selected[2] or 0))]

        # Caja-style properties dialog for a multi-selection.
        if len(selected_rows) > 1:
            if pane.remote or pane.archive_file:
                total = sum(size for _, is_dir, size in selected_rows if not is_dir)
                files = sum(1 for _, is_dir, _ in selected_rows if not is_dir)
                folders = sum(1 for _, is_dir, _ in selected_rows if is_dir)
            else:
                total = 0
                files = 0
                folders = 0
                for name, is_dir, listed_size in selected_rows:
                    target = Path(pane.path) / name
                    try:
                        if is_dir:
                            folders += 1
                            for root_path, dirs, filenames in os.walk(target, followlinks=False):
                                # Count nested directories as well as the selected top-level folder.
                                folders += len(dirs)
                                for filename in filenames:
                                    try:
                                        total += (Path(root_path) / filename).lstat().st_size
                                        files += 1
                                    except OSError:
                                        pass
                        else:
                            files += 1
                            total += target.lstat().st_size
                    except OSError:
                        pass

            dialog = QDialog(self)
            dialog.setWindowTitle(self.tr('properties'))
            dialog.setMinimumSize(680, 520)
            dialog.resize(760, 620)
            dialog.setObjectName('folderPropertiesDialog')
            outer = QVBoxLayout(dialog)
            outer.setContentsMargins(18, 16, 18, 16)
            outer.setSpacing(12)

            header = QHBoxLayout()
            icon_label = QLabel()
            icon_label.setPixmap(self.style().standardIcon(QStyle.SP_FileDialogInfoView).pixmap(48, 48))
            header.addWidget(icon_label, 0, Qt.AlignTop)
            header_text = QVBoxLayout()
            selection_title = QLabel(
                (f'{len(selected_rows)} markierte Einträge' if self.language == 'de'
                 else f'{len(selected_rows)} selected items'))
            selection_title.setObjectName('folderPropertiesHeading')
            header_text.addWidget(selection_title)
            location = QLabel(self.tr('path').format(path=str(pane.path)))
            location.setWordWrap(True)
            location.setObjectName('folderPropertiesPath')
            header_text.addWidget(location)
            header.addLayout(header_text, 1)
            outer.addLayout(header)

            tabs = QTabWidget()
            tabs.setObjectName('propertiesTabs')
            outer.addWidget(tabs, 1)

            general = QWidget()
            general_layout = QVBoxLayout(general)
            general_layout.setContentsMargins(14, 14, 14, 14)
            general_layout.setSpacing(12)

            summary = QFormLayout()
            summary.setHorizontalSpacing(18)
            summary.setVerticalSpacing(12)
            mixed_label = {
                'de': 'Mehrere Einträge', 'en': 'Multiple items',
                'fr': 'Éléments multiples', 'it': 'Elementi multipli',
                'nl': 'Meerdere items'
            }.get(self.language, 'Multiple items')
            folders_label = {
                'de': 'Gesamtzahl der Ordner:', 'en': 'Total folders:',
                'fr': 'Nombre total de dossiers :', 'it': 'Numero totale di cartelle:',
                'nl': 'Totaal aantal mappen:'
            }.get(self.language, 'Total folders:')
            files_label = {
                'de': 'Gesamtzahl der Dateien:', 'en': 'Total files:',
                'fr': 'Nombre total de fichiers :', 'it': 'Numero totale di file:',
                'nl': 'Totaal aantal bestanden:'
            }.get(self.language, 'Total files:')
            summary.addRow(self.tr('properties_type'), QLabel(mixed_label))
            summary.addRow(self.tr('properties_size'),
                           QLabel(format_file_size(total, self.config.get('size_unit', 'auto'))))
            summary.addRow(folders_label, QLabel(str(folders)))
            summary.addRow(files_label, QLabel(str(files)))
            general_layout.addLayout(summary)

            contents_title = QLabel({
                'de': 'Markierte Einträge', 'en': 'Selected items',
                'fr': 'Éléments sélectionnés', 'it': 'Elementi selezionati',
                'nl': 'Geselecteerde items'
            }.get(self.language, 'Selected items'))
            contents_title.setObjectName('folderPropertiesContentsTitle')
            general_layout.addWidget(contents_title)
            contents = QListWidget()
            contents.setObjectName('folderPropertiesList')
            contents.setAlternatingRowColors(True)
            contents.setUniformItemSizes(True)
            for name, is_dir, _ in selected_rows:
                contents.addItem(('📁  ' if is_dir else '📄  ') + name)
            general_layout.addWidget(contents, 1)
            tabs.addTab(general, self.tr('properties_general_tab'))

            footer = QHBoxLayout()
            footer.addStretch(1)
            close_button = QPushButton(self.tr('close'))
            close_button.clicked.connect(dialog.accept)
            footer.addWidget(close_button)
            outer.addLayout(footer)
            dialog.setStyleSheet("""
                QDialog#folderPropertiesDialog { background:#0b192b; color:#eaf2ff; }
                QDialog#folderPropertiesDialog QLabel { color:#eaf2ff; }
                QDialog#folderPropertiesDialog QLabel#folderPropertiesHeading {
                    font-size:18px; font-weight:700; color:#ffffff; padding:4px;
                }
                QDialog#folderPropertiesDialog QLabel#folderPropertiesPath { color:#b9cbe0; }
                QDialog#folderPropertiesDialog QLabel#folderPropertiesContentsTitle {
                    font-weight:600; padding-top:6px;
                }
                QDialog#folderPropertiesDialog QListWidget {
                    background:#10243a; color:#eaf2ff; border:1px solid #294967;
                    border-radius:6px; padding:6px;
                }
                QDialog#folderPropertiesDialog QTabWidget::pane {
                    border:1px solid #294967; border-radius:5px;
                }
                QDialog#folderPropertiesDialog QPushButton {
                    min-width:90px; min-height:34px; padding:4px 12px;
                }
            """)
            dialog.exec()
            return

        name, is_dir, size = selected_rows[0]

        # Remote/archive entries cannot use local POSIX permission APIs.
        if pane.remote or pane.archive_file:
            QMessageBox.information(
                self, self.tr('properties'),
                f"{name}\n{self.tr('size')}: {format_file_size(size, self.config.get('size_unit','auto'))}\n"
                f"{self.tr('path').format(path=pane.path)}")
            return

        target = (Path(pane.path) / name).expanduser()
        try:
            st = target.lstat()
        except OSError as exc:
            QMessageBox.warning(self, self.tr('properties'), str(exc))
            return

        # Symlink metadata belongs to the link itself; show its stored destination
        # explicitly and avoid presenting chmod/chown controls for the target.
        if target.is_symlink():
            try:
                link_value = os.readlink(str(target))
                resolved_target = (target.parent / link_value).resolve() if not os.path.isabs(link_value) else Path(link_value).resolve()
                target_exists = resolved_target.exists()
                if target_exists:
                    target_kind = self.tr('folder') if resolved_target.is_dir() else self.tr('file')
                    status_text = self.tr('link_target_exists')
                else:
                    target_kind = self.tr('link_target_unknown')
                    status_text = self.tr('link_target_missing')
            except OSError as exc:
                link_value = self.tr('link_target_unreadable') + f' ({exc})'
                resolved_target = None
                target_kind = self.tr('link_target_unknown')
                status_text = self.tr('link_target_unknown')

            dialog = QDialog(self)
            dialog.setWindowTitle(self.tr('properties'))
            dialog.setMinimumWidth(620)
            layout = QVBoxLayout(dialog)
            heading = QLabel('↗  ' + name)
            heading.setObjectName('folderPropertiesHeading')
            layout.addWidget(heading)
            location = QLabel(self.tr('path').format(path=str(target)))
            location.setWordWrap(True)
            location.setObjectName('folderPropertiesPath')
            layout.addWidget(location)
            details = QFormLayout()
            details.addRow(self.tr('properties_type'), QLabel(self.tr('symbolic_link')))
            target_label = QLabel(link_value)
            target_label.setTextInteractionFlags(Qt.TextSelectableByMouse | Qt.TextSelectableByKeyboard)
            target_label.setWordWrap(True)
            details.addRow(self.tr('link_target'), target_label)
            if resolved_target is not None and str(resolved_target) != link_value:
                absolute_label = QLabel(str(resolved_target))
                absolute_label.setTextInteractionFlags(Qt.TextSelectableByMouse | Qt.TextSelectableByKeyboard)
                absolute_label.setWordWrap(True)
                details.addRow(self.tr('link_resolved_target'), absolute_label)
            details.addRow(self.tr('link_target_status'), QLabel(status_text))
            details.addRow(self.tr('link_target_type'), QLabel(target_kind))
            layout.addLayout(details)
            buttons = QDialogButtonBox(QDialogButtonBox.Close)
            buttons.rejected.connect(dialog.reject)
            buttons.accepted.connect(dialog.accept)
            layout.addWidget(buttons)
            dialog.exec()
            return

        dialog = QDialog(self)
        dialog.setWindowTitle(self.tr('folder_properties_title') if is_dir else self.tr('file_properties_title'))
        # Keep the properties dialog large enough for Qt's font metrics and
        # the permission controls on HiDPI / larger system-font desktops.
        dialog.setMinimumSize(720, 620)
        dialog.resize(800, 680)
        dialog.setObjectName('folderPropertiesDialog')
        outer = QVBoxLayout(dialog)
        outer.setContentsMargins(18, 16, 18, 16)
        outer.setSpacing(12)

        heading = QLabel(('📁  ' if is_dir else '📄  ') + name)
        heading.setObjectName('folderPropertiesHeading')
        outer.addWidget(heading)
        location = QLabel(self.tr('path').format(path=str(target)))
        location.setWordWrap(True)
        location.setObjectName('folderPropertiesPath')
        outer.addWidget(location)

        tabs = QTabWidget()
        tabs.setObjectName('propertiesTabs')
        outer.addWidget(tabs, 1)

        # General tab
        general = QWidget()
        general_layout = QVBoxLayout(general)
        general_layout.setContentsMargins(12, 12, 12, 12)
        general_layout.setSpacing(10)
        summary = QLabel(self.tr('folder_properties_scanning') if is_dir else '')
        summary.setObjectName('folderPropertiesSummary')
        summary.setWordWrap(True)
        general_layout.addWidget(summary)

        if is_dir:
            contents_title = QLabel(self.tr('folder_properties_contents'))
            contents_title.setObjectName('folderPropertiesContentsTitle')
            general_layout.addWidget(contents_title)
            contents = QListWidget()
            contents.setAlternatingRowColors(True)
            contents.setObjectName('folderPropertiesList')
            general_layout.addWidget(contents, 1)
            stats_status = QLabel(self.tr('folder_properties_scanning'))
            stats_status.setObjectName('folderPropertiesStatus')
            general_layout.addWidget(stats_status)
        else:
            contents = None
            info = QFormLayout()
            info.addRow(self.tr('properties_type'), QLabel(self.tr('file')))
            info.addRow(self.tr('properties_size'), QLabel(format_file_size(st.st_size, self.config.get('size_unit','auto'))))
            info.addRow(self.tr('properties_disk_size'), QLabel(format_file_size((getattr(st, 'st_blocks', 0) * 512) or st.st_size, self.config.get('size_unit','auto'))))
            info.addRow(self.tr('properties_modified'), QLabel(
                __import__('datetime').datetime.fromtimestamp(st.st_mtime).strftime('%Y-%m-%d %H:%M:%S')))
            info.addRow(self.tr('properties_created'), QLabel(
                __import__('datetime').datetime.fromtimestamp(st.st_ctime).strftime('%Y-%m-%d %H:%M:%S')))
            general_layout.addLayout(info)
            general_layout.addStretch(1)
        tabs.addTab(general, self.tr('properties_general_tab'))

        # Permissions tab
        permissions = QWidget()
        perm_layout = QVBoxLayout(permissions)
        perm_layout.setContentsMargins(12, 12, 12, 12)
        perm_layout.setSpacing(12)
        owner_group = QFormLayout()
        owner_group.setFieldGrowthPolicy(QFormLayout.ExpandingFieldsGrow)
        owner_group.setHorizontalSpacing(14)
        owner_group.setVerticalSpacing(10)
        try:
            import pwd, grp
            owner_name = pwd.getpwuid(st.st_uid).pw_name
        except (ImportError, KeyError):
            owner_name = str(st.st_uid)
        try:
            import grp
            group_name = grp.getgrgid(st.st_gid).gr_name
        except (ImportError, KeyError):
            group_name = str(st.st_gid)
        owner_current = QLabel(owner_name)
        group_current = QLabel(group_name)
        owner_edit = QLineEdit()
        group_edit = QLineEdit()
        for field in (owner_edit, group_edit):
            field.setMinimumHeight(36)
            field.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)
        owner_edit.setPlaceholderText(self.tr('properties_owner_hint'))
        group_edit.setPlaceholderText(self.tr('properties_group_hint'))
        owner_group.addRow(self.tr('properties_current_owner'), owner_current)
        owner_group.addRow(self.tr('properties_change_owner'), owner_edit)
        owner_group.addRow(self.tr('properties_current_group'), group_current)
        owner_group.addRow(self.tr('properties_change_group'), group_edit)
        perm_layout.addLayout(owner_group)

        grid = QGridLayout()
        grid.setHorizontalSpacing(22)
        grid.setVerticalSpacing(12)
        grid.setColumnStretch(0, 1)
        for _column in (1, 2, 3):
            grid.setColumnMinimumWidth(_column, 88)
        grid.addWidget(QLabel(''), 0, 0)
        for col, key in enumerate(('properties_read','properties_write','properties_execute'), 1):
            label = QLabel(self.tr(key))
            label.setAlignment(Qt.AlignCenter)
            grid.addWidget(label, 0, col)
        mode = stat.S_IMODE(st.st_mode)
        permission_checks = {}
        for row, (label_key, shift) in enumerate((
            ('properties_owner_permissions', 6),
            ('properties_group_permissions', 3),
            ('properties_other_permissions', 0)), 1):
            label = QLabel(self.tr(label_key))
            grid.addWidget(label, row, 0)
            for col, (bit, suffix) in enumerate(((4,'r'),(2,'w'),(1,'x')), 1):
                check = QCheckBox()
                check.setMinimumSize(28, 28)
                check.setChecked(bool(mode & (bit << shift)))
                check.setToolTip(self.tr('properties_permission_tooltip').format(
                    group=self.tr(label_key), permission=self.tr(('properties_read','properties_write','properties_execute')[col-1])))
                grid.addWidget(check, row, col, alignment=Qt.AlignCenter)
                permission_checks[(shift, bit)] = check
        perm_layout.addLayout(grid)

        octal_row = QHBoxLayout()
        octal_label = QLabel(self.tr('properties_octal'))
        octal_value = QLabel(f'{mode:04o}')
        octal_value.setObjectName('propertiesOctal')
        octal_row.addWidget(octal_label)
        octal_row.addStretch(1)
        octal_row.addWidget(octal_value)
        perm_layout.addLayout(octal_row)

        recursive_check = QCheckBox(self.tr('properties_apply_recursive'))
        recursive_check.setChecked(False)
        recursive_check.setEnabled(is_dir)
        perm_layout.addWidget(recursive_check)
        note = QLabel(self.tr('properties_permissions_note'))
        note.setWordWrap(True)
        note.setObjectName('folderPropertiesPath')
        perm_layout.addWidget(note)
        perm_layout.addStretch(1)
        tabs.addTab(permissions, self.tr('properties_permissions_tab'))

        def current_mode():
            value = 0
            for (shift, bit), check in permission_checks.items():
                if check.isChecked():
                    value |= bit << shift
            return value

        def update_octal(*_):
            octal_value.setText(f'{current_mode():04o}')

        for check in permission_checks.values():
            check.toggled.connect(update_octal)

        footer = QHBoxLayout()
        apply_status = QLabel('')
        apply_status.setObjectName('folderPropertiesStatus')
        footer.addWidget(apply_status, 1)
        apply_button = QPushButton(self.tr('properties_apply'))
        close_button = QPushButton(self.tr('close'))
        close_button.clicked.connect(dialog.accept)
        footer.addWidget(apply_button)
        footer.addWidget(close_button)
        outer.addLayout(footer)

        dialog.setStyleSheet("""
        QDialog#folderPropertiesDialog { background:#0b192b; color:#eaf2ff; }
        QDialog#folderPropertiesDialog QLabel { color:#eaf2ff; }
        QDialog#folderPropertiesDialog QLabel#folderPropertiesHeading { font-size:18px; font-weight:700; color:#ffffff; padding:4px; }
        QDialog#folderPropertiesDialog QLabel#folderPropertiesPath { color:#b8c8e4; padding:2px 4px 8px; }
        QDialog#folderPropertiesDialog QLabel#folderPropertiesSummary { background:#102b45; border:1px solid #37658e; border-radius:8px; padding:12px; font-size:13px; }
        QDialog#folderPropertiesDialog QLabel#folderPropertiesContentsTitle { font-size:14px; font-weight:700; padding-top:6px; }
        QDialog#folderPropertiesDialog QLabel#folderPropertiesStatus { color:#b8c8e4; }
        QDialog#folderPropertiesDialog QLabel#propertiesOctal { color:#d7aaff; font-weight:700; font-size:15px; }
        QDialog#folderPropertiesDialog QListWidget { background:#081727; color:#eaf2ff; border:1px solid #315b88; border-radius:8px; padding:5px; }
        QDialog#folderPropertiesDialog QListWidget::item { padding:7px; }
        QDialog#folderPropertiesDialog QListWidget::item:selected { background:#174e83; }
        QDialog#folderPropertiesDialog QLineEdit { background:#102b45; color:#f4f7ff; border:1px solid #37658e; border-radius:7px; padding:4px 10px; min-height:26px; }
        QDialog#folderPropertiesDialog QLineEdit:focus { border:1px solid #bd75ff; }
        QDialog#folderPropertiesDialog QTabWidget::pane { border:1px solid #315b88; border-radius:8px; background:#10243b; }
        QDialog#folderPropertiesDialog QTabBar::tab { background:#142e4a; color:#dce8fb; border:1px solid #315b88; padding:10px 16px; margin-right:3px; border-top-left-radius:7px; border-top-right-radius:7px; }
        QDialog#folderPropertiesDialog QTabBar::tab:selected { background:#5820a4; color:white; border-color:#b46cff; }
        QDialog#folderPropertiesDialog QCheckBox { spacing:8px; padding:2px 4px; color:#edf3ff; min-height:26px; }
        QDialog#folderPropertiesDialog QCheckBox::indicator { width:18px; height:18px; }
        QDialog#folderPropertiesDialog QCheckBox::indicator:unchecked { background:#102b45; border:1px solid #7190b2; border-radius:5px; }
        QDialog#folderPropertiesDialog QCheckBox::indicator:checked { background:#a43cff; border:1px solid #d4a2ff; border-radius:5px; }
        QDialog#folderPropertiesDialog QPushButton { background:#173c5d; color:white; border:1px solid #4a80b2; border-radius:8px; padding:8px 18px; min-width:90px; }
        QDialog#folderPropertiesDialog QPushButton:hover { background:#245b87; }
        QDialog#folderPropertiesDialog QPushButton:disabled { color:#8294aa; background:#17283a; }
        QDialog#folderPropertiesDialog QPushButton#propertiesApply { background:#7227c4; border:1px solid #d49aff; font-weight:700; }
        """)

        active_permission_worker = {'worker': None}
        def permission_finished(changed, errors, error):
            apply_button.setEnabled(True)
            apply_status.setText(self.tr('properties_apply_done').format(changed=changed, errors=errors))
            if error:
                QMessageBox.warning(dialog, self.tr('properties_apply_error'), error)
            try:
                refreshed = target.lstat()
                for (shift, bit), check in permission_checks.items():
                    check.blockSignals(True)
                    check.setChecked(bool(stat.S_IMODE(refreshed.st_mode) & (bit << shift)))
                    check.blockSignals(False)
                octal_value.setText(f'{stat.S_IMODE(refreshed.st_mode):04o}')
                import pwd, grp
                owner_current.setText(pwd.getpwuid(refreshed.st_uid).pw_name)
                group_current.setText(grp.getgrgid(refreshed.st_gid).gr_name)
            except (OSError, KeyError):
                pass
            active_permission_worker['worker'] = None

        def apply_permissions():
            if active_permission_worker['worker'] is not None:
                return
            worker = PermissionWorker(
                target, current_mode(), recursive_check.isChecked(),
                owner_edit.text(), group_edit.text())
            active_permission_worker['worker'] = worker
            apply_button.setEnabled(False)
            apply_status.setText(self.tr('properties_apply_running'))
            worker.signals.finished.connect(permission_finished)
            QThreadPool.globalInstance().start(worker)

        apply_button.setObjectName('propertiesApply')
        apply_button.clicked.connect(apply_permissions)
        tabs.setCurrentIndex(0)

        if is_dir:
            worker = DirectoryStatsWorker(target)
            def stats_ready(data, error):
                if error:
                    summary.setText(self.tr('folder_properties_error').format(error=error))
                    stats_status.setText(self.tr('folder_properties_failed'))
                    return
                total_size = format_file_size(data['total_bytes'], self.config.get('size_unit','auto'))
                summary.setText(
                    self.tr('folder_properties_summary').format(
                        direct_dirs=data['direct_dirs'],
                        direct_files=data['direct_files'],
                        total_dirs=data['total_dirs'],
                        total_files=data['total_files'],
                        total_size=total_size,
                    allocated_size=format_file_size(data.get('allocated_bytes', data['total_bytes']), self.config.get('size_unit','auto'))))
                for entry in data['entries']:
                    kind = self.tr('folder') if entry['is_dir'] else self.tr('file')
                    size_text = '—' if entry['is_dir'] else format_file_size(entry['size'], self.config.get('size_unit','auto'))
                    icon = '📁' if entry['is_dir'] else '📄'
                    contents.addItem(f"{icon}  {entry['name']}    ·    {kind}    ·    {size_text}")
                if not data['entries']:
                    contents.addItem(self.tr('folder_properties_empty'))
                stats_status.setText(self.tr('folder_properties_done').format(errors=data['errors']))
            worker.signals.finished.connect(stats_ready)
            QThreadPool.globalInstance().start(worker)
        dialog.exec()

    def _set_system_file_clipboard(self, paths, cut=False):
        """Publish one or more local file targets for Caja/MATE and URI-list clients."""
        resolved = [Path(path).resolve() for path in paths]
        if not resolved:
            return
        uris = [QUrl.fromLocalFile(str(path)).toString() for path in resolved]
        action = 'cut' if cut else 'copy'
        mime = QMimeData()
        mime.setData('x-special/mate-copied-files',
                     (action + "\n" + "\n".join(uris)).encode('utf-8'))
        mime.setData('application/x-lunacommander-clipboard', b'1')
        mime.setData('text/uri-list', ("\r\n".join(uris) + "\r\n").encode('utf-8'))
        # Plain text remains useful to terminal paste; for multiple files use one path per line.
        plain = "\n".join(str(path) for path in resolved)
        mime.setData('text/plain;charset=utf-8', plain.encode('utf-8'))
        mime.setData('text/plain', plain.encode('utf-8'))
        QApplication.clipboard().setMimeData(mime)

    def _system_clipboard_files(self):
        """Return local clipboard paths together with the requested operation.

        Caja/MATE stores the operation (copy or cut) in the first line of
        x-special/mate-copied-files.  Keep that information when importing so
        an external Cut really moves the source instead of silently copying it.
        """
        md = QApplication.clipboard().mimeData()
        if not md:
            return [], False
        cut = False
        if md.hasFormat('x-special/mate-copied-files'):
            try:
                lines = bytes(md.data('x-special/mate-copied-files')).decode('utf-8').splitlines()
                if lines:
                    cut = lines[0].strip().lower() == 'cut'
                    paths = [QUrl(line).toLocalFile() for line in lines[1:] if QUrl(line).isLocalFile()]
                    if paths:
                        return paths, cut
            except Exception:
                pass
        paths = [u.toLocalFile() for u in md.urls() if u.isLocalFile()]
        return paths, cut

    def _selected_transfer_rows(self, pane):
        rows=[]
        for item in pane.tree.selectedItems():
            row=item.data(0,Qt.UserRole)
            if row and row[0] != '..':
                rows.append((row[0], bool(row[1])))
        if not rows:
            row=pane.selected()
            if row and row[0] != '..': rows=[(row[0],bool(row[1]))]
        filtered=[]
        for name,is_dir in rows:
            if any(parent_dir and name.startswith(parent.rstrip('/')+'/')
                   for parent,parent_dir in rows if parent != name):
                continue
            if (name,is_dir) not in filtered: filtered.append((name,is_dir))
        return filtered

    def copy(self):
        rows=self._selected_transfer_rows(self.active)
        if rows:
            self.clip=(self.active,rows,False)
            # Snapshot the source directory: the pane itself is navigable, so
            # its path may change before the user pastes the clipboard later.
            self.clip_source_path = (str(Path(self.active.path).expanduser().resolve())
                                     if not self.active.remote and not self.active.archive_file
                                     else self.active.path)
            if not self.active.remote and not self.active.archive_file:
                self._set_system_file_clipboard([Path(self.clip_source_path)/name for name,_ in rows],False)

    def cut(self):
        rows=self._selected_transfer_rows(self.active)
        if rows:
            self.clip=(self.active,rows,True)
            # Keep the original location even after navigating to another folder.
            self.clip_source_path = (str(Path(self.active.path).expanduser().resolve())
                                     if not self.active.remote and not self.active.archive_file
                                     else self.active.path)
            if not self.active.remote and not self.active.archive_file:
                self._set_system_file_clipboard([Path(self.clip_source_path)/name for name,_ in rows],True)

    def ask_drop_action(self, destination):
        """Ask copy/move/cancel after a completed drop gesture."""
        box = QMessageBox(self)
        box.setWindowTitle(self.tr('drop_title'))
        box.setText(self.tr('drop_question').format(destination=destination))
        copy_button = box.addButton(self.tr('copy'), QMessageBox.ActionRole)
        move_button = box.addButton(self.tr('move'), QMessageBox.ActionRole)
        box.addButton(self.tr('cancel'), QMessageBox.RejectRole)
        box.setDefaultButton(copy_button)
        box.exec()
        clicked = box.clickedButton()
        if clicked is copy_button:
            return 'copy'
        if clicked is move_button:
            return 'move'
        return None

    def _clipboard_matches_internal_selection(self, clipboard_paths):
        """Detect our own file selection even if Caja strips private MIME types.

        Some MATE/Caja clipboard-manager paths preserve text/uri-list but drop
        application-specific formats. Comparing canonical local paths keeps
        LunaCommander's in-memory source pane and cut/copy state authoritative.
        """
        if not self.clip:
            return False
        src, rows, _cut = self.clip
        # Remote and archive selections do not have a local URI-list payload.
        if src.remote or src.archive_file:
            return True
        try:
            source_path = getattr(self, 'clip_source_path', None) or src.path
            expected = {
                os.path.realpath(str(Path(source_path) / (row if isinstance(row, str) else row[0])))
                for row in rows
            }
            actual = {os.path.realpath(path) for path in (clipboard_paths or []) if path}
            return bool(expected) and expected == actual
        except (OSError, TypeError, ValueError):
            return False

    def paste(self, destination_path=None, destination_pane=None):
        destination_path = str(Path(destination_path).expanduser().resolve()) if destination_path else None
        # Keep the pane that opened the context menu as the destination. QAction
        # emits a checked boolean; the callback consumes it explicitly above.
        dst = destination_pane or self.active
        clipboard_mime = QApplication.clipboard().mimeData()
        own_clipboard = bool(clipboard_mime and clipboard_mime.hasFormat('application/x-lunacommander-clipboard'))
        external_paths, external_cut = self._system_clipboard_files()
        internal_clip = bool(self.clip) and (
            own_clipboard or self._clipboard_matches_internal_selection(external_paths)
        )
        # Prefer the captured in-app selection when it is demonstrably the same
        # URI list. Caja may discard our private marker while retaining file URIs.
        if external_paths and not internal_clip:
            dst.import_urls(external_paths, move=external_cut, destination_path=destination_path)
            return
        if not internal_clip:
            return
        src,rows,cut=self.clip
        # Backward compatibility with an older in-memory single-item clipboard.
        if rows and isinstance(rows[0],str): rows=[(rows[0],False)]
        source_path = getattr(self, 'clip_source_path', None) or src.path
        queued=0
        destination_path = destination_path or dst.path
        remembered_conflict=None
        for name,is_dir in rows:
            if not src.remote and not src.archive_file:
                a=str(Path(source_path)/name)
            else:
                a=src.target(name)
            b='/'.join(x for x in (dst.archive_inner,name) if x) if dst.archive_file else str(Path(destination_path)/name)
            if not src.remote and not dst.remote:
                try:
                    source_real=Path(a).resolve()
                    destination_real=Path(destination_path).resolve()
                    if is_dir and (destination_real == source_real or source_real in destination_real.parents):
                        continue
                except (OSError, RuntimeError):
                    continue
                if os.path.abspath(a)==os.path.abspath(b): continue
            if src.remote and dst.remote:
                QMessageBox.information(self,self.tr('help'),self.tr('server_copy_unavailable')); return
            conflict='merge'
            if dst.archive_file:
                probe=TransferWorker(src,dst,a,b,is_dir,cut,conflict)
                exists=probe.archive_destination_exists()
            else: exists=self.target_exists_for_pane(dst,b)
            if exists:
                if dst.archive_file:
                    QMessageBox.information(self,self.tr('archive_label'),self.tr('archive_duplicate')); continue
                if remembered_conflict is None:
                    conflict, remember=self.ask_conflict(name)
                    if remember and conflict in ('merge','replace','skip'):
                        remembered_conflict=conflict
                else:
                    conflict=remembered_conflict
                if conflict is None: break
                if conflict=='skip': continue
            worker=TransferWorker(src,dst,a,b,is_dir,cut,conflict)
            label=QLabel((self.tr('moved') if cut else self.tr('copied'))+name)
            progress=self.add_queue_label(label)
            if progress is not None: worker.signals.progress.connect(progress.setValue)
            worker.signals.finished.connect(lambda n,ok,error,w=worker,l=label,s=src,d=dst:self.transfer_finished(n,ok,error,w,l,s,d))
            self.transfer_queue.append(worker); queued+=1
        if cut and queued:
            self.clip=None
            self.clip_source_path=None
        if queued:
            self.start_next_transfer()
    def target_exists_for_pane(self,pane,target):
        if pane.remote:
            try:
                if pane.remote.proto=='SFTP': pane.remote.client.stat(target)
                else:
                    parent,name=posixpath.split(target.rstrip('/'))
                    try:
                        old=pane.remote.client.pwd(); pane.remote.client.cwd(parent or '/')
                        try: pane.remote.client.sendcmd('MLST '+name)
                        finally: pane.remote.client.cwd(old)
                    except Exception:
                        return any(row[0] == name for row in pane.remote.list(parent or '/'))
                return True
            except Exception:return False
        return Path(target).exists()
    def show_remote_file_actions(self, pane, item):
        """Show the compact action chooser for a remote file."""
        if pane is None or item is None or not pane.remote:
            return
        row=item.data(0,Qt.UserRole)
        if not row or row[1] or row[0] == '..':
            return
        pane.tree.setCurrentItem(item)
        pane.tree.clearSelection()
        item.setSelected(True)
        self.active=pane
        dialog=QDialog(self)
        dialog.setWindowTitle(row[0])
        layout=QVBoxLayout(dialog)
        prompts={'de':'Was möchtest du machen?','en':'What would you like to do?','fr':'Que souhaitez-vous faire ?','it':'Che cosa vuoi fare?','nl':'Wat wil je doen?'}
        download_labels={'de':'Herunterladen','en':'Download','fr':'Télécharger','it':'Scarica','nl':'Download'}
        layout.addWidget(QLabel(prompts.get(self.language,prompts['en']),dialog))
        choices={}
        for key,label in (('open',self.tr('open')),('download',download_labels.get(self.language,download_labels['en'])),('copy',self.tr('copy')),('move',self.tr('move')),('rename',self.tr('rename')),('delete',self.tr('delete'))):
            button=QPushButton(label,dialog)
            button.clicked.connect(lambda checked=False,value=key: (choices.update(selected=value),dialog.accept()))
            layout.addWidget(button)
        cancel_button=QPushButton(self.tr('cancel'),dialog)
        cancel_button.clicked.connect(dialog.reject)
        layout.addWidget(cancel_button)
        dialog.setMinimumWidth(220)
        if dialog.exec()!=QDialog.Accepted:
            return
        chosen=choices.get('selected')
        if chosen == 'open':
            # FTP files are opened from a temporary local copy; the remote file is untouched.
            import tempfile
            suffix=Path(row[0]).suffix
            cache=Path(QStandardPaths.writableLocation(QStandardPaths.CacheLocation) or (Path.home()/'.cache'))/'ftp-open'
            cache.mkdir(parents=True,exist_ok=True)
            target=cache/(str(int(time.time()*1000000))+'-'+Path(row[0]).name)
            try:
                if pane.remote.proto == 'SFTP':
                    with pane.remote.client.open(pane.target(row[0]),'rb') as src, open(target,'wb') as dst:
                        shutil.copyfileobj(src,dst)
                else:
                    with open(target,'wb') as dst:
                        pane.remote.client.retrbinary('RETR '+pane.target(row[0]),dst.write)
                self.open_with_external_program(target)
            except Exception as exc:
                try: target.unlink(missing_ok=True)
                except OSError: pass
                QMessageBox.warning(self,self.tr('generic_error'),str(exc))
        elif chosen == 'download':
            destination=QFileDialog.getExistingDirectory(self,'Herunterladen',str(Path.home()))
            if destination:
                target_pane=self.other(pane)
                if target_pane.remote:
                    messages={'de':'Zum Herunterladen muss das andere Fenster einen lokalen Ordner anzeigen.','en':'The other pane must show a local folder for downloading.','fr':'L’autre panneau doit afficher un dossier local pour le téléchargement.','it':'Per scaricare, l’altro pannello deve mostrare una cartella locale.','nl':'Het andere paneel moet voor het downloaden een lokale map tonen.'}
                    QMessageBox.information(self,self.tr('ftp'),messages.get(self.language,messages['en']))
                else:
                    self.copy_transfer(False,source_pane=pane,destination_pane=target_pane,destination_path=destination)
        elif chosen == 'copy':
            self.copy_transfer(False,source_pane=pane,destination_pane=self.other(pane))
        elif chosen == 'move':
            self.copy_transfer(True,source_pane=pane,destination_pane=self.other(pane))
        elif chosen == 'rename':
            self.rename()
        elif chosen == 'delete':
            self.delete()

    def copy_other(self):self.copy_transfer(False)
    def move_other(self):self.copy_transfer(True)
    def ask_conflict(self,name):
        box=QMessageBox(self)
        box.setWindowTitle(self.tr('target_exists'))
        box.setText(self.tr('target_exists_question').format(name=name))
        remember=QCheckBox(self.tr('remember_conflict'),box)
        # Keep the native compact checkbox and dialog layout; only improve
        # the indicator contrast for the dark application theme.
        remember.setStyleSheet('''
            QCheckBox::indicator { width: 15px; height: 15px; }
            QCheckBox::indicator:unchecked {
                background-color: #dce8f5;
                border: 1px solid #6f9bc4;
                border-radius: 2px;
            }
            QCheckBox::indicator:checked {
                background-color: #2388d8;
                border: 1px solid #a9d7ff;
                border-radius: 2px;
            }
        ''')
        box.setCheckBox(remember)
        merge_btn=box.addButton(self.tr('merge'),QMessageBox.AcceptRole)
        replace_btn=box.addButton(self.tr('replace'),QMessageBox.DestructiveRole)
        skip_btn=box.addButton(self.tr('skip'),QMessageBox.ActionRole)
        box.addButton(self.tr('cancel'),QMessageBox.RejectRole)
        box.exec(); clicked=box.clickedButton()
        choice='merge' if clicked is merge_btn else 'replace' if clicked is replace_btn else 'skip' if clicked is skip_btn else None
        return choice, bool(remember.isChecked())
    def add_queue_label(self,label):
        # The three queue rows are permanent; a new task reuses them in rotation.
        if not self.queue_labels:
            return None
        index=self.queue_next_index % len(self.queue_labels)
        self.queue_next_index=(index+1) % len(self.queue_labels)
        row,old_title,progress=self.queue_labels[index]
        layout=row.layout()
        layout.removeWidget(old_title); old_title.deleteLater()
        label.setMinimumWidth(220); label.setMaximumWidth(420)
        layout.insertWidget(0,label)
        self.queue_labels[index]=(row,label,progress)
        progress.setValue(0); progress.setVisible(True)
        return progress
    def copy_transfer(self,move,source_pane=None,destination_pane=None,source_paths=None,destination_path=None):
        """Transfer a captured selection as one sequential, visible batch."""
        src=source_pane or self.active or self.left
        dst=destination_pane or self.other(src)
        rows=[]
        if source_paths is not None:
            # Drag-and-drop supplies the exact exported URLs. Resolve them
            # against the originating pane and preserve multi-selection order.
            for path in source_paths:
                try:
                    candidate=Path(path).resolve(strict=True)
                    if candidate.parent == Path(src.path).resolve() and candidate.name != '..':
                        rows.append((candidate.name, candidate.is_dir()))
                except (OSError, RuntimeError, TypeError):
                    continue
        else:
            for item in src.tree.selectedItems():
                row=item.data(0,Qt.UserRole)
                if row and row[0] != '..':
                    rows.append((row[0], bool(row[1])))
        if not rows:
            row=src.selected()
            if row and row[0] != '..':
                rows=[(row[0], bool(row[1]))]
        if not rows:
            self.statusBar().showMessage(self.tr('select_entry'))
            return

        # A selected directory already includes its descendants.
        filtered=[]
        for name,is_dir in rows:
            if any(parent_is_dir and name.startswith(parent.rstrip('/')+'/')
                   for parent,parent_is_dir in rows if parent != name):
                continue
            if (name,is_dir) not in filtered:
                filtered.append((name,is_dir))

        entries=[]
        remembered_conflict=None
        for name,is_dir in filtered:
            source=src.target(name)
            target='/'.join(x for x in (dst.archive_inner,name) if x) if dst.archive_file else str(Path(destination_path or dst.path)/name)
            if is_dir and not src.remote and not dst.remote and not dst.archive_file:
                try:
                    source_real = Path(source).resolve()
                    destination_real = Path(destination_path or dst.path).resolve()
                    if destination_real == source_real or source_real in destination_real.parents:
                        # Never copy/move a directory into itself or one of its descendants.
                        continue
                except (OSError, RuntimeError):
                    continue
            if not src.remote and not dst.remote and os.path.abspath(source)==os.path.abspath(target):
                continue
            conflict='merge'
            if dst.archive_file:
                if src.remote:
                    QMessageBox.information(self,self.tr('archive_label'),self.tr('remote_to_archive'))
                    continue
                probe=TransferWorker(src,dst,source,target,is_dir,move,conflict)
                try:
                    exists=probe.archive_destination_exists()
                except Exception as e:
                    QMessageBox.warning(self,self.tr('archive_label'),str(e))
                    continue
            else:
                exists=self.target_exists_for_pane(dst,target)
            if exists:
                if dst.archive_file:
                    QMessageBox.information(self,self.tr('archive_label'),self.tr('archive_duplicate'))
                    continue
                if remembered_conflict is None:
                    conflict, remember=self.ask_conflict(name)
                    if remember and conflict in ('merge','replace','skip'):
                        remembered_conflict=conflict
                else:
                    conflict=remembered_conflict
                if conflict is None:
                    break
                if conflict=='skip':
                    continue
            worker=TransferWorker(src,dst,source,target,is_dir,move,conflict)
            # Do not allocate a visible queue row until this worker actually starts.
            label=QLabel(name)
            entries.append((worker,label))

        if entries:
            for row, title, progress in self.queue_labels:
                title.setText(self.tr('ready'))
                progress.setValue(0)
            self.queue_next_index=0
            batch=BatchTransferWorker(entries)
            batch._successful_files = 0
            batch._successful_folders = 0
            batch.signals.item_started.connect(
                lambda index,w=batch,m=move: self.queue_item_started_bridge.emit(index,w,m)
            )
            batch.signals.item_finished.connect(
                lambda index,name,ok,error,w=batch:
                    self.queue_item_finished_bridge.emit(index,name,ok,error,w)
            )
            batch.signals.finished.connect(
                lambda name,ok,error,w=batch,s=src,d=dst:
                    self.queue_batch_finished_bridge.emit(name,ok,error,w,s,d)
            )
            self.transfer_queue.append(batch)
            count=len(entries)
            self.statusBar().showMessage(
                f'{count} Einträge werden übertragen.' if self.language=='de'
                else f'{count} items queued for transfer.'
            )
            self.start_next_transfer()

    def transfer_batch_item_started(self,index,batch,move):
        if index >= len(batch.entries):
            return
        worker,label=batch.entries[index]
        name=Path(worker.source_path.rstrip('/')).name or worker.source_path
        label.setText(('Verschiebe: ' if move else 'Kopiere: ') + name if self.language=='de'
                      else ('Moving: ' if move else 'Copying: ') + name)
        progress=self.add_queue_label(label)
        if not hasattr(batch, '_queue_progress_by_index'):
            batch._queue_progress_by_index = {}
        if progress is not None:
            batch._queue_progress_by_index[index] = progress
            worker.signals.progress.connect(progress.setValue)
        self.statusBar().showMessage(label.text())

    def transfer_batch_item_finished(self,index,name,ok,error,batch):
        if index >= len(batch.entries):
            return
        worker,label=batch.entries[index]
        # Finalize the exact row assigned when this item started. Some transfer
        # backends can finish successfully without emitting intermediate updates.
        progress = getattr(batch, '_queue_progress_by_index', {}).get(index)
        if ok and progress is not None:
            progress.setValue(100)
        label.setText((self.tr('done') if ok else self.tr('error'))+name+((' – '+error) if error else ''))
        if ok and not error:
            # Count every successfully transferred object, including the
            # selected directory itself and all nested files/directories.
            # count_source_objects() provides this recursive total for local,
            # archive and remote sources.
            batch._successful_files += int(getattr(worker, 'object_count', 1) or 1)
        else:
            batch._had_error=True
            self.statusBar().showMessage(self.tr('transfer_error')+error)

    def transfer_batch_finished(self,name,ok,error,batch,src,dst):
        # Refresh once after the entire selection has completed. Refreshing
        # after each directory used to interrupt the visible selection and
        # made the queue's state difficult to follow.
        refresh_error = ''
        cache_deltas = {}
        cache_removed = []
        for worker, _label in batch.entries:
            for changed_path, delta in getattr(worker, 'cache_deltas', {}).items():
                cache_deltas[changed_path] = cache_deltas.get(changed_path, 0) + int(delta)
            cache_removed.extend(getattr(worker, 'cache_removed_paths', []))
        if cache_deltas or cache_removed:
            self._apply_size_cache_deltas(cache_deltas, removed_paths=cache_removed)
        try:
            if src.archive_file:
                src.load_archive(src.archive_file,src.archive_inner,False)
            else:
                src.load(src.path)
            if dst.archive_file:
                dst.load_archive(dst.archive_file,dst.archive_inner,False)
            else:
                dst.load(dst.path)
        except Exception as exc:
            refresh_error = str(exc)
        finally:
            if not ok or getattr(batch,'_had_error',False):
                self.statusBar().showMessage(
                    self.tr('transfer_error') + (error or 'Mindestens ein Eintrag konnte nicht kopiert werden.')
                )
            elif refresh_error:
                self.statusBar().showMessage('Übertragung abgeschlossen; Aktualisieren fehlgeschlagen: '+refresh_error)
            else:
                self.statusBar().showMessage(
                    f'{len(batch.entries)} Einträge erfolgreich übertragen.'
                    if self.language=='de' else f'{len(batch.entries)} items transferred successfully.'
                )
            if getattr(batch, '_successful_files', 0) or getattr(batch, '_successful_folders', 0):
                # Files and directories are combined into the familiar
                # 'N Objekte kopiert' status, including recursive contents.
                self.set_action_status('move' if batch.entries[0][0].move else 'copy',
                                       batch._successful_files, 0)
            self.transfer_busy=False
            QTimer.singleShot(0,self.start_next_transfer)

    def start_next_transfer(self):
        if self.transfer_busy or not self.transfer_queue:return
        self.transfer_busy=True; self.current_transfer=self.transfer_queue.pop(0); self.thread_pool.start(self.current_transfer)
    def transfer_finished(self,name,ok,error,worker,label,src,dst):
        label.setText((self.tr('done') if ok else self.tr('error'))+name+((' – '+error) if error else ''))
        cache_deltas = getattr(worker, 'cache_deltas', {})
        cache_removed = getattr(worker, 'cache_removed_paths', [])
        if cache_deltas or cache_removed:
            self._apply_size_cache_deltas(cache_deltas, removed_paths=cache_removed)
        if ok or cache_deltas or cache_removed:
            if src.archive_file: src.load_archive(src.archive_file,src.archive_inner,False)
            else: src.load(src.path)
            if dst.archive_file: dst.load_archive(dst.archive_file,dst.archive_inner,False)
            else: dst.load(dst.path)
        if ok:
            if not error:
                self.set_action_status('move' if worker.move else 'copy',
                                       int(getattr(worker, 'object_count', 1) or 0), 0)
            self.statusBar().showMessage((self.tr('moved') if worker.move else self.tr('copied'))+name)
        else:self.statusBar().showMessage(self.tr('transfer_error')+error)
        self.transfer_busy=False; QTimer.singleShot(0,self.start_next_transfer)
    def ftp_download(self,p,src,dst):
        with open(dst,'wb') as f:p.remote.client.retrbinary('RETR '+src,f.write)
    def toggle_theme(self):
        self.dark=not self.dark;self.setStyleSheet(self.stylesheet() if self.dark else 'QWidget{background:#edf3f8;color:#172b3d} QTreeWidget{background:white;color:#172b3d} QLineEdit{background:white;color:#172b3d}')
    def closeEvent(self,e):
        for pane, side in ((self.left, 'left'), (self.right, 'right')):
            if not pane.remote and not pane.archive_file and Path(pane.path).is_dir(): self.config['last_'+side]=pane.path
        self.save_config()
        for p in (self.left,self.right):
            if p.remote:p.remote.close()
        e.accept()

def command_line_directory(argv):
    """Return a local directory supplied by the desktop environment, if any."""
    for value in argv[1:]:
        if not value or value.startswith('-'):
            continue
        url = QUrl(value)
        candidate = Path(url.toLocalFile() if url.isLocalFile() else value).expanduser()
        if candidate.is_file():
            candidate = candidate.parent
        if candidate.is_dir():
            return str(candidate.resolve())
    return None


if __name__=='__main__':
    app=QApplication(sys.argv)
    app.setApplicationName('LunaCommander')
    w=Main()
    startup_directory=command_line_directory(sys.argv)
    if startup_directory:
        w.left.load(startup_directory, remember=False)
    w.show()
    sys.exit(app.exec())
