# Congo Terminal — Pilotage des escales et Fixed Berthing

Application Streamlit locale. Deux sources sont intégrées : 2 299 escales de productivité et 919 lignes distinctes extraites du suivi Fixed Berthing. Le rapprochement par code d'escale donne 864 escales communes, dont 860 exploitables pour la prévision. Le suivi Excel originel, très volumineux et contenant de nombreuses colonnes vides, a été réduit à un CSV des 29 colonnes utiles. La présentation de photos sert de contexte métier et n'est pas utilisée pour entraîner un modèle de vision.

## Exécution

Python 3.11 recommandé :

```bash
python -m venv .venv
# Linux / macOS : source .venv/bin/activate
# Windows PowerShell : .venv\Scripts\Activate.ps1
pip install -r requirements.txt
streamlit run app.py
```

Ou :

```bash
docker build -t congo-terminal-escales .
docker run --rm -p 8501:8501 congo-terminal-escales
```

Ouvrir http://localhost:8501. Un nouvel export `dataProdCall` peut être importé dans l'interface. Pour actualiser le suivi Fixed Berthing, remplacer `data/fixed_berthing_clean.csv` par une extraction de même structure, ou exécuter `read_fixed('nouveau.xlsx').to_csv('data/fixed_berthing_clean.csv',index=False)` en Python depuis le dossier projet.

## Méthode et limites

La prévision porte sur la durée opérationnelle `DureeOps` en heures. Les entrées sont type de navire, quai, armateur/ligne, semaine et `Total Move avant OPS` ; le volume est celui annoncé avant les opérations. Le test retient les derniers mois, du 2026-05 à 2026-12 : 657 escales pour entraîner et 203 pour tester. Le protocole et les résultats actualisés sont détaillés dans la section V8 ci-dessous. Résultats historiques, à confirmer sur de nouvelles escales et à réévaluer si la source évolue. Un modèle final est ensuite entraîné sur toutes les escales utilisables.

Les alertes de planification comparent la durée prévue et une plage indicative à un seuil de durée ajustable (48 heures par défaut). Elles ne sont pas un score de congestion calibré. Les valeurs de `Moves` réalisés, de productivité, d'attente et les champs « Respect » du suivi, disponibles après opérations, n'entrent pas dans le modèle. Le tableau Fixed Berthing affiche certains de ces résultats pour le diagnostic historique.

L'occupation Transbo-Export est un indicateur par ligne, pas une mesure de la capacité totale du yard. Il manque des séries horodatées du yard et des ressources, des prévisions d'arrivée et des épisodes de congestion validés pour prévoir une saturation du yard à 6/24/48/72 heures ou un risque à +30 minutes/+1 heure. Aucun LLM, RAG ou modèle de vision n'est présenté comme opérationnel.

Avant une mise en service interne, faire confirmer les définitions de `DureeOps`, des fenêtres, du seuil d'alerte et des volumes prévus ; valider sur un flux futur ; obtenir les autorisations relatives aux données ; prévoir authentification, réseau interne et suivi des erreurs. Streamlit seul n'est pas une solution d'authentification entreprise.

## Évolutions de l'interface

Le tableau Qualité présente les erreurs de validation par navire, volume, quai et durée, les plus fortes erreurs et une vérification de la provenance temporelle des mouvements. La prévision exige une confirmation de disponibilité de ces informations au moment de la décision. Cette confirmation manuelle ne prouve pas la provenance historique du fichier ; il faut archiver les versions horodatées du programme.

La vue Yard Strategy calcule uniquement un scénario de charge à partir de valeurs saisies ; elle ne prédit pas la congestion. La page Trajectoire distingue modèles évalués, suivi descriptif et développements futurs. Le bandeau horodaté utilise JavaScript dans un composant Streamlit isolé ; aucune donnée opérationnelle n'est envoyée à un service externe par ce composant.

Les fichiers intégrés contiennent des données opérationnelles : limiter l'accès à l'archive et à l'application aux destinataires autorisés. Pour une diffusion externe, remplacer les données par des jeux anonymisés validés et mettre en place les contrôles d'accès nécessaires.

## Comparaison des modèles — V8

La séparation respecte les mois : 481 escales pour apprendre les modèles candidats, 176 pour choisir le modèle à partir d’octobre 2025, puis 203 pour le test final à partir de mai 2026. La sélection retient Random Forest sur la validation. Le modèle sélectionné est réentraîné sur les 657 premières escales avant le test final, puis sur toutes les escales utilisables pour les simulations interactives.

Résultats recalculés dans cet environnement (Python 3.12, scikit-learn 1.8) :

| Modèle | MAE validation | RMSE validation |
|---|---:|---:|
| Random Forest | 7,33 h | 11,71 h |
| Gradient boosting | 7,62 h | 11,82 h |

Test final de Random Forest : MAE **5,83 h**, RMSE **8,10 h** ; référence médiane : MAE **11,18 h**. La plage indicative utilise le P90 des erreurs de validation (13,89 h), sans garantie de couverture future. Couverture observée sur le test : 93,1 %. Ce protocole reste rétrospectif ; une validation prospective est nécessaire. Le test ayant déjà été examiné dans les versions précédentes, une nouvelle période réellement inédite sera nécessaire pour confirmer les performances sans influence des choix de développement.

Les calculs sont mis en cache sur les données rapprochées des deux sources. Les temps affichés correspondent au calcul initial, pas à une nouvelle mesure à chaque interaction.

## Visualisation JavaScript

La simulation de rade possède une chronologie interactive locale : attente en jaune, opérations en turquoise, tri par arrivée ou par poste, détails accessibles au survol, au clic et au clavier. Le composant ne charge aucune bibliothèque JavaScript externe. Les noms de navires sont insérés comme texte, sans exécution de HTML provenant des données. Les horaires restent ceux du scénario saisi.

## Vérifications

Depuis la racine du dossier :

```bash
python -m unittest -v test_core
```

Les tests couvrent les attentes de rade, le calcul yard et les sorties impossibles, les doublons lors du rapprochement et le pipeline réel avec séparation apprentissage/validation/test. Ils ne remplacent pas une recette opérationnelle. Voir `VERIFICATIONS.md`.

## Périmètre retenu avec les deux sources disponibles

Le projet utilise l'historique des escales (`data/escales.xlsx`, feuille `dataProdCall`) et le suivi Fixed Berthing (`data/fixed_berthing_clean.csv`, extraction du classeur fourni). La prévision validée concerne uniquement la durée opérationnelle, avec comparaison Random Forest / gradient boosting sur une séparation temporelle. La page « Simulation de la rade » applique une règle premier arrivé premier servi aux horaires et durées saisis ; la page « Yard Strategy » calcule l'occupation à partir de la capacité, de l'occupation initiale et des flux saisis. Ni la rade ni le Yard ne sont prévus statistiquement dans cette version. Les productivités STS/RTG et la congestion Yard ne sont pas modélisées.
