# Sécurité : protéger l'Atlas contre le vol, le piratage et les dommages

## Ce qui est ouvert à dessein

Les fiches et le code sont sous licence ouverte : chacun peut les copier et les réutiliser en citant la source. C'est ainsi que l'Atlas gagne la confiance et les citations. Ce qui ne peut pas être pris : le nom, le préfixe d'identifiant `AOA`, la mention de la fondatrice (`NOTICE`), le domaine, et l'historique git, qui montre quand et par qui chaque élément a été créé. Une copie reste une copie ; elle ne peut ni attribuer d'identifiants AOA ni remplacer les pages des fiches originales.

## Ce qui protège l'Atlas

| Menace | Protection |
|---|---|
| Intrusion dans le site | Il n'y a ni serveur, ni base de données, ni connexion à forcer ; le site est fait de fichiers simples sur GitHub Pages. |
| Prise de contrôle de votre compte GitHub | Authentification à deux facteurs avec une clé d'accès (passkey) ou une application d'authentification, codes de récupération conservés hors ligne (voir la liste de contrôle). |
| Envoi d'une modification nuisible | Chaque modification passe la validation et les tests ; une modification qui échoue n'est pas publiée. La protection de branche bloque les envois forcés et la suppression de `main`. |
| Fiches supprimées ou corrompues | Historique complet dans git ; miroir sur une seconde forge ; archive locale hebdomadaire ; versions trimestrielles sur Zenodo ; archive Software Heritage. Toute version peut être restaurée. |
| Dépôt malveillant (script ou formule de tableur dans un champ) | Tout le texte des dépôts est échappé sur chaque page ; les exports CSV neutralisent les formules ; le JSON-LD est échappé. |
| Spam ou faux dépôts en masse | Contrôle de la somme de vérification ORCID et du nom, correspondance du titre avec le DOI, 10 dépôts par jour au maximum par identifiant ORCID ou compte GitHub ; les retraits sont des pages publiques de retrait. |
| Fuite d'un travail sous embargo | Les dépôts sont chiffrés dans le navigateur ; la clé n'existe que comme secret GitHub ; les fiches complètes sont conservées dans un dépôt privé. |
| Compromission d'un outil utilisé par les processus automatiques | Les processus ne demandent que les autorisations nécessaires ; Dependabot propose chaque semaine des mises à jour des actions et des paquets, à approuver. |
| Jeton expiré ou divulgué | Les jetons sont limités à un seul dépôt ; le contrôle hebdomadaire signale un jeton défaillant ; le remplacer dans Settings > Secrets. |

## Compte GitHub : au-delà de la connexion à deux facteurs

La connexion à deux facteurs est la mesure la plus importante. Les mesures suivantes la complètent (github.com > Settings) :

- **Clés d'accès** (Password and authentication) : ajouter une clé d'accès sur votre téléphone ou votre ordinateur. Elle ne peut pas être hameçonnée comme un code.
- **Codes de récupération** : les télécharger à nouveau si ce n'est pas fait, et les conserver hors ligne. Ils sont le seul moyen de récupérer l'accès si vous perdez votre téléphone.
- **Une seconde méthode à deux facteurs** (par exemple une application d'authentification et une clé d'accès), afin que la perte d'un appareil ne vous bloque pas.
- **Sessions** (Sessions) : vous déconnecter des appareils que vous ne reconnaissez pas ; vérifier une fois par an.
- **Applications et jetons** (Applications ; Developer settings > Personal access tokens) : supprimer ce que vous n'utilisez plus ; donner à chaque jeton une date d'expiration et l'accès à un seul dépôt.
- **Sécurité du dépôt** (Settings du dépôt > Code security) : activer les alertes Dependabot ; activer l'analyse des secrets et la protection à l'envoi, gratuites pour un dépôt public, afin qu'un mot de passe ou une clé collé par erreur soit bloqué.
- **Courriel** : utiliser une adresse personnelle protégée par sa propre connexion à deux facteurs ; quiconque contrôle cette adresse peut réinitialiser le mot de passe GitHub.

## Liste de contrôle pour la personne responsable (une fois, puis chaque année)

Programme : un navigateur, sur github.com.

1. **Sécurité du compte** (Settings > Password and authentication) : activer l'authentification à deux facteurs ; ajouter une clé d'accès ; télécharger les codes de récupération et les conserver hors ligne (gestionnaire de mots de passe ou version imprimée en lieu sûr).
2. **Protection de branche** (Settings du dépôt > Rules > Rulesets > New branch ruleset) : cibler `main` ; activer « Restrict deletions » et « Block force pushes ». Ne pas exiger de demandes de fusion (pull requests), car les processus automatiques font leurs commits directement. Vérification : la règle s'affiche comme Active.
3. **Autorisations des Actions** (Settings > Actions > General) : « Workflow permissions: Read repository contents » par défaut (chaque processus demande ce dont il a besoin) ; autoriser GitHub Actions à créer des demandes de fusion : désactivé.
4. **Notifications** : suivre le dépôt (All activity) pour que les tickets du contrôle de santé et les dépôts arrivent sur votre courriel personnel.
5. **Secrets** : noter dans votre agenda les dates d'expiration de `AOA_PRIVATE_TOKEN` et, s'il est utilisé, de `AOA_METRICS_TOKEN` ; revoir la liste des secrets une fois par an.
6. **Sauvegardes** : lancer `bash run/backup.sh` chaque mois et copier le fichier le plus récent sur un disque externe.
