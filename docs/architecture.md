# Architecture V1 — décisions proposées

Django 5.2 LTS / DRF et PostgreSQL en production, SQLite en développement. Next.js App Router / shadcn/ui / Tailwind / Mage Icons. Français, RDC uniquement, fuseau Africa/Kinshasa. Les devises CDF et USD sont documentées par ePayLink v1.1 ; disponibilité marchande à vérifier.

## Permissions
- Propriétaire : organisation, invitations, membres et paramètres de réception.
- Administrateur : gestion des membres hors propriétaire et campagnes, sans modifier le numéro de réception par défaut.
- Gestionnaire : création et publication de campagnes autorisées.
- Lecteur : lecture uniquement.
- L'administrateur de plateforme est distinct des rôles d'organisation.
- Création d'organisation et adhésion propriétaire dans une transaction; invitations à usage unique, expirantes, jeton haché. Règles d'invitation et endpoints à implémenter.

## Paiement
Checkout Modale (mode A), décision utilisateur du 11 décembre 2026. Documentation reçue : epaielink - prerequis.pdf, epaielink - reference.pdf, epaielink - modale.pdf (v1.1).
Le parcours cible : montant seul dans la devise de la cagnotte, paiement local en attente, POST PaymentIntent signé, checkout_url validée, SDK epaylink.js du domaine checkout et ePayLink.open avec un objet unique. Callback JS UX seulement, confirmation par webhook HMAC vérifié, contrôle des références/montant/devise, transition atomique idempotente. GET statut pour rapprochement. Origines frame dev/prod à configurer. Nouvel intent après échec ou annulation.
Le numéro +243 n'est pas une preuve de vérification du bénéficiaire. Le champ mobile_money_receiver_phone est mentionné pour ventes directes ; sa surcharge par cagnotte n'est pas documentée. Bloquer les paiements réels avant validation du mécanisme multi-bénéficiaires, KYC, règlement, frais et remboursement.

## Médias
Conversion WebP et compression côté Django/Pillow pour toutes les images raster téléversées ; variantes responsive, stockage objet compatible S3 proposé, Next Image pour livraison. Voir docs/media-and-epaylink.md.

## Données et vie privée
Ne pas exposer les numéros de réception, emails ni identifiants de paiement dans l'API publique. Analytics ne reçoit aucun email, téléphone ou contenu de message. Ne pas inclure les jetons d'invitation ou de paiement dans les URL mesurées. Vérifier les obligations applicables avant mise en production.

## Développement
Sous backend/, créer un environnement virtuel, installer requirements.txt, définir DJANGO_DEBUG=1 uniquement en local, exécuter python manage.py makemigrations --check --dry-run, python manage.py migrate, python manage.py test, python manage.py runserver. Migration initiale versionnée, à vérifier en CI. Voir docs/local-development.md.
Sous frontend/, copier .env.example vers .env.local, npm install, npm run dev. Exécuter npm run build et npm run typecheck avant publication. Les dépendances doivent être verrouillées après installation.

## Emails transactionnels
Resend retenu par l'utilisateur, via SMTP Django (smtp.resend.com, port 465 SSL, utilisateur resend). Clé RESEND_API_KEY exclusivement serveur, domaine expéditeur vérifié, PUBLIC_SITE_URL de confiance. Développement console et tests mémoire. Voir docs/authentication.md. Désactiver le suivi des liens et la collecte Analytics sur les parcours sensibles ; Analytics reste désactivé par défaut jusqu'à validation L09.

## Stockage des médias — Contabo
Contabo Object Storage retenu par l'utilisateur. Backend Django privé via django-storages/boto3, S3 path-style, tenant ID explicite, stockage local en debug/CI. Voir docs/contabo-storage.md. Aucun accès navigateur direct au bucket.
