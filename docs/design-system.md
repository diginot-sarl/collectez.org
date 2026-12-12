# Design system collectez.org

Référence visuelle fournie : principe_crowdfunding.webp.webp. Ne pas reproduire la marque Fund ni ses statistiques fictives.

Palette de départ estimée visuellement : accent lime #C5E979, texte #131513, fond #FDFDFB, vert foncé #173B2C, surface #F6F7F4, bordure #E4E7E0.
Rayons : boutons 12 px, cartes 16 px, grandes sections 24–28 px. Largeur maximale 1280 px.
Typographie : sans-serif moderne, titres éditoriaux en gras, grands titres à interlettrage serré. Police définitive à valider.
Composants : shadcn/ui, icônes Mage exclusivement, cartes sans ombres lourdes, barres de progression lime sur vert foncé, footer noir arrondi, FAQ en accordéon.
La première tranche utilise un fond dégradé temporaire pour le hero. Ajouter des photographies humanitaires originales ou sous licence avant lancement, sans prétendre que les personnes photographiées bénéficient des cagnottes. Ne pas utiliser de statistiques fictives.
Décliner la même charte sur l'inscription, la connexion, l'espace compte, les organisations, la création de cagnotte et le paiement lors de leur implémentation.

## Référence fonctionnelle complémentaire
https://www.cotizup.com/@asso-villages-afrique/offrons-200-fauteuils-roulants-aux-personnes-pauvres-des-villages-les-plus-recules-du-bangladesh — galerie, actualités, organisateur, collecte, partage et contributions. Conserver la charte de l'image principale ; deux colonnes sur desktop, CTA accessible sur mobile proposés. Aucun badge de vérification ni chiffre fictif.
Images raster : compression et conversion WebP serveur, variantes adaptées, lazy-loading hors hero ; voir media-and-epaylink.md.

## Tranche 21 — harmonisation visuelle
Accueil : composition éditoriale vert profond, deux CTA, section communauté sur fond lime pâle et données réelles uniquement. Carte cagnotte homogène (photo WebP, catégorie, objectif, progression, participants), état sans photo neutre. Mobile : ordre galerie → contribution → contenu, navigation des sections repliable par retour à la ligne, header public sticky. Contraste, champs responsive, styles d'impression, surfaces de backoffice harmonisées. Police système moderne sans requête externe ; aucune police de marque choisie. Aucun fichier photo d'accueil autorisé n'existe dans le dépôt : décor CSS temporaire conservé, pas de photographie prétendant représenter de vrais bénéficiaires. Prévoir l'intégration d'un visuel WebP autorisé et la recette navigateur mobile/desktop avant validation graphique finale.

Backoffice : drawer natif partagé pour utilisateurs, cagnottes, catégories, contributions et dossiers d'assistance. Focus modal, retour du focus, fermeture Escape, blocage de la fermeture pendant traitement, défilement interne et entête stable. Vérifier au clavier et sur mobile dans la recette E2E.
