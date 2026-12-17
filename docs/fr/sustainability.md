# Déclaration de pérennité

L'African Omics Atlas est conçu pour fonctionner pendant des décennies, pour un coût presque nul, avec peu de travail courant, et pour rester utilisable là où la connexion et les budgets sont limités.

## Financement et coût de fonctionnement

| Poste | Service | Coût |
|---|---|---|
| Code, historique, dépôts, automatisation | GitHub (dépôt public, Actions, Pages) | Gratuit pour les dépôts publics |
| Archives des versions avec DOI | Zenodo (CERN) | Gratuit |
| Archive du code source | Software Heritage | Gratuit |
| Miroir | Codeberg ou GitLab | Gratuit |
| Nom de domaine | N'importe quel bureau d'enregistrement, détenu à titre personnel | Environ le prix d'un domaine chaque année |

Aucune subvention n'est nécessaire pour maintenir l'Atlas en ligne. Les financements futurs serviront à la curation, à la formation et au rayonnement ; la pérennité des fiches n'en dépend jamais.

## Financer la croissance sans vendre les données

Faire fonctionner l'Atlas ne coûte presque rien ; le faire grandir (curateurs dans chaque région, relecture en français et dans d'autres langues, formation, rapport annuel) a un coût. Cette croissance sera financée de manière à garder les données ouvertes et indépendantes :

- **Subventions et bourses** pour la curation, la formation et le rapport annuel, auprès de financeurs des infrastructures de recherche, de la science ouverte et de la science en Afrique.
- **Partenaires institutionnels** (universités, conseils de la recherche, plateformes, consortiums) qui soutiennent la curation dans leur pays ou leur domaine, mentionnés sur la page « Participer ».
- **Analyses et notes de synthèse commandées**, fondées sur les données publiques, pour des financeurs, des gouvernements et des revues. L'analyse est payante ; les données qu'elle utilise restent gratuites pour tous.
- **Formations** au dépôt, à la gestion des données et aux indicateurs, pour les laboratoires et les programmes doctoraux.

Règles qu'aucun financement ne modifie :

1. Les fiches, les identifiants, les téléchargements et l'API restent gratuits et ouverts (CC BY 4.0). Personne ne paie pour figurer dans l'Atlas, et personne ne peut payer pour en être retiré ou pour modifier une fiche.
2. L'Atlas ne publie aucun score ni classement de chercheurs ou d'institutions, payant ou non.
3. Un financeur ou un partenaire n'a aucun droit de regard sur les fiches, les définitions ou les indicateurs publiés, y compris ceux qui concernent ses propres financements. Les définitions ne changent que selon la procédure décrite dans la page de gouvernance, chaque changement étant consigné dans le journal des modifications.
4. Chaque source de financement est publiée avec son montant et son objet.

## Aspects techniques

- Le site est statique : des fichiers simples construits à partir des fiches. Il n'y a ni serveur ni base de données à maintenir, à mettre à jour ou à payer.
- Chaque modification est vérifiée automatiquement (schéma, vocabulaires, registre des identifiants, tests) avant publication. Une vérification échouée arrête la publication et laisse le site en ligne inchangé.
- La publication remplace tout le site d'un coup : les visiteurs ne voient jamais une page à moitié mise à jour, et la maintenance courante n'entraîne aucune interruption.
- Un contrôle hebdomadaire teste le site en ligne, les fiches et l'accès aux dépôts sous embargo, et ouvre un ticket (qui envoie un courriel à la personne responsable) en cas de problème.
- Les formats sont ouverts et simples (YAML, JSON, CSV, HTML), lisibles sans logiciel particulier dans plusieurs décennies.

## Aspects environnementaux

Les pages stockées ne demandent aucun calcul à chaque visite. Le site ne charge aucun script, police, traceur ou publicité de tiers, et les graphiques sont dessinés dans le navigateur du visiteur à partir de petits fichiers de données. La page d'accueil charge une version allégée de chaque fiche et ne récupère les mots utilisés pour la recherche que lorsque quelqu'un lance une recherche ; elle s'ouvre donc rapidement sur une connexion mobile lente.

## Aspects sociaux et scientifiques

- Un dépôt prend quelques minutes, ne demande aucun logiciel et fonctionne sur un téléphone.
- Les règles, les définitions et chaque chiffre sont publics et versionnés : les résultats peuvent être vérifiés, contestés et reproduits.
- La reconnaissance est permanente : chaque étude conserve son identifiant AOA, et chaque page mentionne ses auteurs et ses déposants.
- Les curateurs sont recrutés dans des institutions africaines, et la gouvernance donne la majorité des voix aux chercheurs africains sur les règles à mesure que la communauté grandit.

## Continuité

Les miroirs, archives, sauvegardes et la succession sont décrits dans [propriété et continuité](ownership-and-continuity.md).
