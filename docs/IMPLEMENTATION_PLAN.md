# Collectez.org — Plan final d'implémentation V1

Date de référence : 11 décembre 2026.
Dépôt : https://github.com/diginot-sarl/collectez.org — branche main.
Socle de référence : 935a3c90360c1768a415ac97c13788ec467874d7.

## Objectif et périmètre

Plateforme de crowdfunding pour la RDC, en français. Don sans compte, paiement par Checkout Modale ePayLink (mode A) avec saisie du montant seul. Publication réservée à un utilisateur authentifié disposant d'un numéro de réception congolais. Organisations administrées par des utilisateurs invités et dotés de rôles. Next.js, TypeScript, shadcn/ui, Tailwind CSS, Mage Icons ; Django/DRF et PostgreSQL (choix backend proposé et déjà amorcé, à confirmer). Firebase Analytics côté navigateur. Design system dérivé de principe_crowdfunding.webp.
USD/CDF documentés par ePayLink ; rôles, disponibilité effective par compte marchand et modalités de reversement à valider. Toutes les images raster publiques téléversées doivent être compressées et converties en WebP côté serveur. Référence fonctionnelle complémentaire : https://www.cotizup.com/@asso-villages-afrique/offrons-200-fauteuils-roulants-aux-personnes-pauvres-des-villages-les-plus-recules-du-bangladesh (galerie, actualités, contributions, partage ; pas de copie de sa charte). Pas de paiement récurrent, portefeuille interne, application mobile native ou extension internationale dans la V1 sans décision explicite.

## Règles de suivi

- [ ] = à faire ; [x] = code ou document effectivement présent, pas nécessairement testé.
- Statut de chaque lot : à faire / en cours / à valider / bloqué / terminé.
- Terminé signifie : critères d'acceptation satisfaits, tests exécutés avec succès, intégration vérifiée, documentation mise à jour et commit identifié.
- Une tâche possède un identifiant stable Lxx.yy. Mettre à jour ce fichier à chaque livraison, avec le commit, les tests réellement lancés et les blocages.
- Préserver l'historique Git ; pas de force push. Utiliser des branches de travail et PR pour changements risqués ; main doit rester déployable dès que la baseline est validée.
- Ne pas compter les tâches écrites comme validées. Les numéros de versions ci-dessous sont des jalons proposés, non des tags publiés.

## L01 — Socle technique et qualité — v0.1.0 — En cours
- [x] L01.01 Initialiser le dépôt, README et .gitignore.
- [x] L01.02 Créer le socle Django/DRF et Next.js.
- [ ] L01.03 Confirmer Django/PostgreSQL, versions compatibles et stratégie de déploiement.
- [ ] L01.04 Installer et verrouiller les dépendances ; générer les migrations initiales ; préparer les données de référence.
- [ ] L01.05 Configurer les environnements local, staging et production, secrets et connexion API sécurisée (session/CSRF ou autre stratégie validée).
- [x] L01.06 Exécuter les tests existants, corriger les erreurs, lancer build/typecheck et démarrage réel.
- [x] L01.07 Ajouter CI GitHub Actions : tests backend PostgreSQL, vérification migrations, frontend typecheck/build, contrôle des dépendances.
- [x] L01.08 Documenter installation, variables d'environnement, commandes, conventions.
Critère : installation reproductible depuis clone vierge ; CI verte, API health et pages accessibles.

## L02 — Design system et espace public — v0.2.0 — En cours (après L01)
- [x] L02.01 Tokens lime, vert foncé, blanc, noir, surfaces neutres ; première documentation.
- [x] L02.02 Première version accueil, liste et détail des cagnottes, header/footer.
- [ ] L02.03 Finaliser typographie, photographie du hero et illustrations sous licence, logo et favicon.
- [ ] L02.04 Composants shadcn/ui réutilisables : boutons, champs, cartes, dialogue, drawer, tabs, toasts, états vides/chargement/erreur ; Mage Icons exclusivement.
- [ ] L02.05 Accueil : hero, fonctionnement, cagnottes mises en avant selon règles réelles, FAQ, appels à l'action ; aucun chiffre fictif.
- [ ] L02.06 Catalogue : recherche, filtres catégories, tri, pagination ; détails : organisateur, description, objectif, collecte, partage, contributions/messages publics.
- [ ] L02.07 Pages 404 et erreur, responsive, navigation clavier, contraste, SEO de base.
- [ ] L02.08 Détail façon CotizUp : galerie avec visionneuse, organisateur et lien public, date, objectif/collecté/restant, pourcentage, nombre réel de contributions, bouton Contribuer visible, partage, sections description/actualités/contributions. Desktop deux colonnes et CTA mobile fixe proposés ; aucun compteur fictif ni badge sans contrôle.
- [ ] L02.09 Profil public organisation : nom, logo, présentation, lien de partage et cagnottes publiées ; proposer /@handle/slug avec redirection canonique depuis /campaigns/slug, conserver les liens existants.
- [x] L02.10 Première implémentation catalogue : recherche, catégories actives, tri par date/participants, pagination, états vides ; détail enrichi (date, organisateur, progression, restant, nombre de participants, partage). Validation CI de cette tranche attendue ; galerie, profil public, actualités et CTA réel restent ouverts.
Critère : pages publiques fonctionnelles sur mobile et desktop, données réelles ou états vides honnêtes, cohérence avec la référence graphique.

## L03 — Authentification et espace utilisateur — v0.3.0 — En cours (L01)
- [x] L03.01 Inscription email/mot de passe, validation et unicité, connexion/déconnexion, persistance de session.
- [ ] L03.02 Vérification email et récupération/réinitialisation de mot de passe, jetons expirants, limitations anti-abus.
- [ ] L03.03 Pages login, signup, mot de passe oublié et réinitialisation.
- [ ] L03.04 Mon compte, édition profil et numéro, changement de mot de passe.
- [ ] L03.05 Navigation et routes protégées, liste de mes cagnottes et historique de mes contributions liées au compte ; ne pas rattacher automatiquement des dons invités par simple correspondance email.
- [ ] L03.06 Tests sécurité sessions/CSRF et accès intercomptes.
Critère : inscription puis connexion, rechargement sans perte de session, modification du profil, accès non autorisés refusés.

## L04 — Organisations et rôles — v0.4.0 — En cours (L03)
- [x] L04.01 Modèles Organization, OrganizationMembership et OrganizationInvitation présents.
- [x] L04.02 Création d'organisation et adhésion propriétaire atomiques, profil et édition organisation.
- [x] L04.03 Liste de mes organisations, changement de contexte personnel/organisation.
- [x] L04.04 Invitations email à usage unique et durée limitée, acceptation par utilisateur authentifié dont email vérifié correspond.
- [x] L04.05 Gestion des membres, rôles, révocation et protection du propriétaire ; transfert non implémenté.
- [ ] L04.06 Contrôles objet par objet et matrice de permissions côté serveur ; propriétaire/admin/gestionnaire/lecteur proposés.
Critère : deux membres de rôles différents ne peuvent accéder qu'aux données et actions autorisées ; un membre révoqué perd l'accès.

## L05 — Cycle de vie des cagnottes — v0.5.0 — En cours (L03–L04)
- [x] L05.01 Modèles Campaign/CampaignType et service initial de publication.
- [ ] L05.02 Catégories administrables et données initiales.
- [ ] L05.03 Création de brouillon personnel ou organisation : titre, description, catégorie, objectif, devise autorisée, image, numéro de réception.
- [ ] L05.04 Pipeline média sécurisé Pillow : validation réelle du format, orientation EXIF, redimensionnement sans agrandissement, compression, conversion WebP, suppression métadonnées, stockage et suppression. Voir docs/media-and-epaylink.md.
- [ ] L05.05 Aperçu, édition, publication authentifiée, URL unique, contrôle du numéro +243 côté serveur et règles de contrôle du bénéficiaire.
- [ ] L05.06 Registre des cagnottes personnelles/organisation, clôture et partage ; règles de modification après premier paiement.
- [ ] L05.07 Validation de la destination de réception et permissions sur les modifications sensibles ; historique d'audit.
- [ ] L05.08 Galerie CampaignMedia : couverture, photos complémentaires, ordre, légende, remplacement/suppression autorisés, aperçu.
- [ ] L05.09 Variantes WebP et tests du pipeline pour photos, avatars et logos ; Next Image responsive/lazy-loading hors hero ; objectif de poids et tests visuels.
Critère : création → brouillon → publication → consultation publique → clôture ; aucune publication sans droit et numéro valide ; cagnotte clôturée non payable.

## L06 — Contribution et ePayLink Checkout Modale — v0.6.0 — En cours, dépendance externe (L05)
- [x] L06.01 Modèles Contributor/Payment et agrégation initiale des paiements confirmés.
- [ ] L06.02 Contrat mode A v1.1 reçu (prérequis, référence et modale) : valider credentials UAT, origines frame, minimums, frais, destination et modalités de reversement ; voir documentation technique consolidée.
- [ ] L06.03 Définir le flux financier : paiement direct ou collecte puis reversement selon contrat, responsabilités et contrôle bénéficiaire. Pas de portefeuille interne par défaut.
- [ ] L06.04 Page paiement avec montant uniquement ; don invité ou authentifié ; montant/devise/campagne validés côté serveur.
- [ ] L06.05 Créer transaction pending et PaymentIntent par POST signé HMAC sur body brut ; référence unique ; stocker id prestataire ; valider checkout_url HTTPS de l’environnement ; charger epaylink.js et ouvrir ePayLink.open({ checkoutUrl, onSuccess, onCancel, onError }) (objet unique). Secrets serveur. Ne jamais réutiliser un intent échoué/annulé/expiré.
- [ ] L06.06 Webhook HTTPS, signature HMAC sur octets bruts et timestamp ±5 min, comparaison constante ; vérifier external_reference, payment_intent_id, transaction_id, montant, devise et destination si disponible ; traitement idempotent atomique. GET statut signé pour rapprochement ; pas de confirmation à partir du JS.
- [ ] L06.07 États UI : attente, succès confirmé, échec, annulation ; callbacks modale UX seulement, interrogation backend bornée, retry avec nouvel intent après échec/annulation ; aucune réussite basée sur le navigateur.
- [ ] L06.08 Historique, rapprochement avec prestataire, gestion des échecs/expirations/remboursements selon contrat, montant collecté cohérent et aucune double comptabilisation.
- [ ] L06.09 Tester UAT : iframe/CSP sur origines autorisées, invité, connecté, webhook répété/falsifié/expiré, montant erroné, interruption, concurrence, échec, fermeture de campagne, mobile.
- [ ] L06.10 Stocker destination de réception validée et figée par transaction ; ne jamais supposer que mobile_money_receiver_phone est surchargeable par PaymentIntent. Si pas de mécanisme contractuel multi-bénéficiaires, bloquer encaissement réel.
Critère : scénario sandbox complet, aucune collecte affichée avant confirmation fiable ; validation financière et contractuelle avant activation réelle.

## L07 — Contributions, messages, partage — v0.7.0 — À faire (L06)
- [ ] L07.01 Afficher liste des contributions confirmées selon choix d'anonymat, nombre de contributeurs et progression.
- [ ] L07.02 Définir règle de visibilité et messages de soutien, saisie optionnelle hors écran de paiement minimal, modération.
- [ ] L07.03 Partage WhatsApp, copie du lien, partage natif si disponible ; aperçu Open Graph.
- [ ] L07.04 Historique de contribution et reçu/confirmation selon données réellement accessibles, sans promesse de reçu fiscal.
- [ ] L07.05 Actualités de cagnotte (CampaignUpdate) : texte, date, auteur autorisé, photos WebP, lien vidéo externe optionnel, modification/modération, liste publique chronologique.
- [ ] L07.06 Tri des contributions (récentes, anciennes, montants si publics, avec messages), pagination ; anonymat nom/montant séparé si données disponibles. Pour un invité sans données, affichage anonyme par défaut.
Critère : aucune donnée privée exposée, messages et partage fonctionnels, agrégats exacts.

## L08 — Notifications et administration — v0.8.0 — À faire (L04–L07)
- [ ] L08.01 Notifications internes et statut lu/non lu.
- [ ] L08.02 Emails transactionnels via Resend SMTP : invitations, sécurité du compte, publication, confirmations selon règles de disponibilité.
- [ ] L08.03 Espace administration distinct : comptes, organisations, catégories, campagnes, paiements et messages.
- [ ] L08.04 Recherche, filtres, pagination, modération/signalements, suspension et justification, accès restreint aux données sensibles.
- [ ] L08.05 Journal d'actions sensibles et audit des transactions ; export financier autorisé et traçable.
Critère : administrateur habilité peut traiter une campagne signalée et contrôler une transaction sans pouvoir fabriquer une confirmation de paiement.

## L09 — Analytics, conformité et SEO — v0.9.0 — En cours (transversal)
- [x] L09.01 Initialisation client Firebase Analytics conditionnelle ; configuration publique prévue, désactivée par défaut.
- [ ] L09.02 Configuration du projet Firebase et événements contrôlés : accueil, catalogue, détail, clic création, publication, début et résultat de paiement vérifié.
- [ ] L09.03 Tester collecte DebugView, éviter PII, URL à jeton et double comptage ; gérer obligations de consentement et information.
- [ ] L09.04 Pages conditions d'utilisation, politique de confidentialité, contact/support, règles de campagnes et remboursements conformes au contrat.
- [ ] L09.05 Confirmer règles RDC applicables, KYC/contrôle bénéficiaire, traitement de données, fraude et responsabilités financières avec interlocuteurs compétents.
- [ ] L09.06 SEO public : metadata, sitemap, robots, canonical, partage ; noindex espaces privés et pages de paiement.
Critère : événements vérifiés et documents/règles validés avant production.

## L10 — Recette, sécurité et performance — v1.0.0-rc.1 — À faire (L01–L09)
- [ ] L10.01 Tests unitaires, API, intégration PostgreSQL et E2E (visiteur, utilisateur, rôles et administrateur).
- [ ] L10.02 Vérifications OWASP : permissions objet, XSS, CSRF, injections, fichiers, brute force, limitation requêtes, secrets et journaux.
- [ ] L10.03 Paiements : idempotence, concurrence, rapprochement, remboursement, erreur du prestataire ; tests de non-régression.
- [ ] L10.04 Accessibilité, responsive (360/768/1440 px), navigateurs, réseaux mobiles lents ; optimisation images et requêtes.
- [ ] L10.05 Corriger anomalies bloquantes et critiques ; établir PV de recette et liste des anomalies restantes.
Critère : tests et builds verts, aucun défaut critique ouvert, validation fonctionnelle et sécurité.

## L11 — Préproduction et mise en production — v1.0.0 — À faire (L10)
- [ ] L11.01 Docker, reverse proxy, HTTPS, domaine collectez.org, base PostgreSQL, stockage médias, SMTP et secrets.
- [ ] L11.02 Migrations staging, sauvegardes et test de restauration, logs et alertes, healthchecks, supervision, rollback.
- [ ] L11.03 Recette utilisateur de bout en bout en staging et vérification des paiements sandbox.
- [ ] L11.04 Validation ePaie/KYC/versement, activation des credentials production en dehors du dépôt public.
- [ ] L11.05 Déploiement contrôlé et transaction réelle de faible montant autorisée, vérification du rapprochement et du bénéficiaire.
- [ ] L11.06 Tag v1.0.0, release notes, documentation opérationnelle et transfert.
Critère : production validée, sauvegarde/restauration éprouvées, paiement et versement contrôlés, possibilité de rollback.

## L12 — Stabilisation post-lancement — v1.0.x — À faire (L11)
- [ ] L12.01 Suivre erreurs, disponibilité, paiements en attente et alertes de fraude.
- [ ] L12.02 Corriger anomalies et publier correctifs avec tests.
- [ ] L12.03 Analyser tunnel de conversion via analytics sans données personnelles.
- [ ] L12.04 Prioriser V1.1 selon retours, sans élargir la V1 implicitement.
Critère : incidents suivis, transactions rapprochées et backlog post-lancement priorisé.

## Règles transversales retenues
- Le frontend reprend la charte lime/blanc/noir de principe_crowdfunding.webp sur toutes les pages ; la référence CotizUp est fonctionnelle uniquement.
- Galerie et actualités de cagnotte : proposer CampaignMedia et CampaignUpdate comme nouveaux modèles. Le suivi d'organisations, likes et dons récurrents ne font pas partie du périmètre V1 sans validation.
- Images : WebP côté serveur obligatoire pour photos et images raster des utilisateurs/organisations/cagnottes/actualités ; pas de dépendance à la seule optimisation du navigateur.
- Étudier l'intégration financière en parallèle du socle, sans déclencher de paiement réel avant validation de la destination.
- Lire docs/media-and-epaylink.md pour les critères techniques spécifiques.

## Tranche L01-A — socle exécutable (en attente de vérification)
- Migration initiale versionnée, rédigée à partir des modèles présents ; doit passer makemigrations --check et migrate sur SQLite et PostgreSQL.
- Configuration hôtes, origines CSRF et proxy de confiance préparée. Rewrite API publique Next.js ; auth/CSRF E2E encore à valider au lot 03.
- Tests de non-régression supplémentaires : santé, invisibilité des brouillons/clôtures, cohérence des devises.
- Workflow CI prévu : SQLite, PostgreSQL, contrôle des migrations, build et typecheck ; documentation de démarrage local.
- Installation et exécution locale bloquées par absence de résolution réseau dans le runtime. Ne pas cocher la validation tant que les résultats CI ne sont pas disponibles. Lockfiles à produire.

## Tranche L02/L05 — Galerie et WebP
- CI du catalogue d095496 : réussie (run 48853084141).
- Pipeline Pillow : décodage des formats autorisés, limites, orientation EXIF, suppression métadonnées, transparence, WebP et variantes 320/640/1280/1600 sans agrandissement. Objectifs de poids indicatifs.
- CampaignMedia et API de gestion avec autorisation serveur, 12 photos max, ajout/suppression limité au brouillon dans cette tranche ; fichiers privés servis par endpoint contrôlé ; la première photo sert de couverture. Visionneuse accessible et srcset natif, sans double recompression.
- L05.04/L05.08/L05.09 restent ouverts : CI nouvelle à vérifier, interface de téléversement, réorganisation/remplacement, avatars/logos/actualités, S3, nettoyage des médias orphelins et mesure visuelle à finaliser.
- Le stockage est local par défaut ; ne pas exposer MEDIA_ROOT directement, y compris en production.
- Aucun paiement activé.

## Tranche L02 — Navigation et accueil
- Correction des tests de téléchargement streaming : consommation du flux via streaming_content au lieu de response.close() direct (fermeture de connexion PostgreSQL dans run 48856293722). Vérification du contenu WebP et cache privé ajoutées. CI de correction à vérifier.
- Accueil : sections et rythme repris de la référence principale, nombre réel de cagnottes publiées (pas de chiffre fictif), FAQ et étapes factorisées.
- Navigation responsive (menu mobile, page active, accessibilité), footer noir, composants Brand, FaqList, HowItWorksSteps, taille icon du Button, pages /about, /how-it-works, /faq, 404 et chargement.
- La photo définitive du hero, le logo final, la typographie, les illustrations et la validation visuelle restent ouverts. Dégradé temporaire, aucune photo de la référence copiée. Pas de lien vers un parcours de création non implémenté ; CTA de création à connecter avec L03/L05.
- Page Contact et composants shadcn/ui complémentaires restent à faire. Paiements non activés.

## Tranche L03-A — sessions et profil
- Run 48857014576 (9537e54) : CI réussie, correctif WebP/PostgreSQL et interface publique validés techniquement.
- Inscription normalisée, validation mot de passe Django, login/logout, session cookie HttpOnly/SameSite Lax, CSRF y compris requêtes anonymes, profil et changement de mot de passe ; pages /login, /signup, /my-account. CI réussie (run 48858127559, commit 6901a9e).
- 8 tests backend ajoutés et smoke-test réel via proxy Next.js (cookie et CSRF).
- Vérification email, réinitialisation, email transactionnel, historique utilisateur et contrôles anti-abus distribués restent ouverts. Ne pas autoriser de paiement réel ou considérer la publication prête pour la production avant contrôles bénéficiaire/email et validation financière.
- Limites anti-abus locales par adresse de connexion : cache partagé et limitation au reverse proxy nécessaires en production.

## Tranche L03-B — Resend et sécurité email
- Décision utilisateur : Resend via SMTP natif Django (smtp.resend.com:465, SSL, utilisateur resend, clé exclusivement serveur). Documentation : https://resend.com/docs/send-with-smtp.
- Vérification email (24 h, état lié au compte, confirmation POST avec session du compte), renvoi, réinitialisation mot de passe (1 h, jeton Django invalidé après changement), liens dans fragments, emails HTML et texte, pages dédiées. Réponse générique de récupération ; limite de demandes locale.
- 8 nouveaux tests écrits. CI à vérifier. Mode console en local, backend de test Django en mémoire. En production : clé Resend et domaine expéditeur vérifié requis ; aucun envoi réel testé.
- L03.02 et L03.03 : code initial présent, validation et limitation distribuée encore ouvertes. Historique et avatar restent ouverts. L04 : invitations via même service.
- Désactiver suivi des clics/ouvertures sur emails de sécurité côté Resend, valider DNS et délivrabilité. Les liens de vérification nécessitent la session du compte ; connexion dans un autre onglet possible.

## Tranche L03-C — Avatar et historiques privés
- Avatar : upload/remplacement/suppression, pipeline WebP partagé, variante de côté maximal 512 px sans agrandissement, cible indicative 60 Kio, stockage privé et accès limité à la session propriétaire.
- Historique personnel paginé (20 par page) : cagnottes personnelles uniquement, contributions rattachées explicitement au compte (y compris en attente/échouées, statut affiché). Aucun rattachement automatique des dons invités. API protégée, aucune référence prestataire exposée.
- Interface Mon compte : photo, états vides et historiques. 7 tests backend écrits ; CI à vérifier.
- L03.05 : code initial des historiques présent ; la gestion des cagnottes et l'espace organisation dépendent de L04/L05. Le stockage S3 et les protections anti-abus distribuées restent ouverts. SMTP réel toujours non testé.

## Tranche L04-A — Organisations
- CI L03-C réussie : 44 tests SQLite/PostgreSQL, build et intégration (48859486944).
- Création avec email vérifié, propriétaire automatique et transaction atomique ; identifiant public unique et stable, profil public /o/[handle] (URL provisoire, @handle affiché), logo WebP 512 px cible 80 Kio. Organisation historique sans handle conservée ; stratégie de migration à compléter si nécessaire.
- Espace Mes organisations paginé, ouverture d'un contexte organisationnel, modification du profil, gestion des rôles et retrait de membres existants. Owner immuable pour cette tranche ; admin ne peut gérer que editor/viewer. Les emails sont visibles uniquement par managers ou le membre concerné.
- Profil public avec cagnottes publiées uniquement ; pas de données privées. 9 nouveaux tests écrits, CI à vérifier.
- Invitations Resend, acceptation, transfert éventuel de propriété, gestion des cagnottes et statistiques de collecte restent ouverts. L'URL /@handle/slug reste à étudier sans casser les liens existants.

## Tranche L04-B — Invitations
- CI L04-A réussie (48860343252), 53 tests backend, build et intégration.
- Invitations Resend SMTP : jeton aléatoire haché, durée 7 jours, confirmation POST par compte vérifié correspondant, révocation et renouvellement, contrôle des rôles et de l'émetteur actif.
- Interface paginée et route /accept-invitation. États en attente, acceptée, expirée, révoquée ; erreur SMTP distincte du statut d'invitation. Renvoi après 60 secondes. Les changements de rôle et retraits invalident les invitations de l'émetteur. Aucun changement de rôle implicite.
- 10 tests backend ajoutés ; CI à vérifier. Transfert de propriété, audit, SMTP réel, rate limiting distribué et tests navigateur ouverts.

## Tranche L05-A — Création et publication
- CI invitations L04-B réussie (48873112329).
- Création personnelle/organisation, email vérifié, catégorie active, devise USD/CDF, objectif décimal, numéro +243 obligatoire à la publication. Slug stable unique. Brouillon privé, édition, galerie (ajout/suppression/ordre), aperçu, publication et clôture. Registre organisation paginé, liens personnels et CTA.
- Verrou organisation avant cagnotte pour les mutations de campagne/galerie. Pas de changement de propriétaire ou statut par saisie libre. Aucune donnée de réception publique. Publication distincte de l'activation financière ; aucun paiement réel.
- Commande idempotente seed_campaign_types à exécuter après migrations ; catégories administrables à compléter. 10 tests backend écrits, CI à vérifier.
- Édition après publication, audit, validation du bénéficiaire, remplacement atomique des images, stockage S3, statistiques et URL /@handle/slug restent ouverts.

- Correctif : limite JSON spécifique à la création/édition (128 Kio), positions temporaires galerie compatibles smallint PostgreSQL. Description longue testée.

## Tranche L05-B — Édition encadrée, audit et statistiques
- CI L05-A réussie (48920692448), 73 tests backend, build et intégration.
- Publication : titre et description modifiables via endpoint dédié ; objectif, devise, catégorie, bénéficiaire et galerie verrouillés. Slug inchangé ; clôture définitive et non publique comme précédemment. Aucun encaissement activé.
- Journal des opérations de création, édition, publication, clôture, ajout/suppression/ordre galerie. Audit en transaction, sans valeurs privées ; lecture paginée par éditeurs autorisés. Historique antérieur non reconstitué.
- Statistiques par devise et statut de transaction, distinctes du solde ou du reversement ; excluent les incohérences de devise. Registres et tableau de bord organisation enrichis.
- Catégories administrables dans Django Admin (permissions natives). 7 nouveaux tests ; CI à vérifier.
- Vérification du bénéficiaire ePayLink, transfert de propriété, remplacement atomique des photos, URL @handle, audit transverse et stockage S3 restent ouverts.

## Tranche L05-C/L11 — Contabo Object Storage
- CI L05-B réussie (48921198812), 80 tests backend, build et intégration.
- Décision utilisateur : Contabo Object Storage pour S3. Variables dédiées dont CONTABO_S3_TENANT_ID obligatoire ; backend privé django-storages/boto3, signature v4 et path-style. Développement/CI local, production Contabo par défaut. Les endpoints Django continuent de contrôler les accès aux médias.
- 5 tests de configuration écrits et commande de diagnostic live volontaire (écriture/lecture, refus anonyme URL qualifiée, suppression). CI à vérifier ; credentials et bucket réels absents, aucun accès live.
- Migration des objets locaux, politiques de bucket, tenant/région exacts et recette réelle à réaliser avant déploiement. Prochaine priorité ePayLink UAT.

## Tranche L06-A — Client ePayLink UAT
- Client isolé, configuration opt-in UAT, production bloquée, signature HMAC-SHA256 du corps exact, GET corps vide, validation signature et fenêtre de 5 minutes, vérification du checkout UAT et des champs de réponse. Pas de redirection HTTP ni de retry automatique.
- 7 tests unitaires avec transport simulé. Aucun appel réel ni route d'encaissement exposée. Annulation/consultation préparées, statuts et réponses à confirmer UAT. Le contrat bénéficiaire, idempotence locale, webhook, UI modale et rapprochement restent ouverts.
- Contabo : commit 2e14d42, CI lancée (48921833088), recette réelle non exécutée.

## Tranche 13 — L06-B : persistance et idempotence UAT
- CI fc081bc réussie (48921988172), 92 tests précédents.
- PaymentIntent UAT isolé de Payment/Contributor, réservation atomique avant appel distant, clé UUID unique, portée compte/session, une tentative ouverte par campagne et portée, instantané montant/devise/destination envisagée. Rejeu local sans nouvel appel, état incertain bloquant. Activation UAT explicite avec allowlist de campagnes ; production interdite.
- API bootstrap/POST checkout et GET statut local, session et CSRF, URL UAT uniquement si campagne encore ouverte ; aucune confirmation financière. 12 tests écrits, CI à vérifier.
- Webhook, rapprochement, états terminaux, SDK et recette réelle restent ouverts. Le numéro de réception n'est pas envoyé et ne valide pas le bénéficiaire. Documentation docs/payment-intents.md.

## Tranche 14 — L06-C : Checkout Modale et webhook UAT
- CI tranche 13 réussie (48922850155), 104 tests backend.
- Webhook POST /api/v1/webhooks/epaylink/ : clé, HMAC du corps brut, fenêtre temporelle, taille, références, montant/devise, verrou DB, IDs transaction/paiement uniques, empreinte d'événement. Succès UAT uniquement, aucun Payment réel. Les observations non-success ne libèrent pas l'intent.
- 9 nouveaux tests écrits ; CI à vérifier. Contrat basé sur spécification interne tirée des PDF v1.1. Headers, types d'identifiants et comportements à confirmer avec UAT réel.

- Page /payment/[slug], montant seul, SDK UAT chargé sur demande, reprise des intentions ouvertes, clé conservée dans sessionStorage, polling local borné et rafraîchissement manuel. Navigation document vers paiement, Analytics exclu à l'entrée, frame-src UAT et no-referrer. Aucun callback ne confirme un paiement.
- Prochaine étape : rapprochement, annulation, expiration, tests réels UAT et recette navigateur. CI frontend à vérifier.

- Protection du lancement : endpoint POST /payment-intents/{reference}/launch/ à usage unique, READY -> UNCERTAIN, URL effacée et non retournée par bootstrap/statut/création. Deux tests supplémentaires écrits (11 au total pour tranche 14). Le rapprochement débloquera les tentatives non payées après contrôle prestataire.

## Tranche 15 — L06-D : rapprochement UAT
- CI tranche 14 réussie (48923746487), 115 tests.
- Vérification GET signée, rapprochement manuel par compte/session ou commande opérateur, annulation unique et vérification ultérieure, registre Django Admin lecture seule, historique technique. Cooldown 30 s et aucun retry automatique. Nouvelle tentative uniquement après état terminal vérifié. Statuts terminaux candidats derrière flag désactivé jusqu'à validation UAT ; remboursement non implémenté.
- Commande bornée pour ordonnanceur externe, récupération d'identifiant par référence avec preuve GET. Aucun job planifié, aucun appel réel. 13 tests supplémentaires (dont concurrence PostgreSQL, ignorée sur SQLite) écrits ; CI et recette UAT à vérifier. Production toujours bloquée.

- Cahier de recette financière UAT : docs/epaylink-uat-acceptance.md (14 scénarios non exécutés en réel).

## Tranche 16 — L07-A : contributions et messages
- Registre public confirmé, pagination et tri, confidentialité par paiement (anonyme et montant masqué par défaut). UAT exclu des contributions réelles.
- Détail privé imprimable, préférences post-paiement par compte propriétaire, message unique par contribution confirmée avec modération et audit. Aucun champ ajouté au formulaire de paiement. Messages historiques non liés non publics.
- 11 tests écrits ; CI à vérifier. Accès post-paiement invité, email de confirmation, signalement et recette réelle restent ouverts.
- Documentation docs/contributions.md.

- Amendement utilisateur tranche 16 : code de contribution à exactement 10 chiffres, sans préfixe ni séparateur, unique et permanent, conservé sur les confirmations et dans l'historique privé. Migration des anciennes contributions, recherche exacte dans Django Admin lecture seule. UUID technique conservé ; code non public et non authentifiant. 8 tests dédiés au code ; CI à vérifier. Migration 0013 remplace les anciens codes CLT de développement ; contrainte de format et nouvelle génération en cas de collision via objects.create.

## Tranche 17-A — Actualités des cagnottes
- CI code numérique 525197f réussie (48926093517), 147 tests recensés.
- Publication/édition/retrait d'actualités par éditeurs vérifiés d'une cagnotte publiée ; timeline publique paginée, titre, texte, une photo facultative WebP (320/640/1280), lien HTTPS YouTube/Vimeo externe sans iframe. Stockage default_storage local/Contabo, URL versionnée, nettoyage après commit, audit. Retrait conserve l'historique privé et retire la photo.
- 7 nouveaux tests écrits ; CI à vérifier. Limite proposée 100 actualités par cagnotte, 6000 caractères et une photo par actualité. La recette Contabo réelle reste ouverte.
- Suite : URL personnalisées, remplacement galerie et suppression sécurisée des brouillons.

- Tranche 17-B : liens /@handle/slug avec validation organisation et redirection permanente des anciennes URL organisationnelles ; campagnes personnelles inchangées. Cartes et partage utilisent le lien canonique.
- Remplacement atomique des photos de brouillon (nouvel identifiant, même position, nettoyage après commit). Suppression logique des brouillons jamais publiés sans activité : statut discarded, retrait des registres, effacement du numéro et galerie, audit conservé. 5 tests supplémentaires, CI à vérifier.
- Le nettoyage systématique des objets orphelins, bénéficiaires et recette réelle restent ouverts.

## Tranche 18 — L08-A : socle backoffice et utilisateurs
- CI tranche 17 réussie (48926991917). Code numérique, actualités, liens personnalisés, remplacement photo et suppression logique des brouillons validés en CI.
- Backoffice /backoffice indépendant du chrome public, header fixe, menu responsive, dashboard filtré selon habilitations natives Django, registres utilisateurs et organisations paginés, recherche et filtre de statut. Audit administratif.
- Suspension/réactivation des comptes ordinaires avec motif, protection des comptes staff et du compte courant, CSRF, transaction et invalidation des anciennes sessions par version de hash. Aucune suppression ou attribution de privilèges. Les cagnottes ne sont pas automatiquement suspendues. 
- 10 tests backend ajoutés ; CI à vérifier. Documentation docs/backoffice.md. Prochain chantier : cagnottes, catégories et transactions (recherche code à 10 chiffres), modération, exports et notifications.

## Tranche 19 — L08-B : registres financiers et modération
- Correction du variant Button sm manquant (CI tranche 18 frontend en échec).
- Registre cagnottes, suspension/rétablissement d'une cagnotte publiée avec motif et audit ; statut suspended exclu des API publiques et du checkout. Lancement verrouillé avec la campagne ; URL déjà émise non révocable localement, rapprochement toujours possible.
- Catégories administrables (ajout, nom, activation ; slug stable, pas de suppression). Registre Payment distinct du sandbox, recherche exacte code 10 chiffres, filtres statut/devise, détail privé et export CSV borné à 5000 lignes, superuser uniquement, audit et neutralisation des formules. Rapprochement UAT depuis registre avec permission dédiée native ; aucun remboursement réel ni modification manuelle des montants.
- 5 tests supplémentaires écrits, interfaces Next.js et documentation docs/backoffice-finance.md ; CI à vérifier. Gestion des litiges, notifications, KYC, recette externe et sécurité finale restent ouverts.

## Tranche 20 — L08-C : assistance et notifications
- CI tranche 19 réussie (48949974140), correctif frontend tranche 18 validé.
- Signalements et dossiers remboursement/litige par compte vérifié, recherche du code 10 chiffres réservée au propriétaire ou staff habilité ; suivi administratif sans changement du paiement. Un dossier ouvert par type et cible ; clôture auditée.
- Notifications internes privées et file SMTP durable/dédupliquée : bienvenue, publication/clôture/modération, suivi de dossier ; confirmations/objectif/nouvelle contribution via service préparé et commande explicite pour Payment confirmé (pas UAT). Envoi Resend par commande, aucun cron actif. SMTP accepté != livraison ; envoi ambigu non relancé automatiquement.
- Interfaces raccordées, 8 tests ajoutés ; CI à vérifier. Recette réelle, ordonnanceur et support invité restent ouverts. Voir docs/support-notifications.md.

## Tranche 21 — L09-A : harmonisation graphique
- CI tranche 20 réussie (48951259793).
- Accueil éditorial, CTA double, cartes homogènes, états sans photo, ordre mobile galerie/contribution/contenu, navigation sticky et responsive, styles de backoffice, boutons/champs, contraste et impression. Drawer natif partagé pour les principaux registres administratifs. Aucun changement métier.
- Police système retenue provisoirement ; photographie hero autorisée et logo définitif non disponibles. Recette visuelle réelle et tests navigateur restent ouverts. CI à vérifier.

## Tranche 22 — L09-B : SEO, mesure d'audience et confidentialité
- Canonicals, Open Graph, sitemap dynamique, robots et noindex des routes privées ; indexation désactivée par défaut.
- Firebase Analytics facultatif avec choix explicite et deux flags désactivés, événements agrégés sans identifiants métier. Configuration GA4 et vérification réseau obligatoires avant activation.
- Projets de conditions d'utilisation et confidentialité, liens footer et contact configurable. Export JSON personnel avec confirmation du mot de passe et isolation, deux tests écrits. Validation juridique, exercice complet des droits et versionnage avant production. Aucun paiement ou analytics réel activé.

- CI tranche 21 réussie (48952174454) ; CI tranche 22 à vérifier.

## Ajustement transversal de présentation
- Suppression des sous-titres décoratifs, accroches redondantes et surtitres publics, personnels et administratifs. Conservation des titres, libellés fonctionnels, statuts, messages d'erreur et avertissements utiles.
- Correctif TypeScript de l’événement Firebase page_view (CI 48952828919 : backend réussi, frontend en échec).

## Tranche 23 — L10-A : Docker et préproduction
- Dockerfiles Django/Gunicorn et Next.js, Compose PostgreSQL, Redis partagé, migration et seed, gateway privé derrière HTTPS Dokploy, worker opt-in. Configuration Contabo tenant, Resend, ePayLink UAT ; aucun secret ni déploiement réel.
- Documentation sauvegarde/restauration et contrôle de readiness DB/cache. Job CI Compose ajouté (configuration, build, démarrage, health/session/accueil/catalogue/robots et check Django). Exécution à vérifier ; lockfiles et recette prestataire ouverts.

## Tranche 24 — L10-B : recette navigateur et sécurité
- CI Compose précédente : CI complète réussie (48953610310), y compris Compose et intégration.
- Job Chromium Playwright avec fixtures strictement locales ; quatre parcours couvrant catalogue mobile, confidentialité, checkout désactivé, publication, confirmation numérique, contrôle d'accès, drawer et suspension/restauration. Trois tests Django readiness et sécurité ajoutés.
- En-têtes de défense, limites requêtes, suppression des dernières accroches des formulaires d'authentification. Documentation docs/browser-acceptance.md. CI à vérifier ; job dependency-review ajouté pour inventaires résolus et audits de dépendances. Rapports à examiner, fichiers de verrouillage à intégrer et mesures de charge réelles restent ouverts.

- Correctif du runner Playwright (Ubuntu 24.04, installation échouée sur 26.04) et contraintes Python Linux issues des versions installées en CI. Validation attendue, lock npm non intégré.

## Tranche 25 — préparation RC
- CI Docker tranche 23 réussie ; Chromium tranche 24 : 3/4, échec locator catégorie. Ajout du libellé accessible et nouvelle CI.
- Audit Python 42 vulnérabilités dans un paquet ; diagnostics détaillés ajoutés à CI pour revue. Export contrôlé du lock npm public pour récupération et intégration. Tag RC non créé tant que les blocages persistent.
- Cahier de recette, guides utilisateur/administrateur et checklist de décision : docs/recette-fonctionnelle.md, docs/guide-utilisation.md et docs/release-checklist.md. Résultats manuels non exécutés.

## Stabilisation RC — dépendances
- CI 48954694850 complète réussie, 4/4 scénarios Chromium. Audits alors consultatifs.
- Rapports de cette CI : Pillow 12.3.0, 42 signalements avec version correctrice 13.0.0 ; npm, 4 signalements élevés avec Firebase 13.5.0 proposé. Mise à jour Pillow 13.0.0 et Firebase 13.5.0 ; audits bloquants dès cette livraison. Retest requis, lock npm à récupérer après résolution corrigée.

- Stabilisation : contrôle de charge légère locale (60 GET, concurrence 5, p95 par route), dump/restauration PostgreSQL dans base CI distincte, comparaison des migrations et catégories. Corrections du smoke intégration pour ne pas masquer un échec auth ou charge. Exécution CI à vérifier ; recette VPS et médias à poursuivre.

- Audit corrigé 48955070385 : aucun signalement Python, npm production 0. Snapshot npm v3 intégral (104669 caractères JSON compact, 88 segments) récupéré et validé contre le manifeste ; package-lock.json commité et npm ci obligatoire (CI et Docker). Retest sur commit verrouillé requis. Diagnostics CI ne journalisent plus le lock complet.

## Livraison candidate validée — 12 décembre 2026
- Commit 075eaae, CI 48955242780 : six jobs réussis après relance Docker Hub ; charge légère et restauration PostgreSQL validées. Audits Python/npm sans signalement connu. Branche release/v1.0.0-rc.1 créée au commit validé, sans modifier le code candidat.
- Dossier de livraison docs/release-v1.0.0-rc.1.md et workflow manuel de publication du tag sur le SHA immuable. Aucun tag créé à ce stade, aucune installation Dokploy. Recette métier et prestataires à exécuter.

## Journal des livraisons

| Commit | Contenu | Validation |
|---|---|---|
| 48aed08 | Initialisation dépôt | Commit publié |
| 156d1e3 | Modèles Django, publication, API publique, tests écrits | Non exécuté |
| 935a3c9 | Next.js, pages publiques, design system, préparation Analytics | Build et tests non exécutés |
| b8f8a9d | Migration initiale, tests supplémentaires, configuration API et CI | CI réussie (run 48852498498, commit cb1c4c9) |
| d095496 | Catalogue, filtres, pagination et détail | CI réussie (48853084141) |
| 9a50e44 | Pipeline WebP, API galerie, stockage local et visionneuse | Frontend réussi ; échec PostgreSQL sur test streaming (voir run 48856293722, commit c541e77) |

| 9537e54 | Navigation publique et correctif WebP/PostgreSQL | CI réussie (48857014576) |
| 6901a9e | Inscription, connexion, sessions, profil | CI réussie (48858127559) |
| 8f1a4a9 | Resend SMTP, vérification email et récupération | CI en cours (48858786730) |

| b0825c2 | Avatar et historiques privés | CI réussie (48859486944) |
| 756f61b | Organisations, rôles, profils publics, logos | CI réussie (48860343252) |

| 6e785b7 | Invitations Resend | CI réussie (48873112329) |
| 6e6ee2e à a8825ee | Cycle de vie des cagnottes et galerie | CI réussie (48920692448) |

| 6eafbbe | Édition, audit et statistiques | CI réussie (48921198812) |

| 2e14d42 à fc081bc | Contabo et client ePayLink UAT | CI réussie (48921988172) |

| 6907773 | Payment Intents et idempotence UAT | CI réussie (48922850155) |

| 038855d à 5a2fe1a | Checkout Modale et webhook | CI réussie (48923746487) |

| e7b2db6 | Rapprochement et annulation UAT | CI réussie (48924486329) |
| e510c0e | Contributions et messages | CI réussie (48925030340) |

| 9e30545 | Actualités et finalisation des cagnottes | CI réussie (48926991917) |

## Blocages et décisions à confirmer
- Contrat Checkout Modale ePayLink v1.1 reçu et analysé ; credentials UAT, origines frame, frais, modalités de réception par cagnotte et reversement encore à valider.
- Choix Django recommandé et amorcé ; validation utilisateur définitive attendue.
- USD/CDF et RDC documentés par ePayLink ; activation effective des moyens de paiement, règles de contrôle du numéro de réception et des bénéficiaires, frais et rôles à confirmer.
- Les photos finales, le logo et la police définitive ne sont pas encore intégrés.
- Socle cb1c4c9 : CI verte (SQLite, PostgreSQL, build, typecheck et smoke-test API), run 48852498498. Catalogue d095496 : CI réussie (48853084141). Galerie/WebP et interface publique : CI réussie (48857014576). Authentification L03-A : CI réussie (48858127559) ; L03-B Resend : CI à vérifier. Aucun déploiement ni paiement réel validé.
- Prochaine action : stabiliser CI Chromium, traiter audits et intégrer lock npm, puis décider du tag RC ; recette ePayLink UAT externe requise ; aucun encaissement réel avant validation contractuelle. Verrouillage des dépendances et identité graphique restent ouverts.
