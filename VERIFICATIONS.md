# Vérifications — V8

## Exécuté le 12 décembre 2026

- Compilation des cinq modules initiaux et du module visuel : réussie.
- Quatre tests unittest : réussis (file de rade, yard et entrées impossibles, doublons de rapprochement, pipeline sur les données intégrées).
- Test Streamlit AppTest : chargement sans erreur, calcul de simulation, présence du résultat conservé en session.
- Syntaxe JavaScript : `node --check` réussi.
- Calcul réel : 481 escales apprentissage candidats, 176 validation, puis 203 test ; Random Forest sélectionnée ; MAE finale 5,83 h et RMSE 8,10 h.

## À compléter

- Construction Docker non exécutée ici.
- Recette visuelle dans les navigateurs, mobile et accessibilité complète non exécutée.
- Le test AppTest ne rend pas le composant JavaScript dans un vrai navigateur ; sa syntaxe est contrôlée, son rendu reste à vérifier.
- Téléchargements réels navigateur et import d’un autre classeur à vérifier.
- Validation prospective et autorisations de diffusion des données opérationnelles nécessaires avant usage réel.

## Reproduire

```bash
python -m unittest -v test_core
python test_interface.py
```

La plage indicative est estimée sur la validation ; elle n’est pas un intervalle garanti. Le test final reste une période rétrospective déjà examinée dans les versions précédentes.
