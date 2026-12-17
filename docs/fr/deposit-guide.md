# Déposer une étude

Le dépôt se fait sur le site de l'Atlas : **Ajouter votre étude** dans le menu du haut (`deposit.html`). Le formulaire vérifie chaque réponse au fil de la saisie, conserve un brouillon dans votre navigateur et produit un fichier de dépôt. Le bouton **Envoyer sur GitHub** ouvre un ticket prérempli ; en quelques minutes, une réponse vous donne votre identifiant AOA ou indique précisément ce qu'il faut corriger. Un compte GitHub gratuit est nécessaire pour l'envoi en ligne. Sans compte, téléchargez le fichier de dépôt et envoyez-le par courriel à l'adresse de l'Atlas indiquée en bas de chaque page.

## Qui peut déposer

Les études portant sur des échantillons d'un pays africain, ou dont le premier auteur, le dernier auteur ou l'auteur correspondant a son affiliation principale en Afrique. Les dépôts sont acceptés avant la soumission, après l'acceptation, après la publication, et pour des jeux de données sans article.

## Les questions

| Section | Ce qu'il faut indiquer | Cas particuliers |
|---|---|---|
| Étape et DOI | Publié (avec DOI), accepté, en préparation, ou jeu de données seul | Prépublication seulement : choisir « En préparation ou en évaluation ». Le titre doit correspondre au titre du DOI. |
| Vous | Votre nom tel qu'il figure sur ORCID, et votre identifiant ORCID | Le nom inscrit sur la fiche ORCID est vérifié. |
| Objet d'étude, plan d'étude, types d'échantillons | Un groupe d'organismes, un plan d'étude, tous les types d'échantillons | Tout ce qui n'est pas listé : choisir Autre et le nommer. |
| Pays où les échantillons ont été prélevés | Lieu de prélèvement, pas lieu d'analyse | Matériel commercial acheté : laisser vide. |
| Premier auteur, dernier auteur et auteur correspondant | Nom et pays de la première affiliation imprimée dans l'article | Double affiliation : la première imprimée. |
| Plateformes | Le laboratoire ou la plateforme qui a utilisé les instruments, et son pays | Prestataire commercial : le pays du laboratoire qui a traité les échantillons. |
| Méthodes (un bloc par analyse) | Type d'omique et plateforme, puis les questions propres à cette plateforme | Voir ci-dessous. |
| Données | Où se trouvent les données, et chaque numéro d'accès en entrepôt | Pas encore déposées : « Seront déposées à la publication » ; ajouter le numéro d'accès plus tard par une correction. Aucun entrepôt adapté : téléverser sur Zenodo (gratuit, tout type de fichier, jusqu'à 50 Go par enregistrement) et indiquer son DOI. |
| Financement | Chaque financeur et son pays, ou « Aucun financement externe » | Organisations internationales : le pays de leur siège. |
| Éthique et permis | Si un comité a approuvé l'étude, chaque comité et son pays, le type de consentement, et tout permis pour du matériel biologique non humain prélevé dans un pays | Plusieurs comités (par exemple un par pays) : les indiquer tous. Plantes, animaux ou microbes prélevés : indiquer chaque permis d'accès et de partage des avantages, de collecte ou d'exportation, et le pays qui l'a délivré. |
| Visibilité | Public dès maintenant, ou embargo jusqu'à une date (études non publiées, jusqu'à trois ans) | Voir ci-dessous. |

### Méthodes

Une fois le type d'omique et la plateforme choisis, le formulaire n'affiche que les questions pertinentes : par exemple source d'ions, polarité et mode d'acquisition pour la spectrométrie de masse ; champ magnétique, noyaux et séquences d'impulsions pour la RMN ; détecteur et marqueur pour la LC ou l'EC avec détection optique ; technique et domaine spectral pour l'infrarouge ou le Raman ; type de puce pour les puces à ADN. Les instruments et logiciels proviennent du vocabulaire contrôlé PSI-MS avec saisie semi-automatique, et tout modèle ou programme peut être saisi. Comme dans les laboratoires francophones, ce vocabulaire des méthodes reste en anglais dans le formulaire.

- **Une technique qui n'est pas listée :** choisir **Autre** comme plateforme (ou comme type d'omique) et la nommer. Chaque liste du formulaire propose un choix Autre avec une case, et chaque analyse se termine par **Any other method detail not covered above** (tout autre détail de méthode), une zone de texte libre affichée sur la page de la fiche et prise en compte dans la recherche.
- **Modes positif et négatif :** une analyse avec la polarité « Both, in separate runs » (ou « Both, polarity switching within a run »), ou deux analyses si les passages diffèrent par d'autres aspects.
- **Plusieurs plateformes ou types d'omique :** un bloc pour chacun (**Ajouter une analyse** reprend la plateforme et l'instrument du bloc précédent).

## Embargo

Choisir **Embargo** sous Visibilité et indiquer la date (études non publiées, jusqu'à trois ans). Appuyer ensuite sur **Envoyer en privé (embargo)**. Votre navigateur chiffre le dépôt avec la clé publique de l'Atlas avant qu'il ne quitte votre ordinateur : le ticket GitHub n'affiche qu'un texte illisible, et seul le système de réception de l'Atlas peut l'ouvrir. Le site public n'affiche que l'identifiant AOA, la date de dépôt et la date de fin d'embargo. À cette date, la fiche complète est publiée automatiquement. Pour la publier plus tôt, écrire `release now` en commentaire de votre ticket de dépôt.

## Ce que vous recevez

Un identifiant AOA et une page permanente à l'adresse `<site>/s/AOA000123.html`, avec la phrase à reprendre dans votre déclaration de disponibilité des données :

> Study metadata are registered in the African Omics Atlas under accession AOA000123.

(En français : « Les métadonnées de l'étude sont enregistrées dans l'African Omics Atlas sous le numéro d'accès AOA000123. »)

Les dépôts non publiés sont *enregistrés* ; lorsque l'article paraît, l'Atlas trouve son DOI et le lie automatiquement.

## Modifier un dépôt

Ouvrir le formulaire de dépôt, choisir **Le charger pour le modifier**, sélectionner votre fichier de dépôt, le corriger, puis coller le nouveau fichier dans votre ticket. Pour une fiche qui a déjà un identifiant, ouvrir un ticket **Correct a record**.
