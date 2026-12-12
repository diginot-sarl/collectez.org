# Contabo Object Storage
Décision utilisateur : Contabo Object Storage S3 pour les médias en production. Django utilise django-storages/boto3, sans modifier les appels existants à default_storage. Les fichiers statiques Django restent locaux. En développement/CI, stockage FileSystemStorage et MEDIA_ROOT privé.
## Variables
MEDIA_STORAGE_BACKEND=contabo (local uniquement en debug)
CONTABO_S3_ENDPOINT_URL=https://eu2.contabostorage.com (exemple Europe ; utiliser le panneau)
CONTABO_S3_TENANT_ID= (s3TenantId du stockage, pas le tenant de l'API de gestion)
CONTABO_S3_BUCKET_NAME=collectez-media (nom de bucket proposé, non qualifié)
CONTABO_S3_ACCESS_KEY_ID=
CONTABO_S3_SECRET_ACCESS_KEY=
CONTABO_S3_REGION=us-east-1 (région de signature initiale configurable, à vérifier en réel)
CONTABO_S3_PREFIX= (facultatif ; stable après migration)
Les variables sont exclusivement côté serveur, injectées par Dokploy. Ne jamais publier les clés. Le tenant ID est obligatoire ; il sert à construire le chemin qualifié Contabo pour le contrôle anonyme. Pour les opérations SDK authentifiées dans le même tenant, utiliser le nom de bucket simple et les clés du tenant ; ne pas injecter tenant:bucket dans le paramètre Bucket de boto3. Chemin qualifié : https://endpoint/tenant-id:bucket/objet. Pas de domaine public ni d'ACL public-read. Signature v4, HTTPS, path-style, checksums facultatifs uniquement si nécessaires pour compatibilité Ceph.
## Installation et recette
Créer un bucket privé dans Contabo, un utilisateur S3 dédié avec droits minimaux sur ce bucket (lecture/écriture/suppression, list/head selon besoin). Ne pas activer le partage public. Copier les paramètres du panneau dans l'environnement de déploiement. Après installation des dépendances et configuration, lancer python manage.py check puis python manage.py check_contabo_storage. Cette dernière commande écrit un objet temporaire _health/, lit son contenu, vérifie que l'URL qualifiée anonyme retourne 403/404, supprime l'objet et vérifie sa disparition. Ce contrôle ne prouve pas à lui seul la confidentialité de tous les objets ou la correspondance du tenant ; vérifier les politiques et le tenant dans le panneau, ainsi que les permissions réelles et le comportement depuis l'application. Aucun test réel n'a été effectué sans identifiants.
## Migration
Le passage de local à Contabo ne copie pas les fichiers automatiquement. Avant de basculer une base existante : sauvegarder, interrompre les écritures média, copier les clés relatives existantes vers le même bucket/préfixe, comparer contenu/empreintes et vérifier les objets référencés en base. Conserver une copie de rollback. Les URLs de l'application restent identiques. Les avatars/brouillons ne sont jamais publiés directement ; Django continue de contrôler l'accès et de diffuser les WebP. Les photos publiques conservent le cache HTTP court existant. La restauration et le nettoyage des objets orphelins restent à tester.
Sources : https://docs.contabo.com/docs/storage/object-storage/ ; https://help.contabo.com/en/support/solutions/articles/103000282942-can-i-setup-a-custom-domain-for-my-object-storage- ; https://django-storages.readthedocs.io/en/latest/backends/amazon-S3.html
