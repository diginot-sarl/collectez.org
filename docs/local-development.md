# Démarrage local — Lot 01

Prérequis : Git, Python 3.12, Node.js 22 LTS et npm 10+. Deux terminaux, depuis le clone du dépôt.

## Backend

```bash
cd backend
python -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
export DJANGO_DEBUG=1
python manage.py check
python manage.py makemigrations --check --dry-run
python manage.py migrate
python manage.py seed_campaign_types
python manage.py test
python manage.py runserver 127.0.0.1:8000
```

Sous Windows PowerShell, remplacer source par `.\.venv\Scripts\Activate.ps1` et export par `$env:DJANGO_DEBUG="1"`. Les variables du fichier .env.example ne sont pas chargées automatiquement par Django : les définir dans le shell ou le gestionnaire de déploiement. SQLite est utilisé uniquement en développement si POSTGRES_HOST est absent.

## Frontend

```bash
cd frontend
cp .env.example .env.local
npm install
npm run dev
```

Sous PowerShell : `Copy-Item .env.example .env.local`. Visiter http://localhost:3000. Le serveur Next.js appelle Django via API_BASE_URL. Les appels navigateur /api/v1/* disposent d'une rewrite de même origine. La stratégie d'authentification et la validation CSRF de bout en bout sont réservées au lot 03. Pour un déploiement distinct, configurer l'origine publique autorisée et le proxy de confiance. Le reverse proxy doit supprimer les en-têtes transmis par le client avant de définir X-Forwarded-Proto.

## Vérification

- GET http://127.0.0.1:8000/api/v1/health/
- GET http://localhost:3000/api/v1/health
- GET http://localhost:3000/campaigns
- `npm run build` puis `npm run typecheck`.
- GitHub Actions vérifie migrations, SQLite, PostgreSQL, build et typecheck. Le premier lock npm doit être récupéré et versionné avant de déclarer le socle reproductible. Les dépendances Python restent à verrouiller.
- Aucune clé de paiement ni activation des paiements réels à cette étape.
