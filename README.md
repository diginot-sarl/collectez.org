# collectez.org

Plateforme de financement participatif destinée à la République démocratique du Congo.

## Architecture

- `frontend/` : Next.js, TypeScript, Tailwind CSS, shadcn/ui, Mage Icons.
- `backend/` : Django 5.2 LTS, Django REST Framework, PostgreSQL en production.
- Paiements : epaie.link (redirection et confirmation côté serveur, contrat à vérifier).
- Firebase Analytics côté navigateur, sans données personnelles.

## Principes

Les dons sont accessibles sans compte. La publication d'une cagnotte nécessite un compte utilisateur et un numéro de réception congolais. Les organisations possèdent des membres et des rôles distincts. Les montants collectés proviennent exclusivement des paiements confirmés par le serveur.

## État

Initialisation du dépôt. Ne pas utiliser pour des transactions réelles avant validation de l'intégration de paiement, des contrôles de sécurité et des tests.
