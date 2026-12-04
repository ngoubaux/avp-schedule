"""Traductions anglaises de l'interface (clé : texte français du code).

Chaque traduction garde exactement les mêmes champs ``{…}`` que le texte français.
Un champ qui ne sert qu'au pluriel français peut être omis.
Les textes absents restent affichés en français (``tests/test_i18n.py`` vérifie
qu'aucun texte de l'interface n'est oublié).
"""

EN: dict[str, str] = {
    # --- Service des séances (API) ---
    "Aucune clé d'API n'est enregistrée. Ouvrez les Paramètres pour la saisir.":
        "No API key is saved. Open Settings to enter it.",
    "Cette fonction demande un forfait supérieur du service des séances.":
        "This feature requires a higher plan of the showtimes service.",
    "La clé d'API est refusée. Vérifiez-la dans les Paramètres.":
        "The API key was refused. Check it in Settings.",
    "Le nombre de recherches autorisées cette semaine est atteint. Il sera renouvelé lundi.":
        "This week's request allowance has been used up. It resets on Monday.",
    "Le service des séances a renvoyé une erreur. Réessayez plus tard.":
        "The showtimes service returned an error. Please try again later.",
    "Le service des séances ne répond pas. Réessayez dans quelques minutes.":
        "The showtimes service is not responding. Try again in a few minutes.",
    "Pas de connexion Internet. Vérifiez le Wi-Fi ou le câble réseau, puis réessayez.":
        "No Internet connection. Check your Wi-Fi or network cable, then try again.",
    "{v} cinéma(s) à interroger": "{v} cinema(s) to query",
    "salle inconnue": "unknown screen",
    "genres inconnus : vidéo par défaut": "unknown genres: default video",
    "aucune règle pour {v} : vidéo par défaut": "no rule for {v}: default video",
    "proposé car genre « {g} »": "suggested for genre “{g}”",
    "{day:%d/%m} : deux séances très rapprochées ({starts_at:%H:%M} et {starts_at2:%H:%M}), une plage a été supprimée":
        "{day:%d/%m}: two showtimes very close together ({starts_at:%H:%M} and {starts_at2:%H:%M}), "
        "one slot was removed",
    "La connexion sécurisée au service des séances a été refusée : le certificat présenté n'est pas "
    "reconnu. C'est souvent le réseau de l'entreprise (proxy de sécurité) qui s'interpose. Essayez depuis "
    "un autre réseau, ou transmettez le rapport au support informatique en demandant d'autoriser "
    "api.api-cinema.com.":
        "The secure connection to the showtimes service was refused: the certificate presented is not "
        "recognised. This is often the company network (security proxy) stepping in. Try from another "
        "network, or send the report to IT support asking them to allow api.api-cinema.com.",
    "L'accès au service des séances est bloqué par {by}, pas par le service lui-même : votre clé n'est pas "
    "en cause. Demandez au support informatique d'autoriser le site « {host} » (et « api-cinema.com »). En "
    "attendant, l'application fonctionne depuis un autre réseau (domicile, partage de connexion).":
        "Access to the showtimes service is blocked by {by}, not by the service itself: your key is not the "
        "problem. Ask IT support to allow “{host}” (and “api-cinema.com”). Meanwhile, the application works "
        "from another network (home, phone hotspot).",
    "le filtre de sécurité de l'entreprise ({who})": "the company's security filter ({who})",
    "le filtre de sécurité du réseau": "the network's security filter",

    # --- Préparation de la semaine (service) ---
    "{v} cinémas calculés ({n_rows} lignes)": "{v} cinemas calculated ({n_rows} rows)",
    ", {v} en saisie manuelle": ", {v} entered manually",
    ", {n_warn} point{v} à vérifier": ", {n_warn} point{v} to check",
    "Film inconnu": "Unknown film",
    "vidéo déjà choisie les semaines précédentes": "video already chosen in previous weeks",
    "même vidéo que dans les feuilles précédentes": "same video as in previous sheets",
    "{n} séance(s) Dolby ignorée(s) en « {room} » (salle non retenue)":
        "{n} Dolby showtime(s) ignored in “{room}” (screen not selected)",
    "plusieurs salles annoncent du Dolby ({listing}) : choisissez la salle Dolby Cinema dans Paramètres → "
    "Cinémas → Salle Dolby…":
        "several screens announce Dolby ({listing}): choose the Dolby Cinema screen in Settings → "
        "Cinemas → Dolby screen…",
    "Interrogation du service des séances…": "Querying the showtimes service…",
    "non relié au service des séances : horaires à saisir à la main":
        "not linked to the showtimes service: times to be entered manually",

    # --- Commun ---
    "AVP Schedule {__version__}": "AVP Schedule {__version__}",
    "Une erreur inattendue s'est produite. Vous pouvez copier le rapport et l'envoyer au support.":
        "An unexpected error occurred. You can copy the report and send it to support.",
    "Quelqu'un a modifié le classeur pendant la préparation. Rien n'a été écrit, pour ne pas effacer son "
    "travail. Cliquez sur « Réessayer » : les séances sont déjà en mémoire, la préparation sera rapide.":
        "Someone changed the workbook during preparation. Nothing was written, so their work is not "
        "overwritten. Click “Retry”: the showtimes are already in memory, so it will be quick.",
    "Le fichier est ouvert dans Excel. Fermez-le, puis cliquez sur « Réessayer ».":
        "The file is open in Excel. Close it, then click “Retry”.",
    "Le fichier ne peut pas être modifié (il est peut-être ouvert ailleurs ou en lecture seule).":
        "The file cannot be modified (it may be open elsewhere or read-only).",
    "Le fichier est introuvable. A-t-il été déplacé ou renommé ?":
        "The file cannot be found. Has it been moved or renamed?",
    "Un problème est survenu": "Something went wrong",
    "Copier le rapport pour le support": "Copy the report for support",
    "Fermer": "Close",
    "Aide": "Help",
    "Réessayer": "Retry",
    "Rapport copié": "Report copied",
    "Le rapport est copié. Collez-le dans un e-mail au support.":
        "The report is copied. Paste it into an email to support.",
    "Détail : {detail}": "Details: {detail}",
    "Enregistrer": "Save",
    "Annuler": "Cancel",
    "Retour": "Back",
    "Continuer": "Continue",
    "Paramètres": "Settings",
    "Ajouter": "Add",
    "Retirer": "Remove",
    "Renommer": "Rename",
    "par défaut": "default",

    # --- Liens des sites ---
    "Appliquer aux autres cinémas ?": "Apply to the other cinemas?",
    "Vous avez ajouté « {suffix} » à l'adresse.\n\nL'ajouter aussi aux {v} autre(s) cinéma(s) du site "
    "{host} ?\n{names}\n\nLes cinémas de ce site ajoutés plus tard le recevront aussi.":
        "You added “{suffix}” to the address.\n\nAdd it to the {v} other cinema(s) on {host} too?\n{names}"
        "\n\nCinemas from this site added later will get it as well.",
    "Site web — {name}": "Website — {name}",
    "Collez l'adresse de la page des séances du cinéma. Astuce : beaucoup de sites permettent de n'afficher "
    "que les séances Dolby (par exemple chez Pathé, ajoutez <b>/filters/tags-dolby</b> à la fin de "
    "l'adresse). Ouvrez la page avec le filtre dans votre navigateur, puis copiez son adresse ici.":
        "Paste the address of the cinema's showtimes page. Tip: many sites can show Dolby showtimes only "
        "(for example at Pathé, add <b>/filters/tags-dolby</b> to the end of the address). Open the "
        "filtered page in your browser, then copy its address here.",
    "Ouvrir pour tester": "Open to test",
    "Liens mis à jour": "Links updated",
    "{v} cinémas ont maintenant ce lien filtré.": "{v} cinemas now have this filtered link.",
    "Site web": "Website",
    "Ouvrir le site": "Open website",
    "Modifier le lien…": "Edit link…",
    "Ajouter le lien du site…": "Add website link…",
    "« {name} » n'est pas dans la liste des cinémas de cette région (Paramètres → Cinémas).":
        "“{name}” is not in this region's cinema list (Settings → Cinemas).",

    # --- Accueil ---
    "Cet écran prépare la feuille de la semaine à envoyer au programmateur du mur d'images. Choisissez le "
    "classeur, vérifiez la semaine proposée, puis cliquez sur « Créer la semaine ».":
        "This screen prepares the week's sheet for the video wall programmer. Choose the workbook, check "
        "the suggested week, then click “Create the week”.",
    "Télécharger": "Download",
    "Plus tard": "Later",
    "Ignorer cette version": "Skip this version",
    "<b>Une nouvelle version d'AVP Schedule est disponible : {version}</b> (vous avez la {__version__}). "
    "Téléchargez-la, fermez l'application, puis remplacez l'ancienne par la nouvelle : vos réglages sont "
    "conservés.":
        "<b>A new version of AVP Schedule is available: {version}</b> (you have {__version__}). Download "
        "it, close the application, then replace the old one with the new one: your settings are kept.",
    "<b>Région :</b>": "<b>Region:</b>",
    "Gérer les régions…": "Manage regions…",
    "<b>Classeur Excel</b>": "<b>Excel workbook</b>",
    "Aucun classeur choisi": "No workbook chosen",
    "Choisir un autre fichier…": "Choose another file…",
    "<b>Dernières semaines</b>": "<b>Latest weeks</b>",
    "Semaine à créer :": "Week to create:",
    "Créer la semaine": "Create the week",
    "📅  Voir le planning des semaines": "📅  View the weekly schedules",
    "Affiche ce que le mur diffuse, cinéma par cinéma, jour par jour":
        "Shows what the wall plays, cinema by cinema, day by day",
    "{n} cinéma{v} : {n_auto} calculé{v2} automatiquement": "{n} cinema{v}: {n_auto} calculated automatically",
    "Aucun classeur choisi. Cliquez sur « Choisir un autre fichier… ».":
        "No workbook chosen. Click “Choose another file…”.",
    "{remaining} recherches restantes cette semaine": "{remaining} requests left this week",
    "Mettre à jour la semaine {v}": "Update the week {v}",
    "Créer la semaine {v}": "Create the week {v}",
    "Choisir le classeur Excel": "Choose the Excel workbook",
    "Classeurs Excel (*.xlsx)": "Excel workbooks (*.xlsx)",

    # --- Récupération des séances ---
    "Récupération des séances": "Fetching showtimes",
    "L'application interroge le service des séances pour chaque cinéma, et ne garde que les séances en "
    "salle Dolby Cinema. Un cinéma en erreur sera à compléter à la main.":
        "The application queries the showtimes service for each cinema and keeps only Dolby Cinema "
        "showtimes. A cinema with an error will need to be completed by hand.",
    "Double-cliquez sur un cinéma pour ouvrir son site": "Double-click a cinema to open its website",
    "Retour à l'accueil": "Back to home",
    "Actualiser (sans cache)": "Refresh (no cache)",
    "Redemande toutes les séances au service, sans utiliser celles gardées en mémoire. À utiliser si un "
    "cinéma a changé son programme.":
        "Requests all showtimes again, without using those kept in memory. Use it if a cinema has "
        "changed its programme.",
    "{name} — semaine {v}": "{name} — week {v}",
    "{used} requête{v} au service des séances": "{used} request{v} to the showtimes service",
    "Aucune requête : séances déjà en mémoire (moins de 30 min)":
        "No request: showtimes already in memory (less than 30 min old)",
    " — {remaining} restantes cette semaine": " — {remaining} left this week",
    "—  {name} : sans mur d'images": "—  {name}: no video wall",
    " (saisies de l'équipe conservées)": " (team entries kept)",
    "✎  {name} : saisie manuelle{kept}": "✎  {name}: manual entry{kept}",
    "⚠  {name} : à compléter à la main ({error})": "⚠  {name}: to complete by hand ({error})",
    "✔  {name} : aucune séance Dolby Cinema cette semaine": "✔  {name}: no Dolby Cinema showtime this week",
    "✔  {name} : {n} séance{v} Dolby{room}": "✔  {name}: {n} Dolby showtime{v}{room}",

    # --- Films de la semaine ---
    "Films de la semaine": "Films of the week",
    "Pour chaque nouveau film, vérifiez la vidéo proposée pour le mur d'images à l'aide du résumé et des "
    "genres. Les films déjà connus reprennent leur vidéo habituelle ; vous pouvez la changer.":
        "For each new film, check the video suggested for the wall using the synopsis and genres. Known "
        "films keep their usual video; you can change it.",
    "Titre écrit en colonne A du classeur (titre international)":
        "Title written in column A of the workbook (international title)",
    "Titre dans le classeur :": "Title in the workbook:",
    "Vidéo du mur :": "Wall video:",
    "Ce film a une vidéo spécifique (Custom)": "This film has its own video (Custom)",
    "Pas d'affiche": "No poster",
    "<h3>Nouveaux films ({v})</h3>": "<h3>New films ({v})</h3>",
    "▸ Films déjà connus ({v}) — cliquer pour afficher": "▸ Known films ({v}) — click to show",
    "Aucune séance Dolby Cinema cette semaine : rien à choisir.":
        "No Dolby Cinema showtime this week: nothing to choose.",
    "{v} nouveau{v2} film{v3} à vérifier, {v4} déjà connu{v5}.": "{v} new film{v3} to check, {v4} already known.",
    "Valider ces choix et voir l'aperçu": "Confirm these choices and preview",
    "Choisissez une vidéo pour chaque film": "Choose a video for each film",

    # --- Aperçu ---
    "Aperçu de la feuille": "Sheet preview",
    "Voici la feuille telle qu'elle sera écrite dans le classeur. Vous pouvez corriger un titre, une vidéo "
    "ou un horaire (ex. 13:45 ou eod) en double-cliquant dessus. Les cases orange sont à vérifier.":
        "This is the sheet as it will be written to the workbook. You can correct a title, a video or a "
        "time (e.g. 13:45 or eod) by double-clicking it. Orange cells need checking.",
    "Avance d'affichage avant chaque séance :": "Display lead time before each showtime:",
    "Le mur affiche le film X minutes avant la séance": "The wall shows the film X minutes before the showtime",
    "<b>Points à vérifier</b>": "<b>Points to check</b>",
    "Retour aux films": "Back to films",
    "📅  Voir en planning": "📅  View as schedule",
    "Le même planning, affiché jour par jour sous forme de frise":
        "The same schedule, shown day by day as a timeline",
    "Enregistrer dans le classeur": "Save to the workbook",
    "Horaires recalculés (les corrections d'horaires faites à la main sont annulées).":
        "Times recalculated (manual time corrections were discarded).",
    "Enregistrement en cours… (quelques secondes pour un grand classeur)":
        "Saving… (a few seconds for a large workbook)",
    "Mise à jour d'une semaine existante : seuls les cinémas automatiques sont recalculés, les saisies de "
    "l'équipe sont gardées.":
        "Updating an existing week: only automatic cinemas are recalculated, team entries are kept.",
    "Aucun point à vérifier.": "Nothing to check.",
    "Une plage n'a pas d'heure de début : complétez-la avant d'enregistrer.":
        "A slot has no start time: complete it before saving.",
    "Double-cliquez pour ouvrir le site : {url}": "Double-click to open the website: {url}",
    "à compléter à la main : {error}": "to complete by hand: {error}",
    "{title} — choisir une vidéo": "{title} — choose a video",
    "« {text} » n'est pas un horaire. Écrivez par exemple 13:45, ou eod.":
        "“{text}” is not a time. Type for example 13:45, or eod.",
    "saisie manuelle : horaires à compléter": "manual entry: times to complete",
    "« eod » se met dans la colonne de fin.": "“eod” goes in the end column.",
    "Saisie manuelle : à compléter dans Excel": "Manual entry: complete it in Excel",
    "Saisie manuelle : ligne reprise telle quelle, horaires à compléter dans Excel":
        "Manual entry: row copied as is, times to complete in Excel",
    " (double-clic : ouvrir le site)": " (double-click: open website)",

    # --- Enregistrement ---
    "Enregistrement": "Saving",
    "La feuille est ajoutée en premier dans le classeur. Une copie du classeur est faite avant chaque "
    "enregistrement dans le dossier « Sauvegardes ».":
        "The sheet is added first in the workbook. A copy of the workbook is made before each save, in "
        "the “Sauvegardes” (backups) folder.",
    "📅  Voir le planning": "📅  View the schedule",
    "Ouvrir le classeur": "Open the workbook",
    "Ouvrir le dossier": "Open the folder",
    "Annuler la dernière écriture": "Undo the last save",
    "mise à jour": "updated",
    "créée": "created",
    "✔  Semaine <b>{sheet}</b> {verb} : {summary}.": "✔  Week <b>{sheet}</b> {verb}: {summary}.",
    "Le classeur a été remis dans son état précédent.": "The workbook was restored to its previous state.",

    # --- Planning ---
    "Planning de la semaine": "Week schedule",
    "Ce que le mur d'images diffuse, cinéma par cinéma. Chaque bloc est un film, coloré selon sa vidéo. "
    "Survolez un bloc pour les détails, cliquez sur un cinéma pour ouvrir son site. Les flèches changent de "
    "semaine ; « Exporter en PDF » prépare un document à partager.":
        "What the video wall plays, cinema by cinema. Each block is a film, coloured by its video. Hover a "
        "block for details, click a cinema to open its website. The arrows change week; “Export to PDF” "
        "prepares a document to share.",
    "Semaine précédente": "Previous week",
    "Semaine suivante": "Next week",
    "Rechercher un cinéma ou un film…": "Search for a cinema or a film…",
    "Ouvrir dans Excel": "Open in Excel",
    "Exporter en PDF…": "Export to PDF…",
    "Exporter en PDF": "Export to PDF",
    "Aperçu — ": "Preview — ",
    "{prefix}{region} — semaine {v}": "{prefix}{region} — week {v}",
    "cinémas programmés": "cinemas scheduled",
    "film{v} à l'affiche": "film{v} showing",
    "à compléter à la main": "to complete by hand",
    "point(s) à vérifier": "point(s) to check",
    "Cliquez pour ne montrer que ce film dans le planning": "Click to show only this film in the schedule",
    "vidéo à choisir": "video to choose",
    "⚠ vidéo à choisir": "⚠ video to choose",
    "⚠ vidéo à choisir — ": "⚠ video to choose — ",
    "Planning mur {region} {week_start:%d-%m-%Y}.pdf": "Wall schedule {region} {week_start:%d-%m-%Y}.pdf",
    "PDF créé": "PDF created",
    "Le planning est enregistré :\n{path}": "The schedule is saved:\n{path}",
    "Aucune semaine à afficher.": "No week to show.",
    "Aucune semaine dans le classeur": "No week in the workbook",
    "Sans mur d'images": "No video wall",
    "Pas de séance Dolby ce jour": "No Dolby showtime this day",
    "Journée": "Day",
    "Semaine": "Week",
    "{n} cinéma": "{n} cinema",
    "{n} cinémas": "{n} cinemas",
    "À vérifier :\n• ": "To check:\n• ",
    "✎ Saisie manuelle — horaires à compléter dans Excel": "✎ Manual entry — times to complete in Excel",
    "{name} : horaires à compléter dans Excel": "{name}: times to complete in Excel",
    "{name} : saisie manuelle.\nFilms prévus : ": "{name}: manual entry.\nPlanned films: ",
    "{name} : pas de séance Dolby ce jour": "{name}: no Dolby showtime this day",
    "{film}\nVidéo du mur : {video}\n{day}{time}\n{cinema}": "{film}\nWall video: {video}\n{day}{time}\n{cinema}",
    "{name}\nClic : ouvrir le site du cinéma · clic droit : modifier le lien":
        "{name}\nClick: open the cinema website · right-click: edit the link",
    "{name}\nClic droit : ajouter le lien du site": "{name}\nRight-click: add the website link",

    # --- Paramètres ---
    "Bienvenue — premiers réglages": "Welcome — first settings",
    "<b>Bienvenue !</b> Trois réglages avant de commencer : 1) collez la clé d'API, 2) vérifiez les régions "
    "(pays et classeur de chacune) et reliez leurs cinémas au service des séances, 3) vérifiez l'avance "
    "d'affichage du mur (onglet Général).":
        "<b>Welcome!</b> Three settings before you start: 1) paste the API key, 2) check the regions "
        "(country and workbook of each) and link their cinemas to the showtimes service, 3) check the "
        "wall display lead time (General tab).",
    "Clé d'API": "API key",
    "Régions": "Regions",
    "Cinémas": "Cinemas",
    "Vidéos du mur": "Wall videos",
    "Général": "General",
    "La clé se crée gratuitement sur api-cinema.com (tableau de bord). Elle est rangée dans le trousseau "
    "sécurisé de l'ordinateur.":
        "The key is created for free on api-cinema.com (dashboard). It is stored in the computer's "
        "secure credential store.",
    "Clé d'API :": "API key:",
    "Tester": "Test",
    "Test en cours…": "Testing…",
    "Une clé est déjà enregistrée.": "A key is already saved.",
    "Aucune clé enregistrée.": "No key saved.",
    " — {remaining} recherches restantes cette semaine": " — {remaining} requests left this week",
    "✔ La clé fonctionne{rest}.": "✔ The key works{rest}.",
    "✖ La clé ne fonctionne pas.": "✖ The key does not work.",
    "La clé n'a pas pu être rangée dans le trousseau de l'ordinateur.":
        "The key could not be stored in the computer's credential store.",

    "Une région = un classeur Excel, ses sections (titres de blocs dans la feuille, ex. « EMEA », « USA ») "
    "et leurs cinémas. Le pays est proposé par défaut pour chercher un cinéma. Le début de semaine "
    "(mercredi, jeudi…) et les sections sont repris du classeur quand vous le choisissez.":
        "A region = one Excel workbook, its sections (block titles in the sheet, e.g. “EMEA”, “USA”) and "
        "their cinemas. The country is the default when searching for a cinema. The week start "
        "(Wednesday, Thursday…) and the sections are read from the workbook when you choose it.",
    "Région": "Region",
    "Pays (recherche)": "Country (search)",
    "Classeur Excel": "Excel workbook",
    "Début de semaine": "Week starts on",
    "Avance (min)": "Lead time (min)",
    "Ajouter une région…": "Add a region…",
    "Ajouter une région": "Add a region",
    "Choisir le classeur…": "Choose the workbook…",
    "Voir ses cinémas": "Show its cinemas",
    "Nom de la région (écrit en haut de chaque feuille) :": "Region name (written at the top of each sheet):",
    "Pays": "Country",
    "Pays des cinémas de cette région :": "Country of this region's cinemas:",
    "Classeur de « {name} »": "Workbook for “{name}”",
    "Nom de région": "Region name",
    "Ce nom est vide ou déjà utilisé.": "This name is empty or already used.",
    "Classeur": "Workbook",
    "Sélectionnez d'abord une région.": "Select a region first.",
    "Cinémas importés": "Cinemas imported",
    "{n} cinéma(s) repris de la dernière feuille du classeur. Reliez-les au service des séances dans "
    "l'onglet Cinémas.":
        "{n} cinema(s) taken from the latest sheet of the workbook. Link them to the showtimes service in "
        "the Cinemas tab.",
    "Il faut garder au moins une région.": "At least one region must be kept.",
    "Chaque région doit avoir un nom différent.": "Each region must have a different name.",
    "— aucun —": "— none —",

    "<b>Section :</b>": "<b>Section:</b>",
    "Titre de bloc dans la feuille (ex. « EMEA », « USA »)": "Block title in the sheet (e.g. “EMEA”, “USA”)",
    "Gérer les sections…": "Manage sections…",
    "Cette liste est reprise chaque semaine, dans cet ordre. « Automatique » : horaires calculés avec le "
    "service des séances (cinéma relié). « Saisie manuelle » : la ligne est préparée, l'équipe complète les "
    "horaires. Décochez « Mur » pour un cinéma « NO AVP ». Double-cliquez sur un site pour modifier son "
    "lien (ex. page filtrée sur les séances Dolby).":
        "This list is reused every week, in this order. “Automatic”: times calculated with the showtimes "
        "service (linked cinema). “Manual entry”: the row is prepared, the team fills in the times. Untick "
        "“Wall” for a “NO AVP” cinema. Double-click a website to edit its link (e.g. a page filtered on "
        "Dolby showtimes).",
    "Nom dans le classeur": "Name in the workbook",
    "Mode": "Mode",
    "Service des séances": "Showtimes service",
    "Salle Dolby": "Dolby screen",
    "Site web (pour vérifier)": "Website (to check)",
    "Mur": "Wall",
    "Ajouter…": "Add…",
    "Relier au service…": "Link to the service…",
    "Salle Dolby…": "Dolby screen…",
    "Changer de section…": "Move to section…",
    "Automatique": "Automatic",
    "Saisie manuelle": "Manual entry",
    "saisie à la main": "entered by hand",
    " (relié : {api_label})": " (linked: {api_label})",
    "relié": "linked",
    "⚠ non relié : sera en saisie manuelle": "⚠ not linked: will be manual entry",
    "  (sans format)": "  (no format)",
    "toutes salles Dolby — à préciser": "all Dolby screens — to specify",
    "— ajouter un lien —": "— add a link —",
    "Salle(s) dont les séances remontent (la salle Dolby Cinema, pas les salles Atmos ni Dolby Vision). "
    "Double-clic ou « Salle Dolby… » pour la choisir.":
        "Screen(s) whose showtimes are kept (the Dolby Cinema screen, not Atmos or Dolby Vision screens). "
        "Double-click or “Dolby screen…” to choose.",
    "{v}\nDouble-clic : modifier le lien": "{v}\nDouble-click: edit the link",
    "Ajouter un cinéma": "Add a cinema",
    "Nom du cinéma tel qu'il doit apparaître dans le classeur :": "Cinema name as it should appear in the workbook:",
    "Relier": "Link",
    "Sélectionnez d'abord un cinéma dans la liste.": "Select a cinema in the list first.",
    "Reliez d'abord ce cinéma au service des séances.": "Link this cinema to the showtimes service first.",
    "Aucun site n'est renseigné pour ce cinéma. Collez son adresse dans la colonne « Site web ».":
        "No website is set for this cinema. Paste its address in the “Website” column.",
    "Enregistrez d'abord la clé d'API (premier onglet).": "Save the API key first (first tab).",
    "Changer de section": "Move to section",
    "Nouvelle section :": "New section:",
    "Section": "Section",
    "Sélectionnez un cinéma ; il faut au moins deux sections.": "Select a cinema; at least two sections are needed.",
    "Sections": "Sections",
    "Sections de « {name} » :": "Sections of “{name}”:",
    "Ajouter une section": "Add a section",
    "Renommer la section affichée": "Rename the displayed section",
    "Monter la section affichée": "Move the displayed section up",
    "Retirer la section affichée (si vide)": "Remove the displayed section (if empty)",
    "Titre de la section, tel qu'il apparaît dans la feuille :": "Section title, as it appears in the sheet:",
    "Nouveau titre :": "New title:",
    "Seule une section vide peut être retirée, et il en faut au moins une.":
        "Only an empty section can be removed, and at least one is needed.",

    "Trouver le cinéma — {v}": "Find the cinema — {v}",
    "Tapez une partie du nom ou de la ville, puis cliquez sur Rechercher.":
        "Type part of the name or the town, then click Search.",
    "Rechercher": "Search",
    "Choisir ce cinéma": "Choose this cinema",
    "Recherche…": "Searching…",
    "{v} cinéma(s) trouvé(s).": "{v} cinema(s) found.",
    "Aucun cinéma trouvé : essayez un mot plus court (ex. « Massy »).":
        "No cinema found: try a shorter word (e.g. “Massy”).",

    "Salle Dolby — {name}": "Dolby screen — {name}",
    "Cochez <b>seulement</b> la ou les salles dont les séances doivent remonter dans le planning du mur : "
    "la salle <b>Dolby Cinema</b>, pas les salles Atmos ni Dolby Vision. Les séances des autres salles sont "
    "ignorées.<br>« Détecter » liste les salles publiées demain par le cinéma, avec leur format (une requête "
    "au service).":
        "Tick <b>only</b> the screen(s) whose showtimes should go into the wall schedule: the <b>Dolby "
        "Cinema</b> screen, not Atmos or Dolby Vision screens. Showtimes in other screens are ignored.<br>"
        "“Detect” lists the screens the cinema publishes for tomorrow, with their format (one request to "
        "the service).",
    "Détecter": "Detect",
    "Ajouter une salle à la main…": "Add a screen by hand…",
    "Le cinéma annonce le format Dolby de ses séances (recommandé)":
        "The cinema announces the Dolby format of its showtimes (recommended)",
    "Coché : séances au format Dolby, dans les salles cochées seulement. Décoché : toutes les séances des "
    "salles cochées, quel que soit le format annoncé (cinéma qui ne publie pas le format ; un peu plus de "
    "requêtes). Aucune salle cochée : toutes les séances au format Dolby.":
        "Ticked: Dolby-format showtimes, in the ticked screens only. Unticked: all showtimes of the ticked "
        "screens, whatever format is announced (cinema that does not publish the format; a few more "
        "requests). No screen ticked: all Dolby-format showtimes.",
    "Salle": "Screen",
    "Nom de la salle, tel que le cinéma le publie :": "Screen name, as the cinema publishes it:",
    "Interrogation du service…": "Querying the service…",
    "   — {n} séance(s), format {fmt}": "   — {n} showtime(s), format {fmt}",
    "Cochez au moins une salle : sans format annoncé, seule la salle permet de repérer les séances.":
        "Tick at least one screen: without an announced format, only the screen identifies the showtimes.",
    "Ce cinéma ne publie pas ses salles : repérage par le format seulement.":
        "This cinema does not publish its screens: identification by format only.",
    "Salle Dolby Cinema pré-cochée : vérifiez, puis Enregistrer.":
        "Dolby Cinema screen pre-ticked: check it, then Save.",
    "Plusieurs salles annoncent du Dolby : cochez seulement la salle Dolby Cinema.":
        "Several screens announce Dolby: tick only the Dolby Cinema screen.",
    "{v} salle(s) publiée(s).": "{v} screen(s) published.",

    "<b>Bibliothèque de vidéos</b>": "<b>Video library</b>",
    "Double-cliquez sur une vidéo pour la renommer.": "Double-click a video to rename it.",
    "<b>Proposition selon le genre du film</b> (genres séparés par des virgules)":
        "<b>Suggestion by film genre</b> (genres separated by commas)",
    "Genres": "Genres",
    "Vidéo proposée": "Suggested video",
    "Ajouter une règle": "Add a rule",
    "Retirer la règle": "Remove the rule",
    "Sinon :": "Otherwise:",
    "Nouvelle vidéo": "New video",

    "Avance d'affichage par défaut :": "Default display lead time:",
    "Le mur affiche le film X minutes avant la séance, jusqu'à X minutes avant la séance Dolby suivante, ou "
    "jusqu'à la fin de journée (eod). Cette valeur peut être changée pour une région (onglet Régions) ou un "
    "cinéma (onglet Cinémas).":
        "The wall shows the film X minutes before the showtime, until X minutes before the next Dolby "
        "showtime, or until the end of the day (eod). This value can be changed for a region (Regions "
        "tab) or a cinema (Cinemas tab).",
    "Écrire « All Day » quand un seul film est joué dans la journée": "Write “All Day” when only one film plays that day",
    "Langue du système": "System language",
    "Langue de l'interface :": "Interface language:",
    "Le classeur Excel et le PDF à partager restent toujours en anglais.":
        "The Excel workbook and the PDF to share always stay in English.",
    "Vérifier au démarrage s'il existe une nouvelle version": "Check for a new version at startup",
    "Mises à jour :": "Updates:",
    "Vider le cache des séances": "Clear the showtimes cache",
    "Les séances sont gardées en mémoire pour économiser les requêtes. Videz le cache si un programme semble "
    "ne pas se mettre à jour.":
        "Showtimes are kept in memory to save requests. Clear the cache if a programme does not seem to "
        "update.",
    "Séances en mémoire :": "Showtimes in memory:",
    "Cache vidé": "Cache cleared",
    "{n} fichier(s) supprimé(s). Les séances seront redemandées au service à la prochaine préparation.":
        "{n} file(s) deleted. Showtimes will be requested again at the next preparation.",
    "<br><b>Partager la configuration</b>": "<br><b>Share the configuration</b>",
    "Pour installer l'outil sur un autre ordinateur sans tout refaire : exportez la configuration (régions, "
    "cinémas reliés, vidéos, films déjà choisis), puis importez-la sur l'autre poste. La clé d'API n'est pas "
    "incluse.":
        "To install the tool on another computer without redoing everything: export the configuration "
        "(regions, linked cinemas, videos, films already chosen), then import it on the other computer. "
        "The API key is not included.",
    "Exporter la configuration…": "Export the configuration…",
    "Importer une configuration…": "Import a configuration…",
    "Exporter la configuration": "Export the configuration",
    "Importer une configuration": "Import a configuration",
    "Configuration AVP Schedule (*.avp)": "AVP Schedule configuration (*.avp)",
    "AVP Schedule - configuration.avp": "AVP Schedule - configuration.avp",
    "Configuration exportée": "Configuration exported",
    "Fichier créé :\n{path}": "File created:\n{path}",
    "Configuration importée": "Configuration imported",
    "{v} région(s) importée(s). Choisissez maintenant le classeur Excel de chaque région (onglet Régions), "
    "puis cliquez sur Enregistrer.":
        "{v} region(s) imported. Now choose each region's Excel workbook (Regions tab), then click Save.",
    "Ce fichier n'est pas une configuration AVP Schedule valide.": "This file is not a valid AVP Schedule configuration.",

    # --- Constantes traduites à l'affichage ---
    "Lundi": "Monday", "Mardi": "Tuesday", "Mercredi": "Wednesday", "Jeudi": "Thursday",
    "Vendredi": "Friday", "Samedi": "Saturday", "Dimanche": "Sunday",
    "France": "France", "Allemagne": "Germany", "Royaume-Uni": "United Kingdom",
    "États-Unis": "United States", "Australie": "Australia",

    # --- Confirmations ---
    "Mettre à jour la semaine": "Update the week",
    "Cette semaine existe déjà dans le classeur.\n\nSeuls les cinémas calculés automatiquement seront mis à jour. "
    "Ce que l'équipe a saisi pour les cinémas en saisie manuelle est conservé tel quel.\n\nContinuer ?":
        "This week already exists in the workbook.\n\nOnly automatically calculated cinemas will be updated. "
        "What the team entered for manual-entry cinemas is kept as is.\n\nContinue?",
    "Aucun cinéma automatique": "No automatic cinema",
    "Aucun cinéma de cette région n'est relié au service des séances : la feuille sera préparée pour une "
    "saisie à la main (films et vidéos de la semaine précédente, sans horaires).\n\nContinuer ?":
        "No cinema in this region is linked to the showtimes service: the sheet will be prepared for manual "
        "entry (films and videos from the previous week, without times).\n\nContinue?",
    "Recherches restantes": "Requests left",
    "Il reste {remaining} recherches cette semaine, et une semaine complète en demande environ {need} avec "
    "l'offre gratuite. Certains cinémas risquent d'être à compléter à la main. Continuer quand même ?":
        "{remaining} requests are left this week, and a full week needs about {need} with the free plan. "
        "Some cinemas may need to be completed by hand. Continue anyway?",
    "Annuler la dernière écriture": "Undo the last save",
    "Le classeur va être remis dans l'état d'avant l'enregistrement. Continuer ?":
        "The workbook will be restored to its state before the save. Continue?",
    "Choisir maintenant le classeur Excel de « {name} » ?": "Choose the Excel workbook for “{name}” now?",
    "Retirer la région « {name} » et sa liste de cinémas ?\nLe classeur Excel n'est pas supprimé.":
        "Remove the region “{name}” and its cinema list?\nThe Excel workbook is not deleted.",
    "Relier au service": "Link to the service",
    "Ce cinéma est-il dans un pays couvert par le service des séances (France, Allemagne, Royaume-Uni, "
    "États-Unis, Australie) ? Le relier maintenant ?":
        "Is this cinema in a country covered by the showtimes service (France, Germany, United Kingdom, "
        "United States, Australia)? Link it now?",
    "Retirer « {name} » de la liste ?": "Remove “{name}” from the list?",
}

# --- Refonte de l'interface : barre latérale, accueil, cinémas, films ---
EN.update({
    "Accueil": "Home",
    "Planning": "Schedule",
    "Films": "Films",
    "Guide d'utilisation": "User guide",
    "Version {v}": "Version {v}",
    "{n} cinéma(s) à régler": "{n} cinema(s) to fix",
    "{remaining} requêtes restantes cette semaine": "{remaining} requests left this week",
    "Requêtes : affichées après la première préparation": "Requests: shown after the first preparation",
    "À relier au service": "To link to the service",
    "Salle Dolby à préciser": "Dolby room to choose",
    "Ajouter, ordonner, sections…": "Add, reorder, sections…",
    "Ajouter ou retirer un cinéma, changer l'ordre ou la section : Paramètres → Cinémas":
        "Add or remove a cinema, change the order or the section: Settings → Cinemas",
    "Rechercher un cinéma…": "Search for a cinema…",
    "Cinémas — {region}": "Cinemas — {region}",
    "{n} cinémas · {w} avec mur d'images · {a} automatiques · {m} en saisie manuelle":
        "{n} cinemas · {w} with a video wall · {a} automatic · {m} entered by hand",
    "Tous": "All",
    "À régler": "To fix",
    "Automatiques": "Automatic",
    "Site…": "Website…",
    "Modifier le lien du site (ex. la page filtrée sur les séances Dolby)":
        "Change the website link (e.g. the page filtered on Dolby showtimes)",
    "Mur d'images": "Video wall",
    "Salle : {rooms}": "Room: {rooms}",
    "Aucun site renseigné": "No website",
    "Ouvrir": "Open",
    "{name} : horaires calculés automatiquement": "{name}: times calculated automatically",
    "Enregistrez d'abord la clé d'API (Paramètres).": "Save the API key first (Settings).",
    "{name} est relié au service des séances": "{name} is linked to the showtimes service",
    "Salle Dolby enregistrée pour {name}": "Dolby room saved for {name}",
    "Lien du site enregistré": "Website link saved",
    "Ajouter des cinémas": "Add cinemas",
    "Aucun cinéma dans cette région": "No cinema in this region",
    "Choisissez le classeur à l'accueil : ses cinémas sont repris automatiquement. Vous pouvez aussi les ajouter un par un.":
        "Choose the workbook on the home screen: its cinemas are imported automatically. You can also add them one by one.",
    "Plusieurs salles Dolby : {v}": "Several Dolby rooms: {v}",
    "Toutes les séances au format Dolby": "All showtimes in Dolby format",
    "Relier…": "Link…",
    "Passer en saisie manuelle": "Switch to manual entry",
    "Passer en automatique": "Switch to automatic",
    "Rien à régler": "Nothing to fix",
    "Tous les cinémas automatiques sont reliés et leur salle Dolby est connue.":
        "All automatic cinemas are linked and their Dolby room is known.",
    "Aucun cinéma ne correspond": "No matching cinema",
    "Essayez un autre mot ou un autre filtre.": "Try another word or another filter.",
    "Séances": "Showtimes",
    "Vérification": "Review",
    "Rechercher un film…": "Search for a film…",
    "{n} films déjà validés · {v} vidéos": "{n} films already approved · {v} videos",
    "« {film} » utilisera désormais la vidéo {video}": "“{film}” will now use the {video} video",
    "Changer la vidéo d'un film ici vaut pour les prochaines semaines ; les feuilles déjà enregistrées ne sont pas modifiées.":
        "Changing a film's video here applies to the coming weeks; sheets already saved are not changed.",
    "Aucun film ne correspond": "No matching film",
    "Essayez un autre mot.": "Try another word.",
    "Aucun film pour l'instant": "No films yet",
    "Les films apparaissent ici dès que vous validez leur vidéo en préparant une semaine. Vous pourrez ensuite changer leur vidéo à tout moment.":
        "Films appear here as soon as you approve their video while preparing a week. You can then change their video at any time.",
    "{n} min": "{n} min",
    "Choisir une autre semaine": "Choose another week",
    "Choisir": "Choose",
    "Changer": "Change",
    "Planning en cours": "Current schedule",
    "Autre semaine…": "Another week…",
    "Semaine {label}": "Week {label}",
    "Accès au service bloqué": "Access to the service blocked",
    "Choisissez n'importe quel jour de la semaine voulue.": "Pick any day of the week you want.",
    "Bonjour {name}": "Hello {name}",
    "Bonjour": "Hello",
    "Aucun classeur": "No workbook",
    "{today} · la semaine du {d} est à préparer": "{today} · the week of {d} is ready to prepare",
    "Choisir le classeur Excel…": "Choose the Excel workbook…",
    "{n} cinémas · {w} avec mur d'images · {a} calculés automatiquement":
        "{n} cinemas · {w} with a video wall · {a} calculated automatically",
    "requêtes pour préparer la semaine": "requests to prepare the week",
    "cinémas à compléter à la main ensuite": "cinemas to complete by hand afterwards",
    "Mettre à jour la semaine du {d}": "Update the week of {d}",
    "Préparer la semaine du {d}": "Prepare the week of {d}",
    "Semaines précédentes": "Previous weeks",
    "Ouvrir le planning de cette semaine": "Open this week's schedule",
    "Commencez par choisir le classeur de la région": "Start by choosing the region's workbook",
    "L'application y reprend les cinémas, leur site, le début de semaine et les vidéos déjà utilisées. Rien n'est modifié tant que vous n'enregistrez pas une semaine.":
        "The app reads the cinemas, their websites, the first day of the week and the videos already used. Nothing is changed until you save a week.",
    "● Existe : à mettre à jour": "● Exists: to update",
    "● À préparer": "● To prepare",
    "À l'affiche la semaine dernière": "Showing last week",
    "cinémas programmés la semaine dernière": "cinemas scheduled last week",
    "Classeur trouvé": "Workbook found",
    "à faire en premier": "do this first",
    "{n} requêtes restantes cette semaine": "{n} requests left this week",
    "enregistrée": "saved",
    "Clé d'API manquante": "API key missing",
    "indispensable pour récupérer les séances": "needed to fetch the showtimes",
    "{name} : salle Dolby à préciser": "{name}: Dolby room to choose",
    "plusieurs salles annoncent du Dolby": "several rooms advertise Dolby",
    "Réseau : accès au service bloqué": "Network: access to the service blocked",
    "Que faire ?": "What to do?",
    "Mise en route ({done}/{total})": "Getting started ({done}/{total})",
    "Tout est prêt ?": "All set?",
    "Tout est prêt : clé, cinémas et classeur sont en ordre.": "All set: key, cinemas and workbook are in order.",
    "{f} films · {p}/{n} cinémas programmés": "{f} films · {p}/{n} cinemas scheduled",
    "Clé d'API refusée": "API key refused",
    "vérifiez-la dans les Paramètres": "check it in Settings",
    "{n} cinéma(s) à relier au service": "{n} cinema(s) to link to the service",
    "{n} cinémas reliés au service": "{n} cinemas linked to the service",
    "{m} en saisie manuelle": "{m} entered by hand",
    "✓ Complète": "✓ Complete",
    "● {n} cinéma(s) à compléter": "● {n} cinema(s) to complete",
    "Voir le planning": "View the schedule",
    "Semaine {sheet} enregistrée dans le classeur": "Week {sheet} saved in the workbook",
    "Voici la semaine telle qu'elle sera écrite dans le classeur. La frise montre ce que le mur diffusera ; pour corriger un titre, une vidéo ou un horaire (ex. 13:45 ou eod), passez au « Tableau détaillé » et double-cliquez dessus. Les cases orange sont à vérifier.":
        "This is the week as it will be written to the workbook. The timeline shows what the wall will play; to correct a title, a video or a time (e.g. 13:45 or eod), switch to the “Detailed table” and double-click it. Orange cells need checking.",
    "Frise": "Timeline",
    "Tableau détaillé": "Detailed table",
    "Planning en grand": "Full-screen schedule",
    "Le même planning en plein écran, jour par jour, avec les affiches":
        "The same schedule full screen, day by day, with the posters",
    "facultatif : pour « Bonjour Marie » à l'accueil": "optional: for “Hello Marie” on the home screen",
    "Votre prénom :": "Your first name:",
    "Apparence :": "Appearance:",
    "Taille du texte :": "Text size:",
    "Comme le système": "Same as the system",
    "Clair": "Light",
    "Sombre": "Dark",
    "Petit": "Small",
    "Normal": "Normal",
    "Grand": "Large",
    "Très grand": "Extra large",
})
EN["PDF créé : {name}"] = "PDF created: {name}"
EN["Repris du compte de l'ordinateur. Corrigez-le, ou effacez-le pour un simple « Bonjour »."] = (
    "Taken from the computer account. Correct it, or clear it for a plain “Hello”.")
EN.update({
    "programme à partir du {day} pas encore publié (dans ce pays, la semaine de cinéma commence le {weekday}) : relancez la préparation quand il sera en ligne":
        "schedule from {day} not published yet (in this country the cinema week starts on {weekday}): "
        "run the preparation again once it is online",
    "⏳  {name} : {n} séance{v} Dolby — programme à partir du {day} pas encore publié":
        "⏳  {name}: {n} Dolby showtime{v} — schedule from {day} not published yet",
    "Semaine de cinéma : à partir du {weekday} (feuille : {sheet})":
        "Cinema week: from {weekday} (sheet: {sheet})",
})
EN.update({
    "Les affiches sont bloquées par le réseau de l'entreprise (filtrage des sites). Demandez au service informatique d'autoriser : {hosts}.":
        "Posters are blocked by the company network (website filtering). Ask IT to allow: {hosts}.",
    "Les affiches ne peuvent pas être téléchargées : le certificat du réseau de l'entreprise n'est pas reconnu ({hosts}).":
        "Posters cannot be downloaded: the company network certificate is not recognised ({hosts}).",
    "Les affiches ne peuvent pas être téléchargées : pas de connexion aux sites d'images ({hosts}).":
        "Posters cannot be downloaded: no connection to the image websites ({hosts}).",
    "Certains sites refusent de fournir l'affiche ({hosts}).": "Some websites refuse to provide the poster ({hosts}).",
    "{n} film(s) sans affiche.": "{n} film(s) without a poster.",
    "Chercher d'autres affiches ({n} film(s), jusqu'à {r} requêtes)":
        "Look for other posters ({n} film(s), up to {r} requests)",
    "{n} autre(s) affiche(s) trouvée(s)": "{n} other poster(s) found",
})
EN.update({
    "Une région = un classeur Excel, ses sections (titres de blocs dans la feuille, ex. « EMEA », « USA ») et leurs cinémas, qui peuvent être de plusieurs pays : le pays de chaque cinéma se règle dans l'onglet Cinémas (il est deviné d'après son site). Le pays par défaut sert à chercher un nouveau cinéma. Le début de semaine (mercredi, jeudi…) et les sections sont repris du classeur quand vous le choisissez.":
        "A region = one Excel workbook, its sections (block titles in the sheet, e.g. “EMEA”, “USA”) and their cinemas, which can be in several countries: each cinema's country is set in the Cinemas tab (it is guessed from its website). The default country is used to search for a new cinema. The week start (Wednesday, Thursday…) and the sections are read from the workbook when you choose it.",
    "Pays par défaut": "Default country",
    "Pays des cinémas": "Cinemas' countries",
    "Pays": "Country",
    "Pays non couvert par le service des séances : saisie manuelle": "Country not covered by the showtimes service: manual entry",
    "{n} cinéma(s) en saisie manuelle pourraient être calculés automatiquement": "{n} manually entered cinema(s) could be calculated automatically",
    "pays couvert par le service : {v}": "country covered by the service: {v}",
    "Voir": "View",
    "Pays du cinéma : recherche dans le service des séances et jour de début de sa semaine de cinéma":
        "Cinema's country: search in the showtimes service and first day of its cinema week",
    "{country} n'est pas couvert par le service des séances : ce cinéma reste en saisie manuelle. Chercher quand même dans un pays couvert ?":
        "{country} is not covered by the showtimes service: this cinema stays in manual entry. Search in a covered country anyway?",
    "Tous les pays": "All countries",
    " · non couvert par le service des séances": " · not covered by the showtimes service",
    "{n} pays": "{n} countries",
    "Autriche": "Austria", "Belgique": "Belgium", "Suisse": "Switzerland", "Pays-Bas": "Netherlands",
    "Luxembourg": "Luxembourg", "Irlande": "Ireland", "Italie": "Italy", "Espagne": "Spain",
    "Portugal": "Portugal", "Danemark": "Denmark", "Suède": "Sweden", "Norvège": "Norway",
    "Finlande": "Finland", "Pologne": "Poland", "Tchéquie": "Czechia", "Canada": "Canada",
    "Mexique": "Mexico", "Nouvelle-Zélande": "New Zealand", "Émirats arabes unis": "United Arab Emirates",
    "Arabie saoudite": "Saudi Arabia", "Qatar": "Qatar", "Koweït": "Kuwait", "Bahreïn": "Bahrain",
    "Oman": "Oman", "Liban": "Lebanon", "Égypte": "Egypt", "Turquie": "Turkey", "Chine": "China",
    "Japon": "Japan", "Corée du Sud": "South Korea", "Inde": "India",
})

# Écran Films : tous les films, fiches retrouvées d'après le titre
EN.update({
    "{n} films · {v} validés · {s} repris du classeur · {c} vidéos":
        "{n} films · {v} approved · {s} from the workbook · {c} videos",
    "Tous ({n})": "All ({n})",
    "4 dernières semaines ({n})": "Last 4 weeks ({n})",
    "Validés ({n})": "Approved ({n})",
    "Repris du classeur ({n})": "From the workbook ({n})",
    "Repris du classeur": "From the workbook",
    "✓ Validé": "✓ Approved",
    "Semaine dernière": "Last week",
    "Il y a 2 semaines": "2 weeks ago",
    "Il y a {n} semaines": "{n} weeks ago",
    "Chercher les affiches ({n} film(s), jusqu'à {r} requêtes)":
        "Find posters ({n} film(s), up to {r} requests)",
    "Changer la vidéo d'un film ici vaut pour les prochaines semaines ; les feuilles déjà enregistrées ne "
    "sont pas modifiées. Les films repris du classeur ont été saisis à la main : leur fiche est retrouvée "
    "d'après le titre.":
        "Changing a film's video here applies to the coming weeks; sheets already saved are not changed. "
        "Films from the workbook were entered by hand: their details are found from the title.",
    "Les films apparaissent ici dès que le classeur est choisi, ou que vous validez leur vidéo en préparant "
    "une semaine. Vous pourrez ensuite changer leur vidéo à tout moment.":
        "Films appear here as soon as the workbook is chosen, or when you approve their video while preparing "
        "a week. You can then change their video at any time.",
    "… et {n} autres : utilisez la recherche.": "… and {n} more: use the search.",
    "{n} fiche(s) de film trouvée(s)": "{n} film detail(s) found",
    "Fiche introuvable d'après ce titre.": "No details found for this title.",
})

# Nouveautés d'une nouvelle version
EN.update({
    "Nouveautés…": "What's new…",
    "Nouvelle version {version}": "New version {version}",
    "AVP Schedule {version} est disponible": "AVP Schedule {version} is available",
    "Vous avez la version {current}. Voici ce qui change :": "You have version {current}. Here is what's new:",
    "Téléchargez-la, fermez l'application, puis remplacez l'ancienne par la nouvelle : vos réglages, votre "
    "clé d'API et vos films sont conservés.":
        "Download it, close the application, then replace the old one with the new one: your settings, API key "
        "and films are kept.",
})
