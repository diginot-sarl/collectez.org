# Architecture V1 — décisions proposées

Django 5.2 LTS / DRF et PostgreSQL en production, SQLite en développement. Next.js App Router / shadcn/ui / Tailwind / Mage Icons. Français, RDC uniquement, fuseau Africa/Kinshasa. Les devises CDF et USD sont proposées sous réserve de validation epaie.link.

## Permissions
- Propriétaire : organisation, invitations, membres et paramètres de réception.
- Administrateur : gestion des membres hors propriétaire et campagnes, sans modifier le numéro de réception par défaut.
- Gestionnaire : création et publication de campagnes autorisées.
- Lecteur : lecture uniquement.
- L'administrateur de plateforme est distinct des rôles d'organisation.
- Création d'organisation et adhésion propriétaire dans une transaction; invitations à usage unique, expirantes, jeton haché. Règles d'invitation et endpoints à implémenter.

## Paiement
Documentation : https://epaie.link/documentation/redirect/
Contrat inaccessible lors de l'initialisation. Ne pas inventer les endpoints, signatures, paramètres ni les possibilités de versement.
Le parcours cible : montant seul dans la devise de la cagnotte, paiement en attente, redirection vers l'URL validée du prestataire, vérification serveur authentifiée, contrôle de référence / montant / devise, transition idempotente, agrégation des seuls paiements confirmés.
Le retour navigateur n'est pas une confirmation. Le numéro de réception +243 n'est pas une preuve de vérification du bénéficiaire. Vérifier le KYC, le règlement et les règles de remboursement avant activation réelle.

## Données et vie privée
Ne pas exposer les numéros de réception, emails ni identifiants de paiement dans l'API publique. Analytics ne reçoit aucun email, téléphone ou contenu de message. Ne pas inclure les jetons d'invitation ou de paiement dans les URL mesurées. Vérifier les obligations applicables avant mise en production.

## Développement
Sous backend/, créer un environnement virtuel, installer requirements.txt, définir DJANGO_DEBUG=1 uniquement en local, exécuter python manage.py makemigrations core, python manage.py migrate, python manage.py test, python manage.py runserver. La migration initiale doit être générée et versionnée avant le déploiement.
Sous frontend/, copier .env.example vers .env.local, npm install, npm run dev. Exécuter npm run build et npm run typecheck avant publication. Les dépendances doivent être verrouillées après installation.
