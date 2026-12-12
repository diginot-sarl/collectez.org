# Cahier de recette fonctionnelle — V1.0 RC (préparation)
Statut : à exécuter sur une préproduction privée, sans encaissement réel. Les résultats CI sont des preuves techniques distinctes des validations métier et prestataires. Remplir le PV après chaque session, indiquer commit, navigateur, date, opérateur, preuves et anomalies. Données fictives uniquement. Ne jamais consigner de secret, PIN ou numéro de carte.
| ID | Module | Action | Résultat attendu | Résultat recette |
|---|---|---|---|---|
| PUB-01 | Accueil | Ouvrir sur ordinateur et mobile, ouvrir/fermer menu | Navigation lisible, aucun sous-titre décoratif ni débordement | À tester |
| PUB-02 | Catalogue | Rechercher, filtrer catégorie, trier, paginer | Résultats cohérents, seules cagnottes publiées | À tester |
| PUB-03 | Détail | Ouvrir galerie, partager URL, voir actualités | Galerie WebP, lien canonique, progression exacte, sans données privées | À tester |
| AUTH-01 | Inscription | Créer un compte, vérifier email Resend | Session active, publication interdite avant vérification | À tester |
| AUTH-02 | Connexion | Recharger, se déconnecter, réinitialiser mot de passe | Session persistante puis invalidée ; lien limité dans le temps | À tester |
| AUTH-03 | Profil | Modifier profil, avatar, mot de passe | Données privées, validation et session correctes | À tester |
| ORG-01 | Organisations | Créer une organisation, modifier logo | Profil et handle stables, données publiques limitées | À tester |
| ORG-02 | Invitations | Inviter, accepter, révoquer, tester rôle lecteur | Invitation à usage unique liée à email vérifié, droits respectés | À tester |
| CAM-01 | Brouillon | Créer avec titre, catégorie, objectif, devise | Brouillon privé, saisie validée | À tester |
| CAM-02 | Médias | Ajouter JPEG, PNG, WebP, remplacer et réordonner | Compression WebP, limite 12, fichiers invalides refusés | À tester |
| CAM-03 | Publication | Tenter sans numéro puis avec +243 valide | Refus puis publication, URL canonique et audit | À tester |
| CAM-04 | Édition | Modifier texte d'une cagnotte publiée | Titre/description modifiables, données financières verrouillées | À tester |
| CAM-05 | Clôture | Clôturer et supprimer un brouillon distinct | Clôture terminale, brouillon retiré, traces conservées | À tester |
| CAM-06 | Actualités | Ajouter, modifier, supprimer une actualité | Visibilité publique correcte, médias protégés avant publication | À tester |
| PAY-01 | Checkout | Ouvrir cagnotte hors allowlist | Aucun paiement ni création d'intention | À tester |
| PAY-02 | Checkout UAT | Autoriser une cagnotte test, saisir uniquement montant | Modale UAT, devise de cagnotte, aucun encaissement réel | À tester prestataire |
| PAY-03 | Idempotence | Double clic, reload, réseau interrompu | Une seule intention ouverte, pas de retry aveugle | À tester prestataire |
| PAY-04 | Webhook | Signature invalide, replay, succès, incohérence montant/devise | Rejet des incohérences, confirmation unique et isolée UAT | À tester prestataire |
| PAY-05 | Rapprochement | Annulation, expiration, confirmation tardive | Statut selon contrat vérifié, aucun déclassement d'un succès | À tester prestataire |
| DON-01 | Contributions | Utiliser fixture locale confirmée | Confirmation imprimable, code unique de dix chiffres, historique privé | À tester |
| DON-02 | Confidentialité | Masquer nom et montant puis les publier volontairement | Valeurs publiques selon préférence ; tri ne révèle pas montants masqués | À tester |
| DON-03 | Messages | Publier message, approuver/retirer | Visible seulement après modération, droits organisateur | À tester |
| ADM-01 | Administration | Connexion ordinaire puis staff limité | Refus 403 puis sections autorisées uniquement | À tester |
| ADM-02 | Utilisateurs | Suspendre/réactiver avec motif | Anciennes sessions invalidées, comptes staff protégés | À tester |
| ADM-03 | Cagnottes | Suspendre/rétablir et vérifier URL publique | Disparition et retour, aucune mutation de paiement, audit | À tester |
| ADM-04 | Catégories | Ajouter, modifier, désactiver | Slug stable, catégories actives dans formulaire | À tester |
| ADM-05 | Finances | Rechercher code exact, consulter, exporter CSV | Registre réel séparé UAT, export superuser, audit, pas d'édition du montant | À tester |
| SUP-01 | Assistance | Signaler, demander remboursement, ouvrir litige | Compte vérifié, contrôle propriété, dossier unique ouvert | À tester |
| SUP-02 | Traitement | Examiner et clôturer dossier | Réponse privée, audit, aucun remboursement financier automatique | À tester |
| NOT-01 | Notifications | Publier, modérer, traiter dossier, lire notification | Notification privée, déduplication, compteur cohérent | À tester |
| NOT-02 | Emails | Tester worker sur destinataire contrôlé | Envoi SMTP accepté, vérifier réception réelle et absence de doublon | À tester prestataire |
| PRIV-01 | Données | Export avec mauvais puis bon mot de passe | Refus puis JSON du titulaire uniquement | À tester |
| SEO-01 | SEO | Consulter robots, sitemap, métadonnées | Staging non indexable, URLs privées exclues | À tester |
| ANA-01 | Analytics | Refuser, accepter sur instance autorisée, retirer accord | Aucun appel sans accord ; contrôler trafic et absence de données métier | À tester prestataire |
| OPS-01 | Déploiement | Démarrer Compose, vérifier TLS, cookies, CSRF, ports | Gateway seule accessible, readiness DB/cache | À tester Dokploy |
| OPS-02 | Stockage | check_contabo_storage et test média privé | Tenant correct, lecture authentifiée, anonymat refusé, suppression vérifiée | À tester prestataire |
| OPS-03 | Sauvegarde | Dump et restauration sur instance isolée | Données restaurées et médias cohérents ; RPO/RTO mesurés | À tester |
| OPS-04 | Sécurité | Examiner audit, droits staff, charge, IP fiables | Aucun risque bloquant non traité ; MFA, limites et contrôle opérationnel | À tester |
## PV de recette
- Version/commit : à renseigner
- Instance / date / opérateur : à renseigner
- Cas réussis / échoués / bloqués / non exécutés : à renseigner
- Anomalies : ID, gravité, preuve expurgée, responsable, correction, retest
- Décision : acceptation, acceptation conditionnelle ou refus ; signature des responsables
Les cas non exécutés ne sont jamais comptés comme réussis. Le jalon RC n'autorise pas la production.
