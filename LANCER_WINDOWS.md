# Démarrage Windows — PowerShell

Ouvrir un terminal dans le dossier contenant `Dockerfile` et `app.py`. Démarrer Docker Desktop puis lancer :

```powershell
docker build -t congo-terminal-v8 .
docker run -d --name congo-terminal-v8 -p 8505:8501 congo-terminal-v8
```

Ouvrir http://localhost:8505 . Le port 8505 évite de réutiliser le port 8504 de la précédente version. Si 8505 est occupé, choisir un autre port à gauche de `:8501`.

```powershell
docker logs --tail 80 congo-terminal-v8
```

Pour arrêter puis relancer :

```powershell
docker stop congo-terminal-v8
docker start congo-terminal-v8
```

Conserver la V7 séparément. Les données opérationnelles du ZIP ne doivent pas être publiées sans autorisation.
