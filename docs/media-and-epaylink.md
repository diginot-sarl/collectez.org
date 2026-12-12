# Spécifications V1 — WebP et ePayLink Checkout Modale

Date : 11 décembre 2026. Sources ePayLink : documents transmis prerequis.pdf et reference.pdf, pages 2–6, et modale.pdf, pages 2–4, documentation marchande v1.1. Les règles produit/techniques propres à collectez.org ci-dessous sont des propositions à valider en recette.

## 1. Médias
- Traitement obligatoire côté serveur avec Pillow pour avatar, logo raster, couverture, galerie et actualité. Les assets graphiques statiques raster suivent la même optimisation ; SVG de marque/icônes de confiance restent vectoriels.
- Entrées JPEG/PNG/WebP proposées (HEIC seulement si support explicite). Vérifier signature réelle, décodage, taille et pixels, protéger contre bombes de décompression ; refuser SVG téléversé et fichiers animés en V1 sauf décision ultérieure. Limites initiales proposées : 10 Mo, 24 mégapixels.
- Appliquer orientation EXIF, conserver transparence utile, supprimer EXIF/GPS, ne pas agrandir ; réencoder WebP. Ne jamais exposer l'original brut. Stockage sous noms UUID, suppression des variantes orphelines, permissions d'écriture et contrôle du propriétaire.
- Variantes proposées : 320/640/1280/1600 px selon besoin et dimensions originales ; qualité initiale 78 (ajustable selon poids/qualité), avatars 256/512, logo transparent adapté. Objectifs indicatifs : miniature <= 80 Ko, carte <= 150 Ko, couverture <= 350 Ko ; si nécessaire ajuster qualité/résolution et documenter exceptions visuelles.
- Stockage local dev et S3 compatible en production proposé. CDN/cache pour images publiques, médias brouillons privés. Dimensions enregistrées, ordre, légende/alt. Pas de données personnelles inutiles.
- Next Image : sizes/srcset ou loader sur variantes pré-générées, éviter double recompression, lazy-load hors écran, hero prioritaire, ratio réservé pour limiter CLS. Configurer domaines de stockage autorisés.
- Vérifier WebP réel, taille, dimensions, orientation, transparence, fichiers corrompus et surdimensionnés, permissions, suppression, performance mobile.

## 2. Paiement ePayLink (mode A)
| Environnement | API | Checkout/SDK |
|---|---|---|
| UAT | https://server-uat.epaie.link/api/v1/ | https://checkout-uat.epaie.link/epaylink.js |
| Production | https://server.epaie.link/api/v1/ | https://checkout.epaie.link/epaylink.js |

Compte marchand actif, key_id et secret_key serveur, webhook HTTPS, frame_origin_dev et frame_origin_prod configurés côté marchand. callback_url utile surtout pour Redirect ; ne pas présumer obligatoire pour la modale. Configurer CSP script/frame avec origine checkout exacte et valider iframe sur mobile.
POST /api/v1/payment-intents/ (external_reference unique, amount chaîne décimale, currency, metadata selon contrat). Exemple de réponse HTTP 201 : id, status pending, amount, currency, external_reference, checkout_url. GET /api/v1/payment-intents/{id}/ ; POST /api/v1/payment-intents/{id}/cancel/ si pending. Ni /charge/ ni /process/ côté marchand pour mode A.
Signature : SHA256(rawBody).hexdigest(), puis HMAC-SHA256(secret_key, timestamp + "." + bodyHash).hexdigest(). Headers X-API-Key, X-Signature, X-Timestamp, Content-Type application/json. Timestamp en secondes (ms accepté selon doc), chaîne exacte ; fenêtre ±5 minutes. Sérialiser une seule fois, GET body vide.
Ouvrir le SDK avec ePayLink.open({checkoutUrl, onSuccess, onCancel, onError}) ; un seul objet. Les callbacks ne sont jamais une preuve de paiement. Après échec/annulation/expiration, nouveau PaymentIntent et nouvelle référence ; en cas de timeout ambigu, rapprocher avant de recréer pour prévenir doubles encaissements.
Webhook : vérifier raw body, timestamp et signature en temps constant avant parsing ; identifier paiement local via external_reference et contrôler payment_intent_id, transaction_id, amount et currency. Statut succeeded documenté. Les autres statuts et transitions doivent être validés UAT. Déduplication transaction/intent, verrou transactionnel, interdiction de rétrograder un succès sans procédure de remboursement vérifiée. Ne pas journaliser secrets ou URL signées.
Le frontend affiche montant uniquement puis ouvre modale ; don invité sans compte, don connecté associé à session. Polling backend borné et statut en attente si confirmation absente. Agréger uniquement les paiements confirmés, par devise ; ne pas additionner USD et CDF.
Moyens documentés : M-Pesa, Orange Money, Airtel Money, RakkaCash, EcobankPay, FirstMoney, FINCA, Visa ; disponibilité dépend du compte marchand. RDC, USD/CDF.
Destination : mobile_money_receiver_phone est mentionné pour ventes directes mais pas dans le payload exemple de création intent. Faire confirmer le routage par campagne (éventuel Marketplace/Partners), KYC, frais, reversement et remboursements. Pas de numéro arbitraire envoyé à un champ non documenté, ni de paiement réel avant validation. Destination figée et auditée pour chaque transaction.
Tests UAT : signature correcte/incorrecte, timestamp expiré, webhook doublon et concurrent, mauvais montant/devise/référence, succès/échec/annulation/expiration, iframe CSP, réseau interrompu, invité et connecté, état pending, rapprochement et réception réelle uniquement après autorisation production.

## 3. Référence fonctionnelle CotizUp
Page consultée le 11 décembre 2026 : https://www.cotizup.com/@asso-villages-afrique/offrons-200-fauteuils-roulants-aux-personnes-pauvres-des-villages-les-plus-recules-du-bangladesh
Éléments observés : galerie, organisateur, date, progression, actualités datées avec médias/liens vidéo, contributeurs avec tris et montants privés, lien et partage WhatsApp. Adapter à la V1 : CampaignMedia, CampaignUpdate, profil public organisation, galerie, description, actualités, liste des dons confirmés et partage. Badges de vérification seulement après contrôle documenté. Pas de reproduction des chiffres, textes, photos ni marque CotizUp. Suivi, likes et dons mensuels hors périmètre initial.

## L06-A — Implémentation préparatoire
backend/core/epaylink.py : client UAT opt-in, aucune route de paiement, HMAC et vérification temporelle, URL checkout UAT stricte, absence de redirections et de retry automatique. EPAYLINK_ENV=uat, EPAYLINK_UAT_ENABLED=0 par défaut, EPAYLINK_KEY_ID, EPAYLINK_SECRET_KEY, EPAYLINK_WEBHOOK_URL et EPAYLINK_CALLBACK_URL réservées au backend. Annulation et consultation préparées, réponses à vérifier en UAT. Aucun appel réel effectué ; la création d'intent ne sera connectée à l'application qu'après clarification des destinations et implémentation de la persistance/idempotence. Le webhook et le SDK modal restent à implémenter.

## L06-B — Tranche 13
Réservation PaymentIntent UAT isolée, API checkout avec idempotence et état local. Voir docs/payment-intents.md. Le flag UAT et la liste de slugs sandbox sont obligatoires pour créer un intent. Aucun montant UAT dans les agrégats de contributions. Webhook, rapprochement, confirmation et SDK à poursuivre.
