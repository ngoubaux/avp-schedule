# Guide d'utilisation — AVP Schedule

AVP Schedule prépare chaque semaine la feuille Excel envoyée au programmateur du
**mur d'images** des salles Dolby Cinema. L'application :

- récupère les séances **Dolby Cinema** de chaque cinéma ;
- calcule les horaires d'affichage du mur ;
- propose la vidéo adaptée à chaque film.

Il ne vous reste qu'à vérifier, puis à enregistrer.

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

1. Cliquez sur **Choisir un autre fichier…** et sélectionnez le classeur de votre région
   (ex. `AVP_Schedule_France.xlsx`). L'application y reprend automatiquement :
   - la liste des cinémas ;
   - la vidéo déjà utilisée pour chaque film.
2. La fenêtre **Paramètres** s'ouvre :
   - **Clé d'API** : collez la clé créée sur api-cinema.com, puis cliquez sur **Tester**.
   - **Cinémas** : pour chaque cinéma marqué *⚠ non relié*, sélectionnez-le, cliquez sur
     **Relier au service…**, cherchez-le par son nom ou sa ville, puis choisissez-le dans la liste.
     Décochez **Mur d'images** pour un cinéma sans mur (« NO AVP »).
   - **Général** : réglez l'**avance d'affichage**, c'est-à-dire le nombre de minutes pendant
     lesquelles le mur montre le film avant la séance.
3. Cliquez sur **Enregistrer**.

![Paramètres — cinémas](docs/images/6-parametres-cinemas.png)

## Plusieurs régions ou pays

Chaque **région** a son propre **classeur Excel** et sa propre **liste de cinémas**. Cette liste
est reprise chaque semaine, dans le même ordre.

- **Changer de région** : en haut de l'accueil, choisissez la région dans la liste **Région**.
  L'application affiche alors son classeur et ses dernières semaines.
- **Ajouter une région** :
  1. Ouvrez **Gérer les régions…** (ou **Paramètres → Régions**), puis cliquez sur
     **Ajouter une région…**.
  2. Donnez-lui un nom ; il sera écrit en haut de chaque feuille.
  3. Choisissez son pays : France, Allemagne, Royaume-Uni, États-Unis ou Australie.
  4. Choisissez son classeur. Les cinémas de sa dernière feuille sont repris automatiquement ;
     il ne reste qu'à les relier au service (onglet **Cinémas**).
- **Modifier la liste des cinémas d'une région** : **Paramètres → Cinémas**, choisissez la région
  en haut de l'onglet, puis ajoutez, retirez ou réordonnez les cinémas.
- **Avance d'affichage** : une valeur générale (onglet **Général**), modifiable pour une région
  (onglet **Régions**) ou pour un cinéma (onglet **Cinémas**).

![Paramètres — régions](docs/images/7-parametres-regions.png)

Les vidéos choisies pour un film sont partagées entre toutes les régions : un film validé en
France est déjà proposé avec la même vidéo en Allemagne.

## La routine du mercredi, en 5 étapes

### 1. Accueil

Vérifiez la **région** en haut de l'écran. L'application propose la semaine qui suit la
dernière feuille du classeur de cette région. Cliquez sur **Créer la semaine…**.

![Accueil](docs/images/1-accueil.png)

### 2. Récupération des séances

Une barre de progression avance cinéma par cinéma.

- ✔ : les séances Dolby du cinéma ont été trouvées.
- ⚠ : le cinéma devra être complété à la main dans Excel. Les autres cinémas sont quand même traités.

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

La feuille s'affiche telle qu'elle sera écrite.

- **Double-cliquez** sur une case pour corriger un titre, une vidéo ou un horaire
  (écrivez `13:45`, ou `eod` pour « jusqu'à la fin de journée »).
- Les cases **orange** sont à vérifier. La liste de droite les reprend : cliquez sur une ligne
  pour aller au cinéma concerné.
- Modifier l'**avance d'affichage** recalcule tous les horaires.

![Aperçu](docs/images/4-apercu.png)

### 5. Enregistrement

Cliquez sur **Enregistrer dans le classeur**. La nouvelle feuille est ajoutée **en premier**.
Les feuilles des semaines précédentes ne sont jamais modifiées.

- **Ouvrir le classeur** : pour vérifier ou envoyer le fichier.
- **Annuler la dernière écriture** : remet le classeur dans son état d'avant.

![Enregistrement](docs/images/5-enregistrement.png)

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

## En cas de problème

| Message | Que faire |
|---|---|
| « Le fichier est ouvert dans Excel » | Fermez le classeur dans Excel, puis cliquez sur **Réessayer**. |
| « Pas de connexion Internet » | Vérifiez le Wi-Fi, puis cliquez sur **Réessayer**. |
| « La clé d'API est refusée » | **Paramètres → Clé d'API** : collez à nouveau la clé, puis cliquez sur **Tester**. |
| « Le nombre de recherches autorisées cette semaine est atteint » | Le compteur repart lundi. Complétez la feuille à la main d'ici là. |
| Cinéma marqué *TO CHECK* | Complétez ses lignes à la main dans Excel. |

**Sauvegardes** : avant chaque enregistrement, une copie du classeur est rangée dans le dossier
`Sauvegardes`, à côté du classeur.

**Support** : chaque message d'erreur propose **Copier le rapport pour le support**. Collez ce
rapport dans un e-mail.
