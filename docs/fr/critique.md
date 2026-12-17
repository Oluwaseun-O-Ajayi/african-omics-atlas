# Limites, critiques et réponses

Version 1.0.0, 15 décembre 2026. Ce document recense les objections qu'un évaluateur, un éditeur, un financeur ou un collègue sceptique soulèvera probablement, la réponse à chacune, et les limites qui demeurent. Rien n'y est caché : chaque règle citée figure dans le guide de curation, le schéma et le code publics, et chaque chiffre peut être recalculé à partir des données ouvertes.

## 1. Objet et recoupements

**« Cela fait double emploi avec MetaboLights, PRIDE, GlycoPOST ou MassIVE. »**
Ce sont des entrepôts de données : ils conservent les spectres et les fichiers de résultats d'études du monde entier. L'Atlas ne conserve aucun fichier de données. C'est un index des études impliquant l'Afrique qui renvoie aux numéros d'accès de ces entrepôts, ajoute des détails de méthode structurés, et indique qui a dirigé, mesuré, détient et financé chaque étude. Une étude déposée dans MetaboLights figure ici avec son numéro d'accès MTBLS ; les deux se complètent.

**« L'Afrique dispose déjà de H3ABioNet, de l'African Genomic Medicine Portal et de la Clinical Multiome Atlas Platform (Clin-MAP) du CSIR. »**
H3ABioNet et l'African Genomic Medicine Portal portent sur la génomique. Clin-MAP (CSIR, Afrique du Sud) constitue un entrepôt de données multiomiques cliniques (génome, transcriptome, microbiome et protéome). L'Atlas accepte tous les types d'omique sur toutes les plateformes analytiques, pour tous les organismes (humains, animaux, plantes, microbes, aliments, environnement), depuis les premiers travaux publiés, et, contrairement à ces ressources, indique qui a dirigé, mesuré, détient et financé chaque étude. Sa recherche automatique se concentre sur les omiques moléculaires, que ces ressources n'indexent pas ; les études de séquençage entrent par dépôt, par ajout d'un curateur, ou automatiquement lorsqu'il est confirmé que l'article cite un jeu de données déposé. Les données conservées dans l'une de ces ressources peuvent être citées depuis une fiche de l'Atlas.

**« Qui a décidé que c'était nécessaire ? »**
La lacune est documentée dans la littérature sur les capacités omiques africaines, et l'Atlas la rend mesurable. L'utilisation, les dépôts de groupes inconnus de la fondatrice et l'adoption des identifiants AOA par les revues en sont le test ; ils sont comptés automatiquement à chaque génération du site (`site/data/summary.json`).

## 2. Les indicateurs de maîtrise

**« L'affiliation n'est pas la direction. »**
C'est exact, et l'Atlas ne prétend pas le contraire. La « direction » est définie de façon étroite et transparente : la première affiliation indiquée du premier et du dernier auteur. Tous les pays des auteurs sont conservés ; chacun peut donc appliquer une autre règle aux mêmes données ouvertes. Les exceptions connues (ordre alphabétique des auteurs, signature collective d'un consortium, double affiliation) sont consignées dans des notes et listées dans le guide de curation.

**« La "souveraineté" est un mot politique. »**
Les quatre dimensions sont présentées séparément et se suffisent à elles-mêmes : où sont basés le premier et le dernier auteur, où se trouvaient les instruments, quel entrepôt conserve les données, et qui a payé. L'indice de souveraineté omique (OSI, Omics Sovereignty Index) est un résumé facultatif de ces quatre dimensions, défini dans le guide de curation, jamais publié sans ses dénominateurs, et non publié tant que chaque dimension ne compte pas au moins 10 études évaluées.

**« La plupart des articles ne disent pas où les échantillons ont été mesurés ; l'indicateur de mesure est donc approximatif. »**
Rien n'est deviné. Lorsque l'article ne le dit pas, la fiche indique « non précisé » et l'étude est exclue du dénominateur de cette dimension. Un lieu déduit exige une justification écrite et est signalé comme déduit. La part des études qui n'indiquent pas où elles ont été mesurées est en soi un résultat, affiché sur le site.

**« Les chercheurs de la diaspora et les doubles affiliations sont pénalisés. »**
La règle de l'affiliation principale s'applique de la même façon à tous et elle est documentée. Toutes les affiliations sont conservées, et une étude dont un auteur a une co-affiliation africaine figure tout de même dans l'Atlas et dans la vue de ce pays.

**« Votre définition de l'Afrique est arbitraire. »**
L'Atlas utilise les 54 États membres africains de l'ONU plus le Sahara occidental (pour la cartographie), avec les sous-régions M49 de l'ONU. Les départements français d'outre-mer (La Réunion, Mayotte), Sainte-Hélène, ainsi que les îles Canaries, Ceuta et Melilla (Espagne), ne sont pas comptés comme pays africains dans la version 1. Ce choix est indiqué dans `schema/vocab/countries.json` et peut être réexaminé selon la procédure de gouvernance.

**« Quelques groupes peuvent fausser les chiffres en déposant leurs propres travaux. »**
- Les études enregistrées (non publiées) ne comptent jamais dans aucun indicateur.
- Un dépôt publié doit porter un DOI dont le titre enregistré correspond au dépôt.
- La somme de vérification de l'identifiant ORCID du déposant est contrôlée et le nom est comparé à la fiche ORCID publique.
- Chaque identifiant ORCID ou compte GitHub est limité à 10 dépôts par jour.
- Les statistiques sont ventilées selon le mode d'entrée des fiches (déposées par les auteurs, indexées automatiquement, curées) et selon leur statut, afin de comparer les valeurs déclarées par les auteurs aux valeurs curées. Les chiffres principaux des rapports reposent sur les fiches vérifiées.
- Les fausses fiches sont retirées sous forme de pages de retrait, et le retrait est public.

## 3. Couverture

**« Vous manquerez des études. »**
Oui, certaines, et l'Atlas le dit. La collecte interroge OpenAlex, Europe PMC (y compris les sections Méthodes), PubMed, MetaboLights et PRIDE, en anglais, en français et en portugais, de 1900 à aujourd'hui, avec les termes employés avant l'apparition des mots en « -omique ». Les lacunes restantes, et ce qui couvre chacune :

| Lacune | Couverture |
|---|---|
| Revues non indexées par OpenAlex, PubMed ou Europe PMC (certaines revues régionales) | Dépôts des auteurs, ajouts des curateurs, formulaire de correction |
| Thèses et mémoires dans les dépôts universitaires | Dépôts par les auteurs (étape « Jeu de données seul » ou « Publié » avec le DOI du dépôt) |
| Articles en arabe, en amharique, en swahili et dans d'autres langues | Dépôts et curateurs ; la plupart de ces articles ont aussi un titre anglais dans les index |
| Littérature très ancienne (avant 1990 environ) sans résumé en ligne | Curateurs et dépôts ; le schéma accepte toute année depuis 1900 |

**« L'indexation automatique laissera entrer des études erronées. »**
L'indexation automatique ne s'applique qu'aux candidats à haut niveau de confiance : un score d'au moins 70, un terme d'omique dans le titre, un DOI et une année, une plateforme et un organisme proposés, un lien avec l'Afrique (l'affiliation principale du premier ou du dernier auteur, ou un pays africain nommé dans le titre ou le résumé), et aucun signal de revue de littérature, de prépublication ou de jeu de données. Chaque fiche indexée automatiquement est signalée, peut être filtrée, et n'est pas comptée dans les chiffres limités aux fiches vérifiées.

**« Les détails de méthode extraits automatiquement seront faux. »**
Certains le seront. Ils ne sont remplis que lorsque le texte est précis, laissés vides lorsque deux valeurs se concurrencent, marqués « extrait automatiquement, pas encore vérifié » sur chaque page, et doivent être confirmés avant qu'une fiche puisse être vérifiée (le validateur l'impose).

## 4. Confiance, permanence et indépendance

**« Une base de données gérée par une seule personne disparaîtra. »**
La conception part de ce risque et s'en protège :
- Chaque copie du dépôt contient l'Atlas complet et son historique.
- Un processus de miroir envoie une seconde copie vers un autre hébergeur une fois l'adresse du miroir configurée.
- Software Heritage et Zenodo conservent des archives.
- Chaque version trimestrielle reçoit un DOI.
- Le site est fait de fichiers simples que tout serveur peut héberger.
- Le domaine est détenu à titre personnel, si bien que les identifiants survivent à un changement d'hébergeur.
- Un plan de succession écrit est décrit dans `docs/ownership-and-continuity.md`.

**« La fondatrice pourrait plier les règles. »**
Les règles sont publiques, versionnées et consignées dans `CHANGELOG.md`. Les modifications des définitions sont ouvertes aux commentaires pendant au moins 14 jours. Un curateur ne vérifie jamais une étude dont il est co-auteur, et une fiche vérifiée affiche une seconde vérification lorsqu'un autre curateur la confirme. Comme les données sont sous CC BY, chacun peut recalculer chaque chiffre.

**« Pourquoi CC BY et non CC0 ? »**
CC BY maintient l'attribution à l'Atlas lorsque ses données sont réutilisées, ce qui protège la reconnaissance du travail. Certains agrégateurs préfèrent CC0 ; si cela devenait un obstacle à leur inclusion, les fiches (et non le nom ni le préfixe) pourraient changer de licence dans une version future.

**« Le nom ou le préfixe AOA est-il déjà pris ? »**
Le 25 novembre 2026, une recherche sur le web n'a trouvé aucune autre ressource appelée « African Omics Atlas », et aucun préfixe `aoa` n'était enregistré dans le Bioregistry. Le domaine africanomicsatlas.org a été enregistré le 3 décembre 2026. L'enregistrement du préfixe auprès du Bioregistry et d'identifiers.org suit le lancement (`docs/adoption.md`). L'enregistrement du nom comme marque est une démarche juridique distincte, pour laquelle il convient de consulter un juriste.

## 5. Éthique, confidentialité et sécurité

**« Cela expose-t-il des patients ou des communautés ? »**
Aucune donnée de participant n'est collectée ni publiée : les fiches décrivent des études, pas des personnes. L'origine des échantillons est enregistrée au niveau du pays, avec le nom d'un hôpital ou d'un site seulement lorsque l'article lui-même le nomme.

**« Et les données personnelles des chercheurs ? »**
Seulement les informations savantes déjà imprimées dans les articles (noms, affiliations, identifiants ORCID) et le nom, l'identifiant ORCID et le nom d'utilisateur GitHub du déposant. Le site n'a ni comptes, ni cookies, ni outils d'audience, ni pistage. Les corrections et le retrait d'un nom de déposant sont traités comme indiqué dans `docs/privacy.md`.

**« Des travaux non publiés déposés ici pourraient être devancés. »**
Les dépôts sous embargo sont chiffrés dans le navigateur du déposant avec la clé publique de l'Atlas avant de le quitter. Le ticket public n'affiche qu'un texte illisible. La fiche complète est conservée dans un dépôt privé et publiée seulement à la date de fin d'embargo ou à la demande du déposant. D'ici là, seuls l'identifiant AOA et les dates sont publics. Un enregistrement sans embargo est public par choix et donne au déposant une preuve d'antériorité datée et citable.

**« Le système est-il sûr ? »**
- Il n'y a ni serveur ni base de données à forcer : le site est fait de fichiers statiques.
- Le texte des dépôts est échappé partout où il est affiché, et les exports pour tableur sont protégés contre l'injection de formules.
- Les jetons des processus automatiques sont limités à un seul dépôt GitHub, avec le minimum d'autorisations nécessaire.
- La clé d'embargo n'existe que comme secret GitHub.
- Les identifiants sont attribués un par un au moyen d'un registre qui ne fait que s'allonger, et chaque génération du site y vérifie l'absence de trous, de doublons et de fiches orphelines.

## 6. Facilité d'utilisation

**« Les chercheurs ne rempliront pas un long formulaire. »**
Le formulaire n'affiche que les questions qui s'appliquent à la plateforme choisie, conserve un brouillon et vérifie les réponses au fil de la saisie. Le socle obligatoire prend quelques minutes ; les détails de méthode améliorent le score de complétude de la fiche mais ne sont pas tous obligatoires. Il n'est jamais nécessaire de tout redéposer : un fichier de dépôt peut être chargé, modifié et renvoyé.

**« Tout le monde n'a pas de compte GitHub. »**
L'envoi en ligne utilise un compte GitHub gratuit, car il permet une réponse automatique, publique et horodatée. Sans compte, le déposant télécharge le fichier de dépôt et l'envoie par courriel. Un service d'envoi sans compte, avec connexion ORCID, est prévu dans la feuille de route.

## 7. Limites qui demeurent

- **La propriété d'un identifiant ORCID** est contrôlée par le nom, et non par une connexion ORCID, qui exigerait un serveur. Les abus sont dissuadés par l'historique public des tickets et annulés par un retrait.
- **Les services en ligne** (OpenAlex, Europe PMC, PubMed, EBI Search, ORCID, Crossref) sont testés avec des réponses enregistrées. Lancer `python scripts/run_pipeline.py check` avant la première collecte complète.
- **La vérification** demande des personnes. Tant que des curateurs par pays n'ont pas rejoint l'Atlas, la plupart des fiches collectées resteront « indexées », et le site le signale sur chaque fiche et dans chaque statistique.
- **L'échelle.** Un fichier par étude fonctionne sans difficulté jusqu'à plusieurs dizaines de milliers de fiches. Le site charge tout le catalogue dans un seul fichier, ce qui reste rapide pour plusieurs milliers d'études ; bien avant tout ralentissement, la génération du site le découpera par pays et chargera les parties à la demande, avec les mêmes identifiants et les mêmes pages.
- **Les jetons d'embargo** expirent. Le jeton du dépôt privé doit être renouvelé avant sa date d'expiration (`private-intake/README.md`).

## Modifications apportées à la suite de cet examen

| Constat | Modification |
|---|---|
| Pas de détails de méthode | Questions de méthode par analyse, alignées sur MSI, MIAPE, MIRAGE et la Lipidomics Standards Initiative, avec les termes PSI-MS |
| Impossible d'enregistrer une méthode non listée | Choix Autre avec une case sur chaque liste, plateforme et type d'omique Autre, et un champ de méthode en texte libre |
| Seulement la SM et la RMN | Ajout de l'ICP-MS, de la SM ambiante, de la LC et de l'EC optiques, de l'infrarouge et du Raman, des puces à ADN, de la cytométrie de masse et du séquençage ; génomique, transcriptomique, épigénomique et métagénomique acceptées |
| Filtres valables seulement pour les dépôts | Détails de méthode extraits automatiquement pour chaque fiche collectée ; filtres par méthode, année, données et complétude |
| Recherche commençant en 1996 | Pas d'année de départ ; termes anciens ; découpage des requêtes PubMed plafonnées |
| Formulaire de ticket long et non vérifié | Formulaire de dépôt sur le site avec vérifications en direct, brouillons et chargement pour modification |
| L'embargo exigeait une invitation à un dépôt privé | Chiffrement dans le navigateur : chacun peut envoyer publiquement un dépôt sous embargo sans l'exposer |
| Aucune défense contre les dépôts de spam en masse | Limite quotidienne par identifiant ORCID et par compte GitHub |
| Valeurs déclarées par les auteurs mêlées aux chiffres principaux | Statistiques ventilées par source et par statut, chaque champ indiquant son niveau de preuve |
| Pas de politique de confidentialité | `docs/privacy.md`, accessible depuis chaque page et depuis le formulaire de dépôt |
| Aucune place pour les informations non couvertes par les questions | Mots-clés, « informations complémentaires » libres et productions associées (prépublication, protocole, code, thèse, site web) sur chaque dépôt, affichés et inclus dans la recherche |
| Capacités analytiques locales invisibles pour les chercheurs | Annuaire des plateformes avec auto-inscription, identifiants AOAF et liens automatiques vers les études |
| Une collecte pouvait s'arrêter en cas de panne d'ordinateur ou de connexion, et de nouveaux entrepôts de données pouvaient passer inaperçus | Collecte reprenable qui se poursuit aussi chaque jour sur GitHub Actions ; rapport hebdomadaire des entrepôts de données nommés dans les articles mais pas encore interrogés |
| Des pannes pouvaient passer inaperçues | Contrôle de santé hebdomadaire qui alerte la personne responsable par un ticket ; bandeau d'avis de maintenance ; mises à jour Dependabot |
| Contribution de la science africaine peu visible | Graphiques Explorer selon n'importe quel regroupement, tendances dans le temps, et une section sur la contribution (plateformes, institutions qui dirigent, méthodes, données, financeurs), le tout reconstruit automatiquement |
| Un seul hébergeur, pas de succession | Miroir, archives, DOI trimestriels, sauvegardes locales, plan de succession écrit |
| Les fiches vérifiées pouvaient conserver des valeurs extraites automatiquement | Le validateur les refuse |
