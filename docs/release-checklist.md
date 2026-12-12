# Checklist de décision — v1.0.0-rc.1
## État constaté
- CI Docker de la tranche 23 : réussie (48953610310).
- CI 48954694850 : tous les jobs réussis, y compris les quatre parcours Chromium ; les audits étaient alors consultatifs. Nouvelle validation requise après mises à jour.
- Audit 48954694850 : Pillow 12.3.0, 42 signalements (correctif indiqué 13.0.0) ; npm, 4 signalements élevés dans la chaîne Firebase/Firestore/gRPC (correctif indiqué Firebase 13.5.0). Mises à jour appliquées selon ces rapports ; audit désormais bloquant, retest requis.
- Lock npm v3 récupéré intégralement depuis le job audit 48955070385 après mise à jour, comparé au manifeste et intégré. npm ci obligatoire en CI et Docker. Contraintes Python Linux présentes, pas de hashes.
- Audit de la CI 48955070385 : aucun signalement Python ni npm de production ; nouvelle vérification sur le commit verrouillé requise.
## Avant tag RC
Validation technique du commit candidat 075eaae confirmée (48955242780, six jobs réussis). Branche release/v1.0.0-rc.1 créée au SHA exact. Tag non encore publié ; action manuelle documentée dans release-v1.0.0-rc.1.md.
- [x] CI sur le commit candidat : backend SQLite/PostgreSQL, build/typecheck, intégration, Compose, Chromium.
- [x] Audits npm et Python examinés ; vulnérabilités bloquantes résolues, erreurs de collecte traitées ; décision documentée.
- [x] Lock npm intégré et npm ci utilisé, dépendances Python contraintes et vérifiées.
- [x] Cahier de recette et guides disponibles ; résultats techniques et anomalies documentés.
- [ ] Tag créé uniquement sur commit validé, pas sur une branche en cours de correction.
## Avant recette externe / ouverture
- [ ] Préproduction Dokploy privée et HTTPS, secrets séparés, sauvegarde et restauration testées.
- [ ] Contabo bucket privé et tenant ID, Resend DNS et livraison, ePayLink UAT et scénarios de rapprochement vérifiés.
- [ ] MFA staff, rate limiting ingress, vérification des IP fiables, test de charge sur préproduction et contrôle des logs.
- [ ] Contrat ePayLink multi-bénéficiaires, frais, reversements, KYC et remboursements validés avant tout encaissement.
- [ ] Identité visuelle, mentions légales, contact, conservation et assistance invités validés. Analytics et indexation désactivés par défaut.
Aucune clé externe, aucun domaine et aucun VPS ne sont configurés par cette livraison. Les critères techniques de la CI sont satisfaits ; publier le tag uniquement via le workflow manuel ou la CLI Git sur le SHA validé. La recette n'est pas la mise en production.

Contrôles supplémentaires préparés : charge légère locale (60 GET, concurrence 5, latences p95) et restauration PostgreSQL dans une base CI distincte. Exécution à vérifier. Ces contrôles ne valent pas recette de charge ni restauration complète sur Dokploy.
