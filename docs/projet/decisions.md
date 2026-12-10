# Décisions

## 1. Ce qui bloque la mise en production (E1, E4)

### Contexte

Trois salariés et un intervenant ESN doivent contribuer sans qu’une personne seule puisse livrer. Une critique publiée doit être corrigée en production en moins de 72 h, y compris le week-end. Pour le scénario, Ilyès a autorisé cette attribution le 08/12/2026 : Dooblax joue l’ESN ; Maxiiime78, ayms94 et cher0ku93 jouent les salariés approbateurs.

### Options étudiées

Livraison directe sur main ; PR relue uniquement ; PR relue puis approbation de production indépendante. Scans uniquement à la livraison ou rescans réguliers de la version déjà déployée.

### Choix

PR obligatoire, au moins une revue, validation du dernier envoi, approbations périmées annulées, contrôles requis. Environnement production limité à main, approbateurs salariés, auto-approbation et bypass interdits. L’ESN ne peut ni approuver ni déclencher la production. Tests, audit Python, IaC, scan de l’image HIGH/CRITICAL et preuve de version bloquent. Rescan toutes les 6 h du digest en production, Dependabot quotidien, astreinte avec escalade à 24/48/60 h ; objectif livraison à 48 h pour une marge avant 72 h. Une rotation nominative entre cher0ku93, Maxiiime78 et ayms94, avec titulaire, suppléant et approbateur distincts, est [proposée dans le runbook](exploitation.md#rotation-nominative-proposée-e4) ; le groupe ne l’a pas encore validée.

### Options écartées et pourquoi

Push direct : viole E1. Deux contrôles reposant sur le même compte : séparation insuffisante. Scans au build seulement : ne détectent pas une CVE publiée après la livraison. Correctif automatique sans revue : casse E1. Scans à chaque heure : coût CI supérieur sans résoudre l’absence d’astreinte.

### Risque accepté

Aucun délai de 72 h n’est prouvé sans astreinte et notifications testées. GitHub peut retarder un cron. Si aucun correctif n’existe, isoler le service ; cela réduit l’exposition mais ne doit pas être présenté comme une correction conforme à E4. Les protections GitHub sont appliquées et une livraison indépendante est prouvée. La disponibilité des salariés et la réception des notifications restent à confirmer ; le délai de 72 h n’est pas garanti par le seul cron. Les mails d’un cron ne sont pas automatiquement adressés à tous les approbateurs : vérifier le compte récepteur, le relais et le canal d’escalade. La [consommation CI est mesurée](budget-ci.md) ; le plafond pédagogique de séance reste à retrouver.

### Trace (commit ou run)

Implémentation locale : [.github/workflows/ci.yml](../../.github/workflows/ci.yml), [operations.yml](../../.github/workflows/operations.yml), [tests des barrières](../../tests/test_policy.py). La PR n°1 est approuvée et fusionnée ; contrôles CI réels référencés dans [preuves](preuves.md). Le déploiement, le parcours API et la démonstration E5 sont maintenant vérifiés ; voir le registre des preuves datées.

## 2. Accès du pipeline à la plateforme et secrets (E2)

### Contexte

Le formateur a fourni deux identités fédérées, un resource group dédié, un état Terraform distant et un environnement Container Apps partagé. Les développeurs ont un portail en lecture seule. La production ne doit dépendre d’aucun secret connu d’un développeur.

### Options étudiées

Service principal avec secret ; identifiants Azure d’un développeur ; OIDC fédéré avec identités séparées ; mot de passe de registre ou image publique sans documents.

### Choix

OIDC natif fourni : identité plan sur PR/main, identité deploy uniquement avec environment: production. ARM_USE_OIDC et backend Azure AD sans clé. Identité managée runtime avec Storage Blob Data Contributor limité au compte de stockage. Pas de Key Vault artificiel : aucune clé applicative permanente n’est nécessaire. GHCR public pour l’image contenant uniquement code et dépendances ; pull anonyme vérifié avant apply. L’authentification des agents utilise GitHub OAuth Device Flow sans scope de dépôt ni secret client, puis une session Portelune d’une heure. Le serveur vérifie l’identifiant numérique du compte, exclut l’ESN et ne persiste ni jeton GitHub ni refresh token. Seule l’empreinte de session est conservée dans le conteneur privé auth.

### Options écartées et pourquoi

Secret du service principal : rotation et divulgation possibles, contraire à E2. Compte personnel dans la CI : droits trop larges et dépendance au départ d’un membre. ACR avec mot de passe administrateur : secret permanent ; ACR Tasks possible mais registre payant et droits à vérifier. Création d’un autre environnement Container Apps : interdite par l’abonnement.

### Risque accepté

Un job autorisé obtient des droits temporaires : la protection des workflows et de production reste indispensable. Image publique : code inspectable, accepté pour ce dépôt déjà public ; aucune donnée candidate dans l’image. Endpoint Blob public authentifié : exception réseau documentée et incluse dans les PR revues, expirante au 11/12, réservée aux données fictives ; pas de validation client pour un usage réel. La gestion Entra des comptes agents a été abandonnée après un refus Graph réellement observé ; le pipeline Azure conserve Entra/OIDC. Les comptes GitHub salariés existaient et leurs identifiants ont été vérifiés.

### Trace (commit ou run)

[AZURE.md](../../AZURE.md), [identité/stockage](../../terraform/main.tf), [OAuth et sessions](../../portelune/auth.py), [audit Azure en lecture](../../.github/workflows/access-audit.yml). Fournisseur Terraform validé localement. Connexions OIDC plan/deploy vérifiées ; rôle runtime appliqué et parcours Blob/OAuth réel vérifié sur Azure. Aucun secret ou jeton exporté.

## 3. Preuve de ce qui tourne en production (E3)

### Contexte

Un tag latest et un pipeline vert ne suffisent pas à identifier le code et les dépendances de la révision servie. Il faut relier une image immutable à sa fabrication et à sa présence effective sur Azure.

### Options étudiées

Tag mutable latest ; tag SHA seul ; image par digest avec SBOM et attestation, puis comparaison de la révision et de /version.

### Choix

Base Python figée par digest, paquets Python verrouillés avec hashes, actions par SHA complet. Une seule construction sur le runner ; scan de cette image puis publication sans reconstruction. SBOM CycloneDX issue de cette image, attestation GitHub liant digest/code/workflow. Terraform accepte uniquement le digest GHCR du dépôt. Après apply, le job compare l’image de la révision Azure au digest attendu et le commit de /version au GITHUB_SHA. Rapports conservés 30 jours puis preuves choisies à intégrer au dépôt.

### Options écartées et pourquoi

Tag seul : peut être déplacé. Reconstruire après le scan : résultat potentiellement différent. Exposer uniquement un SHA dans /version : auto-déclaration insuffisante sans comparaison à l’image Azure et à l’attestation. Archiver tfstate ou le plan JSON complet : risque de divulgation et inutile pour la soutenance.

### Risque accepté

GitHub et ses runners constituent une racine de confiance. La base et les dépendances doivent être révisées via PR ; un digest ne garantit pas l’absence de CVE. Les preuves peuvent expirer après 30 jours : archiver les rapports choisis et leurs liens avant le rendu. La déconnexion anticipée du registre avait fait échouer l’attestation initiale. Elle a été corrigée : image attestée, signature vérifiée et comparaison de la révision Azure et de la version HTTP réellement exécutées. Les preuves restent attachées à leur version.

### Trace (commit ou run)

[Dockerfile](../../Dockerfile), [workflow image et production](../../.github/workflows/ci.yml), [validation du digest](../../scripts/check_plan.py). Les hashes de sources et rapports locaux sont dans evidence/local/ ; ils ne sont pas une preuve E3 de production. Run, attestation, SBOM, digest et comparaison effective sont consignés dans le registre des preuves.

## 4. Décision libre

### Contexte

Une fuite a déjà touché les dossiers de Portelune. Le candidat ne doit pas créer de compte, mais seul l’agent en charge peut lire ses documents. La suppression doit survenir 30 jours après la décision.

### Options étudiées

URL directe vers un blob avec SAS ; lien applicatif donnant lecture et écriture ; lien applicatif limité au dépôt, téléchargement authentifié propriétaire. Suppression par âge depuis upload ou depuis décision.

### Choix

Lien de dépôt aléatoire 256 bits, hash en métadonnées, secret dans le fragment puis dans un en-tête hors URL, validité 7 jours. Aucun endpoint candidat de lecture. Propriétaire du dossier fixé à la création depuis la session vérifiée ; jamais fourni par le navigateur. Décision irréversible retenu/non retenu fixant une échéance J+30 qui ne peut être prolongée. Refus de lecture à l’échéance et purge physique horaire par le même code. Pas de soft-delete ni versioning Blob. Métadonnées JSON avec ETag/compare-and-swap ; conflit concurrent → 409, pas de perte silencieuse.

### Options écartées et pourquoi

SAS de lecture : lien divulgué = accès aux pièces ; gestion des scopes plus délicate. Propriétaire dans le corps HTTP ou en-tête non signé : IDOR/usurpation. Cycle de vie par date de dépôt : supprime les dossiers encore en instruction et ne respecte pas le délai lié à la décision.

### Risque accepté

Un lien volé permet du dépôt parasite jusqu’à expiration/décision, sans lecture. Les signatures de fichiers ne constituent pas un antivirus. Téléchargement forcé et limites réduisent le risque ; service réservé aux documents fictifs. Délai de purge physique jusqu’à une heure après J+30 si job sain. Les dossiers sans décision sont purgés à J+90 : politique additionnelle à faire valider par le client. Le crash entre écriture binaire et métadonnée peut laisser un objet orphelin : purge du préfixe lors du nettoyage du dossier, réconciliation à prévoir pour un usage réel.

### Trace (commit ou run)

[Application](../../portelune/app.py), [stockage](../../portelune/storage.py), [purge](../../portelune/purge.py), [tests de parcours et rétention](../../tests/test_vault.py), [tests OAuth et sessions](../../tests/test_auth.py). Résultats locaux réels ; intégration Blob/identité managée et parcours API réel prouvés sur Azure avec un PDF fictif ; aucun délai réel de trente jours écoulés revendiqué.

## 5. Décision libre

### Contexte

L’infrastructure commune ne doit pas être modifiée par le groupe. E5 impose de bloquer les configurations dangereuses et de repérer une modification manuelle, dans un budget partagé. Le formateur a retiré E6, selon la confirmation du groupe le 09/12/2026 : la détection d’attaques et leur notification ne sont plus demandées.

### Options étudiées

Contrôles manuels et portail ; scan statique IaC seul ; contrôle du plan réellement appliqué avec détection de dérive périodique. Maintien de composants de notification optionnels ou réduction de l’infrastructure au périmètre évalué.

### Choix

Terraform réutilise le groupe attribué et l’environnement partagé ; Standard LRS, 0 à 2 réplicas, pas de VM/Premium. La politique bloque un inventaire inattendu, un mauvais groupe, un blob public, HTTP, une clé partagée, un rôle excessif, une image modifiable ou une destruction. Observation des réglages ARM gérés toutes les 6 h comparée à l’état Terraform, échec si écart ou erreur, jamais apply automatique. La prévisualisation PR utilise l’état sauvegardé ; le plan complet rafraîchi reste sous approbation production car le fournisseur exige ListSecrets, absent des droits PLAN. Les groupes d’action et règles de métriques Azure ont été retirés du code ; aucune adresse de notification n’est nécessaire au déploiement. Les contrôles E4 sur les dépendances et les échecs de workflows E5 sont conservés.

### Options écartées et pourquoi

Contrôle manuel seul : tardif et non reproductible. Scan statique seul : ne voit pas tout ce qui sera réellement appliqué. Réconciliation automatique : peut écraser une intervention utile. Modifier le réseau de l’environnement partagé : hors périmètre. Conserver des règles d’alerte inutilisées : configuration et coût supplémentaires sans exigence correspondante.

### Risque accepté

Le délai de détection de dérive peut atteindre 6 h, plus un éventuel retard du cron. Les administrateurs doivent surveiller les échecs des workflows. La [mesure CI datée](budget-ci.md) indique 123,68 minutes-jobs sur l’historique conservé ; le plafond pédagogique reste inconnu et les coûts Azure restent séparés. L’exception réseau AZU-0012 est proposée et datée, pour les seuls documents fictifs. L’authentification, les limites de dépôt et l’isolation des dossiers restent nécessaires au service, indépendamment du retrait d’E6.

### Trace (commit ou run)

[Politique](../../scripts/check_plan.py), [tests des mutations dangereuses](../../tests/test_policy.py), [Terraform](../../terraform/main.tf), [opérations](../../.github/workflows/operations.yml), [registre des preuves](preuves.md). Le retrait d’E6 découle de la confirmation utilisateur du 09/12/2026 ; aucun résultat de détection d’attaque ni de notification n’est revendiqué.

## Actualisation du choix d’authentification le 09/12/2026

Option initiale Entra pour les agents : abandonnée après le run approuvé `48364350152` (Azure réussi, Graph HTTP 403). Option retenue sur instruction utilisateur : OAuth GitHub Device Authorization, application dédiée appartenant au groupe via cher0ku93, sans permission de dépôt ni secret client. L’API existante conserve le contrôle du propriétaire et ne fait pas confiance à une identité envoyée dans le JSON.

L’inscription GitHub, la connexion réelle et le parcours HTTPS Azure ont été vérifiés ; les rapports distinguent le premier parcours des livraisons ultérieures. Le risque de phishing au code, la dépendance à GitHub et la capacité limitée du prototype sont documentés. Pour un service métier réel, préférer un parcours web standard et un fournisseur d’identité adapté après obtention des droits nécessaires.
