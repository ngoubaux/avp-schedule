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
  gui/        interface PySide6 (accueil → séances → films → aperçu → enregistrement, paramètres)
  cli.py      ligne de commande de support (new-week --dry-run, check, import)
```

### Régions

Une région (`RegionConfig`) regroupe :
- un nom, écrit en A3 ;
- un pays (`FR`, `DE`, `GB`, `US` ou `AU`), utilisé pour la recherche de cinémas dans l'API ;
- un classeur ;
- une liste ordonnée de cinémas, reprise chaque semaine ;
- une avance d'affichage facultative.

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

L'application n'est pas signée, ce qui provoque un avertissement au premier lancement (voir
le guide). Une signature et une notarisation sont possibles avec un compte Apple Developer et un
certificat Windows.
