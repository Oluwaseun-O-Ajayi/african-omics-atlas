# Mesurer l'exactitude

Deux chiffres indiquent dans quelle mesure on peut se fier à l'Atlas ; tous deux sont publiés avec la taille de l'échantillon, la date et l'intervalle de confiance à 95 %.

| Mesure | Question | Méthode |
|---|---|---|
| **Précision** | Parmi les études indexées automatiquement, quelle part est correcte ? | Un échantillon aléatoire de fiches indexées automatiquement, vérifiées à la main par rapport aux articles. |
| **Rappel** | Parmi les études qui devraient figurer dans l'Atlas, quelle part la collecte a-t-elle trouvée ? | Comparaison avec une liste de référence indépendante que la collecte n'a pas utilisée. |

Les résultats sont enregistrés dans `data/accuracy.json` ; la section Méthode du site et le rapport de lancement les affichent automatiquement après la génération suivante du site.

## Précision

Programme : Terminal (macOS) ou PowerShell (Windows), dans le dossier du dépôt.

1. Tirer l'échantillon. La graine aléatoire est fixe : chacun peut tirer les mêmes fiches et refaire la vérification :
   ```
   python scripts/evaluate.py sample --n 200
   ```
   Vérification : `candidates/sheets/precision_sample.csv` existe et compte 200 lignes (moins si moins de fiches sont indexées automatiquement).
2. Ouvrir la feuille dans Excel ou LibreOffice. Chaque ligne renvoie à l'article et montre ce que l'Atlas a enregistré. Dans chaque colonne `ok_`, écrire `yes` ou `no` ; laisser vide si l'article ne permet pas de trancher. Enregistrer au format CSV.
3. Pour un résultat plus solide, une deuxième personne vérifie les mêmes lignes de façon indépendante sur une copie de la feuille.
4. Calculer le score :
   ```
   python scripts/evaluate.py score candidates/sheets/precision_sample.csv
   ```
   Avec un second vérificateur, ajouter `--second <son fichier>`. L'accord est exprimé par le kappa de Cohen ; une valeur supérieure à 0,8 indique un accord fort.
5. Régénérer le site (`python scripts/build.py`), puis enregistrer (commit) et envoyer (push).

Chaque erreur trouvée dans l'échantillon est aussi une correction : corriger ces fiches par la procédure habituelle, afin que l'échantillon améliore l'Atlas en plus de le mesurer. Citer la précision de l'échantillon tel qu'il a été tiré, avant corrections.

Pourquoi 200 : pour une précision réelle d'environ 90 %, un échantillon de 200 donne un intervalle de confiance à 95 % d'environ ±4 points de pourcentage. Un échantillon de 100 donne environ ±6.

## Rappel

1. Choisir une liste de référence établie indépendamment de la collecte de l'Atlas, par exemple la liste de publications d'un consortium de recherche ou d'un financeur, ou le tableau des études incluses d'une revue systématique publiée sur les omiques en Afrique. L'enregistrer en CSV avec une colonne `doi` ou `pmid`.
2. Retirer les études hors du champ de l'Atlas (revues de la littérature, travaux sur un seul analyte), afin que le rappel ne soit mesuré que sur les études que l'Atlas devrait contenir.
3. Lancer :
   ```
   python scripts/evaluate.py recall reference.csv --name "Nom de la liste"
   ```
4. Le résultat donne deux chiffres : la part déjà présente dans l'Atlas, et la part trouvée par la collecte (dans l'Atlas ou en attente de tri). `candidates/sheets/recall_missed.csv` liste chaque étude manquée, avec l'état du tri et la raison lorsque la collecte l'a vue sans l'indexer. Les études que la collecte n'a jamais vues indiquent des termes de recherche ou des sources à ajouter.

Le rappel est rapporté séparément pour chaque liste de référence : les listes ne couvrent pas la même chose, et les regrouper masquerait cette différence.

Un champ que la fiche laisse vide alors que l'article le donne est marqué `missing` dans la feuille. Il est compté à part des erreurs et publié comme un chiffre de complétude, de sorte qu'une lacune n'est jamais présentée comme une valeur fausse. Les pays des auteurs sont jugés dans l'ordre de l'article, car la première affiliation détermine l'indicateur de direction.
