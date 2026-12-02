# Prompt — Création de l'outil « AVP Schedule »

> À donner tel quel à un agent de code (Claude Code ou autre), à la racine du dépôt `avp-schedule`.
> Les documents de référence sont dans `.ai-docs/api-cinema/` (doc FR, `openapi.json`, guides).
> Un exemple du classeur réel doit être placé dans `samples/AVP_Schedule_France.xlsx`.

---

## Rôle

Tu es un ingénieur logiciel senior. Tu conçois et développes un outil de bureau **multiplateforme (Windows et macOS)** qui automatise la préparation hebdomadaire du classeur Excel « AVP Schedule ». Ce classeur est envoyé au programmateur qui pilote le **mur d'images (AVP)** des salles **Dolby Cinema** d'une région.

## Contexte métier

- Le mur d'images, dans le hall d'un cinéma, diffuse une vidéo **avant et après** chaque séance Dolby Cinema. Le thème de cette vidéo doit correspondre au film.
- Un classeur couvre **une région** (ici la France). Il contient **une feuille par semaine de cinéma**, du **mercredi au mardi**.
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
- **Paramétrage de `X`** : une valeur globale dans la configuration, avec la possibilité de la surcharger par cinéma, et l'option `--lead-minutes` en ligne de commande. **Demande-moi la valeur par défaut** au premier lancement de `init`.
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

## Fonctionnalités attendues

- `init` : assistant de configuration (région, cinémas et `cinemaId`, mention NO AVP, bibliothèque de contenus, clé d'API).
- `new-week [--date AAAA-MM-JJ]` : crée la feuille de la semaine suivant la plus récente (ou de la date donnée), l'insère en **première position** et la remplit. **Ne modifie jamais les feuilles existantes.**
- `refresh --week JJ.MM` : met à jour une semaine déjà créée (séances ajoutées ou retirées). Affiche un **diff** avant d'écrire et préserve les cellules modifiées à la main, marquées comme telles.
- `check` : contrôle la cohérence (chevauchements, plages sans film, vocabulaire non canonique, cinéma sans séance Dolby).
- **Mode `--dry-run`**, plus un rapport de fin (Markdown ou HTML) qui liste par cinéma :
  - les séances trouvées ;
  - les plages générées ;
  - les films à valider ;
  - les avertissements.
- **Sauvegarde automatique** du classeur, horodatée, avant chaque écriture. Si le fichier est ouvert dans Excel, l'outil affiche un message clair au lieu de planter.
- **Saisie manuelle de secours** : un cinéma absent de l'API ou en erreur est créé avec son en-tête et une ligne `TO CHECK` surlignée, sans bloquer le reste.
- Mise en forme identique à l'existant : polices, couleurs, largeurs, formats d'heure, fusions, volets figés (`C3`).

## Contraintes techniques

- **Python 3.12**, `openpyxl` pour l'Excel (Excel n'a pas besoin d'être installé), `httpx`, `pydantic` pour les modèles API et la configuration, `typer` pour la ligne de commande, `keyring`, `pyyaml`.
- Ensuite, une **interface graphique simple** : un assistant en quelques écrans, avec choix du fichier, de la semaine, validation des contenus et aperçu. Utilise `PySide6` ou une petite interface web locale. Le cœur métier reste indépendant de l'interface.
- **Distribution** : un exécutable autonome par OS avec `PyInstaller` (`.exe` Windows, `.app` macOS), produit par **GitHub Actions** sur `windows-latest` et `macos-latest`. L'utilisateur final n'installe pas Python.
- Gestion des chemins avec `pathlib`, encodage UTF-8, et aucun chemin spécifique à un OS.
- Architecture en couches :
  - `api/` : client API Cinéma, cache, quota ;
  - `domain/` : séances → plages du mur, choix du contenu ;
  - `excel/` : lecture et écriture du classeur, style ;
  - `config/` ;
  - `cli/` et `gui/`.
- **Tests** (`pytest`) :
  - unitaires sur la règle des plages, avec les cas `eod`, `All Day`, fusion, aucune séance ;
  - « golden » : régénérer une feuille historique à partir de séances simulées et la comparer cellule par cellule à l'original ;
  - client API testé sur des réponses enregistrées, sans appel réseau en CI.
- `README.md` en français, pour un utilisateur non développeur : installation, première configuration, routine du mercredi.

## Démarche demandée

1. Analyse le classeur exemple et la doc API. Restitue ta compréhension et la règle des plages (étape 0). **Attends ma validation.**
2. Propose l'architecture et le format des fichiers de configuration.
3. Développe par incréments testés, dans cet ordre :
   - lecture et écriture Excel avec la règle des plages, sur des données simulées ;
   - client API ;
   - choix du contenu ;
   - ligne de commande ;
   - packaging ;
   - interface graphique.
4. À chaque incrément : tests verts et démonstration sur le classeur exemple, dans une copie.

Pose-moi des questions dès qu'une règle métier est ambiguë plutôt que de supposer.
