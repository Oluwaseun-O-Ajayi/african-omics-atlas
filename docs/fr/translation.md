# Traduction

Le site est en anglais et en français. Le visiteur change de langue avec le lien **Français / English** à la fin du menu ; son choix est mémorisé dans son navigateur. Un lien peut aussi ouvrir directement une page en français en ajoutant `?lang=fr` à l'adresse.

## Fonctionnement

- `site/i18n/fr.json` contient tous les textes français, chacun associé au texte anglais qu'il remplace. Les pages et les scripts restent en anglais et n'ont pas besoin d'être modifiés : `site/i18n.js` remplace chaque texte correspondant sur la page, y compris le texte que les scripts ajoutent ensuite (filtres, graphiques, messages des formulaires).
- Les phrases qui contiennent des nombres sont traitées par les modèles en fin de fichier (`_patterns`) : une expression régulière pour la phrase anglaise et sa forme française, avec `$1`, `$2` pour les nombres.
- La page du rapport est écrite dans les deux langues à chaque génération du site (`report.html`, `report.fr.html`) par `scripts/report.py` ; son texte français se trouve dans le bloc `T["fr"]` de ce fichier.
- Les guides sous `docs/` existent en anglais et en français (`docs/fr/`). La version française de chaque guide renvoie à l'original anglais, qui fait foi en cas de divergence.
- Les données des études ne sont jamais traduites : titres, noms, institutions, et le vocabulaire des méthodes du formulaire de dépôt (termes d'instrument, d'ionisation et d'acquisition), qui suit les termes internationaux PSI-MS, employés en anglais également par les laboratoires francophones.

## Relecture

Le texte français a été rédigé pour l'Atlas et n'a pas encore été relu par un ou une scientifique dont le français est la langue maternelle. Il est demandé à un ou une collègue francophone (de préférence d'Afrique de l'Ouest ou centrale) de lire en français la page d'accueil, le formulaire de dépôt, le rapport et les guides, puis d'envoyer ses corrections.

## Corriger ou ajouter une traduction

Programme : un éditeur de texte (VS Code).

1. Ouvrir `site/i18n/fr.json`. Chercher le texte anglais (Ctrl+F) et modifier le texte français après les deux-points. Conserver les guillemets et la virgule en fin de ligne.
2. Si un texte anglais apparaît encore sur une page en français, ajouter une ligne : `"Texte anglais tel qu'il s'affiche": "texte français",`.
3. Pour un guide, modifier le fichier correspondant dans `docs/fr/`.
4. Vérification : ouvrir la page avec `?lang=fr` une fois le site reconstruit. Les tests automatiques (le processus `validate`) vérifient que le fichier reste valide.

## Ajouter une langue

Copier `fr.json`, par exemple en `pt.json` ou `ar.json`, traduire les valeurs, puis ajouter le code de la langue à la liste de `site/i18n.js` (`["en", "fr"]`) et au lien de changement de langue. L'arabe s'écrit de droite à gauche et demande aussi `dir="rtl"` sur la page lorsqu'il est choisi.
