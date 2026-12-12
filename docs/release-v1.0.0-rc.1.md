# Collectez.org v1.0.0-rc.1 — dossier de livraison
Date de validation technique : 12 décembre 2026.
Commit candidat : `075eaae79b11ef0405324669a2deeb2d312d8149`.
Branche de recette : `release/v1.0.0-rc.1` (figée par convention ; ne pas la déplacer).
CI de référence : https://github.com/diginot-sarl/collectez.org/actions/runs/48955242780 — six jobs réussis après relance Docker Hub.
Le tag est à publier par l'action manuelle Publish validated v1.0.0-rc.1 tag sur main ; il pointera vers le commit candidat, et non le commit documentaire. Le workflow vérifie la CI, la branche de recette et ne remplace jamais un tag existant. Une autorisation GitHub Actions contents:write est requise. Aucun déploiement automatique.
## Périmètre livré
- Cagnottes individuelles et organisations, invitations et droits, photos WebP, catalogue, actualités et partage.
- Paiements ePayLink UAT isolés, idempotence, webhooks et rapprochement ; aucun encaissement réel.
- Confirmation, code de contribution numérique de dix chiffres, confidentialité, messages et assistance.
- Backoffice, audit, modération, notifications, export personnel, SEO et Analytics désactivé par défaut.
- Docker Compose, PostgreSQL, Redis, Nginx, worker opt-in et configuration Contabo avec tenant ID.
## Preuves techniques
- Django SQLite et PostgreSQL, build Next.js, TypeScript, 4/4 Chromium, audit Python/npm production : réussis.
- Test de charge local : 60/60 GET, concurrence 5, p95 (ms) : health 35,15 ; API cagnottes 37,35 ; catalogue 77,45 ; accueil 84,90. Mesures sur environnement CI uniquement.
- PostgreSQL : restauration isolée et comparaison des nombres de migrations et de catégories réussies. Ne couvre pas les médias Contabo ni la restauration réelle.
- Dépendances npm verrouillées ; contraintes Python Linux sans hashes. Audits : aucun signalement connu au moment du contrôle, sans garantie d'absence de vulnérabilité.
## Démarrage de la recette
1. Créer une application Docker Compose Dokploy à partir de la branche de recette et de compose.yaml. Vérifier le SHA exact. Ne pas utiliser main pour cette recette.
2. Préparer un domaine de staging privé HTTPS, une base et un bucket Contabo distincts, tenant ID, secrets Django/PostgreSQL, expéditeur Resend vérifié. Garder EPAYLINK_UAT_ENABLED=0, RECONCILE_UAT_ENABLED=0, SEND_NOTIFICATIONS_ENABLED=0, SITE_INDEXING_ENABLED=false, NEXT_PUBLIC_ANALYTICS_ENABLED=false.
3. Déployer selon deployment.md ; contrôler migrations, readiness, gateway privé, cookies, sessions, CSRF et sauvegardes. Créer le premier administrateur via terminal sécurisé.
4. Effectuer la recette stockage, SMTP et UAT avec données fictives et allowlist, activer chaque service seulement après vérification de sa configuration. Ne pas traiter de fonds réels.
5. Exécuter les 37 cas de recette-fonctionnelle.md, consigner anomalies et retests, signer le PV. Les tests automatisés ne remplacent pas la recette métier.
## Conditions avant production
Contrat ePayLink, bénéficiaires, reversements, KYC, frais et remboursements ; authentification staff renforcée, limites ingress et charge VPS, sauvegarde/restauration complète ; mentions légales, politique de conservation, assistance invités, identité visuelle et configuration Analytics. Aucun accès Dokploy, secret externe ou domaine n'a été configuré par cette livraison.
