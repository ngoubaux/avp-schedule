# API des séances de cinéma
Documentation · v1 (1.1.0)
Obtenir une clé gratuiteRéférence interactive (en anglais)OpenAPI 3.1
Les séances de cinéma en France, en Allemagne, au Royaume-Uni, aux États-Unis et en Australie (filtre `country`). Authentification par clé d’API (`Authorization: Bearer ac_live_…`), créée depuis le tableau de bord. Les heures sont des heures locales, dans le fuseau de chaque cinéma (`cinema.timezone`).

Titres, synopsis, genres et identifiants TMDB des films viennent de TMDB une fois le film rapproché (`tmdbId` renseigné) ; `rawTitle` garde le titre tel que publié par le cinéma. Ce produit utilise l’API TMDB mais n’est ni approuvé ni certifié par TMDB.

L’usage de l’API est soumis aux conditions d’utilisation : un compte par client, clés d’API gardées côté serveur, pas de revente ni de redistribution en masse des données, pas de contournement des quotas.

## Exemples

Chaque appel demande votre clé d’API. Les listes sont paginées (`limit`, `cursor`), et sans `date` ni `from` les séances partent de maintenant, à l’heure locale de chaque cinéma.

### Toutes les séances d’un film en France, à partir de son identifiant Allociné ou TMDB

L’identifiant Allociné est le nombre dans l’URL de la fiche du film (`allocine.fr/film/fichefilm_gen_cfilm=1000013045.html` pour L’Odyssée) ; l’identifiant TMDB est celui de `themoviedb.org/movie/1368337`. Inutile de connaître notre identifiant de film :

TerminalCopier
```
curl "https://api.api-cinema.com/v1/showtimes?allocine_id=1000013045&country=FR&limit=100" -H "Authorization: Bearer ac_live_…"
curl "https://api.api-cinema.com/v1/showtimes?tmdb_id=1368337&country=FR&limit=100" -H "Authorization: Bearer ac_live_…"
```

Pour obtenir nos identifiants de film (pour `/v1/movies/{id}`), cherchez le film avec les mêmes identifiants :

TerminalCopier
```
curl "https://api.api-cinema.com/v1/movies?allocine_id=1000013045" -H "Authorization: Bearer ac_live_…"
# → deux lignes, une par pays, même tmdbId 1368337 :
# { "id": "065ec55d-…", "title": "L'Odyssée", "allocineId": "1000013045", "tmdbId": 1368337 }
# { "id": "e125e88f-…", "title": "The Odyssey", "allocineId": null, "tmdbId": 1368337 }
```

### Toutes les séances d’un film, à partir de son nom

Pas d’identifiant Allociné ou TMDB sous la main ? Cherchez d’abord le film par son nom, puis lisez ses séances :

TerminalCopier
```
# 1. trouver le film parmi ceux à l’affiche en France
curl "https://api.api-cinema.com/v1/movies?q=spider&playing=true&country=FR" -H "Authorization: Bearer ac_live_…"
# → { "id": "a1…", "title": "Spider-Man : Brand New Day", "rawTitle": "SPIDER-MAN : BRAND NEW DAY", "tmdbId": 969681 }
# { "id": "b2…", "title": "Spider-Man : Brand New Day", "rawTitle": "SPIDERMAN", "tmdbId": 969681 }
# { "id": "c3…", "title": "Spider-Man : New Generation", "rawTitle": "Spider-Man : New Generation", "tmdbId": 324857 }

# 2. choisir le film, puis toutes ses séances (les deux premières lignes) par son tmdbId
curl "https://api.api-cinema.com/v1/showtimes?tmdb_id=969681&country=FR&limit=100" -H "Authorization: Bearer ac_live_…"
```

Si le film choisi n’a pas encore de `tmdbId` (`titleSource: "raw"`), lisez plutôt les séances de chaque ligne avec `GET /v1/movies/{id}/showtimes`.

Comment marche la recherche dans le titre (`q`)

- Votre texte et les titres sont comparés après la même normalisation : minuscules, accents et ponctuation retirés, article initial supprimé (`le`, `la`, `les`, `l'`, `un`, `une`, `des`, `the`, `a`, `an`). `L'Odyssée`, `l odyssee` et `ODYSSEE` sont la même recherche.

- C’est une recherche contient sur le titre tel que publié par le cinéma (`rawTitle`), pas sur le titre TMDB ni le titre original : en France, `q=odyssee` trouve L’Odyssée mais `q=the odyssey` ne trouve rien (les lignes américaines portent le titre anglais).

- Les cinémas écrivent les titres à leur façon (`SPIDERMAN`, `SPIDER-MAN : BRAND NEW DAY`) : cherchez un mot court et distinctif (`spider`) plutôt que le titre complet.

- Plusieurs films peuvent correspondre (`q=odyssee` renvoie aussi 2001 : L’Odyssée de l’espace), et un même film peut arriver en plusieurs lignes (une par titre publié ou par pays) : choisissez selon `title`, `year` ou `tmdbId`, jamais aveuglément le premier résultat, puis continuez avec `tmdb_id`.

- Ajoutez `playing=true` pour ne garder que les films avec des séances à venir, et `country` pour rester dans un pays. Les résultats sont triés par titre et paginés (`limit`, `offset`).

### Ce qui passe à New York

`city` compare exactement le nom de la ville (« New York » exclut « Brooklyn ») : cherchez plutôt autour d’un point. Times Square, 5 km :

TerminalCopier
```
curl "https://api.api-cinema.com/v1/showtimes?country=US&near=40.758,-73.9855&radius_km=5&limit=200" -H "Authorization: Bearer ac_live_…"
```

Ajoutez `date=2026-09-25` pour une seule journée ; chaque séance porte `cinema.distanceKm`. Les cinémas eux-mêmes, du plus proche au plus lointain :

TerminalCopier
```
curl "https://api.api-cinema.com/v1/cinemas?country=US&near=40.758,-73.9855&radius_km=5" -H "Authorization: Bearer ac_live_…"
```

### Ce qui passe à Sydney

Même chose en Australie (`country=AU`) : le centre de Sydney, 5 km. Les heures sont celles de Sydney (`cinema.timezone` = `Australia/Sydney`), `region` contient l’État (`NSW`, `VIC`…).

TerminalCopier
```
curl "https://api.api-cinema.com/v1/showtimes?country=AU&near=-33.8688,151.2093&radius_km=5&include=movie,cinema&limit=200" -H "Authorization: Bearer ac_live_…"
```

### Les cinémas d’un code postal de Londres

Au Royaume-Uni (`country=GB`), `zip_code` accepte un code postal, un district ou une zone : `SW1A 1AA`, `SW1A`, `SW`. Les heures sont celles de Londres (`Europe/London`), `region` contient la nation (`ENG`, `SCT`, `WLS`, `NIR`).

TerminalCopier
```
curl "https://api.api-cinema.com/v1/cinemas?country=GB&zip_code=WC2H" -H "Authorization: Bearer ac_live_…"
```

### En VO à Berlin

En Allemagne (`country=DE`), la plupart des séances sont doublées en allemand (`version: "DUB"`) : `version=VOST` garde la version originale sous-titrée en allemand (OmU) autour d’Alexanderplatz, `version=VO` la version originale sans sous-titres. `region` contient le Land (`BE`, `BY`…).

TerminalCopier
```
curl "https://api.api-cinema.com/v1/showtimes?country=DE&near=52.5219,13.4132&radius_km=5&version=VOST&include=movie,cinema" -H "Authorization: Bearer ac_live_…"
```

### Ce soir près de chez moi, en VOST

La même recherche avec un corps JSON (`POST …/search`), plus simple à construire depuis du code :

JavaScriptCopier
```
const res = await fetch('https://api.api-cinema.com/v1/showtimes/search', {
 method: 'POST',
 headers: { 'Authorization': 'Bearer ac_live_…', 'Content-Type': 'application/json' },
 body: JSON.stringify({
 near: { lat: 45.764, lng: 4.8357, radiusKm: 3 }, // centre de Lyon
 from: '2026-09-25T18:00', // ce soir, à l’heure locale de chaque cinéma
 to: '2026-09-25T23:59',
 version: 'VOST',
 include: ['movie', 'cinema'],
 limit: 100,
 }),
})
const { data } = await res.json()
for (const s of data)
 console.log(s.startsAt.slice(11, 16), s.movie.title, '—', s.cinema.name, `${s.cinema.distanceKm} km`)
```

### Le programme d’un cinéma pour la semaine

Trouvez le cinéma par son nom, puis lisez ses séances (le chemin accepte son `id` ou son `slug`) :

TerminalCopier
```
curl "https://api.api-cinema.com/v1/cinemas?q=champo&country=FR" -H "Authorization: Bearer ac_live_…"
# → { "id": "cnc_8422", "slug": "le-champo-paris-5e-arrondissement", "name": "Le Champo", … }
curl "https://api.api-cinema.com/v1/cinemas/le-champo-paris-5e-arrondissement/showtimes?from=2026-09-24&to=2026-09-30" -H "Authorization: Bearer ac_live_…"
```

Sans `from` / `to`, les séances d’un cinéma sont celles du jour. Les séances passées sont gardées 7 jours.

Pour choisir parmi les cinémas d’un code postal (ou d’un ZIP code aux États-Unis), passez `zip_code` ; ses premiers chiffres suffisent, `zip_code=69` liste tout un département :

TerminalCopier
```
curl "https://api.api-cinema.com/v1/cinemas?zip_code=75005" -H "Authorization: Bearer ac_live_…"
```

### Une métropole, un genre, un âge

`city` et `zip_code` acceptent plusieurs valeurs séparées par des virgules : les communes membres d’une métropole en un appel, une seule pagination. `genre` garde les films de l’un des genres donnés (noms TMDB en français ou en anglais, `jeunesse` ou `sci-fi` marchent aussi), `max_age` les films dont l’âge minimum légal est connu et au plus celui donné. Le programme jeune public de Bordeaux Métropole cette semaine :

TerminalCopier
```
curl "https://api.api-cinema.com/v1/showtimes?city=Bordeaux,Pessac,Talence&genre=Animation,Familial&max_age=10&to=2026-11-12&include=movie,cinema&limit=500" -H "Authorization: Bearer ac_live_…"
```

Chaque film porte `certification` (le libellé de son pays : `U`, `12`, `PG-13`, `MA15+`…) et `minAge` (0 pour tous publics, null si inconnu ou si le libellé n’est qu’une recommandation comme `PG`). `max_age` exclut volontairement les films non classés. Ces trois filtres (`genre`, `max_age`, plusieurs valeurs de `city` ou `zip_code`) viennent avec le forfait Pro et au-dessus ; une clé Free ou Starter reçoit un `403 plan_required`. Ajoutez `upcoming=true` (tous les forfaits) pour écarter les séances déjà commencées quand `date` ou `from` vise aujourd’hui.

### Un format de salle, une liste de cinémas

`format` garde les séances dans un format de salle, ou dans l’un de plusieurs : `IMAX`, `DOLBY`, `4DX`, `SCREENX`, `RPX`, `XD`, `PLF`, `3D`, `2D` (les valeurs du champ `format` d’une séance). `cinema_id` accepte jusqu’à 50 identifiants de cinémas séparés par des virgules : un seul appel couvre les cinémas que vous suivez. Les séances IMAX et Dolby de deux cinémas cette semaine :

TerminalCopier
```
curl "https://api.api-cinema.com/v1/showtimes?cinema_id=cnc_723760,cnc_81456&format=IMAX,DOLBY&to=2026-12-09&include=movie&limit=500" -H "Authorization: Bearer ac_live_…"
```

Dans les corps JSON des routes `search` : `"cinemaId": ["cnc_723760", "cnc_81456"]` et `"format": ["IMAX", "DOLBY"]`. `format` existe aussi sur `/v1/cinemas/{id}/showtimes` et `/v1/movies/{id}/showtimes`. Les identifiants se trouvent avec `GET /v1/cinemas?q=pathé massy` : la recherche ne tient compte ni de la casse ni des accents et cherche chaque mot dans le nom ou dans la commune. `format` et plusieurs cinémas font partie du forfait Pro et au-dessus (une clé Free ou Starter reçoit un `403 plan_required`) ; un seul cinéma et la recherche par nom sont ouverts à tous les forfaits.

### Séances accessibles (bêta) : audiodescription, sous-titres SME, accès fauteuil

`accessibility` garde les séances que le cinéma marque avec chacun des codes donnés : `audio_description` (pour les personnes aveugles et malvoyantes), `hard_of_hearing_subtitles` (SME), `sign_language` (LSF), `hearing_loop` (boucle magnétique), `relaxed` (séance adaptée, ciné-relax). Les séances audiodécrites à Lyon cette semaine :

TerminalCopier
```
curl "https://api.api-cinema.com/v1/showtimes?city=Lyon&accessibility=audio_description&include=movie,cinema&limit=200" -H "Authorization: Bearer ac_live_…"
```

Chaque séance porte `accessibility` (`null` quand le cinéma ne publie rien à ce sujet : inconnu, pas « non ») et, pour l’audiodescription, `audioDescriptionVia` : `room` (casques prêtés par le cinéma), `greta` (appli Greta, marche dans toute salle) ou `twavox`. Les films portent `audioDescription` (`true` dès qu’une version audiodécrite a été vue en salle). Les cinémas portent un bloc `accessibility` (accès fauteuil et son détail, équipements pour malentendants, audiodescription) ; `wheelchair=true` et `audio_description=true` filtrent `/v1/cinemas` :

TerminalCopier
```
curl "https://api.api-cinema.com/v1/cinemas?city=Nantes&wheelchair=true" -H "Authorization: Bearer ac_live_…"
```

L’accessibilité des cinémas vient surtout des données ouvertes Acceslibre (licence Etalab 2.0) : si vous l’affichez, citez « Données Acceslibre » avec un lien vers `accessibility.sourceUrl`. Rien n’est deviné : une valeur absente est inconnue. Un cinéma est indiqué avec audiodescription quand Acceslibre ou son propre site le dit, ou quand une séance audiodécrite y a été lue (`accessibility.audioDescriptionSource`). L’accessibilité est en bêta (couverture partielle, les champs peuvent encore évoluer) et incluse à partir du forfait Pro : avec une clé Free ou Starter, ces champs sont absents et ces filtres répondent `403 plan_required`.

### Séances scolaires : quelle salle solliciter

Les cinémas français portent `schoolScreenings` (`yes`, `no` ou `unknown`) et `schoolPageUrl`, la page de leur site consacrée aux scolaires (réservation, dispositifs nationaux, contact), ou celle de leur réseau. `school_screenings=true` garde les cinémas connus pour accueillir des séances scolaires :

TerminalCopier
```
curl "https://api.api-cinema.com/v1/cinemas?city=Nantes&school_screenings=true" -H "Authorization: Bearer ac_live_…"
```

`unknown` est la valeur la plus courante : beaucoup de salles accueillent des classes sans page dédiée. Affichez le lien quand il existe et ne présentez jamais `unknown` comme un « non ». Les deux champs et le filtre viennent avec le forfait Pro et au-dessus.

### Les films à l’affiche dans un pays

TerminalCopier
```
curl "https://api.api-cinema.com/v1/movies?playing=true&country=FR&limit=100" -H "Authorization: Bearer ac_live_…"
curl "https://api.api-cinema.com/v1/movies?q=odyssey&playing=true&country=US" -H "Authorization: Bearer ac_live_…"
```

Regroupez les films par `tmdbId` : un même film a un `id` par pays, et un par titre publié tant qu’il n’est pas rapproché sur TMDB.

### Tenir une copie locale à jour

Importez tout une fois, puis ne récupérez que les changements avec `updated_since` : voir Synchronisation incrémentale plus bas.

## Nouveautés

### 2026-12-02 — Pro et Business : séances par format de salle et pour plusieurs cinémas à la fois ; recherche de cinémas sans accents sur tous les forfaits

Deux nouveaux filtres à partir du forfait Pro, et une meilleure recherche de cinémas sur tous les forfaits :

- `format` (forfait Pro et au-dessus) sur toutes les routes de séances : seulement les séances dans un format de salle, ou dans l’un de plusieurs. `GET /v1/showtimes?country=FR&format=DOLBY`, `GET /v1/cinemas/{id}/showtimes?format=IMAX,DOLBY` ; dans les corps JSON, `"format": "DOLBY"` ou `"format": ["IMAX", "DOLBY"]`. Les valeurs sont celles du champ `format` d’une séance.

- Plusieurs cinémas en un appel (forfait Pro et au-dessus) : `cinema_id=cnc_188341,cnc_723760` sur `GET /v1/showtimes` et `GET /v1/movies/{id}/showtimes` ; `"cinemaId": ["cnc_188341", "cnc_723760"]` dans les corps de leurs routes `search` (un identifiant seul marche toujours). 50 cinémas au plus.

- La recherche de cinémas par nom, sur tous les forfaits (`q` de `GET /v1/cinemas` et `POST /v1/cinemas/search`), ne dépend plus des accents ni de la casse, et cherche chaque mot dans le nom ou dans la commune : `Pathé Rennes`, `pathe rennes` et `Pathé Massy` trouvent désormais leur cinéma.

Une clé Free ou Starter qui envoie `format` ou plusieurs cinémas reçoit un 403 `plan_required`, comme pour les autres filtres Pro. Les outils MCP acceptent les mêmes filtres.

Ce qu’il faut faire si vous utilisez déjà l’API

- Rien à changer : les appels existants répondent comme avant.

- En Pro et Business : si vous filtriez les formats de votre côté, ou appeliez l’API une fois par cinéma, passez `format` et une liste de cinémas : moins de requêtes, des pages plus légères.

- Un `q` de plusieurs mots trouve maintenant les cinémas dont la commune contient l’un des mots : vérifiez le traitement de vos résultats si vous comptiez sur le nom seul.

### 2026-11-28 — Cinémas au Royaume-Uni, et codes postaux britanniques

L’API couvre désormais le Royaume-Uni : environ 840 cinémas en Angleterre, en Écosse, au pays de Galles et en Irlande du Nord (et dans les îles Anglo-Normandes), multiplexes et cinémas indépendants, avec leurs séances et liens de billetterie. Sans paramètre `country`, les listes renvoient tous les pays, Royaume-Uni compris.

- `country=GB` sur `/v1/cinemas`, `/v1/showtimes`, `/v1/movies`, `/v1/movies/{id}/showtimes`, leurs jumelles `search` et les outils MCP.

- Cinémas britanniques : `region` contient la nation (`ENG`, `SCT`, `WLS`, `NIR`, ISO 3166-2:GB sans le préfixe ; `JE`, `GG` ou `IM` pour les dépendances de la Couronne), `postalCode` le code postal tel qu’écrit (`SW1A 1AA`), `timezone` vaut `Europe/London`.

- `zip_code` accepte les codes postaux britanniques : un code complet (`SW1A 1AA`, avec ou sans espace), un district (`SW1A`) ou une zone (`SW`), sans distinction de casse. Les chiffres fonctionnent comme avant pour les autres pays.

- Les films des cinémas britanniques ont leurs propres lignes (un `id` par pays, même `tmdbId`), avec la classification BBFC dans `certification` (`U`, `PG`, `12A`, `15`, `18`). Les séances sont `VO` (version originale) sauf quand le cinéma les annonce sous-titrées (`VOST`, par exemple les séances sous-titrées pour sourds et malentendants).

Ce qu’il faut faire si vous utilisez déjà l’API

- Pour garder exactement votre périmètre actuel, filtrez vos appels de liste avec `country` (`FR`, `DE`, `US`, `AU`, ou plusieurs appels) : sans lui, les cinémas et séances britanniques arrivent désormais avec.

- Si vous validez `country`, `region`, `timezone` ou `postalCode` strictement, acceptez `GB`, les codes de nation (`ENG`, `SCT`, `WLS`, `NIR`, `JE`, `GG`, `IM`), `Europe/London` et les codes postaux alphanumériques.

### 2026-11-28 — Langue parlée et langue des sous-titres de chaque séance (API 1.1.0)

Deux nouveaux champs sur chaque séance distinguent une VO anglaise, allemande ou française, en codes ISO 639-1 : `audioLanguage`, la langue parlée à l’écran, et `subtitleLanguage`, la langue des sous-titres (null sans sous-titres). Les films portent `originalLanguage` (TMDB). Un nouveau filtre `audio_language` (`audioLanguage` dans les corps JSON) garde les séances d’une langue, sur toutes les listes de séances et dans les outils MCP.

- `audioLanguage` : celle indiquée par le cinéma quand il la précise, sinon `fr` pour `VF` / `VFST`, la langue du pays pour `DUB`, la langue originale du film pour `VO` / `VOST`. Null si inconnue (version `UNKNOWN`, ou film pas encore rapproché de TMDB).

- `subtitleLanguage` : la langue du pays pour `VOST` (`fr` en France, `de` en Allemagne, `en` aux États-Unis et en Australie), `fr` pour `VFST`.

- Exemples : un film anglais en VOST à Paris donne `en` / `fr` ; le même film doublé à Berlin `de` / null ; un film allemand à Berlin est en `VO` avec `de`.

Le numéro de version de l’API passe à 1.1.0 (`info.version` du document OpenAPI) : un ajout, les URL `/v1` et tous les champs existants restent inchangés.

Ce qu’il faut faire si vous utilisez déjà l’API

- Rien à changer : les nouveaux champs s’ajoutent. Si vous validez les séances ou les films avec un schéma strict qui refuse les champs inconnus, acceptez `audioLanguage`, `subtitleLanguage` et `originalLanguage` (chaînes ou null).

- Pour lister les VO anglaises, utilisez `audio_language=en` (avec `version=VO` pour exclure les sous-titrées) plutôt que de deviner la langue d’après le titre ou le pays.

### 2026-11-28 — Cinémas en Allemagne, et la nouvelle version DUB

L’API couvre désormais l’Allemagne, après la France, les États-Unis et l’Australie : environ 1 400 cinémas dans les 16 Länder, multiplexes et cinémas indépendants, avec leurs séances, formats (IMAX, 4DX, 3D, Dolby Cinema) et liens de billetterie. Sans paramètre `country`, les listes renvoient tous les pays, Allemagne comprise.

- `country=DE` sur `/v1/cinemas`, `/v1/showtimes`, `/v1/movies`, `/v1/movies/{id}/showtimes`, leurs jumelles `search` et les outils MCP.

- Cinémas allemands : `region` contient le code du Land (ISO 3166-2 sans le préfixe `DE-` : `BW`, `BY`, `BE`, `BB`, `HB`, `HH`, `HE`, `MV`, `NI`, `NW`, `RP`, `SL`, `SN`, `ST`, `SH`, `TH`), `postalCode` le code postal à 5 chiffres (`zip_code=10` pour les 10xxx de Berlin), `timezone` vaut `Europe/Berlin`.

- Nouvelle valeur de `version` : `DUB`, une séance doublée dans la langue du pays hors de France, ici le doublage allemand (la plupart des séances allemandes). `VO` est la version originale, `VOST` la version originale sous-titrée en allemand (OmU). La France garde `VF` et `VFST` ; les séances doublées aux États-Unis et en Australie restent `UNKNOWN` pour l’instant.

- Les films des cinémas allemands ont leurs propres lignes (un `id` par pays, même `tmdbId`), avec titre, synopsis et genres TMDB en allemand, et la classification FSK dans `certification` (`0`, `6`, `12`, `16`, `18`, lue par `minAge` et `max_age`). `genre` accepte aussi les noms allemands (`Komödie`, `Abenteuer`…), et `genre=Comédie` les trouve.

Ce qu’il faut faire si vous utilisez déjà l’API

- Pour garder exactement votre périmètre actuel, filtrez vos appels de liste avec `country` (`FR`, `US`, `AU`, ou plusieurs appels) : sans lui, les cinémas et séances allemands arrivent désormais avec.

- Si vous traduisez `version` en libellés ou la validez avec un schéma strict, ajoutez `DUB` (affichée « version doublée », en allemand « Synchronfassung ») ; traitez toute valeur inconnue comme `UNKNOWN`.

- Si vous validez `country`, `region` ou `timezone` strictement, acceptez `DE`, les 16 codes de Land et `Europe/Berlin`.

### 2026-11-27 — Pro et Business : programmes AMC et Regal mis à jour chaque jour

Les programmes des cinémas AMC et Regal aux États-Unis (environ 900 salles) sont désormais lus chaque jour pour les clés Pro et Business, au lieu de tous les trois jours. Les nouvelles séances, souvent publiées quelques jours à l’avance, apparaissent le jour même.

Les clés Gratuit et Starter gardent le rythme précédent pour ces deux circuits : le programme tel que lu au plus tous les trois jours, et `programmeCheckedAt` sur le cinéma donne la date de cette lecture. Les séances annulées disparaissent pour tous les forfaits dès qu’elles sont vues. Les autres cinémas ne sont pas concernés.

Ce qu’il faut faire si vous utilisez déjà l’API

- Rien à changer. Pour le programme quotidien des cinémas AMC et Regal, utilisez une clé Pro ou Business.

### 2026-11-27 — Starter et Pro : 10 % de requêtes en plus pendant un mois à l’approche du quota hebdomadaire

La première fois qu’un compte Starter ou Pro atteint 80 % de son quota hebdomadaire, il reçoit 10 % de requêtes en plus par semaine pendant 30 jours, sans frais (Starter : 1 100 au lieu de 1 000 ; Pro : 11 000 au lieu de 10 000). Vous êtes prévenu par e-mail et il n’y a rien à faire : les en-têtes `X-Weekly-Quota-Limit` et `X-Weekly-Quota-Remaining` suivent le quota relevé, et le tableau de bord l’affiche jusqu’à son terme.

Le bonus est accordé une fois par compte et par forfait. Les abonnements qui ont gardé un quota supérieur à celui de leur forfait ne sont pas concernés.

Ce qu’il faut faire si vous utilisez déjà l’API

- Rien à changer. Si vous lisez `X-Weekly-Quota-Limit`, il vaut 10 % de plus pendant le bonus.

### 2026-11-24 — Box-office quotidien des films américains

Nouveau point d’entrée `GET /v1/movies/{id}/box-office` : les recettes nationales quotidiennes d’un film aux États-Unis et au Canada (rang, recette du jour, salles, recette cumulée, jours d’exploitation), du jour le plus récent au plus ancien, 30 jours par défaut (`from` et `to` choisissent la période, jusqu’à 400 jours).

Les chiffres viennent du classement quotidien public de The Numbers et sont collectés depuis le 24 novembre 2026, sans historique antérieur. Les chiffres du week-end sont d’abord les estimations des distributeurs (`estimated: true`), remplacées par les chiffres définitifs sous trois jours. Le box-office par cinéma n’est publié nulle part.

Forfait Pro et au-dessus : le point d’entrée répond `403 plan_required` avec une clé Gratuit ou Starter.

Ce qu’il faut faire si vous utilisez déjà l’API

- Rien à changer : c’est un nouveau point d’entrée.

### 2026-11-24 — Formats premium (ScreenX, RPX, XD…) et 3D à part

`format` nomme désormais chaque écran premium publié par le cinéma. Nouvelles valeurs : `SCREENX`, `RPX` (Regal Premium Experience), `XD` (Cinemark XD) et `PLF` (autres grands écrans premium : PRIME ou XL chez AMC, UltraScreen, ICE…). Ces séances sortaient jusqu’ici en `2D`.

Les séances portent aussi `is3d` : projection en 3D, quel que soit l’écran. Une séance IMAX 3D vaut `format: "IMAX"` avec `is3d: true` ; `format: "3D"` désigne toujours la 3D sur écran standard.

`DOLBY` désigne maintenant le seul Dolby Cinema : une séance annoncée avec le seul son Dolby Atmos est en `2D`.

Ce qu’il faut faire si vous utilisez déjà l’API

- Si vous validez `format` contre une liste fixe : acceptez les nouvelles valeurs et traitez toute valeur inconnue comme `2D`.

- Pour trouver toutes les séances en 3D, lisez `is3d` plutôt que `format === "3D"`.

### 2026-11-17 — Séances scolaires : les cinémas qui en accueillent, avec leur page pour les scolaires

Les cinémas portent deux nouveaux champs pour les sorties scolaires (France) :

- `schoolScreenings` : `yes` quand le cinéma est connu pour accueillir des séances scolaires, `no` quand on sait que non, `unknown` sinon. `unknown` est la valeur la plus courante et ne veut jamais dire « non » : beaucoup de salles accueillent des classes sans l’indiquer en ligne.

- `schoolPageUrl` : la page du site du cinéma consacrée aux scolaires (réservation, dispositifs nationaux, contact), `null` quand aucune n’est connue. Plus de 500 cinémas français en ont une (pour les cinémas CGR, UGC et mk2, la page du réseau).

`school_screenings=true` sur `/v1/cinemas` (`schoolScreenings: true` dans `POST /v1/cinemas/search`, `school_screenings` dans l’outil MCP `search_cinemas`) garde les cinémas à `yes`.

Les deux champs et le filtre viennent avec le forfait Pro et au-dessus : les champs sont absents avec une clé Gratuit ou Starter, et le filtre répond `403`.

Ce qu’il faut faire si vous utilisez déjà l’API

- Rien à changer : les champs existants restent tels quels.

- À l’affichage : mettez le lien `schoolPageUrl` quand il existe, et ne présentez jamais `unknown` comme un « non ».

### 2026-11-16 — Liens de redirection vers la réservation et la billetterie

Les séances portent désormais `bookingLink` et les cinémas `ticketingLink` : un lien court qui redirige vers la page de réservation (ou la billetterie du cinéma). Le lien mène toujours à l’adresse actuelle, y compris quand le cinéma change de billetterie après que vous l’avez enregistré. `bookingUrl` et `ticketingUrl` ne changent pas.

Les deux nouveaux champs valent `null` exactement quand l’adresse qu’ils représentent vaut `null`.

Ce qu’il faut faire si vous utilisez déjà l’API

- Rien à modifier : les champs existants restent tels quels.

- Conseillé : utilisez `bookingLink` et `ticketingLink` pour les boutons affichés à vos utilisateurs.

### 2026-11-16 — Synchronisation incrémentale et recherches larges : forfait Pro pour les nouveaux comptes

Pour les comptes ouverts à partir du 16 novembre 2026, deux choses viennent avec le forfait Pro et au-dessus, et répondent `403 plan_required` avec une clé Gratuit ou Starter :

- `updated_since` sur les séances (`GET /v1/showtimes` et `POST /v1/showtimes/search`) : la synchronisation incrémentale d’une copie des données.

- les recherches `near` avec un rayon supérieur à 10 km (`radius_km`, `near.radiusKm`), sur les cinémas et les séances. Le rayon par défaut reste 10 km.

Les comptes ouverts avant cette date gardent les deux sur tous les forfaits.

Ce qu’il faut faire si vous utilisez déjà l’API

- Rien à faire pour les comptes ouverts avant le 16 novembre 2026.

- Nouveaux comptes en Gratuit ou Starter : gardez `radius_km` à 10 ou moins, et rafraîchissez par plage de dates plutôt qu’avec `updated_since`.

### 2026-11-16 — Téléphone et e-mail des cinémas : forfait Pro pour les nouveaux comptes

Davantage de cinémas français portent désormais un `phone` (environ quatre sur dix ; `null` quand il est inconnu), et `email` reste rare pour l’instant. Pour les comptes ouverts à partir du 16 novembre 2026, ces deux champs viennent avec le forfait Pro et au-dessus : avec une clé Gratuit ou Starter, ils sont absents des objets cinéma (`/v1/cinemas`, `/v1/cinemas/{id}`, et le cinéma embarqué dans les séances).

Les comptes ouverts avant cette date gardent `phone` et `email` sur tous les forfaits.

Ce qu’il faut faire si vous utilisez déjà l’API

- Rien à faire pour les comptes ouverts avant le 16 novembre 2026.

- Nouveaux comptes en Gratuit ou Starter : traitez `phone` et `email` comme des champs facultatifs, qui peuvent être absents.

### 2026-11-16 — Taille de page des séances selon le forfait, pour les nouveaux comptes

Pour les comptes ouverts à partir du 16 novembre 2026, le `limit` maximal des listes de séances (`/v1/showtimes`, `/v1/cinemas/{id}/showtimes`, `/v1/movies/{id}/showtimes` et leurs routes `search`) dépend du forfait : 50 en Gratuit, 100 en Starter, 500 en Pro, 1 000 en Business. Un `limit` plus grand est ramené à ce maximum, sans erreur : `meta.limit` donne la taille réellement appliquée et `meta.nextCursor` la page suivante.

Les comptes ouverts avant cette date gardent `limit` jusqu’à 1 000 sur tous les forfaits, y compris après un changement de forfait.

Ce qu’il faut faire si vous utilisez déjà l’API

- Rien à faire pour les comptes ouverts avant le 16 novembre 2026.

- Nouveaux comptes : ne supposez pas qu’une page contient tout. Suivez `meta.nextCursor` jusqu’à `null` (ou `offset` avec `near`), quel que soit le `limit` envoyé.

### 2026-11-13 — Accessibilité (bêta) : audiodescription, sous-titres SME, accès fauteuil

Nouveau, en bêta (la couverture progresse à mesure que les cinémas la publient, les champs peuvent encore évoluer), à partir du forfait Pro (avec une clé Free ou Starter, ces champs sont absents et ces filtres répondent `403 plan_required`) :

- Les séances portent `accessibility`, les codes publiés par le cinéma pour cette séance : `audio_description`, `hard_of_hearing_subtitles` (SME), `sign_language` (LSF), `hearing_loop` (boucle magnétique), `relaxed` (séance adaptée). `null` : le cinéma ne dit rien (inconnu, pas « non ») ; `[]` : il le dit et rien ne s’applique. Avec l’audiodescription, `audioDescriptionVia` dit comment l’écouter : `room` (casques prêtés par le cinéma), `greta` ou `twavox` (applis sur téléphone).

- Filtre `accessibility=audio_description` (codes séparés par des virgules, tous exigés) sur `/v1/showtimes`, `/v1/cinemas/{id}/showtimes` et `/v1/movies/{id}/showtimes`, tableau `accessibility` dans leurs corps `search`, et sur les outils MCP.

- Les films portent `audioDescription` : `true` dès qu’une version audiodécrite est publiée par des cinémas, sinon `null`.

- Les cinémas portent un bloc `accessibility` : `wheelchair` (`yes`, `partial`, `no`) et son détail (entrée de plain-pied, rampe, ascenseur, sanitaires adaptés, stationnement…), `hearingEquipment`, `audioDescription` (`permanent`, `occasional`, `app`, `none`), avec leur source. Filtres `wheelchair=true` et `audio_description=true` sur `/v1/cinemas`. L’essentiel vient des données ouvertes Acceslibre (licence Etalab 2.0) : si vous les affichez, citez « Données Acceslibre » avec un lien vers `accessibility.sourceUrl`.

Ce qu’il faut faire si vous utilisez déjà l’API

- Rien à faire à partir du forfait Pro. Si vous validez les objets avec un schéma strict, acceptez les nouveaux champs nullables : `accessibility` et `audioDescriptionVia` sur les séances, `audioDescription` sur les films, `accessibility` sur les cinémas.

- Traitez `null` comme inconnu, jamais comme « non accessible ».

### 2026-11-06 — Nouveaux quotas hebdomadaires pour les nouveaux comptes, Enterprise sur devis, fin de RapidAPI

Quotas de requêtes par semaine des nouveaux comptes et des nouveaux abonnements :

Offre
Avant
Désormais

Free
150
100

Starter
10 000
1 000

Pro
100 000
10 000

Business
1 000 000
100 000

Les comptes existants gardent leur quota, renouvellements compris, tant qu'ils restent sur la même offre. Un changement d'offre (montée, descente, retour à Free) prend le quota de la nouvelle offre.

Au-delà de Business, et pour les collectivités, associations, agences et revendeurs, Enterprise est sur devis, sans minimum : volume sur mesure, marque blanche, facture et virement.

L'API n'est plus proposée sur RapidAPI : utilisez une clé créée sur api-cinema.com.

Ce qu’il faut faire si vous utilisez déjà l’API

- Rien à faire pour un compte existant : votre tableau de bord affiche votre quota, inchangé.

- Si vous passiez par RapidAPI, créez un compte et une clé sur api-cinema.com et appelez https://api.api-cinema.com directement avec `Authorization: Bearer <clé>`.

### 2026-11-06 — Genre, classification d’âge, plusieurs communes à la fois (Pro), et `upcoming`

Trois filtres demandés par les agendas locaux (une métropole et ses communes membres, un programme « jeune public », une soirée horreur), vendus avec le forfait Pro et au-dessus : une clé Free ou Starter qui les utilise reçoit un `403 plan_required`. Plus un petit filtre pour tous, `upcoming`.

- `upcoming=true` (tous les forfaits) : ne garde que les séances pas encore commencées, à l’heure actuelle de chaque cinéma, quoi que disent `date` ou `from`. `date=2026-11-05&upcoming=true` = le reste de la journée. Sans `date` / `from`, la liste part déjà de maintenant.

- Plusieurs communes ou codes postaux en un appel : `city` et `zip_code` acceptent une liste séparée par des virgules (`city=Bordeaux,Pessac,Talence`, `zip_code=33000,33700`), 50 valeurs au plus, l’une ou l’autre, sur `/v1/cinemas`, `/v1/showtimes` et `/v1/movies/{id}/showtimes`. `zip_code` est nouveau sur les deux endpoints de séances. Les corps JSON (`city`, `zipCode`) prennent une chaîne ou un tableau.

- Genre : `genre=Animation,Familial` (l’un ou l’autre) sur `/v1/movies`, `/v1/showtimes` et `/v1/cinemas/{id}/showtimes`, tableau `genres` dans leurs corps `search`, `genre` sur les outils MCP. Noms de genres TMDB en français ou en anglais (`Horreur` trouve aussi les films américains et australiens étiquetés `Horror`) et synonymes courants (`jeunesse`, `sci-fi`). Les films sans genre connu sont exclus.

- Classification d’âge : les films portent `certification` (le libellé de leur pays : `U`, `12`, `16` en France, `PG-13`, `R` aux États-Unis, `M`, `MA15+` en Australie) et `minAge` (l’âge minimum légal qu’il implique : 0 pour tous publics, null pour une simple recommandation comme `PG` ou `M`). Filtre `max_age` (`maxAge` dans les corps) sur les mêmes endpoints que `genre` : `max_age=12` garde les films classés 12 et moins, films non classés exclus. Lu dans les dates de sortie TMDB, sinon chez le circuit de cinémas ; les films à l’affiche sont renseignés d’abord, les anciens progressivement.

Ce qu’il faut faire si vous utilisez déjà l’API

- Rien à faire. Si vous validez l’objet `Movie` avec un schéma strict, acceptez les deux nouveaux champs nullables `certification` et `minAge`.

- En Free ou Starter, gérez le `403 plan_required` si vous essayez `genre`, `max_age` ou plusieurs valeurs de `city` / `zip_code` ; une commune ou un code postal par appel reste ouvert à tous les forfaits.

- Si vous fusionniez plusieurs appels pour une liste à l’échelle d’une métropole, un seul appel avec `city=A,B,C` (ou `zip_code`) suffit désormais, avec une seule pagination.

### 2026-11-05 — Cinémas en Australie

L’API couvre désormais l’Australie, après la France et les États-Unis : les cinémas Hoyts, Event Cinemas (Greater Union et BCC inclus) et Palace, environ 120 salles dans tous les États et territoires, avec leurs séances, formats (IMAX, 4DX, 3D) et liens de billetterie. Sans paramètre `country`, les listes renvoient tous les pays, Australie comprise.

- `country=AU` sur `/v1/cinemas`, `/v1/showtimes`, `/v1/movies`, `/v1/movies/{id}/showtimes`, leurs jumelles `search` et les outils MCP.

- Cinémas australiens : `region` contient le code de l’État ou du territoire (`NSW`, `VIC`, `QLD`, `SA`, `WA`, `ACT`, `TAS`, `NT`), `postalCode` le code postal à 4 chiffres, `timezone` l’un de `Australia/Sydney`, `Australia/Brisbane`, `Australia/Adelaide`, `Australia/Darwin`, `Australia/Perth`. `startsAt` reste l’heure locale du cinéma, comme partout.

- Séances australiennes : `version` vaut `VO` ou `VOST` (séance sous-titrée ou en open caption), `UNKNOWN` pour une séance doublée.

- Les films des cinémas australiens ont leurs propres lignes (un `id` par pays, même `tmdbId`), avec titre, synopsis et genres TMDB en anglais.

Ce qu’il faut faire si vous utilisez déjà l’API

- Pour garder exactement votre périmètre actuel, filtrez vos appels de liste avec `country` (`FR`, `US`, ou les deux) : sans lui, les cinémas et séances australiens arrivent désormais avec.

- Si vous validez `country`, `region`, `postalCode` ou `timezone` avec un schéma strict, acceptez `AU`, les codes d’État australiens, les codes postaux à 4 chiffres et les fuseaux `Australia/*`.

### 2026-10-30 — Chercher des cinémas par code postal / ZIP code

Nouveau filtre sur `/v1/cinemas` : `zip_code` (`zipCode` dans le corps de `POST /v1/cinemas/search`, et sur l’outil MCP `search_cinemas`). Il garde les cinémas dont le `postalCode` commence par les chiffres donnés, de 2 à 5 : `zip_code=75005` pour un code, `zip_code=75` pour tout un département français, `zip_code=100` pour une plage de ZIP codes américains. Il se combine avec les autres filtres. Les cinémas sans `postalCode` connu sont exclus.

Ce qu’il faut faire si vous utilisez déjà l’API

- Rien à faire. Si vous convertissiez un code postal en ville ou en point pour chercher, vous pouvez le passer directement.

### 2026-10-29 — Un compte par client : `403 account_suspended`

Quand un compte est créé depuis une connexion qui en a déjà un, son accès à l’API est suspendu : toute requête répond `403` avec le code `account_suspended`, et le compte reçoit un e-mail. Les conditions d’utilisation autorisent un seul compte par client (article 2) ; le compte créé en premier n’est pas concerné.

Ce qu’il faut faire si vous utilisez déjà l’API

- Rien à faire avec un seul compte. Si plusieurs personnes ou sociétés partagent une même connexion (un bureau partagé, par exemple), écrivez à support@api-cinema.com.

### 2026-10-22 — Forfait gratuit : 150 requêtes par semaine, usage non commercial

Le forfait Gratuit passe à 150 requêtes par semaine (au lieu de 250), toutes ses clés d’API confondues, et est réservé aux tests et aux projets non commerciaux (conditions d’utilisation, article 4). Un site ou une application qui génère des revenus ou sert une entreprise, y compris le site d’un cinéma, nécessite un forfait payant (Starter, 12 € par mois, 10 000 requêtes par semaine). Les forfaits payants et les comptes sur devis ne changent pas.

Ce qu’il faut faire si vous utilisez déjà l’API

- Si vous êtes sur le forfait Gratuit, vérifiez votre consommation hebdomadaire dans le tableau de bord : au-delà de 150 requêtes, l’API répond `429` avec `weekly_quota_exceeded` jusqu’au lundi 00:00 UTC.

- Si votre usage est commercial, passez à un forfait payant depuis le tableau de bord.

### 2026-10-22 — `city=Paris` trouve tous les arrondissements

Les cinémas parisiens sont classés par arrondissement (`"city": "Paris 5e Arrondissement"`), donc `city=Paris` ne renvoyait rien. Le filtre couvre désormais Paris et tous ses arrondissements, sur `/v1/cinemas`, `/v1/showtimes` et leurs variantes `search` ; un arrondissement seul (`city=Paris 5e Arrondissement`) marche toujours. Les autres villes gardent une comparaison exacte.

Ce qu’il faut faire si vous utilisez déjà l’API

- Si vous contourniez le problème en listant les arrondissements ou en cherchant autour d’un point, vous pouvez passer à `city=Paris`.

### 2026-10-19 — Une semaine de séances passées

Les séances passées sont désormais gardées 7 jours : un `date` ou un `from` antérieur à une semaine ne renvoie rien pour les jours d’avant. Les séances à venir et la synchronisation `updated_since` ne changent pas ; les séances passées disparaissent simplement après une semaine, sans entrée de retrait.

Ce qu’il faut faire si vous utilisez déjà l’API

- Si vous avez besoin d’un historique plus long, enregistrez les séances de votre côté au fil de vos imports.

### 2026-09-27 — Réponses plus rapides, nouvelle base de données

L’API tourne maintenant sur une nouvelle base de données. Les requêtes lourdes sont bien plus rapides (films à l’affiche dans un pays, toutes les séances d’un film : de 2 à 7 fois), les autres aussi rapides ou plus. Les réponses ne changent pas, avec deux petites améliorations : la recherche `q` ignore désormais aussi la casse des lettres accentuées (un nom accentué en majuscules trouve son écriture en minuscules), et les films de même titre sont toujours listés dans le même ordre. Une clé d’API révoquée est maintenant refusée dans la minute plutôt qu’immédiatement.

### 2026-09-24 — Conditions d’utilisation

L’API a désormais des conditions d’utilisation publiées, en lien en haut de cette page et dans `info.termsOfService` de l’OpenAPI. Elles formalisent ce qui était déjà attendu : un compte par client, des clés d’API gardées côté serveur et jamais partagées, pas de revente ni de redistribution en masse des données, et pas de contournement des quotas par des clés ou des comptes supplémentaires.

Ce qu’il faut faire si vous utilisez déjà l’API

- Vérifiez que vos clés d’API ne servent que côté serveur (jamais dans une page web ou une application mobile).

- Si vous avez besoin de plus de volume, demandez au support plutôt que d’ajouter des clés ou des comptes.

### 2026-09-24 — Quota hebdomadaire par compte

Un compte peut maintenant avoir un quota de requêtes hebdomadaire (lundi 00:00 UTC → dimanche, toutes ses clés d’API confondues). S’il en a un, les réponses portent `X-Weekly-Quota-Limit`, `X-Weekly-Quota-Remaining` et `X-Weekly-Quota-Reset`, et au-delà du quota l’API répond `429` avec le code `weekly_quota_exceeded`. Rien ne change pour les comptes sans quota hebdomadaire.

Ce qu’il faut faire si vous utilisez déjà l’API

- Si vous gérez les réponses `429`, attendez-vous aussi au code `weekly_quota_exceeded` : son `Retry-After` peut durer plusieurs jours.

### 2026-09-23 — Recherche JSON (POST)

Chaque liste avec filtres a désormais une jumelle `POST …/search` qui prend ses filtres dans un corps JSON, avec des valeurs typées et des noms en camelCase (`tmdbId`, `near: { lat, lng, radiusKm }`, `include: ["movie"]`…) : plus de longues URL à construire. Même réponse, même pagination (`cursor`), même quota ; les clés inconnues sont refusées (400).

GET (paramètres d’URL)
POST (corps JSON)

`/v1/showtimes`
`/v1/showtimes/search`

`/v1/cinemas`
`/v1/cinemas/search`

`/v1/movies`
`/v1/movies/search`

`/v1/cinemas/{id}/showtimes`
`/v1/cinemas/{id}/showtimes/search`

`/v1/movies/{id}/showtimes`
`/v1/movies/{id}/showtimes/search`

### 2026-09-23 — Séances par identifiant TMDB ou Allociné

`/v1/showtimes` et `/v1/movies` acceptent `tmdb_id` et `allocine_id` (l’identifiant de `allocine.fr/film/fichefilm_gen_cfilm=<id>.html`) : toutes les séances d’un film, quel que soit le titre publié par chaque cinéma. `allocine_id` trouve aussi les séances lues sur d’autres sources une fois le film rapproché sur TMDB. Les films exposent un nouveau champ `allocineId` (renseigné quand le film a été lu sur Allociné).

### 2026-09-23 — Cinémas aux États-Unis

L’API couvre désormais les cinémas des États-Unis en plus de la France. Sans paramètre `country`, les listes renvoient les deux pays : `/v1/cinemas`, `/v1/showtimes`, `/v1/movies` et `/v1/movies/{id}/showtimes` incluent les cinémas et séances américains.

- Nouveau filtre `country` (`FR` ou `US`) sur ces quatre listes, et dans les outils MCP.

- Nouveaux champs de cinéma : `country` et `timezone` (zone IANA, par exemple `America/New_York`). Aux États-Unis, `region` contient le code de l’État (`NY`) et `postalCode` le ZIP code.

- `startsAt` reste une heure locale sans décalage, mais c’est désormais l’heure locale du cinéma (`cinema.timezone`), et plus toujours Europe/Paris.

- Sans `date` ni `from`, « maintenant » et « aujourd’hui » sont évalués dans le fuseau de chaque cinéma. `date`, `from` et `to` se lisent à l’heure locale de chaque cinéma.

- Hors de France, `cncId`, `inseeCode`, `department` et `artEtEssai` valent `null`.

- Séances américaines : `version` vaut `VO` (version originale) ou `VOST` (sous-titrée), `UNKNOWN` pour une séance doublée.

- Les films des cinémas américains ont leurs propres lignes, séparées des françaises, avec titre, synopsis et genres TMDB en anglais. Un film projeté dans les deux pays a donc un `id` par pays et le même `tmdbId`.

Ce qu’il faut faire si vous utilisez déjà l’API

- Pour garder exactement votre périmètre actuel, ajoutez `country=FR` à vos appels de listes (cinémas, séances, films, séances d’un film). Les appels par id (`/v1/cinemas/{id}`, `/v1/movies/{id}`) ne changent pas.

- Pour convertir `startsAt` en instant (UTC, affichage dans un autre fuseau), utilisez `cinema.timezone` au lieu de supposer Europe/Paris.

- Si votre code lit `cncId`, `inseeCode`, `department` ou `artEtEssai`, acceptez `null` pour les cinémas hors de France.

- Si vous regroupez les films, utilisez `tmdbId` plutôt que `id` ou le titre (un `id` par pays).

- Si vous validez `country` ou `timezone` avec un schéma strict, ajoutez ces deux champs.

## Versions

L’URL porte la version majeure (`/v1/…`) ; le sélecteur en haut de la référence interactive montre la documentation de chaque version, la plus récente par défaut.

- Les ajouts (nouvelles routes, nouveaux paramètres facultatifs, nouveaux champs de réponse) arrivent dans toutes les versions maintenues sans changement de version : ignorez les champs que vous ne connaissez pas.

- Un changement incompatible (autre comportement par défaut, champ supprimé ou renommé, validation plus stricte) ouvre une nouvelle version majeure ; votre version actuelle ne change pas.

- Une version remplacée reste servie au moins 6 mois. Ses réponses portent alors les en-têtes `Deprecation`, `Sunset` (dernier jour de service) et `Link: <…>; rel="successor-version"`.

Version
Sortie
Statut

`/v1` (cette page)
2026-09-15
actuelle

## Versions de langue

`version` indique dans quelle langue une séance est projetée. Un même code a le même sens dans tous les pays ; certains n’existent que dans un seul.

`version`
Signification
Pays

`VF`
Version française : film francophone ou doublage français
France

`VFST`
Version française sous-titrée en français pour les sourds et malentendants (SME)
France

`VO`
Version originale, sans sous-titres ; aussi un film dans la langue du pays hors de France (un film allemand en Allemagne)
tous (le cas courant aux États-Unis et en Australie)

`VOST`
Version originale sous-titrée dans la langue du pays (VOSTFR en France, OmU en Allemagne, sous-titrée ou en open caption ailleurs)
tous

`DUB`
Doublée dans la langue du pays, hors de France (doublage allemand : Synchronfassung)
Allemagne

`UNKNOWN`
Le cinéma ne le précise pas ; aussi les séances doublées au Royaume-Uni, aux États-Unis et en Australie
tous

- Un doublage allemand vaut `DUB`, jamais `VF` : `VF` veut toujours dire français. Un film en langue allemande en Allemagne vaut `VO`.

- Version originale, quel que soit le pays : `VO` ou `VOST` (une `version` par appel).

- D’autres valeurs pourront s’ajouter : traitez une valeur inconnue comme `UNKNOWN`.

### Langue parlée et langue des sous-titres

`version` dit comment un film est projeté, pas dans quelle langue : une `VO` peut être anglaise, allemande, japonaise… Deux champs le disent, en codes ISO 639-1 (`en`, `de`, `fr`, `ja`…) :

- `audioLanguage` : la langue parlée à l’écran. `fr` pour `VF` et `VFST`, la langue du pays pour `DUB` (`de` en Allemagne), la langue originale du film pour `VO` et `VOST` (`movie.originalLanguage`, d’après TMDB), sauf si le cinéma en indique une autre (une séance en ukrainien en Allemagne : `uk`). Null si inconnue.

- `subtitleLanguage` : la langue des sous-titres, null sans sous-titres. Une `VOST` est sous-titrée dans la langue du pays (`fr` en France, `de` en Allemagne, `en` aux États-Unis et en Australie), une `VFST` en français.

Séance
`version`
`audioLanguage`
`subtitleLanguage`

Film anglais à Paris, sous-titré
`VOST`
`en`
`fr`

Film anglais à Berlin, doublé en allemand
`DUB`
`de`
null

Film anglais à Berlin, en version originale
`VO`
`en`
null

Film allemand à Berlin
`VO`
`de`
null

Film français à Berlin, sous-titré en allemand (OmU)
`VOST`
`fr`
`de`

Film anglais à New York
`VO`
`en`
null

Filtrez avec `audio_language` (`audioLanguage` dans les corps JSON) : `version=VO&audio_language=en` garde les VO anglaises sans sous-titres, `audio_language=en` seul garde aussi les sous-titrées.

TerminalCopier
```
curl "https://api.api-cinema.com/v1/showtimes?country=DE&city=Berlin&audio_language=en&include=movie,cinema" -H "Authorization: Bearer ac_live_…"
```

## Import complet des séances

- Parcourez `GET /v1/showtimes` avec `limit=1000` et `cursor` (le `meta.nextCursor` de la page précédente).

- `include` choisit les objets embarqués : `movie,cinema` par défaut, `include=movie` ou `include=` (vide) pour des pages bien plus légères. `movieId` et `cinemaId` sont toujours là : chargez films et cinémas une fois, à part.

- Regroupez un film par `movie.tmdbId` : deux cinémas publiant des titres différents donnent deux `movie.id` pour le même `tmdbId`. `movie.titleSource` vaut `tmdb` ou `raw` ; `GET /v1/movies/unmatched` liste les films à l’affiche encore sans `tmdbId`.

- `cinema.programmeCheckedAt` est la dernière lecture réussie du programme du cinéma : au-delà de 2 jours, il peut être dépassé.

- `showtime.id` est stable : une séance garde son id tant que son cinéma, son film, son heure et sa version ne changent pas.

## Recherche JSON

Plutôt qu’une longue URL, envoyez les filtres dans un corps JSON (noms en camelCase, valeurs typées) : chaque liste a sa jumelle `POST …/search` (`/v1/showtimes/search`, `/v1/cinemas/search`, `/v1/movies/search`, `/v1/cinemas/{id}/showtimes/search`, `/v1/movies/{id}/showtimes/search`). Réponse, pagination et quota sont les mêmes qu’avec `GET`.

JavaScriptCopier
```
const res = await fetch('https://api.api-cinema.com/v1/showtimes/search', {
 method: 'POST',
 headers: { 'Authorization': 'Bearer ac_live_…', 'Content-Type': 'application/json' },
 body: JSON.stringify({
 country: 'FR',
 allocineId: '1000013045',
 near: { lat: 45.764, lng: 4.8357, radiusKm: 5 },
 from: '2026-09-25T18:00',
 to: '2026-09-26',
 version: 'VOST',
 include: ['movie'],
 limit: 100,
 }),
})
const { data, meta } = await res.json() // page suivante : même corps + cursor: meta.nextCursor
```

## Synchronisation incrémentale

- Import complet : parcourez `GET /v1/showtimes` et gardez le `meta.syncedAt` de la première page.

- Ensuite : `GET /v1/showtimes?updated_since=<syncedAt>` (mêmes filtres `from`/`to`…) ne renvoie que les séances ajoutées, modifiées ou retirées depuis, triées par `updatedAt`, avec le même `cursor`. Gardez à nouveau le `meta.syncedAt` de sa première page.

- Une séance avec `removedAt` renseigné n’est plus publiée par le cinéma (annulée ou retirée) : supprimez-la de votre côté. Les listes normales ne renvoient jamais une séance retirée.

- `GET /v1/movies?updated_since=…` donne les films modifiés (rapprochement TMDB, titre, synopsis).

Pour les comptes ouverts à partir du 16 novembre 2026, `updated_since` sur les séances vient avec le forfait Pro et au-dessus (`403 plan_required` avec une clé Gratuit ou Starter), comme les recherches `near` au-delà de 10 km. Les comptes ouverts avant gardent les deux sur tous les forfaits.

`syncedAt` est pris quelques minutes avant la requête : une séance peut arriver deux fois, appliquez les changements par `id`. Les séances retirées sont gardées 30 jours : au-delà sans synchronisation, refaites un import complet.

## Limites de débit

Chaque clé d’API a un quota de requêtes par fenêtre de 60 secondes, fixé par son offre. Les fenêtres commencent à chaque minute pleine (hh:mm:00).

Offre
Requêtes par minute, par clé

Standard
60

Pro
600

Chaque réponse authentifiée donne le décompte exact de la clé :

HTTPCopier
```
X-RateLimit-Limit: 60
X-RateLimit-Remaining: 41
X-RateLimit-Reset: 23
RateLimit-Policy: "standard";q=60;w=60
RateLimit: "standard";r=41;t=23
```

`X-RateLimit-Remaining` compte la requête en cours ; `X-RateLimit-Reset` est le nombre de secondes avant la fenêtre suivante. Les deux dernières lignes suivent le brouillon IETF RateLimit header fields.

Au-delà du quota, l’API répond `429 Too Many Requests` avec `Retry-After` (secondes avant la fenêtre suivante) et `X-RateLimit-Remaining: 0`. Le corps détaille la limite :

JSONCopier
```
{
 "error": {
 "code": "rate_limited",
 "message": "Rate limit exceeded: 60 requests per 60 s for this API key. Retry in 23 s.",
 "details": { "limit": 60, "windowSeconds": 60, "retryAfterSeconds": 23, "plan": "standard" }
 }
}
```

Attendez `Retry-After` avant de réessayer : les requêtes refusées comptent aussi dans la fenêtre. Pour un quota plus élevé, contactez le support depuis le tableau de bord : répartir les requêtes sur plusieurs clés ou comptes pour le contourner enfreint les conditions d’utilisation.

### Quota hebdomadaire

Certains comptes ont aussi un quota hebdomadaire, fixé par leur offre : un nombre de requêtes par semaine (lundi 00:00 UTC → dimanche), toutes les clés d’API du compte confondues. Quand votre compte en a un, chaque réponse porte :

HTTPCopier
```
X-Weekly-Quota-Limit: 10000
X-Weekly-Quota-Remaining: 8412
X-Weekly-Quota-Reset: 302400
```

`X-Weekly-Quota-Remaining` compte la requête en cours ; `X-Weekly-Quota-Reset` est le nombre de secondes avant lundi 00:00 UTC. Au-delà du quota, l’API répond `429` avec le code `weekly_quota_exceeded` et un `Retry-After` égal à ce délai ; les requêtes refusées ne comptent pas. Sans quota hebdomadaire, ces en-têtes sont absents.

## Parcourir toutes les séances

Les listes de séances (`/v1/showtimes`, `/v1/cinemas/{id}/showtimes`, `/v1/movies/{id}/showtimes`) acceptent `limit` jusqu’à 1000. Pour les comptes ouverts à partir du 16 novembre 2026, ce maximum dépend du forfait : 50 en Gratuit, 100 en Starter, 500 en Pro, 1000 en Business. Un `limit` plus grand est ramené à ce maximum, sans erreur : `meta.limit` donne la taille réellement appliquée, et `meta.nextCursor` la suite. Pour tout parcourir, suivez le curseur plutôt qu’`offset` : l’ordre est stable (`startsAt` puis `id`) et chaque page répond aussi vite que la première.

TerminalCopier
```
curl "https://api.api-cinema.com/v1/showtimes?from=2026-09-16&to=2026-09-30&limit=1000" -H "Authorization: Bearer ac_live_…"
# meta.nextCursor = "WyIyMDI2LTA5LTE2VDE0OjAwOjAwIiwiLi4uIl0"
curl "https://api.api-cinema.com/v1/showtimes?from=2026-09-16&to=2026-09-30&limit=1000&cursor=WyIyMDI2LTA5LTE2VDE0OjAwOjAwIiwiLi4uIl0" -H "Authorization: Bearer ac_live_…"
```

Recommencez avec les mêmes filtres jusqu’à ce que `meta.nextCursor` vaille `null`. `meta.total` n’est calculé que sur la première page (sans curseur). Le curseur ne se combine ni avec `offset` ni avec `near`.

## Serveur MCP

L’API est aussi disponible comme serveur MCP (Streamable HTTP), pour interroger les séances depuis Claude, Cursor ou tout client compatible. Le serveur prend la même clé d’API que l’API REST ; chaque appel d’outil compte comme une requête et suit la limite de débit de la clé.

Adresse : `https://api.api-cinema.com/mcp`

Claude Code

TerminalCopier
```
claude mcp add --transport http api-cinema https://api.api-cinema.com/mcp --header "Authorization: Bearer ac_live_…"
```

Cursor, un `.mcp.json` de projet et les autres clients configurés en JSON

JSONCopier
```
{
 "mcpServers": {
 "api-cinema": {
 "type": "http",
 "url": "https://api.api-cinema.com/mcp",
 "headers": { "Authorization": "Bearer ac_live_…" }
 }
 }
}
```

Claude Desktop

Son fichier de configuration ne lance que des serveurs locaux, et ses connecteurs personnalisés s’authentifient en OAuth : passez par le pont mcp-remote, qui transmet chaque appel avec la clé (Node.js 20 ou plus récent).

JSONCopier
```
{
 "mcpServers": {
 "api-cinema": {
 "command": "npx",
 "args": ["-y", "mcp-remote", "https://api.api-cinema.com/mcp", "--header", "Authorization:${AUTH_HEADER}"],
 "env": { "AUTH_HEADER": "Bearer ac_live_…" }
 }
 }
}
```

Outils disponibles (lecture seule, 20 résultats par défaut)

- `search_showtimes` : Séances de cinéma à venir en France, en Allemagne, au Royaume-Uni, aux États-Unis et en Australie, filtrées par pays, par film (movie_id, identifiant TMDB ou Allociné), par genre et classification d’âge (forfait Pro et au-dessus), par commune ou code postal (un, ou plusieurs avec le forfait Pro et au-dessus), par distance autour d’un point, par jour ou plage horaire, par version, par format de salle (IMAX, Dolby, 4DX…, forfait Pro et au-dessus), par cinéma (un identifiant, ou plusieurs avec le forfait Pro et au-dessus) et par accessibilité (audiodescription, sous-titres SME…). Chaque résultat inclut le film et le cinéma.

- `search_cinemas` : Cinémas en France, en Allemagne, au Royaume-Uni, aux États-Unis et en Australie par pays, commune ou code postal / ZIP code (un ou plusieurs), nom, ou autour d’un point (triés par distance, avec distanceKm), éventuellement seulement ceux accessibles en fauteuil, proposant l’audiodescription ou accueillant des séances scolaires.

- `get_cinema` : Fiche d’un cinéma (adresse, coordonnées, écrans, site, billetterie, accessibilité) par id ou slug.

- `cinema_showtimes` : Programme d’un cinéma, par id ou slug, éventuellement filtré par genre, classification d’âge ou accessibilité. Aujourd’hui par défaut.

- `search_movies` : Films par titre (sans tenir compte des accents ni de la casse), genre ou classification d’âge. playing à true pour ne garder que les films avec des séances à venir, et country pour se limiter à un pays. Chaque film porte sa classification et son âge minimum quand ils sont connus.

- `movie_showtimes` : Séances à venir d’un film, éventuellement dans un pays, une ou plusieurs communes ou codes postaux, ou autour d’un point, éventuellement seulement les séances accessibles. Obtenez le movie_id avec search_movies.

## Routes

### Cinémas
GET /v1/cinemas

#### Lister les cinémas
ParamètreTypeDescription
cityquerystringFacultatif. Nom exact de la commune ; `Paris` inclut aussi ses arrondissements. Plusieurs noms séparés par des virgules (`Bordeaux,Pessac,Talence` pour une métropole et ses communes membres) : l’une ou l’autre ; 50 au plus, forfait Pro et au-dessus. Exemple : `Lyon`.
zip_codequerystringFacultatif. Le code postal (FR, DE, AU, UK) ou ZIP code (US) commence par : `75005` pour un code, `75` pour tout un département français, `100` pour une plage de ZIP codes américains, 2 à 5 chiffres ; au Royaume-Uni un code postal, un district ou une zone, sans distinction de casse (`SW1A 1AA`, `SW1A`, `SW`). Plusieurs valeurs séparées par des virgules (`33000,33700`) : l’une ou l’autre ; 50 au plus, forfait Pro et au-dessus. Exemple : `75005`.
qquerystringFacultatif. Recherche par nom : chaque mot doit se trouver dans le nom ou dans la commune du cinéma, sans tenir compte de la casse ni des accents (`pathe rennes` et `Pathé Rennes` trouvent le même cinéma). Exemple : `pathé rennes`.
activequery"true" | "false"Facultatif. true par défaut.
wheelchairquery"true"Facultatif. Forfait Pro et au-dessus. Uniquement les cinémas dont l’accès en fauteuil roulant est connu comme `yes` (`accessibility.wheelchair`). Exemple : `true`.
audio_descriptionquery"true"Facultatif. Forfait Pro et au-dessus. Uniquement les cinémas qui proposent l’audiodescription (`accessibility.audioDescription` `permanent`, `occasional` ou `app`). Exemple : `true`.
school_screeningsquery"true"Facultatif. Forfait Pro et au-dessus. Uniquement les cinémas connus pour accueillir des séances scolaires (`schoolScreenings` `yes`). Exemple : `true`.
countryquery"FR" | "US" | "AU" | "DE" | "GB"Facultatif. Uniquement les cinémas de ce pays (ISO 3166-1 alpha-2). Par défaut : tous les pays. Exemple : `FR`.
nearquerystringFacultatif. Point central "lat,lng". Exemple : `48.8566,2.3522`.
radius_kmquerynumberFacultatif. Rayon autour de `near`, 10 par défaut. Exemple : `5`.
limitqueryintegerFacultatif. Exemple : `50`.
offsetqueryinteger | nullFacultatif. Exemple : `0`.

Réponse : CinemaList

POST /v1/cinemas/search

#### Chercher des cinémas avec un corps JSON
Mêmes filtres et résultats que `GET /v1/cinemas`, envoyés dans un corps JSON (valeurs typées, noms en camelCase). Lecture seule.
Corps JSON : CinemaSearch · Réponse : CinemaList

GET /v1/cinemas/{id}

#### Un cinéma par son id ou son slug
ParamètreTypeDescription
id*pathstring`id` ou `slug` du cinéma, tels que renvoyés par `GET /v1/cinemas` (ou `cinemaId` / `cinema.id` d’une séance)

Réponse : Cinema

GET /v1/cinemas/{id}/showtimes

#### Les séances d’un cinéma (aujourd’hui par défaut)
ParamètreTypeDescription
id*pathstring`id` ou `slug` du cinéma, tels que renvoyés par `GET /v1/cinemas` (ou `cinemaId` / `cinema.id` d’une séance)
datequerystringFacultatif. Journée entière, YYYY-MM-DD, à l’heure locale de chaque cinéma. Exemple : `2026-09-15`.
fromquerystringFacultatif. YYYY-MM-DD ou YYYY-MM-DDTHH:MM, à l’heure locale de chaque cinéma. Par défaut : maintenant, dans le fuseau de chaque cinéma. Exemple : `2026-09-15T18:00`.
toquerystringFacultatif. YYYY-MM-DD ou YYYY-MM-DDTHH:MM, à l’heure locale de chaque cinéma. Exemple : `2026-09-16`.
upcomingquery"true" | "false"Facultatif. Uniquement les séances pas encore commencées (à l’heure actuelle de chaque cinéma), quoi que disent `date` ou `from` : `date=2026-11-05&upcoming=true` = le reste de la journée. Sans `date` / `from`, la liste part déjà de maintenant. Exemple : `true`.
versionquery"VF" | "VO" | "VOST" | "VFST" | "DUB" | "UNKNOWN"Facultatif. Uniquement les séances dans cette version de langue (voir le champ `version`) : `VOST` version originale sous-titrée, `VO` version originale, `VF` / `VFST` version française (France), `DUB` doublée dans la langue du pays hors de France (doublage allemand en Allemagne, jamais `VF`). Exemple : `VOST`.
audio_languagequerystringFacultatif. Uniquement les séances dont la langue parlée (`audioLanguage`) est ce code ISO 639-1 : `en` garde les VO anglaises (VO et VOST), `de` les doublages et films allemands, `fr` les versions et films français. Les séances de langue inconnue sont exclues. Exemple : `en`.
formatquerystringFacultatif. Forfait Pro et au-dessus. Seulement les séances dans l’un de ces formats de salle, séparés par des virgules (`format=IMAX,DOLBY`) : `2D`, `3D`, `IMAX`, `4DX`, `DOLBY`, `SCREENX`, `RPX`, `XD`, `PLF`, `UNKNOWN`. Exemple : `DOLBY`.
accessibilityquerystringFacultatif. Forfait Pro et au-dessus. Uniquement les séances que le cinéma signale avec chacun de ces codes d’accessibilité, séparés par des virgules : `audio_description`, `hard_of_hearing_subtitles`, `sign_language`, `hearing_loop`, `relaxed`. Les séances dont l’accessibilité est inconnue sont exclues. Exemple : `audio_description`.
genrequerystringFacultatif. Forfait Pro et au-dessus. Noms de genres séparés par des virgules, l’un ou l’autre : noms TMDB en français, en anglais ou en allemand (`Horreur` trouve aussi les films étiquetés `Horror`, `Comédie` ceux étiquetés `Comedy` ou `Komödie`), plus les synonymes courants (`jeunesse`, `sci-fi`). Les films sans genre connu sont exclus ; 50 au plus. Exemple : `Animation,Familial`.
max_agequeryinteger | nullFacultatif. Forfait Pro et au-dessus. Uniquement les films dont l’âge minimum légal (`minAge`) est connu et inférieur ou égal : `0` ne garde que les films tous publics, `12` aussi ceux classés 10 et 12 en France ou PG-13 aux États-Unis. Les films non classés et les simples recommandations (`PG`, `M`) sont exclus. Exemple : `12`.
includequerystringFacultatif. Objets à embarquer, séparés par des virgules : `movie`, `cinema`. Par défaut `movie,cinema` ; `include=` (vide) ne renvoie que `movieId` / `cinemaId`, pour des pages bien plus légères lors des imports complets. Exemple : `movie`.
limitqueryintegerFacultatif. Taille de page, jusqu’à 1000 ou la taille de page de votre forfait si elle est plus basse (une valeur plus grande y est ramenée, voir `meta.limit`). Exemple : `1000`.
offsetqueryinteger | nullFacultatif. Lignes à sauter. Pour les pages lointaines, parcourez plutôt avec `cursor`. Exemple : `0`.
cursorquerystringFacultatif. `meta.nextCursor` de la page précédente. Parcourt tout le résultat dans un ordre stable (startsAt, id) ; incompatible avec `offset` et `near`.

Réponse : ShowtimeList

POST /v1/cinemas/{id}/showtimes/search

#### Les séances d’un cinéma avec un corps JSON (aujourd’hui par défaut)
Mêmes filtres et résultats que `GET /v1/cinemas/{id}/showtimes`, envoyés dans un corps JSON (valeurs typées, noms en camelCase). Lecture seule.
ParamètreTypeDescription
id*pathstring`id` ou `slug` du cinéma, tels que renvoyés par `GET /v1/cinemas` (ou `cinemaId` / `cinema.id` d’une séance)

Corps JSON : CinemaShowtimeSearch · Réponse : ShowtimeList

### Séances
GET /v1/showtimes

#### Chercher des séances (à venir à partir de maintenant par défaut)
ParamètreTypeDescription
cityquerystringFacultatif. Nom exact de la commune ; `Paris` inclut aussi ses arrondissements. Plusieurs noms séparés par des virgules (`Bordeaux,Pessac,Talence` pour une métropole et ses communes membres) : l’une ou l’autre ; 50 au plus, forfait Pro et au-dessus. Exemple : `Lyon`.
zip_codequerystringFacultatif. Le code postal (FR, DE, AU, UK) ou ZIP code (US) commence par : `75005` pour un code, `75` pour tout un département français, `100` pour une plage de ZIP codes américains, 2 à 5 chiffres ; au Royaume-Uni un code postal, un district ou une zone, sans distinction de casse (`SW1A 1AA`, `SW1A`, `SW`). Plusieurs valeurs séparées par des virgules (`33000,33700`) : l’une ou l’autre ; 50 au plus, forfait Pro et au-dessus. Exemple : `75005`.
cinema_idquerystringFacultatif. Seulement les séances de ce cinéma (id). Plusieurs id, séparés par des virgules : l’un ou l’autre ; 50 au plus, forfait Pro et au-dessus. Exemple : `cnc_188341,cnc_723760`.
movie_idquerystringFacultatif.
tmdb_idqueryintegerFacultatif. Identifiant The Movie Database : toutes les séances de ce film, quels que soient le titre publié par chaque cinéma ou le pays. Exemple : `1368337`.
allocine_idquerystringFacultatif. Identifiant Allociné du film, comme dans allocine.fr/film/fichefilm_gen_cfilm=.html : toutes les séances de ce film (y compris celles lues sur d’autres sources, une fois le film rapproché sur TMDB). Exemple : `1000013045`.
genrequerystringFacultatif. Forfait Pro et au-dessus. Noms de genres séparés par des virgules, l’un ou l’autre : noms TMDB en français, en anglais ou en allemand (`Horreur` trouve aussi les films étiquetés `Horror`, `Comédie` ceux étiquetés `Comedy` ou `Komödie`), plus les synonymes courants (`jeunesse`, `sci-fi`). Les films sans genre connu sont exclus ; 50 au plus. Exemple : `Animation,Familial`.
max_agequeryinteger | nullFacultatif. Forfait Pro et au-dessus. Uniquement les films dont l’âge minimum légal (`minAge`) est connu et inférieur ou égal : `0` ne garde que les films tous publics, `12` aussi ceux classés 10 et 12 en France ou PG-13 aux États-Unis. Les films non classés et les simples recommandations (`PG`, `M`) sont exclus. Exemple : `12`.
countryquery"FR" | "US" | "AU" | "DE" | "GB"Facultatif. Uniquement les cinémas de ce pays (ISO 3166-1 alpha-2). Par défaut : tous les pays. Exemple : `FR`.
nearquerystringFacultatif. Point central "lat,lng". Exemple : `48.8566,2.3522`.
radius_kmquerynumberFacultatif. Rayon autour de `near`, 10 par défaut. Exemple : `5`.
datequerystringFacultatif. Journée entière, YYYY-MM-DD, à l’heure locale de chaque cinéma. Exemple : `2026-09-15`.
fromquerystringFacultatif. YYYY-MM-DD ou YYYY-MM-DDTHH:MM, à l’heure locale de chaque cinéma. Par défaut : maintenant, dans le fuseau de chaque cinéma. Exemple : `2026-09-15T18:00`.
toquerystringFacultatif. YYYY-MM-DD ou YYYY-MM-DDTHH:MM, à l’heure locale de chaque cinéma. Exemple : `2026-09-16`.
upcomingquery"true" | "false"Facultatif. Uniquement les séances pas encore commencées (à l’heure actuelle de chaque cinéma), quoi que disent `date` ou `from` : `date=2026-11-05&upcoming=true` = le reste de la journée. Sans `date` / `from`, la liste part déjà de maintenant. Exemple : `true`.
versionquery"VF" | "VO" | "VOST" | "VFST" | "DUB" | "UNKNOWN"Facultatif. Uniquement les séances dans cette version de langue (voir le champ `version`) : `VOST` version originale sous-titrée, `VO` version originale, `VF` / `VFST` version française (France), `DUB` doublée dans la langue du pays hors de France (doublage allemand en Allemagne, jamais `VF`). Exemple : `VOST`.
audio_languagequerystringFacultatif. Uniquement les séances dont la langue parlée (`audioLanguage`) est ce code ISO 639-1 : `en` garde les VO anglaises (VO et VOST), `de` les doublages et films allemands, `fr` les versions et films français. Les séances de langue inconnue sont exclues. Exemple : `en`.
formatquerystringFacultatif. Forfait Pro et au-dessus. Seulement les séances dans l’un de ces formats de salle, séparés par des virgules (`format=IMAX,DOLBY`) : `2D`, `3D`, `IMAX`, `4DX`, `DOLBY`, `SCREENX`, `RPX`, `XD`, `PLF`, `UNKNOWN`. Exemple : `DOLBY`.
accessibilityquerystringFacultatif. Forfait Pro et au-dessus. Uniquement les séances que le cinéma signale avec chacun de ces codes d’accessibilité, séparés par des virgules : `audio_description`, `hard_of_hearing_subtitles`, `sign_language`, `hearing_loop`, `relaxed`. Les séances dont l’accessibilité est inconnue sont exclues. Exemple : `audio_description`.
updated_sincequerystringFacultatif. Synchronisation incrémentale : uniquement les séances ajoutées, modifiées ou retirées depuis cet instant ISO 8601, retirées comprises (`removedAt` renseigné), triées par (updatedAt, id). Passez le `meta.syncedAt` de la première page de votre parcours précédent. Les séances retirées sont gardées 30 jours : synchronisez au moins aussi souvent, ou refaites un parcours complet. Exemple : `2026-09-16T03:00:00Z`.
includequerystringFacultatif. Objets à embarquer, séparés par des virgules : `movie`, `cinema`. Par défaut `movie,cinema` ; `include=` (vide) ne renvoie que `movieId` / `cinemaId`, pour des pages bien plus légères lors des imports complets. Exemple : `movie`.
limitqueryintegerFacultatif. Taille de page, jusqu’à 1000 ou la taille de page de votre forfait si elle est plus basse (une valeur plus grande y est ramenée, voir `meta.limit`). Exemple : `1000`.
offsetqueryinteger | nullFacultatif. Lignes à sauter. Pour les pages lointaines, parcourez plutôt avec `cursor`. Exemple : `0`.
cursorquerystringFacultatif. `meta.nextCursor` de la page précédente. Parcourt tout le résultat dans un ordre stable (startsAt, id) ; incompatible avec `offset` et `near`.

Réponse : ShowtimeList

POST /v1/showtimes/search

#### Chercher des séances avec un corps JSON
Mêmes filtres et résultats que `GET /v1/showtimes`, envoyés dans un corps JSON avec des valeurs typées et des noms en camelCase au lieu d’une longue URL. Lecture seule : rien n’est créé.
Corps JSON : ShowtimeSearch · Réponse : ShowtimeList

### Films
GET /v1/movies

#### Lister les films
ParamètreTypeDescription
qquerystringFacultatif. Recherche dans le titre (sans tenir compte des accents ni de la casse). Exemple : `dune`.
playingquery"true" | "false"Facultatif. Uniquement les films avec des séances à venir (dans `country` s’il est donné).
updated_sincequerystringFacultatif. Uniquement les films modifiés depuis cet instant ISO 8601 (rapprochement TMDB, alias, métadonnées). Exemple : `2026-09-16T03:00:00Z`.
tmdb_idqueryintegerFacultatif. Identifiant The Movie Database : toutes les séances de ce film, quels que soient le titre publié par chaque cinéma ou le pays. Exemple : `1368337`.
allocine_idquerystringFacultatif. Identifiant Allociné du film, comme dans allocine.fr/film/fichefilm_gen_cfilm=.html : toutes les séances de ce film (y compris celles lues sur d’autres sources, une fois le film rapproché sur TMDB). Exemple : `1000013045`.
genrequerystringFacultatif. Forfait Pro et au-dessus. Noms de genres séparés par des virgules, l’un ou l’autre : noms TMDB en français, en anglais ou en allemand (`Horreur` trouve aussi les films étiquetés `Horror`, `Comédie` ceux étiquetés `Comedy` ou `Komödie`), plus les synonymes courants (`jeunesse`, `sci-fi`). Les films sans genre connu sont exclus ; 50 au plus. Exemple : `Animation,Familial`.
max_agequeryinteger | nullFacultatif. Forfait Pro et au-dessus. Uniquement les films dont l’âge minimum légal (`minAge`) est connu et inférieur ou égal : `0` ne garde que les films tous publics, `12` aussi ceux classés 10 et 12 en France ou PG-13 aux États-Unis. Les films non classés et les simples recommandations (`PG`, `M`) sont exclus. Exemple : `12`.
countryquery"FR" | "US" | "AU" | "DE" | "GB"Facultatif. Uniquement les cinémas de ce pays (ISO 3166-1 alpha-2). Par défaut : tous les pays. Exemple : `FR`.
limitqueryintegerFacultatif. Exemple : `50`.
offsetqueryinteger | nullFacultatif. Exemple : `0`.

Réponse : MovieList

POST /v1/movies/search

#### Chercher des films avec un corps JSON
Mêmes filtres et résultats que `GET /v1/movies`, envoyés dans un corps JSON (valeurs typées, noms en camelCase). Lecture seule.
Corps JSON : MovieSearch · Réponse : MovieList

GET /v1/movies/unmatched

#### Films à l’affiche sans rapprochement TMDB, les plus programmés d’abord
Films à venir dont le `tmdbId` est encore null, triés par nombre de séances à venir : pour suivre le rapprochement TMDB dans le temps.
ParamètreTypeDescription
limitqueryintegerFacultatif. Exemple : `50`.
offsetqueryinteger | nullFacultatif. Exemple : `0`.

Réponse : UnmatchedMovieList

GET /v1/movies/{id}

#### Un film
ParamètreTypeDescription
id*pathstring`id` du film (le nôtre), tel que renvoyé par `GET /v1/movies?q=…`, `GET /v1/movies?tmdb_id=…` / `?allocine_id=…`, ou `movieId` d’une séance. Un film peut avoir plusieurs id (un par pays, ou par titre publié tant qu’il n’est pas rapproché sur TMDB) : pour toutes les séances d’un film à partir de son identifiant TMDB ou Allociné, préférez `GET /v1/showtimes?tmdb_id=…` / `?allocine_id=…`

Réponse : Movie

GET /v1/movies/{id}/box-office

#### Box-office quotidien d’un film (forfait Pro et au-dessus)
Recettes nationales quotidiennes du film (États-Unis et Canada), du jour le plus récent au plus ancien, d’après le classement quotidien public de The Numbers. Collectées depuis le 24 novembre 2026, sans historique antérieur. Le box-office par cinéma n’est publié nulle part. Forfait Pro et au-dessus : `403 plan_required` avec une clé Gratuit ou Starter.
ParamètreTypeDescription
id*pathstring`id` du film (le nôtre), tel que renvoyé par `GET /v1/movies?q=…`, `GET /v1/movies?tmdb_id=…` / `?allocine_id=…`, ou `movieId` d’une séance. Un film peut avoir plusieurs id (un par pays, ou par titre publié tant qu’il n’est pas rapproché sur TMDB) : pour toutes les séances d’un film à partir de son identifiant TMDB ou Allociné, préférez `GET /v1/showtimes?tmdb_id=…` / `?allocine_id=…`
fromquerystringFacultatif. Premier jour (AAAA-MM-JJ, inclus). Par défaut : 30 jours avant `to`. Exemple : `2026-11-01`.
toquerystringFacultatif. Dernier jour (AAAA-MM-JJ, inclus). Par défaut : le dernier jour collecté. Exemple : `2026-11-30`.

Réponse : BoxOfficeList

GET /v1/movies/{id}/showtimes

#### Les séances d’un film (à venir à partir de maintenant par défaut)
ParamètreTypeDescription
id*pathstring`id` du film (le nôtre), tel que renvoyé par `GET /v1/movies?q=…`, `GET /v1/movies?tmdb_id=…` / `?allocine_id=…`, ou `movieId` d’une séance. Un film peut avoir plusieurs id (un par pays, ou par titre publié tant qu’il n’est pas rapproché sur TMDB) : pour toutes les séances d’un film à partir de son identifiant TMDB ou Allociné, préférez `GET /v1/showtimes?tmdb_id=…` / `?allocine_id=…`
cityquerystringFacultatif. Nom exact de la commune ; `Paris` inclut aussi ses arrondissements. Plusieurs noms séparés par des virgules (`Bordeaux,Pessac,Talence` pour une métropole et ses communes membres) : l’une ou l’autre ; 50 au plus, forfait Pro et au-dessus. Exemple : `Lyon`.
zip_codequerystringFacultatif. Le code postal (FR, DE, AU, UK) ou ZIP code (US) commence par : `75005` pour un code, `75` pour tout un département français, `100` pour une plage de ZIP codes américains, 2 à 5 chiffres ; au Royaume-Uni un code postal, un district ou une zone, sans distinction de casse (`SW1A 1AA`, `SW1A`, `SW`). Plusieurs valeurs séparées par des virgules (`33000,33700`) : l’une ou l’autre ; 50 au plus, forfait Pro et au-dessus. Exemple : `75005`.
cinema_idquerystringFacultatif. Seulement les séances de ce cinéma (id). Plusieurs id, séparés par des virgules : l’un ou l’autre ; 50 au plus, forfait Pro et au-dessus. Exemple : `cnc_188341,cnc_723760`.
countryquery"FR" | "US" | "AU" | "DE" | "GB"Facultatif. Uniquement les cinémas de ce pays (ISO 3166-1 alpha-2). Par défaut : tous les pays. Exemple : `FR`.
nearquerystringFacultatif. Point central "lat,lng". Exemple : `48.8566,2.3522`.
radius_kmquerynumberFacultatif. Rayon autour de `near`, 10 par défaut. Exemple : `5`.
datequerystringFacultatif. Journée entière, YYYY-MM-DD, à l’heure locale de chaque cinéma. Exemple : `2026-09-15`.
fromquerystringFacultatif. YYYY-MM-DD ou YYYY-MM-DDTHH:MM, à l’heure locale de chaque cinéma. Par défaut : maintenant, dans le fuseau de chaque cinéma. Exemple : `2026-09-15T18:00`.
toquerystringFacultatif. YYYY-MM-DD ou YYYY-MM-DDTHH:MM, à l’heure locale de chaque cinéma. Exemple : `2026-09-16`.
upcomingquery"true" | "false"Facultatif. Uniquement les séances pas encore commencées (à l’heure actuelle de chaque cinéma), quoi que disent `date` ou `from` : `date=2026-11-05&upcoming=true` = le reste de la journée. Sans `date` / `from`, la liste part déjà de maintenant. Exemple : `true`.
versionquery"VF" | "VO" | "VOST" | "VFST" | "DUB" | "UNKNOWN"Facultatif. Uniquement les séances dans cette version de langue (voir le champ `version`) : `VOST` version originale sous-titrée, `VO` version originale, `VF` / `VFST` version française (France), `DUB` doublée dans la langue du pays hors de France (doublage allemand en Allemagne, jamais `VF`). Exemple : `VOST`.
audio_languagequerystringFacultatif. Uniquement les séances dont la langue parlée (`audioLanguage`) est ce code ISO 639-1 : `en` garde les VO anglaises (VO et VOST), `de` les doublages et films allemands, `fr` les versions et films français. Les séances de langue inconnue sont exclues. Exemple : `en`.
formatquerystringFacultatif. Forfait Pro et au-dessus. Seulement les séances dans l’un de ces formats de salle, séparés par des virgules (`format=IMAX,DOLBY`) : `2D`, `3D`, `IMAX`, `4DX`, `DOLBY`, `SCREENX`, `RPX`, `XD`, `PLF`, `UNKNOWN`. Exemple : `DOLBY`.
accessibilityquerystringFacultatif. Forfait Pro et au-dessus. Uniquement les séances que le cinéma signale avec chacun de ces codes d’accessibilité, séparés par des virgules : `audio_description`, `hard_of_hearing_subtitles`, `sign_language`, `hearing_loop`, `relaxed`. Les séances dont l’accessibilité est inconnue sont exclues. Exemple : `audio_description`.
includequerystringFacultatif. Objets à embarquer, séparés par des virgules : `movie`, `cinema`. Par défaut `movie,cinema` ; `include=` (vide) ne renvoie que `movieId` / `cinemaId`, pour des pages bien plus légères lors des imports complets. Exemple : `movie`.
limitqueryintegerFacultatif. Taille de page, jusqu’à 1000 ou la taille de page de votre forfait si elle est plus basse (une valeur plus grande y est ramenée, voir `meta.limit`). Exemple : `1000`.
offsetqueryinteger | nullFacultatif. Lignes à sauter. Pour les pages lointaines, parcourez plutôt avec `cursor`. Exemple : `0`.
cursorquerystringFacultatif. `meta.nextCursor` de la page précédente. Parcourt tout le résultat dans un ordre stable (startsAt, id) ; incompatible avec `offset` et `near`.

Réponse : ShowtimeList

POST /v1/movies/{id}/showtimes/search

#### Les séances d’un film avec un corps JSON (à venir à partir de maintenant par défaut)
Mêmes filtres et résultats que `GET /v1/movies/{id}/showtimes`, envoyés dans un corps JSON (valeurs typées, noms en camelCase). Lecture seule.
ParamètreTypeDescription
id*pathstring`id` du film (le nôtre), tel que renvoyé par `GET /v1/movies?q=…`, `GET /v1/movies?tmdb_id=…` / `?allocine_id=…`, ou `movieId` d’une séance. Un film peut avoir plusieurs id (un par pays, ou par titre publié tant qu’il n’est pas rapproché sur TMDB) : pour toutes les séances d’un film à partir de son identifiant TMDB ou Allociné, préférez `GET /v1/showtimes?tmdb_id=…` / `?allocine_id=…`

Corps JSON : MovieShowtimeSearch · Réponse : ShowtimeList

### Méta
GET /health

#### Vérification de disponibilité
Réponse : Health

## Schémas

### CinemaList
ChampTypeDescription
data*Cinema[]
meta*Meta

### Cinema
ChampTypeDescription
id*string
slug*string
name*string
address*string | null
city*string
country*"FR" | "US" | "AU" | "DE" | "GB"ISO 3166-1 alpha-2
timezone*stringFuseau horaire IANA du cinéma : le `startsAt` de ses séances est une heure locale de ce fuseau
postalCode*string | nullCode postal (FR, DE, AU) ou ZIP code (US)
inseeCode*string | nullFrance uniquement : code INSEE de la commune (CNC) ; renseigné même quand `postalCode` manque
department*string | nullFrance uniquement : code du département (CNC)
region*string | nullRégion (FR), code du Land, par exemple "BY" (DE), ou code de l’État, par exemple "NY" (US), "VIC" (AU)
lat*number | null
lng*number | null
website*string | null
cncId*integer | nullFrance uniquement : identifiant CNC de l’établissement
screens*integer | null
seats*integer | null
artEtEssai*boolean | nullFrance uniquement : classé « Art et Essai »
ticketingUrl*string | null
ticketingLink*string | nullBilletterie du cinéma, par un lien de redirection qui mène toujours à son adresse actuelle : à préférer à `ticketingUrl` dans vos liens. Null quand `ticketingUrl` est null
phonestring | nullTéléphone du cinéma. Forfait Pro et au-dessus pour les comptes ouverts à partir du 16 novembre 2026 (absent avec leurs clés Gratuit et Starter) ; tous les forfaits pour les comptes ouverts avant
emailstring | nullE-mail de contact du cinéma. Forfait Pro et au-dessus pour les comptes ouverts à partir du 16 novembre 2026 (absent avec leurs clés Gratuit et Starter) ; tous les forfaits pour les comptes ouverts avant
schoolScreenings"yes" | "no" | "unknown"Forfait Pro et au-dessus, absent avec les clés Free et Starter. France uniquement. Séances scolaires dans ce cinéma : `yes` quand il publie une page pour les scolaires (voir `schoolPageUrl`) ou qu’il est connu pour en accueillir, `no` quand on sait que non, `unknown` sinon. Aucune page trouvée donne `unknown`, jamais `no`
schoolPageUrlstring | nullForfait Pro et au-dessus, absent avec les clés Free et Starter. Page du site du cinéma consacrée aux séances scolaires (réservation, dispositifs, contact), ou celle de son réseau quand il les gère pour toutes ses salles. Null quand aucune n’est connue
active*boolean
accessibilityobject | nullForfait Pro et au-dessus, absent avec les clés Free et Starter. Accessibilité physique et sensorielle du cinéma. Null tant que rien n’est connu
programmeCheckedAt*string | nullDernière lecture réussie du programme du cinéma (ISO 8601, UTC) ; null s’il n’a jamais été lu. Un programme lu il y a plus de 2 jours peut être dépassé. Les cinémas AMC et Regal sont lus chaque jour pour les clés Pro et Business ; avec une clé Gratuit ou Starter, date de la lecture (au plus tous les 3 jours) dont vous recevez les séances
distanceKmnumberPrésent uniquement avec `near`

### Meta
ChampTypeDescription
limit*integer
offset*integer
totalinteger

### Error
ChampTypeDescription
error*object

### CinemaSearch
ChampTypeDescription
country"FR" | "US" | "AU" | "DE" | "GB"Facultatif. Uniquement les cinémas de ce pays. Par défaut : tous les pays.
citystring | string[]Facultatif. Nom exact de la commune, ou une liste de noms (une métropole et ses communes membres, forfait Pro et au-dessus) dont l’un ou l’autre correspond ; `Paris` inclut aussi ses arrondissements.
qstringFacultatif. Recherche par nom : chaque mot doit se trouver dans le nom ou dans la commune du cinéma, sans tenir compte de la casse ni des accents (`pathe rennes` et `Pathé Rennes` trouvent le même cinéma).
zipCodestring | string[]Facultatif. Le code postal (FR, DE, AU, UK) ou ZIP code (US) commence par : `75005` pour un code, `75` pour tout un département français (2 à 5 chiffres), un code postal, un district ou une zone du Royaume-Uni (`SW1A 1AA`, `SW1A`, `SW`). Une valeur ou une liste (forfait Pro et au-dessus).
activebooleanFacultatif. Cinémas ouverts (par défaut) ou fermés.
wheelchairtrueFacultatif. Forfait Pro et au-dessus. Uniquement les cinémas dont l’accès en fauteuil roulant est connu comme `yes` (`accessibility.wheelchair`).
audioDescriptiontrueFacultatif. Forfait Pro et au-dessus. Uniquement les cinémas qui proposent l’audiodescription (`accessibility.audioDescription` `permanent`, `occasional` ou `app`).
schoolScreeningstrueFacultatif. Forfait Pro et au-dessus. Uniquement les cinémas connus pour accueillir des séances scolaires (`schoolScreenings` `yes`).
nearobjectFacultatif. Point central et rayon (10 km par défaut) ; les résultats portent `distanceKm`.
limitintegerFacultatif.
offsetintegerFacultatif.

### ShowtimeList
ChampTypeDescription
data*Showtime[]
meta*ShowtimeMeta

### Showtime
ChampTypeDescription
id*string
cinemaId*stringToujours présent, même quand `include` omet `cinema`
movieId*stringToujours présent, même quand `include` omet `movie`
startsAt*stringDate et heure locales dans le fuseau du cinéma (`cinema.timezone`), sans décalage
version*"VF" | "VO" | "VOST" | "VFST" | "DUB" | "UNKNOWN"Version de langue : `VF` version française, `VFST` version française sous-titrée pour les sourds et malentendants, `VO` version originale, `VOST` version originale sous-titrée dans la langue du pays, `DUB` doublée dans la langue du pays hors de France (doublage allemand en Allemagne), `UNKNOWN` quand la source ne le dit pas. D’autres valeurs pourront s’ajouter : traiter une valeur inconnue comme `UNKNOWN`
audioLanguage*string | nullLangue parlée de la séance (ISO 639-1 : `en`, `de`, `fr`…), pour distinguer une VO anglaise d’une VO allemande ou française : celle indiquée par le cinéma quand il la précise, sinon `fr` pour `VF` / `VFST`, la langue du pays pour `DUB`, la langue originale du film (`movie.originalLanguage`) pour `VO` / `VOST`. Null si inconnue
subtitleLanguage*string | nullLangue des sous-titres (ISO 639-1), null sans sous-titres ou si inconnue : la langue du pays pour `VOST` (français en France, allemand en Allemagne, anglais aux États-Unis et en Australie), français pour `VFST`, sauf si le cinéma en indique une autre
format*"2D" | "3D" | "IMAX" | "4DX" | "DOLBY" | "SCREENX" | "RPX" | "XD" | "PLF" | "UNKNOWN"Format de projection. Premium : `IMAX`, `DOLBY` (Dolby Cinema), `4DX`, `SCREENX`, `RPX` (Regal Premium Experience), `XD` (Cinemark XD), `PLF` (autres grands écrans premium : PRIME ou XL chez AMC, UltraScreen, ICE…). `3D` = 3D sur écran standard ; la 3D sur écran premium garde le format premium avec `is3d: true`. `2D` quand la source ne précise pas de format. De nouvelles valeurs peuvent s’ajouter : traiter une valeur inconnue comme `2D`
is3d*booleanProjection en 3D, quel que soit l’écran (`format: "IMAX"` + `is3d: true` = IMAX 3D)
room*string | null
bookingUrl*string | null
bookingLink*string | nullPage de réservation de la séance, par un lien de redirection qui mène toujours à son adresse actuelle : à préférer à `bookingUrl` dans vos liens. Null quand `bookingUrl` est null
accessibility("audio_description" | "hard_of_hearing_subtitles" | "sign_language" | "hearing_loop" | "relaxed")[]Forfait Pro et au-dessus, absent avec les clés Free et Starter. Accessibilité de cette séance, telle que le cinéma la publie : `audio_description` (audiodécrite pour les spectateurs aveugles et malvoyants), `hard_of_hearing_subtitles` (sous-titres pour sourds et malentendants, SME), `sign_language` (interprétation en langue des signes française), `hearing_loop` (boucle magnétique), `relaxed` (séance adaptée, ciné-relax). Null quand le cinéma ne publie aucune information d’accessibilité (inconnu, pas « non ») ; `[]` quand il en publie et qu’aucune ne s’applique
audioDescriptionVia"room" | "greta" | "twavox" | nullForfait Pro et au-dessus, absent avec les clés Free et Starter. Avec `audio_description`, le moyen de l’écouter quand le cinéma l’indique : `room` (casques ou récepteurs prêtés par le cinéma), `greta` (application Greta sur le téléphone du spectateur, dans n’importe quelle salle), `twavox` (application Twavox, salles équipées). Null si inconnu
updatedAt*stringDernier ajout, modification ou retrait de cette séance (ISO 8601, UTC)
removedAt*string | nullRenseigné quand le cinéma ne publie plus cette séance (annulée ou retirée). Renvoyé uniquement avec `updated_since` ; les listes normales masquent les séances retirées
movieMovie
cinemaobject

### Movie
ChampTypeDescription
id*string
title*stringTitre propre issu de TMDB quand le film est rapproché (tmdbId renseigné) : en français pour les cinémas français, en allemand pour les allemands, en anglais pour les américains et les australiens ; sinon le titre publié par le premier cinéma
rawTitle*string | nullTitre tel que publié la première fois par un cinéma, avant nettoyage
originalTitle*string | null
originalLanguage*string | nullLangue originale du film (TMDB, ISO 639-1) : la langue parlée de ses séances `VO` et `VOST`. Null tant que le film n’est pas rapproché
year*integer | null
durationMin*integer | null
director*string | null
synopsis*string | nullSynopsis (TMDB), dans la langue de `title`
genres*string[]Noms des genres (TMDB), dans la langue de `title` ; vide si inconnus
certification*string | nullClassification d’âge du pays du film, telle que publiée : `U`, `10`, `12`, `16`, `18` (France, CNC), `G`, `PG`, `PG-13`, `R`, `NC-17` (États-Unis, MPA), `G`, `PG`, `M`, `MA15+`, `R18+` (Australie), `0`, `6`, `12`, `16`, `18` (Allemagne, FSK). Depuis TMDB, sinon depuis le circuit de cinémas ; null si inconnue
minAge*integer | nullÂge minimum légal dérivé de `certification` : 0 pour tous publics, 12 pour `12` ou `PG-13`, 17 pour `R`, 18 pour `18` ou `R18+`. Null si inconnu, ou quand le libellé n’est qu’une recommandation (`PG`, `M`). Filtre avec `max_age`
posterUrl*string | null
allocineId*string | nullIdentifiant Allociné du film, quand il a été lu sur Allociné (France) ; filtrez les séances avec `allocine_id`
tmdbId*integer | nullIdentifiant The Movie Database, renseigné quand le film est rapproché. Regroupez les séances d’un film par `tmdbId` : des cinémas publiant des titres différents ("SPIDERMAN", "Spider-Man : Brand New Day") donnent des `id` distincts avec le même `tmdbId`, et un film projeté en France, en Allemagne, au Royaume-Uni, aux États-Unis et en Australie a un `id` par pays
updatedAt*stringDernière modification du film (rapprochement TMDB, alias, métadonnées), ISO 8601 UTC
audioDescriptionboolean | nullForfait Pro et au-dessus, absent avec les clés Free et Starter. Une version audiodécrite du film existe (true dès qu’un cinéma programme une séance audiodécrite). Null si inconnu, pas « non »
titleSource*"tmdb" | "raw"`tmdb` : titre, synopsis et genres viennent de TMDB (tmdbId renseigné) ; `raw` : titre tel que publié par le cinéma, pas encore rapproché

### ShowtimeMeta

### CinemaShowtimeSearch
ChampTypeDescription
datestringFacultatif. Journée entière, à l’heure locale de chaque cinéma.
fromstringFacultatif. YYYY-MM-DD ou YYYY-MM-DDTHH:MM, à l’heure locale de chaque cinéma. Par défaut : maintenant, dans le fuseau de chaque cinéma.
tostringFacultatif. YYYY-MM-DD ou YYYY-MM-DDTHH:MM, à l’heure locale de chaque cinéma.
upcomingbooleanFacultatif. Uniquement les séances pas encore commencées (à l’heure actuelle de chaque cinéma), quoi que disent `date` ou `from`.
version"VF" | "VO" | "VOST" | "VFST" | "DUB" | "UNKNOWN"Facultatif. Uniquement les séances dans cette version de langue (voir le champ `version`) : `VOST` version originale sous-titrée, `VO` version originale, `VF` / `VFST` version française (France), `DUB` doublée dans la langue du pays hors de France (doublage allemand en Allemagne, jamais `VF`).
audioLanguagestringFacultatif. Uniquement les séances dont la langue parlée (`audioLanguage`) est ce code ISO 639-1 : `en` garde les VO anglaises (VO et VOST), `de` les doublages et films allemands, `fr` les versions et films français. Les séances de langue inconnue sont exclues.
format"2D" | "3D" | "IMAX" | "4DX" | "DOLBY" | "SCREENX" | "RPX" | "XD" | "PLF" | "UNKNOWN" | ("2D" | "3D" | "IMAX" | "4DX" | "DOLBY" | "SCREENX" | "RPX" | "XD" | "PLF" | "UNKNOWN")[]Facultatif. Forfait Pro et au-dessus. Seulement les séances dans ce format de salle, ou dans l’un des formats d’une liste.
accessibility("audio_description" | "hard_of_hearing_subtitles" | "sign_language" | "hearing_loop" | "relaxed")[]Facultatif. Forfait Pro et au-dessus. Uniquement les séances que le cinéma signale avec chacun de ces codes d’accessibilité. Les séances dont l’accessibilité est inconnue sont exclues.
genresstring[]Facultatif. Forfait Pro et au-dessus. Noms de genres, l’un ou l’autre : noms TMDB en français, en anglais ou en allemand, plus les synonymes courants. Les films sans genre connu sont exclus.
maxAgeintegerFacultatif. Forfait Pro et au-dessus. Uniquement les films dont l’âge minimum légal (`minAge`) est connu et inférieur ou égal : `0` ne garde que les films tous publics, `12` aussi ceux classés 10 et 12 en France ou PG-13 aux États-Unis. Les films non classés et les simples recommandations (`PG`, `M`) sont exclus.
include("movie" | "cinema")[]Facultatif. Objets à embarquer. Par défaut les deux ; `[]` ne renvoie que `movieId` / `cinemaId`.
limitintegerFacultatif. Taille de page, jusqu’à 1000 ou la taille de page de votre forfait si elle est plus basse.
offsetintegerFacultatif.
cursorstringFacultatif. `meta.nextCursor` de la page précédente.

### ShowtimeSearch
ChampTypeDescription
country"FR" | "US" | "AU" | "DE" | "GB"Facultatif. Uniquement les cinémas de ce pays. Par défaut : tous les pays.
citystring | string[]Facultatif. Nom exact de la commune, ou une liste de noms (une métropole et ses communes membres, forfait Pro et au-dessus) dont l’un ou l’autre correspond ; `Paris` inclut aussi ses arrondissements.
zipCodestring | string[]Facultatif. Le code postal (FR, DE, AU, UK) ou ZIP code (US) commence par : `75005` pour un code, `75` pour tout un département français (2 à 5 chiffres), un code postal, un district ou une zone du Royaume-Uni (`SW1A 1AA`, `SW1A`, `SW`). Une valeur ou une liste (forfait Pro et au-dessus).
cinemaIdstring | string[]Facultatif. Un cinéma (id), ou une liste de 50 au plus (forfait Pro et au-dessus).
movieIdstringFacultatif. Une ligne de film (id).
tmdbIdintegerFacultatif. Toutes les séances de ce film TMDB, quels que soient le titre ou le pays.
allocineIdstringFacultatif. Toutes les séances de ce film Allociné (allocine.fr/film/fichefilm_gen_cfilm=.html).
genresstring[]Facultatif. Forfait Pro et au-dessus. Noms de genres, l’un ou l’autre : noms TMDB en français, en anglais ou en allemand, plus les synonymes courants. Les films sans genre connu sont exclus.
maxAgeintegerFacultatif. Forfait Pro et au-dessus. Uniquement les films dont l’âge minimum légal (`minAge`) est connu et inférieur ou égal : `0` ne garde que les films tous publics, `12` aussi ceux classés 10 et 12 en France ou PG-13 aux États-Unis. Les films non classés et les simples recommandations (`PG`, `M`) sont exclus.
nearobjectFacultatif. Point central et rayon (10 km par défaut) ; les résultats portent `distanceKm`.
datestringFacultatif. Journée entière, à l’heure locale de chaque cinéma.
fromstringFacultatif. YYYY-MM-DD ou YYYY-MM-DDTHH:MM, à l’heure locale de chaque cinéma. Par défaut : maintenant, dans le fuseau de chaque cinéma.
tostringFacultatif. YYYY-MM-DD ou YYYY-MM-DDTHH:MM, à l’heure locale de chaque cinéma.
upcomingbooleanFacultatif. Uniquement les séances pas encore commencées (à l’heure actuelle de chaque cinéma), quoi que disent `date` ou `from`.
version"VF" | "VO" | "VOST" | "VFST" | "DUB" | "UNKNOWN"Facultatif. Uniquement les séances dans cette version de langue (voir le champ `version`) : `VOST` version originale sous-titrée, `VO` version originale, `VF` / `VFST` version française (France), `DUB` doublée dans la langue du pays hors de France (doublage allemand en Allemagne, jamais `VF`).
audioLanguagestringFacultatif. Uniquement les séances dont la langue parlée (`audioLanguage`) est ce code ISO 639-1 : `en` garde les VO anglaises (VO et VOST), `de` les doublages et films allemands, `fr` les versions et films français. Les séances de langue inconnue sont exclues.
format"2D" | "3D" | "IMAX" | "4DX" | "DOLBY" | "SCREENX" | "RPX" | "XD" | "PLF" | "UNKNOWN" | ("2D" | "3D" | "IMAX" | "4DX" | "DOLBY" | "SCREENX" | "RPX" | "XD" | "PLF" | "UNKNOWN")[]Facultatif. Forfait Pro et au-dessus. Seulement les séances dans ce format de salle, ou dans l’un des formats d’une liste.
accessibility("audio_description" | "hard_of_hearing_subtitles" | "sign_language" | "hearing_loop" | "relaxed")[]Facultatif. Forfait Pro et au-dessus. Uniquement les séances que le cinéma signale avec chacun de ces codes d’accessibilité. Les séances dont l’accessibilité est inconnue sont exclues.
updatedSincestringFacultatif. Synchronisation incrémentale, comme `updated_since` de `GET /v1/showtimes`.
include("movie" | "cinema")[]Facultatif. Objets à embarquer. Par défaut les deux ; `[]` ne renvoie que `movieId` / `cinemaId`.
limitintegerFacultatif. Taille de page, jusqu’à 1000 ou la taille de page de votre forfait si elle est plus basse.
offsetintegerFacultatif.
cursorstringFacultatif. `meta.nextCursor` de la page précédente.

### MovieList
ChampTypeDescription
data*Movie[]
meta*Meta

### MovieSearch
ChampTypeDescription
qstringFacultatif. Recherche dans le titre (sans tenir compte des accents ni de la casse).
playingbooleanFacultatif. Uniquement les films avec des séances à venir (dans `country` s’il est donné).
country"FR" | "US" | "AU" | "DE" | "GB"Facultatif. Uniquement les films projetés dans ce pays.
tmdbIdintegerFacultatif. Toutes les lignes de ce film TMDB.
allocineIdstringFacultatif. Toutes les lignes de ce film Allociné.
genresstring[]Facultatif. Forfait Pro et au-dessus. Noms de genres, l’un ou l’autre : noms TMDB en français, en anglais ou en allemand, plus les synonymes courants. Les films sans genre connu sont exclus.
maxAgeintegerFacultatif. Forfait Pro et au-dessus. Uniquement les films dont l’âge minimum légal (`minAge`) est connu et inférieur ou égal : `0` ne garde que les films tous publics, `12` aussi ceux classés 10 et 12 en France ou PG-13 aux États-Unis. Les films non classés et les simples recommandations (`PG`, `M`) sont exclus.
updatedSincestringFacultatif. Uniquement les films modifiés depuis cet instant ISO 8601.
limitintegerFacultatif.
offsetintegerFacultatif.

### UnmatchedMovieList
ChampTypeDescription
data*UnmatchedMovie[]
meta*Meta

### UnmatchedMovie
ChampTypeDescription
movie*Movie
upcomingShowtimes*integer
cinemas*integerCinémas actifs qui le projettent

### BoxOfficeList
ChampTypeDescription
data*BoxOfficeDay[]

### BoxOfficeDay
ChampTypeDescription
day*stringJour des recettes (AAAA-MM-JJ)
country*stringMarché des chiffres (ISO 3166-1 alpha-2) : `US` (États-Unis et Canada, le marché « domestic »)
rank*integer | nullRang dans le classement du jour ; null pour les films listés sous la partie classée
gross*integerRecette du jour, en dollars US entiers
estimated*booleanLa recette est l’estimation du distributeur (chiffres du week-end annoncés le dimanche) ; les chiffres définitifs la remplacent sous trois jours
theaters*integer | nullSalles qui projettent le film ce jour-là
totalGross*integer | nullRecette cumulée depuis la sortie, en dollars US entiers
daysInRelease*integer | null
title*stringTitre tel qu’il figure au classement

### MovieShowtimeSearch
ChampTypeDescription
country"FR" | "US" | "AU" | "DE" | "GB"Facultatif. Uniquement les cinémas de ce pays. Par défaut : tous les pays.
citystring | string[]Facultatif. Nom exact de la commune, ou une liste de noms (une métropole et ses communes membres, forfait Pro et au-dessus) dont l’un ou l’autre correspond ; `Paris` inclut aussi ses arrondissements.
zipCodestring | string[]Facultatif. Le code postal (FR, DE, AU, UK) ou ZIP code (US) commence par : `75005` pour un code, `75` pour tout un département français (2 à 5 chiffres), un code postal, un district ou une zone du Royaume-Uni (`SW1A 1AA`, `SW1A`, `SW`). Une valeur ou une liste (forfait Pro et au-dessus).
cinemaIdstring | string[]Facultatif. Un cinéma (id), ou une liste de 50 au plus (forfait Pro et au-dessus).
nearobjectFacultatif. Point central et rayon (10 km par défaut) ; les résultats portent `distanceKm`.
datestringFacultatif. Journée entière, à l’heure locale de chaque cinéma.
fromstringFacultatif. YYYY-MM-DD ou YYYY-MM-DDTHH:MM, à l’heure locale de chaque cinéma. Par défaut : maintenant, dans le fuseau de chaque cinéma.
tostringFacultatif. YYYY-MM-DD ou YYYY-MM-DDTHH:MM, à l’heure locale de chaque cinéma.
upcomingbooleanFacultatif. Uniquement les séances pas encore commencées (à l’heure actuelle de chaque cinéma), quoi que disent `date` ou `from`.
version"VF" | "VO" | "VOST" | "VFST" | "DUB" | "UNKNOWN"Facultatif. Uniquement les séances dans cette version de langue (voir le champ `version`) : `VOST` version originale sous-titrée, `VO` version originale, `VF` / `VFST` version française (France), `DUB` doublée dans la langue du pays hors de France (doublage allemand en Allemagne, jamais `VF`).
audioLanguagestringFacultatif. Uniquement les séances dont la langue parlée (`audioLanguage`) est ce code ISO 639-1 : `en` garde les VO anglaises (VO et VOST), `de` les doublages et films allemands, `fr` les versions et films français. Les séances de langue inconnue sont exclues.
format"2D" | "3D" | "IMAX" | "4DX" | "DOLBY" | "SCREENX" | "RPX" | "XD" | "PLF" | "UNKNOWN" | ("2D" | "3D" | "IMAX" | "4DX" | "DOLBY" | "SCREENX" | "RPX" | "XD" | "PLF" | "UNKNOWN")[]Facultatif. Forfait Pro et au-dessus. Seulement les séances dans ce format de salle, ou dans l’un des formats d’une liste.
accessibility("audio_description" | "hard_of_hearing_subtitles" | "sign_language" | "hearing_loop" | "relaxed")[]Facultatif. Forfait Pro et au-dessus. Uniquement les séances que le cinéma signale avec chacun de ces codes d’accessibilité. Les séances dont l’accessibilité est inconnue sont exclues.
include("movie" | "cinema")[]Facultatif. Objets à embarquer. Par défaut les deux ; `[]` ne renvoie que `movieId` / `cinemaId`.
limitintegerFacultatif. Taille de page, jusqu’à 1000 ou la taille de page de votre forfait si elle est plus basse.
offsetintegerFacultatif.
cursorstringFacultatif. `meta.nextCursor` de la page précédente.

### Health
ChampTypeDescription
ok*true
version*string
