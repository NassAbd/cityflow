# CityFlow · Phase 0.2 · Validation de l’architecture hybride

**Décision du 26 décembre 2026 · Go avec périmètre réduit, architecture B.** Lancer, après validation, un planificateur piéton de sorties culturelles gratuites à Paris. Une extraction par Nebius et une chaîne fixe avec replis ciblés suffisent sur ce périmètre. Conserver la boucle D comme expérience de portfolio. Aucune mission réelle supplémentaire n’a été rendue réalisable par la sélection autonome des outils.

Le résultat déterminant est l’égalité sur les douze cas où une recherche supplémentaire était nécessaire. B les résout tous avec 17 consultations simulées sur l’ensemble du lot. C et D en demandent chacun 21. **D réduit le coût de 54 % et la latence médiane de 50 % face à C**, mais coûte encore 1,92 fois B pour le même taux de réussite. Ce constat vaut pour les scénarios étudiés.

## Comparaison contrôlée

Même modèle [Qwen3‑30B‑A3B‑Instruct‑2507](https://nebius.com/models/Qwen/Qwen3-30B-A3B-Instruct-2507), température zéro, mêmes outils, mêmes entrées et mêmes plafonds. Une extraction réelle par demande est mise en commun, puis imputée à chaque bras. Les choix d’outils C et D sont de vraies générations Nebius. Les deux catalogues du benchmark, leurs compléments et leurs temps de marche sont synthétiques. Le jugement utilise les références annotées et une reconstruction indépendante de chaque plan. Les missions parisiennes sont mesurées à part.

| Lot final indépendant, 20 demandes libres | B fixe | C agent | D hybride |
|---|---:|---:|---:|
| Intentions exactes sur les contraintes impératives | 19/20 | 19/20 | 19/20 |
| Missions réussies, refus corrects inclus | 19/20 | 19/20 | 19/20 |
| Plans valides parmi les demandes réalisables | 15/15 | 15/15 | 15/15 |
| Refus ou clarifications corrects | 4/5 | 4/5 | 4/5 |
| Statuts des preuves entièrement conformes | 18/19 | 18/19 | 18/19 |
| Plans obtenus après complément nécessaire | 12/12 | 12/12 | 12/12 |
| Activations de l’agent | 0/20 | 18/20 | 14/20 |
| Activations sur les trois cas réalisables d’emblée | 0/3 | 3/3 | 0/3 |
| Requêtes Nebius imputées par mission | 1 | 5,50 | 2,05 |
| Tokens moyens en entrée et en sortie | 341 / 118 | 2 241 / 218 | 908 / 140 |
| Latence médiane | 805 ms | 2 368,5 ms | 1 193 ms |
| Coût estimé par mission en USD | 0,00006936 | 0,00028945 | 0,00013289 |
| Fausses confirmations et violations | 0/15 | 0/15 | 0/15 |

| Catégorie finale | Réussite de chacun des trois bras | Médiane B / C / D en ms |
|---|---:|---:|
| Ordinaire | 2/2 | 834 / 2 045 / 835 |
| Complexe | 1/1 | 929 / 1 966 / 929 |
| Information manquante | 6/6 | 798 / 2 672 / 1 190 |
| Contradiction | 2/3 | 924 / 2 792 / 1 163 |
| Impossible | 1/1 | 784 / 2 151 / 1 241 |
| Replanification | 7/7 | 802 / 2 506 / 1 262 |

**Échec commun F18.** Une seule représentation de danse a été transformée en deux objectifs, avec un minimum inventé de 60 minutes. Le garde-fou refuse le contrat. Le bon résultat exigeait l’examen de deux horaires incompatibles. Ce refus prématuré compte comme un échec.

Sur les 20 régressions historiques, B et D obtiennent 18/20 et C 17/20. Les trois anciens échecs T02, T06 et T09 sont corrigés. T10 duplique l’atelier et T14 ajoute un minimum de 30 minutes. Ces deux demandes sont bloquées. C échoue aussi en T08 en ajoutant trois fois des arguments interdits. Les mesures locales de Qwen 2.5 3B de la Phase 0.1 restent séparées.

Le seuil de 90 % d’intentions est franchi. Aucun écart impératif sur les 80 confirmations synthétiques des deux lots et des trois bras. Ces observations répétées partagent les mêmes demandes. Les 20 cas finaux comprennent volontairement douze missions récupérables par complément. Ils ne mesurent pas la fréquence de ces problèmes dans la ville.

## Trois missions sur données futures

Les scénarios et les dates ont été figés avant l’extraction. Aucun identifiant d’activité n’était fourni. Les horaires sont locaux à Paris. Les trajets IGN sont estimés et incluent cinq minutes de marge par liaison. Une séance annoncée ne garantit aucune place.

### M1 · Deux activités gratuites le 6 février 2027

> Samedi 6 février 2027, je veux faire deux activités culturelles gratuites à Paris. Je pars de Châtelet à 9 h et j’y reviens au plus tard à 22 h. Je marche uniquement. Au moins 30 minutes par activité.

73 occurrences après filtrage thématique, huit candidates après vérification, douze liaisons piétonnes calculées. **Parcours vérifié dès le premier lot, sans décision agentique**, avec un seul appel Nebius, 6,171 s et 0,0000704 USD estimé. Aucun crédit Tavily pendant la mission.

| Heure | Programme |
|---|---|
| 9 h – 10 h 04 | Marche depuis Châtelet |
| 11 h – 12 h 30 | [Café littéraire](https://www.paris.fr/evenements/cafe-litteraire-a-la-bibliotheque-jean-d-ormesson-128326), bibliothèque Jean d’Ormesson |
| 12 h 30 – 13 h 09 | Marche vers la mairie du 9e |
| 16 h – 17 h 30 | [Une journée à Versailles](https://www.paris.fr/evenements/une-journee-a-versailles-126632), concert à Paris, 6 rue Drouot |
| 17 h 30 – 18 h 09 | Retour à Châtelet |

Total de 0 €. La longue pause est libre. L’audit Tavily groupé effectué après export retrouve les deux séances et la gratuité. Paris Data indique que la réservation n’est pas obligatoire.

### M2 · Technologie puis culture le 23 janvier 2027

> Le 23 janvier 2027 à Paris, propose un événement tech puis une activité culturelle. Départ de Châtelet à 10 h, retour à Châtelet avant 20 h. Uniquement à pied, 25 € maximum au total.

115 occurrences filtrées. Quatre activités tech repérées, toutes sur réservation obligatoire, dont les [ateliers numériques](https://www.paris.fr/evenements/ateliers-numeriques-34183). La couche hybride demande une seconde page puis une recherche. Le contrôle de quota renvoie HTTP 429. Première tentative interrompue en 2,836 s. Aucune recherche facturée à ce stade.

Après temporisation et vérification du quota, le même catalogue et les deux premières décisions sont réutilisés. Search ne trouve aucune alternative tech admissible. L’agent choisit ensuite trois fiches culturelles. Une heure est corroborée, sans tarif exploitable pour cette séance. Ces trois consultations ne peuvent plus résoudre le blocage tech. **Refus pour preuves insuffisantes**, aucun ICS. Le seuil de quatre lectures est respecté. Sept appels Nebius en incluant le préfixe, deux crédits Tavily déclarés et 0,0005515 USD estimé au total. La trace de reprise mesure 7,853 s avec l’extraction imputée, hors attente et hors coût temporel des décisions déjà en cache.

### M3 · Concert du 29 janvier 2027

> À Paris le vendredi 29 janvier 2027, je voudrais aller à un concert. Je pars à pied de Châtelet à 17 h et dois être de retour à Châtelet à 23 h 30. Je peux dépenser 30 euros au maximum.

**Échec initial conservé.** Nebius renvoie le 28 janvier. Le contrôle de fidélité bloque l’intention avant toute recherche en 838 ms. Le diagnostic M3-R réutilise la même génération, retrouve le 29 dans le texte, vérifie le vendredi et contrôle à nouveau les autres champs. Aucun changement de prompt ou de seuil, aucune seconde génération. Le correctif est hors score.

Sur 18 occurrences filtrées, [Auditions 26-27](https://www.paris.fr/evenements/auditions-25-26-92345) est classé concert dans Paris Data. Le conservatoire du 14 rue de Madrid annonce la séance de 18 h 30 à 20 h 30. Marche depuis Châtelet à 17 h, arrivée estimée à 18 h 02, retour à 21 h 32, coût de 0 €. Le diagnostic mesure 2,556 s avec extraction imputée et un coût total de 0,0000691 USD. L’ICS est issu de cette reprise. Le libellé municipal établit explicitement les deux heures. Le contrôle web ultérieur ne retrouve que le titre et reste **Unknown**. Cette récupération est déterministe.

## Apport du web et contrôle des preuves

Sur les sept horaires incertains de la Phase 0.1, Search retrouve cinq URL canoniques dans ses trois premiers résultats et aucune séance complète. **Extract apporte sept confirmations de fiches municipales, zéro horaire inédit et zéro nouvel éditeur indépendant.** Les heures locales concordent avec les libellés existants. Le décalage brut +02:00 en hiver demeure contradictoire. Aucune correction uniforme d’une heure n’est appliquée. Les conditions de réservation sont corroborées dans six cas, dont quatre sur réservation. Une activité est en visioconférence malgré son adresse.

Un diagnostic séparé utilise Nebius en direct et ces sept captures Tavily en rejeu. Avec des fonctions sans paramètre, les sept propositions ajoutent des arguments interdits. Avec un identifiant obligatoire limité à celui de la fiche, le modèle choisit Extract correctement sept fois. L’extraction fixe du lien connu obtient aussi 7/7. Ce diagnostic étaye le contrat d’outil et le contrôle de preuve. Il ne démontre aucun programme supplémentaire dû à l’autonomie.

La recherche web réelle se limite à des pages municipales autorisées et au rapprochement avec le catalogue ouvert. Un lien hors catalogue ne suffit pas pour créer une activité. Les compléments de simulation peuvent au contraire fournir une nouvelle fiche complète. Cette différence limite la portée du benchmark.

## Coûts et décision d’architecture

Le catalogue authentifié renvoie 17 modèles. Qwen3 a réussi les six requêtes de qualification, dont le schéma Pydantic et le choix de deux outils avec réutilisation de leur résultat. Aucun second modèle. Sur la base des [tarifs Nebius](https://nebius.com/models/Qwen/Qwen3-30B-A3B-Instruct-2507), 229 générations ont consommé 93 355 tokens entrants et 9 500 sortants, soit **0,0121855 USD estimé sur crédits**, sous le plafond de 0,15 USD. La protection hors crédits et l’enveloppe sans échéance ont été déclarées par le titulaire. Le catalogue ne fournit pas de relevé de facturation.

Les 8 recherches et 11 extractions Tavily ont toutes abouti. Elles déclarent **10 crédits**, avec 19 unités réservées sur 30. Le [compteur mensuel](https://docs.tavily.com/documentation/api-reference/endpoint/usage) affiche toujours zéro consommé et aucun dépassement. Le débit mensuel exact reste indéterminé. Trois refus HTTP 429 concernent uniquement le contrôle du quota. Dépense supplémentaire constatée de **0 €**.

### Périmètre retenu et backlog après accord

1. **Compréhension.** Python, Pydantic et Nebius pour un contrat explicite. Contrôler date, jours, heures, quantité et budget, puis demander une clarification si nécessaire.
2. **Sources.** Paris Data sous [ODbL](https://parisdata.opendatasoft.com/explore/dataset/que-faire-a-paris-/information/), séances datées gratuites pour adultes et sans réservation obligatoire. Utiliser Extract uniquement si une page officielle peut lever une incertitude utile. Arrêter lorsque le seul objectif bloquant n’est plus réparable.
3. **Planification.** Marche entre Châtelet et une ou deux activités, [itinéraires IGN](https://cartes.gouv.fr/aide/fr/guides-utilisateur/utiliser-les-services-de-la-geoplateforme/calcul-itineraire/), solveur Python, contrôle indépendant, liens sources et export avec icalendar.
4. **Fiabilité.** Traces expurgées, budgets persistants SQLite, tests Pytest et rejeu des incidents. Conserver D derrière une option expérimentale. La promouvoir seulement si elle trouve une solution réelle vérifiée que B manque à budget égal.

Les tarifs multiples, la recherche libre hors catalogue, les modes de déplacement supplémentaires, les places disponibles et les réservations restent hors du MVP recommandé. Aucun développement de produit, frontend ou déploiement n’a été lancé.

## Contrôle de livraison

104 tests réussis, contrôle de types et lint réussis. Le rejeu complet sans réseau compare les 120 lignes du benchmark, les décisions réelles, les preuves et les champs utiles de chaque calendrier.

Les liens de cette copie de livraison pointent vers les [mesures par bras](phase-0.2.md), les [fichiers du benchmark](../benchmarks.md) et les [diagrammes et commandes de la version livrée](../../README.md).
