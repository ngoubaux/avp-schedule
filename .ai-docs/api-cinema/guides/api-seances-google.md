# API des séances Google : les horaires de cinéma en JSON
Google affiche les séances dans ses résultats mais n’a pas d’API pour les récupérer. Comment obtenir les mêmes données, cinémas, films et horaires, en JSON pour la France et les États-Unis.
Mis à jour le 14 novembre 2026·4 min de lecture
Sur cette page
- Existe-t-il une API Google des séances de cinéma ?

- Ce que vous obtenez

- 1.Obtenir une clé

- 2.Les films à l’affiche autour d’un point

- 3.Regrouper par film, comme Google

- 4.Les cinémas près de moi

- 5.Un film, tous les cinémas

- Heures et fuseaux

- Questions fréquentes
Tapez « cinéma près de moi » sur Google et vous obtenez un joli bloc de films, de salles et d’horaires. Naturellement, les développeurs cherchent l’API des séances Google (« Google showtimes API ») derrière. Il n’y en a pas : Google ne publie pas ses séances sous forme d’API.

API Cinéma donne le même type de données, cinémas, films et horaires, sous forme d’une API JSON documentée pour la France, les États-Unis et l’Australie. Ce guide montre ce qui existe côté Google, puis comment reconstruire le bloc « séances près de moi ».

## Existe-t-il une API Google des séances de cinéma ?

Non, et aucun des contournements habituels n’en donne une :

- La recherche Google n’a pas d’API pour son bloc de séances. L’API Custom Search JSON renvoie des résultats web, pas les films, les salles et les horaires affichés au-dessus.

- Google Maps et Places connaissent les cinémas comme des lieux, avec une adresse, des horaires d’ouverture et des avis, mais pas ce qu’ils projettent.

- Extraire la page de résultats est contraire aux conditions de Google, casse à chaque changement de mise en page et se fait bloquer rapidement.

- Les API « Google showtimes results » vendues par les services d’extraction de résultats lisent cette même page à votre place : vous payez à la recherche, une recherche couvre un lieu et un jour, et les champs suivent ce que Google affiche ce jour-là.

Une API des séances conçue pour cela donne ce que le bloc Google montre, plus ce qu’il cache : des identifiants stables, des coordonnées, les formats, les liens de réservation, et tous les cinémas autour d’un point en un seul appel.

## Ce que vous obtenez

- Plus de 5 000 cinémas : environ 2 000 en France, environ 3 000 aux États-Unis (AMC, Regal, Cinemark, Alamo Drafthouse et indépendants) et environ 120 en Australie (Hoyts, Event Cinemas, Palace).

- Chaque séance avec son heure locale, son format (`2D`, `3D`, `IMAX`, `4DX`, `DOLBY`), sa version (`VF`, `VO`, `VOST`) et un lien de réservation.

- Chaque film avec titre, durée, synopsis, genres et affiche, rapproché de TMDB.

- Chaque cinéma avec son adresse, ses coordonnées et son fuseau horaire.

## 1Obtenir une clé

Créez un compte gratuit et créez une clé depuis le tableau de bord. L’offre gratuite donne 100 requêtes par semaine pour les tests et les projets non commerciaux ; les offres payantes commencent à 19 € par mois.

## 2Les films à l’affiche autour d’un point

Le bloc de Google part de la position de l’utilisateur. Faites de même avec `near` (latitude, longitude) et `radius_km` :

TerminalCopier
```
curl "https://api.api-cinema.com/v1/showtimes?near=48.8584,2.3470&radius_km=5&limit=500" -H "Authorization: Bearer ac_live_…"
```

Sans date, la recherche part de maintenant dans le fuseau de chaque cinéma. Chaque séance embarque son film et son cinéma :

JSONCopier
```
{
 "startsAt": "2026-10-28T20:15:00",
 "format": "DOLBY",
 "version": "VOST",
 "bookingUrl": "https://…",
 "movie": { "title": "L'Odyssée", "durationMin": 172, "tmdbId": 1368337, "posterUrl": "…" },
 "cinema": { "name": "Pathe Beaugrenelle", "city": "Paris 15e Arrondissement", "distanceKm": 4.83 }
}
```

## 3Regrouper par film, comme Google

Google affiche une carte par film avec ses cinémas et ses horaires. Regroupez les séances par `tmdbId` :

JavaScriptCopier
```
const res = await fetch('https://api.api-cinema.com/v1/showtimes?near=48.8584,2.3470&radius_km=5&limit=500', {
 headers: { Authorization: `Bearer ${process.env.API_CINEMA_KEY}` },
})
const { data } = await res.json()

const films = new Map()
for (const s of data) {
 const key = s.movie.tmdbId ?? s.movie.id
 if (!films.has(key))
 films.set(key, { movie: s.movie, cinemas: new Map() })
 const cinemas = films.get(key).cinemas
 if (!cinemas.has(s.cinema.name))
 cinemas.set(s.cinema.name, [])
 cinemas.get(s.cinema.name).push(`${s.startsAt.slice(11, 16)} ${s.version}`)
}

for (const { movie, cinemas } of films.values()) {
 console.log(movie.title)
 for (const [name, times] of cinemas)
 console.log(` ${name} : ${times.join(', ')}`)
}
```

Une page contient au plus la taille de page de votre forfait (`meta.limit` donne la taille appliquée) : quand `meta.total` dépasse ce que vous avez reçu, demandez la page suivante avec `offset`.

Regroupez par `tmdbId` plutôt que par titre : deux cinémas peuvent publier le même film sous des titres un peu différents, l’identifiant TMDB reste le même.

## 4Les cinémas près de moi

Pour l’onglet « Cinémas », listez les salles elles-mêmes, de la plus proche à la plus lointaine, chacune avec sa `distanceKm` :

TerminalCopier
```
curl "https://api.api-cinema.com/v1/cinemas?near=45.764,4.8357&radius_km=5" -H "Authorization: Bearer ac_live_…"
```

Puis le programme du jour d’un cinéma avec `GET /v1/cinemas/{id ou slug}/showtimes`.

## 5Un film, tous les cinémas

Pour une page de film (« Où passe L’Odyssée ? »), filtrez par identifiant TMDB :

TerminalCopier
```
curl "https://api.api-cinema.com/v1/showtimes?tmdb_id=1368337&near=43.2965,5.3698&radius_km=10" -H "Authorization: Bearer ac_live_…"
```

## Heures et fuseaux

`startsAt` est l’heure locale du cinéma, sans décalage : affichez-la telle quelle. Le `timezone` du cinéma est là si vous devez la comparer à l’horloge de l’utilisateur, surtout aux États-Unis où plusieurs fuseaux coexistent.

Le guide France, le guide États-Unis et le guide Australie vont plus loin, et la documentation détaille chaque paramètre.

## Questions fréquentes

Existe-t-il une API officielle des séances Google ?
Non. Google affiche les séances dans ses résultats mais ne propose aucune API pour les interroger, ni dans la recherche, ni dans Maps, ni dans Places.

Existe-t-il une alternative gratuite à une API Google des séances ?
L’offre gratuite d’API Cinéma donne 100 requêtes par semaine pour les tests et les projets non commerciaux, avec les mêmes points d’entrée que les offres payantes.

Puis-je obtenir les séances d’un cinéma, comme Google les affiche ?
Oui : `GET /v1/cinemas/{id ou slug}/showtimes` renvoie le programme d’un cinéma, chaque séance avec son film, son format et son lien de réservation.

API Cinéma est-elle liée à Google ?
Non, c’est un service indépendant, avec ses propres données et ses propres conditions.

Quels pays sont couverts ?
La France, les États-Unis et l’Australie. Passez `country=FR`, `country=US` ou `country=AU` pour restreindre une recherche ; sans, une recherche autour d’un point couvre tous les pays.

Les prix des places sont-ils inclus ?
Non : chaque séance a un lien de réservation où le prix est affiché.

Essayez avec votre propre clé
L’offre gratuite inclut 100 requêtes par semaine, sans carte bancaire, pour les tests et les projets non commerciaux. Tous les exemples de cette page fonctionnent avec.
Créer un compte gratuitLire la documentation

Sur cette page

- Existe-t-il une API Google des séances de cinéma ?

- Ce que vous obtenez

- 1.Obtenir une clé

- 2.Les films à l’affiche autour d’un point

- 3.Regrouper par film, comme Google

- 4.Les cinémas près de moi

- 5.Un film, tous les cinémas

- Heures et fuseaux

- Questions fréquentes
Clé API gratuite
100 requêtes par semaine, sans carte. Tous les exemples ici tournent avec.
Créer un compte gratuit
