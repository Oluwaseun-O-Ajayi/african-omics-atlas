# Utiliser l'Atlas comme jeu de données de recherche

L'Atlas est conçu pour que ses fiches puissent être analysées, et pas seulement consultées : par exemple, comment l'origine du financement est liée à qui dirige les études omiques africaines, où les échantillons sont mesurés et où les données sont conservées, par pays et dans le temps. Cette page décrit les fichiers, les variables et les limites que toute analyse de ce type doit mentionner.

## Fichiers

| Fichier | Unité | Où |
|---|---|---|
| `atlas-studies.csv` | Une ligne par étude | Section « Données » du site et chaque version publiée |
| `atlas-assays.csv` | Une ligne par analyse (bloc de méthode) au sein d'une étude | Idem |
| `atlas-studies.json` | Fiches complètes avec indicateurs dérivés | Idem |
| API (`api/`) | Un fichier JSON par étude, plus des index | Site |

Pour une analyse publiée, utiliser les fichiers d'une version numérotée et citer son DOI Zenodo. Les fichiers en ligne changent chaque semaine ; seule une version permet de reproduire un résultat.

## Variables pour les questions de financement

| Colonne | Signification |
|---|---|
| `year` | Année de publication |
| `atlas_countries` | Pays africains auxquels l'étude est rattachée (origine des échantillons, direction ou mesure) |
| `first_author_country`, `senior_author_country` | Pays de l'affiliation principale du premier et du dernier auteur |
| `funders`, `funding_countries`, `funder_rors` | Financeurs nommés, leurs pays et leurs identifiants ROR lorsqu'ils sont liés |
| `funding_evidence` | `stated` (vérifié dans l'article), `structured_metadata` (métadonnées de financement de l'éditeur), `not_stated`, `not_reviewed` |
| `ind_funding` | `african`, `mixed`, `external`, `none` (l'article indique l'absence de financement externe), `unknown`, `not_reviewed` |
| `ind_leadership`, `ind_measurement`, `ind_data_custody` | Les trois autres indicateurs, définis dans le guide de curation |
| `status` | `verified` (vérifié par un curateur) ou `indexed` (accepté à partir du titre, du résumé et des données structurées) |

Les financeurs internationaux sont enregistrés sous le pays de leur siège (guide de curation, Financement).

## Limites à mentionner dans toute analyse

1. **Couverture.** L'Atlas contient les études qu'il a trouvées. La collecte s'appuie sur OpenAlex, Europe PMC, PubMed et des entrepôts de données, qui indexent mieux les revues anglophones et internationales que les revues africaines et francophones. Présenter les résultats comme portant sur « les études de l'Atlas », en indiquant à côté le rappel mesuré de l'Atlas (`docs/accuracy.md`).
2. **Un financement manquant n'est pas une absence de financement.** `not_reviewed` et `unknown` signifient que le financement n'est pas connu. Seul `none` signifie que l'article indique qu'il n'y a pas eu de financement externe. Exclure les deux premiers des proportions, ou les analyser comme un groupe à part ; ne jamais les traiter comme non financés.
3. **Les métadonnées de financement sont incomplètes.** Les éditeurs déposent des métadonnées de financement pour certains articles et pas pour d'autres, et n'indiquent parfois qu'une partie des financeurs. Pour une analyse stricte, se limiter à `funding_evidence = stated`, et montrer comment le résultat change lorsque `structured_metadata` est inclus.
4. **Fiches indexées et vérifiées.** Les fiches indexées ont un taux d'erreur mesuré (`docs/accuracy.md`). Présenter les résultats pour les seules fiches vérifiées et pour l'ensemble des fiches.
5. **Pas de montants.** Les articles indiquent rarement le montant des subventions ; l'Atlas enregistre donc qui a financé une étude, pas combien. Les questions de montants nécessitent des bases de données de subventions, reliées par les identifiants ROR des financeurs et les numéros de subvention.
6. **Délai de publication.** Un financement apparaît dans les articles plusieurs années après son attribution. Les effets d'un programme lancé une année donnée se voient dans les années de publication suivantes.
7. **On compte des études, pas des personnes ni une qualité.** Un nombre d'études ne dit rien de la taille ou de l'importance d'une étude. L'Atlas ne publie aucun score de chercheurs ou d'institutions, et ses données ne doivent pas servir à en construire.

## Plans d'étude possibles

- Part des études dirigées depuis l'Afrique selon la catégorie de financement, par pays et par année, avec les dénominateurs.
- Les études financées depuis l'Afrique sont-elles plus souvent mesurées et conservées en Afrique que celles financées de l'extérieur, à type d'omique et type d'échantillon comparables ?
- Évolution des indicateurs d'un pays avant et après un programme de financement donné, en tenant compte du délai de publication et avec un pays de comparaison.

## Citer

Citer le DOI de la version (voir `CITATION.cff`) et, lorsque la méthode compte, l'article de présentation de la base de données une fois publié. Merci de nous signaler les publications qui utilisent l'Atlas, à l'adresse indiquée en bas de chaque page, afin qu'elles puissent être répertoriées.
