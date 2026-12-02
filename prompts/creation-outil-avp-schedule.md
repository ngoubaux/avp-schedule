# Prompt — Création de l'outil « AVP Schedule »

> À donner tel quel à un agent de code (Claude Code ou autre), à la racine du dépôt `avp-schedule`.
> Les documents de référence sont dans `.ai-docs/api-cinema/` (doc FR, `openapi.json`, guides).
> Un exemple du classeur réel doit être placé dans `samples/AVP_Schedule_France.xlsx`.

---

## Rôle

Tu es un ingénieur logiciel senior. Tu conçois et développes une **application de bureau graphique, multiplateforme (Windows et macOS), destinée à une personne non technique**, qui automatise la préparation hebdomadaire du classeur Excel « AVP Schedule ». Ce classeur est envoyé au programmateur qui pilote le **mur d'images (AVP)** des salles **Dolby Cinema** d'une région.

## Contexte métier

- Le mur d'images, dans le hall d'un cinéma, diffuse une vidéo **avant et après** chaque séance Dolby Cinema. Le thème de cette vidéo doit correspondre au film.
- Un classeur couvre **une région** (ici la France). Il contient **une feuille par semaine de cinéma**, du **mercredi au mardi**.
- **Plusieurs régions ou pays** doivent pouvoir être gérés, chacun avec **son classeur** et **sa liste de cinémas**. Cette liste est définie une fois par région et reprise chaque semaine, dans le même ordre. Les pays possibles sont ceux de l'API Cinéma : FR, DE, GB, US, AU.
- Un classeur peut contenir **plusieurs sections** (titres de blocs : « EMEA », « USA »…) et une **semaine du jeudi au mercredi** : le jour de début de semaine et les sections sont propres à chaque classeur.
- Chaque cinéma a un **mode** : **automatique** (horaires calculés via l'API, pays couverts) ou **saisie manuelle** (pays non couverts : Pays-Bas, Autriche, Moyen-Orient… ; l'outil prépare les films et vidéos de la semaine précédente sans horaires).
- Le classeur est **partagé et rempli par d'autres personnes** : l'outil ne modifie que les cinémas automatiques, conserve tel quel ce que l'équipe a saisi, sait mettre à jour une semaine existante et refuse d'écrire si le fichier a changé pendant la préparation.
- Le **site de chaque cinéma** est repris (liens du classeur, ou API) et écrit en lien sur son nom, pour vérifier les horaires directement sur le site.
- Les **salles à remonter** sont choisies par cinéma (la salle Dolby Cinema, **pas** les salles Atmos ni Dolby Vision, que le format « DOLBY » de l'API ne distingue pas) : seules leurs séances sont retenues, les autres sont ignorées et signalées. Choix automatique seulement s'il est sûr ; repérage par la salle seule quand le format n'est pas publié. Les appels à l'API sont **groupés** (filtres Pro `format` et liste de `cinemaId`) et **mis en cache** avec synchronisation incrémentale (`updatedSince`), avec repli si le forfait ne le permet pas.
- Chaque semaine, il faut :
  1. créer la nouvelle feuille ;
  2. y mettre chaque cinéma ;
  3. chercher les séances **en salle Dolby Cinema** de chaque cinéma pour la semaine ;
  4. se renseigner sur chaque film (genre, synopsis, ton) pour choisir le contenu du mur ;
  5. remplir les plages horaires de diffusion pour chaque jour.

## Format exact du classeur existant (à reproduire à l'identique)

Analyse `samples/AVP_Schedule_France.xlsx` avant d'écrire du code. Ce qu'on sait déjà :

- **Nom de feuille** : `JJ.MM - JJ.MM` (ex. `25.11 - 01.12`), du mercredi au mardi. **La semaine la plus récente est la première feuille.**
- **Colonnes** : `A` = cinéma ou film (largeur 38), `B` = contenu (largeur ≈ 21). Ensuite **une paire de colonnes par jour**, au format *début / fin* :
  `C:D` mercredi, `E:F` jeudi, `G:H` vendredi, `I:J` samedi, `K:L` dimanche, `M:N` lundi, `O:P` mardi. `Q` = statut (`Complete`).
- **Ligne 1** : noms des jours en anglais (`Wednesday` … `Tuesday`), en gras, fond `FFA9D08E`, plus `Complete` en `Q1`.
- **Ligne 2** : dates des jours, chacune fusionnée sur sa paire (`C2:D2`, `E2:F2`, …).
- **Ligne 3** : `A3` = nom de la région (`France`, en gras), `B3` = `Content`.
- **Bloc cinéma** :
  - une ligne d'en-tête, avec le nom du cinéma en `A` et un fond vert `FF92D050` ;
  - puis **une ligne par plage de diffusion** : `A` = titre du film (en anglais, titre international), `B` = contenu ;
  - pour chaque jour, l'heure de début dans la 1re colonne de la paire et l'heure de fin dans la 2e. Les heures sont de vrais objets heure Excel, au format `h:mm AM/PM`.
- **Valeurs spéciales** :
  - `eod` = jusqu'à la fin de journée ;
  - `All Day` = toute la journée, avec les deux cellules de la paire fusionnées ;
  - `No screening` / `No shows in Dolby Cinema` = aucune séance, dans une cellule fusionnée sur les jours concernés ;
  - `NO AVP` en `B` = cinéma sans mur d'images. Ces cinémas sont listés en fin de feuille et laissés vides.
- **Contenus (colonne B)** : `Custom` (vidéo propre au film), `Action-Adventure`, `Suspense`, `Rom Com`, `Forest`, `Carbon`, `Evergreen 3 (lights)`. La bibliothèque doit être **configurable**.
- **Cinémas actuels** : Pathé Massy, Pathé Belle Épine, Pathé Gare du Sud (Nice), Pathé Lyon Vaise, Pathé Docks 76, Pathé Wilson (Toulouse), Pathé Rennes, Pathé Beaugrenelle, Europacorp La Joliette (Marseille). **NO AVP** : Europacorp Aéroville, Pathé Alésia, Pathé Palace, CinePlanet Antibes.
- **Saisies manuelles incohérentes à normaliser** :
  - `Suspence` / `Suspense` ;
  - `complete` / `Complete` ;
  - `eod` avec une espace en trop ;
  - `All Day` / `ALL DAY` / `All  Day` ;
  - `Pathé WIlson`.
  L'outil écrit **toujours** la forme canonique, et un rapport d'avertissements signale les incohérences trouvées dans les feuilles existantes.

## Source des séances : API Cinéma

- La doc est dans `.ai-docs/api-cinema/`. Fais confiance à `openapi.json` pour les schémas.
- Base : `https://api.api-cinema.com/v1`, authentification `Authorization: Bearer ac_live_…`.
- Pour une semaine et un cinéma, fais **un seul appel** `POST /v1/showtimes/search` avec `cinemaId`, `from` = mercredi, `to` = mardi, `include: ["movie"]`. Gère la pagination (`cursor`).
- **Filtre côté client** sur `format == "DOLBY"` : l'API ne filtre pas sur le format. Les heures sont locales au cinéma (`cinema.timezone`).
- **Quota** : l'offre gratuite donne 100 requêtes par semaine. Il faut un cache local (SQLite ou JSON) et un compteur affiché. **Aucun appel inutile.**
- **Correspondance des cinémas** : à la première configuration, un assistant recherche chaque cinéma (`POST /v1/cinemas/search` par nom et ville) et fait confirmer son `cinemaId`, qui est ensuite stocké dans la configuration.
- **Infos film** : `title`, `originalTitle`, `genres`, `synopsis`, `durationMin`, `tmdbId`, `posterUrl`. Le titre en colonne A est le **titre international ou anglais** (comme dans le classeur, ex. `Focker In-Law`). Utilise `originalTitle` ou une table de correspondance éditable.
- **La clé d'API ne va jamais dans le code ni dans le classeur.** Utilise le trousseau du système (bibliothèque `keyring` : Credential Manager sous Windows, Keychain sous macOS), ou une variable d'environnement.

## Règle de calcul des plages du mur (à valider en premier)

Chaque ligne du classeur est une **plage de diffusion** : le mur montre le contenu du film indiqué, de l'heure de début à l'heure de fin.

**Règle métier validée** (paramètre `X` = avance d'affichage, en minutes) :

Pour un cinéma et un jour donnés, trie les séances **Dolby Cinema** par heure de début : `S1, S2, …, Sn`. Chaque séance `Si` du film `Fi` donne une plage :

- **début** = `Si − X` ;
- **fin** = `S(i+1) − X`, c'est-à-dire `X` avant la **séance Dolby suivante, quel que soit son film**. Pour la dernière séance du jour, la fin vaut `eod`.

Compléments :

- **Fusion** : des séances consécutives du **même film** forment une seule plage, du début de la première à la fin de la dernière. Le classeur n'a donc qu'une ligne par changement de film.
- **Une ligne du classeur par plage**, dans l'ordre chronologique du mercredi. Pour les autres jours de la semaine, l'outil réutilise la ligne existante du même film au même rang si elle est libre ce jour-là, et ajoute une ligne sinon. Le but est de garder une feuille compacte, comme l'exemple : quelques lignes par cinéma, chaque jour rempli sur sa paire de colonnes.
- **Aucune séance Dolby** dans la journée : la paire de colonnes reste vide. Si un cinéma n'a aucune séance de la semaine, la mention `No shows in Dolby Cinema` est écrite dans une cellule fusionnée.
- **`All Day`** est une option désactivée par défaut. Si elle est activée, un seul film dans la journée donne `All Day`, avec la paire fusionnée, au lieu de « début / eod ».
- **Paramétrage de `X`** : une valeur globale dans la configuration, avec la possibilité de la surcharger par cinéma, et un réglage directement dans l'écran d'aperçu. **Demande-moi la valeur par défaut** : elle sera aussi demandée par l'assistant du premier lancement.
- Les heures calculées restent exactes : aucun arrondi.
- **Cas limite** : si `Si − X` tombe avant la fin de la plage précédente, ce qui arrive avec deux séances très rapprochées, la plage précédente est raccourcie. Une plage de durée nulle ou négative est supprimée, et l'outil le signale dans le rapport.

**Étape 0 obligatoire** : implémente cette règle seule, comme une fonction pure, avec ses tests unitaires (cas nominal, fusion, dernière séance → `eod`, séances rapprochées, journée sans séance). Ensuite, relis les feuilles historiques du classeur exemple et **estime la valeur de `X` habituellement utilisée** à partir des écarts entre les plages saisies. Montre-moi 3 exemples concrets (cinéma + jour) avant de continuer.

## Choix du contenu du mur

1. **Table persistante film → contenu**, `films.yaml`, clé `tmdbId`. Elle est pré-remplie à partir de l'historique du classeur, et un film déjà vu reprend automatiquement son contenu.
2. Pour un film nouveau, l'outil **propose** un contenu à partir de ses genres, avec une table configurable. Par défaut :
   - action/aventure/SF → `Action-Adventure` ;
   - thriller/horreur/policier → `Suspense` ;
   - romance/comédie → `Rom Com` ;
   - animation/famille → `Forest` ;
   - autres → `Evergreen 3 (lights)`.
   L'outil affiche le synopsis, les genres et l'affiche pour aider à décider.
3. `Custom` si une vidéo spécifique existe pour ce film. La liste des films avec vidéo `Custom` est configurable.
4. **L'utilisateur valide toujours** le contenu d'un film nouveau. Le choix est alors mémorisé.

## Utilisatrice ou utilisateur final : interface graphique d'abord

La personne qui prépare le planning **n'est pas technique**. L'outil est donc **avant tout une application graphique** : on la lance d'un double-clic, sans terminal, sans fichier de configuration à éditer à la main, sans message d'erreur technique. Une ligne de commande existe aussi, mais seulement pour les tests et le support.

### Technologie de l'interface

- **PySide6 (Qt for Python)** : apparence native sur Windows et macOS, bon support de PyInstaller, tableaux éditables (`QTableView`) adaptés à l'aperçu d'une feuille.
- Toute l'interface est **en français**, avec des libellés métier (« Semaine », « Cinéma », « Vidéo du mur ») et jamais technique (« sheet », « API », « cinemaId »).
- Les tâches longues (appels API, écriture Excel) tournent dans un thread (`QThread`), avec une barre de progression. L'interface ne se fige jamais.
- Le cœur métier (`domain/`, `excel/`, `api/`) ne dépend pas de Qt : l'interface ne fait qu'appeler ses fonctions.

### Écrans

1. **Accueil**
   - Le dernier classeur ouvert est mémorisé, avec un bouton « Choisir un autre fichier… ».
   - Les dernières semaines du classeur sont listées, et la prochaine semaine à créer est proposée : « Créer la semaine du mercredi 9 au mardi 15 décembre ».
   - Deux autres boutons : « Mettre à jour une semaine existante » et « Paramètres ».
   - Un indicateur affiche le quota d'API restant (« 87 recherches restantes cette semaine »).
2. **Récupération des séances**
   - Une barre de progression avance cinéma par cinéma, avec une coche verte ou un avertissement orange pour chacun.
   - Un cinéma en erreur ne bloque pas les autres : il est marqué « À compléter à la main ».
3. **Films de la semaine**
   - C'est l'écran clé, qui remplace « regarder le film ».
   - Il présente une carte par film nouveau : affiche, titre, année, durée, genres, synopsis.
   - La vidéo du mur proposée est présélectionnée dans une liste déroulante (bibliothèque de contenus), avec la raison : « proposé car genre Action ».
   - Une case « Ce film a une vidéo Custom » est disponible.
   - Le titre international à écrire dans le classeur est modifiable.
   - Les films déjà connus sont repliés, avec leur vidéo habituelle, et restent modifiables.
   - Le bouton « Continuer » reste grisé tant qu'un film nouveau n'a pas de vidéo choisie.
4. **Aperçu de la feuille**
   - L'aperçu reproduit la feuille telle qu'elle sera écrite : mêmes colonnes, mêmes couleurs, en-têtes de cinéma en vert.
   - Les cellules restent modifiables avant l'écriture.
   - Les points d'attention sont surlignés (plage supprimée, cinéma sans séance, cinéma « À compléter »), avec une liste cliquable des avertissements à côté.
   - Le réglage « Avance d'affichage : X min » recalcule l'aperçu en direct.
5. **Enregistrement**
   - Un bouton « Enregistrer dans le classeur » fait la sauvegarde puis l'écriture.
   - Si le fichier est ouvert dans Excel : « Le fichier est ouvert dans Excel. Fermez-le puis cliquez sur Réessayer. »
   - Pour finir, deux boutons : « Ouvrir le classeur » et « Ouvrir le dossier ».
   - Un résumé en une phrase : « Semaine du 09.12 créée : 9 cinémas, 23 plages, 2 points à vérifier ».
6. **Mise à jour d'une semaine existante**
   - Après choix de la semaine, les séances sont récupérées à nouveau.
   - Un écran de différences liste les plages ajoutées, supprimées et modifiées, en vert, rouge et orange, avec une case à cocher par changement.
   - Les cellules modifiées à la main dans Excel sont protégées par défaut.
7. **Paramètres**, présentés comme un assistant au premier lancement :
   - clé d'API, collée dans un champ masqué, avec un bouton « Tester » ; elle est stockée dans le trousseau du système ;
   - avance d'affichage X par défaut ;
   - liste des cinémas : ajouter, retirer, cocher « sans mur (NO AVP) », réordonner par glisser-déposer. Pour ajouter un cinéma, une recherche par nom ou ville propose les cinémas trouvés par l'API ; on clique pour choisir, sans jamais voir d'identifiant ;
   - bibliothèque de vidéos du mur et correspondance genre → vidéo ;
   - liste des films ayant une vidéo Custom.

### Règles d'ergonomie

- **Jamais de perte de données** :
  - une sauvegarde horodatée est faite avant chaque écriture, dans un sous-dossier `Sauvegardes/` à côté du classeur ;
  - un bouton « Annuler la dernière écriture » restaure la sauvegarde ;
  - les feuilles existantes ne sont jamais modifiées, sauf via l'écran de mise à jour, après confirmation.
- **Messages d'erreur humains** : chaque erreur dit ce qui s'est passé et quoi faire (« Pas de connexion Internet. Vérifiez le Wi-Fi puis cliquez sur Réessayer. »). Le détail technique va dans un journal (`logs/`), avec un bouton « Copier le rapport pour le support ».
- **Fenêtres de dialogue natives** pour choisir les fichiers, avec un chemin par défaut mémorisé.
- **Aide intégrée** : un bouton « ? » sur chaque écran explique en deux phrases ce qu'on y fait.
- Texte lisible : taille minimale 11 pt, contrastes suffisants, navigation possible au clavier.

## Fonctionnalités (cœur métier, utilisé par l'interface)

- Créer la feuille d'une semaine (la suivante par défaut, ou une date choisie) et l'insérer en **première position**.
- Mettre à jour une semaine existante par différences, en préservant les saisies manuelles.
- Contrôler la cohérence : chevauchements, plages sans film, vocabulaire non canonique, cinéma sans séance Dolby.
- Produire un rapport de fin (HTML), consultable depuis l'interface, qui liste par cinéma les séances trouvées, les plages générées, les films validés et les avertissements.
- Saisie de secours : un cinéma absent de l'API ou en erreur est créé avec son en-tête et une ligne `TO CHECK` surlignée.
- Mise en forme identique à l'existant : polices, couleurs, largeurs, formats d'heure, fusions, volets figés (`C3`).
- Ligne de commande minimale (`typer`) pour les tests et le support : `new-week`, `refresh`, `check`, chacune avec l'option `--dry-run`.

## Contraintes techniques

- **Python 3.12**, `PySide6` pour l'interface, `openpyxl` pour l'Excel (Excel n'a pas besoin d'être installé), `httpx`, `pydantic` pour les modèles API et la configuration, `keyring`, `pyyaml`, `typer` pour la ligne de commande de support.
- **Distribution** :
  - un exécutable autonome par OS, construit avec `PyInstaller` : `AVP Schedule.exe` sous Windows, `AVP Schedule.app` dans un `.dmg` sous macOS ;
  - une icône dédiée ;
  - la construction est faite par **GitHub Actions** sur `windows-latest` et `macos-latest`, et chaque version est publiée dans une *Release* GitHub ;
  - l'utilisatrice ou l'utilisateur n'installe ni Python ni dépendances.
  - Pour macOS, documente le premier lancement d'une application non signée (clic droit → Ouvrir). Prévois une signature et une notarisation si un compte Apple Developer est fourni.
- La configuration est stockée dans le dossier applicatif de l'OS, via `platformdirs`, et jamais à côté de l'exécutable.
- Gestion des chemins avec `pathlib`, encodage UTF-8, et aucun chemin spécifique à un OS.
- Architecture en couches :
  - `api/` : client API Cinéma, cache, quota ;
  - `domain/` : séances → plages du mur, choix du contenu ;
  - `excel/` : lecture et écriture du classeur, style ;
  - `config/` ;
  - `gui/` : écrans PySide6 ;
  - `cli/` : support.
- **Tests** (`pytest`) :
  - unitaires sur la règle des plages, avec les cas `eod`, `All Day`, fusion, séances rapprochées, aucune séance ;
  - « golden » : régénérer une feuille historique à partir de séances simulées et la comparer cellule par cellule à l'original ;
  - client API testé sur des réponses enregistrées, sans appel réseau en CI ;
  - interface testée avec `pytest-qt` sur le parcours principal (créer une semaine de bout en bout avec l'API simulée).
- **Documentation** :
  - un guide utilisateur `GUIDE.md` en français, illustré de captures d'écran, pour la routine du mercredi en 5 étapes ;
  - un `README.md` séparé pour les développeurs.

## Démarche demandée

1. Analyse le classeur exemple et la doc API. Restitue ta compréhension et la règle des plages (étape 0). **Attends ma validation.**
2. Propose l'architecture et le format des fichiers de configuration.
3. Développe par incréments testés, dans cet ordre :
   - lecture et écriture Excel avec la règle des plages, sur des données simulées ;
   - client API ;
   - choix du contenu ;
   - squelette de l'interface (accueil, paramètres) branché sur des données simulées, **montré tôt** pour validation de l'ergonomie ;
   - écrans « Films de la semaine », « Aperçu » et « Enregistrement » ;
   - écran de mise à jour ;
   - packaging Windows et macOS.
4. À chaque incrément : tests verts et démonstration sur le classeur exemple, dans une copie. Pour les incréments d'interface, joins des captures d'écran.

Pose-moi des questions dès qu'une règle métier est ambiguë plutôt que de supposer.
