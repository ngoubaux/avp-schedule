# API des séances Pathé et UGC
Les séances de tous les cinémas Pathé et UGC de France en JSON : versions, séances IMAX, 4DX et Dolby, salles et liens de réservation, au même format que les autres cinémas.
Mis à jour le 26 octobre 2026·3 min de lecture
Sur cette page
- Ce qui est couvert

- 1.Obtenir une clé

- 2.Trouver les cinémas

- 3.Le programme d’un cinéma

- 4.4DX, IMAX et VO

- 5.Un film dans tous les Pathé et UGC d’une ville

- 6.Au-delà des réseaux

- Questions fréquentes
Pathé et UGC exploitent les plus grands multiplexes de France, et aucun des deux ne propose d’API publique pour ses séances. API Cinéma, un service indépendant sans lien avec ces réseaux, renvoie le programme de chaque cinéma Pathé et UGC en JSON, au même format que les autres cinémas français, de CGR et Kinepolis à la salle art et essai du quartier.

## Ce qui est couvert

- Tous les cinémas Pathé de France (environ 75) et tous les cinémas UGC (environ 45), de Paris à Lyon, Marseille, Bordeaux ou Lille.

- Chaque séance avec son heure locale, sa version (`VF`, `VO`, `VOST`), la salle et le lien de réservation vers le site du réseau.

- Les formats premium : les séances `IMAX`, `4DX`, `3D` et `DOLBY` (Dolby Cinema) sont signalées dans `format`.

- Chaque film rapproché de TMDB : une séance Pathé et une séance UGC du même film partagent le même `tmdbId`.

Les cinémas des réseaux sont relus chaque jour.

## 1Obtenir une clé

Créez un compte gratuit et créez une clé depuis le tableau de bord. L’offre gratuite donne 100 requêtes par semaine pour les tests et les projets non commerciaux ; les offres payantes commencent à 19 € par mois.

## 2Trouver les cinémas

Cherchez par nom : `q` reconnaît une partie du nom du cinéma.

TerminalCopier
```
curl "https://api.api-cinema.com/v1/cinemas?country=FR&q=pathe&limit=100" -H "Authorization: Bearer ac_live_…"
curl "https://api.api-cinema.com/v1/cinemas?country=FR&q=ugc&city=Lyon" -H "Authorization: Bearer ac_live_…"
```

JSONCopier
```
{
 "data": [
 { "id": "…", "slug": "ugc-cine-cite-confluence-lyon", "name": "Ugc Cine Cite Confluence", "city": "Lyon", "screens": 14 },
 { "id": "…", "slug": "ugc-cine-cite-part-dieu-lyon", "name": "Ugc Cine Cite Part-Dieu", "city": "Lyon", "screens": 18 }
 ],
 "meta": { "limit": 50, "offset": 0, "total": 3 }
}
```

Gardez l’`id` ou le `slug` : les deux fonctionnent dans les chemins ci-dessous.

## 3Le programme d’un cinéma

Les séances du jour au Pathé Bellecour, à Lyon :

TerminalCopier
```
curl "https://api.api-cinema.com/v1/cinemas/pathe-bellecour-lyon/showtimes?include=movie" -H "Authorization: Bearer ac_live_…"
```

JSONCopier
```
{
 "startsAt": "2026-10-28T20:00:00",
 "version": "VOST",
 "format": "4DX",
 "room": "Salle 4DX",
 "bookingUrl": "https://www.pathe.fr/…",
 "movie": { "title": "L'Odyssée", "durationMin": 172, "tmdbId": 1368337 }
}
```

Ajoutez `from` et `to` pour toute la semaine (`from=2026-10-28&to=2026-11-03`). `startsAt` est l’heure locale en France : affichez-la telle quelle.

## 44DX, IMAX et VO

Le filtre `version` s’applique côté API ; le format est dans chaque séance, filtrez-le dans votre code. Toutes les séances 4DX en VOST au Pathé Bellecour cette semaine (pour l’IMAX, prenez un cinéma équipé, comme le Pathé Atlantis près de Nantes) :

JavaScriptCopier
```
const res = await fetch('https://api.api-cinema.com/v1/cinemas/pathe-bellecour-lyon/showtimes?version=VOST&from=2026-10-28&to=2026-11-03&include=movie', {
 headers: { Authorization: `Bearer ${process.env.API_CINEMA_KEY}` },
})
const { data } = await res.json()
for (const s of data.filter(s => s.format === '4DX'))
 console.log(s.startsAt.replace('T', ' ').slice(0, 16), s.movie.title, s.room)
```

## 5Un film dans tous les Pathé et UGC d’une ville

Filtrez les séances par ville et par film, puis gardez les réseaux voulus d’après le nom du cinéma :

TerminalCopier
```
curl "https://api.api-cinema.com/v1/showtimes?country=FR&city=Paris&tmdb_id=1368337&limit=500" -H "Authorization: Bearer ac_live_…"
```

`city=Paris` couvre les vingt arrondissements. Pour la proche banlieue aussi, cherchez autour d’un point avec `near` et `radius_km`, comme dans le guide France.

## 6Au-delà des réseaux

Les mêmes appels fonctionnent pour les quelque 2 000 autres cinémas français : CGR, Kinepolis, Mégarama, Cinéville et les salles indépendantes arrivent au même format. Une application construite sur Pathé et UGC couvre tout le pays sans seconde intégration.

## Questions fréquentes

API Cinéma est-elle une API officielle de Pathé ou d’UGC ?
Non. API Cinéma est indépendante et sans lien avec Pathé ni UGC ; les liens de réservation mènent aux sites des réseaux.

Les cinémas encore nommés Gaumont sont-ils inclus ?
Oui, ils font partie du réseau Pathé et apparaissent sous le nom qu’ils publient.

Les prix ou les cartes (UGC Illimité, abonnements Pathé) sont-ils couverts ?
Non : l’API porte sur les cinémas, les films et les séances. Les prix sont affichés sur la page de réservation.

Quelle est la fraîcheur des données ?
Les cinémas des réseaux sont relus chaque jour : une nouvelle séance apparaît en général dans la journée qui suit sa publication.

Essayez avec votre propre clé
L’offre gratuite inclut 100 requêtes par semaine, sans carte bancaire, pour les tests et les projets non commerciaux. Tous les exemples de cette page fonctionnent avec.
Créer un compte gratuitLire la documentation

Sur cette page

- Ce qui est couvert

- 1.Obtenir une clé

- 2.Trouver les cinémas

- 3.Le programme d’un cinéma

- 4.4DX, IMAX et VO

- 5.Un film dans tous les Pathé et UGC d’une ville

- 6.Au-delà des réseaux

- Questions fréquentes
Clé API gratuite
100 requêtes par semaine, sans carte. Tous les exemples ici tournent avec.
Créer un compte gratuit
