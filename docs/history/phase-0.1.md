# CityFlow · Phase 0.1 — Agentic Validation & Benchmark

**Décision du 26 décembre 2026 · No-Go pour le lancement du MVP agentique dans les conditions actuelles.** L’extraction par modèle améliore le traitement des formulations libres. Ajouter la sélection dynamique des outils au workflow fixe donne exactement le même nombre de réussites, avec 41 générations supplémentaires sur 20 missions. Le seuil d’extraction de 90 % est manqué. Les contrôles de compte bloquent la validation de la combinaison Nebius et Tavily.

Deux programmes réels ont néanmoins été construits à Paris puis exportés sans présélection manuelle. Le troisième scénario a donné un refus motivé. Les contrôles automatiques ont bloqué les programmes incompatibles observés. Dépense API supplémentaire de **0 €**. Le résultat historique de la Phase 0 reste un Go conditionnel pour le socle piéton. [Rapport de Phase 0](https://app.notion.com/p/4414f267962281acad5ec8a672ddb2c3)

## Trois approches sur 20 scénarios réservés

Les bras B et C ont tourné avec le modèle réel Qwen 2.5 3B Q4_K_M déjà installé sur la machine, via Ollama. On mesure ici son comportement et celui de l’orchestration. La lecture authentifiée du catalogue Nebius est la seule requête Nebius effectuée. Les 20 cas reposent sur des activités, incidents et trajets synthétiques contrôlés. Les trois missions parisiennes sur données publiques sont évaluées séparément.

| Mesure | A · Déterministe | B · LLM puis chaîne fixe | C · LLM et choix d’outils |
|---|---|---|---|
| Intentions impératives exactes | 8/20, 40 % | 17/20, 85 % | 17/20, 85 % |
| Ensemble des outils attendus | 8/20 | 17/20 | 17/20 |
| Missions réussies, refus justifiés inclus | 8/20 | 17/20 | 17/20 |
| Programmes réalisables produits | 6/13 | 11/13 | 11/13 |
| Impossibilités correctement refusées | 2/3 | 3/3 | 3/3 |
| Informations insuffisantes correctement traitées | 0/4 | 3/4 | 3/4 |
| Programmes confirmés respectant les contraintes | 6/6 | 11/11 | 11/11 |
| Statuts des preuves entièrement concordants | 8/18 | 17/18 | 17/18 |
| Contradictions bien traitées | 1/3 | 3/3 | 3/3 |
| Replanifications réussies | 1/3 | 3/3 | 3/3 |
| Fausses confirmations | 0/6 | 0/11 | 0/11 |
| Actions exécutées, signal de fin inclus | 54 | 104 | 105 |
| Appels modèle | 0 | 20 | 61 |
| Tokens en entrée / sortie | 0 / 0 | 4 802 / 2 394 | 16 505 / 3 210 |
| Latence médiane par mission | moins de 1 ms | 1,440 s | 2,245 s |
| Durée cumulée des missions | 0,026 s | 28,744 s | 45,672 s |
| Coût d’API observé par mission | 0 € | 0 € | 0 € |
| Crédits Tavily dans ce benchmark fermé | 0 | 0 | 0 |

Les compteurs et durées proviennent des traces de chaque mission. L’arrondi à la milliseconde masque une partie du temps des refus immédiats de A. La médiane de C augmente de 56 % par rapport à B et le volume de tokens est multiplié par 2,74. Les deux approches gagnent neuf missions sur A. Le gabarit volontairement limité de A couvre les huit formulations structurées, ce qui explique sa faiblesse sur les douze demandes libres. Le gain mesuré concerne l’extraction.

**Les trois échecs de B et C sont les mêmes.** En T02 et T09, le modèle ajoute un objectif culturel à une demande tech. En T06, le départ à 12 h 30 devient 20 h 30, après l’heure limite de retour. Deux programmes réalisables sont perdus. T09 reste en attente d’une date, mais l’intention incorrecte lui coûte le point. Une sortie JSON bien formée peut donc être sémantiquement fausse.

**Ce que C a réellement décidé.** Sur 30 premiers choix de fonction, 19 passent directement le contrôle des arguments. Les 11 autres sont rejetés, puis récupérés par une nouvelle sélection JSON contrainte. Le modèle a sélectionné une recherche, une vérification ou un géocodage selon l’état. Le contrôleur a exécuté 75 transitions où une seule action était recevable. La métrique d’outils compare les ensembles finalement exécutés. Elle ne comptabilise pas les arguments rejetés comme des succès au premier essai. Les alternatives des cas synthétiques étaient déjà accessibles à la chaîne fixe. Cette expérience ne mesure pas de gain de recherche web.

## Missions autonomes sur données publiques

Les demandes imposent la marche, un départ et un retour à Châtelet et au moins 30 minutes par activité. Chaque durée IGN est arrondie à la minute supérieure et reçoit cinq minutes de marge. Les trois textes, enregistrés avant la collecte, sont reproduits dans l’annexe des missions. Une vérification déterministe supplémentaire compare l’intention extraite au texte explicite à gabarit. L’autonomie sur les formulations libres est mesurée par le benchmark.

| Mission | Résultat et décision observée | Durée C sans cache local |
|---|---|---|
| M1 · 16 janvier, 9 h–21 h, deux sorties culturelles, 0 € | 101 occurrences thématiques, 22 admissibles. Premier lot en échec. Le modèle choisit un deuxième lot puis le solveur trouve une séquence. Retour à 16 h 50. | 10,547 s, 29 lectures REST |
| M2 · 23 janvier, 10 h–20 h, tech puis exposition, 25 € | 23 occurrences thématiques. Les quatre candidats tech requièrent une réservation. Deux expositions admissibles ne suffisent pas. Refus pour preuves insuffisantes. | 3,558 s, 3 lectures REST |
| M3 · 6 février, 9 h–22 h, deux sorties culturelles, 0 € | 73 occurrences thématiques, huit admissibles. Premier lot suffisant, deux séances gratuites, retour à 18 h 09. | 7,086 s, 17 lectures REST |

**M1.** Enregistrement public de Métaclassique de 10 h 30 à midi, puis audition-concert au Centre Cerise de 15 h 30 à 16 h 30. La pause de 3 h 21 après le deuxième trajet reste libre. Le solveur privilégie le coût et la marche. Les organisateurs annoncent un accès sous réserve de capacité. [Médiathèque musicale](https://www.paris.fr/evenements/copie-de-enregistrement-public-de-l-emission-metaclassique-habiller-128341) · [Centre Cerise](https://www.paris.fr/evenements/audition-concert-au-centre-socioculturel-cerise-129407)

**M2.** Le prototype n’a trouvé aucune séance tech dont il puisse établir l’accès sans démarche préalable. La recherche est bornée et le lexique thématique est limité. Ce constat est local au catalogue examiné. [Ateliers numériques](https://www.paris.fr/evenements/ateliers-numeriques-34183) · [Atelier podcast](https://www.paris.fr/evenements/atelier-podcast-litteraire-culture-club-sur-les-ondes-49961)

**M3.** Café littéraire de 11 h à 12 h 30, puis concert « Une journée à Versailles » de 16 h à 17 h 30 à la mairie du 9e arrondissement de Paris. La collecte plafonnée à 300 fiches sur les 338 retournées par le filtre large limite la couverture. [Bibliothèque Jean d’Ormesson](https://www.paris.fr/evenements/cafe-litteraire-a-la-bibliotheque-jean-d-ormesson-128326) · [Mairie du 9e](https://www.paris.fr/evenements/une-journee-a-versailles-126632)

Les contrôles après exécution ont retrouvé les dates, lieux, tarifs et horaires des quatre activités sur les pages officielles. Les deux calendriers contiennent chacun deux séances et trois marches, avec cinq UID distincts et le fuseau Europe/Paris. Le rejeu des décisions reproduit les plans, les refus et les instants ICS pour les neuf combinaisons mission/approche. Les trois méthodes donnent le même résultat sur ces textes. Une campagne intégrale avec collecte fraîche confirme les trois résultats de C.

La première tentative M1 a révélé une liaison IGN nulle entre deux événements aux coordonnées identiques. Le correctif écarte cette liaison et permet l’exploration des autres paires. Le scénario a été conservé, ainsi que l’échec initial et le test de régression. La recherche du second lot après correction illustre une récupération effective sur les données municipales. La politique de repli fixe aboutit elle aussi au même programme.

## Horaires et qualité des preuves

| Comparaison automatique / annotation humaine | Janvier | Février |
|---|---|---|
| Séances distinctes | 14 | 18 |
| Accord strict du statut et des heures | 11/14 | 13/18 |
| Horaires vérifiables manuellement retrouvés | 10/10 | 13/13 |
| Heure acceptée en interne, page indécidable | 3 | 4 |
| Contradiction manuelle bloquée comme inconnue | 0 | 1 |

**24 accords stricts sur 32.** Toutes les occurrences examinées portent +02:00, incohérent pour l’hiver à Paris. Le moteur marque le décalage brut Contradicted. Pour établir une heure locale Verified, il rapproche l’identifiant municipal, l’URL, le lieu, la date et les heures de la séance avec le libellé officiel. Un libellé insuffisant conduit à Unknown. Les valeurs d’origine et les preuves normalisées sont conservées. Aucune soustraction uniforme d’une heure.

Les 23 horaires confirmables manuellement concordent. Sept acceptations supplémentaires reposent sur la seule fiche municipale. Le contrôle automatique a bloqué une plage 00 h–23 h 59 à Chaillot, dont la page publique indiquait deux visites distinctes. Sur 668 fiches du miroir OpenAgenda examinées, aucune des 32 cibles n’a obtenu de double source selon les critères stricts. Le témoin positif séparé retrouve deux séances au Grand Rex. Le rapprochement interne demeure utile, la couverture indépendante reste faible. [Paris Data](https://parisdata.opendatasoft.com/explore/dataset/que-faire-a-paris-/api/) · [Chaillot](https://www.paris.fr/evenements/visite-chaillot-experience-112541) · [Miroir OpenAgenda](https://public.opendatasoft.com/explore/dataset/evenements-publics-openagenda/)

## Accès, tarifs et protections

**Nebius Token Factory.** L’appel authentifié à /v1/models a retourné 17 modèles en 56 ms. Les trois candidats économiques comparés figurent dans ce catalogue. Qwen3-30B-A3B-Instruct-2507 est retenu pour la sonde au tarif publié de 0,10 $ en entrée et 0,30 $ en sortie par million de tokens. Le solde de la subvention, l’échéance et le blocage de la facturation hors crédits n’ont pu être établis. La génération, le JSON structuré et le tool calling sur Nebius restent non mesurés. Aucune inférence Nebius, aucun crédit Nebius consommé. [Fiche Qwen](https://nebius.com/models/Qwen/Qwen3-30B-A3B-Instruct-2507) · [Facturation Nebius](https://docs.tokenfactory.nebius.com/other-capabilities/billing-new)

À volume de tokens identique à la mesure locale, une projection au tarif public de Qwen3 donnerait environ 0,00120 $ pour les 20 missions B et 0,00261 $ pour C, soit 0,000060 $ et 0,000131 $ par mission. Les modèles, la tokenisation et les réponses diffèrent. Cette projection ne prédit pas la facture du compte.

**Tavily.** L’offre gratuite sans clé est limitée par le fournisseur. Le premier Search Basic a reçu HTTP 429 en 181 ms. Le client a interrompu les essais avant Extract. Une unité a été réservée sur le plafond de 30, aucun compte n’a été débité. Le service n’a renvoyé aucun compteur de consommation. La pertinence de Search, la capacité à résoudre un conflit par Extract et la recherche web adaptative demeurent indéterminées. [Accès sans clé](https://docs.tavily.com/documentation/keyless) · [Tarifs](https://docs.tavily.com/documentation/api-credits)

**Modèle local.** Dans deux dialogues distincts, Qwen 2.5 3B a sélectionné la bonne fonction puis rendu la valeur calculée après réception du résultat, 22 minutes avec marge et 1 020 secondes après conversion. Les quatre générations ont consommé 728 tokens entrants et 54 sortants. Ces mesures identifient le moteur effectivement employé pour la qualification locale.

## Architecture recommandée et conditions de reprise

```mermaid
flowchart TD
    U["Demande"] --> I["Extraction sous schéma et contrôle des champs"]
    I --> D{"Actions permises et budgets"}
    D --> R["Recherche Paris Data et lecture des preuves"]
    R --> V{"Séances corroborées et accès établi"}
    V -->|"Données insuffisantes"| D
    D -->|"Recherche complémentaire si autorisée"| W["Tavily"]
    W --> V
    V -->|"Candidats vérifiés"| G["Trajets piétons IGN"]
    G --> S["Solveur déterministe"]
    S -->|"Autre lot disponible"| D
    S --> P["Vérification indépendante des contraintes"]
    P -->|"Valide"| X["Export et relecture ICS"]
    D -->|"Arrêt"| F["Explication et preuves manquantes"]
```

Conserver Python, Pydantic, les adaptateurs REST, le solveur par énumération, icalendar et Pytest. Utiliser B comme référence pour la prochaine expérience. L’appel au modèle n’a d’intérêt démontré que pour comprendre davantage de demandes. Les étapes uniques et les vérifications restent déterministes. Une action inconnue, un paramètre supplémentaire ou un export prématuré échouent au contrôle. Les contenus web sont des données. Les appels sont bornés et le modèle ne reçoit aucun droit sur un calendrier personnel.

1. Refaire la qualification sur Nebius une fois les crédits et le plafond vérifiables, puis exécuter Search et Extract avec un quota gratuit disponible. Mesurer les crédits retournés et le taux de récupération d’une véritable information absente.
2. Corriger la confusion entre heure de départ et de retour et l’ajout d’un objectif non demandé. Geler ensuite un nouveau lot indépendant. Le seuil de 90 % demande au moins 18 extractions exactes sur 20.
3. Comparer B et C sur des cas où une autre source ou un autre outil peut réellement changer la décision. Compter les plans supplémentaires valides et les fausses confirmations, avec les mêmes budgets. Conserver B si la sélection dynamique n’apporte aucun gain.

L’étude reste limitée à une ville, un ancrage et trois dates réelles. Elle ne permet aucune extrapolation statistique en production. L’archive réunit les scripts, journaux expurgés, annotations, captures autorisées, scores par mission, tests, diagramme et calendriers. La décision porte sur le lancement du MVP agentique.
