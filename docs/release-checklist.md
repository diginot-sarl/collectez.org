# Checklist de décision — v1.0.0-rc.1
## État constaté
- CI Docker de la tranche 23 : réussie (48953610310).
- CI navigateur 48954295271 : trois parcours réussis, un échec sur locator catégorie. Correctif d'accessibilité publié dans la tranche 25 ; retest requis.
- Audit Python : 42 vulnérabilités signalées dans un paquet par pip-audit. L'identité du paquet et les correctifs doivent être examinés dans le rapport ; pas de dérogation automatique.
- Lock npm : artefact CI disponible, pas encore commité. Contraintes Python Linux présentes, pas de hashes.
## Avant tag RC
- [ ] CI sur le commit candidat : backend SQLite/PostgreSQL, build/typecheck, intégration, Compose, Chromium.
- [ ] Audits npm et Python examinés ; vulnérabilités bloquantes résolues, erreurs de collecte traitées ; décision documentée.
- [ ] Lock npm intégré et npm ci utilisé, dépendances Python contraintes et vérifiées.
- [ ] Cahier de recette et guides disponibles ; résultats et anomalies documentés.
- [ ] Tag créé uniquement sur commit validé, pas sur une branche en cours de correction.
## Avant recette externe / ouverture
- [ ] Préproduction Dokploy privée et HTTPS, secrets séparés, sauvegarde et restauration testées.
- [ ] Contabo bucket privé et tenant ID, Resend DNS et livraison, ePayLink UAT et scénarios de rapprochement vérifiés.
- [ ] MFA staff, rate limiting ingress, vérification des IP fiables, test de charge et contrôle des logs.
- [ ] Contrat ePayLink multi-bénéficiaires, frais, reversements, KYC et remboursements validés avant tout encaissement.
- [ ] Identité visuelle, mentions légales, contact, conservation et assistance invités validés. Analytics et indexation désactivés par défaut.
Aucune clé externe, aucun domaine et aucun VPS ne sont configurés par cette livraison. Aucun tag RC ne sera créé tant que les critères techniques bloquants ne sont pas satisfaits. La recette n'est pas la mise en production.
