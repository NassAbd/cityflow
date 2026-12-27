# CityFlow — Préqualification technique, Paris

**Décision proposée · Go conditionnel.** Un parcours culturel parisien à pied peut être construit à partir de séances publiées, chiffré, contrôlé et exporté gratuitement. Deux conditions restent ouvertes pour un portfolio d’Agentic AI Engineering : corroborer automatiquement les heures locales sur davantage de séances et démontrer l’extraction et le choix d’outils sur le compte Nebius crédité. Le vélo partagé, le transport public et la recherche d’un siège calme restent optionnels.

Mesures du 25 décembre 2026 UTC, dans la nuit du 25 au 26 à Paris. Fenêtre des activités du 4 au 31 janvier 2027 inclus. **Dépense supplémentaire de 0 €, consommation Tavily de 0 crédit et Nebius de 0 token.** Les tests réseau portent sur des lieux publics. Les intentions et les incidents de replanification sont synthétiques.

## Un parcours que les données permettent réellement

Mercredi 20 janvier 2027, intention I1 : départ et retour à Châtelet entre 15 h 30 et 21 h 45, atelier créatif puis danse, au moins une heure par activité, marche uniquement, plafond de 0 €. La démonstration suppose un public compatible avec l’atelier dès cinq ans et une présence comme spectateur à la scène ouverte.

| Heure de Paris | Étape | Preuve |
|---|---|---|
| 15 h 30–15 h 46 | Place du Châtelet → médiathèque de la Canopée | IGN piéton, 630 m, 10 min 40 s de trajet estimé |
| 16 h–17 h 30 | Créa Fun, 10 passage de la Canopée, gratuit | [Séance de la Ville de Paris](https://www.paris.fr/evenements/l-atelier-creatif-13097) |
| 17 h 30–17 h 50 | Canopée → Gaîté Lyrique | IGN piéton, 863 m, 14 min 17 s |
| 19 h–21 h | HippoH Dance Bar, 3 bis rue Papin, gratuit pour le spectateur | [Séance et conditions d’accès](https://www.paris.fr/evenements/hippoh-dance-bar-111845) |
| 21 h–21 h 26 | Gaîté Lyrique → place du Châtelet | IGN piéton, 1 256 m, 20 min 59 s |

Total de 2,75 km. Chaque trajet est arrondi à la minute supérieure et reçoit cinq minutes de marge, hypothèse de l’étude. Le retour précède l’échéance de 19 minutes. Les deux séances sont annoncées en accès libre, sous réserve de capacité. Une participation sur scène requiert une démarche distincte. Les temps proviennent d’un moteur d’itinéraires. Personne n’a effectué le trajet dans le cadre de l’étude.

## 1 · Découverte et contrôle des activités

La requête Paris Data sélectionne des fiches dont les dates globales croisent janvier et dont l’adresse se situe dans Paris. Deux groupes, ordonnés par identifiant, couvrent 30 manifestations déjà commencées et 60 nouvelles. Les occurrences individuelles sont ensuite filtrées. Cet échantillon de convenance n’estime pas un taux de fiabilité pour tout l’agenda. Le jeu porte la licence ODbL et indique une actualisation au 25 décembre à 23 h 15 UTC. [API et métadonnées de Que faire à Paris](https://parisdata.opendatasoft.com/explore/dataset/que-faire-a-paris-/api/)

| Critère | Mesure sur les 90 fiches | Conséquence |
|---|---|---|
| Dates et heures | 90 avec dates globales, 85 avec au moins une séance dans la fenêtre, 213 séances au total | 5 fiches ne suffisent pas à dater une visite. Un début à minuit demande une vérification. |
| Fuseau | 213/213 débuts ou fins portent un décalage incompatible avec janvier à Paris : +02:00 au lieu de +01:00 | Convertir aveuglément en heure de Paris avancerait le créneau d’une heure. Conserver la valeur brute et exiger une heure locale corroborée. |
| Localisation et contenu | 90 avec coordonnées, dates, catégories, description renseignée et lien paris.fr. 74 avec champ lien organisateur renseigné | La présence du lien organisateur ne prouve ni son contenu ni sa validité. |
| Prix | 53 gratuites, 1 gratuite sous condition, 36 payantes. 30 textes mentionnent un montant, 6 fiches payantes n’en donnent aucun reconnu | Un montant isolé peut être un tarif réduit. Exiger un montant applicable ou une gratuité vérifiée avant tout calcul de budget. |
| Accès | Réservation obligatoire pour 44, conseillée pour 11, non requise pour 35 | La capacité restante est inconnue. Les séances complètes et celles nécessitant une réservation non acquise sortent du programme confirmé. |
| Doublons et actualité | 0 doublon exact sur titre normalisé, lieu et début. 0 titre signalant explicitement une annulation. Dernière édition des fiches : de 2 à 256 jours, médiane 31 | Un changement de titre, un report ou une annulation non signalée peuvent échapper à ces contrôles. |

**Revue manuelle.** 14 fiches officielles examinées, dont 10 avec date et heures concordantes. Parmi ces 10, neuf ont aussi un lieu, un lien, un prix établi et aucune réservation requise : huit gratuites, une à 10 € au plein tarif. L’atelier de programmation Familab complète les dix mais exige une inscription. Quatre autres vérifications restent indécises : les rendus consultés des fiches 34541 et 53245 portaient sur 2026, la fiche 10887 était inaccessible, et la récurrence de 11050 ne suffisait pas à confirmer la séance. Ces neuf résultats sont un minimum vérifié, avec des restrictions d’âge ou de capacité selon la fiche. Les 14 dates, liens et observations individuelles figurent dans `reports/manual_review.json`. [Familab](https://www.paris.fr/evenements/familab-atelier-programmation-de-jeux-videos-76991) · [Tarifs art3f](https://www.paris.fr/evenements/art3f-paris-111025)

**OpenAgenda.** L’API directe a répondu 403 sans clé. Le miroir ouvert a retourné 405 fiches parisiennes à plages compatibles. Parmi 40 fiches échantillonnées, 39 contenaient une séance en janvier, 38 étaient marquées programmées et deux complètes. Un doublon intersource a été corroboré au Grand Rex : QFAP 109517 et OpenAgenda 7161264, deux séances le 23 janvier, écart géographique de 6 m. Le miroir annonce Open License v1.0, une métadonnée de 2024 et des fiches modifiées en 2026. Pour l’API native, conserver licence, concédant et éditeur propres à chaque événement. [Miroir audité](https://public.opendatasoft.com/explore/dataset/evenements-publics-openagenda/) · [Droits OpenAgenda](https://developers.openagenda.com/licence/) · [Séance rapprochée](https://openagenda.com/unidivers-oui-sortir/events/forever-the-best-show-about-the-king-of-pop-4079288)

**Musées, bibliothèques et travail.** Les requêtes réelles donnent 87 lieux municipaux pour le filtre bibliothèques/musées, 232 lignes de postes informatiques, 60 structures de type bibliothèque dans le réseau d’inclusion numérique et 49 musées pour la ville « Paris » dans Muséofile. Les exemples d’horaires comportent des exceptions scolaires et certaines fiches restent datées de 2023–2024. Le jeu de coworking a retourné une ligne multisite à 25 € la journée, déjà au-delà des 20 € de l’exemple du brief. Aucun de ces résultats n’atteste une place libre et calme pendant une heure. [Lieux municipaux](https://parisdata.opendatasoft.com/explore/dataset/lieux-municipaux/) · [Postes informatiques](https://parisdata.opendatasoft.com/explore/dataset/postes-publics-des-bibliotheques/) · [Inclusion numérique](https://parisdata.opendatasoft.com/explore/dataset/reseau-parisien-dinclusion-numerique/) · [Muséofile](https://www.data.gouv.fr/datasets/musees-de-france-base-museofile) · [Coworking francilien](https://www.data.gouv.fr/datasets/espaces-de-coworking-et-tiers-lieux-numeriques-en-ile-de-france)

## 2 · Géocodage et itinéraires

Les dix adresses d’événements ont donné dix résultats IGN au numéro. L’écart entre le point de la fiche et le résultat du géocodeur va de 0 à 87 m, avec une médiane de 4 m. Châtelet est un onzième point, au niveau de la voie. Le calcul conserve le point annoncé de chaque événement. Une entrée précise ou accessible reste à confirmer pour une demande qui l’exigerait. [Géocodage IGN](https://cartes.gouv.fr/aide/fr/guides-utilisateur/utiliser-les-services-de-la-geoplateforme/geocodage/)

Huit trajets **piétons** dirigés ont été calculés avec IGN BD TOPO/OSRM. Six d’entre eux constituent une matrice 3 × 3, diagonale nulle, entre Châtelet et les deux lieux du parcours. Les deux autres trajets mesurent 3,75 et 6,59 km. Le service retourne mètres, secondes et profil. Aucun profil vélo dans les capacités IGN examinées. [Service de navigation IGN](https://cartes.gouv.fr/aide/fr/guides-utilisateur/utiliser-les-services-de-la-geoplateforme/calcul-itineraire/)

Trois trajets **cyclistes** et une vraie matrice 3 × 3 ont été obtenus sur le serveur vélo FOSSGIS. Pour les trois jambes du parcours, le moteur retourne successivement 756 m/309 s, 998 m/393 s et 1 286 m/393 s. Le serveur `routed-bike` sélectionne le graphe cycliste malgré la chaîne `/v1/driving/` du protocole OSRM. Ces durées excluent l’approche des stations, le retrait et la restitution. Utilisation légère, maximum un appel par seconde, attribution © les contributeurs OpenStreetMap et lien de correction. [Politique FOSSGIS](https://routing.openstreetmap.de/about.html) · [Corriger la carte](https://www.openstreetmap.org/fixthemap)

L’ancien domaine OpenRouteService a répondu 410. La nouvelle adresse HeiGIT a répondu 401 sans clé. La documentation décrit marche, vélo et matrices, mais aucun trajet HeiGIT n’a été obtenu sur ce compte. Retenir IGN seul pour le socle piéton. FOSSGIS suffit au test cycliste à très faible volume. HeiGIT constitue une alternative à qualifier avant d’en dépendre. [Migration officielle](https://ask.openrouteservice.org/t/url-api-openrouteservice-org-removed/8189) · [Offres et quotas HeiGIT](https://account.heigit.org/info/plans)

## 3 · Mobilité en temps réel

Trois lectures GBFS espacées de 75 s ont chacune retourné 1 526 stations. Dix lieux ont été appariés à dix stations distinctes par identifiant, distantes de 16 à 149 m à vol d’oiseau. Cette distance sert seulement à présélectionner la station. Les extraits conservent vélos mécaniques et électriques, bornettes libres, installation, location, restitution et horodatage individuel. [Flux et fréquence publiés par Vélib’ Métropole](https://transport.data.gouv.fr/datasets/velib-velos-et-bornes-disponibilite-temps-reel?locale=fr)

| UTC | Âge du flux | Âge des dix états locaux | Stocks modifiés depuis la lecture précédente |
|---|---|---|---|
| 23 h 19 min 51 s | 33 s | 18 min 34 s à 22 min 06 s | Lecture initiale |
| 23 h 21 min 06 s | 47 s | 19 min 49 s à 23 min 21 s | 26 stations réseau, 0 proche |
| 23 h 22 min 21 s | 0 s | 21 min 04 s à 24 min 36 s | 51 stations réseau, 1 proche |

À la station 75345531, près de la Canopée, les trois lectures indiquaient 12 vélos mécaniques, 2 électriques et 2 bornettes libres, avec installation, location et restitution actives. Son horodatage individuel est resté identique.

Le producteur annonce une actualisation par minute. Les réponses affichent un TTL de 3 600 s et un champ d’horodatage global `lastUpdatedOther`. Avec un seuil expérimental de trois minutes appliqué à `last_reported`, **0 observation locale sur 30** passe le contrôle. Cet échantillon nocturne ne caractérise pas toute la journée. Pour qualifier Vélib’, répéter aux heures de sortie, contrôler les deux stations, les tarifs et les trajets d’approche. La marche reste disponible lorsque la demande l’autorise. Aucun inventaire actuel ne garantit un vélo ou une bornette pour janvier. [Licence de la source](https://www.data.gouv.fr/datasets/velib-velos-et-bornes-disponibilite-temps-reel)

Le GTFS statique IDFM est accessible. Trois lectures HTTP partielles de l’archive de 168,6 Mo ont permis de décoder des heures de passage et des exceptions de calendrier. Une liaison complète pour la date cible reste à tester. Les routes PRIM de perturbations et d’itinéraires ont retourné 401 sans clé. Les données temps réel de transport public restent donc hors du périmètre validé. [GTFS IDFM](https://www.data.gouv.fr/datasets/reseau-urbain-et-interurbain-dile-de-france-mobilites) · [Calculateur PRIM](https://prim.iledefrance-mobilites.fr/fr/jeux-de-donnees/idfm-navitia-general-v2)

## 4 · Intention, recherche web et inférence

Cinq demandes synthétiques avec références attendues traversent un extracteur témoin à grammaire fixe et le schéma Pydantic. **5/5 égalités sémantiques**, y compris les budgets ou durées absents. Jour, zone, fenêtre, départ, arrivée, objectifs ordonnés, modes, budget et durée minimale sont des champs impératifs lorsqu’ils sont fournis. Les préférences sont séparées. La grammaire couvre des dates explicites et une durée commune par activité. La compréhension de « samedi », de formulations libres ou d’une durée spécifique au seul travail reste à qualifier.

**Nebius.** Le catalogue privé a répondu 401. Clé, solde utilisable, expiration et protection contre la facturation hors crédits n’étaient pas accessibles. Zéro inférence exécutée. Deux fiches publiques annoncent outils et JSON structuré. DeepSeek V4.1 Flash 1017 affiche 0,30 $/1,20 $ et GLM-5.4 1,40 $/4,40 $ par million de tokens entrée/sortie. À titre d’hypothèse, 6 000 tokens d’entrée et 1 500 de sortie coûtent respectivement 0,0036 $ et 0,0150 $ hors cache. Aucun modèle sélectionné. La sonde authentifiée mesure les tokens et compare les cinq sorties aux références, puis teste le choix entre deux outils. Le choix du modèle et la fiabilité d’une boucle de recherche adaptative restent ouverts. [DeepSeek chez Nebius](https://nebius.com/models/deepseek-ai/DeepSeek-V4.1-Flash-1017) · [GLM chez Nebius](https://nebius.com/models/zai-org/GLM-5.4) · [Documentation Token Factory](https://docs.tokenfactory.nebius.com/)

**Tavily.** Clé absente. Aucun Search ou Extract exécuté, pertinence et coût effectivement observé par résultat inconnus. La sonde prévoit trois recherches Basic, sur deux séances connues puis sur une recherche ouverte, et une extraction Basic sur une source ouverte. Elle relève les domaines, la présence de la référence dans les trois premiers résultats, les champs récupérés et les crédits déclarés. Estimation maximale de quatre crédits par série. Le registre local réserve au plus sept séries, soit 28 crédits sous le plafond de 30. L’offre Researcher documente 1 000 crédits par mois sans carte. Seuls les comptes dont le dépassement payant est désactivé sont acceptés par la sonde. Les droits des pages originales continuent de s’appliquer. [Tarifs Tavily](https://docs.tavily.com/documentation/api-credits) · [Droits des tiers](https://help.tavily.com/articles/4716869118-attribution-third-party-content-rights)

## 5 à 7 · Planification, adaptation et calendrier

La baseline énumère les candidats pour chaque objectif dans l’ordre demandé. Elle exige un trajet dirigé entre chaque étape, une arrivée à temps, la durée minimale, un coût connu, les conditions d’entrée et un retour avant l’échéance. Les préférences départagent les solutions admissibles. La démonstration réelle emploie deux séances sélectionnées et corroborées manuellement. Elle valide l’assemblage et le contrôle des contraintes. La découverte autonome de ces deux candidats par un LLM reste à tester.

Dix scénarios synthétiques passent par le même solveur. Annulation, hausse de prix, prix inconnu, trajet allongé et chevauchement conduisent à une autre activité. Station de départ vide, destination saturée et données trop anciennes conduisent à la marche lorsque ce mode est autorisé. L’annulation des deux candidats produit un refus motivé. Le dixième scénario est le témoin. Les fixtures conservent les résultats attendus, distincts des observations réseau.

L’export a été relu avec le parseur iCalendar. Il contient cinq VEVENT, trois marches et deux séances, un VTIMEZONE Europe/Paris, cinq UID distincts et les mêmes débuts et fins que le plan. Les temps de marche incluent la marge. Le fichier indique les adresses des activités et leurs liens sources. Les vérifications locales couvrent aussi les créneaux inversés, l’absence de chevauchement et le prix total.

## Coûts, réutilisation et choix techniques

Les tests ont utilisé les endpoints publics et les dépendances locales. Aucun abonnement ni infrastructure payante. Les conditions ci-dessous sont celles consultées à la date de mesure. Le budget de service ou le niveau de disponibilité futurs ne sont pas contractualisés.

| Source | Accès, plafond et droit pertinent | Décision |
|---|---|---|
| Paris Data, data.gouv.fr | Lecture gratuite sans clé, limites propres aux portails non mesurées. ODbL ou Licence Ouverte selon le jeu, dates dans le CSV | Conserver source, version et mention de licence par extrait |
| IGN | Gratuit sans clé, navigation 10 req/s/IP, géocodage 50. BAN ouverte et BD TOPO sous Licence Ouverte | Seul fournisseur nécessaire au routage du parcours démontré |
| FOSSGIS | Gratuit à très faible volume, 1 req/s au plus, données OSM ODbL | Vélo expérimental avec cache local |
| Vélib’ | Gratuit sans clé, ODbL, actualisation annoncée chaque minute, plafond chiffré non établi | Indicateur daté avec expiration locale |
| OpenAgenda natif | Lecture gratuite avec clé, 1 000 appels/min et 500 Mo/jour, licence par événement | Facultatif, vérifier les droits et rapprocher chaque occurrence |
| IDFM | GTFS téléchargeable, Licence Mobilité. PRIM avec clé, 5 req/s et 1 000/jour par défaut | Différer les transports publics |
| HeiGIT | Clé Standard gratuite documentée, plafond courant du compte non vérifié, attribution ORS/OSM | Différer l’intégration |
| Tavily et Nebius | 0 consommation réelle. Coûts hypothétiques et contrôles de compte ci-dessus | Enrichissement facultatif pour Tavily, condition centrale pour la démonstration agentique |

Références : [Limites IGN](https://cartes.gouv.fr/aide/fr/guides-utilisateur/utiliser-les-services-de-la-geoplateforme/limites-d-usage/) · [Données IGN](https://www.ign.fr/institut/des-donnees-et-logiciels-ouverts-au-service-de-la-nation) · [Base Adresse Nationale](https://adresse.data.gouv.fr/contenu-de-la-ban) · [Limites OpenAgenda](https://developers.openagenda.com/limites-et-erreurs/) · [Conditions HeiGIT](https://account.heigit.org/info/tos) · [Licence ODbL](https://opendatacommons.org/licenses/odbl/1-0/).

| Choix | Proposition et justification |
|---|---|
| Python, Pydantic, Pytest, icalendar | Éprouvés dans cette étude. Contrat typé en entrée, contrôles déterministes et relecture indépendante du calendrier par parseur. |
| REST et GBFS | Adaptateurs petits et indépendants avec provenance, horodatage et journal de requêtes. Les captures JSON suffisent à rejouer la Phase 0. |
| SQLite ou DuckDB | SQLite convient à un futur cache indexé par lieu, séance et date de lecture. DuckDB aurait un intérêt pour analyser des historiques plus volumineux. Aucun moteur de base nécessaire à l’essai réalisé. |
| Python simple ou OR-Tools | L’énumération suffit pour ce parcours à deux objectifs ordonnés. Tester OR-Tools si l’ordre, les créneaux et le volume de candidats augmentent. Aucune mesure comparative de performance effectuée. |
| Orchestration agentique | Après qualification, Nebius peut décider quoi rechercher, émettre un appel d’outil et réagir à un résultat manquant. La décision d’admissibilité reste en Python. Ni LangGraph ni MCP ne sont requis pour tester cette boucle dans un seul processus. |
| FastAPI et Streamlit | Une API ou une interface peuvent servir une démonstration ultérieure. Le résultat de cette phase est reproductible en ligne de commande. |

Le marché couvre déjà plusieurs usages : Que faire à Paris publie des sorties, Citymapper calcule des déplacements et Wanderlog assemble cartes et programmes. L’angle de portfolio crédible est de montrer pourquoi deux séances précises tiennent dans une fenêtre et un budget, quelle preuve soutient chaque étape et ce que fait l’agent lorsqu’une preuve manque. [Que faire à Paris](https://www.paris.fr/que-faire-a-paris) · [Citymapper Paris](https://citymapper.com/paris) · [Wanderlog](https://wanderlog.com/fr)

## Conditions pour lever le Go conditionnel

1. **Horaires.** Sur une deuxième période et des séances distinctes, confronter automatiquement les heures à une source autorisée ou à un libellé de séance non ambigu. Rejeter chaque conflit restant. Conserver comme test de régression le décalage de janvier.
2. **Agent.** Vérifier dans le compte Nebius le solde de la subvention, l’expiration, les modèles et l’absence de bascule payante. Mesurer cinq extractions, l’exactitude des contraintes et un choix d’outil réel. Ajouter une demande libre et une réponse d’outil incomplète pour éprouver l’adaptation avant de présenter cette capacité.
3. **Périmètre.** Retenir Paris, marche et séances dont prix, conditions et heure locale sont établis. Garder Vélib’, transports, calme garanti et billetterie hors des engagements tant que leurs preuves manquent. La demande illustrative « tech + exposition + travail au calme » reste ouverte. Un budget serré ou l’absence de solution doit produire une explication explicite.

Le journal contient 65 lectures instrumentées avec endpoint, date UTC, code HTTP, latence, schéma et résultat. Les requêtes d’événements ont pris 196 à 293 ms pour les deux strates lors du dernier relevé. Les dix tests Pytest, le typage et le lint passent. Le rejeu hors ligne reproduit exactement le plan JSON et les indicateurs archivés.

Le dossier joint contient les scripts, les données expurgées, le journal HTTP, les références manuelles, la matrice CSV, le plan JSON et le calendrier. Les éléments permettent de réexaminer cette décision hors ligne. Le développement du produit reste soumis à validation.
