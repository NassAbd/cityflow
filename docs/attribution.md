# CityFlow data and third-party credits

CityFlow contains information from [Que Faire à Paris ? — Évènements et activités](https://opendata.paris.fr/explore/dataset/que-faire-a-paris-/information/), published by the Direction de la Communication, Ville de Paris, under the [Open Database License 1.0](https://opendatacommons.org/licenses/odbl/1-0/).

Walking estimates use IGN Géoplateforme and [IGN BD TOPO®](https://www.data.gouv.fr/datasets/bd-topo-r). Address lookup uses the [Base Adresse Nationale](https://www.data.gouv.fr/datasets/base-adresse-nationale) via IGN. Both datasets are available under the [Etalab Open Licence 2.0](https://www.data.gouv.fr/pages/legal/licences/etalab-2-0).

CityFlow selects individual sessions, checks their constraints and adds travel buffers. A listing does not establish seat availability. Route estimates do not account for every closure or accessibility need. The publishers do not endorse the resulting plans.

## Publishing plans and replay data

- **Plans and calendars.** Keep the Paris dataset name, publisher and licence visible with public results. Include links to the dataset and licence, or their full URLs in plain text exports. Keep links to individual event pages for verification. See the [Paris Data terms](https://opendata.paris.fr/terms/terms-and-conditions/) and [ODbL §4.3](https://opendatacommons.org/licenses/odbl/1-0/).
- **Database copies.** Preserve source notices and the licence URI in distributed databases and accompanying documentation. The Paris event subsets in the replay files are filtered by date and location. They retain selected fields, split occurrences into sessions and flag possible admission restrictions. The Paris database portions remain under ODbL 1.0. Public use of a derivative database, including through a plan made from it, requires sharing the derivative database or a complete machine-readable set or method of changes, including additions, free online. See [ODbL §§4.2–4.6](https://opendatacommons.org/licenses/odbl/1-0/). Keep unrelated data and application code under their respective terms.
- **Dates and provenance.** The Open Licence requires the source and latest update date of the reused information. A link providing effective attribution is permitted. Preserve the routing graph date from `resourceVersion` when available. The M1 replay uses graphs dated 25 and 26 December 2026. M3 uses 26 December 2026. Both Paris Data snapshots report an update on 26 December 2026. The address projections omit the BAN edition. Consult the linked source metadata and keep retrieval dates distinct from data editions.

## API access and content rights

The [IGN API terms](https://cartes.gouv.fr/cgu/) require compliance with each dataset licence and service documentation. The published per-IP ceilings are 10 requests per second for [routing](https://cartes.gouv.fr/aide/fr/guides-utilisateur/utiliser-les-services-de-la-geoplateforme/calcul-itineraire/) and 50 for [geocoding](https://cartes.gouv.fr/aide/fr/guides-utilisateur/utiliser-les-services-de-la-geoplateforme/geocodage/). CityFlow uses the pedestrian profile with `bdtopo-osrm` and the address index for geocoding.

[Tavily Search and Extract](https://www.tavily.com/terms) can corroborate facts on Paris.fr. [Tavily’s attribution guidance](https://help.tavily.com/articles/4716869118-attribution-third-party-content-rights) requires no Tavily credit and grants no rights over third-party content. Under the [Paris.fr terms, especially §7.2](https://www.paris.fr/pages/mentions-legales-235), contributors retain their rights. Link to the event page and reuse relevant facts. Do not republish page text, images, logos or personal contact details on the strength of the database licence alone.

[Nebius Token Factory](https://docs.tokenfactory.nebius.com/quickstart) hosts [Qwen3-30B-A3B-Instruct-2507](https://huggingface.co/Qwen/Qwen3-30B-A3B-Instruct-2507). The model card lists Apache 2.0. CityFlow calls the hosted API and distributes no model weights. Access depends on the [Nebius agreement](https://docs.nebius.com/legal/agreement), applicable [service terms](https://docs.nebius.com/legal) and the account’s credits. See the [Token Factory transition notice](https://docs.tokenfactory.nebius.com/legal/terms-of-service) for accounts with active reserves. Neither hosted service is an open data source.

## Fonts and icons

Keep the complete notices from `web/public/licenses.txt` with every distributed frontend build. The file contains the licences shipped with these pinned packages.

| Asset | Copyright | Package and licence |
| --- | --- | --- |
| [Inter](https://github.com/rsms/inter) | © 2020 The Inter Project Authors | `@fontsource-variable/inter` 6.0.0 · [SIL OFL 1.1](https://openfontlicense.org/open-font-license-official-text/) |
| [Manrope](https://github.com/googlefonts/manrope) | © 2018 The Manrope Project Authors | `@fontsource-variable/manrope` 6.0.0 · [SIL OFL 1.1](https://openfontlicense.org/open-font-license-official-text/) |
| [Lucide](https://lucide.dev/license) | © 2026 Lucide Icons and Contributors | `lucide-react` 1.96.0 · ISC |
| [Feather-derived icons](https://lucide.dev/license) | © 2013–present Cole Bemis | Included in `lucide-react` · MIT |

Keep the fonts under the OFL and include their copyright and licence texts. The OFL prohibits selling the fonts by themselves. Preserve the ISC and MIT notices with the bundled icons. Refresh the notices when upgrading packages.

## Portfolio screenshots and trace extract

The three images in `docs/images/` show CityFlow's own interface rendering a saved mission recorded on 27 December 2026 UTC. The public event names, session times and venue facts come from Ville de Paris. Walking estimates use IGN. [Selected events and municipal links](../records/recovery.json) · [Paris catalogue and licence](https://www.data.gouv.fr/datasets/que-faire-a-paris-evenements-et-activites) · [IGN BD TOPO®](https://www.data.gouv.fr/datasets/bd-topo-r) · [Base Adresse Nationale](https://www.data.gouv.fr/datasets/base-adresse-nationale)

The extract retains selected original trace fields and public occurrence identifiers. Its catalogue-derived fields retain the ODbL notice. The screenshots use the application's original illustrations and bundled fonts and icons.
