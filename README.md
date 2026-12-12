# collectez.org

Plateforme de financement participatif destinée à la République démocratique du Congo.

## Architecture

- `frontend/` : Next.js, TypeScript, Tailwind CSS, shadcn/ui, Mage Icons.
- `backend/` : Django 5.2 LTS, Django REST Framework, PostgreSQL en production.
- Paiements : ePayLink Checkout Modale (mode A), webhook HMAC, destination multi-bénéficiaires à confirmer.
- Firebase Analytics facultatif, désactivé par défaut, configuration et collecte à contrôler avant activation.

## Principes

Les dons sont accessibles sans compte. La publication d'une cagnotte nécessite un compte utilisateur et un numéro de réception congolais. Les organisations possèdent des membres et des rôles distincts. Les montants collectés proviennent exclusivement des paiements confirmés par le serveur.

## Feuille de route

[Plan final d'implémentation](docs/IMPLEMENTATION_PLAN.md) · [Médias WebP et paiement](docs/media-and-epaylink.md)

## État

Version candidate en préparation ; CI Docker réussie, recette navigateur et audit de dépendances en cours. Ne pas utiliser pour des transactions réelles avant validation de l'intégration de paiement, des contrôles de sécurité et des tests.

[Démarrage local et vérifications](docs/local-development.md)

Emails transactionnels : Resend SMTP. [Configuration et sécurité des comptes](docs/authentication.md).

Stockage des médias en production : [Contabo Object Storage](docs/contabo-storage.md) (tenant ID obligatoire, bucket privé).

[Déploiement de préproduction Docker / Dokploy](docs/deployment.md) — configuration non encore déployée.

[Checklist de décision RC](docs/release-checklist.md) · [Cahier de recette fonctionnelle](docs/recette-fonctionnelle.md) · [Guide utilisateur et administrateur](docs/guide-utilisation.md)

**Version candidate de recette :** [branche release/v1.0.0-rc.1](https://github.com/diginot-sarl/collectez.org/tree/release/v1.0.0-rc.1) — [dossier de livraison](docs/release-v1.0.0-rc.1.md). CI validée sur le commit 075eaae ; aucun déploiement réel.
