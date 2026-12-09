# Registre des preuves

État actualisé le 9 décembre 2026 : **des runs CI réels et une connexion OIDC Azure en lecture sont observés ; aucun déploiement Azure de l’application n’a été effectué.** Ne pas confondre tests, image de PR et production.

## Contrôles locaux

`evidence/local/manifest.json` contient les heures UTC, versions, codes de retour et empreintes SHA-256 des fichiers contrôlés. Les sorties de tests, la couverture, les vérifications Terraform, Actionlint et les rapports d'audit y sont enregistrés lors des vérifications finales. Les scénarios Terraform utilisent un fournisseur mocké ; les tests JWT utilisent de vraies signatures RSA générées pour le test, pas le vrai tenant Entra.

Le rapport pip-audit du 08/12 a interrogé 24 dépendances et signalé zéro vulnérabilité connue. Ce résultat n'est ni un scan de conteneur ni une garantie future. Le scan Trivy initial a relevé AZU-0012 sur le réseau du stockage ; son exception proposée est ciblée, justifiée et expirante. Les rapports finaux doivent conserver la distinction entre résultat brut et résultat avec exception.

Les preuves locales sont ignorées par Git car les rapports peuvent contenir des chemins machine. Le dossier existe localement et est inclus dans la livraison de travail ; choisir les extraits utiles et vérifiés avant de les committer. Aucun secret, jeton, état Terraform ou plan intégral n'est nécessaire.

## Preuves distantes à compléter

| Exigence / contrôle | Preuve attendue | État |
|---|---|---|
| E1 séparation | Protection main, règles production, rôles salariés/ESN, refus d'auto-approbation et double intervention | Rôles attribués : Dooblax ESN ; Maxiiime78, ayms94, cher0ku93 salariés ; règles appliquées et relues ; PR n°1 approuvée par Maxiiime78 et fusionnée |
| E2 OIDC | Run lecture réussi puis déploiement avec identités distinctes ; rôle runtime limité | Connexions OIDC plan et deploy prouvées ; rôle runtime et apply à tester |
| E3 provenance | SHA commit, URL run, digest, SBOM image, attestation, version servie et digest de la révision | Image de main publiée et attestée après correction ; aucune révision Azure |
| E4 <72 h | Publication advisory UTC → livraison corrigée UTC, astreinte week-end, scan de l'image déployée | Organisation et notification à confirmer |
| E5 prévention | Run rouge sur mutation dangereuse puis correctif vert ; plan appliqué conforme | Tests de mutations dangereuses réussis en local et dans la CI ; plan Azure réel non exécuté |
| E5 dérive | Modification de test autorisée puis détection refresh-only, sans correction à la main | À préparer avec le formateur, aucune dérive réelle revendiquée |
| Service / rétention | Deux agents réels de test, candidat anonyme, Blob privé, exécution du job de purge | Tests locaux ; intégration Azure non exécutée |
| Budget | Minutes cumulées des runs et coût Azure observé | Budget et consommation non disponibles |

## Ajouter une preuve

Référencer un commit ou un run réel, sa date et ce qu'il démontre. Conserver un résultat rouge utile et le correctif correspondant. Pour une acceptation, donner la justification, le périmètre, un responsable et une échéance. Ne jamais remplir une URL de run, un SHA de commit ou une capture avec une valeur fictive.

## Exécutions distantes observées le 9 décembre

- [PR de livraison n°1](https://github.com/efrei-st2dso/st2dso-2026-projet-groupe-7/pull/1) : approuvée par Maxiiime78 et fusionnée à `3924e6df7a3655582582aa23e7d1c2932bd067ac`.
- [Premier run rouge](https://github.com/efrei-st2dso/st2dso-2026-projet-groupe-7/actions/runs/48267146938) : variables Entra vides transmises à tort aux tests Terraform mockés. Corrigé en limitant les variables aux jobs Azure.
- [Contrôles qualité verts après correction](https://github.com/efrei-st2dso/st2dso-2026-projet-groupe-7/actions/runs/48267756815) : tests Python, audit des dépendances, Terraform et scan source.
- [Audit OIDC Azure réussi](https://github.com/efrei-st2dso/st2dso-2026-projet-groupe-7/actions/runs/48268549588) : groupe du projet en francecentral et environnement partagé lus ; aucune ressource applicative présente. Lecture de l’annuaire Entra refusée à l’identité de plan ; aucune inscription API ni identité d’agent inventée.
- [Image Debian construite mais scan bloquant](https://github.com/efrei-st2dso/st2dso-2026-projet-groupe-7/actions/runs/48268549743) : vulnérabilités HIGH de paquets système, dont plusieurs sans correctif. Corrigé par une base officielle Alpine, puis contrôles verts ; aucune nouvelle exception de CVE ajoutée.
- [Protections relues](protections.json) : Dooblax write, salariés approbateurs, main avec revue et contrôles obligatoires, production réservée à main sans auto-approbation ni bypass. Les droits du dépôt de cours sont inchangés.


## Retrait d’E6 confirmé le 09/12/2026

Le groupe confirme que le formateur a retiré E6. Le périmètre évalué est E1–E5. Les règles de métriques Azure et le groupe d’action ont été retirés de Terraform ; les workflows et la barrière de livraison ne demandent plus de destinataire de notification. Aucun résultat de détection d’attaque ni de réception d’email n’est attendu. Les résultats des runs antérieurs restent des traces datées de la version qui les a exécutés.

Les contrôles d’accès, la purge, les scans de dépendances E4 et la détection de dérive E5 sont conservés.

## Finalisation du 9 décembre : état constaté

- [Contrôles verts avant fusion](https://github.com/efrei-st2dso/st2dso-2026-projet-groupe-7/actions/runs/48276513845) : 40 tests Python de cette version, trois tests Terraform simulés, build et scan du conteneur.
- [Première publication depuis main](https://github.com/efrei-st2dso/st2dso-2026-projet-groupe-7/actions/runs/48340399088) : qualité et scan réussis, image publiée, attestation échouée car la connexion au registre avait été fermée. Correctif préparé dans la finalisation.
- Image publiée : `ghcr.io/efrei-st2dso/st2dso-2026-projet-groupe-7@sha256:495a3bbe31bf2f0bbc501a1c529dd3a03cb6e36420de9676f9afc0b7da48e602`. Pull anonyme vérifié HTTP 200 ; aucun document dans l’image. Ce digest n’est pas présenté comme déployé.
- Compte utilisateur connecté au tenant du projet : type Guest, aucun rôle d’annuaire dans la liste retournée, aucun objet applicatif possédé ; lecture globale des applications refusée HTTP 403. Aucun token ni adresse utilisateur exporté dans les preuves publiques. Cela ne démontre pas à lui seul les droits de l’identité de déploiement.
- Tests locaux de la finalisation : 52 tests Python, couverture 95 %, trois tests JavaScript de session/changement de compte, trois scénarios Terraform simulés réussis. Audit npm : zéro vulnérabilité connue ; scan source réussi avec l’exception réseau déjà documentée. La validation Entra réelle et Azure restent à exécuter.

## Résultats après revue et fusion de la finalisation

- La PR n°7 a été approuvée par ayms94 et Maxiiime78 puis fusionnée à `d612641bd4f4b721ab1224118e2de46c9bd4e2e6`.
- [Run main réussi](https://github.com/efrei-st2dso/st2dso-2026-projet-groupe-7/actions/runs/48363208321) : qualité, scan, publication et attestation de l’image réussis. Image exacte : `sha256:f5868c76b4c3da221ef953e967e1e1cc8b4d1a4aedffe1e2fa2dc5c83c9b01d6` ; SBOM 64 composants ; zéro HIGH/CRITICAL dans le rapport daté. [Attestation](https://github.com/efrei-st2dso/st2dso-2026-projet-groupe-7/attestations/78795110). Les étapes plan et production ont été ignorées, pas exécutées avec succès.
- [Audit DEPLOY approuvé](https://github.com/efrei-st2dso/st2dso-2026-projet-groupe-7/actions/runs/48364350152), tentative 2 : connexion OIDC avec l’identité de déploiement réussie, groupe du projet et domaine réel de l’environnement partagé lus. `GET /applications` de Microsoft Graph refusé HTTP 403. [Résumé sans secret](entra-audit.json). Aucun apply ni création d’inscription ou de ressources par ce job.
- Répétition locale réelle dans le navigateur : création sous demo-alice, dépôt du PDF fictif, visibilité de Document 1 pour Alice, zéro dossier pour demo-bob, décision, puis nouveau dépôt refusé HTTP 410. Cette répétition SQLite est explicitement locale et ne prouve pas une intégration Azure.

## Variante OAuth GitHub (avant publication)

Sur instruction utilisateur, l’authentification des agents est remplacée par GitHub OAuth Device Flow. L’application dédiée a réellement été créée sur cher0ku93, Device Flow et expiration activés, sans secret client. Les variables publiques PORTELUNE_OAUTH_CLIENT_ID et AGENT_GITHUB_IDS ont été enregistrées et relues. La création de cette inscription n’est pas une preuve de connexion d’agent.

Validation locale de cette variante : 55 tests Python, couverture 95 %, trois tests JavaScript de session et quatre scénarios Terraform simulés. Le scan source HIGH/CRITICAL passe avec l’exception réseau déjà documentée. La source contient une description OpenAPI, et la politique Terraform refuse les comptes ESN/inconnus dans la configuration des agents. Les anciens scans et attestations restent attachés à leur version ; construire et scanner cette variante dans un nouveau run avant tout déploiement.

Le test de connexion GitHub réelle a ensuite réussi : identité salariée vérifiée côté GitHub, session Portelune utilisée avec le client de test Flask et SQLite temporaire pour créer, déposer, télécharger, décider, fermer le dépôt et révoquer. [Rapport sans secret](oauth-verification.json). Il ne s’agit pas d’une intégration Azure.

Le premier plan Azure réel a initialisé le backend distant puis refusé une image vide : Terraform output -raw peut réussir sans retourner d’image lors du premier démarrage. La sélection passe désormais par la sortie JSON et distingue absence d’image, digest déployé valide et état inattendu. Test de non-régression ajouté : 56 tests Python locaux réussis. L’image synthétique de prévisualisation ne peut pas être appliquée par le job de production, qui planifie avec le digest réellement construit.
