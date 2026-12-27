# Phase 1.1 — Real-World Agentic Validation

## Décision pour le portfolio

CityFlow a produit un parcours réel de deux activités gratuites à Paris, dans les deux modes. Sur une autre demande, Nebius a choisi deux outils successifs selon les résultats de la recherche. Cette investigation s’est terminée sans horaire vérifié ni calendrier. La démonstration de portfolio peut présenter ces deux missions côte à côte.

| Question | Évaluation du 27 décembre 2026 |
| --- | --- |
| MVP fonctionnel en conditions réelles | Oui sur le parcours A. Deux exécutions indépendantes ont produit le même programme. |
| Autonomie agentique | Observée sur E. Deux décisions Nebius ont conduit à de vrais appels Tavily. |
| Récupération agentique jusqu’à l’ICS | Aucune observée. La seule récupération aboutie a été la pagination déterministe de A. |
| Valeur ajoutée face à Standard | Aucun programme ni horaire vérifié supplémentaire sur ces quatre paires. Conserver Standard par défaut. |
| Observabilité | Les compteurs de l’interface concordent avec les huit traces et les réservations SQLite. Une invocation d’outil peut être arrêtée avant toute requête distante. |
| Présentation professionnelle | Prête pour montrer le programme, l’usage raisonné des outils, les refus et les limites expérimentales. |

## Protocole et accès

A, B, C et D ont été définis avant les essais dans `cases.json`. Les critères portent sur la date, les heures, les objectifs, la gratuité, le public, l’accès, les trajets, le retour strict ou inclusif et la concordance des entrées ICS. L’attestation du titulaire a été renouvelée avant les appels. Les deux clés privées ont été chargées dans le processus du serveur. L’enveloppe initiale était de 10 générations et 10 unités Tavily restantes au registre. Le service réserve les unités avant l’envoi.

Chaque paire a utilisé le même texte, le même modèle Qwen3-30B-A3B-Instruct-2507 et le même validateur. Les huit extractions Nebius sont indépendantes. La comparaison a été lancée depuis Chrome avec confirmation du second mode. Agentique est passé en premier. Les captures confirment l’identité des données REST consultées entre les deux bras de chaque paire. Le cache partagé peut avantager la latence du second passage. Les recherches web sont propres à chaque exécution.

Après les trois premières paires, les quatre générations restantes ont été affectées à E. Un addendum a fixé le texte, la fenêtre et la règle de choix de la date avant son essai. Un comptage sur le catalogue public a trouvé dès le premier jour examiné une impasse comportant plusieurs actions. Ce cas ciblé ne mesure pas la fréquence de telles impasses. Aucun événement final n’a été choisi manuellement.

## Résultats par scénario

| Demande en heure de Paris | Standard | Agentique | Preuves |
| --- | --- | --- | --- |
| A · 6 février, deux sorties culturelles, 9 h–22 h | Programme et ICS | Même programme et ICS | Deuxième page lue par règle dans les deux modes. Aucune décision agentique superflue. |
| B · 24 janvier, exposition, 13 h et retour avant 18 h | Incomplète | Incomplète | 96 fiches lues, 8 séances correspondant au thème, 0 admissible. Horaires absents ou incohérents et conditions parfois inconnues. Aucun choix utile dans la fenêtre. |
| C · 30 janvier, exposition puis concert, 10 h–23 h | Incomplète | Incomplète | Trois pages, 16 séances correspondant aux thèmes, 2 admissibles, aucune exposition admissible. Aucune combinaison complète à soumettre au solveur. |
| E · 9 janvier, exposition puis concert, 8 h–23 h | Plafond de deux actions Tavily atteint | Plafond de trois générations atteint | Deux stratégies distinctes, aucune séance supplémentaire confirmée. |
| D · 29 janvier, concert, 17 h–17 h 20 | Hors lot direct | Contrôle hors ligne uniquement | Catalogue historique M3, réponse d’intention synthétique. Recherche incomplète expliquée et aucun ICS. |

Les deux calendriers A comprennent chacun cinq entrées, dont trois marches. Ils prévoient [Plume à la page](https://www.paris.fr/evenements/plume-a-la-page-special-prix-des-lecteurs-et-lectrices-127011) à 10 h 30 et [Une journée à Versailles](https://www.paris.fr/evenements/une-journee-a-versailles-126632) à 16 h. Le retour à Châtelet est prévu à 18 h 09. Les trajets utilisés dans les missions provenaient du cache IGN. Un contrôle séparé sans cache a interrogé le géocodage et les trois trajets. Les mètres et secondes retournés sont identiques. Les places restent inconnues.

## Ce que l’agent a fait sur E

1. Le catalogue ne fournit pas d’exposition vérifiée. La pagination initiale est imposée par le code. Après deux pages, trois séances sont admissibles sur 35 candidates, avec un objectif toujours manquant.
2. Nebius reçoit six actions autorisées, dont quatre lectures de fiches, une recherche et l’arrêt. Il choisit une recherche Tavily ciblée sur les expositions. Aucun lien retourné ne correspond exactement à un candidat du catalogue.
3. Cette observation est disponible au tour suivant. Parmi cinq actions, Nebius choisit la lecture de la [fiche municipale Elles vécurent heureuses](https://www.paris.fr/evenements/elles-vecurent-heureuses-une-exposition-gratuite-sur-les-contes-de-fees-a-decouvrir-en-janvier-129513). L’extraction retrouve le titre, le lieu et la rue. L’heure de la séance reste inconnue après vérification.
4. Le choix suivant est interrompu localement avant envoi. La trace conserve l’erreur et le compteur reste à trois générations effectuées. Le moteur ne délivre aucun ICS.
5. Standard a lu deux fiches par règle fixe. Sa troisième tentative de lecture apparaît dans la trace avec le motif de blocage. Deux actions Tavily ont été réservées. Les deux modes ont chacun utilisé un crédit déclaré.

## Mesures des huit exécutions

| Cas | Mode | Latence ms | Générations | Outils invoqués | Tokens entrée / sortie | Tavily déclaré / réservé | Coût estimé USD |
| --- | --- | ---: | ---: | ---: | --- | --- | ---: |
| A | Standard | 554 | 1 | 10 | 204 / 64 | 0 / 0 | 0,0000396 |
| A | Agentique | 1 408 | 1 | 10 | 204 / 64 | 0 / 0 | 0,0000396 |
| B | Standard | 445 | 1 | 1 | 206 / 68 | 0 / 0 | 0,0000410 |
| B | Agentique | 1 068 | 1 | 1 | 206 / 68 | 0 / 0 | 0,0000410 |
| C | Standard | 476 | 1 | 3 | 207 / 68 | 0 / 0 | 0,0000411 |
| C | Agentique | 1 550 | 1 | 3 | 207 / 68 | 0 / 0 | 0,0000411 |
| E | Standard | 4 376 | 1 | 5 | 203 / 65 | 1 / 2 | 0,0000398 |
| E | Agentique | 5 454 | 3 | 4 | 1 442 / 116 | 1 / 2 | 0,0001790 |

La fidélité des champs proposés par Nebius atteint 6/8. Sur B, les deux extractions ont ajouté un objectif « culture » à l’exposition demandée. Le contrôle de fidélité a supprimé cet ajout avant la recherche. Les huit contrats finaux correspondent aux annotations. Toutes les dates sont correctes et aucune réponse n’a été tronquée. Le lot comporte quatre formulations distinctes.

## Vérification de l’interface et correctif

L’audit rapproche les identifiants, les états, les messages, les appels d’outils, les décisions, les temps, les tokens, les montants arrondis et les crédits du panneau avec les traces backend. Les huit identifiants sont distincts. Les chronologies et les réservations ont été confrontées aux données des missions. Chaque programme a passé le validateur et la relecture des UID, des heures et des sources de son calendrier.

La rubrique « récupération » de la comparaison indique si un programme a été obtenu après une difficulté. Sur A elle affiche une réussite alors que « activation de l’agent » indique non. Pour expliquer le rôle du modèle, lire ces deux indications ensemble et consulter la chronologie. La comparaison affiche les crédits Tavily déclarés. La vue détaillée affiche aussi les réservations.

Un test de régression a reproduit la cardinalité trop permissive du schéma compact pour une exposition. Le schéma borne désormais le nombre et le vocabulaire des objectifs aux éléments reconnus dans la demande. Le test passe, ainsi que l’ensemble des 242 tests Python, le typage et le lint. Le correctif a été évalué hors ligne après épuisement de l’enveloppe. Les huit essais authentifiés conservent leurs résultats initiaux.

## Consommation et limites

**10 générations, 2 879 tokens entrants, 581 sortants, 0,0004622 USD estimé sur les crédits Nebius existants. Tavily a déclaré 2 crédits pour 4 unités réservées. Dépense supplémentaire de 0 € selon les protections de compte confirmées.** Le coût est calculé sur l’usage déclaré. Aucun relevé de facturation indépendant n’a été consulté.

| Registre | Départ | Clôture | Plafond |
| --- | ---: | ---: | ---: |
| Générations | 235 | 245 | 245 |
| Tokens réservés | 932 390 | 972 602 | 1 400 000 |
| USD réservés | 0,1007894 | 0,1053386 | 0,15 |
| Unités Tavily | 20 | 24 | 30 |

Les plafonds expérimentaux sont asymétriques en générations car Standard utilise une seule extraction. E a atteint une autre limite dans chaque mode. Le protocole ne permet pas de prédire ce qu’aurait donné une investigation plus longue. Les temps de rejeu sont exclus des comparaisons.

## Reproduire sans crédits

Depuis le dépôt CityFlow, avec les dépendances verrouillées installées, exécuter les commandes suivantes. Le rejeu utilise les réponses de modèle, le catalogue, les trajets et, pour les pages Tavily, les faits projetés enregistrés. La sélection des outils, les contrôles et les calendriers sont recalculés. La projection depuis le texte intégral des pages n’est pas reproduite. Les huit statuts, décisions et segments correspondent aux traces.

```sh
PYTHONPATH=. uv run --offline --locked python validation/phase1.1/replay.py
uv run --offline --locked python validation/phase1.1/audit.py
uv run --offline --locked pytest -q
```

Le dossier `validation/phase1.1/` contient les demandes exactes, le protocole, son addendum, le CSV comparatif et les dossiers de mission. Chaque dossier associe l’intention et la trace à ses sources, ses mesures de consommation et ses captures d’écran. Les calendriers figurent dans `A-standard/` et `A-agentic/`. Les captures de l’interface proviennent des missions du 27 décembre en direct.

Données municipales issues de [Que faire à Paris ?](https://opendata.paris.fr/explore/dataset/que-faire-a-paris-/information/) sous [ODbL 1.0](https://opendatacommons.org/licenses/odbl/1-0/). Itinéraires IGN [BD TOPO®](https://www.data.gouv.fr/datasets/bd-topo-r) et géocodage [BAN](https://www.data.gouv.fr/datasets/base-adresse-nationale) sous [Licence Ouverte](https://www.data.gouv.fr/pages/legal/licences/etalab-2-0). Les millésimes des itinéraires figurent dans `ign.json`. Les pages municipales et leurs contributeurs conservent leurs droits sur les contenus. Les captures web se limitent aux liens et faits utiles.
