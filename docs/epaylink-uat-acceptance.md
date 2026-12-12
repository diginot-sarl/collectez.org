# Cahier de recette ePayLink UAT — v0.6.0
Statut : non exécuté sur le prestataire. Les tests CI utilisent des réponses simulées. Ne jamais utiliser des comptes ou fonds réels.
## Prérequis
- Instance de préproduction HTTPS, clés UAT, webhook accessible au prestataire, frame origins autorisées, campagne sandbox dédiée et numéro de réception de test autorisé.
- Configuration Resend et Contabo indépendante. EPAYLINK_UAT_ENABLED=1 et EPAYLINK_UAT_CAMPAIGN_SLUGS renseigné uniquement en préproduction de test. EPAYLINK_UAT_TERMINAL_STATES_VERIFIED=0 initialement.
- Confirmer la structure exacte GET intent (id, external_reference, amount, currency, status, transaction_id, payment_id), en-têtes webhook, encodage HMAC, statut et finalité de failed/cancelled/expired, et comportement de cancel. Si divergence, adapter le mapping avant activation du flag. Ne pas déduire un échec de l'expiration locale.
## Scénarios
| ID | Action | Attendu | État |
|---|---|---|---|
| UAT-01 | Visiteur anonyme, montant USD puis CDF sur campagne adaptée | Modale UAT, montant/devise corrects | À tester |
| UAT-02 | Compte connecté | Association privée au compte | À tester |
| UAT-03 | Paiement de test réussi | Webhook authentifié, succeeded, montant public inchangé | À tester |
| UAT-04 | Callback succès sans webhook | Attente puis rapprochement GET signé si preuve complète | À tester |
| UAT-05 | Rejeu webhook / double clic / onglets simultanés | Une réservation et une confirmation | À tester |
| UAT-06 | Échec prestataire, annulation utilisateur | État non terminal tant que sémantique non validée | À tester |
| UAT-07 | Annulation via API | GET pending, POST cancel, GET final ; aucune relance automatique | À tester |
| UAT-08 | Expiration réelle | GET terminal vérifié ; nouvelle tentative seulement après activation validée | À tester |
| UAT-09 | Coupure réseau avant/après lancement | Reprise de même clé ou rapprochement, jamais double création automatique | À tester |
| UAT-10 | Réservation sans ID prestataire | Identifier dans portail UAT puis commande avec référence et ID ; preuve GET concordante | À tester |
| UAT-11 | Webhook tardif, réponse GET contradictoire | Pas de rétrogradation d'un succès, investigation | À tester |
| UAT-12 | SDK desktop/mobile et iframe | Checkout accessible, callbacks et statut serveur corrects | À tester |
| UAT-13 | Campagne fermée ou non autorisée | Pas de nouvel intent ni lancement | À tester |
| UAT-14 | Contrat bénéficiaire, frais, KYC, reversement | Validation écrite prestataire ; aucun routage déduit du numéro local | À confirmer |
## Exploitation
python manage.py reconcile_payment_intents --limit 20
python manage.py reconcile_payment_intents --reference UUID --provider-id ID
Consulter les registres lecture seule de Django Admin. Le traitement périodique nécessite un ordonnanceur externe explicitement configuré ; aucun cron actif. Les remboursements et reversements réels ne sont pas implémentés. Un succès UAT n'est jamais une recette réelle. Avant production, revue des droits, contraintes de concurrence, conservation des données, politique de remboursement et contrat multi-bénéficiaires obligatoires.
