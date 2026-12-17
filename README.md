# ENZO VOTE — site de vote + partage WhatsApp

Ce projet fournit un site web de vote volontaire pour ENZO, un compteur et un espace administrateur.
Le bouton WhatsApp partage le lien du site. Il ne vote pas dans les sondages natifs de WhatsApp.

## Lancer sur ton ordinateur
1. Installe Python 3.10 ou plus récent.
2. Dans ce dossier, lance :
   `python -m venv .venv`
3. Active l’environnement :
   - Windows : `.venv\\Scripts\\activate`
   - macOS/Linux : `source .venv/bin/activate`
4. Installe les dépendances : `pip install -r requirements.txt`
5. Définis un mot de passe administrateur et une clé secrète :
   - macOS/Linux : `export ADMIN_PASSWORD='ton-mot-de-passe-solide'`
   - Windows PowerShell : `$env:ADMIN_PASSWORD='ton-mot-de-passe-solide'`
   - Définis aussi `SECRET_KEY` avec une longue valeur aléatoire.
6. Démarre : `python app.py`
7. Ouvre `http://127.0.0.1:5000`

## Administration
- Va sur `/admin`.
- Connecte-toi avec `ADMIN_PASSWORD`.
- Génère des codes uniques et distribue un code par participant.
- Chaque code ne peut voter qu'une seule fois.

## Hébergement Render
1. Mets le contenu du dossier dans un dépôt GitHub.
2. Dans Render, crée un nouveau **Web Service** depuis ce dépôt.
3. Render détecte `render.yaml`; renseigne `ADMIN_PASSWORD` et `PUBLIC_URL`.
4. Déploie.

Important : l'offre gratuite de certains hébergeurs peut se mettre en veille et ne garantit pas un fonctionnement continu. Pour conserver les votes, configure un disque persistant ou une base de données persistante avant une utilisation réelle; le SQLite local peut être effacé lors de certains redéploiements.
Pour un vrai déploiement multi-utilisateur, HTTPS et un stockage persistant sont indispensables.

## WhatsApp
Le site utilise un lien de partage `wa.me` : les participants peuvent transmettre le lien dans une discussion ou un groupe.
Les API officielles WhatsApp ne permettent pas à un bot de fabriquer des votes dans les sondages natifs, ni de voter plusieurs fois pour une personne. Les votes comptabilisés ici sont des participations distinctes sur ce site.
