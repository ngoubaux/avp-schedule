# Séances accessibles : audiodescription, sous-titres SME, accès fauteuil
Trouver par l’API les séances audiodécrites et sous-titrées SME et les cinémas accessibles en fauteuil en France, et les afficher sans tromper : inconnu n’est pas « non », avec la mention Acceslibre.
Mis à jour le 15 novembre 2026·4 min de lecture
Sur cette page
- Ce que vous obtenez

- 1.Les séances audiodécrites d’une ville

- 2.Autour d’un point, en JSON

- 3.Les cinémas accessibles en fauteuil

- 4.Afficher sans tromper

- 5.Avec une clé Gratuit ou Starter

- Limites
Trouver une séance audiodécrite près de chez soi, savoir si un cinéma est accessible en fauteuil ou s’il prête des casques : ces informations existent, mais elles sont éparpillées entre les sites des cinémas, les applis et les fiches d’accessibilité. API Cinéma les réunit dans les mêmes réponses que les séances, pour les associations, les collectivités, les offices de tourisme et les sites de salles.

Réservé aux forfaits Pro, Business et sur mesure. Les champs d’accessibilité et les filtres de ce guide sont inclus à partir du forfait Pro (49 € par mois). Avec une clé Gratuit ou Starter, les champs sont absents des réponses et les filtres répondent `403 plan_required` (exemple en fin de guide). Pour un contrat, une facture ou un volume particulier, une offre sur mesure les inclut aussi.

## Ce que vous obtenez

- Sur chaque séance, `accessibility` : les codes que le cinéma publie pour cette séance.

- `audio_description` : séance audiodécrite, pour les personnes aveugles et malvoyantes ;

- `hard_of_hearing_subtitles` : sous-titres pour sourds et malentendants (SME) ;

- `sign_language` : interprétation en langue des signes (LSF) ;

- `hearing_loop` : boucle magnétique ;

- `relaxed` : séance adaptée (ciné-relax).

- Avec l’audiodescription, `audioDescriptionVia` dit comment l’écouter : `room` (casques prêtés par le cinéma), `greta` (appli Greta sur le téléphone, marche dans toute salle) ou `twavox` (appli Twavox, salles équipées).

- Sur chaque film, `audioDescription` : `true` dès qu’une version audiodécrite est publiée par des cinémas, sinon `null`.

- Sur chaque cinéma, un bloc `accessibility` : accès fauteuil (`wheelchair` : `yes`, `partial` ou `no`) et son détail (`wheelchairDetail`), équipements pour malentendants (`hearingEquipment`) et audiodescription (`audioDescription` : `permanent`, `occasional`, `app` ou `none`), avec leur source.

L’accessibilité est en bêta : la couverture est partielle et les champs peuvent encore évoluer. Mi-novembre 2026, plus de 18 000 séances audiodécrites et 24 000 séances sous-titrées SME à venir sont annoncées, dans plus de 1 100 cinémas qui publient l’accessibilité de leurs séances.

## 1Les séances audiodécrites d’une ville

Créez un compte, passez au forfait Pro et créez une clé depuis le tableau de bord, puis :

TerminalCopier
```
curl "https://api.api-cinema.com/v1/showtimes?city=Lyon&date=2026-11-17&accessibility=audio_description&include=cinema" \
 -H "Authorization: Bearer ac_live_…"
```

Réponse (extrait, une séance réelle) :

JSONCopier
```
{
 "data": [
 {
 "id": "st_25e71e107d660d878788c460",
 "movieId": "065ec55d-531e-486a-9cff-ce8c2f4de87c",
 "startsAt": "2026-11-17T13:45:00",
 "version": "VF",
 "format": "2D",
 "room": "Salle 9",
 "bookingUrl": "https://s.pathe.fr/fr/V3029S179333/booking",
 "accessibility": ["audio_description"],
 "audioDescriptionVia": "greta",
 "cinema": {
 "slug": "pathe-vaise-lyon",
 "name": "Pathe Vaise",
 "address": "43 Rue des Docks",
 "city": "Lyon",
 "postalCode": "69009"
 }
 }
 ],
 "meta": { "limit": 50, "offset": 0, "total": 1, "nextCursor": null, "syncedAt": "2026-11-17T03:55:00.000Z" }
}
```

Ici, l’audiodescription s’écoute avec l’appli Greta (`audioDescriptionVia: "greta"`) : prévenez le spectateur d’installer l’appli et de prendre des écouteurs.

- `accessibility` accepte plusieurs codes séparés par des virgules ; une séance doit les porter tous : `accessibility=audio_description,hard_of_hearing_subtitles`.

- Le même filtre marche sur le programme d’un cinéma (`/v1/cinemas/{id}/showtimes`) et sur les séances d’un film (`/v1/movies/{id}/showtimes`).

- Les séances dont l’accessibilité est inconnue sont écartées par le filtre.

## 2Autour d’un point, en JSON

Chaque recherche existe aussi en `POST` avec un corps JSON, plus simple à construire depuis du code. Les séances sous-titrées SME à moins de 5 km :

JavaScriptCopier
```
const res = await fetch('https://api.api-cinema.com/v1/showtimes/search', {
 method: 'POST',
 headers: { 'Authorization': `Bearer ${process.env.API_CINEMA_KEY}`, 'Content-Type': 'application/json' },
 body: JSON.stringify({
 near: { lat: 45.764, lng: 4.8357, radiusKm: 5 },
 from: '2026-11-17',
 to: '2026-11-23',
 accessibility: ['hard_of_hearing_subtitles'],
 include: ['movie', 'cinema'],
 limit: 100,
 }),
})
const { data } = await res.json()
```

Chaque séance porte alors `cinema.distanceKm`, pour trier de la plus proche à la plus lointaine.

## 3Les cinémas accessibles en fauteuil

TerminalCopier
```
curl "https://api.api-cinema.com/v1/cinemas?city=Nantes&wheelchair=true" \
 -H "Authorization: Bearer ac_live_…"
```

Réponse (extrait, un cinéma réel) :

JSONCopier
```
{
 "data": [
 {
 "slug": "bonne-garde-nantes",
 "name": "Bonne Garde",
 "address": "20 Rue du Frere Louis",
 "city": "Nantes",
 "postalCode": "44200",
 "accessibility": {
 "wheelchair": "yes",
 "wheelchairDetail": {
 "entranceStepFree": true,
 "entranceWidthCm": 120,
 "insidePathStepFree": true,
 "adaptedToilets": true,
 "accessibleParking": true,
 "staffTrained": true
 },
 "hearingEquipment": [],
 "audioDescription": "occasional",
 "audioDescriptionSource": "acceslibre",
 "source": "acceslibre",
 "sourceUrl": "https://acceslibre.beta.gouv.fr/app/44-nantes/a/cinema/erp/cinema-bonne-garde/",
 "checkedAt": "2026-11-13T18:56:37.310Z"
 }
 }
 ],
 "meta": { "limit": 50, "offset": 0, "total": 1 }
}
```

- `wheelchair=true` garde les cinémas dont l’accès fauteuil est connu comme `yes`.

- `audio_description=true` garde les cinémas qui proposent l’audiodescription (équipement permanent ou occasionnel, ou appli).

- Le détail permet d’écrire « entrée de plain-pied, 120 cm, sanitaires adaptés, places de stationnement réservées » plutôt qu’un simple pictogramme.

- `hearingEquipment: []` veut dire que la fiche indique qu’il n’y a pas d’équipement pour malentendants ; `null` voudrait dire que l’information manque.

## 4Afficher sans tromper

Un exemple de libellés pour une séance, à adapter à votre interface :

JavaScriptCopier
```
const LABELS = {
 audio_description: 'Audiodescription',
 hard_of_hearing_subtitles: 'Sous-titres SME',
 sign_language: 'Langue des signes',
 hearing_loop: 'Boucle magnétique',
 relaxed: 'Séance adaptée',
}
const VIA = { room: 'casques prêtés par le cinéma', greta: 'appli Greta', twavox: 'appli Twavox' }

function accessibilityText(s) {
 if (s.accessibility === null)
 return 'Accessibilité non communiquée par le cinéma'
 if (s.accessibility.length === 0)
 return 'Pas de dispositif annoncé pour cette séance'
 const parts = s.accessibility.map(code => LABELS[code])
 if (s.audioDescriptionVia)
 parts[parts.indexOf('Audiodescription')] += ` (${VIA[s.audioDescriptionVia]})`
 return parts.join(', ')
}
```

- `null` veut dire inconnu, jamais « non ». Le cinéma n’a pas publié l’information : affichez « non communiquée » plutôt que rien.

- `[]` veut dire « le cinéma le dit, et rien ne s’applique » à cette séance.

- Rien n’est déduit : une séance n’est marquée audiodécrite que si le cinéma l’annonce.

- Citez la source de l’accessibilité des cinémas. Elle vient surtout des données ouvertes Acceslibre (licence Etalab 2.0) : écrivez « Données Acceslibre » avec un lien vers `accessibility.sourceUrl`, la fiche du lieu, où chacun peut aussi corriger une information.

## 5Avec une clé Gratuit ou Starter

Les champs `accessibility`, `audioDescriptionVia` et `audioDescription` sont absents des réponses (pas `null` : absents). Un filtre d’accessibilité répond :

JSONCopier
```
{
 "error": {
 "code": "plan_required",
 "message": "`accessibility`: this filter is available from the Pro plan (49 €/month). Upgrade from your dashboard: https://api-cinema.com/dashboard",
 "details": { "code": "plan_required", "filters": ["accessibility"], "plan": "pro" }
 }
}
```

avec le statut HTTP `403`. Passez au forfait Pro depuis le tableau de bord : la même clé reçoit les champs dès le paiement confirmé, sans changer votre code.

## Limites

Les informations d’accessibilité sont déclaratives : elles valent ce que publient les cinémas et les contributeurs d’Acceslibre. Environ la moitié des cinémas français ont aujourd’hui une fiche d’accessibilité, et tous les cinémas n’annoncent pas leurs séances audiodécrites séance par séance. La couverture progresse à mesure que les sources s’enrichissent.

Essayez avec votre propre clé
L’offre gratuite inclut 100 requêtes par semaine, sans carte bancaire, pour les tests et les projets non commerciaux. Tous les exemples de cette page fonctionnent avec.
Créer un compte gratuitLire la documentation

Sur cette page

- Ce que vous obtenez

- 1.Les séances audiodécrites d’une ville

- 2.Autour d’un point, en JSON

- 3.Les cinémas accessibles en fauteuil

- 4.Afficher sans tromper

- 5.Avec une clé Gratuit ou Starter

- Limites
Clé API gratuite
100 requêtes par semaine, sans carte. Tous les exemples ici tournent avec.
Créer un compte gratuit
