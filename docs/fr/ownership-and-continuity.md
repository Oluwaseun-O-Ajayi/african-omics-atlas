# Propriété et continuité

Cette page indique à qui appartient l'African Omics Atlas, ce que chaque service d'hébergement peut et ne peut pas en faire, et comment l'Atlas survit à la perte de n'importe quel service. C'est un document pratique, pas un avis juridique.

## Fondatrice et propriété

L'African Omics Atlas a été conçu, élaboré et fondé par **Oluwaseun O. Ajayi** (ORCID [0000-0003-0040-7217](https://orcid.org/0000-0003-0040-7217)). La déclaration de la fondatrice figure dans [`NOTICE`](../NOTICE) et doit être conservée dans chaque copie, bifurcation (fork) et miroir.

| Élément | Propriétaire | Licence |
|---|---|---|
| Code (scripts, site, processus automatiques) | Oluwaseun O. Ajayi | Apache 2.0 ([`LICENSE`](../LICENSE)) ; toute redistribution doit conserver `NOTICE` |
| Schéma, vocabulaires, fiches curées | Oluwaseun O. Ajayi, en tant que compilatrice de la base de données | CC BY 4.0 ([`LICENSE-DATA.md`](../LICENSE-DATA.md)) |
| Nom « African Omics Atlas » et préfixe d'identifiant `AOA` | Oluwaseun O. Ajayi | Pas de licence ; voir ci-dessous |
| Études décrites dans les fiches | Leurs auteurs et éditeurs | Inchangé ; l'Atlas ne conserve que des métadonnées |

Les licences ouvertes permettent à d'autres de réutiliser le code et les données en citant la source. Elles ne transfèrent pas la propriété et ne permettent à personne d'attribuer des identifiants avec le préfixe `AOA` ni de présenter une copie comme étant l'Atlas. Une bifurcation est une copie, pas l'Atlas.

### Garder le projet indépendant

- Créer le compte GitHub, le domaine, le compte Zenodo et la boîte de contact avec une adresse électronique **personnelle**, et les payer à titre personnel.
- Travailler sur un ordinateur et des comptes personnels. Ne pas utiliser pour ce projet d'ordinateurs, de grappes de calcul, de stockage, de messagerie ou de temps de personnel d'une institution. Si une question se pose sur la politique de propriété intellectuelle d'un employeur ou d'une université, lire directement cette politique ou consulter un juriste ; cette page ne peut pas y répondre.
- Définir l'identité git sur votre propre machine avant le premier commit (programme : Terminal sous macOS/Linux, PowerShell sous Windows) :

  ```
  git config --global user.name "Oluwaseun O. Ajayi"
  git config --global user.email "your-personal-address@example.com"
  git config --global user.name        # vérification : affiche votre nom
  git config --global user.email       # vérification : affiche l'adresse personnelle
  ```

- Faire les commits sous votre propre nom. Les contributeurs extérieurs valident leur travail selon les conditions de [`CONTRIBUTING.md`](../CONTRIBUTING.md), qui place leurs contributions sous les mêmes licences que le projet.

## Ce que GitHub peut et ne peut pas faire

Les conditions d'utilisation de GitHub indiquent que les utilisateurs sont propriétaires du contenu qu'ils publient et que GitHub n'en revendique pas la propriété. Les utilisateurs accordent seulement à GitHub les autorisations nécessaires pour héberger et afficher ce contenu (par exemple le stocker, le copier pour la sauvegarde et le montrer aux visiteurs d'un dépôt public). Les licences de l'Atlas, la déclaration de la fondatrice et le droit d'auteur restent à la fondatrice.

GitHub pourrait néanmoins modifier ses conditions, suspendre un compte ou arrêter un service. L'Atlas est donc conçu pour que GitHub soit une commodité, pas une dépendance.

## Pourquoi l'Atlas ne dépend d'aucun service unique

| Risque | Ce qui protège l'Atlas |
|---|---|
| Compte GitHub suspendu ou fermeture de GitHub | Chaque clone est une copie complète avec tout l'historique. Un miroir sur une seconde forge (Codeberg ou GitLab) une fois configuré (étape 3 ci-dessous), et des archives git locales (étape 5). |
| Fin de l'hébergement du site | Le site est fait de fichiers statiques simples produits par `python scripts/build.py`. Il fonctionne sur n'importe quel hébergeur, stockage objet ou clé USB (`python -m http.server` dans `site/`). |
| Identifiants qui ne fonctionnent plus | Le domaine est détenu à titre personnel et pointe vers l'endroit où se trouve le site. Le registre `data/ids.csv` ne fait que s'allonger et accompagne chaque copie, si bien que les identifiants `AOA` gardent leur sens. |
| Perte à long terme | Versions trimestrielles archivées par Zenodo (CERN), chacune avec un DOI ; code source archivé par Software Heritage. |
| Processus automatiques indisponibles | Chaque processus est un script qui fonctionne sur un ordinateur portable : collecte (`run/harvest_local.sh`), validation, génération du site, réception des dépôts et levée des embargos. |

## Mettre en place les garanties (une fois)

1. **Domaine.** Enregistrer un domaine à votre nom (par exemple `africanomicsatlas.org`). Le faire pointer vers GitHub Pages ; il pourra pointer ailleurs plus tard sans changer aucun identifiant. Indiquer l'adresse dans `atlas.config.json` comme `site_url`.
2. **Zenodo.** Se connecter à zenodo.org avec votre compte GitHub personnel, ouvrir *GitHub* dans le menu de Zenodo et activer le dépôt. Chaque version GitHub reçoit alors un DOI et une copie permanente au CERN. Le processus `snapshot` crée une version chaque trimestre.
3. **Miroir.** Créer un dépôt vide sur Codeberg (codeberg.org) ou GitLab. Y créer un jeton d'accès avec droit d'écriture, et enregistrer l'adresse d'envoi comme secret GitHub `MIRROR_URL` (Settings > Secrets and variables > Actions), sous la forme `https://USERNAME:TOKEN@codeberg.org/USERNAME/african-omics-atlas.git`. Le processus `mirror` y envoie chaque modification.
4. **Software Heritage.** Le processus `mirror` demande aussi à Software Heritage d'archiver le dépôt public. Vous pouvez le faire à la main sur archive.softwareheritage.org (Save Code Now).
5. **Copie locale.** Lancer `bash run/backup.sh` (Terminal) une fois par semaine, ou le programmer. Il écrit dans `~/aoa-backups/` une archive git en un seul fichier contenant tout l'historique. En garder une copie sur un disque externe ou un stockage en ligne personnel.

## Succession

Pour que personne d'autre n'ait à décider du sort de l'Atlas si la fondatrice ne peut pas agir pendant une longue période :

- Conserver avec vos papiers personnels une courte instruction écrite désignant une personne de confiance (et une seconde) qui peut recevoir l'accès au domaine, aux codes de récupération du compte GitHub, au compte Zenodo et à la clé de dépôt, et précisant ce qu'elle peut faire : maintenir l'Atlas en fonctionnement sans modification et toujours attribué à la fondatrice, ou le confier à une institution nommée aux mêmes conditions.
- Conserver les codes de récupération et la clé privée de dépôt dans un gestionnaire de mots de passe qui prévoit un accès d'urgence, plutôt que dans un espace partagé ou institutionnel.
- Tant qu'une telle instruction n'est pas utilisée, personne d'autre ne détient de droits d'administration.

## Restaurer à partir d'une sauvegarde

```
git clone ~/aoa-backups/aoa-2027-01-01.bundle african-omics-atlas   # ou cloner l'adresse du miroir
cd african-omics-atlas
python -m pip install -r requirements.txt
python scripts/validate.py         # vérification : « All records valid »
python scripts/build.py            # vérification : site/ reconstruit
```

Puis envoyer vers n'importe quel nouvel hébergeur et faire pointer le domaine vers lui.
