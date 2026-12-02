# API des séances de cinéma au Royaume-Uni
Les séances des cinémas britanniques en JSON : autour d’un point, par code postal (SW1A, EH, BT…), par film, avec liens de réservation, nations et classification BBFC. Exemples curl.
Mis à jour le 28 novembre 2026·4 min de lecture
Sur cette page
- Ce que couvre l’API au Royaume-Uni

- 1.Obtenir une clé d’API

- 2.Cinémas et séances autour d’un point

- 3.Codes postaux et nations

- 4.Toutes les séances d’un film

- 5.La semaine d’un cinéma

- 6.Versions, sous-titres et accessibilité

- 7.Gros volumes

- Questions fréquentes
Au Royaume-Uni, les séances sont éparpillées entre le site et la billetterie de chaque cinéma, du multiplexe Vue ou Picturehouse au cinéma associatif d’une salle, et aucun n’offre d’API ouverte. API Cinéma réunit les séances des cinémas britanniques dans une seule API JSON, au même format pour tous les cinémas.

Ce guide montre comment récupérer les séances britanniques : autour d’un point, par code postal, par film et par cinéma.

## Ce que couvre l’API au Royaume-Uni

- Environ 840 cinémas en Angleterre, en Écosse, au pays de Galles et en Irlande du Nord (et dans les îles Anglo-Normandes) : multiplexes (Vue, Cineworld, Odeon, Everyman, Picturehouse, Showcase…), cinémas indépendants et centres d’art compris.

- Chaque séance avec son heure locale et un lien vers la billetterie du cinéma.

- Chaque film avec titre, durée, synopsis, genres et affiche, rapproché de TMDB (`tmdbId`), et sa classification BBFC (`certification` : `U`, `PG`, `12A`, `15`, `18`).

- Chaque cinéma avec son adresse, sa nation (`region` : `ENG`, `SCT`, `WLS`, `NIR` ; `JE`, `GG` ou `IM` pour les dépendances de la Couronne), son code postal tel qu’écrit (`SW1A 1AA`), ses coordonnées et son fuseau (`Europe/London`).

## 1Obtenir une clé d’API

Créez un compte gratuit, confirmez votre adresse e-mail, puis créez une clé depuis le tableau de bord. Le forfait gratuit donne 100 requêtes par semaine pour les essais et les projets non commerciaux ; les forfaits payants commencent à 19 € par mois.

Envoyez la clé dans l’en-tête `Authorization`, depuis votre serveur uniquement :

TerminalCopier
```
curl "https://api.api-cinema.com/v1/cinemas?country=GB&city=Manchester" -H "Authorization: Bearer ac_live_…"
```

## 2Cinémas et séances autour d’un point

`near` prend une latitude et une longitude, `radius_km` un rayon en kilomètres (10 par défaut). Les cinémas à moins de 2 km de Leicester Square à Londres, les plus proches d’abord :

TerminalCopier
```
curl "https://api.api-cinema.com/v1/cinemas?country=GB&near=51.5103,-0.1301&radius_km=2" -H "Authorization: Bearer ac_live_…"
```

JSONCopier
```
{
 "data": [
 { "id": "fk_curzon-soho", "slug": "curzon-soho", "name": "Curzon Soho", "address": "99 Shaftesbury Avenue", "city": "London", "region": "ENG", "postalCode": "W1D 5DY", "timezone": "Europe/London", "distanceKm": 0.28 },
 { "id": "fk_bfi-london-southbank", "slug": "bfi-london-southbank", "name": "BFI London Southbank", "address": "South Bank", "city": "London", "region": "ENG", "postalCode": "SE1 8XT", "timezone": "Europe/London", "distanceKm": 1.1 }
 ],
 "meta": { "limit": 50, "offset": 0 }
}
```

Les mêmes paramètres sur `/v1/showtimes` répondent à « qu’est-ce qui passe près de chez moi ». Édimbourg, 3 km autour du centre :

TerminalCopier
```
curl "https://api.api-cinema.com/v1/showtimes?country=GB&near=55.9533,-3.1883&radius_km=3&limit=200" -H "Authorization: Bearer ac_live_…"
```

## 3Codes postaux et nations

`zip_code` garde les cinémas dont le code postal commence par la valeur donnée, sans distinction de casse, avec ou sans espace : un code complet (`SW1A 1AA`), un district (`W1D`, `M1`) ou une zone (`EH` pour Édimbourg, `BT` pour l’Irlande du Nord). Plusieurs valeurs séparées par des virgules : l’une ou l’autre (forfait Pro et au-dessus) :

TerminalCopier
```
curl "https://api.api-cinema.com/v1/cinemas?country=GB&zip_code=W1D" -H "Authorization: Bearer ac_live_…"
```

Le champ `region` contient la nation, pratique pour regrouper une liste nationale ou ne garder que l’Écosse.

## 4Toutes les séances d’un film

Cherchez le film parmi ceux à l’affiche au Royaume-Uni, puis filtrez par identifiant TMDB pour l’obtenir dans tous les cinémas, quel que soit le titre publié par chacun :

TerminalCopier
```
curl "https://api.api-cinema.com/v1/movies?q=odyssey&playing=true&country=GB" -H "Authorization: Bearer ac_live_…"
curl "https://api.api-cinema.com/v1/showtimes?country=GB&tmdb_id=1368337&near=53.4808,-2.2426&radius_km=10" -H "Authorization: Bearer ac_live_…"
```

Les films britanniques ont leurs propres lignes (un `id` par pays) ; le `tmdbId` est le même dans tous les pays.

## 5La semaine d’un cinéma

Cherchez le cinéma par son nom, puis lisez ses séances de la semaine. Le chemin accepte l’`id` ou le `slug` du cinéma :

TerminalCopier
```
curl "https://api.api-cinema.com/v1/cinemas?country=GB&q=curzon" -H "Authorization: Bearer ac_live_…"
curl "https://api.api-cinema.com/v1/cinemas/fk_curzon-soho/showtimes?from=2026-12-04&to=2026-12-10&include=movie" -H "Authorization: Bearer ac_live_…"
```

## 6Versions, sous-titres et accessibilité

Les séances britanniques sont en version originale (`version` : `VO`). Les séances sous-titrées, souvent pour les sourds et malentendants, sont en `VOST` avec `subtitleLanguage` `en`, et portent `hard_of_hearing_subtitles` dans `accessibility` quand le cinéma le précise ; les séances en audiodescription portent `audio_description` (forfait Pro et au-dessus, bêta).

## 7Gros volumes

Les listes se paginent avec `limit` (jusqu’à 1 000 séances ; le maximum dépend de votre forfait, `meta.limit` donne la taille appliquée) et `offset`, ou `cursor` pour parcourir tout un résultat. Pour garder une copie dans votre base, synchronisez par différence avec `updated_since` (forfait Pro et au-dessus). La documentation décrit les deux, ainsi que les limites de débit.

## Questions fréquentes

Les prix des places sont-ils inclus ?
Non : l’API donne les séances et, pour chacune, un lien de réservation où le prix est affiché.

Les données sont-elles à jour ?
Les programmes sont relus chaque jour pour la plupart des circuits et tous les quelques jours pour les autres. Les séances retirées sont signalées (`removedAt`) dans les synchronisations par différence.

L’Irlande est-elle couverte ?
L’Irlande du Nord oui (`region` `NIR`, codes postaux `BT…`). La République d’Irlande ne l’est pas encore.

Puis-je l’utiliser dans une appli commerciale ?
Le forfait gratuit sert aux essais et aux projets non commerciaux ; un site ou une appli qui génère du revenu ou sert une entreprise demande un forfait payant, à partir de 19 € par mois.

Essayez avec votre propre clé
L’offre gratuite inclut 100 requêtes par semaine, sans carte bancaire, pour les tests et les projets non commerciaux. Tous les exemples de cette page fonctionnent avec.
Créer un compte gratuitLire la documentation

Sur cette page

- Ce que couvre l’API au Royaume-Uni

- 1.Obtenir une clé d’API

- 2.Cinémas et séances autour d’un point

- 3.Codes postaux et nations

- 4.Toutes les séances d’un film

- 5.La semaine d’un cinéma

- 6.Versions, sous-titres et accessibilité

- 7.Gros volumes

- Questions fréquentes
Clé API gratuite
100 requêtes par semaine, sans carte. Tous les exemples ici tournent avec.
Créer un compte gratuit
