# API des séances TMDB : où et quand passe un film TMDB
TMDB liste les films en salle mais n’a ni cinémas ni horaires. Comment obtenir les séances d’un film à partir de son identifiant TMDB, en JSON, pour la France, les États-Unis et l’Australie.
Mis à jour le 14 novembre 2026·5 min de lecture
Sur cette page
- Ce que TMDB donne, et ce qu’il ne donne pas

- Ce que vous obtenez

- 1.Obtenir une clé

- 2.D’un identifiant TMDB aux séances

- 3.Un bloc « Où le voir en salle » sur une page de film

- 4.Ce film est-il encore en salle ?

- 5.Dans l’autre sens : d’une séance à TMDB

- Heures et fuseaux

- Questions fréquentes
TMDB est l’endroit où la plupart des applis de cinéma prennent leurs affiches, leurs castings et leurs synopsis : les développeurs y cherchent donc aussi les séances. Ils trouvent `now_playing`, qui liste les films en salle dans un pays, et rien de plus : TMDB n’a ni cinémas ni horaires. Il dit qu’un film est sorti, pas où ni quand il passe.

API Cinéma comble ce manque et parle les identifiants TMDB : passez l’identifiant que vous avez déjà, recevez les séances du film dans les cinémas autour d’un point, en JSON, pour la France, les États-Unis et l’Australie. Ce guide montre comment ajouter les séances à une appli construite sur TMDB.

## Ce que TMDB donne, et ce qu’il ne donne pas

TMDB
API Cinéma

Fiche du film, casting, bandes-annonces, images
Oui
Titre, durée, synopsis, genres, affiche

Films en salle dans un pays
`now_playing`, d’après les dates de sortie
Films avec de vraies séances à venir

Cinémas, adresses, coordonnées
Non
Oui

Séances, formats, versions, liens de réservation
Non
Oui

Les deux se complètent : gardez TMDB pour tout ce qui concerne le film, et demandez à API Cinéma où et quand il passe.

## Ce que vous obtenez

- Plus de 5 000 cinémas : environ 2 000 en France, environ 3 000 aux États-Unis (AMC, Regal, Cinemark, Alamo Drafthouse et indépendants) et environ 120 en Australie (Hoyts, Event Cinemas, Palace).

- Chaque séance avec son heure locale, son format (`2D`, `3D`, `IMAX`, `4DX`, `DOLBY`), sa version (`VF`, `VO`, `VOST`) et un lien de réservation.

- Chaque film avec son `tmdbId` : vos données TMDB et nos séances se joignent sur une seule clé.

- Chaque cinéma avec son adresse, ses coordonnées et son fuseau horaire.

## 1Obtenir une clé

Créez un compte gratuit et créez une clé depuis le tableau de bord. L’offre gratuite donne 100 requêtes par semaine pour les tests et les projets non commerciaux ; les offres payantes commencent à 19 € par mois.

## 2D’un identifiant TMDB aux séances

Prenez l’identifiant dans une URL TMDB (`themoviedb.org/movie/1368337`) ou le champ `id` de n’importe quelle réponse TMDB, et passez-le dans `tmdb_id`, avec un point et un rayon :

TerminalCopier
```
curl "https://api.api-cinema.com/v1/showtimes?tmdb_id=1368337&near=48.8584,2.3470&radius_km=5" -H "Authorization: Bearer ac_live_…"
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

Pas besoin de connaître nos propres identifiants de films : `tmdb_id` rassemble le film dans tous les cinémas, quel que soit le titre que chacun publie (« L’Odyssée » chez l’un, « THE ODYSSEY VOST » chez l’autre).

## 3Un bloc « Où le voir en salle » sur une page de film

Votre page de film charge déjà le film depuis TMDB. Ajoutez un appel pour les séances autour de l’utilisateur et regroupez-les par cinéma :

JavaScriptCopier
```
const TMDB = { Authorization: `Bearer ${process.env.TMDB_TOKEN}` }
const CINEMA = { Authorization: `Bearer ${process.env.API_CINEMA_KEY}` }

async function filmPage(tmdbId, lat, lng) {
 const [film, showtimes] = await Promise.all([
 fetch(`https://api.themoviedb.org/3/movie/${tmdbId}?language=fr-FR`, { headers: TMDB }).then(r => r.json()),
 fetch(`https://api.api-cinema.com/v1/showtimes?tmdb_id=${tmdbId}&near=${lat},${lng}&radius_km=10&limit=500`, { headers: CINEMA }).then(r => r.json()),
 ])

 const cinemas = new Map()
 for (const s of showtimes.data) {
 if (!cinemas.has(s.cinema.name))
 cinemas.set(s.cinema.name, { distanceKm: s.cinema.distanceKm, times: [] })
 cinemas.get(s.cinema.name).times.push({ at: s.startsAt, version: s.version, format: s.format, url: s.bookingUrl })
 }
 return { film, cinemas: [...cinemas].sort((a, b) => a[1].distanceKm - b[1].distanceKm) }
}
```

Appelez les deux API depuis votre serveur, jamais depuis le navigateur : les deux clés restent privées, et vous pouvez mettre les réponses en cache.

Une page contient au plus la taille de page de votre forfait (`meta.limit` donne la taille appliquée) : quand `meta.total` dépasse ce que vous avez reçu, demandez la page suivante avec `offset`.

## 4Ce film est-il encore en salle ?

Le `now_playing` de TMDB est construit sur les dates de sortie : il ne sait pas qu’un film a quitté l’affiche au bout de deux semaines, ni qu’un classique revient pour un soir. Pour afficher ou masquer votre badge « En salle », demandez les vraies séances à venir :

TerminalCopier
```
curl "https://api.api-cinema.com/v1/movies?tmdb_id=1368337&playing=true&country=FR" -H "Authorization: Bearer ac_live_…"
```

Un `data` vide signifie aucune séance à venir dans ce pays. Retirez `tmdb_id` et vous obtenez tous les films avec des séances à venir, reprises et films locaux compris, chacun avec son `tmdbId` :

TerminalCopier
```
curl "https://api.api-cinema.com/v1/movies?playing=true&country=FR" -H "Authorization: Bearer ac_live_…"
```

## 5Dans l’autre sens : d’une séance à TMDB

En partant du programme d’un cinéma, chaque film des réponses porte son `tmdbId`. Servez-vous-en pour aller chercher sur TMDB ce que nous n’avons pas, casting, bandes-annonces, notes :

JavaScriptCopier
```
const res = await fetch('https://api.api-cinema.com/v1/cinemas/le-champo-paris-5e-arrondissement/showtimes', { headers: CINEMA })
const { data } = await res.json()

const ids = [...new Set(data.map(s => s.movie.tmdbId).filter(Boolean))]
const films = await Promise.all(ids.map(id =>
 fetch(`https://api.themoviedb.org/3/movie/${id}?language=fr-FR&append_to_response=credits,videos`, { headers: TMDB }).then(r => r.json()),
))
```

Un film qu’un cinéma vient d’annoncer peut ne pas être encore rapproché : son `tmdbId` vaut `null` et son `titleSource` vaut `raw`. Gardez notre `title` et notre `posterUrl` pour ceux-là, et regroupez par `movie.id` quand `tmdbId` manque.

## Heures et fuseaux

`startsAt` est l’heure locale du cinéma, sans décalage : affichez-la telle quelle. Le `timezone` du cinéma est là si vous devez la comparer à l’horloge de l’utilisateur, surtout aux États-Unis où plusieurs fuseaux coexistent.

Le guide France, le guide États-Unis et le guide Australie vont plus loin, et la documentation détaille chaque paramètre.

## Questions fréquentes

TMDB a-t-il une API des séances ?
Non. TMDB liste les films en salle dans un pays (`now_playing`) et ceux à venir (`upcoming`), mais n’a ni cinémas ni horaires.

API Cinéma est-elle liée à TMDB ?
Non, c’est un service indépendant. Les films sont rapprochés des identifiants TMDB pour que les deux s’emboîtent ; les conditions de TMDB s’appliquent aux données que vous prenez chez TMDB.

Je n’ai que des identifiants IMDb. Puis-je m’en servir ?
Convertissez-les d’abord avec `GET /3/find/{imdb_id}?external_source=imdb_id` de TMDB, puis passez l’identifiant TMDB dans `tmdb_id`.

Tous les films sont-ils rapprochés de TMDB ?
Presque tous. Un film pas encore rapproché a `tmdbId: null` ; `GET /v1/movies/unmatched` les liste, les plus programmés d’abord.

Quels pays sont couverts ?
La France, les États-Unis et l’Australie. Passez `country=FR`, `country=US` ou `country=AU` pour restreindre une recherche ; sans, une recherche autour d’un point couvre tous les pays.

Les prix des places sont-ils inclus ?
Non : chaque séance a un lien de réservation où le prix est affiché.

Essayez avec votre propre clé
L’offre gratuite inclut 100 requêtes par semaine, sans carte bancaire, pour les tests et les projets non commerciaux. Tous les exemples de cette page fonctionnent avec.
Créer un compte gratuitLire la documentation

Sur cette page

- Ce que TMDB donne, et ce qu’il ne donne pas

- Ce que vous obtenez

- 1.Obtenir une clé

- 2.D’un identifiant TMDB aux séances

- 3.Un bloc « Où le voir en salle » sur une page de film

- 4.Ce film est-il encore en salle ?

- 5.Dans l’autre sens : d’une séance à TMDB

- Heures et fuseaux

- Questions fréquentes
Clé API gratuite
100 requêtes par semaine, sans carte. Tous les exemples ici tournent avec.
Créer un compte gratuit
