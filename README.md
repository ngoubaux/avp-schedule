# AVP Schedule

Application de bureau (Windows / macOS) qui prépare la feuille hebdomadaire du classeur
**AVP Schedule**. Ce classeur sert à programmer le mur d'images des salles Dolby Cinema.

- 👉 **Utilisatrices et utilisateurs** : lire le [guide d'utilisation](GUIDE.md).
- Le cahier des charges est dans [`prompts/creation-outil-avp-schedule.md`](prompts/creation-outil-avp-schedule.md).
- La documentation de l'API Cinéma est dans [`.ai-docs/api-cinema/`](.ai-docs/api-cinema/).

## Architecture

```
src/avp_schedule/
  domain/     règle des plages, disposition des lignes, choix de la vidéo (pur Python, testé)
  excel/      lecture des feuilles existantes, écriture d'une nouvelle feuille au même format
  api/        client API Cinéma : une recherche par cinéma et par semaine, filtre DOLBY, cache, quota
  config/     config.yaml (régions → classeur, pays, cinémas) + films.yaml, dans le dossier
              applicatif du système (platformdirs)
  service.py  orchestration commune à l'interface et à la CLI
  i18n.py     interface en français ou en anglais : tr("texte français", champ=…) et dictionnaire
              i18n_en.py (tests/test_i18n.py vérifie qu'aucun texte n'est oublié). Le classeur
              et le PDF restent en anglais.
  posters.py  affiches des films, en cache disque
  net.py      connexions HTTPS vérifiées avec le magasin de certificats du système (truststore),
              indispensable derrière un proxy d'entreprise
  gui/        interface PySide6 : barre latérale (accueil en tableau de bord, planning, films,
              cinémas en fiches), parcours séances → films → aperçu → enregistrement avec frise
              d'étapes, paramètres, planning (frise journée / semaine dessinée sur mesure, PDF).
              theme.py (couleurs claires / sombres, taille du texte, une seule feuille de style
              pilotée par des propriétés Qt), icons.py (icônes SVG), widgets.py (cartes,
              pastilles, chiffres clés, notifications)
  cli.py      ligne de commande de support (new-week --dry-run, check, import)
```

### Régions, sections, cinémas

Une région (`RegionConfig`) regroupe :
- un classeur ;
- des **sections** (`SectionConfig`), c'est-à-dire les titres de blocs de la feuille (A3 puis
  lignes en gras, par exemple « EMEA » et « USA »), chacune avec sa liste ordonnée de cinémas,
  reprise chaque semaine ;
- un pays proposé par défaut pour la recherche ;
- un jour de début de semaine (`week_start_day`), le séparateur du nom des feuilles, et une
  avance d'affichage facultative.

Un cinéma (`CinemaConfig`) a :
- un **mode** : `auto` (horaires calculés via l'API quand il est relié) ou `manual` (bloc repris
  de la feuille précédente sans horaires, ou conservé tel quel lors d'une mise à jour) ;
- un **site** (`url`), écrit en lien sur son nom dans la feuille.

### Séances : appels groupés, salles, cache

`ApiCinemaClient.dolby_week` récupère les séances Dolby de tous les cinémas automatiques :

| Situation | Requêtes |
|---|---|
| cache de moins de 30 min | aucune |
| cache de moins de 24 h | synchronisation incrémentale (`updatedSince`) : seulement les changements, retraits compris |
| sinon | lecture groupée : `cinemaId` en liste (50 au plus), `format=DOLBY` |
| forfait sans filtres Pro (`403 plan_required`) | repli automatique : un cinéma à la fois, tri local |

`dolby_rooms` est un **filtre** : un cinéma peut annoncer « DOLBY » en salle Dolby Cinema et en
salle Dolby Vision, et seules les salles retenues remontent.
- Le cache garde toutes les séances `DOLBY` et applique la sélection à la lecture
  (`DolbyTarget.keeps` puis `selects`). Changer de salle ne coûte donc aucune requête.
- Les séances écartées sont signalées (`ignored_rooms`).
- Le choix automatique n'a lieu que s'il est sûr : une seule salle annonce du Dolby, ou une seule
  salle s'appelle « Dolby Cinema ». Sinon, l'utilisateur est invité à choisir.
- `select_by="room"` repère par la salle seule, quand le cinéma ne publie pas le format. Le cache, un fichier JSON par
cinéma et par semaine, est rangé dans le dossier de cache du système.

### Fichier partagé

- La mise en forme est recopiée cinéma par cinéma depuis la feuille de référence.
- Une semaine existante est reconstruite à la même place. Seuls les cinémas automatiques sont
  recalculés ; les blocs manuels sont recopiés cellule par cellule (valeurs, styles, liens,
  fusions).
- L'écriture est refusée (`WorkbookChangedError`) si le fichier a changé depuis la préparation.
- Les lectures passent par `reader.load_cached` : un grand classeur peut demander plusieurs
  secondes à charger.

L'avance appliquée est celle du cinéma, sinon celle de la région, sinon la valeur générale. Le
catalogue des films validés est commun à toutes les régions. Une ancienne `config.yaml` à une
seule région est migrée automatiquement.

### Règle métier

Pour chaque cinéma et chaque jour, les séances Dolby `S1…Sn` sont triées par heure. La séance
`Si` donne une plage d'affichage du mur :
- début : `Si − X` ;
- fin : `S(i+1) − X`, ou `eod` pour la dernière séance.

Les séances consécutives d'un même film sont fusionnées. Une séance avant 04:00 appartient à la
journée précédente.

### Choix de la vidéo du mur

Le film est cherché dans l'ordre suivant ; la première source qui donne une vidéo l'emporte :
1. `films.yaml` : les choix déjà validés, rangés par identifiant TMDB ;
2. l'historique du classeur, retrouvé par le titre ;
3. les règles genre → vidéo.

L'utilisateur valide toujours le choix.

### Écriture du classeur

- La mise en forme est recopiée depuis la feuille la plus récente : polices, couleurs de thème,
  largeurs.
- La feuille est insérée en première position et les feuilles existantes ne sont jamais modifiées.
- Une sauvegarde horodatée est faite dans `Sauvegardes/`.
- L'enregistrement est atomique, et l'application détecte quand le fichier est ouvert dans Excel.

## Développement

```bash
uv venv -p 3.12 .venv
```

```bash
uv pip install -p .venv -e ".[dev]"
```

```bash
QT_QPA_PLATFORM=offscreen .venv/bin/pytest -q
```

```bash
.venv/bin/avp-schedule
```

Les tests « golden » relisent et réécrivent chaque feuille du vrai classeur. Placez une copie
dans `samples/AVP_Schedule_France.xlsx` pour les lancer : ils sont ignorés si le fichier est
absent. **Le dépôt est public : `samples/` et les `.xlsx` sont exclus de git**, ne les versionnez
pas.

Captures d'écran du guide (classeur fictif) :

```bash
QT_QPA_PLATFORM=offscreen .venv/bin/python scripts/screenshots.py docs/images
```

Ligne de commande de support :

```bash
.venv/bin/avp-schedule-cli import chemin/AVP_France.xlsx --region France --country FR
```

```bash
.venv/bin/avp-schedule-cli regions
```

```bash
.venv/bin/avp-schedule-cli new-week --region France --dry-run
```

```bash
.venv/bin/avp-schedule-cli check chemin/AVP.xlsx
```

La clé d'API est lue dans le trousseau du système, ou dans la variable `AVP_API_CINEMA_KEY`.

## Exécutables

`python packaging/build.py` construit `dist/AVP Schedule.exe` sous Windows ou
`dist/AVP Schedule.app` sous macOS.

Le workflow GitHub Actions `.github/workflows/build.yml` :
- lance les tests à chaque push ;
- construit ensuite le `.zip` Windows et le `.dmg` macOS (Apple Silicon), et vérifie que
  l'exécutable démarre (`AVP_SCHEDULE_SMOKE_TEST=1`). Les fichiers se téléchargent dans
  l'onglet *Actions*, section *Artifacts* du run ;
- sur un tag `v*`, publie aussi ces fichiers dans une *Release*.

L'icône est générée par `scripts/make_icon.py`.

**Version et mises à jour** : sur un tag `vX.Y.Z`, le workflow écrit `X.Y.Z` dans
`avp_schedule.__version__` et `pyproject.toml` (`packaging/set_version.py`) avant de construire. La
version affichée par l'application est donc toujours celle de la release. Les fichiers sont
attachés à la release avec `gh release upload`. Au démarrage,
`updates.check_for_update` interroge `releases/latest` sur GitHub : une requête anonyme, sans
donnée utilisateur, qui échoue en silence. L'application propose alors le fichier de la plateforme.
`AVP_SCHEDULE_NO_UPDATE_CHECK=1` la désactive (positionnée dans les tests).

L'application n'est pas signée, ce qui provoque un avertissement au premier lancement (voir
le guide). Une signature et une notarisation sont possibles avec un compte Apple Developer et un
certificat Windows.
