# Guide de curation

Version 1.2. Ce guide détermine ce qui entre dans l'African Omics Atlas et comment chaque champ est rempli. Toute modification d'une définition de ce guide modifie les indicateurs publiés ; les modifications sont donc versionnées et consignées dans `CHANGELOG.md`.

## 1. Champ

Une étude est **dans le champ** lorsque les trois conditions sont réunies.

1. **Nouvelles mesures.** Elle rapporte des mesures omiques produites pour cet article : protéomique, métabolomique, lipidomique, glycomique, glycoprotéomique, peptidomique, métallomique, génomique, transcriptomique, épigénomique ou métagénomique (microbiome compris), ou une autre couche omique nommée par les auteurs (définitions dans `schema/vocab/terms.json`). Toute plateforme analytique convient, y compris la spectrométrie de masse, la RMN, la LC ou l'EC avec détection optique, le profilage infrarouge ou Raman, les puces à ADN, la cytométrie de masse, les panels d'affinité, la protéomique sur gel et le séquençage d'ADN ou d'ARN. Dans la version 1, la recherche automatique couvre les omiques moléculaires (de la protéomique à la métallomique) ; les études fondées sur le séquençage entrent par dépôt et ajout d'un curateur, ou automatiquement lorsqu'il est confirmé que l'article cite un jeu de données déposé (liaison aux jeux de données).
2. **Échelle omique.** La mesure est un profilage non ciblé, un profilage spectroscopique, un panel ciblé couvrant au moins 20 analytes (protéines, métabolites, lipides, glycanes ou éléments), ou un profil complet d'une classe moléculaire quelle que soit sa taille (par exemple tous les N-glycanes libérés d'une glycoprotéine, ou chaque espèce détectée d'une classe de lipides). Aucune norme publiée ne fixe de taille minimale de panel ; 20 est le seuil de travail de l'Atlas, assez bas pour admettre des panels ciblés et assez haut pour exclure la chimie analytique d'un seul dosage. La clause du profil de classe existe parce que certains profils complets comptent moins de 20 espèces tout en relevant de l'omique par leur méthode et leur objectif. Ce seuil fait de l'Atlas un recueil de la recherche omique : les études d'un ou de quelques analytes (par exemple un seul biomarqueur, une vitamine ou un dosage de médicament) relèvent de la chimie analytique courante ; elles se comptent par centaines de milliers et noieraient les travaux omiques que décrivent les indicateurs. Les laboratoires qui les réalisent figurent dans l'annuaire des plateformes, où leurs capacités sont visibles. Une étude qui dose trois métabolites par HPLC est hors champ.
3. **Lien avec l'Afrique.** Au moins une des conditions suivantes est vraie :
   - les échantillons ont été prélevés dans un pays africain, ou
   - le matériel est d'origine africaine mais a été étudié hors d'Afrique (une espèce originaire d'Afrique, ou des souches, isolats, cultivars, semences, lignées cellulaires ou échantillons de biobanque venus d'Afrique), consigné dans `sample_origin.material_origin`, ou
   - le premier, le dernier ou l'auteur correspondant indique une institution africaine comme affiliation principale (la première indiquée).

**Hors champ dans la version 1 :** revues de la littérature, méta-analyses, éditoriaux, résumés de congrès, protocoles d'étude sans résultats, prépublications sans version évaluée par les pairs, et travaux computationnels qui n'utilisent aucune donnée omique. Les études génomiques répertoriées dans d'autres ressources africaines (par exemple par H3ABioNet) sont aussi les bienvenues ici ; l'Atlas renvoie vers elles au lieu de les concurrencer, et ajoute les détails de méthode et les quatre informations de maîtrise.

Lorsqu'une prépublication donne lieu à un article publié, seule la version évaluée par les pairs est indexée.

**Souches et colonies de laboratoire.** La clause d'origine africaine couvre le matériel venu d'Afrique pour l'étude ou pour un programme étroitement lié : échantillons prélevés sur le terrain, isolats récents, semences ou matériel génétique collectés, et échantillons de biobanque dont la provenance africaine est consignée. Elle ne couvre pas les souches, colonies ou lignées cellulaires de laboratoire établies et maintenues hors d'Afrique depuis de nombreuses générations, même lorsque l'espèce ou le stock fondateur est africain (par exemple des lignées consanguines de killis ou de *Drosophila*, des souches de référence de laboratoire de *Plasmodium falciparum*, ou des lignées cellulaires établies de longue date). Une telle étude n'est dans le champ que par une autre condition : des échantillons prélevés en Afrique, ou un premier auteur, un dernier auteur ou un auteur correspondant africain. Lorsque l'article ne dit pas depuis combien de temps le matériel a quitté l'Afrique, l'exclure avec le motif R7 (souche de laboratoire) et noter le nom de la souche, afin que la décision puisse être réexaminée.

**Profilage d'extraits.** Le profilage métabolique d'extraits de plantes, de champignons ou de microbes par GC-MS, LC-MS ou RMN (souvent présenté avec des tests d'activité biologique) est dans le champ lorsqu'il remplit la condition 2 : profilage non ciblé, ou au moins 20 composés identifiés ou quantifiés. Un criblage phytochimique qui nomme moins de 20 composés, ou ne rapporte que des classes de composés, est hors champ. Pour les fiches de ce type indexées automatiquement, le nombre de composés ne peut pas être vérifié à partir du résumé ; le contrôle de précision et la vérification par un curateur appliquent donc cette règle, et les visiteurs peuvent les isoler avec le filtre de groupe d'organismes (plante, microbe).

**Études computationnelles.** Les analyses secondaires de données omiques existantes (réanalyse, analyse groupée, intégration, modélisation) sont dans le champ lorsqu'elles remplissent la condition 3. Elles utilisent la plateforme `computational`, listent les jeux de données réanalysés et sont exclues de l'indicateur de mesure, puisque rien de nouveau n'a été mesuré.

**Pas de date de départ.** Les études de toute année sont dans le champ. Les travaux publiés avant l'apparition des mots en « -omique » (par exemple les cartes protéomiques sur gel bidimensionnel ou le profilage métabolique des années 1970 à 1990) sont inclus lorsqu'ils remplissent les conditions 1 à 3.

## 2. Identifiants et statut des fiches

### Identifiants AOA

- Format `AOA` suivi de six chiffres (`AOA000123`). Attribués uniquement par `data/ids.csv`, un registre qui ne fait que s'allonger et qui est vérifié à chaque modification : les identifiants sont uniques, croissants, jamais réutilisés et jamais renumérotés.
- Chaque identifiant attribué a un fichier de fiche pour toujours. Une fiche qui quitte l'Atlas devient une **page de retrait** (`status: withdrawn`, avec motif, date et, le cas échéant, `superseded_by`), et sa page reste accessible.
- Chaque étude collectée et incluse, chaque dépôt d'auteur et chaque dépôt de jeu de données reçoit son propre identifiant.

### Statut

| Statut | Comment une fiche y arrive | Comptée dans les indicateurs |
|---|---|---|
| `registered` | Les auteurs déposent avant publication au moyen du formulaire de dépôt. Les informations sont telles que déclarées. Un enregistrement sous embargo n'affiche que son identifiant et ses dates jusqu'à la fin de l'embargo. | Non |
| `indexed` | Dans le champ et publiée (ou jeu de données public). Arrive par dépôt d'auteur (étiquette `author-submitted`), par les règles automatiques de la chaîne de traitement (étiquette `auto-indexed`) ou par le tri d'un curateur. | Oui |
| `verified` | Un curateur a vérifié chaque champ sur les sections pertinentes de l'article (liste des auteurs et affiliations, méthodes, disponibilité des données, financement, éthique et remerciements). Une seconde vérification par un autre curateur est consignée sur la fiche lorsqu'elle est faite. | Oui |
| `withdrawn` | Doublon, hors champ, article rétracté, fusion ou enregistrement abandonné. | Non |

Les fiches enregistrées passent automatiquement à `indexed` lorsque la chaîne de traitement trouve l'article publié (titre quasi identique, un auteur enregistré parmi les auteurs de l'article, publication postérieure à l'enregistrement), ou lorsque le déposant répond en indiquant le DOI.

### Ce qui exige une intervention humaine, et ce qui n'en exige pas

- **Sans intervention humaine :** attribution des identifiants aux dépôts ; vérification des réponses des dépôts ; liaison des enregistrements aux DOI ; indexation des études collectées à haut niveau de confiance (règles dans `scripts/pipeline/triage_sheets.py`, `auto_include`) ; génération et publication du site.
- **Avec intervention humaine :** candidats collectés situés à la limite (tri sur tableur) ; vérification sur l'article ; corrections et litiges ; modifications de ces règles.

Les éléments collectés attendent dans la base locale des candidats jusqu'à ce qu'une règle ou un curateur décide. Les candidats exclus sont consignés dans `candidates/excluded.csv` avec un code de motif, afin de ne jamais être triés deux fois ; les exclusions automatiques utilisent `R1-auto` et peuvent être annulées.

## 3. Règles par champ

### Pays

Tous les pays utilisent les codes ISO 3166-1 alpha-3. Les pays africains sont ceux de `schema/vocab/countries.json` (les 54 États membres de l'Union africaine plus le Sahara occidental, regroupés selon les sous-régions M49 de l'ONU).

### Taille de l'échantillon

`sample_size.total` est le nombre d'individus échantillonnés (personnes, animaux ou plantes) lorsque l'article l'indique. Lorsque seuls des nombres de spécimens sont donnés, ou que l'unité n'est pas l'individu (extraits de plantes, lignées cellulaires), laisser `total` à null et décrire le plan d'étude dans `sample_size.detail`.

### Auteurs

- `first_author` est le premier auteur indiqué. `senior_author` est le dernier auteur indiqué. Pour un article à auteur unique, les deux désignent la même personne.
- `countries` liste les pays d'affiliation de la personne **dans l'ordre où l'article les imprime**. La première entrée est l'affiliation principale et la seule utilisée pour les indicateurs. Une chercheuse basée à Lagos avec un poste honoraire à Londres compte comme affiliée à l'Afrique ; un chercheur basé à Londres avec un poste honoraire à Lagos ne compte pas comme tel.
- `corresponding_authors` liste chaque auteur indiqué comme correspondant.
- Le niveau de preuve est `stated` lorsque l'information est copiée de l'article, `structured_metadata` lorsqu'elle provient des fiches d'institution d'OpenAlex par la collecte. Un curateur qui fait passer une fiche à `verified` doit vérifier les pays attribués automatiquement par rapport à l'article.

### Origine des échantillons

Consigner chaque pays où des échantillons ont été prélevés. Pour les travaux non humains, consigner le lieu où l'organisme ou le matériel a été prélevé, et non le lieu d'achat. Les lignées cellulaires commerciales n'ont pas d'origine d'échantillon : laisser `countries` vide et mettre le niveau de preuve à `not_stated`, avec une note.

Les désignations de population ou de groupe ethnique ne sont consignées que telles que l'article les indique, dans `sample_origin.note`, et jamais déduites.

### Lieu de mesure

Il s'agit du pays où se trouve l'instrument omique qui a produit les données. C'est le champ le plus important que l'Atlas consigne, et celui que les articles omettent le plus souvent.

- `stated` : la section Méthodes nomme une plateforme, un service commun, une entreprise ou une institution dont la localisation est connue, ou indique où l'analyse a été faite.
- `inferred` : la section Méthodes ne nomme pas de lieu, mais un auteur appartenant à une plateforme ou à un laboratoire de SM ou de RMN est la seule source plausible des mesures. Le raisonnement figure dans `measurement.note`. Lorsque deux lieux ou plus sont plausibles, ne rien déduire ; utiliser `not_stated`.
- Les échantillons envoyés à l'étranger pour mesure sont consignés sous le pays destinataire.
- Un prestataire commercial est consigné sous le pays du laboratoire qui a traité les échantillons, avec le nom de l'entreprise dans `facilities`.
- Pour les fiches indexées dont le texte intégral est en libre accès, les noms des plateformes sont d'abord extraits automatiquement de la section Méthodes (`run_pipeline.py facilities`) et signalés comme tels dans `measurement.note`. Cela remplit seulement `facilities` ; le pays de mesure est toujours fixé par un curateur.
- L'annuaire des plateformes liste les plateformes nommées dans des études avant même leur inscription, lorsque ROR les situe dans un pays africain, avec seulement ce que montrent les études. Une plateforme qui s'inscrit remplace l'entrée qui la concernait.

### Données

- `status` suit `schema/vocab/terms.json`. Une étude dont les données sont à la fois dans un entrepôt et dans des tableaux supplémentaires est `public_repository`.
- Chaque dépôt désigne l'entrepôt par sa clé dans `schema/vocab/repositories.json`. Pour un entrepôt non listé, ajouter `operator_country`.
- La localisation de l'entrepôt est le pays de **l'institution qui l'exploite**, car le droit et la politique de cette institution régissent l'accès, la conservation et le retrait. L'emplacement des serveurs n'est pas consigné.

### Financement

Consigner les pays de chaque financeur nommé dans la déclaration de financement ou les remerciements. Les organisations internationales sont consignées sous le pays de leur siège, et l'organisation est nommée dans `funders`. Une étude sans déclaration de financement après examen du texte intégral est `not_stated`. Un soutien nommé seulement pour la publication en libre accès (des frais de publication payés par une université, un consortium ou un accord national) n'est pas un financement de recherche : il est indiqué dans la note et n'est pas compté ; si rien d'autre n'est nommé, le financement est `not_stated`. Une déclaration indiquant que le travail n'a reçu aucun financement est consignée avec `countries: []`, niveau de preuve `stated`, note « pas de financement externe » ; elle ne compte comme financement africain que si l'article dit que le travail a été soutenu par les ressources propres d'une institution africaine. Sinon, elle est affichée comme « Aucun financement externe (indiqué dans l'article) », comptée dans le rapport, et exclue de la part du financement.

Le financement des fiches indexées automatiquement est d'abord rempli à partir des métadonnées de financement de l'éditeur (Crossref, via OpenAlex ; `run_pipeline.py funders`), avec le niveau de preuve `structured_metadata`. Les pays des financeurs ne sont remplis que lorsque chaque financeur listé a un pays connu ; sinon, les financeurs sont nommés sans pays et l'indicateur indique « non précisé ». Des métadonnées qui ne nomment aucun financeur laissent la fiche à `not_reviewed`, car les éditeurs ne déposent souvent aucune donnée de financement. Un curateur qui vérifie la déclaration de financement de l'article remplace cela par le niveau de preuve `stated`, en ajoutant tout financeur que les métadonnées ont omis.

### Organisations (ROR)

Les noms d'institutions, de plateformes et de financeurs sont consignés exactement tels qu'ils sont imprimés. La chaîne de traitement relie chaque nom distinct au Research Organization Registry (ROR) et enregistre la correspondance dans `data/ror.json` ; seule la meilleure correspondance proposée par ROR lui-même est acceptée, si bien que certains noms restent non liés plutôt que de risquer un lien erroné. Les décomptes par institution, plateforme ou financeur utilisent le nom ROR, de sorte que les différentes graphies d'une même organisation sont comptées ensemble. Pour corriger un lien, ajouter une ligne à `data/ror_overrides.csv` : le nom tel qu'imprimé et l'identifiant ROR correct (`https://ror.org/...`), ou `none` pour supprimer une correspondance erronée. Les corrections prennent effet à la génération suivante du site.

### Éthique et permis

Consigner ce que dit la déclaration éthique ; ne pas déduire une approbation d'un silence.

- `approval` : `approved` lorsqu'un comité est nommé ou qu'une approbation est indiquée ; lister chaque comité dans `approvals` avec le pays où il siège et le numéro d'approbation s'il est imprimé. `not_required` seulement lorsque l'article dit qu'aucune approbation n'était nécessaire, ou que l'étude ne comporte ni participants humains, ni animaux vertébrés, ni données identifiantes. `not_stated` lorsque le texte intégral ne contient aucune déclaration éthique.
- `consent` : `individual`, `community_and_individual` (l'article décrit un consentement de la communauté, des chefs, des anciens ou du groupe en plus du consentement individuel), `waived` (le comité a dispensé du consentement), `not_applicable` (pas de participants humains) ou `not_stated`.
- `benefit_sharing` concerne les plantes, animaux, microbes et autre matériel biologique non humain prélevé dans un pays : `permits_held` (lister chaque permis dans `permits` : certificat de conformité au Protocole de Nagoya, permis national d'accès et de partage des avantages, permis de recherche ou de collecte, permis d'exportation ou d'importation, accord de transfert de matériel), `no_permit_required` (l'article le dit), `not_applicable` (pas de tel matériel) ou `not_stated`.
- Une fiche sans bloc `ethics` s'affiche « Pas encore examiné ». Les fiches indexées automatiquement commencent ainsi ; ajouter le bloc lors de la vérification.

La génération du site en dérive un indicateur descriptif : l'approbation a-t-elle été donnée dans un pays où des échantillons ont été prélevés (`in_sample_country`), seulement ailleurs (`outside_sample_country`), approuvée sans pays de prélèvement consigné (`approved`), `not_required`, `not_stated` ou `not_reviewed`. Il est présenté à côté des quatre indicateurs de maîtrise et ne fait pas partie de l'OSI.

### Méthodes (analyses)

Consigner une analyse par type de passage analytique, selon `schema/vocab/methods.json` (questions, valeurs autorisées, plateformes et types d'omique auxquels chaque champ s'applique, et numéros PSI-MS). Règles :

- Utiliser la valeur listée lorsqu'elle convient ; sinon `other` avec le texte `<champ>_other`. Ne jamais mettre de texte libre dans un champ à liste.
- Les fabricants et modèles d'instruments, ainsi que les logiciels, suivent les noms PSI-MS (`schema/vocab/instruments.json`, `software.json`) ; d'autres noms peuvent être saisis.
- `evidence: stated` pour les valeurs tirées de l'article ou déclarées par les auteurs ; `inferred` pour les valeurs extraites automatiquement par la chaîne de traitement. Une fiche vérifiée n'a aucune analyse `inferred` : confirmer ou corriger chaque valeur d'après la section Méthodes et la mettre à `stated`.
- La complétude (affichée sur chaque fiche) est la part des éléments applicables de la liste qui sont remplis. Elle mesure le niveau de détail rapporté, pas la qualité, et n'est jamais utilisée dans les indicateurs.

## 4. Indicateurs de maîtrise

`scripts/build.py` calcule quatre indicateurs pour chaque fiche. Ils ne sont jamais saisis à la main. Deux champs descriptifs, la supervision éthique et le partage des avantages (section 3), sont calculés de la même façon mais ne font pas partie de l'OSI.

| Dimension | Positif | Partiel | Négatif | Non évalué |
|---|---|---|---|---|
| **Direction** | Premier et dernier auteur tous deux affiliés à l'Afrique (`african_led`) | Exactement l'un des deux (`co_led`) | Aucun des deux (`external`) | Une des listes de pays vide (`unknown`) |
| **Mesure** | Tous les pays de mesure africains (`in_africa`) | Certains africains (`partly`) | Aucun africain (`abroad`) | `not_stated` donne `unknown` ; `not_reviewed` |
| **Garde des données** | Tous les dépôts dans des entrepôts exploités en Afrique (`in_africa`) | Certains (`partly`) | Déposées seulement hors d'Afrique (`abroad`), ou non déposées dans un entrepôt (`not_deposited`) | `not_reviewed` |
| **Financement** | Tous les pays des financeurs africains (`african`) | Certains (`mixed`) | Aucun (`external`) | `not_stated` donne `unknown` ; `not_reviewed` |

### Indice de souveraineté omique (OSI, Omics Sovereignty Index)

Pour tout groupe d'études (un pays, une région, une année, un type d'omique) :

- **Score d'une dimension** = (positifs + 0,5 × partiels) / études évaluées, les études évaluées excluant `unknown` et `not_reviewed`.
- **OSI** = la moyenne des quatre scores de dimension, sur une échelle de 0 à 100.
- L'OSI n'est publié que lorsque chaque dimension compte au moins 10 études évaluées. Chaque score publié est accompagné de ses effectifs évalués, si bien qu'aucun chiffre n'est cité sans son dénominateur.

L'OSI mesure où se situe la maîtrise. Il ne mesure pas la qualité scientifique, et la collaboration avec des partenaires étrangers n'est pas un défaut. Une étude peut être excellente et obtenir zéro. L'indice existe pour montrer quelle part de la recherche omique africaine l'Afrique elle-même dirige, mesure, conserve et finance, et pour suivre si cette part augmente.

## 5. Corrections et litiges

Les auteurs peuvent demander la modification de tout champ d'une fiche concernant leur travail, depuis la page de la fiche par courriel ou en ouvrant un ticket, avec une preuve (par exemple une déclaration de méthodes ou une facture de plateforme). Les corrections sont appliquées dans les 30 jours et notées dans `provenance.note`. Le retrait d'une fiche n'est possible que si l'article lui-même est rétracté ; les articles rétractés sont exclus des indicateurs et conservés avec une étiquette `retracted` par souci de transparence. Chaque fiche indexée et vérifiée est comparée chaque semaine à l'indicateur de rétractation d'OpenAlex (`run_pipeline.py retractions`). Lorsqu'un article est rétracté, les autres fiches ayant le même premier ou dernier auteur et des titres proches sont signalées à un curateur. Si l'une d'elles rapporte les mêmes participants ou résultats, sa `provenance.note` mentionne la fiche rétractée ; elle reste dans l'Atlas sauf si elle est elle-même rétractée.

## 6. Vérification et seconde vérification

Un curateur fait passer une fiche de `indexed` à `verified` après avoir vérifié chaque champ sur les sections pertinentes de l'article, et il est nommé dans l'historique de la fiche avec la date. Lorsqu'un second curateur confirme la fiche, la seconde vérification est consignée avec son nom et la date, et affichée sur la page de la fiche. Les fiches ayant une seconde vérification sont comptées à part dans le rapport d'exactitude. Un curateur ne vérifie pas, et ne contre-vérifie pas, une étude dont il est l'un des auteurs.

Jusqu'à la constitution de l'équipe de curation, les fiches sont vérifiées par une seule curatrice (la fondatrice). Cette règle a pris effet le 7 décembre 2026, avant le lancement public, et a remplacé l'exigence antérieure d'un second curateur pour chaque vérification.

## 7. Valeurs déclarées par les auteurs et proposées par la machine

Les valeurs déclarées par les déposants sont consignées avec le niveau de preuve `stated` et une note indiquant qu'elles ont été déclarées au moyen du formulaire de dépôt. Les valeurs proposées par la chaîne de traitement sont consignées comme `inferred` (origine des échantillons nommée dans un résumé) ou `structured_metadata` (pays des auteurs tirés d'OpenAlex), jamais comme `stated`. La vérification remplace les unes et les autres par des valeurs vérifiées dans l'article.
