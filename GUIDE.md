# Guide d'utilisation — AVP Schedule

AVP Schedule prépare chaque semaine la feuille Excel envoyée au programmateur du
**mur d'images** des salles Dolby Cinema. L'application :

- récupère les séances **Dolby Cinema** de chaque cinéma couvert par le service des séances ;
- calcule les horaires d'affichage du mur ;
- propose la vidéo adaptée à chaque film ;
- prépare les lignes des cinémas **en saisie manuelle**, que l'équipe complète dans Excel.

Il ne vous reste qu'à vérifier, puis à enregistrer.

## Se repérer dans l'application

La **barre de gauche** donne accès à tout, à tout moment :

| Entrée | À quoi ça sert |
|---|---|
| **Accueil** | La semaine à préparer, ce qui reste à régler, les semaines précédentes. |
| **Planning** | Ce que le mur diffuse, cinéma par cinéma, avec export PDF. |
| **Films** | Tous les films du classeur et ceux validés, avec leur affiche et leur vidéo du mur, modifiable. |
| **Cinémas** | Les cinémas de la région en fiches : relier, choisir la salle Dolby, corriger un lien. Une pastille ● indique le nombre de cinémas à régler. |
| **Paramètres** | Clé d'API, régions, liste des cinémas, vidéos, apparence. |
| **Guide d'utilisation** | Ce document. |

En bas de la barre, une jauge montre les **requêtes restantes** cette semaine. Au démarrage,
l'application rouvre le dernier écran utilisé (Accueil, Planning, Films ou Cinémas).

Tous les écrans s'adaptent à la taille de la fenêtre : sur un petit écran (ordinateur portable,
fenêtre réduite), l'accueil passe sur une seule colonne et les rangées de boutons passent à la
ligne. Rien n'est coupé à droite ; faites défiler vers le bas si besoin.

### Raccourcis clavier

| Raccourci | Action |
|---|---|
| **Ctrl + N** (⌘ N sur Mac) | Préparer la semaine proposée à l'accueil |
| **Ctrl + P** | Planning |
| **Ctrl + 1 / 2 / 3 / 4** | Accueil / Planning / Films / Cinémas |
| **Ctrl + E** | Exporter le planning affiché en PDF |
| **F5** | Actualiser l'écran (sur l'écran des séances : tout redemander, sans cache) |
| **Ctrl + ,** | Paramètres |

## Installation

| Ordinateur | Fichier à télécharger | Installation |
|---|---|---|
| Windows 10 / 11 | `AVP-Schedule-Windows.zip` | Décompressez, puis double-cliquez sur **AVP Schedule.exe**. Le premier démarrage prend quelques secondes. |
| Mac (puce Apple M1 et plus récents) | `AVP-Schedule-macOS.dmg` | Ouvrez le fichier, puis glissez **AVP Schedule** dans *Applications*. |

> **Mac, premier lancement** : l'application n'est pas encore signée par Apple, et macOS
> refuse d'abord de l'ouvrir.
> 1. Double-cliquez dessus une première fois, puis fermez le message.
> 2. Ouvrez **Réglages Système → Confidentialité et sécurité**.
> 3. En bas de la page, cliquez sur **Ouvrir quand même**, puis confirmez.
>
> Les fois suivantes, un double-clic suffit.
>
> **Windows** : si l'écran « Windows a protégé votre ordinateur » apparaît, cliquez sur
> **Informations complémentaires → Exécuter quand même**.

### Mettre à jour l'application

Au démarrage, l'application vérifie s'il existe une nouvelle version. Si oui, un **bandeau bleu**
apparaît en haut de l'accueil : « Une nouvelle version d'AVP Schedule est disponible ».

La première fois, une fenêtre **Nouvelle version** s'ouvre aussi avec **ce qui change** : le
descriptif de la nouvelle version et, si vous en avez sauté plusieurs, celui de chaque version
manquée, de la plus récente à la plus ancienne. Elle propose les mêmes choix que le bandeau.
Pour la relire plus tard, cliquez sur **Nouveautés…** dans le bandeau.

1. Cliquez sur **Télécharger** : le bon fichier pour votre ordinateur est téléchargé, et la page
   des nouveautés s'ouvre.
2. **Fermez AVP Schedule.**
3. Remplacez l'ancienne application par la nouvelle :
   - **Windows** : décompressez le `.zip` et remplacez l'ancien `AVP Schedule.exe` par le nouveau,
     au même endroit. Windows peut redemander « Exécuter quand même » une fois.
   - **Mac** : ouvrez le `.dmg` et glissez **AVP Schedule** dans *Applications*, puis choisissez
     **Remplacer**.
4. Relancez l'application.

**Vos réglages sont conservés** : régions, cinémas, salles, liens, vidéos, films déjà choisis et
clé d'API sont rangés à part, pas dans l'application. Les classeurs Excel ne bougent pas.

- **Plus tard** cache le bandeau jusqu'au prochain démarrage.
- **Ignorer cette version** ne la propose plus. La version suivante sera proposée normalement.
- La vérification se désactive dans **Paramètres → Général → Mises à jour**. Les versions sont
  aussi toutes listées sur la page des releases du projet.

### Installer sur un autre ordinateur avec la même configuration

Sur l'ordinateur déjà configuré :
1. Ouvrez **Paramètres → Général → Exporter la configuration…**. Vous obtenez un fichier `.avp`
   qui contient les régions, les cinémas déjà reliés, les vidéos et les films déjà choisis.
2. Copiez ce fichier sur le nouvel ordinateur.

Sur le nouvel ordinateur :
1. Ouvrez **Paramètres → Général → Importer une configuration…** et choisissez le fichier `.avp`.
2. Choisissez le classeur de chaque région (onglet **Régions**).
3. Saisissez la clé d'API (onglet **Clé d'API**) : elle ne fait jamais partie du fichier exporté.

## Premier lancement (une seule fois)

L'accueil affiche une carte **Mise en route** qui liste ce qu'il reste à faire, chaque point avec
son bouton : choisir le classeur, ajouter la clé d'API, relier les cinémas. Une fois tout réglé,
elle devient **Tout est prêt ?** et ne montre plus que les éventuels problèmes.

1. Cliquez sur **Choisir le classeur Excel…** et sélectionnez le classeur de votre région
   (ex. `AVP_Schedule_France.xlsx`). L'application y reprend automatiquement :
   - les sections et la liste des cinémas, dans l'ordre de la dernière feuille ;
   - le site de chaque cinéma, quand son nom est un lien dans le classeur ;
   - le jour de début de semaine (mercredi, jeudi…) ;
   - la vidéo déjà utilisée pour chaque film.
2. Ouvrez les **Paramètres** (barre de gauche) :
   - **Clé d'API** : collez la clé créée sur api-cinema.com, puis cliquez sur **Tester**.
   - **Cinémas** : pour chaque cinéma d'un pays couvert (voir plus bas), sélectionnez-le,
     cliquez sur **Relier au service…**, choisissez le pays, cherchez-le par son nom ou sa ville,
     puis choisissez-le dans la liste. Il passe alors en mode **Automatique**.
     Décochez **Mur** pour un cinéma sans mur (« NO AVP »).
   - **Général** : réglez l'**avance d'affichage**, c'est-à-dire le nombre de minutes pendant
     lesquelles le mur montre le film avant la séance.
3. Cliquez sur **Enregistrer**.

![Paramètres — cinémas](docs/images/6-parametres-cinemas.png)

## Cinémas automatiques et cinémas en saisie manuelle

Le service des séances couvre **cinq pays** : France, Allemagne, Royaume-Uni, États-Unis et
Australie. Dans **Paramètres → Cinémas**, chaque cinéma a un **mode**.

| Mode | Pour qui | Ce que fait l'application |
|---|---|---|
| **Automatique** | Cinémas reliés au service (ex. Pathé, AMC, Kinopolis, Odeon) | Récupère les séances Dolby et calcule les horaires du mur. |
| **Saisie manuelle** | Pays non couverts (Pays-Bas, Autriche, Moyen-Orient…), ou par choix | Reprend les films et les vidéos de la semaine précédente, **sans les horaires**. L'équipe complète les horaires dans Excel. |

Un cinéma en mode automatique mais pas encore relié au service est traité en saisie manuelle,
et l'aperçu le signale.

### Salle Dolby de chaque cinéma : seules les salles choisies remontent

Un même cinéma peut avoir une salle **Dolby Cinema**, des salles **Dolby Vision** et des salles
**Atmos**. Le service des séances annonce « Dolby » aussi bien pour la salle Dolby Cinema que
pour les salles Dolby Vision. Pour le mur d'images, **seules les séances de la salle Dolby
Cinema comptent**.

Chaque cinéma a donc ses **salles retenues** (**Paramètres → Cinémas**, colonne **Salle Dolby**).
**Seules les séances de ces salles remontent** dans le planning ; celles des autres salles sont
ignorées.

- **Choix automatique**, seulement quand il est sûr. L'application retient la salle toute seule :
  - si **une seule** salle du cinéma annonce du Dolby ;
  - ou si **une seule** salle s'appelle « Dolby Cinema » (par exemple « Salle DOLBY CINEMA »
    chez Pathé, « Dolby Cinema » chez Kinopolis).
- **Sinon, c'est à vous de choisir.** Si plusieurs salles annoncent du Dolby, l'aperçu affiche
  « plusieurs salles annoncent du Dolby : choisissez la salle Dolby Cinema ». En attendant, toutes
  leurs séances Dolby remontent.
- **Choisir ou corriger** : sélectionnez le cinéma, puis **Salle Dolby…**.
  1. **Détecter** liste les salles publiées par le cinéma, avec leur format (une requête). La
     salle « Dolby Cinema » est pré-cochée quand elle est reconnaissable.
  2. Cochez **seulement** la ou les salles à remonter : pas les salles Atmos, ni Dolby Vision.
  3. Cliquez sur **Enregistrer**.
- **Transparence** : quand des séances Dolby sont écartées parce qu'elles sont dans une autre
  salle, « Points à vérifier » l'indique, par exemple « 4 séance(s) Dolby ignorée(s) en
  « Salle 3 » (salle non retenue) ». Vérifiez sur le site du cinéma en cas de doute.
- **Cinéma qui publie la salle mais pas le format Dolby** : dans **Salle Dolby…**, décochez
  « Le cinéma annonce le format Dolby ». Toutes les séances de la salle cochée remontent alors.
  Cette méthode demande un peu plus de requêtes.
- **Cinéma qui ne publie pas ses salles** (les AMC aujourd'hui) : les séances au format Dolby
  remontent sans tri par salle.
- **Cinéma qui ne publie ni le format ni la salle** (aujourd'hui Traumpalast Esslingen et
  Odeon Luxe West End) : ses séances Dolby ne peuvent pas être repérées. Laissez-le en
  **saisie manuelle**.

Changer de salle ne demande aucune nouvelle requête : les séances déjà récupérées sont triées
à nouveau.

### Vérifier sur le site du cinéma

Chaque cinéma peut avoir son **site web** (colonne **Site web** dans **Paramètres → Cinémas**).
Il est repris du classeur quand le nom du cinéma y est un lien, ou du service des séances quand
on relie le cinéma.

- Dans la feuille Excel, le **nom du cinéma est un lien** : un clic ouvre son site.
- Dans l'application, **cliquez ou double-cliquez sur le nom d'un cinéma** (récupération des
  séances, aperçu, planning, liste « Points à vérifier ») pour ouvrir son site. Le symbole 🔗
  ou ↗ indique qu'un site est renseigné.

#### Modifier un lien, par exemple pour n'afficher que les séances Dolby

Beaucoup de sites permettent de filtrer les séances. Chez Pathé, ajouter `/filters/tags-dolby` à
la fin de l'adresse n'affiche que les séances Dolby, par exemple
`https://www.pathe.fr/cinemas/cinema-pathe-massy/filters/tags-dolby`.

1. Ouvrez la fenêtre de modification du lien, au choix :
   - **clic droit sur le nom du cinéma** dans le **Planning** ou dans l'**Aperçu**, puis
     **Modifier le lien…** ;
   - ou **Paramètres → Cinémas** : double-cliquez sur son site, ou cliquez sur
     **Modifier le lien…**.
2. Collez la nouvelle adresse. **Ouvrir pour tester** vérifie qu'elle affiche bien les séances
   attendues.
3. Cliquez sur **Enregistrer**.

**Pour tout un réseau en une fois** : si vous avez seulement **ajouté une fin** à l'adresse
(comme `/filters/tags-dolby`), l'application propose de l'ajouter aussi aux **autres cinémas du
même site** (tous les Pathé de pathe.fr, par exemple). Elle s'en souvient ensuite pour les
cinémas de ce site ajoutés plus tard. Les autres sites ne sont pas touchés : pathe.nl n'est pas
pathe.fr.

Les nouveaux liens sont écrits dans les feuilles créées ou mises à jour ensuite. Les anciennes
feuilles gardent leurs liens d'origine.

## Plusieurs régions ou pays

Chaque **région** a son propre **classeur Excel**. Dans ce classeur, les cinémas sont rangés en
**sections** : les titres de blocs de la feuille, par exemple « France », ou « EMEA » et « USA ».
La liste des cinémas de chaque section est reprise chaque semaine, dans le même ordre.

- **Changer de région** : en haut de l'accueil, cliquez sur le nom de la région.
  L'application affiche alors son classeur et ses dernières semaines.
- **Ajouter une région** :
  1. Ouvrez **Gérer les régions…** (ou **Paramètres → Régions**), puis cliquez sur
     **Ajouter une région…**.
  2. Donnez-lui un nom ; il sera écrit en haut de chaque feuille.
  3. Choisissez son **pays par défaut**, proposé quand vous cherchez un nouveau cinéma.
  4. Choisissez son classeur. Les sections, les cinémas, leurs sites et le jour de début de
     semaine de sa dernière feuille sont repris automatiquement. Les cinémas sont d'abord en
     saisie manuelle : reliez au service ceux des pays couverts (onglet **Cinémas**).
- **Plusieurs pays dans un classeur** : voir ci-dessous.
- **Modifier la liste des cinémas** : **Paramètres → Cinémas**. Choisissez la **région** puis la
  **section** en haut de l'onglet, puis ajoutez, retirez ou réordonnez les cinémas (▲ ▼).
  **Changer de section…** déplace un cinéma, par exemple de « EMEA » vers « USA ».
- **Gérer les sections** : bouton **Gérer les sections…** pour ajouter, renommer, monter ou
  retirer une section.
- **Début de semaine** : chaque région a le sien (onglet **Régions**), par exemple mercredi pour
  la France et jeudi pour un autre classeur.

### Plusieurs pays dans un même classeur

Un classeur peut regrouper des cinémas de **plusieurs pays**, dans une ou plusieurs sections. Par
exemple, « EMEA » contient les Pays-Bas, l'Autriche, l'Allemagne, le Royaume-Uni, les Émirats,
l'Arabie saoudite et le Koweït, et « USA » les États-Unis. **Chaque cinéma a donc son pays.**

- **Pays deviné automatiquement** : en reprenant le classeur, l'application déduit le pays de
  chaque cinéma de son **site** (`pathe.nl` → Pays-Bas, `odeon.co.uk` → Royaume-Uni,
  `amctheatres.com` → États-Unis, `cinescape.com.kw` → Koweït…), sinon de la ville dans son nom
  (« Reel Dubai Mall » → Émirats), sinon du titre de sa section (« USA »).
- **Corriger un pays** : écran **Cinémas**, liste en bas de chaque fiche, ou
  **Paramètres → Cinémas**, colonne **Pays**. Le pays choisi à la main prime toujours.
- **À quoi sert le pays** :
  - savoir si le cinéma peut être **calculé automatiquement** : seuls la France, l'Allemagne, le
    Royaume-Uni, les États-Unis et l'Australie sont couverts par le service des séances. Les
    autres restent en **saisie manuelle**, et la fiche l'indique (« non couvert par le service ») ;
  - chercher le cinéma dans le bon pays quand vous le **reliez** au service ;
  - connaître le **jour de début de sa semaine de cinéma** (voir ci-dessous).
- **Écran Cinémas** : les fiches sont regroupées par **section**, avec la liste de ses pays ; la
  liste **Tous les pays** filtre un pays.
- **Accueil** : la carte de la semaine indique le nombre de pays, et **Tout est prêt ?** signale
  les cinémas en saisie manuelle d'un **pays couvert** (par exemple les AMC) : ils pourraient être
  calculés automatiquement. Cliquez sur **Voir**, puis sur **Passer en automatique** sur leur fiche.
- **Paramètres → Régions** : la colonne **Pays des cinémas** résume les pays de chaque classeur.

### Semaines de cinéma différentes selon les pays

Les films ne sortent pas le même jour partout : la **semaine de cinéma** commence le **mercredi**
en France et en Belgique, le **jeudi** en Allemagne, aux Pays-Bas, en Autriche, en Australie et
au Moyen-Orient, le **vendredi** aux États-Unis, au Royaume-Uni et en Irlande.

La feuille, elle, garde **un seul découpage** : celui du classeur (par exemple du jeudi au
mercredi pour le classeur US / Moyen-Orient / Europe). Pour un cinéma dont la semaine commence
un autre jour, la feuille couvre donc la fin d'une semaine de cinéma et le début de la suivante.
Un cinéma américain change ainsi de programme le **vendredi**, au milieu de la feuille.

L'application en tient compte :
- les horaires sont toujours pris **jour par jour**, sur les dates de la feuille, quel que soit
  le pays ;
- la fiche du cinéma (écran **Cinémas**) indique sa semaine de cinéma quand elle diffère de celle
  de la feuille, par exemple « Semaine de cinéma : à partir du vendredi (feuille : jeudi) » ;
- si le cinéma n'a **pas encore publié** le programme de sa nouvelle semaine, il est marqué ⏳ à
  la récupération des séances, et l'aperçu le signale : « programme à partir du vendredi 27 pas
  encore publié ». Les jours concernés ne sont pas laissés vides sans explication.
  **Relancez la préparation** (ou **Mettre à jour la semaine**) quand le cinéma a mis son
  programme en ligne. En général, c'est quelques jours avant le début de sa semaine. La mise à
  jour ne coûte souvent qu'une requête, et les saisies de l'équipe sont conservées.

Le pays d'un cinéma est celui de sa fiche (voir « Plusieurs pays dans un même classeur »).
- **Avance d'affichage** : une valeur générale (onglet **Général**), modifiable pour une région
  (onglet **Régions**) ou pour un cinéma (onglet **Cinémas**).

![Paramètres — régions](docs/images/7-parametres-regions.png)

**Vidéos du mur** (**Paramètres → Vidéos du mur**) :
- ajoutez, renommez (double-clic) ou retirez une vidéo ; les listes de l'onglet se mettent à jour
  immédiatement ;
- une vidéo **renommée** l'est aussi dans les règles par genre et pour les films déjà validés.

Les vidéos choisies pour un film sont partagées entre toutes les régions : un film validé en
France est déjà proposé avec la même vidéo en Allemagne.

## La routine de chaque semaine, en 5 étapes

### 1. Accueil

L'accueil est un tableau de bord :

- **En haut** : la **région** (cliquez sur son nom pour en changer ; ⚙ pour gérer les régions)
  et le **classeur** utilisé (**Changer** pour en choisir un autre).
- **La semaine à préparer** : celle qui suit la dernière feuille du classeur, avec les affiches
  des films de la semaine précédente et trois chiffres : les cinémas programmés la semaine
  dernière, le nombre de **requêtes** que la préparation va coûter (estimation) et les cinémas
  à compléter à la main ensuite.
- Le gros bouton **Préparer la semaine du …** lance la préparation. Si la feuille existe déjà,
  il devient **Mettre à jour la semaine du …** (voir « Classeur partagé » plus bas).
  **Autre semaine…** permet de choisir une autre date ; **Planning en cours** ouvre le planning.
- **Tout est prêt ?** : la liste de vérification. Chaque point en orange ou en rouge a son
  bouton pour le corriger : clé d'API manquante ou refusée, cinéma à relier, **salle Dolby à
  préciser**, accès au service **bloqué par le réseau** de l'entreprise (bouton **Que faire ?**),
  requêtes presque épuisées.
- **Semaines précédentes** : les dernières feuilles du classeur, avec leur état
  (**✓ Complète**, ou **● N cinéma(s) à compléter** quand des cinémas avec mur n'ont pas encore
  d'horaires). Cliquez sur une semaine pour ouvrir son planning.

![Accueil](docs/images/1-accueil.png)

En haut des écrans de préparation, une **frise d'étapes** montre où vous en êtes :
① Séances → ② Films → ③ Vérification → ④ Enregistrement.

### 2. Récupération des séances

Une barre de progression avance cinéma par cinéma.

- ✔ : les séances Dolby du cinéma ont été trouvées, avec la salle retenue.
- ✎ : cinéma en saisie manuelle. Ses lignes sont préparées et l'équipe complète les horaires.
- ⚠ : le service n'a pas répondu pour ce cinéma, il devra être complété à la main dans Excel.
  Les autres cinémas sont quand même traités.
- 🔗 : double-cliquez sur la ligne pour ouvrir le site du cinéma.

En bas de l'écran, l'application indique le nombre de **requêtes utilisées** et celles qui
**restent** cette semaine.

#### Économie de requêtes

- **Appels groupés** : tous les cinémas d'une région sont interrogés ensemble, et seules les
  séances Dolby sont demandées. Pour les 9 cinémas français, une semaine tient en environ
  4 requêtes.
- **Mémoire des séances** : pendant 30 minutes, les séances déjà récupérées sont réutilisées
  sans aucune requête, par exemple si vous revenez en arrière. Ensuite, et pendant 24 heures,
  l'application ne demande que **ce qui a changé** depuis (séances ajoutées, modifiées ou
  annulées), soit en général une seule requête.
- **Actualiser (sans cache)** : redemande tout. À utiliser si un cinéma a changé son programme
  et que l'application ne le voit pas.
- **Paramètres → Général → Vider le cache des séances** : oublie toutes les séances gardées.

Avec un forfait qui ne permet pas les appels groupés, l'application interroge les cinémas un
par un, ce qui demande beaucoup plus de requêtes.

![Récupération](docs/images/2-recuperation.png)

### 3. Films de la semaine

Pour chaque **nouveau film**, l'application affiche son affiche, ses genres et son résumé.
Elle propose une **vidéo du mur** et indique pourquoi (« proposé car genre Thriller »).

- Changez la vidéo dans la liste si besoin.
- Cochez **Ce film a une vidéo spécifique (Custom)** quand une vidéo a été faite pour ce film.
- Le **titre dans le classeur** est le titre international ; vous pouvez le corriger.

Les films déjà connus reprennent leur vidéo habituelle. Votre choix est mémorisé pour les
semaines suivantes.

![Films](docs/images/3-films.png)

### 4. Aperçu

La semaine s'affiche d'abord en **frise** : chaque cinéma sur une ligne, chaque jour en
colonne, chaque film coloré selon sa vidéo. C'est la façon la plus rapide de repérer un trou ou
une erreur. Pour corriger, passez au **Tableau détaillé** (bouton en haut à droite) : c'est la
feuille telle qu'elle sera écrite dans Excel.

Dans le tableau détaillé :

- **Double-cliquez** sur une case pour corriger un titre, une vidéo ou un horaire
  (écrivez `13:45`, ou `eod` pour « jusqu'à la fin de journée »).
- Les cases **orange** sont à vérifier. La liste de droite les reprend : cliquez sur une ligne
  pour aller au cinéma concerné, double-cliquez pour ouvrir son site.
- Les lignes en **gris** sont celles des cinémas en saisie manuelle : elles sont recopiées telles
  quelles et se complètent dans Excel.
- **Double-cliquez sur le nom d'un cinéma** pour ouvrir son site et vérifier les horaires.
- Modifier l'**avance d'affichage** recalcule tous les horaires des cinémas automatiques.
- **Planning en grand** ouvre la même semaine en plein écran, jour par jour, avec les affiches.
- Clic droit sur un cinéma (frise ou tableau) : **Modifier le lien…** de son site.

![Aperçu — frise](docs/images/4-apercu.png)

![Aperçu — tableau détaillé](docs/images/4b-apercu-tableau.png)

### 5. Enregistrement

Cliquez sur **Enregistrer dans le classeur**. La nouvelle feuille est ajoutée **en premier**,
et une petite notification le confirme en bas à droite.
Les feuilles des semaines précédentes ne sont jamais modifiées. Pour un grand classeur,
l'enregistrement prend quelques secondes.

- **Voir le planning** : la semaine en frise, avec export PDF.
- **Ouvrir le classeur** : pour vérifier ou envoyer le fichier.
- **Annuler la dernière écriture** : remet le classeur dans son état d'avant.

![Enregistrement](docs/images/5-enregistrement.png)

## Voir le planning de la semaine

L'écran **Planning** montre d'un coup d'œil ce que le mur d'images diffuse, cinéma par cinéma.
On y accède de trois façons :
- par la barre de gauche, **Planning** (ou **Ctrl + P**) ;
- depuis l'accueil, avec **Planning en cours**, ou en cliquant sur une **semaine précédente** ;
- après l'enregistrement, avec **Voir le planning** ;
- depuis l'aperçu, avant d'enregistrer, avec **Planning en grand**.

![Planning — journée](docs/images/8-planning-journee.png)

- **Films de la semaine**, en haut : une carte par film, avec son **affiche**, sa vidéo du mur,
  le nombre de cinémas qui le programment, l'année, la durée, les genres et un **court résumé**.
  **Cliquez sur une carte** pour ne montrer que ce film dans le planning, et recliquez pour tout
  revoir.
- **Chaque bloc est un film**, de la couleur de sa **vidéo du mur** (la légende est en bas), avec
  son titre. Un bloc qui s'estompe à droite dure jusqu'à la fin de journée (`eod`).
- **Survolez un bloc** pour voir le film, la vidéo, le jour, les horaires et le résumé du film.
- **Cliquez sur le nom d'un cinéma** (signe ↗) pour ouvrir son site et vérifier les horaires.
- **Vue Journée** : choisissez le jour avec les boutons (mer. 2, jeu. 3…). Elle s'ouvre sur
  aujourd'hui quand la semaine est en cours.
- **Vue Semaine** : une ligne par cinéma, une mini-frise par jour, pour repérer les trous et
  les jours chargés.
- **◀ ▶** : semaine précédente ou suivante du classeur.
- **Rechercher un cinéma ou un film** : ne garde que les cinémas concernés et met le film en
  évidence.
- **Chiffres clés** en haut :
  - cinémas programmés ;
  - films à l'affiche ;
  - cinémas encore **à compléter à la main** ;
  - **points à vérifier**.

  Les chiffres en orange demandent une action.
- Les **hachures grises** indiquent un cinéma en saisie manuelle dont les horaires sont encore à
  compléter dans Excel. Le **point orange** à côté d'un nom signale une remarque (survolez-le).
- **Exporter en PDF…** : un document A4 **en anglais**, pour les destinataires du classeur, à
  envoyer au programmateur ou à imprimer. Il contient :
  1. une page « films this week », avec les affiches, la vidéo du mur et un résumé ;
  2. la vue de la semaine ;
  3. une page par jour.
- **Ouvrir dans Excel** : ouvre le classeur pour compléter ou corriger.

![Planning — semaine](docs/images/9-planning-semaine.png)

## Les fiches des cinémas

L'écran **Cinémas** (barre de gauche) présente chaque cinéma de la région sous forme de fiche,
avec une pastille d'état : **Automatique**, **Saisie manuelle**, **À relier au service**,
**Salle Dolby à préciser** ou **Sans mur d'images**.

- Les filtres **Tous / À régler / Automatiques / Saisie manuelle** et la recherche aident à
  retrouver un cinéma. **À régler** regroupe ce qui demande une action.
- Sur chaque fiche : **Relier…** (trouver le cinéma dans le service des séances),
  **Salle Dolby…** (choisir la ou les salles qui remontent), **Site…** (modifier le lien),
  **Ouvrir** (ouvrir le site), **Passer en saisie manuelle / en automatique**, et la case
  **Mur d'images**.
- Les changements sont enregistrés tout de suite.
- Pour **ajouter, retirer, réordonner** des cinémas ou changer leur **section**, utilisez
  **Ajouter, ordonner, sections…**, qui ouvre **Paramètres → Cinémas**.

![Cinémas](docs/images/10-cinemas.png)

## Les films

L'écran **Films** liste **tous les films** :

- les films **validés** (✓), dont vous avez choisi la vidéo en préparant une semaine ;
- les films **repris du classeur** : ceux saisis à la main dans les feuilles, pour les cinémas
  en saisie manuelle par exemple.

Les plus récents viennent d'abord : une pastille indique « Semaine dernière », « Il y a 2
semaines »… Les filtres **Tous / 4 dernières semaines / Validés / Repris du classeur** et la
recherche aident à retrouver un film.

Changez la **vidéo du mur** d'un film dans sa liste : le choix vaut pour les prochaines semaines
(les feuilles déjà enregistrées ne changent pas). Pour un film repris du classeur, cette vidéo
sera proposée la prochaine fois qu'il est programmé.

**Fiche des films saisis à la main.** Un film tapé dans le classeur n'a ni affiche ni résumé.
L'application retrouve sa fiche d'après le **titre**, auprès du service des séances, même avec
une petite faute de frappe (« Sunrise in the Reaping » pour « Sunrise on the Reaping ») ; une
suite n'est jamais confondue avec le premier film (« Black Phone 2 » ≠ « The Black Phone »).

- Cela se fait tout seul, en arrière-plan, pour les films de l'accueil, du planning et des
  4 dernières semaines (écran Films).
- Chaque film n'est cherché **qu'une seule fois**, même s'il est introuvable : 1 requête par film,
  2 si le titre contient une faute.
- Pour les films plus anciens, utilisez **Chercher les affiches** en haut de l'écran Films
  (15 films à la fois ; le nombre de requêtes est indiqué sur le bouton).

![Films](docs/images/11-films.png)

## Apparence : thème sombre, taille du texte, prénom

Dans **Paramètres → Général** :

- **Apparence** : **Comme le système** (par défaut : l'application passe en sombre quand
  l'ordinateur est en mode sombre), **Clair** ou **Sombre**.
- **Taille du texte** : Petit, Normal, Grand ou Très grand.
- **Votre prénom** : l'accueil dit « Bonjour Marie » avec le prénom du **compte de
  l'ordinateur** (nom complet du compte Windows, macOS ou Linux). Si le compte n'a pas de nom
  complet, l'accueil dit simplement « Bonjour ». Corrigez le prénom ici s'il est mal deviné,
  ou effacez-le pour ne plus l'afficher. Il reste sur l'ordinateur et n'est envoyé nulle part.

## Les affiches ne s'affichent pas ?

Les affiches viennent des sites des cinémas ou de leurs hébergeurs d'images (Pathé, mk2, TMDB…),
pas du service des séances. Quand une affiche manque :

- l'écran **Films** explique pourquoi en haut de la page : réseau de l'entreprise qui filtre les
  sites d'images (avec la liste des sites à faire autoriser par le service informatique),
  certificat non reconnu, pas de connexion, ou site qui refuse de fournir l'image ;
- **film saisi à la main** dans le classeur : sa fiche, et donc son affiche, est retrouvée
  d'après le titre (voir « Les films » plus haut) ;
- le bouton **Chercher les affiches** retrouve la fiche des films saisis à la main et, pour un
  film validé, demande sa fiche anglaise au service des séances : son affiche vient souvent d'un
  autre site (jusqu'à 3 requêtes par film) ;
- lors de la préparation d'une semaine, si l'affiche du cinéma est refusée, l'application essaie
  automatiquement celle de la fiche anglaise.

Une page d'erreur n'est jamais gardée à la place d'une affiche : dès que l'accès est rétabli,
les affiches apparaissent.

## Langue : français ou anglais

- **L'interface** s'affiche en français ou en anglais : **Paramètres → Général → Langue de
  l'interface**. Le changement est immédiat. Par défaut, c'est la langue de l'ordinateur.
- **Le classeur Excel reste toujours en anglais** (jours, « eod », « Content »…), comme le **PDF
  à partager** : ils sont destinés à des personnes anglophones.
- **Les résumés des films** sont pris en anglais quand le film existe aussi aux États-Unis ou au
  Royaume-Uni, ce qui est le cas de la plupart des films. Sinon, ils sont dans la langue du pays
  du cinéma.

## Classeur partagé avec l'équipe

Le classeur peut être rempli par plusieurs personnes. L'application ne touche qu'à ce qu'elle
calcule.

- **Nouvelle semaine** : la feuille est créée en premier. Les cinémas automatiques sont
  remplis, et les cinémas en saisie manuelle sont préparés (films et vidéos, sans horaires).
- **Mettre à jour une semaine existante** : par exemple quand les cinémas ont ajouté des séances.
  - Seules les lignes des **cinémas automatiques** sont recalculées.
  - Tout ce que l'équipe a saisi pour les **cinémas en saisie manuelle** est **conservé tel
    quel** : horaires, notes, couleurs.
  - La feuille reste à sa place, avec le même nom.
- **Si quelqu'un enregistre le classeur pendant que vous préparez la semaine**, l'application
  ne l'écrase pas. Elle affiche « Quelqu'un a modifié le classeur pendant la préparation ».
  Cliquez sur **Réessayer** : la préparation est refaite à partir du fichier à jour, et les
  séances déjà récupérées sont réutilisées.
- **Conseil** : si le classeur est sur OneDrive, SharePoint ou Teams, lancez l'enregistrement à
  un moment où personne ne l'a ouvert. Excel en ligne ne prévient pas l'application qu'une autre
  personne est en train de modifier le fichier.

## Comment sont calculés les horaires du mur

Pour chaque cinéma et chaque jour, prenons une avance de 15 minutes :

| Séances Dolby | Plage du mur |
|---|---|
| 14:00 — Film A | 13:45 → 16:45 |
| 17:00 — Film B | 16:45 → 19:45 |
| 20:00 — Film A | 19:45 → eod |

Le mur montre un film **15 min avant sa séance**, jusqu'à **15 min avant la séance Dolby
suivante**. Pour la dernière séance, il le montre jusqu'à la fin de journée (`eod`). Deux séances
de suite du même film ne forment qu'une seule plage.

Les horaires sont toujours ceux du **fuseau horaire du cinéma** : heure de New York pour AMC
Empire 25, de Munich pour Kinopolis Mathäser, etc.

## En cas de problème

| Message | Que faire |
|---|---|
| « Le fichier est ouvert dans Excel » | Fermez le classeur dans Excel, puis cliquez sur **Réessayer**. |
| « Pas de connexion Internet » | Vérifiez le Wi-Fi, puis cliquez sur **Réessayer**. |
| « La connexion sécurisée au service des séances a été refusée : le certificat… » | Le réseau de l'entreprise s'interpose (proxy de sécurité). L'application utilise déjà les certificats de Windows ou du Mac : si le message persiste, essayez depuis un autre réseau, ou transmettez le rapport au support informatique en demandant d'autoriser `api.api-cinema.com`. |
| « L'accès au service des séances est bloqué par le filtre de sécurité de l'entreprise (Zscaler…) » | Ce n'est pas votre clé : le réseau de l'entreprise bloque le site. Demandez au support informatique d'autoriser `api.api-cinema.com` et `api-cinema.com`. En attendant, utilisez un autre réseau (domicile, partage de connexion). |
| « La clé d'API est refusée » | **Paramètres → Clé d'API** : collez à nouveau la clé, puis cliquez sur **Tester**. |
| « Le nombre de recherches autorisées cette semaine est atteint » | Le compteur repart lundi. Complétez la feuille à la main d'ici là. |
| Cinéma marqué *TO CHECK* | Complétez ses lignes à la main dans Excel. |
| « Quelqu'un a modifié le classeur pendant la préparation » | Rien n'a été écrit. Cliquez sur **Réessayer**. |
| « … séance(s) Dolby ignorée(s) en « Salle … » » | Normal si c'est une salle Dolby Vision ou Atmos. Si c'est en fait la salle Dolby Cinema (renommée par le cinéma), cochez-la avec **Salle Dolby…**. |
| « Plusieurs salles annoncent du Dolby » | **Paramètres → Cinémas → Salle Dolby…** : cochez seulement la salle Dolby Cinema. |
| Un cinéma reste en saisie manuelle | **Paramètres → Cinémas** : reliez-le au service (pays couverts seulement), ou laissez-le en saisie manuelle. |

**Sauvegardes** : avant chaque enregistrement, une copie du classeur est rangée dans le dossier
`Sauvegardes`, à côté du classeur.

**Support** : chaque message d'erreur propose **Copier le rapport pour le support**. Collez ce
rapport dans un e-mail.
