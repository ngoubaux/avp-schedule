# API des séances de cinéma en Allemagne
Les séances d’environ 1 400 cinémas allemands en JSON : autour d’un point, par ville, par film, en version originale (OmU, OV) ou doublée, avec liens de réservation, Länder et classification FSK.
Mis à jour le 28 novembre 2026·5 min de lecture
Sur cette page
- Ce que l’API couvre en Allemagne

- 1.Obtenir une clé d’API

- 2.Cinémas et séances autour d’un point

- 3.Version originale, sous-titres et doublage

- 4.Toutes les séances d’un film

- 5.La semaine d’un cinéma

- 6.Codes postaux et Länder

- 7.Genres et classification d’âge

- 8.Gros volumes

- Questions fréquentes
En Allemagne, les séances sont éparpillées entre le site et la billetterie de chaque cinéma, du multiplexe CineStar ou CinemaxX au Programmkino d’une salle, et aucun n’offre d’API ouverte. API Cinéma réunit les séances des cinémas allemands dans une seule API JSON, au même format pour tous les cinémas.

Ce guide montre comment récupérer les séances allemandes : autour d’un point, par ville, par film, en version originale, et par cinéma.

## Ce que l’API couvre en Allemagne

- Environ 1 400 cinémas dans les 16 Länder : multiplexes (CineStar, CinemaxX, UCI, Cineplex, Kinopolis…) et cinémas indépendants, Programmkinos et cinémas art et essai compris.

- Chaque séance avec son heure locale, son format (`2D`, `3D`, `IMAX`, `4DX`, `DOLBY`), sa version et un lien de réservation.

- Chaque film avec un titre allemand propre, sa durée, son synopsis, ses genres et son affiche, rapproché de TMDB (`tmdbId`), et sa classification FSK (`certification` : `0`, `6`, `12`, `16`, `18`).

- Chaque cinéma avec son adresse, son Land (`region` : `BW`, `BY`, `BE`, `BB`, `HB`, `HH`, `HE`, `MV`, `NI`, `NW`, `RP`, `SL`, `SN`, `ST`, `SH`, `TH`), son code postal à 5 chiffres, ses coordonnées et son fuseau (`Europe/Berlin`).

Les programmes sont relus tous les quelques jours, et tous les cinémas le mercredi, avant le début de la semaine de cinéma allemande le jeudi.

## 1Obtenir une clé d’API

Créez un compte gratuit, confirmez votre adresse e-mail, puis créez une clé depuis le tableau de bord. L’offre gratuite donne 100 requêtes par semaine pour les essais et les projets non commerciaux ; les forfaits payants commencent à 19 € par mois.

Envoyez la clé dans l’en-tête `Authorization`, depuis votre serveur uniquement :

TerminalCopier
```
curl "https://api.api-cinema.com/v1/cinemas?country=DE&city=Hamburg" -H "Authorization: Bearer ac_live_…"
```

## 2Cinémas et séances autour d’un point

`near` prend une latitude et une longitude, `radius_km` un rayon en kilomètres (10 par défaut). Les cinémas à moins de 2 km d’Alexanderplatz à Berlin, du plus proche au plus loin :

TerminalCopier
```
curl "https://api.api-cinema.com/v1/cinemas?country=DE&near=52.5219,13.4132&radius_km=2" -H "Authorization: Bearer ac_live_…"
```

JSONCopier
```
{
 "data": [
 { "id": "fs_a0332", "slug": "cinestar-berlin-cubix-am-alexanderplatz", "name": "CineStar Berlin - Cubix am Alexanderplatz", "address": "Rathausstrasse 1", "city": "Berlin", "region": "BE", "postalCode": "10178", "timezone": "Europe/Berlin", "distanceKm": 0.47 },
 { "id": "fs_a1489", "slug": "babylon-mitte-berlin", "name": "Babylon (Mitte)", "address": "Rosa-Luxemburg-Strasse 30", "city": "Berlin", "region": "BE", "postalCode": "10178", "timezone": "Europe/Berlin", "distanceKm": 0.47 }
 ],
 "meta": { "limit": 50, "offset": 0, "total": 9 }
}
```

Les mêmes paramètres sur `/v1/showtimes` répondent à « qu’est-ce qui passe près de moi ». Munich, 5 km autour de Marienplatz :

TerminalCopier
```
curl "https://api.api-cinema.com/v1/showtimes?country=DE&near=48.1374,11.5755&radius_km=5&limit=200" -H "Authorization: Bearer ac_live_…"
```

`city` est une correspondance exacte sur le nom de la commune (`city=München`, `city=Köln`), avec son orthographe allemande.

## 3Version originale, sous-titres et doublage

La plupart des séances allemandes sont doublées en allemand. Le champ `version` les distingue :

- `DUB` : version doublée en allemand (Synchronfassung), la plus courante.

- `VOST` : version originale sous-titrée en allemand (OmU).

- `VO` : version originale sans sous-titres (OV), films en langue allemande compris.

`audioLanguage` donne la langue parlée (`de` pour un doublage ou un film allemand, `en` pour une VO anglaise, `fr`, `ja`…) et `subtitleLanguage` celle des sous-titres (`de` pour l’OmU). Uniquement les VO anglaises : `audio_language=en`.

Pour ne garder que les séances en version originale, filtrez sur `version`. Ce soir en OmU à moins de 5 km d’Alexanderplatz :

TerminalCopier
```
curl "https://api.api-cinema.com/v1/showtimes?country=DE&near=52.5219,13.4132&radius_km=5&version=VOST&from=2026-12-01T18:00&include=movie,cinema" -H "Authorization: Bearer ac_live_…"
```

## 4Toutes les séances d’un film

Trouvez le film parmi ceux à l’affiche en Allemagne, puis filtrez par identifiant TMDB pour l’avoir dans tous les cinémas, quel que soit le titre publié par chacun :

TerminalCopier
```
curl "https://api.api-cinema.com/v1/movies?q=odyssey&playing=true&country=DE" -H "Authorization: Bearer ac_live_…"
curl "https://api.api-cinema.com/v1/showtimes?country=DE&tmdb_id=1368337&near=53.5511,9.9937&radius_km=10" -H "Authorization: Bearer ac_live_…"
```

Les films allemands ont leurs propres lignes (un `id` par pays), avec le titre et le synopsis allemands ; le `tmdbId` est le même dans tous les pays.

## 5La semaine d’un cinéma

Trouvez le cinéma par son nom, puis lisez ses séances de la semaine. Le chemin accepte l’`id` du cinéma ou son `slug` :

TerminalCopier
```
curl "https://api.api-cinema.com/v1/cinemas?country=DE&q=liederhalle" -H "Authorization: Bearer ac_live_…"
curl "https://api.api-cinema.com/v1/cinemas/fs_a0297/showtimes?from=2026-12-03&to=2026-12-09&include=movie" -H "Authorization: Bearer ac_live_…"
```

`include=movie` n’embarque que le film : le cinéma est le même sur chaque ligne, le laisser de côté allège la réponse.

## 6Codes postaux et Länder

`zip_code` garde les cinémas dont le code postal commence par les chiffres donnés : `zip_code=10178` pour un code postal, `zip_code=10` pour le centre de Berlin, `zip_code=8` pour l’essentiel de la Bavière. Le champ `region` contient le code du Land, pratique pour regrouper une liste nationale :

TerminalCopier
```
curl "https://api.api-cinema.com/v1/cinemas?country=DE&zip_code=20" -H "Authorization: Bearer ac_live_…"
```

## 7Genres et classification d’âge

Le filtre `genre` (forfait Pro et au-dessus) accepte les noms TMDB en allemand, en anglais ou en français : `genre=Komödie` et `genre=Comédie` trouvent les mêmes films. `max_age` lit la classification FSK : `max_age=6` garde les films classés FSK 0 et FSK 6.

TerminalCopier
```
curl "https://api.api-cinema.com/v1/showtimes?country=DE&city=Köln&genre=Animation&max_age=6" -H "Authorization: Bearer ac_live_…"
```

## 8Gros volumes

Les listes sont paginées avec `limit` (jusqu’à 1 000 séances ; le maximum dépend de votre forfait, `meta.limit` donne la taille appliquée) et `offset`, ou `cursor` pour parcourir tout un résultat. Pour copier les données dans votre propre base, synchronisez en incrémental avec `updated_since` (forfait Pro et au-dessus). La documentation détaille les deux, ainsi que les limites de débit.

## Questions fréquentes

Les prix des billets sont-ils inclus ?
Non : l’API donne les séances et un lien de réservation par séance, où le prix s’affiche.

Les données sont-elles à jour ?
Les programmes sont relus tous les quelques jours, et tous les cinémas le mercredi, avant le début de la nouvelle semaine le jeudi. Les séances retirées sont signalées (`removedAt`) dans les synchronisations incrémentales.

Que signifie `version` pour une séance allemande ?
`DUB` est la version doublée en allemand, `VOST` la version originale sous-titrée en allemand (OmU), `VO` la version originale (OV). `UNKNOWN` veut dire que le cinéma ne le précise pas.

Les cinémas en plein air sont-ils inclus ?
Oui, quand ils publient un programme : les cinémas en plein air et les drive-in apparaissent en saison.

Puis-je l’utiliser dans une application commerciale ?
L’offre gratuite est réservée aux essais et aux projets non commerciaux ; un site ou une application qui génère des revenus ou sert une entreprise demande un forfait payant, à partir de 19 € par mois.

Essayez avec votre propre clé
L’offre gratuite inclut 100 requêtes par semaine, sans carte bancaire, pour les tests et les projets non commerciaux. Tous les exemples de cette page fonctionnent avec.
Créer un compte gratuitLire la documentation

Sur cette page

- Ce que l’API couvre en Allemagne

- 1.Obtenir une clé d’API

- 2.Cinémas et séances autour d’un point

- 3.Version originale, sous-titres et doublage

- 4.Toutes les séances d’un film

- 5.La semaine d’un cinéma

- 6.Codes postaux et Länder

- 7.Genres et classification d’âge

- 8.Gros volumes

- Questions fréquentes
Clé API gratuite
100 requêtes par semaine, sans carte. Tous les exemples ici tournent avec.
Créer un compte gratuit
