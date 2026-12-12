# Galerie et traitement WebP — tranche initiale
- POST multipart /api/v1/manage/campaigns/{id}/media/ : image, caption (optionnel), session authentifiée et CSRF. GET même route : liste privée. DELETE /api/v1/manage/campaigns/{id}/media/{uuid}/.
- Ajout/suppression limités au brouillon, propriétaire personnel ou rôle organisation autorisé. 12 photos max. Ordre d'ajout ; première image = couverture. Réorganisation et modification des photos publiées à implémenter avec règles d'audit.
- JPEG/PNG/WebP non animés détectés par décodage, 10 Mio/24 MP, orientation EXIF, suppression métadonnées et transparence préservée. Qualités 78/70/62/54 selon poids cible ; variantes de côté maximal 320/640/1280/1600, sans agrandir. Poids indicatifs, pas de promesse absolue.
- Fichiers WebP uniquement, sous UUID dans MEDIA_ROOT privé ; GET /api/v1/media/{uuid}/{largeur}/ vérifie statut et permissions. Les URL sans slash sont relayées par Next.js. Pas de service statique public de MEDIA_ROOT.
- Frontend srcset natif sur variantes générées, chargement différé des miniatures, grande photo prioritaire. Pas de double compression Next Image. Ancien cover_url conservé en secours pour données historiques ; ne pas accepter de nouvelles URL arbitraires dans les formulaires.
- Production : stockage S3 privé, CDN avec règles de révocation, limite multipart au reverse proxy (proposée 12 Mio), quotas/rate limit, nettoyage des orphelins et sauvegardes à implémenter/valider. Le cache public est limité à 60 s ; définir une invalidation si retrait immédiat requis.
- Interface de gestion, avatars, logos, actualités, réorganisation et optimisation des illustrations statiques restent à développer.

Les variantes de même largeur réelle (portraits très étroits) sont dédupliquées en gardant la plus haute. Les URLs et descripteurs srcset restent uniques.

Choix de production : Contabo Object Storage (voir contabo-storage.md). Le backend est configuré, recette réelle et migration de fichiers encore à effectuer.
